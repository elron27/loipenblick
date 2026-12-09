"""P47: Gebiete ohne Status aus der OSM-Inventur erzeugen (Lage und Laenge, Zustand unbekannt).

Liest docs/inventur/bayern.json (scripts/osm_inventur.py) und schreibt zwischen den Markierungen
"# OSM-LAGE-BEGINN/-ENDE" in config/gebiete.yaml und config/sources.yaml. Ein Loipennetz ist ein Gebiet mit einer
Loipe ("Loipennetz <Ort>"), Zustand unbekannt, nur Testseite. Wiederholbar: der Block wird ersetzt.

    python scripts/osm_lage.py [--min-km 4]

Ausgeschlossen: Landkreise, deren Gebiete andere Threads bearbeiten (Tölz, Garmisch, Allgäu) oder bei denen die
Netzmitte zu weit von unseren Gebietsmitten liegt, obwohl der Wald schon angebunden ist (Regen, Cham, Traunstein).
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from loipen.inventur import ABDECKUNG_KM, km  # noqa: E402

AUSGESCHLOSSEN = {"Landkreis Bad Tölz-Wolfratshausen", "Landkreis Garmisch-Partenkirchen", "Landkreis Oberallgäu",
                  "Landkreis Lindau", "Landkreis Ostallgäu", "Landkreis Unterallgäu", "ausserhalb", "Landkreis Regen",
                  "Landkreis Cham", "Landkreis Traunstein", "Landkreis Berchtesgadener Land",
                  "Landkreis Freyung-Grafenau", "Landkreis Wunsiedel im Fichtelgebirge", "Landkreis Tirschenreuth"}
REGIONEN = {
    "osm-rhoen": ("Rhön (Bayern)", ["Landkreis Rhön-Grabfeld", "Landkreis Bad Kissingen"]),
    "osm-frankenwald": ("Frankenwald und Obermain", ["Landkreis Kronach", "Landkreis Hof", "Landkreis Coburg",
                                                      "Landkreis Kulmbach"]),
    "osm-franken": ("Frankenalb und Mittelfranken", ["Landkreis Nürnberger Land", "Landkreis Roth", "Landkreis Bayreuth",
                                                      "Landkreis Forchheim", "Landkreis Weißenburg-Gunzenhausen"]),
    "osm-spessart": ("Spessart", ["Landkreis Main-Spessart"]),
    "osm-oberpfalz": ("Oberpfalz", ["Landkreis Neumarkt in der Oberpfalz", "Landkreis Neustadt an der Waldnaab",
                                    "Landkreis Amberg-Sulzbach", "Weiden in der Oberpfalz"]),
    "osm-miesbacher-land": ("Miesbacher Land", ["Landkreis Miesbach"]),
    "osm-rosenheimer-land": ("Rosenheimer Land", ["Landkreis Rosenheim", "Rosenheim"]),
    "osm-voralpenland": ("Voralpenland und Schwaben", ["Landkreis Weilheim-Schongau", "Landkreis Landsberg am Lech",
                                                       "Landkreis München", "Landkreis Ebersberg", "Landkreis Donau-Ries",
                                                       "Landkreis Günzburg"]),
}
BEGINN, ENDE = "# OSM-LAGE-BEGINN", "# OSM-LAGE-ENDE"


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.replace("ß", "ss")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def block_ersetzen(text: str, neu: str, vor: str | None = None) -> str:
    muster = re.compile(re.escape(BEGINN) + r".*?" + re.escape(ENDE) + r"\n", re.S)
    block = f"{BEGINN}\n{neu}{ENDE}\n"
    if muster.search(text):
        return muster.sub(lambda _: block, text)
    if vor:
        i = text.index(vor) + 1
        return text[:i] + block + text[i:]
    return text.rstrip("\n") + "\n" + block


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-km", type=float, default=4.0)
    args = ap.parse_args()
    netze = json.loads((ROOT / "docs" / "inventur" / "bayern.json").read_text(encoding="utf-8"))
    gebiete_text = (ROOT / "config" / "gebiete.yaml").read_text(encoding="utf-8")
    # eigene Gebiete ohne den alten OSM-Block, damit ein neuer Lauf nicht gegen sich selbst abgleicht
    ohne = re.sub(re.escape(BEGINN) + r".*?" + re.escape(ENDE) + r"\n", "", gebiete_text, flags=re.S)
    ohne = re.sub(r"# OSM-GEBIETE-BEGINN.*?# OSM-GEBIETE-ENDE\n", "", ohne, flags=re.S)
    eigene = [(g["lat"], g["lon"]) for g in yaml.safe_load(ohne)["gebiete"] if g.get("lat") is not None]
    land = {k: (rs, n) for rs, (n, ks) in REGIONEN.items() for k in ks}
    auswahl = []
    for n in sorted(netze, key=lambda n: -n["laenge_km"]):
        if n["kreis"] in AUSGESCHLOSSEN or n["kreis"] not in land or n["laenge_km"] < args.min_km or not n["ort"] or not n.get("hoehe_m"):
            continue
        if min(km((n["lat"], n["lon"]), p) for p in eigene) <= ABDECKUNG_KM:
            continue
        auswahl.append(n)
    benutzt, regionen, gebiete, loipen = set(), [], [], []
    for n in auswahl:
        rs = land[n["kreis"]][0]
        s = "osm-" + slug(n["ort"])
        while s in benutzt:
            s += "-2"
        benutzt.add(s)
        url = f"https://www.openstreetmap.org/#map=14/{n['lat']}/{n['lon']}"
        gebiete.append(f"- slug: {s}\n  name: {n['ort']} (Loipennetz aus OpenStreetMap)\n  region: {rs}\n"
                       f"  hoehe_m: {n['hoehe_m']}\n  lat: {n['lat']}\n  lon: {n['lon']}\n  tourist_url: {url}\n")
        # D28: Pflichtfelder aus den OSM-Tags und dem Verlauf (loipen/inventur.py netz_attribute), nur was belegt ist
        extra = f"technik: {n.get('technik') or 'unbekannt'}, "
        if n.get("schwierigkeit"):
            extra += f"schwierigkeit: {n['schwierigkeit']}, "
        if n.get("nachtloipe") is not None:
            extra += f"nachtloipe: {str(n['nachtloipe']).lower()}, "
        if n.get("rundkurs") is not None:
            extra += f"rundkurs: {str(n['rundkurs']).lower()}, "
        if n.get("start"):
            extra += f"lat: {n['start'][0]}, lon: {n['start'][1]}, "
        loipen.append(f"        - {{key: {s}, gebiet: {s}, name: \"Loipennetz {n['ort']}\", laenge_km: {n['laenge_km']}, "
                      f"{extra}url: \"{url}\", startpunkt: \"{n['kreis']}\", "
                      f"hinweis: \"Lage aus OpenStreetMap, Zustand unbekannt; nicht jede Spur wird gespurt. "
                      f"Technik, Schwierigkeit, Beleuchtung, Rundkurs und Start aus OSM-Tags und Verlauf berechnet\"}}")
    for rs, (name, _) in REGIONEN.items():
        if any(g.split("region: ")[1].split("\n")[0] == rs for g in gebiete):
            regionen.append(f"- slug: {rs}\n  name: {name}\n  land: DE\n  bundesland: Bayern\n")
    t = block_ersetzen(ohne, "".join(regionen), vor="\ngebiete:\n")
    # gebiete: ist der letzte Schluessel; ein zweiter Block am Dateiende
    t = block_ersetzen_ende(t, "".join(gebiete))
    (ROOT / "config" / "gebiete.yaml").write_text(t, encoding="utf-8")
    quellen = (ROOT / "config" / "sources.yaml").read_text(encoding="utf-8")
    kopf = ("  - key: osm-lage-bayern\n    adapter: handloipen\n    name: Loipennetze aus OpenStreetMap (Bayern, Lage ohne Status)\n"
            "    base_url: https://www.openstreetmap.org\n    art: portal\n    rang: 9\n"
            "    nutzung: {robots: erlaubt, robots_geprueft: 2026-12-02, nutzungsbedingungen_geprueft: 2026-12-02, erlaubnis: nur_test,\n"
            "              hinweis: \"OSM-Inventur 02.12.2026 (ODbL, © OpenStreetMap-Mitwirkende), kein Abruf\"}\n"
            "    zeitplan:\n      saison_uhrzeiten: [7]\n      nebensaison_uhrzeiten: [7]\n    config:\n"
            f"      default_gebiet: {next(iter(benutzt))}\n      loipen:\n")
    q = block_ersetzen(quellen, kopf + "\n".join(loipen) + "\n")
    (ROOT / "config" / "sources.yaml").write_text(q, encoding="utf-8")
    print(f"{len(auswahl)} Loipennetze, {sum(n['laenge_km'] for n in auswahl):.0f} km, {len(regionen)} Regionen")
    return 0


def block_ersetzen_ende(text: str, neu: str) -> str:
    muster = re.compile(r"# OSM-GEBIETE-BEGINN.*?# OSM-GEBIETE-ENDE\n", re.S)
    block = f"# OSM-GEBIETE-BEGINN\n{neu}# OSM-GEBIETE-ENDE\n"
    if muster.search(text):
        return muster.sub(lambda _: block, text)
    return text.rstrip("\n") + "\n" + block


if __name__ == "__main__":
    raise SystemExit(main())
