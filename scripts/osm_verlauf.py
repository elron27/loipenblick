"""D28: OpenStreetMap entlang der Loipenstrecken auswerten (Regeln: loipen/osmverlauf.py).

Ernte und Auswertung getrennt, damit die Regeln ohne neuen Download angepasst werden koennen:

    python scripts/osm_verlauf.py ernte --seite .stamm/site [--auszug deutschland] --roh .osm-roh
        (Workflow "Stammdaten", Auftrag "osm-verlauf"; braucht das Paket osmium)
        Laedt den Auszug vom GWDG-Spiegel, filtert nordische Pisten, Parkplaetze, Bahnhoefe und Seilbahnstationen und legt alles,
        was naeher als rund 1 km an einer Loipe liegt, als <auszug>.json.gz ab (Artefakt "osm-roh" des Laufs).

    python scripts/osm_verlauf.py overpass --seite <site> --roh <ordner> --quelle salzburger-sportwelt [--quelle ...]
        Dasselbe fuer einzelne Quellen ueber einen oeffentlichen Overpass-Server, ohne den Europa-Auszug (32 GB). Fragt nur
        Loipen mit Luecke ab, nacheinander in kleinen Paketen; fertige Pakete liegen im Ordner und werden nicht wiederholt.

    python scripts/osm_verlauf.py auswerten --seite <site> --roh <ordner>
        Schreibt config/stammdaten/osm-verlauf.yaml und ergaenzt die Parkplaetze in config/osm/<region>.yaml. Beruecksichtigt nur
        Loipen, denen das Feld auf der Seite noch fehlt. Braucht die Datenbank, aus der die Seite gebaut wurde (Quellenschluessel).
"""

import argparse
import gzip
import hashlib
import json
import logging
import math
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from array import array
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen import osm, osmverlauf  # noqa: E402
from loipen.pflichtfelder import parkplatz_ok  # noqa: E402

