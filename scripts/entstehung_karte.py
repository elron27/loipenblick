"""Kartengrund der Seite /entstehung/ (B17 AK 15): Grenzen und Seen aus Natural Earth (gemeinfrei), Relief aus
loipen/generator/relief.txt. Schreibt loipen/generator/static/entstehung/karte-hell.svg und karte-dunkel.svg.

Aufruf (braucht numpy und pillow, nur fuer dieses Skript):
  python scripts/entstehung_karte.py ORDNER
ORDNER enthaelt countries-10m.json (npm world-atlas 2.0.2), ne_10m_admin_1_states_provinces_lines.geojson und
ne_10m_lakes.geojson (github.com/nvkelso/natural-earth-vector).
"""

import base64
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from loipen.generator.entstehung import BREITE, HOEHE, LAT0, LAT1, LON0, LON1, MASSSTAB, _merkator, punkt  # noqa: E402
from loipen.generator.relief import _gitter  # noqa: E402

ZIEL = Path(__file__).resolve().parent.parent / "loipen/generator/static/entstehung"
EIGENE = ("Germany", "Austria", "Switzerland", "Liechtenstein", "Italy")
FARBEN = {  # Wasser, Land, uebrige Laender, Grenzen, Relief (RGB), Deckkraft Relief
    "hell": ("#d3e5f0", "#ffffff", "#e6eff5", "#6f8ea3", (20, 80, 125), .42),
    "dunkel": ("#0b2133", "#12304a", "#0d2639", "#6d93ad", (140, 195, 230), .3),
}


def vereinfache(p: list, e: float) -> list:
    """Douglas-Peucker ohne Rekursion."""
    if len(p) < 3:
        return p
    stapel, bleibt = [(0, len(p) - 1)], {0, len(p) - 1}
    while stapel:
        a, b = stapel.pop()
        (ax, ay), (bx, by) = p[a], p[b]
        dx, dy = bx - ax, by - ay
        n, weit, wo = math.hypot(dx, dy), 0.0, 0
        for i in range(a + 1, b):
            q = p[i]
            d = abs(dy * (q[0] - ax) - dx * (q[1] - ay)) / n if n > 1e-9 else math.hypot(q[0] - ax, q[1] - ay)
            if d > weit:
                weit, wo = d, i
        if weit > e:
            bleibt.add(wo)
            stapel += [(a, wo), (wo, b)]
    return [p[i] for i in sorted(bleibt)]


def im_ausschnitt(p) -> bool:
    return any(LON0 - 1 < q[0] < LON1 + 1 and LAT0 - 1 < q[1] < LAT1 + 1 for q in p)


def pfad(p) -> str:
    return "M" + "L".join(f"{x:g} {y:g}" for x, y in p)


def xy(p) -> list:
    return [punkt(max(35, min(65, q[1])), max(-20, min(40, q[0]))) for q in p]


def laender(topo: dict) -> dict[str, str]:
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    boegen, fertig = [], {}
    for a in topo["arcs"]:
        x = y = 0
        o = []
        for q in a:
            x, y = x + q[0], y + q[1]
            o.append((x * sx + tx, y * sy + ty))
        boegen.append(o)

    def bogen(i: int) -> list:
        j = ~i if i < 0 else i
        if j not in fertig:
            fertig[j] = vereinfache(xy(boegen[j]), .6 if im_ausschnitt(boegen[j]) else 40)
        return fertig[j][::-1] if i < 0 else fertig[j]

    ergebnis = {}
    for g in topo["objects"]["countries"]["geometries"]:
        s = ""
        for flaeche in g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]:
            for ring in flaeche:
                if any(im_ausschnitt(boegen[~i if i < 0 else i]) for i in ring):
                    p = []
                    for i in ring:
                        p += bogen(i)[1 if p else 0:]
                    s += pfad(p) + "Z"
        if s:
            ergebnis[g["properties"]["name"]] = s
    return ergebnis


def relief(farbe: tuple) -> str:
    g = np.array(_gitter(), float)
    b, h = 420, round(420 * HOEHE / BREITE)
    m = _merkator(LAT1) - np.arange(h) / h * HOEHE / MASSSTAB
    lat = np.degrees(2 * np.arctan(np.exp(np.radians(m))) - np.pi / 2)
    lon = LON0 + np.arange(b) / b * (LON1 - LON0)
    gy = np.clip((lat - 45.5) / .1, 0, g.shape[0] - 1.001)
    gx = np.clip((lon - 5.7) / .15, 0, g.shape[1] - 1.001)
    iy, ix = gy.astype(int), gx.astype(int)
    fy, fx = (gy - iy)[:, None], (gx - ix)[None, :]
    v = (g[iy][:, ix] * (1 - fy) + g[iy + 1][:, ix] * fy) * (1 - fx) + (g[iy][:, ix + 1] * (1 - fy) + g[iy + 1][:, ix + 1] * fy) * fx
    bild = np.zeros((h, b, 4), np.uint8)
    bild[..., :3] = farbe
    bild[..., 3] = (np.clip(v / 45, 0, 1) ** 1.1 * 255).astype(np.uint8)
    puffer = io.BytesIO()
    Image.fromarray(bild).save(puffer, "WEBP", quality=60, alpha_quality=70)
    return "data:image/webp;base64," + base64.b64encode(puffer.getvalue()).decode()


def main(ordner: Path) -> None:
    land = laender(json.loads((ordner / "countries-10m.json").read_text()))
    eigene, fremde = "".join(land[k] for k in EIGENE), "".join(v for k, v in land.items() if k not in EIGENE)
    grenzen = seen = ""
    for f in json.loads((ordner / "ne_10m_admin_1_states_provinces_lines.geojson").read_text())["features"]:
        if (f["properties"].get("ADM0_NAME") or f["properties"].get("adm0_name")) in ("Germany", "Austria"):
            c = f["geometry"]["coordinates"]
            grenzen += "".join(pfad(vereinfache(xy(z), .8)) for z in (c if f["geometry"]["type"] == "MultiLineString" else [c])
                               if im_ausschnitt(z))
    for f in json.loads((ordner / "ne_10m_lakes.geojson").read_text())["features"]:
        if f["geometry"]:
            c = f["geometry"]["coordinates"]
            seen += "".join(pfad(vereinfache(xy(p[0]), .4)) + "Z" for p in (c if f["geometry"]["type"] == "MultiPolygon" else [c])
                            if im_ausschnitt(p[0]))
    ZIEL.mkdir(parents=True, exist_ok=True)
    for name, (wasser, boden, rest, linie, rgb, deckkraft) in FARBEN.items():
        (ZIEL / f"karte-{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BREITE} {HOEHE}" width="{BREITE}" height="{HOEHE}">'
            f'<!-- scripts/entstehung_karte.py. Grenzen und Seen: Natural Earth. Relief: Terrain Tiles (Mapzen/Tilezen) -->'
            f'<path fill="{wasser}" d="M0 0H{BREITE}V{HOEHE}H0z"/><path fill="{rest}" d="{fremde}"/><path fill="{boden}" d="{eigene}"/>'
            f'<image width="{BREITE}" height="{HOEHE}" opacity="{deckkraft}" href="{relief(rgb)}"/><path fill="{wasser}" d="{seen}"/>'
            f'<path fill="none" stroke="{linie}" stroke-opacity=".45" d="{grenzen}"/>'
            f'<path fill="none" stroke="{linie}" stroke-width="1.4" d="{eigene}"/></svg>\n', encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
