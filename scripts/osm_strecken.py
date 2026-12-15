"""GPX-Plan C: Streckenverlauf aus OpenStreetMap ohne Namensabgleich (loipen/osmstrecke.py).

Laeuft im Workflow "Stammdaten" (Auftrag "osm-strecken") auf einem GitHub-Runner nach dem Aufbau der Seite aus den Schnappschuessen:

    python scripts/osm_strecken.py [--auszug austria ...] [--arbeitsordner .osm-strecken] [--region ...]

Nur Loipen mit eigener Lage und genannter Laenge, die noch keinen Streckenverlauf haben. Schreibt config/stammdaten/osm-strecken.json
(bestehende Eintraege bleiben, neue kommen dazu) und gibt die Zahl der Treffer je Quelle aus.
"""

import argparse
import json
import logging
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import osm_auszug  # noqa: E402
from sqlalchemy import select  # noqa: E402

from loipen import osmstrecke  # noqa: E402
from loipen.db import session_scope  # noqa: E402
from loipen.models import Loipe  # noqa: E402
from loipen.osmloipen import lies_nordisch  # noqa: E402

ZIEL = ROOT / "config" / "stammdaten" / osmstrecke.DATEI
log = logging.getLogger("osm_strecken")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", action="append")
    ap.add_argument("--auszug", action="append", default=None)
    ap.add_argument("--arbeitsordner", type=Path, default=Path(".osm-strecken"))
    ap.add_argument("--nordisch", type=Path, help="schon gefilterte Datei verwenden (Test)")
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
    wege: list = []
    lies_nordisch(str(nordisch), wege)
    netze = osmstrecke.komponenten(wege)
    log.info("%d nordische Wege, %d Loipennetze", len(wege), len(netze))

    gesucht = []
    with session_scope() as session:
        for l in session.scalars(select(Loipe).where(Loipe.active)):
            if args.region and l.gebiet.region.slug not in args.region:
                continue
            if l.verlauf or l.lat is None or not l.laenge_km:
                continue
            gesucht.append({"schluessel": f"{l.quelle.key}\t{l.source_key}", "gruppe": l.quelle.key,
                            "start": (l.lat, l.lon), "laenge_km": l.laenge_km})
    treffer = osmstrecke.zuordnen(gesucht, netze)
    log.info("%d Loipen gesucht, %d eindeutig zugeordnet", len(gesucht), len(treffer))

    alt = json.loads(ZIEL.read_text(encoding="utf-8")) if ZIEL.exists() else {}
    strecken = alt.get("strecken") or {}
    heute = date.today().isoformat()
    for s, i in treffer.items():
        quelle, key = s.split("\t", 1)
        strecken.setdefault(quelle, {})[key] = {**osmstrecke.eintrag(netze[i]), "geprueft_am": heute}
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(json.dumps({
        "hinweis": "Streckenverlauf aus OpenStreetMap ohne Namen, nach Lage und Laenge zugeordnet (loipen/osmstrecke.py), erzeugt von "
                   "scripts/osm_strecken.py. ODbL 1.0, © OpenStreetMap-Mitwirkende. Nicht von Hand aendern.",
        "strecken": {q: dict(sorted(v.items())) for q, v in sorted(strecken.items())}},
        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    je_quelle: dict[str, int] = {}
    for s in treffer:
        je_quelle[s.split("\t")[0]] = je_quelle.get(s.split("\t")[0], 0) + 1
    print(f"{len(gesucht)} Loipen gesucht, {len(treffer)} zugeordnet: {je_quelle} -> {ZIEL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
