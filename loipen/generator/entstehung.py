"""Seite /entstehung/ (B17 AK 15): welche Gebiete nach und nach dazukamen.

Gezeigt werden nur Gebiete, die auf dieser Seite gerade Loipen haben und nicht nur Test sind. Das Datum steht in
config/gebiete-seit.yaml (aus der Git-Historie, scripts/gebiete_seit.py), die Etappen in config/entstehung.yaml.
"""

import math
from collections import Counter
from datetime import date, timedelta

# Kartenausschnitt, gilt auch fuer scripts/entstehung_karte.py
LON0, LON1, LAT0, LAT1 = 5.6, 17.3, 45.55, 52.3
BREITE = 1000
MIN_TAGE = 2  # darunter gibt es nichts zu erzaehlen
MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember")


def _merkator(lat: float) -> float:
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


MASSSTAB = BREITE / (LON1 - LON0)
HOEHE = round((_merkator(LAT1) - _merkator(LAT0)) * MASSSTAB)


def punkt(lat: float, lon: float) -> tuple[float, float]:
    return round((lon - LON0) * MASSSTAB, 1), round((_merkator(LAT1) - _merkator(lat)) * MASSSTAB, 1)


def tag_text(d: date, jahr: bool = False) -> str:
    return f"{d.day}. {MONATE[d.month - 1]}" + (f" {d.year}" if jahr else "")


def _etappen(tage: list[tuple[date, str]], fest: list[dict]) -> list[tuple[date, date, str, bool]]:
    """Etappen mit mindestens einem Gebiet. tage: (Tag, Regionsname) je Gebiet; was in keine Etappe aus der
    Konfiguration faellt, wird je Woche (Montag bis Sonntag) zusammengefasst."""
    grenzen = [(date.fromisoformat(str(e["von"])), date.fromisoformat(str(e["bis"])), e["titel"], True) for e in fest]
    ergebnis = [e for e in grenzen if any(e[0] <= t <= e[1] for t, _ in tage)]
    wochen: dict[date, list[tuple[date, str]]] = {}
    for t, region in tage:
        if not any(von <= t <= bis for von, bis, *_ in grenzen):
            wochen.setdefault(t - timedelta(days=t.weekday()), []).append((t, region))
    for eintraege in wochen.values():
        namen = [n for n, _ in Counter(r for _, r in sorted(eintraege)).most_common(3)]
        titel = namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " und " + namen[-1]
        ergebnis.append((min(t for t, _ in eintraege), max(t for t, _ in eintraege), titel, False))
    return sorted(ergebnis)


def _etappe_von(t: date, etappen: list[tuple[date, date, str, bool]]) -> int:
    """Eine Etappe von Hand geht vor: die Woche ringsum kann sie umschliessen."""
    return min((not fest, i) for i, (von, bis, _, fest) in enumerate(etappen) if von <= t <= bis)[1]


def baue_entstehung(daten: dict, seit: dict, etappen: list[dict], g_pfad: dict[str, str]) -> dict | None:
    """Werte fuer entstehung.html.j2 oder None, wenn es (noch) nichts zu zeigen gibt."""
    regionen, gebiete = [], []
    for r in daten["regionen"].values():
        region = r["region"]
        nr = len(regionen)
        dabei = [g for g in r["gebiete"] if g["loipen"] and not g.get("nur_test") and seit.get(g["slug"])
                 and g.get("lat") is not None and g.get("lon") is not None]
        if not dabei:
            continue
        regionen.append([region["name"], region["land"], region.get("bundesland") or ""])
        gebiete += [(date.fromisoformat(str(seit[g["slug"]])), g, nr) for g in dabei]
    if not gebiete:
        return None
    gebiete.sort(key=lambda x: (x[0], x[1]["name"]))
    start, ende = gebiete[0][0], gebiete[-1][0]
    if (ende - start).days < MIN_TAGE:
        return None
    stufen = _etappen([(t, regionen[nr][0]) for t, _, nr in gebiete], etappen)
    zeilen = []
    for t, g, nr in gebiete:
        x, y = punkt(g["lat"], g["lon"])
        zeilen.append([g["name"], nr, x, y, (t - start).days, _etappe_von(t, stufen), len(g["loipen"]),
                       g_pfad[g["slug"]]])
    je_tag = Counter(t for t, _, _ in gebiete)
    grosse = sorted(t for t, _ in sorted(je_tag.items(), key=lambda x: (-x[1], x[0]))[:2])
    return {
        "anfang": je_tag[start], "anzahl": len(gebiete), "tage": (ende - start).days,
        "laender": len({r[1] for r in regionen}),
        "start": tag_text(start, True), "ende": tag_text(ende, True), "hoehe": HOEHE,
        "grosse_tage": [tag_text(t) for t in grosse],
        "grosser_anteil": round(100 * sum(je_tag[t] for t in grosse) / len(gebiete)),
        "etappen": len(stufen),
        "json": {"H": HOEHE, "start": start.isoformat(), "T": (ende - start).days,
                 "S": [[(a - start).days, (b - start).days, titel] for a, b, titel, _ in stufen],
                 "R": regionen, "G": zeilen},
    }
