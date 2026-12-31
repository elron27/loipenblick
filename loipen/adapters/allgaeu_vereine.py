"""Vereins- und Liftseiten im Allgaeu mit Loipenbericht, zweiter Durchgang (P109, 31.12.2026).

Leseregeln wie in gemeindeseiten.py, eine Funktion lese_* je Seitenaufbau. Schnappschuesse vom 31.12.2026 liegen unter
tests/fixtures/<quelle>/2026-12-31. Angaben, die nur eine andere Seite des Betreibers nennt, stehen in config/stammdaten/allgaeu.yaml.
Wangen und Vogt schreiben freie Saetze: als Zustand zaehlt nur, was eindeutig fuer alle Loipen gilt, alles andere bleibt unbekannt
und wird gemeldet.
"""

import re

from parsel import Selector

from loipen.adapters.gemeindeseiten import Bericht, GemeindeseitenAdapter, Zeile, _laenge, _text, deute_zustand
from loipen.adapters.normalisierung import parse_datum
from loipen.models import Status, Technik

_TAG = r"\d{1,2}\.\d{1,2}\.(?:\d{4}|\d{2})"
_UNKLAR = "Angabe nicht eindeutig"  # kein Zustandswort: bleibt unbekannt und wird gemeldet


def _textzeilen(sel) -> list[str]:
    """Text je sichtbarer Zeile: <br>, Absatz und Ueberschrift trennen."""
    html = re.sub(r"(?i)<br\s*/?>|</(?:p|h\d|div|li)>", "\n", sel.get() or "")
    html = re.sub(r"<[^>]+>", "", re.sub(r"\n+", "\n", html))
    zeilen = (_text(Selector(f"<p>{z}</p>")) for z in html.split("\n"))
    return [z for z in zeilen if z]


def _wort(text: str) -> str:
    """"⛔️ nicht befahrbar" -> "nicht befahrbar"; Lob vor dem Zustandswort ("frisch gespurt") aendert am Zustand nichts."""
    text = re.sub(r"^[^\w]+|[\s.!]+$", "", text)
    text = re.sub(r"^(?:(?:sehr|gut|frisch|wieder|bestens|derzeit|aktuell)\s+)+(?=\w)", "", text, flags=re.I)
    return "geschlossen" if re.fullmatch(r"(?:nicht in|kein|außer) betrieb", text, re.I) else text


# Saetze, die am Zustand der Loipen nichts aendern: Gruss, Dank, Verweis und alles, was nur Lift oder Parkplatz betrifft
_GRUSS = re.compile(r"(?:liebe\b|hallo\b|(?:viel|viele)\s+(?:spaß|freude|grüße)|(?:sportliche|schöne)?\s*grüße|wir (?:wünschen|freuen uns)"
                    r"|danke|vielen dank|euer\b|eure\b|aktuelle infos der .* finden sie unter)", re.I)
_LIFT = re.compile(r"\b(?:ski)?lift|parkplatz|hütte|kiosk", re.I)
_EINWAND = re.compile(r"loipe|runde\b|spur|langlauf(?!freunde)|befahr|präpar|sperr|geschlossen|leider|aber\b|nicht\b|nur\b|kein|\bab\b|regen|tau", re.I)


def _belanglos(satz: str) -> bool:
    if _LIFT.search(satz):  # "Skilift: nicht in Betrieb", "Der Parkplatz ist gesperrt"
        return not re.search(r"loipe|runde\b|spur|langlauf", satz, re.I)
    return bool(_GRUSS.match(satz)) and not _EINWAND.search(satz)


# Legende Thalhofen: keine Loipe, Langlaufen bedingt moeglich, gute Loipenverhaeltnisse
_THALHOFEN = {"keine loipe": "geschlossen", "langlaufen bedingt möglich": "eingeschränkt", "gute loipenverhältnisse": "geöffnet"}


