"""D28: Streckenverlauf aus einer GPX-Datei der Quelle (z. B. steiermark.com, robots.txt erlaubt den Abruf)."""

import re

from loipen.osm import _ausduennen

MAX_PUNKTE = 120


def lies_gpx(text: str) -> list[list[float]]:
    """Alle Track-/Routenpunkte [[lat, lon], ...] in Reihenfolge, auf MAX_PUNKTE ausgeduennt (Start und Ende bleiben)."""
    punkte = [[float(a), float(b)] for a, b in
              re.findall(r'<(?:trkpt|rtept)\b[^>]*?\blat="(-?[\d.]+)"[^>]*?\blon="(-?[\d.]+)"', text)]
    if not punkte:  # lon vor lat
        punkte = [[float(b), float(a)] for a, b in
                  re.findall(r'<(?:trkpt|rtept)\b[^>]*?\blon="(-?[\d.]+)"[^>]*?\blat="(-?[\d.]+)"', text)]
    return [[round(p[0], 5), round(p[1], 5)] for p in _ausduennen(punkte, MAX_PUNKTE)]
