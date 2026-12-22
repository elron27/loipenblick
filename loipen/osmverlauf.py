"""D28: Angaben aus OpenStreetMap entlang der bekannten Strecke einer Loipe (Parkplaetze, Technik, Schwierigkeit, Licht).

Fuer viele Loipen kennen wir die Strecke, aber keinen Startpunkt (Loipenportal) oder keine Technik. Die Suche "nahe am Start"
(loipen/osmloipen.py) laeuft dort ins Leere oder trifft Nachbarloipen. Hier zaehlen nur nordische Pisten, die auf der Strecke
selbst liegen:

- Ein Streckenpunkt gilt als belegt, wenn hoechstens AUF_DER_STRECKE_KM entfernt ein Weg mit piste:type=nordic verlaeuft, der
  das Feld traegt. Ein Wert gilt, wenn mindestens DECKUNG aller Streckenpunkte belegt sind und MEHRHEIT davon dasselbe sagen.
- Parkplaetze: oeffentliche amenity=parking hoechstens PARK_START_KM vom ersten Streckenpunkt bzw. Startpunkt oder PARK_WEG_KM
  neben der Strecke. Sie ergaenzen config/osm/<region>.yaml und heissen auf der Seite "im Gebiet", wenn sie nicht am Start liegen.

scripts/osm_verlauf.py sammelt die Rohdaten auf einem GitHub-Runner und wertet sie mit diesen Regeln aus.
Lizenz: ODbL 1.0, © OpenStreetMap-Mitwirkende.
"""

import math
from collections import defaultdict

from loipen import osm
from loipen.osmloipen import MEHRHEIT, stammdaten_aus

AUF_DER_STRECKE_KM = 0.03
DECKUNG = 0.5
SCHRITT_KM = 0.05       # Abtastung der Strecke und der OSM-Wege
ZELLE = 0.005           # Rasterweite in Grad (rund 550 m x 370 m) fuer die Nachbarsuche
PARK_START_KM = 0.5
PARK_WEG_KM = 0.3
PARK_JE_LOIPE = 2
FELDER = ("technik", "schwierigkeit", "nachtloipe")
HINWEIS = "laut OpenStreetMap, Wege auf der Strecke"

Punkt = tuple[float, float]


def abtasten(linie: list, schritt_km: float = SCHRITT_KM) -> list[Punkt]:
    """Punkte in gleichmaessigem Abstand auf einer Linie [[lat, lon], ...], damit lange Geraden nicht untergehen."""
    punkte = [(linie[0][0], linie[0][1])] if linie else []
    for a, b in zip(linie, linie[1:]):
        n = max(1, math.ceil(osm.km((a[0], a[1]), (b[0], b[1])) / schritt_km))
        punkte += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return punkte


def _zelle(p) -> tuple[int, int]:
    return math.floor(p[0] / ZELLE), math.floor(p[1] / ZELLE)


class Raster:
    """Punkte mit Anhang, schnell nach Naehe abfragbar. Der Suchradius muss kleiner als eine Zelle sein (rund 0,33 km)."""

    def __init__(self):
        self.zellen: dict[tuple[int, int], list] = defaultdict(list)

    def lege(self, punkt, anhang) -> None:
        self.zellen[_zelle(punkt)].append((punkt, anhang))

    def nahe(self, punkt, radius_km: float):
        """(Abstand, Anhang) aller Punkte im Umkreis."""
        zy, zx = _zelle(punkt)
        dy = math.ceil(radius_km / (ZELLE * 111.2))
        dx = math.ceil(radius_km / (ZELLE * 111.2 * max(0.2, math.cos(math.radians(punkt[0])))))
        for y in range(zy - dy, zy + dy + 1):
            for x in range(zx - dx, zx + dx + 1):
                for q, anhang in self.zellen.get((y, x), ()):
                    if (d := osm.km(punkt, q)) <= radius_km:
                        yield d, anhang


def wege_raster(wege: list[dict]) -> Raster:
    """Raster der nordischen Wege [{id, tags, linie}] mit den daraus ablesbaren Feldern."""
    raster = Raster()
    for w in wege:
        werte = stammdaten_aus({"id": w["id"], "tags": w["tags"], "linien": []})
        werte = {f: werte[f] for f in FELDER if f in werte}
        if werte:
            for p in abtasten(w["linie"]):
                raster.lege(p, (w["id"], werte))
    return raster


def werte_auf_der_strecke(linien: list[list], raster: Raster) -> dict:
    """{technik, schwierigkeit, nachtloipe, hinweise, url} aus den OSM-Wegen, die auf der Strecke (einer oder mehreren Linien) liegen."""
    punkte = [p for linie in linien for p in abtasten(linie)]   # je Linie: die Luecke dazwischen gehoert nicht zur Strecke
    stimmen: dict[str, dict] = {f: defaultdict(int) for f in FELDER}
    wege: dict[str, int] = defaultdict(int)
    for p in punkte:
        naechster: dict[str, tuple] = {}
        for d, (wid, werte) in raster.nahe(p, AUF_DER_STRECKE_KM):
            for f, v in werte.items():
                if f not in naechster or d < naechster[f][0]:
                    naechster[f] = (d, v, wid)
        for f, (_, v, wid) in naechster.items():
            stimmen[f][v] += 1
            wege[wid] += 1
    ergebnis: dict = {}
    for f, zahl in stimmen.items():
        summe = sum(zahl.values())
        if not summe or summe < DECKUNG * len(punkte):
            continue
        wert, anzahl = max(zahl.items(), key=lambda x: x[1])
        if anzahl >= MEHRHEIT * summe:
            ergebnis[f] = wert
    if ergebnis:
        ergebnis["hinweise"] = {f: HINWEIS for f in ergebnis}
        ergebnis["url"] = f"https://www.openstreetmap.org/{max(wege, key=wege.get)}"
    return ergebnis


def parkplaetze_an(strecken: list[list], start: Punkt | None, raster: Raster) -> list[tuple[float, dict]]:
    """Bis zu PARK_JE_LOIPE Parkplaetze je Loipe [(Abstand zum Start in km, Parkplatz)]: am Start zuerst, sonst neben der Strecke."""
    beginn = start or (tuple(strecken[0][0][:2]) if strecken else None)
    if beginn is None:
        return []
    am_start = {p["id"]: (d, p) for d, p in raster.nahe(beginn, PARK_START_KM)}
    if not am_start:
        for linie in strecken:
            for punkt in abtasten(linie, 0.1):
                for _, p in raster.nahe(punkt, PARK_WEG_KM):
                    am_start.setdefault(p["id"], (osm.km(beginn, (p["lat"], p["lon"])), p))
    # benannte Parkplaetze und solche mit Gebuehrangabe helfen mehr als der naechste namenlose
    return sorted(am_start.values(), key=lambda x: (x[0] - 0.15 * bool(x[1].get("name")) - 0.15 * bool(x[1].get("gebuehr_text")),
                                                    x[1]["id"]))[:PARK_JE_LOIPE]


def parkplatz_mit_gebuehr(strecken: list[list], start: Punkt | None, raster: Raster, radius_km: float = 1.0) -> dict | None:
    """Der naechste Parkplatz neben Strecke oder Start, bei dem OSM sagt, ob er etwas kostet."""
    punkte = [p for linie in strecken for p in abtasten(linie, 0.2)] + ([start] if start else [])
    treffer = [(d, p["id"], p) for q in punkte for d, p in raster.nahe(q, radius_km) if p.get("gebuehr_text")]
    return min(treffer, key=lambda x: x[:2])[2] if treffer else None
