"""D28: Loipen-Stammdaten (Laenge, Technik, Schwierigkeit, Flutlicht, Rundkurs, Start) aus OpenStreetMap.

Laeuft im Workflow "Stammdaten" (Auftrag "osm-loipen") auf einem GitHub-Runner, nach dem Aufbau der Seite aus den
Schnappschuessen (Datenbank gefuellt):

    python scripts/osm_loipen.py [--region oetztal-pitztal --region lungau] [--auszug austria] [--arbeitsordner .osm-loipen]

1. Geofabrik-Auszug laden (wie scripts/osm_auszug.py), auf piste:type=nordic filtern (osmium tags-filter).
2. Benannte Wege/Routen lesen (loipen/osmloipen.py) und den Loipen zuordnen, bei denen noch ein Kernfeld fehlt.
   Was danach fehlt (Technik, Schwierigkeit, Flutlicht), kommt aus allen nordischen Wegen nahe am Start der Loipe,
   auch unbenannten, gekennzeichnet "laut OpenStreetMap, Wege in der Naehe" (Plan Datenluecken Stufe 2; --ohne-umgebung).
3. config/stammdaten/osm-loipen.yaml schreiben (Herkunft "osm"; Handangaben und Quellen gehen vor).
"""

import argparse
import logging
import math
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import osm_auszug  # noqa: E402
from sqlalchemy import select  # noqa: E402

from loipen import osm  # noqa: E402
from loipen.db import session_scope  # noqa: E402
from loipen.models import Loipe  # noqa: E402
from loipen.osmloipen import lies_nordisch, umgebung_werte, zuordnen  # noqa: E402
from loipen.wetter import gebiet_position  # noqa: E402

ZIEL = ROOT / "config" / "stammdaten" / "osm-loipen.yaml"
UMKREIS_KM = 15.0
log = logging.getLogger("osm_loipen")


def luecke(l: Loipe) -> bool:
    return (l.laenge_km is None or l.technik == "unbekannt" or l.schwierigkeit == "unbekannt" or l.rundkurs is None
            or l.nachtloipe is None or l.lat is None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", action="append", help="Regions-Slug, mehrfach; Standard: alle")
    ap.add_argument("--auszug", action="append", default=None, help="Geofabrik-Auszug (Schluessel aus osm_auszug.AUSZUEGE), Standard: austria")
    ap.add_argument("--arbeitsordner", type=Path, default=Path(".osm-loipen"))
    ap.add_argument("--nordisch", type=Path, help="schon gefilterte Datei verwenden (Test)")
    ap.add_argument("--ohne-umgebung", action="store_true", help="keine Werte aus unbenannten Wegen in der Naehe")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    if args.nordisch:
        nordisch = args.nordisch
    else:
        args.arbeitsordner.mkdir(parents=True, exist_ok=True)
        wahl = args.auszug or ["austria"]
        osm_auszug.AUSZUEGE = {k: v for k, v in osm_auszug.AUSZUEGE.items() if k in wahl}
        pbf = osm_auszug.lade_auszuege(args.arbeitsordner)
        nordisch = args.arbeitsordner / "nordisch.pbf"
        osm_auszug.sh("osmium", "tags-filter", "--overwrite", "-o", str(nordisch), str(pbf), "nwr/piste:type=nordic")
    alle_wege: list = []
    kandidaten = lies_nordisch(str(nordisch), None if args.ohne_umgebung else alle_wege)
    log.info("%d benannte nordische Wege und Routen gelesen, %d Wege fuer die Umgebung", len(kandidaten), len(alle_wege))
    for k in kandidaten:
        k["mitte"] = k["linien"][0][len(k["linien"][0]) // 2]

    heute = date.today().isoformat()
    neu: dict[str, dict[str, dict]] = {}
    gepruefte = zugeordnet = umgebung = 0
    with session_scope() as session:
        for l in session.scalars(select(Loipe).where(Loipe.active)):
            g = l.gebiet
            if args.region and g.region.slug not in args.region:
                continue
            if not luecke(l):
                continue
            pos = gebiet_position(g)
            start = (l.lat, l.lon) if l.lat is not None else pos
            if start is None:
                continue
            gepruefte += 1
            nah = [k for k in kandidaten if osm.km(start, tuple(k["mitte"])) <= UMKREIS_KM + k["laenge_km"] / 2]
            werte = zuordnen({"name": l.name, "lat": l.lat, "lon": l.lon, "laenge_km": l.laenge_km},
                             {"name": g.name, "lat": pos[0] if pos else None, "lon": pos[1] if pos else None}, nah) or {}
            zugeordnet += bool(werte)
            if alle_wege and l.lat is not None:
                # nur mit eigenem Startpunkt der Loipe, nie mit der Gebietsmitte
                offen = {"technik": l.technik == "unbekannt", "schwierigkeit": l.schwierigkeit == "unbekannt",
                         "nachtloipe": l.nachtloipe is None}
                naehe = {k: v for k, v in umgebung_werte((l.lat, l.lon), alle_wege).items()
                         if k in ("url", "hinweise") or (offen.get(k) and k not in werte)}
                naehe["hinweise"] = {k: v for k, v in (naehe.get("hinweise") or {}).items() if k in naehe}
                if naehe["hinweise"]:
                    umgebung += 1
                    hinweise = {**(werte.get("hinweise") or {}), **naehe.pop("hinweise")}
                    url = naehe.pop("url")
                    werte = {**naehe, **werte, "hinweise": hinweise}
                    werte.setdefault("url", url)
            if not werte:
                continue
            neu.setdefault(l.quelle.key, {})[str(l.source_key)] = {**werte, "geprueft_am": heute}
    log.info("%d Loipen mit Luecken geprueft, %d ueber den Namen zugeordnet, %d mit Werten aus Wegen in der Naehe",
             gepruefte, zugeordnet, umgebung)

    alt = yaml.safe_load(ZIEL.read_text(encoding="utf-8")) if ZIEL.exists() else {}
    quellen = (alt or {}).get("quellen") or {}
    for q, eintraege in neu.items():
        ziel = quellen.setdefault(q, {})
        for sk, w in eintraege.items():
            # Werte frueherer Laeufe bleiben (nach strengeren Regeln in loipen/osmloipen.py die Datei vorher bereinigen): sie sind schon gefuellt und kommen deshalb hier nicht noch einmal vor
            vorher = ziel.get(sk, {})
            ziel[sk] = {**vorher, **w}
            ziel[sk].pop("hinweise", None)
            if hinweise := {**{f: h for f, h in (vorher.get("hinweise") or {}).items() if f not in w}, **(w.get("hinweise") or {})}:
                ziel[sk]["hinweise"] = hinweise
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    kopf = ("# D28: Loipen-Stammdaten aus OpenStreetMap-Wegen mit piste:type=nordic, erzeugt von scripts/osm_loipen.py.\n"
            "# Nur Fakten, ODbL 1.0, © OpenStreetMap-Mitwirkende. Nicht von Hand aendern (Handangaben: config/stammdaten/hand.yaml).\n")
    ZIEL.write_text(kopf + yaml.safe_dump({"herkunft": "osm", "quellen": {q: dict(sorted(v.items())) for q, v in sorted(quellen.items())}},
                                          allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"{gepruefte} Loipen geprüft, {zugeordnet} über den Namen zugeordnet, {umgebung} mit Wegen in der Nähe -> {ZIEL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
