"""Karte mit den Loipen eines Gebiets auf der Gebietsseite (B17 AK 16).

Ohne JavaScript: die OSM-Kacheln sind <img loading="lazy"> an berechneten Stellen, die Strecken liegen als
SVG darueber. Ist die Fremdkachel-Einstellung aus (kacheln.fremd = False), entsteht stattdessen ein Plan auf
hellem Grund, es wird dann nichts von einem fremden Server geladen.
"""

import html
import math

W, H = 1200, 800  # SVG-Koordinaten; Seitenverhaeltnis 3:2
FARBE = {"offen": "#1f9d5f", "eingeschraenkt": "#e0a21c", "geschlossen": "#7f98ab", "unbekannt": "#9db0bf"}
NAME = {"offen": "offen", "eingeschraenkt": "eingeschränkt", "geschlossen": "zu", "unbekannt": "unbekannt"}
RAND = 1.14  # Luft um die Strecken
MIN_KACHELN = 1.2  # kleinste Breite in Kacheln der Stufe 14 (ca. 2 km)
ABSTAND = 32  # kleinster Abstand zweier Nummern und Parkplatz-Zeichen in SVG-Pixeln
MAX_KACHELN = 20  # so viele Kacheln laden wir hoechstens je Karte


def _merc(lat: float, lon: float, z: int = 14) -> tuple[float, float]:
    n = 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def linien(v) -> list[list]:
    """Verlauf als Liste von Linien; die Quelle liefert eine Linie oder eine Liste von Linien."""
    if not v:
        return []
    try:
        return [v] if isinstance(v[0][0], (int, float)) else [x for x in v if x]
    except (TypeError, IndexError):
        return []


def _rahmen(punkte: list[tuple[float, float]]):
    xs, ys = zip(*(_merc(a, b) for a, b in punkte))
    bw, bh = max((max(xs) - min(xs)) * RAND, MIN_KACHELN), max((max(ys) - min(ys)) * RAND, MIN_KACHELN)
    if bw / bh < W / H:
        bw = bh * W / H
    else:
        bh = bw * H / W
    return (min(xs) + max(xs)) / 2 - bw / 2, (min(ys) + max(ys)) / 2 - bh / 2, bw, bh


def _zeichen(x0, y0, bw, bh, lat, lon):
    x, y = _merc(lat, lon)
    return (x - x0) / bw * W, (y - y0) / bh * H


def _pfad(punkte: list[tuple[float, float]]) -> str:
    """Pfad; Punkte naeher als 2 Pixel am Vorgaenger entfallen (kleine Seite)."""
    out, letzt = [], None
    for i, p in enumerate(punkte):
        if letzt is None or i == len(punkte) - 1 or math.hypot(p[0] - letzt[0], p[1] - letzt[1]) >= 2:
            out.append(f"{p[0]:.0f},{p[1]:.0f}")
            letzt = p
    return "M" + " L".join(out)


def _massstab(bw: float, lat: float) -> tuple[float, str]:
    m_je_px = 40075016 * math.cos(math.radians(lat)) / (256 * 2 ** 14) * bw * 256 / W
    km = 10
    for k in (0.5, 1, 2, 5, 10):
        if k * 1000 / m_je_px > 110:
            km = k
            break
    return km * 1000 / m_je_px, f"{km:g}".replace(".", ",") + " km"


