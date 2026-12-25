"""Dubletten ueber mehrere Quellen (D15, P15).

Dieselbe Loipe steht oft bei mehreren Quellen: tirol.at fuehrt auch Bayrischzeller Loipen, die
Kitzbueheler Alpen dieselben Loipen wie tirol.at. Jede Loipe wird einmal gezeigt, und zwar von der
fuehrenden Quelle (kleinster rang in sources.yaml); die anderen Eintraege stehen dort als "auch bei".

Regel: zwei Eintraege verschiedener Quellen sind dieselbe Loipe, wenn
- der Name aehnlich ist (Vergleich ohne Ortsnamen und Fuellwoerter wie "Loipe", Aehnlichkeit >= 0,75)
  und die Startpunkte unter 300 m auseinander liegen, oder
- der Name gleich ist und die Startpunkte unter 2 km auseinander liegen (Quellen setzen den Start
  verschieden: Parkplatz, Ortsmitte, Einstieg), oder
- beide im selben Gebiet dieselbe Verbandsnummer tragen ("A7"), fast gleich lang sind und unter 500 m auseinander starten, oder
- einer Quelle die Koordinate fehlt, beide im selben Gebiet (oder derselben Region) liegen und der Name gleich ist.

Innerhalb einer Quelle (D18): tirol.at fuehrt manche Loipen zwei- bis fuenfmal mit demselben Namen und
demselben Startpunkt (alte Eintraege, die noch als geoeffnet gelten). Gleicher Name und Start unter 100 m
= derselbe Eintrag. Ebenso derselbe Name im selben Gebiet unter 3 km (Start und Ende derselben Loipe, Wildschoenau),
und ohne Koordinate derselbe Name mit gleicher Laenge und Technik im selben Gebiet (Schweiz Tourismus fuehrt
Andermatt/Sedrun ueber zwei Ortsseiten mit denselben Loipen). Es fuehrt der frischere Eintrag. Laengen ("12,5 km"), Nummern ("Nr. 2") und Technik zaehlen beim Namensvergleich nicht.
"""

import math
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache

from loipen.adapters.normalisierung import slugify

AEHNLICH = 0.75
NAH_KM = 0.3
GLEICH_NAH_KM = 2.0
FUELLWOERTER = {"loipe", "loipen", "loipennetz", "langlaufloipe", "langlaufloipen", "langlauf", "nr", "die", "der",
                "km", "klassisch", "skating", "und", "u", "barrierefrei"}
SELBE_QUELLE_KM = 0.1
KENNUNG_NAH_KM = 0.5
KENNUNG_LAENGE_ANTEIL = 0.2
SELBE_QUELLE_GEBIET_KM = 3.0
NAME_OHNE_NUMMER_AB = 3  # so viele Woerter muss ein Name haben, damit er trotz anderer Nummer zaehlt
# P24 AK 5: Teilstueck von Ort zu Ort ("Binta Pub – Hotel Tyrol"), nur dann entscheidet der Name statt der Nummer
VON_BIS = re.compile(r"[^\W\d_]{3,}[^–-]*\s[–-]\s+[^\W\d_]{3,}")
NUMMER = re.compile(r"(nr)?\d+[a-z]?")  # "nr1", "2", "8a"
# Loipennummern der Verbaende ("P4", "SC3a", "KU1"): im selben Gebiet eindeutig (P22)
KENNUNG = re.compile(r"[a-z]{1,2}\d{1,2}[a-z]?")


@dataclass
class Eintrag:
    id: int
    name: str
    quelle: str
    rang: int
    gebiet: str
    gebiet_name: str
    lat: float | None
    lon: float | None
    region: str = ""
    laenge_km: float | None = None
    technik: str = ""
    stand: float = 0.0  # Zeitstempel "Stand laut Quelle" bzw. Abruf; bei Doppeleintraegen einer Quelle fuehrt der frischere


def _ohne_loipe(t: str) -> str:
    """P30: "Weltcuploipe" = "Weltcup Loipe"; das angehaengte "loipe" zaehlt wie das Fuellwort."""
    for endung in ("loipen", "loipe"):
        if t.endswith(endung) and len(t) - len(endung) >= 3:
            return t[: -len(endung)]
    return t


