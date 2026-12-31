"""Gemeinde- und Vereinsseiten mit Loipenbericht (P86 bis P90, 24.12.2026).

Jede Seite nennt den Zustand je Loipe im HTML, jede anders aufgebaut. Eine Leseregel je Seite (Funktion lese_*) liefert Zeilen
(Name, Zustand, Laenge ...), der gemeinsame GemeindeseitenAdapter macht daraus LoipenDaten. Schnappschuesse vom 24.12.2026 liegen
unter tests/fixtures/<quelle>/2026-12-24, der Befund je Seite steht an der Leseregel.

Gemeinsame Angaben in sources.yaml (config):
  seiten: Pfade der Berichte; {pfad, gebiet} fuer Seiten mit eigenem Gebiet
  default_gebiet / gebiet_map: Gebiet der Loipen, die Karte nach Ortschaft oder source_key
  namen: Name der Quelle -> Anzeigename (die Quelle sagt oft nur "Ortsloipe")
  auslassen: source_keys, die eine andere Quelle schon fuehrt
  lagen: source_key -> [lat, lon], Startpunkt laut Detailseite des Betreibers
Schneehoehen eines Berichts mit Stand kommen nur in den Rohtext: als Zahl wuerden sie ein altes "gespurt" belegen (hat_beleg).
"""

import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from urllib.parse import urljoin

import httpx
from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import (BERLIN, nennt_beleuchtung, normiere_schwierigkeit, normiere_zustand, parse_datum,
                                            parse_laenge_km, parse_zahl, slugify)
from loipen.fetcher import HttpFehler, RobotsVerbot
from loipen.models import Status, Technik

SEITEN_MAX = 10
BELEG_TAGE = 7  # wie BELEG_STAND_TAGE in ablauf.py


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall()).replace("\xa0", " ")).strip()


# --- Zustand -----------------------------------------------------------------------------------------------------------

_NEGATIV = re.compile(r"\b(?:noch )?nicht (?:mehr )?(?:befahrbar|gespurt|präpariert|gewalzt|geöffnet|möglich)\b"
                      r"|\b(?:gesperrt|geschlossen)\b", re.I)
_POSITIV = re.compile(r"\b(?:befahrbar|gespurt|präpariert|gewalzt|geöffnet|möglich)\b", re.I)
_EINGESCHRAENKT = re.compile(r"\b(?:teilweise|eingeschränkt|bedingt|stellenweise)\b", re.I)
_GESPURT_AM = re.compile(r"^(?:frisch )?gespurt am (\d{1,2})\.\s?(\d{1,2})\.(?:\d{4})?", re.I)
# Zusatz nach "gespurt am ...", der am Zustand nichts aendert; jeder andere ("inzwischen abgetaut") macht ihn unbekannt
_GESPURT_ZUSATZ = re.compile(r"^[\s,;.]*(?:(?:mit kunstschnee|beschneit|teilweise|eingeschränkt|stellenweise)[\s,;.]*)*(?:beleuchtet\b.*)?$", re.I)
# Zwischen "ist" und dem Zustand nur bekannte Beiwoerter: "ist kaum befahrbar" und "ist morgen geoeffnet" sind nicht offen
_IST_OFFEN = re.compile(r"\b(?:ist|sind)(?: (?:frisch|wieder|gut|sehr|bestens|derzeit|aktuell|teilweise|eingeschränkt|bedingt|stellenweise)){0,3}"
                        r" (?:befahrbar|gespurt|präpariert|geöffnet|offen|möglich)\b", re.I)
# Ankuendigung, Bedingung oder Einwand: "moeglich ab Freitag", "gespurt, aber nicht empfohlen"; "ab Parkplatz" ist nur ein Ort
_BEDINGUNG = re.compile(r"\b(?:wenn|sobald|sofern|falls|bis|sowie|solange|voraussichtlich|aber|jedoch|kein\w*)\b"
                        r"|\bab (?:\d|morgen|übermorgen|nächste\w*|kommende\w*|dem|(?:mon|diens|donners|frei|sams|sonn)tag|mittwoch)"
                        r"|\b(?:ob|wann|nein)\b|\?", re.I)  # "Ob gespurt wird, ist offen" heisst: unentschieden
_OHNE_AUSSAGE = {"", "-", "–"}


def deute_zustand(roh: str) -> tuple[Status, bool]:
    """(Status, bekannt). Erst die gemeinsame Worttabelle, dann die Satzmuster der Gemeindeseiten; Widerspruechliches bleibt unbekannt."""
    if roh.strip() in _OHNE_AUSSAGE:
        return Status.UNBEKANNT, True
    if roh.strip().lower() == "gewalzt":
        return Status.OFFEN, True
    status, bekannt = normiere_zustand(roh)
    if bekannt:
        return status, True
    if _NEGATIV.search(roh):
        rest = _NEGATIV.sub(" ", roh)
        return (Status.UNBEKANNT, False) if _POSITIV.search(rest) else (Status.GESCHLOSSEN, True)
    if m := _GESPURT_AM.match(roh.strip()):
        if not _GESPURT_ZUSATZ.match(roh.strip()[m.end():]):
            return Status.UNBEKANNT, False
    elif _BEDINGUNG.search(roh):
        return Status.UNBEKANNT, False
    if m or _IST_OFFEN.search(roh):
        return (Status.EINGESCHRAENKT if _EINGESCHRAENKT.search(roh) else Status.OFFEN), True
    return Status.UNBEKANNT, False