log = logging.getLogger("osm_verlauf")
# Spiegel der GWDG (robots.txt erlaubt alles). download.geofabrik.de selbst sperrt die .osm.pbf seit Dezember 2026 fuer
# alle ausser pyosmium und ist von GitHub-Runnern aus nicht erreichbar. Den Spiegel gibt es nur fuer Deutschland (5 GB) und
# ganz Europa (32 GB); "europa" deckt die Alpenlaender ab, passt aber nicht auf einen GitHub-Runner.
SPIEGEL = "https://ftp5.gwdg.de/pub/misc/openstreetmap/download.geofabrik.de/"
AUSZUEGE = {"deutschland": SPIEGEL + "germany-latest.osm.pbf", "europa": SPIEGEL + "europe-latest.osm.pbf"}
FILTER = (("piste:type", "nordic"), ("amenity", "parking"), ("aerialway", "station"), ("railway", "station"), ("railway", "halt"))
UMKREIS_ZELLEN = 2      # Rasterzellen (loipen/osmverlauf.py) rund um jeden Streckenpunkt
PARK_TAGS = ("amenity", "name", "access", "fee", "parking", "capacity")
WEG_TAGS = ("piste:type", "piste:grooming", "piste:difficulty", "lit", "piste:lit", "name", "piste:name")
ORT_TAGS = ("aerialway", "railway", "name")
OVERPASS = "https://overpass.private.coffee/api/interpreter"    # am 24.12.2026 aus der Cloud erreichbar, ebenso maps.mail.ru
OVERPASS_KACHEL = 0.05  # Kantenlaenge in Grad
OVERPASS_PAKET = 12     # Kacheln je Abfrage
OVERPASS_PAUSE_S = 3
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
    """Parkplaetze, nordische Wege und Stationen, soweit sie in den Zellen liegen.

    Zwei Durchgaenge statt aller Knotenlagen im Speicher: erst die passenden Wege mit ihren Knotennummern, dann nur deren
    Knoten und die passenden Einzelpunkte."""
    import osmium

    roh: dict = {"parkplaetze": [], "wege": [], "orte": []}

    def eintragen(oid: str, tags: dict, lat: float, lon: float) -> None:
        if osmverlauf._zelle((lat, lon)) not in zellen:
            return
        eintrag = {"id": oid, "lat": round(lat, 6), "lon": round(lon, 6)}
        if tags.get("amenity") == "parking":
            roh["parkplaetze"].append({**eintrag, "tags": {k: tags[k] for k in PARK_TAGS if k in tags}})
        elif tags.get("name"):
            roh["orte"].append({**eintrag, "tags": {k: tags[k] for k in ORT_TAGS if k in tags}})

    wege = []
    knoten = osmium.IdTracker()
    for w in osmium.FileProcessor(str(pfad), osmium.osm.WAY).with_filter(osmium.filter.TagFilter(*FILTER)):
        nummern = array("q", (n.ref for n in w.nodes))
        wege.append((w.id, {k: v for k, v in w.tags if k in PARK_TAGS + WEG_TAGS + ORT_TAGS}, nummern))
        for nr in nummern:
            knoten.add_node(nr)
    log.info("%d Wege gelesen", len(wege))
    # nur Knoten im Rahmen um die Loipen merken: sonst reicht der Speicher fuer den Europa-Auszug nicht
    rand = 0.1
    sued, nord = min(y for y, _ in zellen) * osmverlauf.ZELLE - rand, max(y for y, _ in zellen) * osmverlauf.ZELLE + rand
    west, ost = min(x for _, x in zellen) * osmverlauf.ZELLE - rand, max(x for _, x in zellen) * osmverlauf.ZELLE + rand
    lage: dict[int, tuple[float, float]] = {}
    for n in osmium.FileProcessor(str(pfad), osmium.osm.NODE).with_filter(knoten.id_filter()):
        if sued <= n.location.lat <= nord and west <= n.location.lon <= ost:
            lage[n.id] = (round(n.location.lat, 5), round(n.location.lon, 5))
    for n in osmium.FileProcessor(str(pfad), osmium.osm.NODE).with_filter(osmium.filter.TagFilter(*FILTER)):
        eintragen(f"node/{n.id}", dict(n.tags), n.location.lat, n.location.lon)
    for wid, tags, nummern in wege:
        punkte = [lage[nr] for nr in nummern if nr in lage]
        if tags.get("piste:type") == "nordic":
            if len(punkte) >= 2 and any(osmverlauf._zelle(p) in zellen for p in punkte):
                roh["wege"].append({"id": f"way/{wid}", "tags": {k: tags[k] for k in WEG_TAGS if k in tags}, "linie": [list(p) for p in punkte]})
        elif punkte:
            eintragen(f"way/{wid}", tags, sum(p[0] for p in punkte) / len(punkte), sum(p[1] for p in punkte) / len(punkte))
    return roh


def ernte(args) -> int:
    zellen = zellen_der_loipen(args.seite)
    log.info("%d Rasterzellen um die Loipen", len(zellen))
    args.roh.mkdir(parents=True, exist_ok=True)
    fehler = []
    for name in args.auszug or ["deutschland"]:
        voll = args.pbf or args.roh / f"{name}.osm.pbf"
        if not args.pbf:
            try:
                subprocess.run(["curl", "-sSfL", "--retry", "4", "--retry-all-errors", "--retry-delay", "20", "--connect-timeout", "30",
                                "-A", os.environ.get("LOIPEN_USER_AGENT") or "LoipenBot/0.1", "-o", str(voll), AUSZUEGE[name]], check=True)
            except subprocess.CalledProcessError as e:
                log.error("%s: %s", name, e)
                fehler.append(name)
                voll.unlink(missing_ok=True)
                continue
        roh = lies_pbf(voll, zellen)
        if not args.pbf:
            voll.unlink()
        with gzip.open(args.roh / f"{name}.json.gz", "wt", encoding="utf-8") as f:
            json.dump(roh, f, ensure_ascii=False, separators=(",", ":"))
        print(f"{name}: {len(roh['parkplaetze'])} Parkplätze, {len(roh['wege'])} nordische Wege, {len(roh['orte'])} Stationen", flush=True)
    if fehler:
        print(f"nicht geladen: {', '.join(fehler)}")
    return 1 if fehler else 0


def kacheln(punkte: list[tuple[float, float]], rand: float = 0.014) -> set[tuple[int, int]]:
    """Rasterkacheln (Suedwestecke in Schritten von OVERPASS_KACHEL Grad), die alle Punkte samt rund 1 km Rand abdecken."""
    return {(math.floor((lat + dy) / OVERPASS_KACHEL), math.floor((lon + dx) / OVERPASS_KACHEL))
            for lat, lon in punkte for dy in (-rand, 0, rand) for dx in (-rand, 0, rand)}