ALLERWELTSNAMEN = {"orts", "dorf", "moos", "nacht", "verbindungs"}  # Ortsloipe, Dorfloipe, Moosloipe, Nachtloipe, Verbindungsloipe

NAMEN_MERKEN = 20_000  # reichlich fuer alle Loipennamen, aber nicht unbegrenzt


@lru_cache(maxsize=NAMEN_MERKEN)
def woerter(name: str, gebiet_name: str = "") -> tuple[str, ...]:
    ort = set(slugify(gebiet_name).split("-")) if gebiet_name else set()
    return tuple(_ohne_loipe(t) for t in slugify(name).split("-") if t and t not in FUELLWOERTER and t not in ort
                 and not NUMMER.fullmatch(t) and not KENNUNG.fullmatch(t))


@lru_cache(maxsize=NAMEN_MERKEN)
def kennungen(name: str) -> set[str]:
    return frozenset(t for t in slugify(name).split("-") if KENNUNG.fullmatch(t) and not NUMMER.fullmatch(t))


@lru_cache(maxsize=NAMEN_MERKEN)
def nummern(name: str) -> set[str]:
    """Loipennummern im Namen: '01 Toblacher Stadionrunde' -> {'1'}, 'Loipe Biathlonzentrum 1B' -> {'1b'}.

    Zahlen vor 'km'/'m' sind Laengen und zaehlen nicht ('Rennloipe Tavella 1- 5 km' -> {'1'})."""
    ohne_laenge = re.sub(r"\d+(?:[.,]\d+)?\s*(?:km|m)\b", " ", name, flags=re.I)
    # "11 B Val Fonda Runde" = "11B Toblach: Val Fonda Runde"
    t = slugify(re.sub(r"\b(\d+)\s+([A-Za-z])\b", r"\1\2", ohne_laenge)).split("-")
    return frozenset(re.sub(r"^(nr)?0*(?=\d)", "", x) for x in t if NUMMER.fullmatch(x))


@lru_cache(maxsize=NAMEN_MERKEN)
def schluessel(name: str, gebiet_name: str = "") -> str:
    return "".join(woerter(name, gebiet_name))


def _km(a: Eintrag, b: Eintrag) -> float | None:
    if None in (a.lat, a.lon, b.lat, b.lon):
        return None
    return math.hypot((a.lat - b.lat) * 111.2, (a.lon - b.lon) * 111.2 * math.cos(math.radians(a.lat)))


def _selbe_kennung(a: Eintrag, b: Eintrag) -> bool:
    """P22 (23.12.2026): gleiche Verbandsnummer und fast gleiche Laenge ("A7 Gasse" 5,5 km = "Schlittenloipe Gasse in
    Leutasch | A7" 4,7 km, beide am selben Start)."""
    ka = kennungen(a.name)
    if not ka or ka != kennungen(b.name) or a.laenge_km is None or b.laenge_km is None:
        return False
    return abs(a.laenge_km - b.laenge_km) <= KENNUNG_LAENGE_ANTEIL * max(a.laenge_km, b.laenge_km)


def _nur_eine_nachtrunde(a: Eintrag, b: Eintrag) -> bool:
    """P99: die kurze beleuchtete Runde am Start der grossen Loipe ("Nachtloipe Emmereiser Moos" 2 km, "Emmereiser Moos Loipe" 9 km)."""
    if ("nacht" in a.name.lower()) == ("nacht" in b.name.lower()) or not a.laenge_km or not b.laenge_km:
        return False
    return max(a.laenge_km, b.laenge_km) > 2 * min(a.laenge_km, b.laenge_km)


