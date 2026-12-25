"""Vereins-, Gemeinde- und Kreisseiten in Bayern und Baden-Wuerttemberg mit Loipenbericht (P100 bis P102, 25.12.2026, nur Test).

Leseregeln wie in gemeindeseiten.py, eine Funktion lese_* je Seitenaufbau. Schnappschuesse vom 25.12.2026 liegen unter
tests/fixtures/<quelle>/2026-12-25 (gekuerzt, ohne Kontaktdaten), der Befund je Seite steht an der Leseregel.

Drei Seiten nennen den Zustand nur in einem Satz oder je Technik fuer das ganze Netz (Gerstetten, Grainau, Farchant). Welche Loipen
dazu gehoeren, steht dort auf einer zweiten Seite desselben Betreibers und deshalb in config["loipen"] (NetzAdapter).
"""

import re
from datetime import datetime

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher
from loipen.adapters.gemeindeseiten import Bericht, GemeindeseitenAdapter, Zeile, _laenge, _technik, _text, deute_zustand
from loipen.adapters.normalisierung import BERLIN, parse_datum, slugify
from loipen.models import Status, Technik

_TAG = r"\d{1,2}\.\d{1,2}\.(?:\d{4}|\d{2})(?!\d)"
_UHR = r"\d{1,2}:\d{2}"
_UNKLAR = "Angabe nicht eindeutig"  # kein Zustandswort: bleibt unbekannt und wird gemeldet


def _heute() -> datetime:
    return datetime.now(BERLIN)


def _zeitpunkt(text: str) -> datetime | None:
    """'10.12.26,  09:42 Uhr' und '24.12.2026 08:16' -> Zeitpunkt; ohne Uhrzeit nur der Tag."""
    m = re.search(rf"({_TAG})(?:\D{{1,3}}({_UHR}))?", text)
    return parse_datum(" ".join(t for t in m.groups() if t)) if m else None


def _spurtag(text: str) -> datetime | None:
    """Tag der Spur; '01.12.' ohne Jahr ist der letzte 1. Dezember, der schon vorbei ist."""
    if tag := _zeitpunkt(text):
        return tag
    m = re.search(r"(?<!\d)(\d{1,2}\.\d{1,2}\.)", text)
    jahre = (_heute().year, _heute().year - 1)
    return next((d for j in jahre if (d := parse_datum(f"{m.group(1)}{j}")) and d <= _heute()), None) if m else None


def _km_im_namen(text: str) -> tuple[str, float | None]:
    """'Waldrunde 5,9 km' -> ('Waldrunde', 5.9)."""
    m = re.match(r"(.+?)\s+(\d+(?:,\d+)?\s*km)$", text)
    return (m.group(1), _laenge(m.group(2))) if m else (text, None)


# --- P100: Oberpfaelzer Wald und Steinwald -------------------------------------------------------------------------------


def lese_silberhuette(sel: Selector, url: str) -> Bericht:
    """slz-silberhuette.org, Loipenstatus: Abschnitte Klassik und Skating, je Loipe div.overview-row mit Statuswort und eigenem
    "Aktualisiert: 24.12.2026 08:16". Dieselbe Runde steht in beiden Abschnitten; sie wird eine Loipe, es gilt der aeltere Stand."""
    b = Bericht()
    runden: dict[str, Zeile] = {}
    for reihe in sel.css("div.overview-row"):
        technik = _text(reihe.xpath("(./preceding::h2)[last()]"))
        feld = {"Klassik": "klassisch", "Skating": "skating"}.get(technik)
        name = _text(reihe.css("h3")[:1])
        if not feld or not name:
            continue
        km = re.match(r"\d+(?:,\d+)?\s*km", name)
        z = runden.setdefault(name, Zeile(f"Silberhütte {name}", laenge_km=_laenge(km.group(0)) if km else None,
                                          nachtloipe=True if "nachtloipe" in name.lower() else None))
        setattr(z, feld, _text(reihe.css(".overview-status")[:1]))
        stand = _zeitpunkt(_text(reihe.css(".overview-updated")[:1]))
        z.stand = min(filter(None, (z.stand, stand)), default=None)
        zusatz = _text(reihe.css(".overview-condition")[:1])
        z.zusatz = "; ".join(t for t in (z.zusatz, f"{technik}: {zusatz}" if zusatz else "") if t)
    b.zeilen = list(runden.values())
    return b