def overpass_abfrage(paket: list[tuple[int, int]]) -> str:
    """Parkplaetze und nordische Wege in den Kacheln."""
    k = OVERPASS_KACHEL
    boxen = [f"({y * k:.2f},{x * k:.2f},{(y + 1) * k:.2f},{(x + 1) * k:.2f})" for y, x in paket]
    parken = "".join(f'nwr["amenity"="parking"]{b};' for b in boxen)
    wege = "".join(f'way["piste:type"="nordic"]{b};' for b in boxen)
    return f"[out:json][timeout:90];({parken});out tags center;({wege});out tags geom;"


def lies_overpass(elemente: list[dict]) -> dict:
    """Overpass-Antwort in dieselbe Form wie lies_pbf (ohne Stationen)."""
    parken, wege = {}, {}
    for e in elemente:
        tags, oid = e.get("tags") or {}, f"{e['type']}/{e['id']}"
        if tags.get("amenity") == "parking":
            ort = e.get("center") or e
            if "lat" in ort:
                parken[oid] = {"id": oid, "lat": round(ort["lat"], 6), "lon": round(ort["lon"], 6),
                               "tags": {k: tags[k] for k in PARK_TAGS if k in tags}}
        elif tags.get("piste:type") == "nordic":
            linie = [[round(p["lat"], 5), round(p["lon"], 5)] for p in e.get("geometry") or [] if p]
            if len(linie) >= 2:
                wege[oid] = {"id": oid, "tags": {k: tags[k] for k in WEG_TAGS if k in tags}, "linie": linie}
    return {"parkplaetze": list(parken.values()), "wege": list(wege.values()), "orte": []}


def hole_overpass(server: str, abfrage: str, versuche: int = 4) -> list[dict]:
    anfrage = urllib.request.Request(server, urllib.parse.urlencode({"data": abfrage}).encode(),
                                     headers={"User-Agent": os.environ.get("LOIPEN_USER_AGENT") or "LoipenBot/0.1"})
    for versuch in range(versuche):
        try:
            with urllib.request.urlopen(anfrage, timeout=120) as antwort:
                daten = json.load(antwort)
            if "remark" in daten:   # Zeit- oder Speichergrenze: die Liste ist dann unvollstaendig
                raise OSError(daten["remark"])
            return daten["elements"]
        except (OSError, ValueError) as e:
            log.warning("Overpass, Versuch %d: %s", versuch + 1, e)
            time.sleep(15 * (versuch + 1))
    raise SystemExit(f"{server} antwortet nicht, fertige Pakete bleiben im Ordner")


