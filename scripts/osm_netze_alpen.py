"""P85: Loipennetze im Alpenraum ohne Betreibermeldung aus docs/inventur/alpen.json in die Konfiguration schreiben.

    python scripts/osm_netze_alpen.py

Schreibt zwischen den Markierungen "# OSM-ALPEN-BEGINN/-ENDE" in config/gebiete.yaml (ein Gebiet je Netz) und
config/sources.yaml (Quelle osm-lage-alpen, Adapter handloipen). Wiederholbar: der Block wird ersetzt. Ein Netz entfaellt, indem man
es aus alpen.json loescht, zum Beispiel sobald ein Betreiber den Zustand meldet. Die Strecken stehen unter demselben
Schluessel in config/stammdaten/osm-strecken-alpen.json; Eintraege ohne Loipe bleiben dort ohne Wirkung.

alpen.json entstand am 24.12.2026 aus dem OSM-Auszug fuer Europa: Wege mit piste:type=nordic (praepariert getaggt oder als
Loipe benannt), zu Netzen gefasst wie in loipen/inventur.py, nur Netze ohne bekannten Loipenpunkt im Umkreis von 2,5 km,
danach von Hand gegen unsere Gebiete gesichtet. Hoehe aus dem Copernicus-Hoehenmodell.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BEGINN, ENDE = "# OSM-ALPEN-BEGINN", "# OSM-ALPEN-ENDE"
GRENZE = {
    "AT": "Österreich: Vignettenpflicht auf Autobahnen und Schnellstraßen, einzelne Strecken mit eigener Maut.",
    "CH": "Schweiz: Autobahnvignette Pflicht (40 CHF, auch als E-Vignette), Anfahrt meist über Österreich mit Vignette; "
          "Ausweis mitnehmen, an der Grenze gelten Zollregeln.",
    "IT": "Italien: Anfahrt über Österreich mit Vignette (A12/A13) und Brenner-Maut, in Italien Autobahnmaut (A22); "
          "Winterausrüstung vom 15.11. bis 15.4. Pflicht.",
}
HINWEIS = ("Lage und Strecke aus OpenStreetMap, Zustand unbekannt; nicht jede Spur wird gespurt. "
           "Technik, Schwierigkeit und Start aus OSM-Tags und Verlauf")
KOPF = """  - key: osm-lage-alpen
    adapter: handloipen
    name: Loipennetze aus OpenStreetMap (Alpenraum, Lage ohne Status)
    base_url: https://www.openstreetmap.org
    art: portal
    rang: 9
    nutzung: {robots: erlaubt, robots_geprueft: 2026-12-24, nutzungsbedingungen_geprueft: 2026-12-24, erlaubnis: ausstehend,
              hinweis: "OSM-Auszug 24.12.2026 (ODbL, © OpenStreetMap-Mitwirkende), kein Abruf"}
    zeitplan:
      saison_uhrzeiten: [7]
      nebensaison_uhrzeiten: [7]
    config:
      offen_beleg: pflicht   # nennt nie einen Zustand
"""


def karte(n: dict) -> str:
    return f"https://www.openstreetmap.org/#map=14/{n['lat']}/{n['lon']}"


def gebiet(n: dict) -> str:
    t = (f"- slug: {n['slug']}\n  name: {n['ort']}\n  hoehe_m: {n['hoehe_m']}\n  region: {n['region']}\n  lat: {n['lat']}\n"
         f"  lon: {n['lon']}\n  tourist_url: {karte(n)}\n  grenzinfo: '{GRENZE[n['land']]}'\n")
    if n.get("ort_it"):
        t += f"  namen: {{it: {n['ort_it']}}}\n"
    if g := n.get("loipengebuehr"):
        t += f"  loipengebuehr:\n    eur: {g['eur']}\n    text: '{g['text']}'\n    geprueft_am: {g['geprueft_am']}\n"
    if s := n.get("station"):
        t += (f"  wetterstation:\n    id: '{s['id']}'\n    name: {s['name']}\n    dienst: geosphere\n    hoehe_m: {s['hoehe_m']}\n")
    return t


def loipe(n: dict) -> str:
    felder = [f"key: {n['slug']}", f"gebiet: {n['slug']}", f'name: "Loipennetz {n["ort"]}"', f"laenge_km: {n['laenge_km']}",
              f"technik: {n.get('technik') or 'unbekannt'}"]
    if n.get("schwierigkeit"):
        felder.append(f"schwierigkeit: {n['schwierigkeit']}")
    for f in ("nachtloipe", "rundkurs"):
        if n.get(f) is not None:
            felder.append(f"{f}: {str(n[f]).lower()}")
    felder += [f"lat: {n['start'][0]}", f"lon: {n['start'][1]}", f'url: "{karte(n)}"', f'hinweis: "{HINWEIS}"']
    return "        - {" + ", ".join(felder) + "}\n"


def einsetzen(text: str, neu: str, vor: str) -> str:
    """Ersetzt den Block; fehlt er, steht er vor der Zeile `vor`."""
    ohne = re.sub(re.escape(BEGINN) + r"\n.*?" + re.escape(ENDE) + r"\n", "", text, flags=re.S)
    i = ohne.index(vor)
    return ohne[:i] + f"{BEGINN}\n{neu}{ENDE}\n" + ohne[i:]


def main() -> int:
    netze = json.loads((ROOT / "docs" / "inventur" / "alpen.json").read_text(encoding="utf-8"))["netze"]
    for datei, neu, vor in (
        ("gebiete.yaml", "".join(gebiet(n) for n in netze), "# OSM-GEBIETE-BEGINN\n"),
        ("sources.yaml", KOPF + f"      default_gebiet: {netze[0]['slug']}\n      loipen:\n" + "".join(loipe(n) for n in netze),
         "# OSM-LAGE-BEGINN\n"),
    ):
        pfad = ROOT / "config" / datei
        pfad.write_text(einsetzen(pfad.read_text(encoding="utf-8"), neu, vor), encoding="utf-8")
    print(f"{len(netze)} Loipennetze, {sum(n['laenge_km'] for n in netze):.0f} km")
    return 0


if __name__ == "__main__":
    sys.exit(main())
