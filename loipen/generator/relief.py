"""Wie bergig ist es rund um einen Ort? Nur fuer die Form der Berge hinter dem Talprofil (U54), keine Angabe auf der Seite."""

from functools import cache
from pathlib import Path

LAT0, LON0, D_LAT, D_LON, EINHEIT_M = 45.5, 5.7, 0.1, 0.15, 50


@cache
def _gitter() -> list[list[int]]:
    zeilen = (Path(__file__).parent / "relief.txt").read_text(encoding="utf-8").splitlines()
    return [[int(z[i:i + 2]) for i in range(0, len(z), 2)] for z in zeilen if z and not z.startswith("#")]


def relief_m(lat: float | None, lon: float | None) -> int | None:
    """Hoehenspanne im Umkreis von 8 km, zwischen den Gitterpunkten gemittelt; None ohne Lage oder ausserhalb des Gitters."""
    if lat is None or lon is None:
        return None
    g, y, x = _gitter(), round((lat - LAT0) / D_LAT, 6), round((lon - LON0) / D_LON, 6)  # gerundet: 9,6 / 0,1 ist sonst knapp ueber 96
    if not (0 <= y <= len(g) - 1 and 0 <= x <= len(g[0]) - 1):
        return None
    i, j = min(int(y), len(g) - 2), min(int(x), len(g[0]) - 2)
    a, b = y - i, x - j
    wert = (1 - a) * ((1 - b) * g[i][j] + b * g[i][j + 1]) + a * ((1 - b) * g[i + 1][j] + b * g[i + 1][j + 1])
    return round(wert * EINHEIT_M)
