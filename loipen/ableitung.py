"""Abgeleitete Pflichtfelder (D28): Werte, die sich aus anderen Angaben der Seite berechnen lassen.

Nichts wird erfunden: jede Ableitung nennt ihre Grundlage in d["abgeleitet"] (Feld -> Text), und die Seite zeigt
den Hinweis neben dem Wert. Was sich nicht ableiten laesst, bleibt None.

- Rundkurs aus dem Streckenverlauf (GPX/OSM): Start und Ziel dicht beieinander und die Strecke fuehrt nicht auf
  demselben Weg zurueck. Sonst "nein" (kein Rundkurs: Strecke offen oder hin und zurueck).
- Rundkurs zuletzt aus dem Namen ("Rundkurs", "...runde", "Verbindungsloipe"), nur wenn nichts anderes vorliegt.
- Laenge aus dem Streckenverlauf, wenn keine Quelle eine Laenge nennt.
- Klassisch/Skating je Technik aus dem Status der Loipe, wenn die Quelle nur einen Gesamtstatus meldet; die
  nicht angebotene Technik heisst "nicht_angeboten".
- Gespurt: geschlossen = 0 km; als geoeffnet gemeldet und Laenge bekannt = ganze Laenge (gespurt_geschaetzt_km,
  zaehlt nicht in den Summen der Seite).
"""

import math
import re

from loipen.osm import km

RUND_NAME = re.compile(r"\b\w*rund(?:e|kurs|strecke|loipe|spur)\b|\bring\w*|\b(?:boucle|circuit|anello)\b", re.I)
VERBINDUNG_NAME = re.compile(r"verbindung|\bzubringer|\banbindung", re.I)
VON_BIS_NAME = re.compile(r"\S \bbis (?:[A-ZÄÖÜ]|zu[mr]? )")   # "Niederdorf Bahnhof bis Welsberg", nicht "bis 12 km"

GESCHLOSSEN_NAH_KM = 0.25     # Start und Ziel hoechstens so weit auseinander: geschlossene Runde
RETRACE_KM = 0.03             # ein Punkt liegt "auf dem Rueckweg", wenn ein Punkt der anderen Haelfte so nah ist
RETRACE_ANTEIL = 0.6          # ab diesem Anteil ist es "hin und zurueck" und kein Rundkurs
MIN_LAENGE_KM = 0.3
BEFAHRBAR = ("offen", "eingeschraenkt")


def linien(punkte) -> list[list[tuple[float, float]]]:
    """[[lat, lon], ...] oder Liste solcher Linien -> Liste von Linien."""
    if not punkte:
        return []
    if isinstance(punkte[0][0], (list, tuple)):
        return [[(p[0], p[1]) for p in l] for l in punkte if len(l) >= 2]
    return [[(p[0], p[1]) for p in punkte]] if len(punkte) >= 2 else []


def laenge_km(ls: list[list[tuple[float, float]]]) -> float:
    return sum(km(p, q) for l in ls for p, q in zip(l, l[1:]))


