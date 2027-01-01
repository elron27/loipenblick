"""Betreiberseiten mit einem Zustand fuer das ganze Loipennetz (P92 bis P94, 25.12.2026).

Fuer viele Loipennetze aus OpenStreetMap (P85) kennt die Seite nur Lage und Strecke. Die Betreiber melden den Zustand, oft nur fuer
das ganze Netz ("9 / 38 km aperti") oder je Loipe mit Nummern, die OpenStreetMap nicht kennt. Eine Leseregel je Seite (Funktion lese_*)
liefert Befunde je Netz, der NetzseitenAdapter macht daraus eine Loipe "Loipennetz ..." mit demselben Namen und Gebiet wie das Netz aus
OpenStreetMap. Die Dublettenregel (D15) legt beide zusammen: der Zustand kommt vom Betreiber, die Strecke von OpenStreetMap.

Angaben in sources.yaml (config):
  seiten: Pfade der Berichte
  netze:  Liste {teile: [Namen auf der Seite], gebiet, name, anteil?}. Mehrere Teile ergeben ein Netz (Kilometer zusammengezaehlt).
          anteil: true, wenn der Betreiber nur einen Teil des Netzes betreut: offen gilt dann als eingeschraenkt.
          gesamt_km: Laenge des ganzen Netzes, wenn die Seite nur die offenen Kilometer nennt.
          laenge_km: Laenge einer einzelnen Loipe des Netzes. Sie ist nur offen oder geschlossen, wenn das fuer das ganze Netz gilt.

Offene von allen Kilometern: ab 90 % offen, darunter eingeschraenkt, 0 km geschlossen. Schnappschuesse vom 24.12.2026 liegen unter
tests/fixtures/<quelle>/2026-12-24.
"""

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.gemeindeseiten import _text, deute_zustand
from loipen.adapters.normalisierung import BERLIN, parse_datum, parse_zahl, slugify
from loipen.fetcher import HttpFehler
from loipen.models import Status

GANZ_OFFEN_AB = 0.9
OFFEN, ENG, ZU, UNBEKANNT = Status.OFFEN, Status.EINGESCHRAENKT, Status.GESCHLOSSEN, Status.UNBEKANNT


@dataclass
class Befund:
    status: Status
    roh: str
    stand: datetime | None = None
    offen_km: float | None = None
    alle_km: float | None = None


Leser = Callable[[Selector, datetime], dict[str, Befund]]


def aus_km(offen: float | None, alle: float | None) -> Status:
    if offen is None:
        return UNBEKANNT
    if offen <= 0:
        return ZU
    return OFFEN if not alle or offen >= GANZ_OFFEN_AB * alle else ENG


def aus_loipen(loipen: list[tuple[str, Status, float | None]], stand: datetime | None) -> Befund:
    """Ein Befund aus einzelnen Loipen (Name, Zustand, Laenge)."""
    status = {s for _, s, _ in loipen}
    roh = "; ".join(f"{n}: {s.value}" for n, s, _ in loipen)
    if not loipen or UNBEKANNT in status:
        return Befund(UNBEKANNT, roh, stand)
    laengen = [km for _, _, km in loipen]
    alle = round(sum(laengen), 1) if all(laengen) else None
    offen = round(sum(km for _, s, km in loipen if s != ZU), 1) if alle else None
    if status in ({OFFEN}, {ZU}):
        return Befund(status.pop(), roh, stand, offen, alle)
    return Befund(ENG, roh, stand, offen, alle)


def zusammen(befunde: list[Befund]) -> Befund:
    """Mehrere Abschnitte einer Seite als ein Netz."""
    if len(befunde) == 1:
        return befunde[0]
    roh = " | ".join(b.roh for b in befunde)
    stand = min((b.stand for b in befunde), default=None) if all(b.stand for b in befunde) else None
    status = {b.status for b in befunde}
    offen = sum(b.offen_km for b in befunde) if all(b.offen_km is not None for b in befunde) else None
    alle = sum(b.alle_km for b in befunde) if all(b.alle_km for b in befunde) else None
    if UNBEKANNT in status:
        return Befund(UNBEKANNT, roh, stand)
    return Befund(status.pop() if len(status) == 1 else ENG, roh, stand, offen, alle)


