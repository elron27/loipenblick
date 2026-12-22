"""D28: OpenStreetMap entlang der Loipenstrecken auswerten (Regeln: loipen/osmverlauf.py).

Zwei Schritte, damit die Regeln ohne neuen Download angepasst werden koennen:

    python scripts/osm_verlauf.py ernte --seite .stamm/site --auszug thueringen [--auszug ...] --roh .osm-roh
        (Workflow "Stammdaten", Auftrag "osm-verlauf"; braucht osmium-tool und das Paket osmium)
        Laedt je Auszug die Geofabrik-Datei, filtert nordische Pisten, Parkplaetze, Bahnhoefe und Seilbahnstationen und legt alles,
        was naeher als rund 1 km an einer Loipe liegt, als <auszug>.json.gz ab (Artefakt "osm-roh" des Laufs).

    python scripts/osm_verlauf.py auswerten --seite <site> --roh <ordner>
        Schreibt config/stammdaten/osm-verlauf.yaml und ergaenzt die Parkplaetze in config/osm/<region>.yaml. Beruecksichtigt nur
        Loipen, denen das Feld auf der Seite noch fehlt. Braucht die Datenbank, aus der die Seite gebaut wurde (Quellenschluessel).
"""

import argparse
import gzip
import json
import logging
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen import osm, osmverlauf  # noqa: E402

log = logging.getLogger("osm_verlauf")
GEOFABRIK = "https://download.geofabrik.de/europe/"
AUSZUEGE = {k: GEOFABRIK + v + "-latest.osm.pbf" for k, v in {
    "thueringen": "germany/thueringen", "sachsen": "germany/sachsen", "hessen": "germany/hessen",
    "nordrhein-westfalen": "germany/nordrhein-westfalen", "bayern": "germany/bayern",
    "baden-wuerttemberg": "germany/baden-wuerttemberg", "austria": "austria", "switzerland": "switzerland",
    "liechtenstein": "liechtenstein", "italien-nordost": "italy/nord-est"}.items()}
FILTER = ["w/piste:type=nordic", "nw/amenity=parking", "nw/aerialway=station", "nw/railway=station,halt"]
UMKREIS_ZELLEN = 2      # Rasterzellen (loipen/osmverlauf.py) rund um jeden Streckenpunkt
PARK_TAGS = ("amenity", "name", "access", "fee", "parking", "capacity")
WEG_TAGS = ("piste:type", "piste:grooming", "piste:difficulty", "lit", "piste:lit", "name", "piste:name")
ORT_TAGS = ("aerialway", "railway", "name")
ZIEL = ROOT / "config" / "stammdaten" / "osm-verlauf.yaml"
ZIEL_OSM = ROOT / "config" / "osm"


def loipen_der_seite(site: Path):
    """(Region, Gebiet, Loipe, Streckenlinien [[lat, lon], ...]) aller Loipen einer erzeugten Seite."""
    index = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    for r in index["regionen"]:
        daten = json.loads((site / r["datei"]).read_text(encoding="utf-8"))
        strecken = json.loads((site / r["strecken"]).read_text(encoding="utf-8")) if r.get("strecken") else {}
        for g in daten["gebiete"]:
            for l in g["loipen"]:
                s = strecken.get(str(l["id"])) or []
                linien = s if s and isinstance(s[0][0], list) else [s] if s else []
                yield r["slug"], g, l, [x for x in linien if len(x) >= 2]


# ---------- Ernte (Runner) ----------

def zellen_der_loipen(site: Path) -> set[tuple[int, int]]:
    kern: set[tuple[int, int]] = set()
    for _, g, l, linien in loipen_der_seite(site):
        punkte = [p for linie in linien for p in osmverlauf.abtasten(linie, 0.2)]
        if l.get("lat") is not None:
            punkte.append((l["lat"], l["lon"]))
        elif not punkte and g.get("lat") is not None:
            punkte.append((g["lat"], g["lon"]))
        kern |= {osmverlauf._zelle(p) for p in punkte}
    n = range(-UMKREIS_ZELLEN, UMKREIS_ZELLEN + 1)
    return {(y + dy, x + dx) for y, x in kern for dy in n for dx in n}