def _stand_der_spur(roh: str, stand: datetime | None) -> datetime | None:
    """Liegt "gespurt am 05.12." mehr als BELEG_TAGE vor dem Stand des Berichts, zaehlt der Tag der Spur, nicht der Bericht."""
    m = _GESPURT_AM.match(roh.strip())
    if not m or stand is None:
        return stand
    try:
        spur = datetime(stand.year, int(m.group(2)), int(m.group(1)), tzinfo=BERLIN)
        if spur > stand + timedelta(days=1):  # "gespurt am 30.12." im Bericht vom Januar
            spur = spur.replace(year=stand.year - 1)
    except ValueError:
        return stand
    return spur if stand - spur > timedelta(days=BELEG_TAGE) else stand


def _zusammen(klassisch: Status | None, skating: Status | None) -> Status:
    """Zustand der Loipe aus beiden Techniken: der bessere bekannte Wert."""
    for s in (Status.OFFEN, Status.EINGESCHRAENKT):
        if s in (klassisch, skating):
            return s
    werte = {s for s in (klassisch, skating) if s is not None}
    return Status.GESCHLOSSEN if werte == {Status.GESCHLOSSEN} else Status.UNBEKANNT


def _technik(text: str) -> Technik:
    kl, sk = re.search(r"klassi", text, re.I), re.search(r"skating", text, re.I)
    return Technik.BEIDES if kl and sk else Technik.KLASSISCH if kl else Technik.SKATING if sk else Technik.UNBEKANNT


_EINE_LAENGE = re.compile(r"^(?:ca\.\s*)?\d+(?:[.,]\d+)?\s*k?m$", re.I)


def _laenge(text: str) -> float | None:
    """Nur eine einzelne Laenge; '2-15 km' und '2,9 + 2,1 km' bleiben leer."""
    return parse_laenge_km(re.sub(r"^ca\.\s*", "", text.strip(), flags=re.I)) if _EINE_LAENGE.match(text.strip()) else None