def _farbe(td) -> str:
    m = re.search(r"background(?:-color)?:\s*(#[0-9a-f]{6})", td.attrib.get("style", ""), re.I)
    return m.group(1).lower() if m else ""


def lese_thalhofen(sel: Selector, url: str) -> Bericht:
    """fc-thalhofen.de: Reiter "Loipen-Zustandsbericht" mit "21.02.2026 - 8:30 Uhr:", einer Farblegende und einer Tabelle
    Loipe / Laenge / diagonal / skating. Der Zustand steckt in der Hintergrundfarbe, die Bedeutung kommt aus der Legende der Seite."""
    b = Bericht()
    kasten = sel.xpath("//div[@id='loipen-zustandsbericht']")
    text = _text(kasten)
    if m := re.search(rf"({_TAG})\s*[-–]?\s*(\d{{1,2}}:\d{{2}})\s*Uhr", text):
        b.stand = parse_datum(f"{m.group(1)} {m.group(2)}")
    elif len(tage := re.findall(_TAG, text)) == 1:  # bei mehreren Daten ohne Uhrzeit ist der Stand nicht eindeutig
        b.stand = parse_datum(tage[0])
    legende = {_farbe(td): _THALHOFEN[_text(td).lower()] for td in kasten.xpath(".//table//td") if _text(td).lower() in _THALHOFEN}
    for tr in kasten.xpath(".//table//tr"):
        td = tr.xpath("./td")
        if len(td) != 4 or "km" not in _text(td[1]) or _text(td[0]).startswith("Gesamt"):
            continue
        # eine Farbe, die nicht in der Legende steht, wird gemeldet
        kl, sk = (legende.get(_farbe(t), f"Farbe {_farbe(t) or 'fehlt'}") for t in td[2:])
        b.zeilen.append(Zeile(_text(td[0]), klassisch=kl, skating=sk, laenge_km=_laenge(_text(td[1]).split(";")[0])))
    return b


def lese_bidingen(sel: Selector, url: str) -> Bericht:
    """sv-bidingen.de, Skilift: "Stand 21.02.2026:", darunter je eine Zeile fuer Skilift und Langlauf-Loipe. Steht hinter der Loipe
    noch etwas anderes als Lift und Gruss ("ab Samstag", "Update: wieder gesperrt"), bleibt der Zustand unbekannt."""
    b = Bericht()
    zeilen = _textzeilen(sel.xpath("//div[contains(@class,'cd-block-content')][contains(.,'Stand')][contains(.,'Loipe:')]"))
    loipe = None
    for zeile in zeilen:
        if m := re.match(rf"Stand:?\s*({_TAG})", zeile):
            b.stand = b.stand or parse_datum(m.group(1))
        elif loipe is None and (m := re.match(r"Langlauf\s*-?\s*Loipe\s*:\s*(.*)", zeile, re.I)):
            loipe = Zeile("Loipe Bidingen", key="loipe", zustand=_wort(m.group(1)), technik=Technik.BEIDES)
            b.zeilen.append(loipe)
        elif loipe and not _belanglos(zeile):
            loipe.zustand = _UNKLAR
    return b


# Legende Warmisried: O = kein Betrieb, + = maessig fahrbar, ++ = gut fahrbar, +++ = sehr gut fahrbar
_WARMISRIED = {"0": "geschlossen", "o": "geschlossen", "+": "eingeschränkt", "++": "gespurt", "+++": "gespurt", "": "-"}