def _zurueck_anteil(l: list[tuple[float, float]]) -> float:
    """Anteil der Punkte der zweiten Haelfte, die dicht an einem Punkt der ersten Haelfte liegen."""
    n = len(l)
    if n < 4:
        return 0.0
    erste, zweite = l[: n // 2], l[n // 2:]
    # Linie verdichten, damit weit auseinanderliegende Stuetzpunkte keinen Rundkurs als Rueckweg verraten
    def dicht(pts):
        aus = []
        for p, q in zip(pts, pts[1:]):
            teile = max(1, int(km(p, q) / (RETRACE_KM / 2)))
            aus += [(p[0] + (q[0] - p[0]) * i / teile, p[1] + (q[1] - p[1]) * i / teile) for i in range(teile)]
        return aus + pts[-1:]
    a, b = dicht(erste), dicht(zweite)
    if not a or not b:
        return 0.0
    return _nah_anteil(a, b)


def _nah_anteil(a: list[tuple[float, float]], b: list[tuple[float, float]]) -> float:
    """Anteil der Punkte von b, die hoechstens RETRACE_KM von einem Punkt von a entfernt liegen.
    Gleiches Ergebnis wie der Vergleich jedes Punkts mit jedem (km(p, q) <= RETRACE_KM), aber ueber ein Raster:
    nur Punkte aus der eigenen und den acht Nachbarzellen werden gemessen. Bei sehr ausgedehnten Linien (mehr als
    ein halbes Grad Breite) bleibt der Vollvergleich, weil dort der Laengengrad-Faktor nicht mehr als fest gilt."""
    lats = [q[0] for q in a] + [p[0] for p in b]
    if max(lats) - min(lats) > 0.5:
        return sum(1 for p in b if min(km(p, q) for q in a) <= RETRACE_KM) / len(b)
    zelle_lat = RETRACE_KM / 111.2 * 1.05
    zelle_lon = RETRACE_KM / (111.2 * math.cos(math.radians(max(abs(x) for x in lats)))) * 1.05
    raster: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for q in a:
        raster.setdefault((math.floor(q[0] / zelle_lat), math.floor(q[1] / zelle_lon)), []).append(q)
    nah = 0
    for p in b:
        i, j = math.floor(p[0] / zelle_lat), math.floor(p[1] / zelle_lon)
        if any(km(p, q) <= RETRACE_KM for di in (-1, 0, 1) for dj in (-1, 0, 1) for q in raster.get((i + di, j + dj), ())):
            nah += 1
    return nah / len(b)


def rundkurs_aus_verlauf(punkte) -> bool | None:
    ls = linien(punkte)
    if len(ls) != 1 or laenge_km(ls) < MIN_LAENGE_KM:
        return None  # mehrteilige oder winzige Strecken: nicht entscheiden
    l = ls[0]
    if km(l[0], l[-1]) > GESCHLOSSEN_NAH_KM:
        return False
    return _zurueck_anteil(l) < RETRACE_ANTEIL


def ableiten(d: dict, punkte) -> dict:
    """Ergaenzt d (eine Loipe der Seite) um abgeleitete Pflichtfelder und gibt d["abgeleitet"] zurueck."""
    von: dict[str, str] = dict(d.get("abgeleitet") or {})  # z. B. Angaben einer verdeckten Dublette
    ls = linien(punkte)
    if d.get("rundkurs") is None and ls:
        r = rundkurs_aus_verlauf(punkte)
        if r is not None:
            d["rundkurs"] = r
            von["rundkurs"] = "aus dem Streckenverlauf berechnet"
    if d.get("rundkurs") is None and d.get("name"):
        # letzter Rueckgriff: der Name sagt es ("Rundkurs ...", "... runde", "Verbindungsloipe ...")
        if RUND_NAME.search(d["name"]) and not VERBINDUNG_NAME.search(d["name"]):
            d["rundkurs"], von["rundkurs"] = True, "laut Name der Loipe"
        elif VERBINDUNG_NAME.search(d["name"]):
            d["rundkurs"], von["rundkurs"] = False, "laut Name der Loipe (Verbindungsloipe)"
        elif VON_BIS_NAME.search(d["name"]):
            d["rundkurs"], von["rundkurs"] = False, "laut Name der Loipe (Strecke von Ort zu Ort)"
    if d.get("laenge_km") is None and ls:
        d["laenge_km"] = round(laenge_km(ls), 1)
        von["laenge_km"] = "aus dem Streckenverlauf berechnet"
    status, technik = d.get("status"), d.get("technik")
    leer = (None, "", "unbekannt")   # tourinfra meldet fuer die nicht gespurte Technik "unbekannt"
    if technik in ("klassisch", "skating"):
        # Loipe mit nur einer Technik: fuer die andere gibt es keinen Zustand, egal ob offen oder geschlossen
        for feld, stil in (("status_klassisch", "klassisch"), ("status_skating", "skating")):
            if technik != stil and d.get(feld) in leer:
                d[feld] = "nicht_angeboten"
                von[feld] = "aus der Technik der Loipe abgeleitet (nur " + technik + ")"
    if status in BEFAHRBAR and technik in ("klassisch", "skating", "beides"):
        for feld, stil in (("status_klassisch", "klassisch"), ("status_skating", "skating")):
            if d.get(feld) in leer:
                angeboten = technik in (stil, "beides")
                d[feld] = status if angeboten else "nicht_angeboten"
                von[feld] = "aus Gesamtstatus und Technik abgeleitet"
    if status == "geschlossen":
        for feld in ("status_klassisch", "status_skating"):
            if d.get(feld) in leer:
                d[feld] = "geschlossen"
                von[feld] = "aus Gesamtstatus abgeleitet"
        # Manche Seiten nennen bei "geschlossen" weiter die Gesamtlaenge als gespurt (Sachrang, Fischbachau, 23.12.2026)
        if d.get("gespurt_km") != 0:
            d["gespurt_km"] = 0.0
            von["gespurt_km"] = "Loipe geschlossen"
    elif status == "offen" and d.get("gespurt_km") is None and d.get("laenge_km") is not None:
        # eigener Schluessel: die Summen "gespurte km" der Seite zaehlen nur, was die Quelle meldet
        d["gespurt_geschaetzt_km"] = d["laenge_km"]
    d["abgeleitet"] = von
    return von