def lies_pbf(pfad: Path, zellen: set) -> dict:
    """Parkplaetze, nordische Wege und Stationen aus einer gefilterten Datei, soweit sie in den Zellen liegen."""
    import osmium

    roh: dict = {"parkplaetze": [], "wege": [], "orte": []}

    def tags(o, namen) -> dict:
        return {k: o.tags[k] for k in namen if k in o.tags}

    def punktobjekt(oid: str, o, lat: float, lon: float) -> None:
        if osmverlauf._zelle((lat, lon)) not in zellen:
            return
        eintrag = {"id": oid, "lat": round(lat, 6), "lon": round(lon, 6)}
        if o.tags.get("amenity") == "parking":
            roh["parkplaetze"].append({**eintrag, "tags": tags(o, PARK_TAGS)})
        elif o.tags.get("name"):
            roh["orte"].append({**eintrag, "tags": tags(o, ORT_TAGS)})

    class Sammler(osmium.SimpleHandler):
        def node(self, n):
            if n.tags and n.location.valid():
                punktobjekt(f"node/{n.id}", n, n.location.lat, n.location.lon)

        def way(self, w):
            if not w.tags:
                return
            pkte = [[round(n.location.lat, 5), round(n.location.lon, 5)] for n in w.nodes if n.location.valid()]
            if not pkte:
                return
            if w.tags.get("piste:type") == "nordic":
                if len(pkte) >= 2 and any(osmverlauf._zelle(p) in zellen for p in pkte):
                    roh["wege"].append({"id": f"way/{w.id}", "tags": tags(w, WEG_TAGS), "linie": pkte})
            else:
                punktobjekt(f"way/{w.id}", w, sum(p[0] for p in pkte) / len(pkte), sum(p[1] for p in pkte) / len(pkte))

    Sammler().apply_file(str(pfad), locations=True)
    return roh


def ernte(args) -> int:
    zellen = zellen_der_loipen(args.seite)
    log.info("%d Rasterzellen um die Loipen", len(zellen))
    args.roh.mkdir(parents=True, exist_ok=True)
    fehler = []
    for name in args.auszug or list(AUSZUEGE):
        voll, klein = args.roh / f"{name}.osm.pbf", args.roh / f"{name}-klein.osm.pbf"
        try:
            subprocess.run(["curl", "-4", "-sSfL", "--retry", "4", "--retry-all-errors", "--retry-delay", "20", "--connect-timeout", "30",
                            "-o", str(voll), AUSZUEGE[name]], check=True)
            subprocess.run(["osmium", "tags-filter", "--overwrite", "-o", str(klein), str(voll), *FILTER], check=True)
        except subprocess.CalledProcessError as e:
            log.error("%s: %s", name, e)
            fehler.append(name)
            continue
        finally:
            voll.unlink(missing_ok=True)  # bis 800 MB je Auszug
        roh = lies_pbf(klein, zellen)
        klein.unlink()
        with gzip.open(args.roh / f"{name}.json.gz", "wt", encoding="utf-8") as f:
            json.dump(roh, f, ensure_ascii=False, separators=(",", ":"))
        print(f"{name}: {len(roh['parkplaetze'])} Parkplätze, {len(roh['wege'])} nordische Wege, {len(roh['orte'])} Stationen", flush=True)
    if fehler:
        print(f"nicht geladen: {', '.join(fehler)}")
    return 1 if fehler else 0


# ---------- Auswertung ----------

def lies_roh(ordner: Path) -> dict:
    """Alle Rohdateien zusammen; Grenzobjekte stehen in zwei Auszuegen und zaehlen einmal."""
    alle: dict[str, dict] = {"parkplaetze": {}, "wege": {}, "orte": {}}
    for datei in sorted(ordner.glob("*.json.gz")):
        with gzip.open(datei, "rt", encoding="utf-8") as f:
            for art, liste in json.load(f).items():
                alle[art].update({o["id"]: o for o in liste})
    return {art: list(d.values()) for art, d in alle.items()}


def parkplatz(o: dict) -> dict | None:
    t = o["tags"]
    if (t.get("access") or "").lower() in osm.GESPERRT or t.get("parking") in ("underground", "street_side", "lane"):
        return None
    return {"id": o["id"], "name": t.get("name"), "lat": o["lat"], "lon": o["lon"], "gebuehr_text": osm._gebuehr(t)}


def schluessel_aus_db() -> dict[int, tuple[str, str]]:
    from sqlalchemy import select

    from loipen.db import session_scope
    from loipen.models import Loipe, Quelle

    with session_scope() as s:
        return {i: (k, str(sk)) for i, k, sk in s.execute(select(Loipe.id, Quelle.key, Loipe.source_key).join(Quelle, Quelle.id == Loipe.quelle_id))}