def gleich(a: Eintrag, b: Eintrag) -> bool:
    if a.quelle == b.quelle:
        if kurzname(a.name).lower() != kurzname(b.name).lower():
            return False
        abstand = _km(a, b)
        if abstand is not None:
            return abstand < SELBE_QUELLE_KM or (a.gebiet == b.gebiet and abstand < SELBE_QUELLE_GEBIET_KM)
        # D18 AK 3: ohne Koordinate nur bei gleicher Laenge und Technik (Sonthofen: drei Einstiege gleichen Namens)
        return (a.gebiet == b.gebiet and a.laenge_km is not None and a.laenge_km == b.laenge_km
                and a.technik == b.technik)
    ka, kb = schluessel(a.name, a.gebiet_name), schluessel(b.name, b.gebiet_name)
    if not ka or not kb:
        # P32: der Name besteht nur aus dem Ortsnamen ("Loipe Hinterriss" im Gebiet Hinterriß); gleicher Name im
        # gleichen Gebiet ist dieselbe Loipe
        return a.gebiet == b.gebiet and kurzname(a.name).lower() == kurzname(b.name).lower()
    if _nur_eine_nachtrunde(a, b):
        return False
    abstand = _km(a, b)
    if abstand is not None and abstand < KENNUNG_NAH_KM and a.gebiet == b.gebiet and _selbe_kennung(a, b):
        return True
    if abstand is not None and abstand >= max(NAH_KM, GLEICH_NAH_KM):
        return False  # zu weit weg, egal wie aehnlich (spart den teuren Namensvergleich)
    if abstand is None:
        # D18: Gebietsgrenzen setzen die Quellen verschieden (Seefeld/Leutasch), die Region ist dieselbe
        selbe = a.gebiet == b.gebiet or (a.region and a.region == b.region)
        if not selbe:
            return False
        ca, cb = kennungen(a.name), kennungen(b.name)
        if ca and cb:
            # P22: Verbandsnummern entscheiden ("P4 - Gerntal" = "P4 - Loipe Pletzach-Gern", BH1 ist nicht BH3)
            return ca == cb
        na, nb = nummern(a.name), nummern(b.name)
        if na and nb and na != nb:
            # P24: verschiedene Loipennummern sind verschiedene Loipen ("11 Nordic Arena - Gemärk" ist nicht
            # "11A Gemärk - Nordic Arena (Variante)", "1B" nicht "2B"); Laengen ("5 km") zaehlen nicht.
            # P24 AK 5: Nummeriert ein Verband seine Teilstuecke je Quelle anders, entscheidet der ausfuehrliche Name in
            # gleicher Reihenfolge ("05 Teilstück Gsiesertal Loipe: Binta Pub – Hotel Tyrol" = "01/3 Teilstück ...")
            wa, wb = woerter(a.name, a.gebiet_name), woerter(b.name, b.gebiet_name)
            return (a.gebiet == b.gebiet and len(wa) >= NAME_OHNE_NUMMER_AB and wa == wb
                    and bool(VON_BIS.search(a.name) and VON_BIS.search(b.name)))
        # P24: liegen die Eintraege in verschiedenen Gebieten derselben Region, fallen beide Ortsnamen weg
        # ("25 Niederdorf - Marathonloipe" in Prags und in Niederdorf)
        orte = f"{a.gebiet_name} {b.gebiet_name}"
        ka, kb = schluessel(a.name, orte), schluessel(b.name, orte)
        # gleiche Woerter in anderer Reihenfolge: "C9 - Plaik" = "Plaik Loipe (C9)"
        wa, wb = set(woerter(a.name, orte)), set(woerter(b.name, orte))
        klein, gross = sorted((wa, wb), key=len)
        # P64: ein Zubringer oder eine Verbindung ist nicht die Loipe, zu der sie fuehrt ("Zubringer Alter Hagen", "Alter Hagen")
        if any(any(w.startswith(art) for w in wa) != any(w.startswith(art) for w in wb) for art in ("zubringer", "verbindung")):
            return False
        # P87, P98: "Ortsloipe" oder "Moosloipe" heisst in vielen Orten eine; ohne Koordinate sind zwei in verschiedenen
        # Gebieten nicht dieselbe, ausser beide tragen dieselbe Loipennummer ("133 Zernez Dorfloipe")
        if a.gebiet != b.gebiet and wa and wa == wb and wa <= ALLERWELTSNAMEN and not (na and na == nb):
            return False
        # ein einzelnes gemeinsames Wort reicht nicht ("Waldloipe" ist nicht "Waldloipe Alpenbad")
        # 11.12.2026: "Runde" ist ein Allerweltswort ("Grasse-Runde" = "Grasse", kaunertal.com und tirol.at)
        ohne_runde = (wa - {"runde"}), (wb - {"runde"})
        return (ka == kb or (len(klein) >= 2 and klein <= gross)
                or (ohne_runde[0] == ohne_runde[1] and bool(ohne_runde[0])))
    return ((abstand < NAH_KM and SequenceMatcher(None, ka, kb).ratio() >= AEHNLICH)
            or (ka == kb and abstand < GLEICH_NAH_KM))