def lese_warmisried(sel: Selector, url: str) -> Bericht:
    """loipe-warmisried.de: "Der genaue Loipenstatus vom 17.01.2024", darunter Loipe / Skating / Diagonal / letzte Loipenpflege."""
    b = Bericht()  # der Schluessel loipe-warmisried stammt aus der frueheren Handliste (P98), damit Merklisten gueltig bleiben
    m = re.search(rf"Loipenstatus vom\s*({_TAG})", _text(sel))
    b.stand = parse_datum(m.group(1)) if m else None
    for tr in sel.xpath("//table[contains(.,'Skating') and contains(.,'Diagonal')]//tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) < 4 or not td[0] or "=" in td[0]:  # Kopf, Leerzeile, Legende
            continue
        sk, kl = (_WARMISRIED.get(t.lower(), t) for t in td[1:3])
        b.zeilen.append(Zeile(td[0], key="loipe-warmisried" if td[0] == "Standard Loipe" else None, klassisch=kl, skating=sk,
                              zusatz=f"letzte Pflege {td[3]}" if td[3] else ""))
    return b


# --- freie Saetze (Wangen, Vogt) -----------------------------------------------------------------------------------------

# Der Satz spricht von allen Loipen des Vereins: "Alle Loipen sind frisch gespurt", "Die Loipe ist geschlossen"
_ALLE = re.compile(r"(?:aktuell\s+|derzeit\s+)?(?:alle|die|unsere)?\s*loipen?(?:\s+(?:rund um|in|um)\s+(?:vogt|waldburg)"
                   r"(?:\s*(?:und|/)\s*(?:vogt|waldburg))?)?\s*(?:ist|sind|:)?\s+", re.I)
# Umschreibungen fuer "noch nicht gespurt": Wangen am 07.01.2026, Vogt am 29.12.2026. "Die Loipe" ohne Namen meint alle.
_ZU_WENIG = re.compile(r"(?:^|\b(?:die|der|den|unsere[nr]?|allen?|für)\s+)loipen?\b(?!\s+(?-i:[A-ZÄÖÜ]))"
                       r".*\b(?:zu wenig|nicht (?:genug|genügend|ausreichend)|kein(?:en)?) schnee\b", re.I)
_ANFAHRT = re.compile(r"\b(?:ski)?lang(?:lauf|laufen)\b.*\bweitere anfahrtswege in kauf\b", re.I)
_SPUR = re.compile(r"\b(?:gespurt|befahrbar|präpariert|gewalzt|geöffnet|offen|möglich)\b", re.I)
# der Satz gilt nur fuer einen Teil, einen anderen Ort oder eine andere Zeit
_TEIL = re.compile(r"\b(?:ist|sind|im|bei|am|ab|nur|außer|ausgenommen|in(?! betrieb))\b|runde|flutlicht", re.I)


def _zustand_aller_loipen(zeilen: list[str]) -> str:
    """Der Zustand aus freien Saetzen. Jeder Satz mit einem klaren Zustand muss von allen Loipen sprechen und alle muessen dasselbe
    sagen. Fuer "offen" muss auch jeder uebrige Satz bekannt belanglos sein (Gruss, Lift): "Ausgenommen die Flutlichtloipe", "ab
    Freitag" oder "Leider hat der Regen alles zerstoert" machen das Ergebnis unklar. Lieber einmal zu oft unbekannt als falsch offen."""
    gefunden: dict[Status, str] = {}
    fremd = False  # ein Satz, den wir nicht verstehen
    for satz in (s.strip() for z in zeilen for s in re.split(r"(?<=[^\d\s][.!?])\s+", z)):
        if _belanglos(satz):
            continue
        if _ANFAHRT.search(satz) or (_ZU_WENIG.search(satz) and not _TEIL.search(satz)):
            if _SPUR.search(satz):
                return _UNKLAR
            gefunden[Status.GESCHLOSSEN] = "nicht gespurt"
            continue
        m = _ALLE.match(satz)
        rest = _wort(satz[m.end():]) if m else ""
        if m and _TEIL.search(rest):  # "Die Loipen in Oberstdorf sind gespurt", "Die Loipe Damoos ist gespurt"
            return _UNKLAR
        status, _ = deute_zustand(rest if m else satz)
        if status == Status.UNBEKANNT:
            if m and _SPUR.search(satz):
                return _UNKLAR
            fremd = True
            continue
        if not m:
            return _UNKLAR
        gefunden[status] = rest
    if len(gefunden) != 1 or (fremd and Status.GESCHLOSSEN not in gefunden):
        return _UNKLAR
    return next(iter(gefunden.values()))


_WANGEN = ("Große Runde", "Nieratzer Runde", "Rund um Berg", "Flutlichtloipe Niederwangen")


def lese_berger_hoehe(sel: Selector, url: str) -> Bericht:
    """skilift-berger-hoehe.de: freie Saetze zu Lift und Loipe auf der Startseite ("Um die Loipe zu spuren liegt noch zu wenig
    Schnee") und "Letzte Aktualisierung: Mittwoch, 07.01.2026, 12:23 Uhr". Der Satz gilt fuer alle vier Runden (?show=Loipe)."""
    b = Bericht()
    m = re.search(rf"Letzte Aktualisierung:\D*({_TAG})(?:,\s*(\d{{1,2}}:\d{{2}}))?", _text(sel))
    b.stand = parse_datum(f"{m.group(1)} {m.group(2) or ''}".strip()) if m else None
    kasten = sel.xpath("//div[@id='text01']")
    if not kasten:
        return b
    zustand = _zustand_aller_loipen([z for k in kasten for z in _textzeilen(k)])
    b.zeilen = [Zeile(n, zustand=zustand, technik=Technik.SKATING if n.startswith("Flutlicht") else Technik.BEIDES,
                      nachtloipe=True if n.startswith("Flutlicht") else None) for n in _WANGEN]
    return b


# Loipenkarte Vogt-Waldburg des Vereins; die zwei "nur temporaer gespurten" (Marktanner, Spehner) bleiben aussen vor
_VOGT = {"Loipe Damoos (Flutlichtstadion)": 3.0, "Loipe Feld": 2.0, "Loipe Höferwiesen": 5.0, "Loipe Blauensee": 5.0,
         "Verbindungsloipe Vogt–Waldburg": 7.0, "Loipe Neuer Sportplatz Waldburg": 2.0}


def lese_vogt(sel: Selector, url: str) -> Bericht:
    """sc-vogt.de, "Loipenbericht Vogt und News": oben das Datum, darunter freie Saetze fuer alle Loipen um Vogt und Waldburg. Ab dem
    Absatz "Flutlicht taeglich ..." folgen Dauerhinweise, die nichts ueber heute sagen."""
    b = Bericht()
    kasten = sel.xpath("//h1[contains(.,'Loipenbericht Vogt')]/following::div[contains(@class,'rte')][1]")
    zeilen = _textzeilen(kasten) if kasten else []
    m = re.match(_TAG, zeilen[0]) if zeilen else None
    b.stand = parse_datum(m.group(0)) if m else None
    # eine Zeile nur aus einem Datum (auch mit Wochentag) beginnt den aelteren Bericht
    ende = next((i for i, z in enumerate(zeilen) if i and (z.startswith("Flutlicht täglich") or re.fullmatch(rf"(?:\w+,?\s+)?{_TAG}\s*:?", z))), None)
    if not zeilen:
        return b
    zustand = _UNKLAR if ende is None else _zustand_aller_loipen(zeilen[1:ende])  # None: Dauerhinweise nicht erkannt
    b.zeilen = [Zeile(n, zustand=zustand, technik=Technik.BEIDES, laenge_km=km, nachtloipe=True if "Flutlicht" in n else None) for n, km in _VOGT.items()]
    return b


ALLGAEU_VEREINE = {
    "thalhofen": GemeindeseitenAdapter(lese_thalhofen, stand_pflicht=True), "bidingen": GemeindeseitenAdapter(lese_bidingen, stand_pflicht=True),
    "warmisried": GemeindeseitenAdapter(lese_warmisried, stand_pflicht=True),
    "berger-hoehe": GemeindeseitenAdapter(lese_berger_hoehe, stand_pflicht=True), "vogt": GemeindeseitenAdapter(lese_vogt, stand_pflicht=True),
}