class NetzseitenAdapter:
    def __init__(self, leser: Leser, uhr=time.time):
        self.leser = leser
        self._uhr = uhr

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        jetzt = datetime.fromtimestamp(self._uhr(), tz=BERLIN)
        befunde: dict[str, tuple[Befund, str]] = {}
        for pfad in config["seiten"]:
            url = base_url.rstrip("/") + pfad
            try:
                gelesen = self.leser(Selector(fetcher.get(url)), jetzt)
            except HttpFehler as e:
                if len(config["seiten"]) == 1:
                    raise  # die einzige Seite fehlt: der Lauf gilt als fehlgeschlagen
                ergebnis.warnungen.append(f"Seite nicht gelesen: {e}")
                ergebnis.vollstaendig = False
                continue
            befunde.update({name: (b, url) for name, b in gelesen.items()})
        for netz in config["netze"]:
            fehlt = [t for t in netz["teile"] if t not in befunde]
            if fehlt:
                ergebnis.warnungen.append(f"{netz['name']}: kein Befund zu {', '.join(fehlt)}, Seitenaufbau geändert?")
                ergebnis.vollstaendig = False
                continue
            teile = [befunde[t] for t in netz["teile"]]
            for b, _ in teile:
                if b.status == OFFEN and b.offen_km and not b.alle_km and netz.get("gesamt_km"):
                    b.status, b.alle_km = aus_km(b.offen_km, netz["gesamt_km"]), netz["gesamt_km"]
            ergebnis.loipen.append(self._loipe(netz, zusammen([b for b, _ in teile]), teile[0][1]))
        return ergebnis

    @staticmethod
    def _loipe(netz: dict, b: Befund, url: str) -> LoipenDaten:
        d = LoipenDaten(source_key=slugify(f"{netz['gebiet']} {netz['name']}"), name=netz["name"], source_url=url, gebiet_slug=netz["gebiet"])
        d.status, d.status_rohtext, d.rohtext = b.status, b.roh[:200] or None, f"{', '.join(netz['teile'])}: {b.roh}"
        d.quelle_aktualisiert_at, d.zustand_gelesen = b.stand, True
        d.gespurt_gesamt_km = b.offen_km
        if netz.get("anteil") and d.status == OFFEN:
            d.status = ENG
        if (laenge := netz.get("laenge_km")) is not None:  # einzelne Loipe: nur, wenn das ganze Netz offen oder geschlossen ist
            d.laenge_km = laenge
            d.status = UNBEKANNT if b.status == ENG else b.status
            d.gespurt_gesamt_km = laenge if d.status == OFFEN and b.offen_km else None
        if d.status == UNBEKANNT:
            d.gespurt_gesamt_km = None
        return d


# --- Leseregeln ----------------------------------------------------------------------------------------------------------