def _naehe(b: Eintrag, e: Eintrag) -> tuple:
    """Rangfolge unter passenden Eintraegen: gleicher Name, gleiche Nummern, aehnlichster Schluessel, kleinster Abstand,
    kleinster Laengenunterschied (P64: zwei Ziegenhellenloipen, 7,0 und 8,7 km, ohne Koordinate)."""
    laenge = abs(b.laenge_km - e.laenge_km) if None not in (b.laenge_km, e.laenge_km) else 1e9
    abstand = _km(b, e)
    return (kurzname(b.name).lower() == kurzname(e.name).lower(), nummern(b.name) == nummern(e.name),
            SequenceMatcher(None, schluessel(b.name, b.gebiet_name), schluessel(e.name, e.gebiet_name)).ratio(),
            -(abstand if abstand is not None else 1e9), -laenge)


LAT_KM = 111.2
MAX_NAH_KM = max(NAH_KM, GLEICH_NAH_KM, SELBE_QUELLE_KM, SELBE_QUELLE_GEBIET_KM)


def _sicher_verschieden(a: Eintrag, b: Eintrag) -> bool:
    """Billige Vorpruefung fuer gleich(): liegen die Breitengrade schon weiter auseinander als jede Naehegrenze
    (der Abstand ist mindestens der Breitenunterschied), ist das Ergebnis False, ausser bei verschiedenen Quellen,
    wenn ein Name nur aus dem Ortsnamen besteht (dann entscheidet gleich() ohne Abstand)."""
    if None in (a.lat, a.lon, b.lat, b.lon) or abs(a.lat - b.lat) * LAT_KM < MAX_NAH_KM:
        return False
    return a.quelle == b.quelle or bool(schluessel(a.name, a.gebiet_name) and schluessel(b.name, b.gebiet_name))


def finde_dubletten(eintraege: list[Eintrag], fest: dict[int, set[int]] | None = None) -> dict[int, int]:
    """id des verdeckten Eintrags -> id des fuehrenden. Fuehrend ist der kleinste Rang, dann die kleinste id.
    fest: von Hand zugeordnete Eintraege (P91, id -> ids derselben Loipe), gehen dem Namensvergleich vor."""
    fest = fest or {}
    reihenfolge = sorted(eintraege, key=lambda e: (e.rang, e.id))
    fuehrend: dict[int, int] = {}
    behalten: list[Eintrag] = []
    for e in reihenfolge:
        # P32: von mehreren passenden Eintraegen gewinnt der aehnlichste ("Rinn - Panoramaloipe 2" gehoert zu
        # "Panoramaloipe 2", nicht zur zuerst gefundenen "Panoramaloipe 3" in 200 m Abstand)
        von_hand = {fuehrend.get(i, i) for i in fest.get(e.id, ())}
        kandidaten = ([b for b in behalten if b.id in von_hand]
                      or [b for b in behalten if not _sicher_verschieden(b, e) and gleich(b, e)])
        treffer = max(kandidaten, key=lambda b: _naehe(b, e), default=None)
        if treffer:
            fuehrend[e.id] = treffer.id
        else:
            behalten.append(e)
    # D18 AK 3: bei Doppeleintraegen derselben Quelle fuehrt der frischere Eintrag
    nach_id = {e.id: e for e in eintraege}
    for versteckt, alt in list(fuehrend.items()):
        neu, vorher = nach_id[versteckt], nach_id[alt]
        if neu.quelle == vorher.quelle and neu.stand > vorher.stand and alt not in fuehrend:
            for k, v in list(fuehrend.items()):
                if v == alt:
                    fuehrend[k] = versteckt
            del fuehrend[versteckt]
            fuehrend[alt] = versteckt
    return fuehrend


@lru_cache(maxsize=NAMEN_MERKEN)
def kurzname(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip()
