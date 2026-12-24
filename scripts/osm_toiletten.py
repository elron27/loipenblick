"""Toiletten (amenity=toilets) bis 500 m von den Parkplaetzen und Haltestellen aus config/osm/ -> config/osm-toiletten.yaml.

Fragt einen oeffentlichen Overpass-Server in Paketen von 60 Punkten (Stand 24.12.2026 ging maps.mail.ru vom
Cloud-Rechner aus; overpass-api.de und kumi.systems nicht verlaesslich). Private und gesperrte Toiletten
(access=private/no/employees) werden nicht uebernommen. Lizenz ODbL 1.0, Vermerk "© OpenStreetMap-Mitwirkende".

    python scripts/osm_toiletten.py [--server URL]
"""

import argparse
import glob
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SERVER = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
RADIUS_M = 500
PAKET = 60
AUSGESCHLOSSEN = ("private", "no", "employees")


def punkte() -> list[tuple[float, float]]:
    erg = []
    for f in sorted(glob.glob(str(ROOT / "config" / "osm" / "*.yaml"))):
        inhalt = yaml.safe_load(open(f, encoding="utf-8")) or {}
        for g in (inhalt.get("gebiete") or {}).values():
            for art in ("parkplaetze", "haltestellen"):
                erg += [(p["lat"], p["lon"]) for p in (g or {}).get(art, [])]
    return erg


def abfrage(server: str, pts: list[tuple[float, float]]) -> list[dict]:
    q = "[out:json][timeout:60];(" + "".join(f'nwr["amenity"="toilets"](around:{RADIUS_M},{a},{b});' for a, b in pts) + ");out center tags;"
    for versuch in range(4):
        try:
            req = urllib.request.Request(server, urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "loipenblick-toiletten"})
            return json.load(urllib.request.urlopen(req, timeout=90))["elements"]
        except Exception as e:  # Server oft ueberlastet (504): warten und wiederholen
            print("Wiederholung:", e, file=sys.stderr)
            time.sleep(10)
    raise SystemExit("Overpass antwortet nicht")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=SERVER)
    a = ap.parse_args()
    pts = punkte()
    gesehen: dict[str, dict] = {}
    for i in range(0, len(pts), PAKET):
        for e in abfrage(a.server, pts[i:i + PAKET]):
            t = e.get("tags", {})
            if t.get("access") in AUSGESCHLOSSEN:
                continue
            c = e.get("center") or e
            z = {"osm": f"{e['type']}/{e['id']}", "lat": round(c["lat"], 6), "lon": round(c["lon"], 6)}
            if t.get("fee") in ("yes", "no"):
                z["gebuehr"] = t["fee"] == "yes"
            if t.get("access") == "customers":
                z["nur_gaeste"] = True
            if t.get("wheelchair") in ("yes", "no", "limited"):
                z["rollstuhl"] = t["wheelchair"]
            gesehen[z["osm"]] = z
        time.sleep(2)
    kopf = ("# Toiletten bis 500 m von Parkplaetzen und Haltestellen in config/osm/, erzeugt von scripts/osm_toiletten.py, nicht von Hand aendern\n"
            f"quelle: © OpenStreetMap-Mitwirkende, ODbL 1.0\nstand: '{date.today().isoformat()}'\n")
    liste = [gesehen[k] for k in sorted(gesehen)]
    (ROOT / "config" / "osm-toiletten.yaml").write_text(
        kopf + yaml.safe_dump({"toiletten": liste}, allow_unicode=True, sort_keys=False, default_flow_style=None), encoding="utf-8")
    print(len(liste), "Toiletten")


if __name__ == "__main__":
    main()