def ernte_overpass(args) -> int:
    schluessel = schluessel_aus_db()
    alle: set[tuple[int, int]] = set()
    for _, _, l, linien in loipen_der_seite(args.seite):
        if schluessel[l["id"]][0] not in (args.quelle or ()):
            continue
        if all(parkplatz_ok(l.get("parken"))) and all(l.get(f) not in (None, "", "unbekannt") for f in osmverlauf.FELDER):
            continue
        punkte = [p for linie in linien for p in osmverlauf.abtasten(linie, 0.5)]
        if l.get("lat") is not None:
            punkte.append((l["lat"], l["lon"]))
        alle |= kacheln(punkte)
    args.roh.mkdir(parents=True, exist_ok=True)
    folge = sorted(alle)
    pakete = [folge[i:i + OVERPASS_PAKET] for i in range(0, len(folge), OVERPASS_PAKET)]
    print(f"{len(folge)} Kacheln, {len(pakete)} Abfragen", flush=True)
    for paket in pakete:
        abfrage = overpass_abfrage(paket)
        datei = args.roh / f"overpass-{hashlib.sha1(abfrage.encode()).hexdigest()[:12]}.json.gz"
        if datei.exists():
            continue
        roh = lies_overpass(hole_overpass(args.server, abfrage))
        with gzip.open(datei, "wt", encoding="utf-8") as f:
            json.dump(roh, f, ensure_ascii=False, separators=(",", ":"))
        time.sleep(OVERPASS_PAUSE_S)
    return 0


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
    # Werte frueherer Laeufe bleiben: die Seite fuehrt sie schon, deshalb tauchen sie unten nicht mehr als Luecke auf
    werte: dict[str, dict] = (yaml.safe_load(ZIEL.read_text(encoding="utf-8")) or {}).get("quellen", {}) if ZIEL.exists() else {}
    neu: dict[str, dict[str, dict[str, dict]]] = {}
    zahl = dict.fromkeys((*osmverlauf.FELDER, "parkplatz", "parkgebuehr"), 0)
    for region, g, l, linien in loipen_der_seite(args.seite):
        if linien:
            w = osmverlauf.werte_auf_der_strecke(linien, wege)
            w = {f: v for f, v in w.items() if f in ("url", "hinweise") or l.get(f) in (None, "", "unbekannt")}
            felder = [f for f in osmverlauf.FELDER if f in w]
            if felder:
                w["hinweise"] = {f: w["hinweise"][f] for f in felder}
                q, sk = schluessel[l["id"]]
                alt = werte.setdefault(q, {}).get(sk, {})
                werte[q][sk] = {**alt, **w, "hinweise": {**alt.get("hinweise", {}), **w["hinweise"]}, "geprueft_am": args.stand}
                for f in felder:
                    zahl[f] += 1
        start = (l["lat"], l["lon"]) if l.get("lat") is not None else None
        if not parkplatz_ok(l.get("parken"))[1] and (p := osmverlauf.parkplatz_mit_gebuehr(linien, start, parken)):
            zahl["parkgebuehr"] += 1
            neu.setdefault(region, {}).setdefault(g["slug"], {})[p["id"]] = p
        if not l.get("parken") or all(p.get("im_gebiet") for p in l["parken"]):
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
    """Haengt neue Parkplaetze an die Gebiete von config/osm/<region>.yaml an; vorhandene bekommen hoechstens eine fehlende Gebuehr."""
    inhalt = yaml.safe_load(datei.read_text(encoding="utf-8")) if datei.exists() else None
    inhalt = inhalt or {"quelle": osm.LIZENZ, "stand": stand, "gebiete": {}}
    for slug, neue in sorted(gebiete.items()):
        g = inhalt["gebiete"].setdefault(slug, {})
        liste = g.setdefault("parkplaetze", [])
        for oid, p in sorted(neue.items()):
            # aeltere Eintraege tragen keine OSM-Nummer: nur dort gilt weniger als 50 m entfernt als gleicher Platz
            gleich = (next((q for q in liste if q.get("id") == oid), None)
                      or next((q for q in liste if not q.get("id") and osm.km((p["lat"], p["lon"]), (q["lat"], q["lon"])) <= 0.05), None))
            if gleich:
                gleich["gebuehr_text"] = gleich.get("gebuehr_text") or p["gebuehr_text"]
            else:
                liste.append({"id": oid, "name": p["name"], "lat": p["lat"], "lon": p["lon"], "gebuehr_text": p["gebuehr_text"],
                              "url": f"https://www.openstreetmap.org/{oid}", "herkunft": "osm"})
    datei.write_text("# D22/D24: erzeugt von scripts/osm_auszug.py und scripts/osm_verlauf.py, nicht von Hand aendern "
                     "(Handangaben in gebiete.yaml)\n" + yaml.safe_dump(inhalt, allow_unicode=True, sort_keys=False), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schritt", choices=("ernte", "overpass", "auswerten"))
    ap.add_argument("--seite", type=Path, required=True)
    ap.add_argument("--roh", type=Path, default=Path(".osm-roh"))
    ap.add_argument("--pbf", type=Path, help="schon geladene Datei statt Download (nur mit einem --auszug)")
    ap.add_argument("--auszug", action="append", choices=list(AUSZUEGE))
    ap.add_argument("--quelle", action="append", help="Quellenschluessel fuer den Schritt overpass (mehrfach)")
    ap.add_argument("--server", default=OVERPASS)
    ap.add_argument("--stand", default=date.today().isoformat())
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    return {"ernte": ernte, "overpass": ernte_overpass, "auswerten": auswerten}[args.schritt](args)


if __name__ == "__main__":
    raise SystemExit(main())
