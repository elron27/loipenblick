"""P103: Sammelseite /ohne-status/ fuer Loipen, zu denen keine unserer Quellen je einen Zustand meldet.

Jedes Gebiet steht dort als Strichzeichnung seines echten Verlaufs (Stefans Wahl 25.12.2026, Entwurf "Spuren von oben").
Ob eine Loipe hierher gehoert, entscheidet daten.py (Feld ohne_status)."""

import math

LAENDER = (("DE", "Deutschland"), ("AT", "Österreich"), ("CH", "Schweiz"), ("IT", "Italien"), ("LI", "Liechtenstein"))
OSM_NACHWEIS = "https://www.openstreetmap.org/copyright"
GENAU_M = 14  # feinere Knicke sieht man in der Zeichnung nicht
SPRUNG_M = 600  # groessere Luecken im Verlauf sind getrennte Stuecke, keine Strecke
MIN_BREITE_M, MIN_HOEHE_M = 1400, 1000  # sehr kurze Loipen nicht ueber das ganze Feld ziehen
MIN_ANTEIL = 0.5  # erst zeichnen, wenn der Verlauf von mindestens der Haelfte der Loipen bekannt ist
KARTE = (200, 150, 10)  # Breite, Hoehe, Rand
GROSS = (620, 470, 14)


def _vereinfacht(p: list[tuple[float, float]], genau: float) -> list[tuple[float, float]]:
    """Douglas-Peucker ohne Rekursion: lange Verlaeufe haben Tausende Punkte."""
    bleibt, offen = {0, len(p) - 1}, [(0, len(p) - 1)]
    while offen:
        a, b = offen.pop()
        (x0, y0), (x1, y1) = p[a], p[b]
        sehne = math.hypot(x1 - x0, y1 - y0)
        weit, stelle = genau, None
        for i in range(a + 1, b):
            x, y = p[i]
            d = abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / sehne if sehne else math.hypot(x - x0, y - y0)
            if d > weit:
                weit, stelle = d, i
        if stelle is not None:
            bleibt.add(stelle)
            offen += [(a, stelle), (stelle, b)]
    return [p[i] for i in sorted(bleibt)]


def linien(verlaeufe: list[list]) -> list[list[tuple[float, float]]]:
    """Verlaeufe aus strecken/<region>.json ([lat, lon] oder Liste von Linien) in Metern, y nach Sueden."""
    roh = [t for v in verlaeufe if v for t in (v if isinstance(v[0][0], (list, tuple)) else [v]) if len(t) > 1]
    if not roh:
        return []
    lat0, lon0 = roh[0][0][0], roh[0][0][1]
    je_grad = math.cos(math.radians(lat0)) * 111320
    aus = []
    for t in roh:
        punkte = [((p[1] - lon0) * je_grad, (lat0 - p[0]) * 111320) for p in t]
        stueck = [punkte[0]]
        for a, b in zip(punkte, punkte[1:], strict=False):
            if math.dist(a, b) > SPRUNG_M:
                aus.append(stueck)
                stueck = []
            stueck.append(b)
        aus.append(stueck)
    return [_vereinfacht(t, GENAU_M) for t in aus if len(t) > 1]


def zeichnung(strecken: list[list[tuple[float, float]]], feld: tuple[int, int, int]) -> dict | None:
    """SVG-Pfad, mittig im Feld, und die Laenge von einem Kilometer im selben Massstab."""
    if not strecken:
        return None
    breite, hoehe, rand = feld
    xs, ys = [x for t in strecken for x, _ in t], [y for t in strecken for _, y in t]
    m = min((breite - 2 * rand) / max(max(xs) - min(xs), MIN_BREITE_M), (hoehe - 2 * rand) / max(max(ys) - min(ys), MIN_HOEHE_M))
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    d = "".join("M" + "L".join(f"{round((x - mx) * m + breite / 2, 1):g} {round((y - my) * m + hoehe / 2, 1):g}" for x, y in t)
                for t in strecken)
    return {"d": d, "km": round(1000 * m, 1), "breite": breite, "hoehe": hoehe}


def _km(wert: float) -> str:
    return f"{wert:,.0f}".replace(",", ".") if wert >= 10 else f"{wert:.1f}".replace(".", ",")


def baue(daten: dict, g_pfad: dict[str, str]) -> dict | None:
    """Inhalt der Seite: je Land die Gebiete mit Zeichnung, dahinter die ohne (ausreichenden) Verlauf."""
    je_land: dict[str, list[dict]] = {}
    quellen: dict[str, str | None] = {}
    anzahl, groesstes = 0, None
    for slug, r in daten["regionen"].items():
        verlaeufe = (daten.get("strecken") or {}).get(slug) or {}
        for g in r["gebiete"]:
            loipen = [l for l in g["loipen"] if l.get("ohne_status")]
            if not loipen:
                continue
            anzahl += len(loipen)
            for l in loipen:
                name = l["quelle"]["name"]
                quellen.setdefault(name, OSM_NACHWEIS if "OpenStreetMap" in name else l["quelle"].get("url"))
                von = l.get("strecke_von") or ""
                if "OpenStreetMap" in von:
                    quellen.setdefault(von, OSM_NACHWEIS)
            bekannt = [verlaeufe[str(l["id"])] for l in loipen if verlaeufe.get(str(l["id"]))]
            strecken = linien(bekannt) if len(bekannt) >= MIN_ANTEIL * len(loipen) else []
            km = sum(l.get("laenge_km") or 0 for l in loipen)
            e = {"name": g["name"], "pfad": g_pfad[g["slug"]], "region": r["region"]["name"], "loipen": len(loipen),
                 "km_wert": km, "km": _km(km) if km else None, "bild": zeichnung(strecken, KARTE)}
            je_land.setdefault(r["region"]["land"], []).append(e)
            if strecken and (groesstes is None or km > groesstes[0]):
                groesstes = (km, {**e, "bild": zeichnung(strecken, GROSS)})
    if not anzahl:
        return None
    laender = []
    for kuerzel, name in LAENDER:
        gebiete = sorted(je_land.get(kuerzel, []), key=lambda e: (-e["km_wert"], e["name"]))
        if gebiete:
            laender.append({"name": name, "anzahl": len(gebiete), "km": _km(sum(e["km_wert"] for e in gebiete)),
                            "bilder": [e for e in gebiete if e["bild"]], "zeilen": [e for e in gebiete if not e["bild"]]})
    bilder = sorted((e for l in laender for e in l["bilder"]), key=lambda e: -e["km_wert"])
    return {"anzahl": anzahl, "gebiete": sum(l["anzahl"] for l in laender), "laender": laender,
            "groesstes": groesstes[1] if groesstes else None, "auswahl": bilder[1:5],
            "quellen": [{"name": n, "url": quellen[n]} for n in sorted(quellen)]}
