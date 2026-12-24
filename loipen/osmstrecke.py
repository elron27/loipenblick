"""Streckenverlauf aus OpenStreetMap ohne Namensabgleich (GPX-Plan C, 15.12.2026).

Viele nordische Wege in OSM tragen keinen Namen (nur 28 %). Die Namenszuordnung (osm.strecke_fuer) lässt diese Loipen
ohne Strecke. Hier gilt stattdessen: Alle nordischen Wege, die sich berühren, bilden ein Loipennetz (Komponente).
Eine Loipe bekommt die Strecke einer Komponente nur, wenn alles zusammen belegbar passt:
- ein Weg der Komponente führt höchstens NAH_KM am Start der Loipe vorbei (Start = eigene Lage der Loipe, nie die Gebietsmitte),
- die Quelle nennt eine Länge und die Länge der Komponente weicht höchstens um den Faktor LAENGE_ABWEICHUNG nach oben
  und unten ab,
- genau eine Komponente erfüllt das, und keine andere Loipe derselben Quelle beansprucht dieselbe Komponente.
Sonst bleibt die Loipe ohne Strecke (lieber keine als eine geratene). Lizenz ODbL, „© OpenStreetMap-Mitwirkende“.
Ergebnis liegt in config/stammdaten/osm-strecken.json (Auftrag "osm-strecken", scripts/osm_strecken.py).
"""

import json
import math
from pathlib import Path

from loipen import osm

NAH_KM = 0.3
LAENGE_UNTEN = 0.8     # Komponente mindestens so lang wie 80 % der genannten Länge
LAENGE_OBEN = 1.25     # und höchstens 125 %
RASTER = 1e-4          # Berührpunkte auf ~10 m gerastert
DATEI = "osm-strecken.json"
DATEI_ALPEN = "osm-strecken-alpen.json"  # P85: Netze der Quelle osm-lage-alpen (scripts/osm_netze_alpen.py)
HINWEIS = "laut OpenStreetMap, nach Lage und Länge zugeordnet (ohne Namen)"


def _rastern(p) -> tuple[int, int]:
    return (round(p[0] / RASTER), round(p[1] / RASTER))


def komponenten(wege: list[dict]) -> list[dict]:
    """Wege (osmloipen-Format mit "linien", "id") zu Loipennetzen zusammenfassen: [{ids, linien, laenge_km}]."""
    eltern = list(range(len(wege)))

    def wurzel(i: int) -> int:
        while eltern[i] != i:
            eltern[i] = eltern[eltern[i]]
            i = eltern[i]
        return i

    zelle: dict[tuple[int, int], int] = {}
    for i, w in enumerate(wege):
        for linie in w["linien"]:
            for p in linie:
                k = _rastern(p)
                j = zelle.setdefault(k, i)
                if j != i:
                    eltern[wurzel(i)] = wurzel(j)
    gruppen: dict[int, dict] = {}
    for i, w in enumerate(wege):
        g = gruppen.setdefault(wurzel(i), {"ids": [], "linien": [], "laenge_km": 0.0})
        g["ids"].append(w.get("id"))
        g["linien"].extend(w["linien"])
        g["laenge_km"] += osm.laenge_km(w["linien"])
    return list(gruppen.values())


def _nah(start: tuple[float, float], komponente: dict) -> bool:
    dlat = NAH_KM / 111.0
    dlon = NAH_KM / (111.0 * max(0.2, math.cos(math.radians(start[0]))))
    for linie in komponente["linien"]:
        for p in linie:
            if abs(p[0] - start[0]) <= dlat and abs(p[1] - start[1]) <= dlon and osm.km(start, (p[0], p[1])) <= NAH_KM:
                return True
    return False


def passende(start: tuple[float, float], laenge_km: float, netze: list[dict]) -> list[int]:
    """Indizes der Netze, die nach Lage und Länge zur Loipe passen."""
    if not laenge_km or laenge_km <= 0:
        return []
    return [i for i, n in enumerate(netze)
            if LAENGE_UNTEN * laenge_km <= n["laenge_km"] <= LAENGE_OBEN * laenge_km and _nah(start, n)]


def zuordnen(loipen: list[dict], netze: list[dict]) -> dict[str, int]:
    """loipen: [{"schluessel", "gruppe", "start": (lat, lon), "laenge_km"}] -> {schluessel: Netz-Index}, nur eindeutige.

    Eindeutig heißt: genau ein Netz passt, und kein anderer Loipe derselben Gruppe (Quelle) ist dasselbe Netz zugeordnet."""
    treffer: dict[str, int] = {}
    for l in loipen:
        p = passende(l["start"], l["laenge_km"], netze)
        if len(p) == 1:
            treffer[l["schluessel"]] = p[0]
    nach_netz: dict[tuple[str, int], list[str]] = {}
    gruppe = {l["schluessel"]: l["gruppe"] for l in loipen}
    for s, i in treffer.items():
        nach_netz.setdefault((gruppe[s], i), []).append(s)
    return {s: i for s, i in treffer.items() if len(nach_netz[(gruppe[s], i)]) == 1}


def eintrag(netz: dict, max_punkte: int = 150) -> dict:
    linien = [[[round(p[0], 5), round(p[1], 5)] for p in osm._ausduennen(l, max_punkte)] for l in netz["linien"] if len(l) >= 2]
    return {"linien": linien, "osm": sorted(i for i in netz["ids"] if i), "laenge_km": round(netz["laenge_km"], 2)}


def lade(config_dir: Path) -> dict[tuple[str, str], dict]:
    """{(Quelle, source_key): Eintrag} aus config/stammdaten/osm-strecken.json und osm-strecken-alpen.json."""
    ergebnis = {}
    for name in (DATEI, DATEI_ALPEN):
        datei = Path(config_dir) / "stammdaten" / name
        if datei.exists():
            strecken = json.loads(datei.read_text(encoding="utf-8")).get("strecken") or {}
            ergebnis |= {(q, str(k)): e for q, eintraege in strecken.items() for k, e in eintraege.items()}
    return ergebnis
