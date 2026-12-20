"""Ordnet Gebieten ohne Schneestation die naechste DWD-Station mit Schneehoehe zu (Schneenetz, 19.12.2026).

Stefan 19.12.2026: Graue Loipen ohne Meldung brauchen Schneedaten, sonst kann die Zustandsregel (D19 AK 9) nichts
sagen. 171 deutsche Gebiete hatten keine Station. Dieses Skript nimmt aus der DWD-Liste "more_precip" (Tageswerte mit
SH_TAG/NSH_TAG) die naechste aktive Station im Umkreis von MAX_KM und hoechstens MAX_HOEHE_M Hoehenunterschied und
traegt sie mit `automatisch: true` in config/gebiete.yaml ein. Von Hand gesetzte Stationen bleiben unangetastet.

    python scripts/wetterstationen_zuordnen.py [--liste datei.txt] [--stand JJJJMMTT]
"""

import argparse
import math
import sys
import urllib.request
from pathlib import Path

import yaml

LISTE_URL = ("https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/more_precip/recent/"
             "RR_Tageswerte_Beschreibung_Stationen.txt")
GEBIETE = Path(__file__).resolve().parent.parent / "config" / "gebiete.yaml"
MAX_KM = 25
MAX_HOEHE_M = 250


def stationen(text: str, stand: str) -> list[dict]:
    out = []
    for z in text.splitlines()[2:]:
        t = z.split()
        if len(t) >= 8 and t[0].isdigit() and t[2] >= stand:
            out.append({"id": t[0], "bis": t[2], "hoehe_m": int(t[3]), "lat": float(t[4]), "lon": float(t[5]),
                        "name": " ".join(t[6:-2])})
    return out


def km(a: float, b: float, c: float, d: float) -> float:
    return 6371 * 2 * math.asin(math.sqrt(math.sin(math.radians(c - a) / 2) ** 2 + math.cos(math.radians(a))
                                          * math.cos(math.radians(c)) * math.sin(math.radians(d - b) / 2) ** 2))


_MISST_SCHNEE: dict[str, bool] = {}


def misst_schnee(station_id: str) -> bool:
    """Viele Stationen der Liste messen nur Niederschlag (SH_TAG fehlt immer). Nur Stationen mit mindestens einem
    Schneehoehen-Wert in der Datei (rund 18 Monate) taugen; Ergebnis wird je Lauf gemerkt."""
    if station_id not in _MISST_SCHNEE:
        sys.path.insert(0, str(GEBIETE.parent.parent))
        from loipen.wetter import DWD_URL, parse_dwd_tageswerte
        try:
            roh = urllib.request.urlopen(DWD_URL.format(station=station_id), timeout=60).read()
            _MISST_SCHNEE[station_id] = any(m.schneehoehe_cm is not None for m in parse_dwd_tageswerte(roh))
        except Exception:
            _MISST_SCHNEE[station_id] = False
    return _MISST_SCHNEE[station_id]


def naechste(g: dict, liste: list[dict], pruefen=misst_schnee) -> dict | None:
    kandidaten = [(km(g["lat"], g["lon"], s["lat"], s["lon"]), s) for s in liste
                  if g.get("hoehe_m") is None or abs(s["hoehe_m"] - g["hoehe_m"]) <= MAX_HOEHE_M]
    for abstand, s in sorted((k for k in kandidaten if k[0] <= MAX_KM), key=lambda k: k[0]):
        if pruefen(s["id"]):
            return s
    return None


def eintragen(text: str, zuordnung: dict[str, dict]) -> str:
    """Haengt den Block `wetterstation:` an das Ende jedes zugeordneten Gebiets an (Kommentare bleiben erhalten)."""
    zeilen = text.split("\n")
    start = zeilen.index("gebiete:")
    aus, slug, block = zeilen[:start + 1], None, []

    def schliessen():
        if slug in zuordnung:
            s = zuordnung[slug]
            ende = len(block)
            while ende and (not block[ende - 1].strip() or block[ende - 1].lstrip().startswith("#")):
                ende -= 1
            block[ende:ende] = ["  wetterstation:", f"    id: '{s['id']}'", f"    name: {s['name']}",
                                f"    hoehe_m: {s['hoehe_m']}", "    automatisch: true"]
        aus.extend(block)

    for z in zeilen[start + 1:]:
        if z.startswith("- slug:") or (z and not z.startswith((" ", "-", "#"))):
            schliessen()
            block = []
            slug = z.split(":", 1)[1].strip() if z.startswith("- slug:") else None
        block.append(z)
    schliessen()
    return "\n".join(aus)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", help="lokale Stationsliste statt Download")
    ap.add_argument("--stand", default="20261201", help="Station muss bis mindestens zu diesem Tag melden")
    a = ap.parse_args()
    roh = Path(a.liste).read_bytes() if a.liste else urllib.request.urlopen(LISTE_URL, timeout=60).read()
    liste = stationen(roh.decode("latin-1"), a.stand)
    daten = yaml.safe_load(GEBIETE.read_text(encoding="utf-8"))
    land = {r["slug"]: r.get("land") for r in daten.get("regionen") or []}
    zuordnung, ohne = {}, []
    for g in daten["gebiete"]:
        if g.get("wetterstation") or land.get(g.get("region")) != "DE":
            continue
        s = naechste(g, liste)
        if s:
            zuordnung[g["slug"]] = s
        else:
            ohne.append(g["slug"])
    GEBIETE.write_text(eintragen(GEBIETE.read_text(encoding="utf-8"), zuordnung), encoding="utf-8")
    print(f"{len(zuordnung)} Gebiete zugeordnet, ohne Station: {ohne}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
