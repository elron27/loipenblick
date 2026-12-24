"""D28 AK 12: Startpunkt einer Loipe von der eigenen Detailseite des Betreibers lesen.

Gelesen wird nur, was die Seite maschinenlesbar als Ort angibt: JSON-LD mit "geo" (latitude, longitude), sonst ein
Paar "latitude"/"longitude" im Seitentext, sonst data-lat/data-lng am Kartenelement. Mehrere verschiedene Orte auf
einer Seite gelten nicht als Beleg (die Seite zeigt dann auch Hotels, Bahnhoefe oder Nachbarloipen); der Aufrufer
prueft ausserdem den Abstand zur Gebietsmitte.
"""

import json
import re

JSON_LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S | re.I)
ZAHL = r"(-?\d{1,3}\.\d{2,})"
PAAR = re.compile(r'"latitude"\s*:\s*"?' + ZAHL + r'"?\s*,\s*"longitude"\s*:\s*"?' + ZAHL, re.I)
DATA = re.compile(r'data-lat(?:itude)?="' + ZAHL + r'"[^>]*?data-(?:lng|lon|longitude)="' + ZAHL + '"', re.I)
ABSTAND_GLEICH_M = 150  # Punkte, die naeher beieinander liegen, zaehlen als derselbe Ort


def _geo(knoten, gefunden: list[tuple[float, float]]) -> None:
    if isinstance(knoten, dict):
        geo = knoten.get("geo")
        if isinstance(geo, dict):
            try:
                gefunden.append((float(geo["latitude"]), float(geo["longitude"])))
            except (KeyError, TypeError, ValueError):
                pass
        for wert in knoten.values():
            _geo(wert, gefunden)
    elif isinstance(knoten, list):
        for wert in knoten:
            _geo(wert, gefunden)


def _einer(punkte: list[tuple[float, float]]) -> tuple[float, float] | None:
    """Der Ort, wenn alle Punkte (fast) derselbe sind, sonst None."""
    if not punkte:
        return None
    erster = punkte[0]
    for p in punkte[1:]:
        dlat = (p[0] - erster[0]) * 111_000
        dlon = (p[1] - erster[1]) * 111_000 * 0.68
        if (dlat ** 2 + dlon ** 2) ** 0.5 > ABSTAND_GLEICH_M:
            return None
    return erster


def start_von_seite(html: str) -> tuple[float, float] | None:
    """(lat, lon) oder None, wenn die Seite keinen eindeutigen Ort nennt."""
    punkte: list[tuple[float, float]] = []
    for block in JSON_LD.findall(html):
        try:
            _geo(json.loads(block), punkte)
        except ValueError:
            continue
    if not punkte:
        punkte = [(float(a), float(b)) for a, b in PAAR.findall(html)]
    if not punkte:
        punkte = [(float(a), float(b)) for a, b in DATA.findall(html)]
    p = _einer(punkte)
    if p and -90 <= p[0] <= 90 and -180 <= p[1] <= 180:
        return round(p[0], 5), round(p[1], 5)
    return None


def zahlen(name: str) -> set[str]:
    """Nummern im Loipennamen ("Uebungsgelaende 2", "Loipe 12", roemisch I/II/III), ohne Laengenangaben in km."""
    ohne = re.sub(r"\d+(?:[,.]\d+)?\s*km\b", " ", name, flags=re.I)
    roem = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5"}
    return {roem.get(t.lower(), t) for t in re.findall(r"(?<![\w])(\d+|i{1,3}|iv|v)(?![\w])", ohne, flags=re.I)
            if not t.isalpha() or t.isupper()}


def zahlen_passen(a: str, b: str) -> bool:
    """Tragen beide Namen Nummern, muessen sie gleich sein. Traegt nur einer eine ("34 Bodner Moesslhof" und "Bodner
    Moesslhof"), ist das eine Nummerierung der Quelle und kein Widerspruch."""
    za, zb = zahlen(a), zahlen(b)
    return not za or not zb or za == zb
