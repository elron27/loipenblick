"""Schneetage je Gebiet (B17, Themenseite "Schneesichere Loipen").

Zaehlt an der Messstation eines Gebiets, an wie vielen Tagen von Dezember bis Maerz mindestens 15 cm Schnee lagen,
im Mittel der letzten zehn abgeschlossenen Winter. Damit steht "schneesicher" auf Messwerten statt auf Werbung.

Quellen (alle offen, mit Namensnennung):
- Deutscher Wetterdienst, Tageswerte Niederschlag (SH_TAG)
- GeoSphere Austria, klima-v2-1d (sh, davor Handmessung sh_manu), CC BY 4.0
- WSL-Institut fuer Schnee- und Lawinenforschung SLF, Messfelder (HS), CC BY 4.0

Regeln:
- Deutschland und Oesterreich: die Wetterstation aus config/gebiete.yaml, hoechstens 10 km vom Gebiet entfernt.
  Schweiz: das naechste SLF-Messfeld, hoechstens 5 km entfernt. Immer hoechstens 200 m Hoehenunterschied (wie D19 AK 7).
- Ein Winter zaehlt nur mit Messwerten an mindestens 90 % der Tage. Unter MIN_WINTER solchen Wintern: keine Angabe.

Aufruf einmal im Jahr nach dem Winter: python scripts/schneetage.py > config/schneetage.yaml
"""

import csv
import io
import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from math import cos, hypot, radians
from pathlib import Path

import httpx
import yaml

DWD = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/more_precip/"
GEOSPHERE = "https://dataset.api.hub.geosphere.at/v1/station/historical/klima-v2-1d"
SLF_STATIONEN = "https://measurement-api.slf.ch/public/api/study-plot/stations"
SLF_DATEN = "https://measurement-data.slf.ch/study-plot/data/by_station/{}.csv"
MIN_CM = 15
MIN_WINTER = 8
WINTER = 10
MAX_KM = {"dwd": 10, "geosphere": 10, "slf": 5}
MAX_HOEHENUNTERSCHIED = 200


def winter_tage(jahr: int) -> list[date]:
    """1. Dezember des Jahres bis 31. Maerz des Folgejahres."""
    start, ende = date(jahr, 12, 1), date(jahr + 1, 3, 31)
    return [start + timedelta(days=i) for i in range((ende - start).days + 1)]


def letzte_winter(heute: date) -> list[int]:
    """Startjahre der letzten WINTER abgeschlossenen Winter (nach dem 31. Maerz)."""
    letzter = heute.year - 1 if heute.month >= 4 else heute.year - 2
    return list(range(letzter - WINTER + 1, letzter + 1))


def auswerten(werte: dict[date, float], jahre: list[int]) -> dict | None:
    """Mittlere Zahl der Tage mit mindestens MIN_CM Schnee, dazu schwaechster und staerkster Winter."""
    zahlen = []
    for j in jahre:
        tage = winter_tage(j)
        gemessen = [werte[t] for t in tage if t in werte]
        if len(gemessen) >= 0.9 * len(tage):
            zahlen.append(round(sum(1 for w in gemessen if w >= MIN_CM) * len(tage) / len(gemessen)))
    if len(zahlen) < MIN_WINTER:
        return None
    return {"tage": round(sum(zahlen) / len(zahlen)), "min": min(zahlen), "max": max(zahlen), "winter": len(zahlen)}


def km(a: dict, b: dict) -> float:
    return 111.2 * hypot(a["lat"] - b["lat"], (a["lon"] - b["lon"]) * cos(radians(a["lat"])))


def passt(gebiet: dict, station: dict) -> bool:
    return (abs(station["hoehe_m"] - gebiet["hoehe_m"]) <= MAX_HOEHENUNTERSCHIED
            and km(gebiet, station) <= MAX_KM[station["dienst"]])


def lies_dwd(roh: bytes) -> dict[date, float]:
    werte = {}
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        name = next(n for n in z.namelist() if n.startswith("produkt_"))
        for zeile in csv.DictReader(io.StringIO(z.read(name).decode("latin-1")), delimiter=";"):
            zeile = {k.strip(): v.strip() for k, v in zeile.items() if k}
            if float(zeile["SH_TAG"]) >= 0:  # -999 = fehlt
                t = zeile["MESS_DATUM"]
                werte[date(int(t[:4]), int(t[4:6]), int(t[6:8]))] = float(zeile["SH_TAG"])
    return werte


def lies_geosphere(text: str) -> dict[date, float]:
    """Schneepegel erst ab etwa 2019, davor die Handmessung; -1 heisst "kein Schnee", leer heisst "fehlt"."""
    werte = {}
    for z in csv.DictReader(io.StringIO(text)):
        wert = z["sh"] or z["sh_manu"]
        if wert:
            werte[date.fromisoformat(z["time"][:10])] = max(0.0, float(wert))
    return werte