def auswerten(args) -> int:
    roh = lies_roh(args.roh)
    wege = osmverlauf.wege_raster([{**w, "tags": {
        "grooming": w["tags"].get("piste:grooming"), "difficulty": w["tags"].get("piste:difficulty"),
        "lit": w["tags"].get("lit") or w["tags"].get("piste:lit")}} for w in roh["wege"]])
    parken = osmverlauf.Raster()
    for o in roh["parkplaetze"]:
        if p := parkplatz(o):
            parken.lege((p["lat"], p["lon"]), p)
    schluessel = schluessel_aus_db()
    werte: dict[str, dict] = {}
    neu: dict[str, dict[str, dict[str, dict]]] = {}
    zahl = dict.fromkeys((*osmverlauf.FELDER, "parkplatz"), 0)
    for region, g, l, linien in loipen_der_seite(args.seite):
        if linien:
            laengste = max(linien, key=lambda x: osm.laenge_km([x]))
            w = osmverlauf.werte_auf_der_strecke(laengste if len(linien) == 1 else [p for x in linien for p in x], wege)
            w = {f: v for f, v in w.items() if f in ("url", "hinweise") or l.get(f) in (None, "", "unbekannt")}
            felder = [f for f in osmverlauf.FELDER if f in w]
            if felder:
                w["hinweise"] = {f: w["hinweise"][f] for f in felder}
                q, sk = schluessel[l["id"]]
                werte.setdefault(q, {})[sk] = {**w, "geprueft_am": args.stand}
                for f in felder:
                    zahl[f] += 1
        if not l.get("parken") or all(p.get("im_gebiet") for p in l["parken"]):
            start = (l["lat"], l["lon"]) if l.get("lat") is not None else None
            treffer = osmverlauf.parkplaetze_an(linien, start, parken)
            zahl["parkplatz"] += bool(treffer)
            for _, p in treffer:
                neu.setdefault(region, {}).setdefault(g["slug"], {})[p["id"]] = p
    ZIEL.write_text(
        "# D28: Technik, Schwierigkeit und Beleuchtung aus OpenStreetMap-Wegen, die auf der Strecke der Loipe liegen, erzeugt von\n"
        "# scripts/osm_verlauf.py. Nur Fakten, ODbL 1.0, © OpenStreetMap-Mitwirkende. Nicht von Hand aendern.\n"
        + yaml.safe_dump({"herkunft": "osm", "quellen": {q: dict(sorted(v.items())) for q, v in sorted(werte.items())}},
                         allow_unicode=True, sort_keys=False, width=150), encoding="utf-8")
    for region, gebiete in neu.items():
        ergaenze_parkplaetze(ZIEL_OSM / f"{region}.yaml", gebiete, args.stand)
    print(", ".join(f"{k}: {v}" for k, v in zahl.items()))
    return 0


def ergaenze_parkplaetze(datei: Path, gebiete: dict[str, dict[str, dict]], stand: str) -> None:
    """Haengt neue Parkplaetze an die Gebiete von config/osm/<region>.yaml an; vorhandene Eintraege bleiben unveraendert."""
    inhalt = yaml.safe_load(datei.read_text(encoding="utf-8")) if datei.exists() else None
    inhalt = inhalt or {"quelle": osm.LIZENZ, "stand": stand, "gebiete": {}}
    for slug, neue in sorted(gebiete.items()):
        g = inhalt["gebiete"].setdefault(slug, {})
        liste = g.setdefault("parkplaetze", [])
        for oid, p in sorted(neue.items()):
            # aeltere Eintraege tragen keine OSM-Nummer: gleicher Platz = weniger als 50 m entfernt
            if all(q.get("id") != oid and osm.km((p["lat"], p["lon"]), (q["lat"], q["lon"])) > 0.05 for q in liste):
                liste.append({"id": oid, "name": p["name"], "lat": p["lat"], "lon": p["lon"], "gebuehr_text": p["gebuehr_text"],
                              "url": f"https://www.openstreetmap.org/{oid}", "herkunft": "osm"})
    datei.write_text("# D22/D24: erzeugt von scripts/osm_auszug.py und scripts/osm_verlauf.py, nicht von Hand aendern "
                     "(Handangaben in gebiete.yaml)\n" + yaml.safe_dump(inhalt, allow_unicode=True, sort_keys=False), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schritt", choices=("ernte", "auswerten"))
    ap.add_argument("--seite", type=Path, required=True)
    ap.add_argument("--roh", type=Path, default=Path(".osm-roh"))
    ap.add_argument("--auszug", action="append", choices=list(AUSZUEGE))
    ap.add_argument("--stand", default=date.today().isoformat())
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    return ernte(args) if args.schritt == "ernte" else auswerten(args)


if __name__ == "__main__":
    raise SystemExit(main())
