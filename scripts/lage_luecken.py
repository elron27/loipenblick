"""D28 AK 12: fehlende Lage und fehlenden Streckenverlauf bei vorhandenen Loipen fuellen (keine neuen Loipen).

Drei Schritte, jeder wiederholbar. Reihenfolge laut Stefan (24.12.2026): erst OpenStreetMap, dann nur fuer den Rest loipe.it.

    python scripts/lage_luecken.py luecken --seite /tmp/site --ausgabe .lage/luecken.json
        Loipen ohne Lage oder ohne Streckenverlauf aus der erzeugten Seite (scripts/seite_aus_fixtures.py), mit Schluessel
        (Quelle, source_key) aus der Datenbank, aus der die Seite gebaut wurde.

    python scripts/lage_luecken.py osm --luecken .lage/luecken.json [--hoechstens 2000]
        Sucht je Loipe die OSM-Route ueber die Namenssuche von Waymarked Trails (ein Abruf je 2 s, robots.txt wird beachtet)
        und ordnet sie nur zu, wenn Name, Entfernung zur Gebietsmitte und Laenge passen (loipen/osm.py). Schreibt
        config/stammdaten/osm-strecken.json (ODbL 1.0, (c) OpenStreetMap-Mitwirkende).

    python scripts/lage_luecken.py betreiber --luecken .lage/luecken.json
        Loipen ohne Lage, deren Quelle eine eigene Detailseite je Loipe hat: Startpunkt aus der Seite (loipen/lage_seite.py).
        Schreibt config/stammdaten/betreiber-lage.yaml.

    python scripts/lage_luecken.py bereinige --luecken .lage/luecken.json
        Prueft die Eintraege in osm-strecken.json erneut mit den Regeln unten und entfernt, was nicht besteht.

loipe.it: scripts/lage_loipe_it.py (eigener Schritt, nur Testseite).
"""

import argparse
import json
import logging
import math
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen import osm, osmstrecke  # noqa: E402
from loipen.lage_seite import zahlen_passen  # noqa: E402

log = logging.getLogger("lage_luecken")
UA = "Loipenblick/1.0 (Abgleich fehlender Lagen)"
LAENGE_FAKTOR = 1.4  # enger als im Generator (2): Teilstrecken und Doppelschleifen nicht zuordnen
GEBIET_KM = 12.0  # etwas weiter als beim Abgleich in der Seite (8 km): die Gebietsmitte ist nur eine Naeherung
SUCHE = f"{osm.WMT}/list/search?query={{q}}&limit=15"
DETAILS = f"{osm.WMT}/details/relation/{{id}}"


def luecken_aus_seite(seite: Path) -> list[dict]:
    from sqlalchemy import select

    from loipen.db import session_scope
    from loipen.models import Loipe

    with session_scope() as s:
        schluessel = {l.id: (l.quelle.key, str(l.source_key), l.source_url) for l in s.scalars(select(Loipe))}
    index = json.loads((seite / "daten.json").read_text(encoding="utf-8"))
    zeilen = []
    for r in index["regionen"]:
        daten = json.loads((seite / r["datei"]).read_text(encoding="utf-8"))
        strecken = json.loads((seite / r["strecken"]).read_text(encoding="utf-8")) if r.get("strecken") else {}
        for g in daten["gebiete"]:
            for l in g["loipen"]:
                if l["lat"] is not None and str(l["id"]) in strecken:
                    continue
                q, k, url = schluessel[l["id"]]
                zeilen.append({"id": l["id"], "region": r["slug"], "gebiet": g["slug"], "gebiet_name": g["name"],
                               "gebiet_lat": g["lat"], "gebiet_lon": g["lon"], "name": l["name"], "laenge_km": l.get("laenge_km"),
                               "lat": l["lat"], "lon": l["lon"], "hat_strecke": str(l["id"]) in strecken,
                               "quelle_key": q, "source_key": k, "source_url": url, "quelle": (l.get("quelle") or {}).get("name")})
    return zeilen