def lese_letzau(sel: Selector, url: str) -> Bericht:
    """langlauf-letzau.de: je Loipe ein farbiger Absatz "Waldrunde 5,9 km", darunter ein Bild mit dem Zustand als Bildunterschrift
    ("Die Loipe ist noch nicht präpariert."). Darueber "Aktualisiert: 10.12.26, 09:42 Uhr" fuer alle."""
    b = Bericht(stand=_zeitpunkt(_text(sel.xpath("//p[starts-with(normalize-space(.),'Aktualisiert')]")[:1])))
    for p in sel.xpath("//p[contains(@class,'has-background')][.//a]"):
        name, km = _km_im_namen(_text(p))
        zustand = _text(p.xpath("./following-sibling::*[1][self::figure]//figcaption"))
        if km is not None:
            b.zeilen.append(Zeile(name, zustand=zustand.rstrip(". "), laenge_km=km, nachtloipe=True if "nachtloipe" in name.lower() else None))
    return b


def lese_steinwald(sel: Selector, url: str) -> Bericht:
    """steinwald-urlaub.de, Loipen im Ueberblick: Ueberschrift "Saubadloipe (Zubringerloipe A)", darunter START, LÄNGE und
    "Loipen-Status: 1.1.27 geschlossen". Das Datum lag am 25.12.2026 in der Zukunft und meint dann "bis": nur ein Tag, der schon
    vorbei ist, zaehlt als Stand."""
    b = Bericht()
    for block in sel.xpath("//div[contains(@class,'dmNewParagraph')][contains(.,'Loipen-Status')]"):
        name = _text(block.xpath("(./preceding::h4[normalize-space(translate(., '\ufeff\xa0', ''))])[last()]")).replace("\ufeff", "")
        name = re.sub(r"\s+", " ", re.sub(r"\(\s+", "(", re.sub(r"\s+\)", ")", name))).strip()
        text = _text(block)
        status = re.search(rf"Loipen-Status:\s*({_TAG})?\s*(.*)$", text)
        km = re.search(r"LÄNGE:\s*([\d,]+\s*km)", text)
        start = re.search(r"START:\s*(.*?)\s*LÄNGE", text)
        if not name or not status:
            continue
        tag = parse_datum(status.group(1)) if status.group(1) else None
        b.zeilen.append(Zeile(name, zustand=status.group(2).strip(), laenge_km=_laenge(km.group(1)) if km else None,
                              stand=tag if tag and tag <= _heute() else None,
                              zusatz="; ".join(t for t in (f"Start {start.group(1)}" if start else "", status.group(1) or "") if t)))
    return b


# --- P101: Nordschwarzwald und Schwaebische Alb ----------------------------------------------------------------------------