_MONATE = ["januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "dezember"]


def _datum_wort(text: str) -> datetime | None:
    """'Winterbericht 18. Dezember 2026' -> 18.12.2026."""
    m = re.search(r"(\d{1,2})\.\s*([A-Za-zä]+)\s+(\d{4})", text)
    if not m or m.group(2).lower() not in _MONATE:
        return None
    try:
        return datetime(int(m.group(3)), _MONATE.index(m.group(2).lower()) + 1, int(m.group(1)), tzinfo=BERLIN)
    except ValueError:
        return None


# --- Zeilen und Adapter --------------------------------------------------------------------------------------------------


@dataclass
class Zeile:
    name: str
    zustand: str = ""                 # ein Zustand fuer die ganze Loipe
    klassisch: str | None = None      # oder je Technik; None = die Seite fuehrt die Technik hier nicht
    skating: str | None = None
    technik: Technik | None = None    # None = aus klassisch/skating
    laenge_km: float | None = None
    schwierigkeit: str = ""
    ort: str = ""
    key: str | None = None            # None = aus dem Namen der Quelle
    url: str | None = None
    schneehoehe_cm: int | None = None
    kunstschnee: bool | None = None
    nachtloipe: bool | None = None
    verlauf: list[tuple[float, float]] | None = None
    lage: tuple[float, float] | None = None  # Startpunkt laut Seite
    stand: datetime | None = None     # eigener Stand der Zeile, sonst gilt der Stand der Seite
    stand_ist_spurung: bool = False   # der eigene Stand ist der Zeitpunkt der letzten Spur
    zusatz: str = ""                  # nur fuer den Rohtext


@dataclass
class Bericht:
    zeilen: list[Zeile] = field(default_factory=list)
    stand: datetime | None = None
    weitere: list[str] = field(default_factory=list)  # Adressen weiterer Seiten derselben Liste


Leser = Callable[[Selector, str], Bericht]


def _aufgeteilt(zeilen: list[Zeile], aufteilen: dict[str, list[str]]) -> list[Zeile]:
    """Ein Eintrag fuer mehrere Loipen ("Kleine und große Loipe Hinang"): der Zustand gilt fuer jede, die Laenge nur fuer alle zusammen."""
    return [t for z in zeilen for t in ([replace(z, name=n, key=None, laenge_km=None) for n in aufteilen[z.name]] if z.name in aufteilen else [z])]


KML_LUECKE_M = 200  # Teilstuecke, die weiter auseinander enden, gehoeren nicht zu einer durchgehenden Linie


def _abstand_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot((a[0] - b[0]) * 111_200, (a[1] - b[1]) * 111_200 * math.cos(math.radians(a[0])))


def kml_verlauf(kml: str) -> list[tuple[float, float]] | None:
    """Linien (LineString) einer KML als (Breite, Laenge). Nur Linien: der Startpunkt (Point) liegt am Ende der Datei und
    wuerde sonst als letzter Streckenpunkt angehaengt. Teilstuecke werden nur verbunden, wenn sie aneinander anschliessen
    (hoechstens KML_LUECKE_M Luecke); sonst gilt die laengste zusammenhaengende Linie, ohne erfundene Geraden."""
    ketten: list[list[tuple[float, float]]] = []
    for block in re.findall(r"<LineString>.*?<coordinates>(.*?)</coordinates>", kml, flags=re.S):
        linie = []
        for zeile in block.split():
            teile = zeile.split(",")
            if len(teile) >= 2:
                try:
                    linie.append((float(teile[1]), float(teile[0])))  # KML: Laenge, Breite, Hoehe
                except ValueError:
                    continue
        if len(linie) < 2:
            continue
        if ketten and _abstand_m(ketten[-1][-1], linie[0]) <= KML_LUECKE_M:
            ketten[-1] += linie
        else:
            ketten.append(linie)
    if not ketten:
        return None
    laenge = lambda k: sum(_abstand_m(a, b) for a, b in zip(k, k[1:], strict=False))  # noqa: E731
    return max(ketten, key=laenge)


class GemeindeseitenAdapter:
    """stand_pflicht: die Seite nennt sonst immer einen Stand; fehlt er, gibt es eine Warnung.
    vorab: aendert den Quelltext, bevor er zerlegt wird."""

    def __init__(self, leser: Leser, stand_pflicht: bool = False, vorab: Callable[[str], str] | None = None):
        self.leser = leser
        self.vorab = vorab or (lambda seite: seite)
        self.stand_pflicht = stand_pflicht

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        base = base_url.rstrip("/")
        # (Adresse, Gebiet, Folgeseite einer Liste?)
        offen = [(base + p, None, False) if isinstance(p, str) else (base + p["pfad"], p["gebiet"], False) for p in config["seiten"]]
        gelesen: set[str] = set()
        keys: set[str] = set()
        aufteilen = config.get("aufteilen") or {}
        nicht_gefunden = set(aufteilen)
        while offen:
            url, gebiet, folge = offen.pop(0)
            if url in gelesen or (folge and len(gelesen) >= SEITEN_MAX):
                continue
            gelesen.add(url)
            try:
                bericht = self.leser(Selector(self.vorab(fetcher.get(url))), url)
            except HttpFehler as e:
                if len(config["seiten"]) == 1 and not folge:
                    raise  # die einzige Seite fehlt: der Lauf gilt als fehlgeschlagen
                ergebnis.warnungen.append(f"Seite nicht gelesen: {e}")
                ergebnis.vollstaendig = False
                continue
            offen += [(u, gebiet, True) for u in bericht.weitere]
            if not bericht.zeilen:
                if not folge:  # eine leere Folgeseite ist das Ende der Liste
                    ergebnis.warnungen.append(f"Keine Loipen auf {url} gefunden, Seitenaufbau geändert?")
                    ergebnis.vollstaendig = False
                continue
            if self.stand_pflicht and bericht.stand is None:
                ergebnis.warnungen.append(f"Kein Stand auf {url} gefunden")
            nicht_gefunden -= {z.name for z in bericht.zeilen}
            for z in _aufgeteilt(bericht.zeilen, aufteilen):
                d = self._loipe(z, bericht.stand, url, gebiet, config)
                if d.source_key in (config.get("auslassen") or []):
                    continue
                if config.get("kml_pfad") and z.key and z.verlauf is None and d.source_key not in keys:
                    z = replace(z, verlauf=self._lies_kml(base + config["kml_pfad"].format(key=z.key), fetcher, ergebnis, z.name))
                    d = self._loipe(z, bericht.stand, url, gebiet, config)
                if d.source_key in keys:
                    ergebnis.warnungen.append(f"{z.name} steht doppelt auf {url}, zweiter Eintrag nicht gelesen")
                    continue
                keys.add(d.source_key)
                if d.status_rohtext is None:
                    ergebnis.warnungen.append(f"Kein Zustand bei {z.name} auf {url}")
                ergebnis.loipen.append(d)
        # Faellt eine Loipe weg, weil die Seite ihre Zeile anders schreibt, soll sie nicht still verschwinden (B29)
        if ergebnis.vollstaendig and len(ergebnis.loipen) < int(config.get("erwartet") or 0):
            ergebnis.warnungen.append(f"Nur {len(ergebnis.loipen)} von {config['erwartet']} Loipen auf {base} gelesen, Seitenaufbau geändert?")
            ergebnis.vollstaendig = False
        if ergebnis.vollstaendig:  # sonst fehlt nur die Seite
            ergebnis.warnungen += [f"Eintrag zum Aufteilen nicht gefunden, umbenannt? {n}" for n in sorted(nicht_gefunden)]
        return ergebnis

    @staticmethod
    def _lies_kml(url: str, fetcher: Fetcher, ergebnis: AdapterErgebnis, name: str) -> list[tuple[float, float]] | None:
        """Streckenverlauf aus der KML-Datei, die die Seite je Loipe anbietet (lungau.at, 27.12.2026).
        Eine fehlende oder gesperrte Datei kostet nur den Verlauf dieser Loipe, nicht den Lauf."""
        try:
            kml = fetcher.get(url)
        except (HttpFehler, RobotsVerbot, httpx.HTTPError) as e:
            ergebnis.warnungen.append(f"{name}: kein Streckenverlauf ({type(e).__name__}: {e})")
            return None
        return kml_verlauf(kml)

    @staticmethod
    def _loipe(z: Zeile, stand: datetime | None, url: str, gebiet: str | None, config: dict) -> LoipenDaten:
        key = z.key or slugify(z.name)
        if gebiet:  # zwei Seiten einer Quelle fuehren denselben Namen ("Anschluss Guckas")
            key = f"{gebiet}-{key}"
        karte = config.get("gebiet_map") or {}
        slug = gebiet or karte.get(key) or karte.get(z.ort) or config["default_gebiet"]
        d = LoipenDaten(source_key=key, name=(config.get("namen") or {}).get(z.name, z.name), source_url=z.url or url, gebiet_slug=slug)
        if z.klassisch is not None or z.skating is not None:
            teile = []
            for feld, roh in (("klassisch", z.klassisch), ("skating", z.skating)):
                if roh is None:
                    continue
                status, bekannt = deute_zustand(roh)
                setattr(d, f"status_{feld}", status)
                teile.append(f"{feld} {roh}")
                if not bekannt:
                    d.unbekannte_begriffe.append(("status", roh))
            d.status = _zusammen(d.status_klassisch, d.status_skating)
            d.status_rohtext = ", ".join(teile)
            d.technik = _technik(d.status_rohtext)
        else:
            d.status, bekannt = deute_zustand(z.zustand)
            d.status_rohtext = z.zustand or None
            if not bekannt:
                d.unbekannte_begriffe.append(("status", z.zustand))
        if z.technik is not None:
            d.technik = z.technik
        d.schwierigkeit, bekannt = normiere_schwierigkeit(z.schwierigkeit)
        if not bekannt:
            d.unbekannte_begriffe.append(("schwierigkeit", z.schwierigkeit))
        d.laenge_km, d.schneehoehe_cm, d.kunstschnee = z.laenge_km, z.schneehoehe_cm, z.kunstschnee
        if z.kunstschnee:
            d.stammdaten["merkmale"] = ["kunstschnee"]  # D19 AK 7: beschneite Loipen misst man nicht am Schnee im Tal
        d.nachtloipe, d.verlauf = z.nachtloipe, z.verlauf
        d.quelle_aktualisiert_at = _stand_der_spur(z.zustand, z.stand or stand)
        d.stand_ist_spurung = bool(z.stand and z.stand_ist_spurung)
        d.zustand_gelesen = True  # diese Seite war da, auch wenn eine andere der Quelle ausfiel (B28)
        lage = (config.get("lagen") or {}).get(key) or z.lage or (z.verlauf[0] if z.verlauf else None)
        if lage:
            d.lat, d.lon = lage
        # kein d.hinweis: ablauf.py setzt dort bei Offen ohne Beleg die Begruendung (OFFEN_OHNE_BELEG)
        d.rohtext = "; ".join(t for t in (z.name, d.status_rohtext, z.schwierigkeit, z.ort, z.zusatz) if t)
        return d


# --- Leseregeln ----------------------------------------------------------------------------------------------------------


def lese_oberharz(sel: Selector, url: str) -> Bericht:
    """oberharz.de, Wintersportbericht: Tabelle Loipe / Ortschaft / Schwierigkeitsgrad / Laenge / gespurt; kein Stand."""
    b = Bericht()
    for tr in sel.css("#tx_wsport__loipe table tbody tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) >= 5:
            km = _laenge(td[3])
            b.zeilen.append(Zeile(td[0], zustand=td[4], ort=td[1], schwierigkeit=td[2], technik=_technik(td[0]),
                                  laenge_km=km if km and km >= 0.1 else None,  # "0.01km" bei einer Abkuerzung ist ein Eingabefehler
                                  nachtloipe=True if "beleuchtet" in td[0].lower() else None))
    return b


_RHOEN_BILD = {"gut": "gut", "mittel": "befriedigend", "schlecht": "geschlossen"}  # Legende: Gute Bedingungen, Befriedigend, Geschlossen


def _rhoen_bild(td) -> str | None:
    bild = td.xpath(".//img/@src").get()
    if not bild:
        return None
    name = bild.rsplit("/", 1)[-1].split(".")[0].lower()
    return _RHOEN_BILD.get(name, name)


def lese_loipenpark_rhoen(sel: Selector, url: str) -> Bericht:
    """loipenpark.de: Tabellen mit Ampelbildern (gut/mittel/schlecht.png), Spalten CL und FT oder CL+FT. Tabellen ueber
    Winterwanderwege und Huetten bleiben aussen vor. "Stand: ab 22.02.26 / 14 Uhr" gilt fuer die Seite."""
    b = Bericht()
    m = re.search(r"Stand:\s*ab\s*(\d{1,2}\.\d{1,2}\.\d{2,4})", _text(sel))
    b.stand = parse_datum(m.group(1)) if m else None
    for tabelle in sel.xpath("//table"):
        kopf = [_text(th) for th in tabelle.xpath(".//tr[1]/th")]
        for tr in tabelle.xpath(".//tr[td]"):
            td = tr.xpath("./td")
            if kopf[:2] == ["CL", "FT"] and len(td) >= 5:
                name, laenge = _text(td[2]), _text(td[4])
                b.zeilen.append(Zeile(name, klassisch=_rhoen_bild(td[0]), skating=_rhoen_bild(td[1]), laenge_km=_laenge(laenge),
                                      zusatz=f"Einstieg {_text(td[3])}; {laenge}"))
            elif kopf[:2] == ["CL+FT", "Loipe"] and len(td) >= 4:
                bild = _rhoen_bild(td[0])
                b.zeilen.append(Zeile(_text(td[1]), klassisch=bild, skating=bild, laenge_km=_laenge(_text(td[3])),
                                      nachtloipe=True if "Flutlicht" in _text(td[2]) else None,
                                      zusatz=f"Einstieg {_text(td[2])}; {_text(td[3])}"))
            elif kopf[:3] == ["Status", "Ort - Angebot", "Einstieg - Parkplatz"] and "loipe" in _text(td[1]).lower():
                b.zeilen.append(Zeile(_text(td[1]), zustand=_rhoen_bild(td[0]) or "", zusatz=f"Einstieg {_text(td[2])}"))
    return b


def lese_johanngeorgenstadt(sel: Selector, url: str) -> Bericht:
    """johanngeorgenstadt.de, Wintersportbericht: Tabelle, erst Datum und Wetter, nach der ersten Leerzeile die Loipen bis zur
    naechsten Leerzeile. Zustand "gespurt am 19.12." oder "nicht befahrbar"; "(gesamt ca. 36km)" meint den ganzen Kamm."""
    b = Bericht()
    abschnitt = 0
    for tr in sel.xpath("//table[contains(.,'Datum und Uhrzeit')]//tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) < 2 or not td[0]:
            abschnitt += 1
        elif td[0] == "Datum und Uhrzeit":
            b.stand = parse_datum(td[1])
        elif abschnitt == 1:
            ohne_gesamt = re.sub(r"\(gesamt[^)]*\)", " ", td[0])
            km = re.search(r"\(((?:ca\.\s*)?[\d,]+\s*k?m)\)", ohne_gesamt)
            name = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", ohne_gesamt)).strip()
            b.zeilen.append(Zeile(name, zustand=td[1], laenge_km=_laenge(km.group(1)) if km else None,
                                  kunstschnee=True if "Kunstschnee" in td[1] else None,
                                  nachtloipe=True if nennt_beleuchtung(td[1]) else None))
    return b


def lese_muldenhammer(sel: Selector, url: str) -> Bericht:
    """muldenhammer.com/winterbericht: "Winterbericht 18. Dezember 2026", table.report mit Freitext je Loipe."""
    b = Bericht(stand=_datum_wort(_text(sel.xpath("(//h1|//h2)[contains(.,'Winterbericht')]")[:1])))
    schnee = _text(sel.xpath("//table[contains(@class,'report')]//th[contains(.,'Schneehöhe')]/following-sibling::td[1]")[:1])
    for tr in sel.css("table.report tr"):
        name, text = _text(tr.xpath("./th")).rstrip(":"), _text(tr.xpath("./td[1]"))
        if "loipe" in name.lower() or name.startswith("Ortsteil"):
            b.zeilen.append(Zeile(name, zustand=text, nachtloipe=True if "nachtloipe" in name.lower() else None,
                                  zusatz=f"Schneehöhe {schnee}" if schnee else ""))
    return b


def lese_seiffen(sel: Selector, url: str) -> Bericht:
    """seiffen.de, Skigebiet Seiffen und Neuhausen: Absaetze "<strong>Ortsloipe</strong>: nicht gespurt", "Aktualisiert am ..."."""
    b = Bericht(stand=parse_datum(_text(sel.xpath("//strong[contains(.,'Aktualisiert am')]")[:1])))
    for p in sel.xpath("//p[strong]"):
        fett = _text(p.xpath("./strong[1]")).rstrip(": ")
        text = _text(p)
        rest = text[len(fett):].lstrip()
        if re.search(r"loipen?\b", fett, re.I) and text.startswith(fett) and rest.startswith(":"):
            b.zeilen.append(Zeile(fett, zustand=rest.lstrip(": ")))
    return b


def lese_schoeneck(sel: Selector, url: str) -> Bericht:
    """schoeneck-vogtland.de, Wintersportbericht: th#trail_* mit Zustand daneben; Stand ist der Zeitpunkt der Wetterzeile."""
    b = Bericht(stand=parse_datum(_text(sel.xpath("//th[@id='header-weather']"))))
    schnee = _text(sel.xpath("//th[@id='langlauf-snowquality']/following-sibling::td[1]"))
    for th in sel.xpath("//th[starts-with(@id,'trail_')]"):
        b.zeilen.append(Zeile(_text(th), zustand=_text(th.xpath("./following-sibling::td[1]")),
                              zusatz=f"Schneehöhe {schnee}" if schnee else ""))
    return b


def lese_marienberg(sel: Selector, url: str) -> Bericht:
    """marienberg.de, Wintersportbericht: Absaetze "Loipengebiet Satzung - nicht gespurt" und "OT Rübenau - nicht gespurt"."""
    b = Bericht()
    for p in sel.xpath("//p"):
        text = _text(p)
        if text.startswith("Stand:"):
            b.stand = parse_datum(text)
        m = re.match(r"(?:Loipengebiet|OT)\s+([^-–]{3,40}?)\s*[-–]\s*(.*)$", text)
        if m:
            b.zeilen.append(Zeile(f"Loipen {m.group(1)}", zustand=m.group(2)))
    return b


def lese_koenigsfeld(sel: Selector, url: str) -> Bericht:
    """koenigsfeld.de/Loipen: Tabelle Stand / Zustand / Schwierigkeit / Laenge, Zustand "Klassisch / nicht gespurt"."""
    b = Bericht()
    for tr in sel.xpath("//table[contains(.,'Stand:')]//tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) < 4 or not td[0]:
            continue
        if td[0].startswith("Stand:"):
            stand = parse_datum(td[0])
            b.stand = min(filter(None, (b.stand, stand)), default=None)  # zwei Kopfzeilen: der aeltere Stand gilt
            continue
        art, _, zustand = td[1].partition("/")
        name = f"{td[0]} {art.strip()}" if td[0] == "Enzianwiese" else td[0]  # zwei Loipen mit demselben Namen
        b.zeilen.append(Zeile(name, zustand=zustand.strip(), technik=_technik(art), schwierigkeit=td[2], laenge_km=_laenge(td[3])))
    return b


def lese_lossburg(sel: Selector, url: str) -> Bericht:
    """lossburg.de/de/schneebericht: Absaetze "Loßburg Langlaufspur 1 - Schömberg: geschlossen." mit Art, Schwierigkeit, Strecke."""
    b = Bericht()
    for p in sel.xpath("//p[strong]"):
        m = re.match(r"(Loßburg Langlaufspur [^:]+):\s*([^.]+)", _text(p.xpath("./strong[1]")))
        if not m:
            continue
        text = _text(p)
        art = re.search(r"Art:\s*(.*?)(?:Schwierigkeit:|$)", text)
        schwer = re.search(r"Schwierigkeit:\s*(\w+)", text)
        km = re.search(r"Strecke:\s*([\d.,]+\s*km)", text)
        b.zeilen.append(Zeile(m.group(1).strip(), zustand=m.group(2).strip(), technik=_technik(art.group(1) if art else text),
                              schwierigkeit=schwer.group(1) if schwer else "", laenge_km=_laenge(km.group(1)) if km else None))
    return b


def lese_traunstein(sel: Selector, url: str) -> Bericht:
    """traunstein.de, Langlaufloipen: je Loipe ein Link auf den Streckenplan, im Absatz darunter Stil und Zustand."""
    b = Bericht(stand=parse_datum(_text(sel.xpath("//p[starts-with(normalize-space(.),'Stand:')]")[:1])))
    for liste in sel.xpath("//div[contains(@class,'medienliste')]"):
        titel = " ".join(liste.xpath("(.//span[contains(@class,'link-list_link-title')])[1]/text()").getall()).strip()
        text = _text(liste.xpath("./following-sibling::*[1][self::p]"))
        m = re.search(r"Stil:\s*(.*?)\s*Zustand\s*:\s*(.*)$", text)
        if titel and m:
            b.zeilen.append(Zeile(re.sub(r"^Streckenverlauf\s+", "", titel), zustand=m.group(2), technik=_technik(m.group(1))))
    return b


_MARKIERUNG = (("rot", "geschlossen"), ("gelb", "eingeschränkt"), ("grün", "geöffnet"))


def _markierung(td) -> str | None:
    alt = (td.xpath(".//img/@alt").get() or "").strip().lower()
    return next((wort for farbe, wort in _MARKIERUNG if alt.startswith(farbe)), alt) if alt else None


def lese_argenbuehl(sel: Selector, url: str) -> Bericht:
    """argenbuehl.de, Langlaufen: Tabelle Loipe / Skating / Klassisch mit farbigen Punkten (alt "rote markierung"); kein Stand."""
    b = Bericht()
    for tr in sel.xpath("//table[contains(.,'Skating') and contains(.,'Klassisch')]//tr[td]"):
        td = tr.xpath("./td")
        if len(td) >= 3 and _text(td[0]):
            b.zeilen.append(Zeile(_text(td[0]), skating=_markierung(td[1]), klassisch=_markierung(td[2])))
    return b


def lese_heuberg(sel: Selector, url: str) -> Bericht:
    """heuberger-loipen.de: Karten im Abschnitt Loipenstatus. Das Datum darueber gehoert zu einer Nachricht, nicht zum Zustand;
    als Beleg fuer "gespurt" zaehlt die Schneehoehe je Loipe."""
    b = Bericht()
    for h2 in sel.xpath("//section[@id='Loipenstatus']//h2"):
        karte = h2.xpath("./ancestor::div[2]")
        werte = [_text(s) for s in karte.xpath(".//span")]
        z = Zeile(_text(h2), laenge_km=_laenge(_text(h2.xpath("./following-sibling::p[1]")).split("·")[0]))
        for w in werte:
            if m := re.match(r"(Klassisch|Skating)\s+(.*)$", w):
                setattr(z, m.group(1).lower(), m.group(2))
            elif m := re.match(r"Schneehöhe\s+(\d+)\s*cm", w):
                z.schneehoehe_cm = int(m.group(1))
            elif w.startswith("Flutlicht"):
                z.nachtloipe, z.zusatz = w != "Flutlicht Nein", w
        b.zeilen.append(z)
    return b


def lese_meissner(sel: Selector, url: str) -> Bericht:
    """naturparkfrauholle.land, Schneebericht Hoher Meißner: Absaetze "9 km, Loipe: -", "Stand der Mitteilung: 14.12.2026"."""
    b = Bericht()
    for p in sel.xpath("//p[.//u]"):
        text = _text(p)
        if text.startswith("Stand der Mitteilung"):
            b.stand = parse_datum(text)
        if m := re.match(r"([\d,]+ km), ([^:]+):\s*(.*)$", text):
            b.zeilen.append(Zeile(f"{m.group(1)}, {m.group(2)}", zustand=m.group(3), laenge_km=_laenge(m.group(1)),
                                  technik=Technik.SKATING if m.group(2) == "Skating" else Technik.UNBEKANNT))
    return b


_GAIS = {"icon-offen": "offen", "icon-kritisch": "eingeschränkt", "icon-geschlossen": "geschlossen"}  # Legende: Fahrbar, wenig Schnee


def _gais_icon(td) -> str | None:
    klassen = (td.xpath(".//span/@class").get() or "").split()
    return next((_GAIS.get(k, k) for k in klassen if k.startswith("icon-")), None)


def lese_gais(sel: Selector, url: str) -> Bericht:
    """langlauf-gais.ch: Tabellen .table--loipe mit Symbolen je Technik; kein Stand. "retour 4 km" ist Hin- und Rueckweg, also
    keine Loipenlaenge."""
    b = Bericht()
    for tr in sel.css(".table--loipe tbody tr"):
        td = tr.xpath("./td")
        if len(td) < 3:
            continue
        text = _text(td[0])
        km = re.search(r"\(((?:ca\.\s*)?[\d,]+\s*km)", text)
        name = re.sub(r"\s*\([^)]*\)\s*$", "", text)
        b.zeilen.append(Zeile(name, klassisch=_gais_icon(td[1]), skating=_gais_icon(td[2]), laenge_km=_laenge(km.group(1)) if km else None,
                              nachtloipe=True if name.startswith("Nachtloipe") else None, zusatz=text))
    return b


def lese_saalachtal(sel: Selector, url: str) -> Bericht:
    """lofer.com, Langlaufen: article.teaser-tour mit span.status, mehrere Seiten (?page=n); die erste leere Seite beendet die Liste."""
    b = Bericht()
    for a in sel.css("article.teaser-tour"):
        fakten = [_text(li) for li in a.css("ul.teaser--facts li")]
        link = a.css("a.teaser--link::attr(href)").get() or ""
        b.zeilen.append(Zeile(_text(a.css(".teaser--heading")), zustand=_text(a.css("span.status")[:1]),
                              key=link.rsplit("/", 1)[-1].split("~")[0] or None, url=urljoin(url, link),
                              schwierigkeit=next((f for f in fakten if not f[:1].isdigit()), ""),
                              laenge_km=next((_laenge(f) for f in fakten if f.endswith("km")), None)))
    if b.zeilen and (m := re.search(r"(.*[?&]page=)(\d+)$", url)):
        b.weitere.append(f"{m.group(1)}{int(m.group(2)) + 1}")
    return b


def lese_lungau(sel: Selector, url: str) -> Bericht:
    """lungau.at, Loipenuebersicht: li.gs-tcard mit gs-status, Ort, Laenge und Merkmalen; Folgeseiten ueber page_gs*."""
    b = Bericht(weitere=[urljoin(url, h) for h in sel.xpath("//a/@href[contains(.,'page_gs')]").getall()])
    for li in sel.css("li.gs-tcard"):
        link = li.css("a.gs-card__link::attr(href)").get() or ""
        merkmale = " ".join(li.css(".gs-tcard__feature::attr(title)").getall())
        b.zeilen.append(Zeile(_text(li.css(".gs-tcard__title")), zustand=_text(li.css("[class*='gs-status--']")[:1]),
                              key=link.rsplit("/", 1)[-1] or None, url=urljoin(url, link), ort=_text(li.css(".gs-tcard__meta")),
                              schwierigkeit=_text(li.css(".gs-tcard__over")).split("·")[0].strip(), technik=_technik(merkmale),
                              laenge_km=_laenge(_text(li.css(".gs-tcard__fact--length"))),
                              kunstschnee=True if "Beschneit" in merkmale else None))
    return b


def lese_zellamsee(sel: Selector, url: str) -> Bericht:
    """zellamsee-kaprun.com: eine Seite je Loipe mit Pillen fuer Schwierigkeit und Zustand und dem Verlauf im JSON-LD. Die
    Uebersicht entsteht erst im Browser, die Adressen stammen aus der Sitemap."""
    h1 = sel.css("h1.tour-detail--title")
    name = re.sub(r"^\d+\s*\|\s*", "", re.sub(r"\s+", " ", " ".join(h1.xpath("./text()").getall())).strip())
    if not name:
        return Bericht()
    linie = ""
    for skript in sel.xpath("//script[@type='application/ld+json']/text()").getall():
        try:
            geo = json.loads(skript).get("geo") or {}
        except (ValueError, AttributeError):
            continue
        linie = geo.get("line") or linie
    zahlen = [float(x) for x in linie.split()]
    verlauf = list(zip(zahlen[::2], zahlen[1::2], strict=False)) or None
    return Bericht([Zeile(name, zustand=_text(sel.css("[class*='tour-opening-']")[:1]), key=slugify(name), technik=_technik(_text(h1.css("small"))),
                          schwierigkeit=_text(sel.css("[class*='tour-difficulty-']")[:1]),
                          laenge_km=parse_zahl(_text(sel.css(".tour-detail--metainfo-item.distance span")[:1])),
                          nachtloipe=True if name == "Nachtloipe" else None, verlauf=verlauf)])


def lese_martell(sel: Selector, url: str) -> Bericht:
    """biathlon-martell.com/de/winter/loipen (27.12.2026): je Loipe ein Absatz mit fettem Namen und "- geoeffnet -", darunter Start,
    Loipenlaenge, Hoehenunterschied, Technik und Schwierigkeit. Kein Stand. Ein Schneemangel-Hinweis ("nicht befahrbar") macht aus
    "geoeffnet" ein "teilweise geoeffnet". Laengen und Schwierigkeit stehen als Spanne ("1,5-4 km", "leicht bis schwer"): bleiben leer."""
    b = Bericht()
    zeiten = re.search(r"\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2} Uhr", _text(sel.xpath("//div[contains(@class,'text-block')]/h4[contains(.,'Uhr')][1]")))
    for p in sel.xpath("//div[contains(@class,'text-block')]/p[strong]"):
        fett = [_text(s) for s in p.xpath("./strong")]
        zustand = next((m.group(1) for t in fett[1:] if (m := re.match(r"^-\s*(.+?)\s*-$", t))), "")
        if not fett or not zustand:
            continue
        text = _text(p)
        if re.search(r"nicht befahrbar", text, re.I) and deute_zustand(zustand)[0] == Status.OFFEN:  # "geschlossen" bleibt geschlossen
            zustand = f"teilweise {zustand}"
        feld = {m.group(1): m.group(2).strip() for m in re.finditer(r"(Start|Loipenlänge|Höhenunterschied|Technik|Schwierigkeit):\s*(.*?)(?=\s(?:Start|Loipenlänge|Höhenunterschied|Technik|Schwierigkeit):|$)", text)}
        name = re.sub(r"^Verbin\w*st[üu]ck", "Verbindungsstück", fett[0]).replace(" - ", " – ")
        zusatz = "; ".join(t for t in (f"Start {feld['Start']}" if "Start" in feld else "", f"Länge {feld['Loipenlänge']}" if "Loipenlänge" in feld else "",
                                       f"Höhenunterschied {feld['Höhenunterschied']}" if "Höhenunterschied" in feld else "",
                                       f"Schwierigkeit {feld['Schwierigkeit']}" if "Schwierigkeit" in feld else "", f"Öffnungszeit {zeiten.group(0)}" if zeiten else "",
                                       next((x.strip() for x in re.split(r"(?<=\.)\s", text) if "nicht befahrbar" in x), "")) if t)
        schwer = feld.get("Schwierigkeit", "")
        b.zeilen.append(Zeile(name, zustand=zustand, technik=_technik(feld["Technik"]) if "Technik" in feld else None,
                              laenge_km=_laenge(feld.get("Loipenlänge", "")), schwierigkeit="" if " bis " in schwer else schwer, zusatz=zusatz))
    return b


GEMEINDESEITEN = {
    # P86: Harz, Rhoen, Vogelsberg, Hoher Meissner
    "oberharz": GemeindeseitenAdapter(lese_oberharz), "loipenpark_rhoen": GemeindeseitenAdapter(lese_loipenpark_rhoen, stand_pflicht=True),
    "hoher_meissner": GemeindeseitenAdapter(lese_meissner, stand_pflicht=True),
    # P87: Erzgebirge und Vogtland
    "johanngeorgenstadt": GemeindeseitenAdapter(lese_johanngeorgenstadt, stand_pflicht=True),
    "muldenhammer": GemeindeseitenAdapter(lese_muldenhammer, stand_pflicht=True),
    "seiffen": GemeindeseitenAdapter(lese_seiffen, stand_pflicht=True), "schoeneck": GemeindeseitenAdapter(lese_schoeneck, stand_pflicht=True),
    "marienberg": GemeindeseitenAdapter(lese_marienberg, stand_pflicht=True),
    # P88: Schwarzwald, Schwaebische Alb, Allgaeu, Traunstein
    "koenigsfeld": GemeindeseitenAdapter(lese_koenigsfeld, stand_pflicht=True), "lossburg": GemeindeseitenAdapter(lese_lossburg),
    "heuberg": GemeindeseitenAdapter(lese_heuberg), "argenbuehl": GemeindeseitenAdapter(lese_argenbuehl),
    "traunstein": GemeindeseitenAdapter(lese_traunstein, stand_pflicht=True),
    # P89: Salzburger Land, P90: Gais
    "saalachtal": GemeindeseitenAdapter(lese_saalachtal), "lungau": GemeindeseitenAdapter(lese_lungau),
    "zellamsee": GemeindeseitenAdapter(lese_zellamsee), "gais": GemeindeseitenAdapter(lese_gais),
}

# Martell (27.12.2026): Biathlonzentrum Grogg, nur Test (nicht in GEMEINDESEITEN: die P86-P90-Quellen sind oeffentlich)
MARTELL = {"martell": GemeindeseitenAdapter(lese_martell)}