def baue(g: dict, strecken: dict, kacheln: dict | None, nummern: dict[int, int], app: str) -> dict | None:
    """Karte fuer ein Gebiet oder None, wenn kein Streckenverlauf vorliegt.
    nummern: Loipen-id -> Nummer in der Liste. kacheln: Einstellung aus index["kacheln"]."""
    verlaeufe = []
    for l in g["loipen"]:
        lns = [[tuple(p[:2]) for p in ln] for ln in linien(strecken.get(str(l["id"])))]
        lns = [ln for ln in lns if len(ln) > 1]
        if lns:
            verlaeufe.append((l, lns))
    if not verlaeufe:
        return None
    parken = [(p["name"], p["lat"], p["lon"]) for p in g.get("parkplaetze") or [] if p.get("lat") and p.get("lon")]
    alle = [pt for _, lns in verlaeufe for ln in lns for pt in ln]
    x0, y0, bw, bh = _rahmen(alle)
    lat_mitte = alle[len(alle) // 2][0]

    svg, marken, status = [], [], set()
    for l, lns in verlaeufe:
        st = l["status"] if l["status"] in FARBE else "unbekannt"
        status.add(st)
        langste = max(lns, key=len)
        for ln in lns:
            p = [_zeichen(x0, y0, bw, bh, a, b) for a, b in ln]
            d = _pfad(p)
            strich = ' stroke-dasharray="2 12"' if st == "unbekannt" else ""
            svg.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".85" stroke-width="9" '
                       'stroke-linecap="round" stroke-linejoin="round"/>'
                       f'<path d="{d}" fill="none" stroke="{FARBE[st]}" stroke-width="5" stroke-linecap="round" '
                       f'stroke-linejoin="round"{strich}/>')
            if ln is langste and nummern.get(l["id"]):
                marken.append((nummern[l["id"]], p, FARBE[st]))
    # Parkplaetze und Massstab belegen ihren Platz, Nummern weichen aus (U60: nichts liegt uebereinander)
    belegt = []
    for _, la, lo in parken:  # Parkplaetze dicht beieinander zeigen nur ein P
        x, y = _zeichen(x0, y0, bw, bh, la, lo)
        if 0 < x < W and 0 < y < H and all(math.hypot(x - bx, y - by) >= ABSTAND for bx, by in belegt):
            belegt.append((x, y))
    parkpunkte = list(belegt)
    belegt += [(60, H - 40), (130, H - 40)]
    gesetzt = []
    for n, p, c in marken:
        for bruch in (.5, .35, .65, .2, .8, .1, .9):
            x, y = p[min(len(p) - 1, int(len(p) * bruch))]
            if all(math.hypot(x - bx, y - by) >= ABSTAND for bx, by in belegt + [(a, b) for _, (a, b), _ in gesetzt]) \
                    and 20 < x < W - 20 and 20 < y < H - 20:
                gesetzt.append((n, (x, y), c))
                break
    for n, (x, y), c in gesetzt:
        svg.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="14" fill="#0b2231"/><circle cx="{x:.0f}" cy="{y:.0f}" r="12" fill="{c}"/>'
                   f'<text x="{x:.0f}" y="{y + 5:.0f}" text-anchor="middle" font-size="{15 if n < 10 else 13 if n < 100 else 10}" font-weight="800" fill="#06111a">{n}</text>')
    hat_parken = bool(parkpunkte)
    for x, y in parkpunkte:
        svg.append(f'<rect x="{x - 13:.0f}" y="{y - 13:.0f}" width="26" height="26" rx="7" fill="#0a6fa5" stroke="#fff" stroke-width="2.5"/>'
                   f'<text x="{x:.0f}" y="{y + 6:.0f}" text-anchor="middle" font-size="17" font-weight="800" fill="#fff">P</text>')
    laenge, text = _massstab(bw, lat_mitte)
    svg.append(f'<g transform="translate(36,{H - 40})"><path d="M0,0 V10 H{laenge:.0f} V0" fill="none" stroke="#0b2231" stroke-width="3"/>'
               f'<text x="0" y="-8" font-size="18" font-weight="700" fill="#0b2231" stroke="#fff" stroke-width="4" paint-order="stroke">{text}</text></g>')

    fremd = bool(kacheln) and kacheln.get("fremd", True) and kacheln.get("url")
    bilder = []
    if fremd:
        z = 14
        while z > 8:
            f = 2 ** (z - 14)
            tx = int((x0 + bw) * f) - int(x0 * f) + 1
            ty = int((y0 + bh) * f) - int(y0 * f) + 1
            if tx * ty <= MAX_KACHELN:
                break
            z -= 1
        # hoechste Stufe, die noch mit hoechstens MAX_KACHELN auskommt; zu fein lohnt nicht (1 Kachel = 256 px)
        while z < 15 and bw * 2 ** (z + 1 - 14) * 256 < W * 1.2:
            z += 1
        f = 2 ** (z - 14)
        for tx in range(int(x0 * f), int((x0 + bw) * f) + 1):
            for ty in range(int(y0 * f), int((y0 + bh) * f) + 1):
                url = kacheln["url"].format(z=z, x=tx, y=ty)
                bilder.append(
                    f'<img src="{html.escape(url)}" alt="" loading="lazy" decoding="async" referrerpolicy="origin" '
                    f'style="left:{(tx / f - x0) / bw * 100:.4f}%;top:{(ty / f - y0) / bh * 100:.4f}%;'
                    f'width:{1 / f / bw * 100:.4f}%;height:{1 / f / bh * 100:.4f}%">')
    return {
        "name": g["name"], "svg": "".join(svg), "bilder": "".join(bilder), "mit_kacheln": bool(bilder), "w": W, "h": H,
        "legende": [(k, NAME[k], FARBE[k]) for k in ("offen", "eingeschraenkt", "geschlossen", "unbekannt") if k in status],
        "parken": hat_parken,
        "attribution": (kacheln or {}).get("attribution") if bilder else None, "app": app,
    }