def lese_kaltenbronn(sel: Selector, url: str) -> Bericht:
    """infozentrum-kaltenbronn.de, Loipenbericht: Tabelle Loipen / km / Zuletzt präpariert / Zustand / Klassik / Skating /
    Einstufung mit Zwischenueberschriften. "(1)" bei Skating ist eine Fussnote und zaehlt nicht. Der Stand der Seite war am
    25.12.2026 leer; steht in "Zuletzt präpariert" ein Datum, ist es der Tag der Spur. Ein unlesbarer Eintrag dort belegt kein "gespurt"."""
    kopf = re.search(rf"Aktualisiert:\s*({_TAG}(?:\D{{1,3}}{_UHR})?)", _text(sel.xpath("//body")))
    b = Bericht(stand=_zeitpunkt(kopf.group(1)) if kopf else None)
    for tr in sel.xpath("//table[contains(@class,'tablepress')][contains(.,'Zustand')]/tbody/tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) < 7 or not td[1]:
            continue  # Zwischenueberschrift
        kl, sk = td[4].upper() == "X", td[5].upper() == "X"
        spur = _spurtag(td[2])
        unklar = td[2] not in ("", "-", "–") and spur is None and deute_zustand(td[3])[0] != Status.GESCHLOSSEN
        b.zeilen.append(Zeile(td[0], zustand=_UNKLAR if unklar else td[3], laenge_km=_laenge(f"{td[1]} km"), schwierigkeit=td[6], stand=spur, stand_ist_spurung=spur is not None,
                              technik=Technik.BEIDES if kl and sk else Technik.KLASSISCH if kl else Technik.SKATING if sk else Technik.UNBEKANNT,
                              zusatz=f"zuletzt präpariert {td[2]}" if td[2] else ""))
    return b


def lese_nusplingen(sel: Selector, url: str) -> Bericht:
    """tsv-nusplingen.de, Schneebericht: Tabelle Info / Strecke / Loipe / klassisch / Skating mit einer Zeile je Streckenteil; Info
    ist der Zustand. Kein Stand, keine Laenge."""
    b = Bericht()
    for tr in sel.xpath("//table[contains(.,'Strecke') and contains(.,'klassisch')]/tbody/tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) < 5 or not td[1]:
            continue
        kl, sk = td[3].upper() == "X", td[4].upper() == "X"
        b.zeilen.append(Zeile(td[1], zustand=td[0],
                              technik=Technik.BEIDES if kl and sk else Technik.KLASSISCH if kl else Technik.SKATING if sk else Technik.UNBEKANNT,
                              zusatz=f"Loipe {td[2]}" if td[2] not in ("", "-") else ""))
    return b


def _nach_wort(text: str, wort: str, ende: str) -> str:
    """Text zwischen "Zustand klassische-Loipe:" und der naechsten Angabe."""
    m = re.search(rf"{wort}\s*:?\s*(.*?)\s*(?:{ende}|$)", text, re.I)
    return m.group(1).strip(" .!") if m else ""


def lese_tieringen(sel: Selector, url: str) -> Bericht:
    """sv-tieringen.de, Hörnleloipe: "Update: Sonntag, 20.12.2026, 19:54 h", "Schneehöhe: 0 cm" und je ein Feld fuer den Zustand
    der klassischen und der Skating-Loipe. Ohne Schnee laesst der Verein die Felder leer, dann bleibt der Zustand unbekannt."""
    text = re.sub(r"\s+\.(?=\d)", ".", _text(sel.xpath("//*[@id='hoernleloipe']")))  # das Datum steckt in mehreren span
    if "Zustand klassische-Loipe" not in text:
        return Bericht()
    ende = r"Zustand (?:klassische|Skating)-Loipe|Wetter\s*:|WP\b|Webcam"
    schnee = re.search(r"Schneehöhe:\s*(\d+(?:\s*-\s*\d+)?\s*cm)", text)
    kl, sk = (_nach_wort(text, f"Zustand {t}-Loipe", ende) or "-" for t in ("klassische", "Skating"))
    update = re.search(rf"Update:\s*(?:[A-Za-z]+,?\s*)?({_TAG}(?:\D{{1,3}}{_UHR})?)", text)
    stand = _zeitpunkt(update.group(1)) if update else None
    return Bericht([Zeile("Hörnleloipe", klassisch=kl, skating=sk, zusatz=f"Schneehöhe {schnee.group(1)}" if schnee else "")],
                   stand=stand if stand and stand <= _heute() else None)


def lese_bitz(sel: Selector, url: str) -> Bericht:
    """tv-bitz.de, Lift und Loipe: Kasten "aktueller Stand: (20.12.2026, 08:18 Uhr/SK)", darunter "LOIPEN klassisch:" und
    "LOIPE Skating" mit dem Zustand in der naechsten Zeile, danach der Hinweis auf Facebook. Gelesen wird immer die ganze Angabe
    ("geöffnet ab Freitag" ist nicht offen); fehlt das Ende, bleibt Skating unbekannt."""
    text = _text(sel.xpath("//body"))
    m = re.search(rf"aktueller Stand:\s*\(({_TAG}\D{{1,3}}{_UHR})[^)]*\)(.*)$", text, re.I)
    if not m:
        return Bericht()
    kl = re.search(r"LOIPEN? klassisch\s*:?\s*(.{0,60}?)\s*LOIPEN? Skating", m.group(2), re.I)
    sk = re.search(r"LOIPEN? Skating\s*:?\s*(.{0,80}?)\s*(?:Besuchen Sie|$)", m.group(2), re.I)
    if not kl:
        return Bericht()
    return Bericht([Zeile("Bitzer Loipe", klassisch=kl.group(1) or "-", skating=(sk.group(1) or "-") if sk else "-")], stand=_zeitpunkt(m.group(1)))


def lese_esslingen(sel: Selector, url: str) -> Bericht:
    """landkreis-esslingen.de, Wintersport: je Loipe eine Ueberschrift und eine Tabelle Zustand / Gespurt / Schneehöhe / Stand /
    Hinweise. "Gespurt: nein" gilt. "Gespurt: ja" gilt nur, wenn der Zustand leer, gut oder offen ist und kein Hinweis eine Sperre nennt; sonst
    zaehlt der Zustand, auch wenn er unbekannt ist."""
    b = Bericht()
    for h3 in sel.xpath("//h3[contains(.,'Loipe')]"):
        feld = {}
        for tr in h3.xpath("(./following::table)[1]//tr"):
            td = [_text(t) for t in tr.xpath("./td")]
            if len(td) >= 2:
                feld[td[0].rstrip(": ")] = td[1]
        if "Gespurt" not in feld:
            continue
        gespurt = {"ja": "gespurt", "nein": "nicht gespurt"}.get(feld["Gespurt"].lower(), feld["Gespurt"])
        zustand = feld.get("Zustand", "")
        if deute_zustand(gespurt)[0] == Status.OFFEN:
            gut = zustand.lower() in ("", "-", "gut", "sehr gut") or deute_zustand(zustand)[0] == Status.OFFEN
            wert = gespurt if gut else zustand
            if deute_zustand(wert)[0] != Status.GESCHLOSSEN and re.search(r"gesperrt|sperrung|geschlossen|\bnicht\b", feld.get("Hinweise", ""), re.I):
                wert = _UNKLAR
        else:
            wert = zustand if zustand and deute_zustand(zustand)[0] == Status.GESCHLOSSEN else gespurt or zustand or "-"
        name = re.sub(r"\s*\([^)]*\)$", "", _text(h3))
        b.zeilen.append(Zeile(name, zustand=wert, technik=_technik(_text(h3)), stand=_zeitpunkt(feld.get("Stand", "")),
                              zusatz="; ".join(f"{k} {feld[k]}" for k in ("Zustand", "Schneehöhe", "Hinweise") if feld.get(k))))
    return b


# --- Ein Zustand fuer das ganze Netz: Gerstetten (P101), Grainau und Farchant (P102) ---------------------------------------


def lese_gerstetten(sel: Selector, url: str) -> Bericht:
    """sc-gerstetten.de, Kasten "Lifte und Loipen": eine Zeile je Technik mit span.label ("nicht präpariert"); andere Werte stehen
    auskommentiert im HTML ("präpariert", "eingeschränkt"). Kein Stand."""
    zeile = Zeile("")
    for tr in sel.xpath("//tr[td/span[contains(@class,'label')]]"):
        feld = {"Klassisch": "klassisch", "Skating": "skating"}.get(_text(tr.xpath("./td[1]")))
        if feld:
            setattr(zeile, feld, _text(tr.xpath("./td[2]")))
    return Bericht([zeile] if zeile.klassisch is not None or zeile.skating is not None else [])


_NETZSATZ = re.compile(
    r"(?:(?:die|alle|unsere) )?loipen(?: im loisachtal| in grainau)?(?: sind)?(?: (?:aktuell|derzeit|zurzeit|momentan|heute|leider))*"
    r"(?: (?P<nicht>(?:noch )?nicht(?: mehr)?)| (?P<teil>teilweise|eingeschränkt|bedingt|stellenweise)| (?:frisch|gut|wieder|bestens))?"
    r" (?:(?P<auf>gespurt|präpariert|geöffnet|offen|befahrbar)|(?P<zu>geschlossen|gesperrt))[!. ]*", re.I)


def _netzsatz(text: str) -> str:
    """Zustand aus einem Satz ueber alle Loipen: "Loipen geschlossen!" -> "geschlossen". Nur der ganze, bekannte Satz zaehlt: steht
    eine Ausnahme oder ein einzelner Ort darin, gilt er nicht fuer das ganze Netz und der Zustand bleibt unbekannt."""
    m = _NETZSATZ.fullmatch(text.strip())
    if not m or (m["nicht"] and m["zu"]):
        return _UNKLAR
    if m["zu"] and not m["teil"]:
        return "geschlossen"
    return "nicht gespurt" if m["nicht"] else "eingeschränkt" if m["teil"] else "gespurt"


def lese_grainau(sel: Selector, url: str) -> Bericht:
    """grainau.de, Langlaufen: Ueberschrift "Aktuelle Information:", darunter "Loipen geschlossen!" und "Stand 10.12.26" fuer alle."""
    h2 = sel.xpath("//h2[starts-with(normalize-space(.),'Aktuelle Information')]/following::h2[1]")
    if not h2 or "loipe" not in _text(h2[0]).lower():
        return Bericht()
    stand = re.search(rf"Stand:?\s*({_TAG})", _text(h2[0].xpath("./following-sibling::*[1]")))
    return Bericht([Zeile("", zustand=_netzsatz(_text(h2[0])))], stand=parse_datum(stand.group(1)) if stand else None)


def lese_farchant(sel: Selector, url: str) -> Bericht:
    """farchant.de, Schneeschuh- und Langlaufen: fetter Satz "11.12.26: Die Loipen im Loisachtal sind nicht gespurt!" fuer das
    Loipennetz von Farchant, Oberau und Eschenlohe."""
    for fett in sel.xpath("//article//strong"):
        m = re.match(rf"({_TAG}):?\s*(.*\bLoipen\b.*)$", _text(fett))
        if m:
            return Bericht([Zeile("", zustand=_netzsatz(m.group(2)))], stand=parse_datum(m.group(1)))
    return Bericht()


class NetzAdapter(GemeindeseitenAdapter):
    """Die Seite nennt den Zustand fuer das ganze Netz (eine Zeile, evtl. je Technik); die Loipen selbst stehen in config["loipen"]:
    {name, gebiet, technik, laenge_km, schwierigkeit, nachtloipe, lat, lon, url}."""

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        def leser(sel: Selector, url: str) -> Bericht:
            b = self.leser(sel, url)
            b.zeilen = [self._zeile(lo, z) for z in b.zeilen[:1] for lo in config["loipen"]]
            return b

        karte = {slugify(lo["name"]): lo["gebiet"] for lo in config["loipen"]}
        return GemeindeseitenAdapter(leser, self.stand_pflicht).run(base_url, {**config, "gebiet_map": karte}, fetcher)

    @staticmethod
    def _zeile(lo: dict, z: Zeile) -> Zeile:
        technik = Technik(lo.get("technik", "unbekannt"))
        neu = Zeile(lo["name"], technik=technik, laenge_km=lo.get("laenge_km"), schwierigkeit=lo.get("schwierigkeit", ""), url=lo.get("url"),
                    nachtloipe=lo.get("nachtloipe"), lage=(lo["lat"], lo["lon"]) if lo.get("lat") else None, zustand=z.zustand)
        if z.klassisch is not None or z.skating is not None:
            neu.klassisch = z.klassisch if technik in (Technik.KLASSISCH, Technik.BEIDES) else None
            neu.skating = z.skating if technik in (Technik.SKATING, Technik.BEIDES) else None
            neu.technik = None
        return neu


SUEDDEUTSCHLAND_SEITEN = {
    "silberhuette": GemeindeseitenAdapter(lese_silberhuette), "letzau": GemeindeseitenAdapter(lese_letzau, stand_pflicht=True),
    "steinwald": GemeindeseitenAdapter(lese_steinwald),
    "kaltenbronn": GemeindeseitenAdapter(lese_kaltenbronn), "nusplingen": GemeindeseitenAdapter(lese_nusplingen),
    "tieringen": GemeindeseitenAdapter(lese_tieringen, stand_pflicht=True), "bitz": GemeindeseitenAdapter(lese_bitz, stand_pflicht=True),
    "esslingen": GemeindeseitenAdapter(lese_esslingen), "gerstetten": NetzAdapter(lese_gerstetten),
    "grainau": NetzAdapter(lese_grainau, stand_pflicht=True), "farchant": NetzAdapter(lese_farchant, stand_pflicht=True),
}