def lies_slf(text: str) -> dict[date, float]:
    return {date.fromisoformat(z["measure_date"][:10]): float(z["HS"])
            for z in csv.DictReader(io.StringIO(text)) if z["HS"]}


def main() -> None:
    jahre = letzte_winter(date.today())
    gebiete = [g for g in yaml.safe_load(Path("config/gebiete.yaml").read_text(encoding="utf-8"))["gebiete"]
               if g.get("lat") and g.get("hoehe_m")]
    regionen = {r["slug"]: r for r in yaml.safe_load(Path("config/gebiete.yaml").read_text(encoding="utf-8"))["regionen"]}
    with httpx.Client(timeout=120, follow_redirects=True) as c:
        liste = c.get(DWD + "historical/").text
        hist = {i: n for n, i in re.findall(r'href="(tageswerte_RR_(\d{5})_[^"]+zip)"', liste)}
        lage = {}
        for z in c.get(DWD + "historical/RR_Tageswerte_Beschreibung_Stationen.txt").content.decode("latin-1").splitlines()[2:]:
            f = z.split()
            lage["dwd", f[0]] = {"hoehe_m": round(float(f[3])), "lat": float(f[4]), "lon": float(f[5])}
        for s in c.get(GEOSPHERE + "/metadata").json()["stations"]:
            if s["altitude"] is not None:
                lage["geosphere", str(s["id"])] = {"hoehe_m": round(s["altitude"]), "lat": s["lat"], "lon": s["lon"]}
        slf = [{"dienst": "slf", "id": s["code"], "name": s["label"], "hoehe_m": round(s["elevation"]),
                "lat": s["lat"], "lon": s["lon"]} for s in c.get(SLF_STATIONEN).json()]

        zuordnung = {}
        for g in gebiete:
            w = g.get("wetterstation")
            if regionen[g["region"]]["land"] in ("CH", "LI"):
                kandidaten = sorted((s for s in slf if passt(g, s)), key=lambda s: km(g, s))
                if kandidaten:
                    zuordnung[g["slug"]] = kandidaten[0]
            elif w:
                dienst = w.get("dienst", "dwd")
                ort = lage.get((dienst, str(w["id"])))
                if ort and passt(g, s := {"dienst": dienst, "id": str(w["id"]), "name": w["name"], **ort}):
                    zuordnung[g["slug"]] = s

        def hole(schluessel: tuple[str, str]):
            dienst, sid = schluessel
            if dienst == "geosphere":
                r = c.get(GEOSPHERE, params={"parameters": "sh,sh_manu", "station_ids": sid, "output_format": "csv",
                                             "start": f"{jahre[0]}-12-01", "end": f"{jahre[-1] + 1}-03-31"})
                werte = lies_geosphere(r.raise_for_status().text)
            elif dienst == "slf":
                werte = lies_slf(c.get(SLF_DATEN.format(sid)).raise_for_status().text)
            else:
                werte = {}
                for url in ([DWD + "historical/" + hist[sid]] if sid in hist else []) + [
                        DWD + f"recent/tageswerte_RR_{sid}_akt.zip"]:
                    r = c.get(url)
                    if r.status_code != 404:
                        werte |= lies_dwd(r.raise_for_status().content)
            return schluessel, auswerten(werte, jahre)

        with ThreadPoolExecutor(4) as pool:
            ergebnis = dict(pool.map(hole, {(s["dienst"], s["id"]) for s in zuordnung.values()}))
    aus = {}
    for slug, s in sorted(zuordnung.items()):
        e = ergebnis[s["dienst"], s["id"]]
        if e:
            aus[slug] = {"station": s["name"], "hoehe_m": s["hoehe_m"], "dienst": s["dienst"], **e}
        else:
            print(f"zu wenig Messwerte: {slug} ({s['dienst']} {s['name']})", file=sys.stderr)
    print("# Tage mit mindestens 15 cm Schnee von Dezember bis Maerz, Mittel der letzten zehn Winter je Gebiet.\n"
          "# Erzeugt mit scripts/schneetage.py (dort stehen Quellen und Regeln), nicht von Hand aendern.")
    print(yaml.safe_dump({"von": f"{jahre[0]}/{(jahre[0] + 1) % 100:02d}",
                          "bis": f"{jahre[-1]}/{(jahre[-1] + 1) % 100:02d}", "gebiete": aus},
                         allow_unicode=True, sort_keys=False), end="")


if __name__ == "__main__":
    main()