def _km(text: str | None) -> float | None:
    """Erste Kilometerangabe: "0/6.7km" -> 0, "14,7 km" -> 14.7."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:/\s*\d+(?:[.,]\d+)?\s*)?k?m\b", text or "", re.I)
    return parse_zahl(m.group(1).replace(".", ",")) if m else None


_TRENTINO = {"aperta": OFFEN, "aperto": OFFEN, "chiusa": ZU, "chiuso": ZU}


def lese_trentino(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """visittrentino.info, Bollettino neve sci di fondo: je Zentrum "Aperta"/"Chiusa", "Ultimo aggiornamento" und offene von allen km.
    Fehlt das Datum oder sind mehr km offen als vorhanden (Lago di Tesero "4 / 1"), zaehlen nur die offenen km."""
    aus = {}
    for link in sel.css("h3 a.areaLink"):
        kasten = link.xpath("./ancestor::h3/following-sibling::div[contains(@class,'panel-conditions')][1]")
        schild = _text(kasten.css(".state-label")[:1])
        zahlen = re.match(r"([\d.,]+)\s*/\s*([\d.,]+)", _text(kasten.css(".panel-conditions__text")[:1]))
        offen, alle = (parse_zahl(z.replace(".", ",")) for z in zahlen.groups()) if zahlen else (None, None)
        if offen is not None and alle is not None and offen > alle:
            alle = None
        status = _TRENTINO.get(schild.lower(), UNBEKANNT)
        if status == OFFEN and offen is not None:
            status = aus_km(offen, alle) if offen > 0 else UNBEKANNT  # "Aperta" mit 0 km (San Giacomo): Widerspruch
        aus[_text(link)] = Befund(status, f"{schild}, {offen} / {alle} km" if zahlen else schild,
                                  parse_datum(_text(kasten.css(".last-update")).replace("/", ".")), offen if status != ZU else None, alle)
    return aus


def lese_malosco(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """visittrentino.info, Seite des Centro Fondo Regole di Malosco: "Aperta" und "Accessibili 5,5 km", kein Stand."""
    schild = _text(sel.css(".panel-conditions .state-label")[:1])
    notiz = _text(sel.css(".panel-conditions__note .note-text")[:1])
    m = re.search(r"Accessibili\s+([\d.,]+)\s*km", notiz)
    alle = re.search(r"Lunghezza pista\s+([\d.,]+)\s*km", _text(sel.css("body")))
    status = _TRENTINO.get(schild.lower())
    if status is None:
        return {}
    offen, gesamt = (parse_zahl(x.group(1).replace(".", ",")) if x else None for x in (m, alle))
    return {"Regole di Malosco": Befund(aus_km(offen, gesamt) if status == OFFEN and offen else status, f"{schild}; {notiz[:80]}",
                                        None, offen if status == OFFEN else None, gesamt)}


def lese_vallee_de_joux(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """myvalleedejoux.ch, Schneebericht: im Block "Cross-country skiing" je Sektor "(17/69 km open)", "Updated: 24.12.2026 08:30"."""
    aus = {}
    block = sel.xpath("//h4[normalize-space()='Cross-country skiing']/ancestor::div[.//h5][1]")
    stand = parse_datum(_text(block.xpath(".//span[starts-with(normalize-space(),'Updated')]")[:1]))
    for h5 in block.xpath(".//h5"):
        m = re.match(r"(.+?)\s*\((\d+(?:\.\d+)?)/(\d+(?:\.\d+)?) km open\)", _text(h5))
        if m:
            offen, alle = float(m.group(2)), float(m.group(3))
            aus[m.group(1)] = Befund(aus_km(offen, alle), f"{m.group(2)}/{m.group(3)} km open", stand, offen, alle)
    return aus


def lese_gonten(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """loipe-gonten.ch: Tabelle Loipe / Beschreibung / Zustand / Strecke, darueber "letzte Änderung: 24.12.2026 - 12:15 Uhr"."""
    stand = parse_datum(_text(sel.xpath("//p[contains(.,'letzte Änderung')]")[:1]).replace(" - ", " "))
    loipen = []
    for tr in sel.xpath("//table[contains(.,'Beschreibung') and contains(.,'Strecke')]//tbody/tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) >= 4 and re.match(r"\d", td[0]):  # auch Loipe 9 ohne Kilometer
            loipen.append((f"{td[0]} {td[1]}", deute_zustand(td[3])[0], None))  # die Runden teilen sich Strecken, km nicht summierbar
    return {"Gonten": aus_loipen(loipen, stand)} if loipen else {}


def lese_ahrntal(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """ahrntal.com, Langlaufen: Tabelle mit Statusbild (alt "geöffnet") und "Letzte Änderungen: 23.12.2026 09:41" je Loipe."""
    aus = {}
    for zeile in sel.css(".snowreport-table__row"):
        name = _text(zeile.css(".snowreport-table__name")[:1])
        if not name:
            continue
        bild = zeile.css("img.snowreport-table__status::attr(alt)").get() or ""
        # Die Einzelheiten stehen im Block, auf den die Schaltflaeche "Details" zeigt
        block = zeile.css("[data-details-toggle]::attr(aria-controls)").get()
        text = _text(sel.xpath("//*[@id=$i]", i=block)) if block else ""
        m = re.search(r"Letzte Änderungen:\s*(\d{1,2}\.\d{1,2}\.\d{4} \d{1,2}:\d{2})", text)
        aus[name] = Befund(deute_zustand(bild)[0], bild, parse_datum(m.group(1)) if m else None)
    return aus


def lese_lech(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """Loipenbericht Lech Zuers (Intermaps): "AKTUELLER STAND: 24.12.2026 17:00:32" und "27,7 / 27,7 km LANGLAUFLOIPEN OFFEN"."""
    text = _text(sel.css("body"))
    m = re.search(r"([\d,]+)\s*/\s*([\d,]+)\s*km LANGLAUFLOIPEN OFFEN", text)
    stand = re.search(r"AKTUELLER STAND:\s*(\d{1,2}\.\d{1,2}\.\d{4} \d{1,2}:\d{2})", text)
    if not m:
        return {}
    offen, alle = parse_zahl(m.group(1)), parse_zahl(m.group(2))
    return {"Lech Zürs": Befund(aus_km(offen, alle), m.group(0), parse_datum(stand.group(1)) if stand else None, offen, alle)}


def lese_bedretto(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """scbedretto.ch: Ueberschrift "PISTA APERTA" oder "PISTA (MOMENTANEAMENTE) CHIUSA", "Ultimo aggiornamento: 22.12.2026"."""
    text = _text(sel.css("body"))
    m = re.search(r"\bPISTA (?:(?:MOMENTANEAMENTE|TEMPORANEAMENTE) )?(APERTA|CHIUSA)\b", text)
    if not m:
        return {}
    return {"Bedretto": Befund(_TRENTINO[m.group(1).lower()], m.group(0),
                               parse_datum((re.search(r"Ultimo aggiornamento:\s*([\d.]+)", text) or [None, ""])[1]))}


def lese_le_cret(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """scgrattavache.ch, Etat des pistes: je Zentrum "Pistes fermées" und km je Technik, "Date de mise à jour: 21/12/2026"."""
    aus = {}
    text = _text(sel.css("[itemprop='articleBody']"))
    datum = re.search(r"Date de mise à jour:\s*(\d{1,2}/\d{1,2}/\d{4})", text)
    for name, rest in re.findall(r"(C\. nordique Le Crêt|Les Paccots \(La Cuva\))\s+(.*?)(?=Les Paccots \(La Cuva\)|Date de mise|$)", text):
        m = re.search(r"Etat des pistes:\s*(.*?)\s*Piste en classique:\s*([\d.,]+) km\s*Piste en skating:\s*([\d.,]+) km", rest)
        if m:
            km = max(parse_zahl(z.replace(".", ",")) or 0 for z in m.groups()[1:])
            zu = bool(re.search(r"\bferm", m.group(1), re.I))
            auf = bool(re.search(r"\bouvert", m.group(1), re.I))
            status = UNBEKANNT if zu == auf or (zu and km) or (auf and not km) else ZU if zu else OFFEN
            aus[name] = Befund(status, f"{m.group(1)}, {km:g} km", parse_datum(datum.group(1).replace("/", ".")) if datum else None,
                               km if status == OFFEN else None)
    return aus


_MONAT = {"jan": 1, "feb": 2, "mär": 3, "mar": 3, "apr": 4, "nov": 11, "dez": 12, "dic": 12, "gen": 1}


def lese_finsterwald(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """langlauf-finsterwald.ch: je Loipe Zeilen "klassisch | 0/9km | geschlossen", Datum im Wetterbericht "Samstag, 12. Dez. 2026"."""
    m = re.search(r"Datum / Zeit:\s*\w+,\s*(\d{1,2})\.\s*(\w{3})\w*\.?\s*(\d{4})", _text(sel.css("body")))
    monat = _MONAT.get(m.group(2).lower()) if m else None
    stand = datetime(int(m.group(3)), monat, int(m.group(1)), tzinfo=BERLIN) if monat else None
    loipen, name, je_loipe = [], "", {}
    for tr in sel.css("#Loipenbericht table tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) == 1 and "loipe" in td[0].lower() and len(td[0]) < 40:
            name = td[0]
        elif len(td) == 3 and td[0].lower() in ("klassisch", "skating") and (km := re.match(r"([\d.,]+)\s*/\s*([\d.,]+)\s*km", td[1])):
            offen, alle = (parse_zahl(z.replace(".", ",")) for z in km.groups())
            loipen.append((f"{name} {td[0]}", offen, alle, deute_zustand(td[2])[0]))
            je_loipe[name] = tuple(max(z) for z in zip(je_loipe.get(name, (0, 0)), (offen, alle), strict=True))
    if not loipen or any(s == UNBEKANNT or (s == ZU) != (offen == 0) for _, offen, _, s in loipen):
        return {"Finsterwald": Befund(UNBEKANNT, "; ".join(f"{n} {o}/{a}" for n, o, a, _ in loipen), stand)} if loipen else {}
    status = aus_km(sum(x[1] for x in loipen), sum(x[2] for x in loipen))  # nur eine Technik gespurt: eingeschraenkt
    # Klassisch und Skating liegen auf derselben Strecke: je Loipe zaehlt die laengere der beiden Spuren
    offen, alle = (round(sum(x[i] for x in je_loipe.values()), 1) for i in (0, 1))
    return {"Finsterwald": Befund(status, "; ".join(f"{n} {o}/{a}" for n, o, a, _ in loipen), stand, offen, alle)}


_MONATE_IT = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


_TAG_IT = r"(\d{1,2})(?:\s+(" + "|".join(_MONATE_IT) + r"))?"
_WOCHENTAG_IT = r"(?:(?:lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica)\s+)?"


def _schliesst_heute(satz: str, jetzt: datetime) -> bool | None:
    """Gilt der Schliesssatz heute? Versteht nur "25 dicembre", "25 e 26 dicembre", "dal 24 al 26 dicembre" (auch ueber den Monatswechsel).
    Alles andere ("fino al", "dal 20 dicembre" ohne Ende, kein Tag) ist None: nicht raten."""
    satz = satz.lower()
    if m := re.search(r"\bfino alle (?:ore )?(\d{1,2})\b", satz):  # "domenica 3 gennaio 2027 ... chiuse fino alle 13.00"
        heute_zu = _schliesst_heute(satz.replace(m.group(0), " ").replace("al pubblico", " "), jetzt)
        return False if heute_zu and jetzt.hour >= int(m.group(1)) else heute_zu
    if re.search(r"\bfino\b|\bda (?:oggi|domani)\b", satz):
        return None

    def tag(zahl: str, monat: str) -> tuple[int, int]:
        return _MONATE_IT.index(monat) + 1, int(zahl)
    heute = (jetzt.month, jetzt.day)
    if m := re.search(rf"\bdal\s+{_WOCHENTAG_IT}{_TAG_IT}\s+al\s+{_WOCHENTAG_IT}{_TAG_IT}", satz):
        if not m.group(4):
            return None
        von, bis = tag(m.group(1), m.group(2) or m.group(4)), tag(m.group(3), m.group(4))
        return von <= heute <= bis if von <= bis else heute >= von or heute <= bis
    if re.search(r"\bdal\b|\bal\b", satz):
        return None
    tage, monat = [], None
    for zahl, name in reversed(re.findall(rf"\b{_TAG_IT}\b", satz)):  # "25 e 26 dicembre": der Monat steht hinter dem letzten Tag
        monat = name or monat
        if monat is None:
            return None
        tage.append(tag(zahl, monat))
    return heute in tage if tage else None


_CAMPRA_FARBEN = {"blu", "rossa", "nera"}


def _campra_farben(text: str) -> Befund | None:
    """"Aperta la pista blu. Le piste rossa e nera sono chiuse fino a nuovo avviso." (seit Ende Dezember 2026): eingeschraenkt,
    offen nur, wenn alle drei Farben offen sind. Eine Farbe in beiden Saetzen ist ein Widerspruch: unbekannt."""
    liste = r"((?:blu|rossa|nera)(?:(?:\s*,\s*|\s+e\s+)(?:blu|rossa|nera))*)"
    m = re.search(rf"\bApert[ae] (?:la pista|le piste) {liste}\s*\.(?:\s*(?:La pista|Le piste) {liste} (?:è|sono) chius[ae]\b[^.!?]*[.!?]?)?", text, re.I)
    if not m:
        return None
    auf, zu = (set(re.findall(r"blu|rossa|nera", (g or "").lower())) for g in m.groups())
    status = UNBEKANNT if auf & zu else OFFEN if auf == _CAMPRA_FARBEN else ENG
    return Befund(status, m.group(0).strip())


def lese_campra(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """campra.ch, Startseite: Ueberschrift "Aperti 18 km di piste di sci di fondo", kein Stand. "Venerdì 25 dicembre le piste sono chiuse"
    gilt nur an den genannten Tagen. Eine Schliessung, die nicht sicher zu deuten ist, ist neben "Aperti" ein Widerspruch: unbekannt."""
    text = _text(sel.css("body"))
    offen = re.search(r"\bApert[ie] (\d+(?:[.,]\d+)?) km di piste", text)
    farben = _campra_farben(text)
    if farben:
        text = text.replace(farben.roh, " ")
    unklar = None
    for m in re.finditer(r"[^.!?]*\b(?:piste\b[^.!?]*\bchiuse|chiuse\b[^.!?]*\bpiste)\b[^.!?]*", text, re.I):
        satz = m.group(0).strip()
        heute = _schliesst_heute(satz, jetzt)
        if heute:
            return {"Campra": Befund(ZU, satz, jetzt.replace(hour=0, minute=0, second=0, microsecond=0))}
        if heute is None:
            unklar = satz
    if farben:
        return {"Campra": Befund(UNBEKANNT, f"{farben.roh}; {unklar}") if unklar else farben}
    if offen:
        km = parse_zahl(offen.group(1).replace(".", ","))
        if unklar:
            return {"Campra": Befund(UNBEKANNT, f"{offen.group(0)}; {unklar}")}
        return {"Campra": Befund(aus_km(km, None), offen.group(0), None, km)}
    # ohne "Aperti ... km" gilt eine Schliessung ohne jedes Datum, sonst bleibt der Zustand unbekannt
    return {"Campra": Befund(UNBEKANNT if re.search(r"\d", unklar) else ZU, unklar)} if unklar else {}


def lese_evolene(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """evolene-region.ch, Live: Block "Ski de fond" mit "Ouvert"/"Fermé" und km je Loipe, "Dernière actualisation : 24.12.2026 - 11:39"."""
    m = re.search(r"Dernière actualisation\s*:\s*(\d{1,2}\.\d{1,2}\.\d{4})\s*-\s*(\d{1,2}:\d{2})", _text(sel.css("body")))
    loipen = []
    for e in sel.css(".extensible__container"):
        if not re.match(r"\d+/\d+ Ski de fond", _text(e.css(".extensible__title")[:1])):
            continue
        for z in e.css(".live__opening"):
            p = [_text(x) for x in z.css("p")]
            if len(p) >= 3:
                loipen.append((p[1], {"ouvert": OFFEN, "fermé": ZU}.get(p[0].lower(), UNBEKANNT), _km(p[2])))
    return {"Evolène": aus_loipen(loipen, parse_datum(f"{m.group(1)} {m.group(2)}") if m else None)} if loipen else {}


_INFOSNOW = {"in betrieb": OFFEN, "offen": OFFEN, "ausser betrieb": ZU, "geschlossen": ZU}


def lese_infosnow_grimmialp(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """infosnow.ch, Bericht der Bergbahnen Diemtigtal (HTML in einem Skript): Block "Langlauf (geschlossen)", je Loipe ein Bild mit alt
    "ausser Betrieb". Kein Stand: offen braucht die Kilometer der offenen Loipen."""
    je_strecke: dict[str, list[Status]] = {}
    for r in sel.xpath("//div[contains(@class,'isH1')][starts-with(normalize-space(),'Langlauf')]/following-sibling::div[1]"
                       "//div[contains(concat(' ',@class,' '),' isRec ')]"):
        name = _text(r.css(".isTxt")[:1])
        bild = (r.xpath(".//img[contains(@src,'/state')]/@alt").get() or "").lower()
        if "km" in name:
            strecke = re.sub(r"\s*\b(klassisch|skating)\b", "", name, flags=re.I)
            je_strecke.setdefault(strecke, []).append(_INFOSNOW.get(bild, UNBEKANNT))
    # Klassisch und Skating auf derselben Strecke zaehlen einmal; nur eine Technik offen: eingeschraenkt
    loipen = [(n, UNBEKANNT if UNBEKANNT in z else z[0] if len(set(z)) == 1 else ENG, _km(n)) for n, z in je_strecke.items()]
    return {"Diemtigtal": aus_loipen(loipen, None)} if loipen else {}


def lese_taesch(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """zermatt.swiss, Langlaufloipe Taesch (Taesch-Randa), kein Stand. Der sichtbare Text zeigt den Zustand nicht bei jedem Abruf, die
    Seitendaten (JSON "__NUXT_DATA__", eine Liste, deren Eintraege sich ueber ihre Nummer verweisen) immer."""
    roh = sel.xpath("//script[@id='__NUXT_DATA__']/text()").get()
    try:
        daten = json.loads(roh or "[]")
    except ValueError:
        return {}
    for e in daten:
        if isinstance(e, dict) and {"Name", "Opening_Status_Filter__c"} <= e.keys():
            name, wort = (daten[i] if isinstance(i := e[k], int) and 0 <= i < len(daten) else None for k in ("Name", "Opening_Status_Filter__c"))
            if name == "Langlaufloipe Täsch" and isinstance(wort, str):
                return {"Täsch-Randa": Befund(deute_zustand(wort)[0], wort)}
    return {}


GNADENALM_KM = 20  # Vollbetrieb laut Seite (24.12.2026); fehlt eine der drei Loipen (3,5, 5,5 und 7,2 km), sind es unter 90 %


def lese_gnadenalm(sel: Selector, jetzt: datetime) -> dict[str, Befund]:
    """gnadenalm.com, Schnee- und Loipenbericht: unter der Ueberschrift "Loipen" Betrieb, Zustand und "Offene Loipen: 20 km"; kein Stand."""
    kasten = sel.xpath("//h2[normalize-space()='Loipen']/ancestor::header[1]/following-sibling::ul[1]")
    text = " ".join(_text(li) for li in kasten.xpath("./li"))
    m = re.search(r"Betrieb\s*:\s*(\w+)", text)
    if not m:
        return {}
    status, km = deute_zustand(m.group(1))[0], _km(text)
    if status == OFFEN and km is not None:
        status = aus_km(km, GNADENALM_KM)
    return {"Gnadenalm": Befund(status, text, None, km if status != ZU else None, GNADENALM_KM)}


NETZSEITEN = {
    # P92: Trentino, Suedtirol, Tessin
    "netz_trentino": NetzseitenAdapter(lese_trentino), "netz_malosco": NetzseitenAdapter(lese_malosco),
    "netz_ahrntal": NetzseitenAdapter(lese_ahrntal), "netz_bedretto": NetzseitenAdapter(lese_bedretto),
    "netz_campra": NetzseitenAdapter(lese_campra),
    # P93: uebrige Schweiz
    "netz_vallee_de_joux": NetzseitenAdapter(lese_vallee_de_joux), "netz_gonten": NetzseitenAdapter(lese_gonten),
    "netz_le_cret": NetzseitenAdapter(lese_le_cret), "netz_finsterwald": NetzseitenAdapter(lese_finsterwald),
    "netz_evolene": NetzseitenAdapter(lese_evolene), "netz_grimmialp": NetzseitenAdapter(lese_infosnow_grimmialp),
    "netz_taesch": NetzseitenAdapter(lese_taesch),
    # P94: Oesterreich
    "netz_lech": NetzseitenAdapter(lese_lech), "netz_gnadenalm": NetzseitenAdapter(lese_gnadenalm),
}