def suchname(name: str) -> str:
    """Loipenname ohne Laengen, Technik-Zusaetze und Klammern fuer die Namenssuche."""
    n = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", name)
    n = re.sub(r"\d+(?:[,.]\d+)?\s*km\b", " ", n, flags=re.I)
    n = re.sub(r"\b(klassisch|skating|skatingloipe|nachtloipe|classic|skate|freistil|cl|sk)\b", " ", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip(" -–:,")


def passt(zeile: dict, route: dict) -> float | None:
    """Gueteziffer (Namenswert) der Route fuer die Loipe oder None, wenn Name, Lage oder Laenge nicht passen."""
    wert = osm.name_wert(zeile["name"], route["namen"], zeile["gebiet_name"])
    if wert < osm.NAME_MIN or zeile["gebiet_lat"] is None:
        return None
    if not any(zahlen_passen(zeile["name"], n) for n in route["namen"]):
        return None  # "Uebungsgelaende 2" ist nicht "Uebungsgelaende 1"
    if zeile.get("lat") is not None:  # bekannte Startlage: wie osm.strecke_fuer hoechstens 1,5 km
        if osm._abstand_zur_linie((zeile["lat"], zeile["lon"]), route["linien"]) > osm.STRECKE_NAH_KM:
            return None
    elif osm._abstand_zur_linie((zeile["gebiet_lat"], zeile["gebiet_lon"]), route["linien"]) > GEBIET_KM:
        return None
    if zeile.get("laenge_km") and route["laenge_km"]:
        v = route["laenge_km"] / zeile["laenge_km"]
        if not 1 / LAENGE_FAKTOR <= v <= LAENGE_FAKTOR:
            return None
    return wert


def wahl(zeile: dict, routen: list[dict]) -> dict | None:
    """Beste Route; bei zwei gleich guten, verschieden gelegenen Routen wird nicht geraten."""
    gut = sorted(((passt(zeile, r), osm._abstand_zur_linie((zeile["gebiet_lat"], zeile["gebiet_lon"]), r["linien"]), r)
                  for r in routen), key=lambda t: (t[0] is None, -(t[0] or 0), t[1]))
    gut = [t for t in gut if t[0] is not None]
    if not gut:
        return None
    if len(gut) > 1 and gut[1][0] == gut[0][0] and gut[1][1] - gut[0][1] < 1.0 \
            and osm.km(tuple(gut[0][2]["linien"][0][0]), tuple(gut[1][2]["linien"][0][0])) > 1.0:
        return None
    return gut[0][2]


def osm_schritt(args) -> int:
    from loipen.fetcher import HoeflicherFetcher

    zeilen = [z for z in json.loads(Path(args.luecken).read_text(encoding="utf-8")) if not z["hat_strecke"]]
    ziel = ROOT / "config" / "stammdaten" / osmstrecke.DATEI
    bestand = json.loads(ziel.read_text(encoding="utf-8"))
    vorhanden = {(q, k) for q, e in bestand["strecken"].items() for k in e}
    fetcher = HoeflicherFetcher(UA, delay_s=args.abstand)
    cache: dict[int, dict | None] = {}
    heute, neu, versucht = date.today().isoformat(), 0, 0
    for z in zeilen[:args.hoechstens]:
        if (z["quelle_key"], z["source_key"]) in vorhanden:
            continue
        q = suchname(z["name"])
        if len(q) < 4:
            continue
        versucht += 1
        try:
            treffer = json.loads(fetcher.get(SUCHE.format(q=quote(q)))).get("results") or []
        except Exception as e:  # eine Suche darf den Lauf nie beenden
            log.warning("Suche %r: %s", q, e)
            continue
        routen = []
        for t in treffer:
            if t.get("type") != "relation" or t.get("group") != osm.WMT_GRUPPE_NORDISCH or not t.get("name"):
                continue
            if osm.name_wert(z["name"], [t["name"]], z["gebiet_name"]) < osm.NAME_MIN:
                continue  # Geometrie nur holen, wenn der Name passt
            if t["id"] not in cache:
                try:
                    cache[t["id"]] = osm.wmt_route(fetcher.get(DETAILS.format(id=t["id"])))
                except Exception as e:
                    log.warning("Route %s: %s", t["id"], e)
                    cache[t["id"]] = None
            if cache[t["id"]]:
                routen.append(cache[t["id"]])
        r = wahl(z, routen)
        if r:
            e = osmstrecke.eintrag({"ids": [r["id"]], "linien": r["linien"], "laenge_km": r["laenge_km"]})
            e.update(name=r["namen"][0], geprueft_am=heute)
            bestand["strecken"].setdefault(z["quelle_key"], {})[z["source_key"]] = e
            neu += 1
            log.info("%s -> %s (%s)", z["name"], r["id"], r["namen"][0])
        if versucht % 50 == 0:
            ziel.write_text(json.dumps(bestand, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    ziel.write_text(json.dumps(bestand, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{versucht} Loipen gesucht, {neu} Strecken zugeordnet")
    return 0


def bereinige_schritt(args) -> int:
    """Wendet passt() auf bestehende Eintraege an und laesst eine Route nur der best passenden Loipe je Quelle
    (Klassisch/Skating derselben Loipe teilen sich eine Route)."""
    zeilen = {(z["quelle_key"], z["source_key"]): z for z in json.loads(Path(args.luecken).read_text(encoding="utf-8"))}
    ziel = ROOT / "config" / "stammdaten" / osmstrecke.DATEI
    bestand = json.loads(ziel.read_text(encoding="utf-8"))
    bewertet: dict[tuple[str, str], list] = {}
    entfernt = 0
    for q, eintraege in bestand["strecken"].items():
        for k in list(eintraege):
            z, e = zeilen.get((q, k)), eintraege[k]
            if z is None or not e.get("name"):
                continue  # Altbestand (ohne Namen) bleibt
            route = {"namen": [e["name"]], "linien": e["linien"], "laenge_km": e["laenge_km"]}
            wert = passt(z, route)
            if wert is None:
                del eintraege[k]
                entfernt += 1
                log.info("entfernt: %s (%s)", z["name"], e["name"])
                continue
            abw = abs(math.log(e["laenge_km"] / z["laenge_km"])) if z.get("laenge_km") and e["laenge_km"] else 0.0
            bewertet.setdefault((q, e["osm"][0]), []).append((-wert, abw, suchname(z["name"]).lower(), k))
    for (q, _), liste in bewertet.items():
        if len({x[2] for x in liste}) > 1:
            liste.sort()
            for x in liste:
                if x[2] != liste[0][2]:
                    del bestand["strecken"][q][x[3]]
                    entfernt += 1
                    log.info("entfernt (Route schon besser vergeben): %s", x[3])
    ziel.write_text(json.dumps(bestand, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{entfernt} Eintraege entfernt")
    return 0


def betreiber_schritt(args) -> int:
    import yaml

    from loipen.fetcher import HoeflicherFetcher
    from loipen.lage_seite import start_von_seite

    zeilen = [z for z in json.loads(Path(args.luecken).read_text(encoding="utf-8"))
              if z["lat"] is None and not z["hat_strecke"] and z.get("gebiet_lat") is not None]
    je_url: dict[str, int] = {}
    for z in zeilen:
        je_url[z["source_url"]] = je_url.get(z["source_url"], 0) + 1
    ziel = ROOT / "config" / "stammdaten" / "betreiber-lage.yaml"
    daten = yaml.safe_load(ziel.read_text(encoding="utf-8")) if ziel.exists() else {}
    daten = daten or {"herkunft": "quelle", "quellen": {}}
    fetcher = HoeflicherFetcher(UA, delay_s=args.abstand)
    heute, neu, gelesen = date.today().isoformat(), 0, 0
    for z in zeilen:
        if je_url[z["source_url"]] != 1 or not z["source_url"].startswith("http") or " " in z["source_url"]:
            continue  # die Seite gehoert nicht nur dieser Loipe (Liste, Gebietsseite): kein Beleg
        if "myswitzerland" in z["source_url"]:
            continue
        gelesen += 1
        try:
            p = start_von_seite(fetcher.get(z["source_url"]))
        except Exception as e:
            log.warning("%s: %s", z["source_url"], e)
            continue
        if p is None:
            continue
        abstand = osm.km(p, (z["gebiet_lat"], z["gebiet_lon"]))
        if abstand > args.umkreis_km:
            log.warning("%s: Ort %s liegt %.0f km von der Gebietsmitte, verworfen", z["name"], p, abstand)
            continue
        daten["quellen"].setdefault(z["quelle_key"], {})[z["source_key"]] = {
            "lat": p[0], "lon": p[1], "url": z["source_url"], "geprueft_am": heute}
        neu += 1
        log.info("%s -> %s", z["name"], p)
    # Derselbe Punkt bei mehreren Loipen einer Quelle ist der Ort der Seite, nicht der Start der Loipe: verwerfen
    je_punkt: dict[tuple, list] = {}
    for q, eintraege in daten["quellen"].items():
        for k, e in eintraege.items():
            je_punkt.setdefault((q, e["lat"], e["lon"]), []).append(k)
    for (q, _, _), keys in je_punkt.items():
        if len(keys) > 1:
            for k in keys:
                del daten["quellen"][q][k]
            neu -= len(keys)
            log.warning("%d Loipen von %s melden denselben Punkt, verworfen", len(keys), q)
    daten["quellen"] = {q: e for q, e in daten["quellen"].items() if e}
    kopf = ("# D28 AK 12: Startpunkt aus der Detailseite des Betreibers (JSON-LD geo), erzeugt von scripts/lage_luecken.py betreiber.\n"
            "# Nur Fakten. Handangaben gehoeren nach config/stammdaten/hand.yaml.\n")
    ziel.write_text(kopf + yaml.safe_dump(daten, allow_unicode=True, sort_keys=True), encoding="utf-8")
    print(f"{gelesen} Detailseiten gelesen, {neu} Startpunkte")
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("luecken")
    a.add_argument("--seite", type=Path, required=True)
    a.add_argument("--ausgabe", type=Path, required=True)
    b = sub.add_parser("osm")
    b.add_argument("--luecken", required=True)
    b.add_argument("--hoechstens", type=int, default=5000)
    b.add_argument("--abstand", type=float, default=2.0)
    c = sub.add_parser("betreiber")
    c.add_argument("--luecken", required=True)
    c.add_argument("--abstand", type=float, default=3.0)
    c.add_argument("--umkreis-km", type=float, default=30.0)
    d = sub.add_parser("bereinige")
    d.add_argument("--luecken", required=True)
    args = ap.parse_args()
    if args.cmd == "bereinige":
        return bereinige_schritt(args)
    if args.cmd == "betreiber":
        return betreiber_schritt(args)
    if args.cmd == "luecken":
        z = luecken_aus_seite(args.seite)
        args.ausgabe.parent.mkdir(parents=True, exist_ok=True)
        args.ausgabe.write_text(json.dumps(z, ensure_ascii=False), encoding="utf-8")
        print(f"{len(z)} Loipen mit Luecke, davon {sum(1 for x in z if x['lat'] is None)} ohne Lage")
        return 0
    return osm_schritt(args)


if __name__ == "__main__":
    sys.exit(main())
