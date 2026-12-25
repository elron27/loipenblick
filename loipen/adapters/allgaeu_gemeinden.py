"""Vereins- und Gemeindeseiten im Allgaeu mit Loipenbericht (P95 bis P97, 25.12.2026).

Leseregeln wie in gemeindeseiten.py, eine Funktion lese_* je Seitenaufbau. Schnappschuesse vom 25.12.2026 liegen unter
tests/fixtures/<quelle>/2026-12-25, der Befund je Seite steht an der Leseregel. Laenge und Schwierigkeit, die nur eine andere
Seite desselben Betreibers nennt, stehen in config/stammdaten/allgaeu.yaml.
"""

import json
import re
from datetime import timedelta

from parsel import Selector

from loipen.adapters.eopoi import SCHWIERIGKEIT, TECHNIK, _zeitpunkt
from loipen.adapters.gemeindeseiten import Bericht, GemeindeseitenAdapter, Zeile, _laenge, _technik, _text
from loipen.adapters.normalisierung import parse_datum
from loipen.models import Technik

_KM_KLAMMER = re.compile(r"\((?:[^()]*?\s)?((?:ca\.?\s*)?\d+(?:,\d+)?\s*km)\)", re.I)
_TAG = r"\d{1,2}\.\d{1,2}\.(?:\d{4}|\d{2})"  # die Vereine tippen das Jahr auch zweistellig


def _km(text: str) -> float | None:
    return _laenge(re.sub(r"^ca\.?\s*", "", text.strip(), flags=re.I))


def _bildname(td) -> str | None:
    bild = td.xpath(".//img/@src").get()
    return bild.rsplit("/", 1)[-1].rsplit(".", 1)[0] if bild else None


# --- P95: Ostallgaeu -----------------------------------------------------------------------------------------------------

# Legende Kaufbeuren: gute Loipenverhaeltnisse, Langlaufen bedingt moeglich, keine Loipe. Stoettwang hat keine Legende, am
# 25.12.2026 stand nur "Loipe-gesperrt" da; jedes andere Bild wird gemeldet und bleibt unbekannt.
_LOIPENBILD = {"g": "geöffnet", "o": "eingeschränkt", "r": "geschlossen", "loipe-gesperrt": "geschlossen"}


def _loipenbild(td) -> str | None:
    name = _bildname(td)
    return _LOIPENBILD.get(name.lower(), name) if name else None


def lese_tablepress(sel: Selector, url: str) -> Bericht:
    """skiclub-kaufbeuren.de und sv-stoettwang.de: Tabelle Strecke / diagonal / skating / Kommentar mit einem Bild je Technik.
    Kaufbeuren nennt "Letzte Aktualisierung: 21.02.2026 - 16:00 Uhr", Stoettwang keinen Stand."""
    b = Bericht()
    m = re.search(rf"Letzte Aktualisierung:\s*({_TAG}(?:\s*-\s*\d{{1,2}}:\d{{2}})?)", _text(sel))
    b.stand = parse_datum(m.group(1).replace("-", " ")) if m else None
    for tr in sel.xpath("//table[contains(@class,'tablepress')][contains(.,'diagonal')]/tbody/tr"):
        td = tr.xpath("./td")
        if len(td) < 4:
            continue  # Zwischenueberschrift
        text = _text(td[0])
        km = _KM_KLAMMER.search(text)
        name = _KM_KLAMMER.sub(" ", text)
        name = re.sub(r"\([^)]*Flutlicht[^)]*\)|, gespurt nur zum .*", " ", name)
        name = re.sub(r"\bKf\s?(\d)\s*$", r"(Kf\1)", name.strip())
        name = re.sub(r"^Rundkurs:?\s*", "", name)
        name = re.sub(r"^Übungsrunde \([^)]*\):", "Übungsrunde", name)
        name = re.sub(r"\s+", " ", name).strip()
        b.zeilen.append(Zeile(name, klassisch=_loipenbild(td[1]), skating=_loipenbild(td[2]), laenge_km=_km(km.group(1)) if km else None,
                              nachtloipe=True if "Flutlicht" in text else None, zusatz=_text(td[3])))
    return b


_ESCHENLOH = {"apply": "gespurt", "warning": "eingeschränkt", "erase": "nicht gespurt"}  # Legende: Warning = nicht gespurt, aber befahrbar


def lese_eschenloh(sel: Selector, url: str) -> Bericht:
    """langlauf-oberguenzburg.de: Kasten "Loipenzustand" mit "Stand: 19.01.2026 18.00 Uhr" und einer Zeile je Runde und Technik.
    Die ersten Zeilen der Tabelle sind die Legende; Loipen haben den Namen fett. Die beiden Techniken einer Runde werden eine Loipe."""
    b = Bericht()
    kasten = sel.xpath("//*[@id='loipenzustand-kopie']")
    stand = re.search(rf"Stand:\s*({_TAG})(?:\s+(\d{{1,2}})[.:](\d{{2}}))?", _text(kasten))
    uhr = f" {stand.group(2)}:{stand.group(3)}" if stand and stand.group(2) else ""
    b.stand = parse_datum(stand.group(1) + uhr) if stand else None
    runden: dict[str, Zeile] = {}
    for tr in kasten.xpath(".//table//tr[td/strong]"):
        td = tr.xpath("./td")
        m = re.match(r"(.+?)\s+(Skating|Diagonal)$", _text(td[0]))
        if not m or len(td) < 2:
            continue
        name = m.group(1).replace("Flutlicht Runde", "Flutlichtrunde")
        bild = _bildname(td[1])
        zustand = _ESCHENLOH.get(bild.rsplit("_", 1)[-1].lower(), bild) if bild else None
        z = runden.setdefault(name, Zeile(name, nachtloipe=True if name.startswith("Flutlicht") else None))
        setattr(z, "skating" if m.group(2) == "Skating" else "klassisch", zustand)
    b.zeilen = list(runden.values())
    return b


def lese_eggenthal(sel: Selector, url: str) -> Bericht:
    """sv-eggenthal.de bindet eine veroeffentlichte Google-Tabelle ein ("Status der Skiloipen im Gemeindegebiet Eggenthal"). Bis zu
    zwei Runden stehen nebeneinander: eine Zeile mit den Namen "(Eg2)", darunter je Runde Status, Laenge, Schwierigkeit, Art."""
    b = Bericht()
    runden: list[tuple[int, Zeile]] = []  # (Spalte des Namens, Runde)
    for tr in sel.xpath("//table//tr"):
        zellen: list[tuple[int, str]] = []
        spalte = 0
        for td in tr.xpath("./td"):
            if text := _text(td):
                zellen.append((spalte, text))
            spalte += int(td.attrib.get("colspan", 1))
        if not zellen:
            continue
        if zellen[0][1].startswith("Letzte Aktualisierung") and len(zellen) > 1:
            b.stand = parse_datum(zellen[1][1])
        elif all(re.search(r"\(Eg\s?\d+\)$", t) for _, t in zellen):
            runden = [(i, Zeile(t, url="https://sv-eggenthal.de/ski/loipen")) for i, t in zellen]
            b.zeilen += [z for _, z in runden]
        for nr, (ab, z) in enumerate(runden):
            bis = runden[nr + 1][0] if nr + 1 < len(runden) else spalte
            eigene = [t for i, t in zellen if ab <= i < bis]
            if len(eigene) != 2:  # Wert fehlt
                continue
            feld, inhalt = eigene
            if feld.startswith("Status"):
                z.zustand = inhalt
            elif feld.startswith("Länge"):
                z.laenge_km = _km(inhalt)
            elif feld.startswith("Schwierigkeit"):
                z.schwierigkeit = inhalt
            elif feld.startswith("Art"):
                z.technik = _technik(inhalt.replace("Diagonal", "Klassisch "))
    return b


def lese_nesselwang(sel: Selector, url: str) -> Bericht:
    """nesselwang.de, Alpspitzbahn: Abschnitt "Langlaufloipen" mit h4 je Runde und div.abtele-status; kein Stand."""
    b = Bericht()
    for h4 in sel.xpath("//div[contains(@class,'abtele-langlaufloipen')]//h4"):
        status = h4.xpath("./following-sibling::div[contains(@class,'abtele-status')][1]/p")
        zusatz = " ".join(t for t in (_text(p) for p in status[1:]) if t)
        b.zeilen.append(Zeile(_text(h4), zustand=_text(status[0]) if status else "", zusatz=zusatz))
    return b


# --- P96: Oberallgaeu ----------------------------------------------------------------------------------------------------


SPUR_GILT = timedelta(days=7)  # wie BELEG_STAND_TAGE in ablauf.py


def lese_wildpoldsried(sel: Selector, url: str) -> Bericht:
    """ssv-wildpoldsried.de: Tabelle mit "Klassisch gespurt am" und "Skating praepariert am". Steht dort ein Datum, ist es der Tag
    der letzten Spur und damit der Stand der Loipe. Eine leere Zelle sagt nichts ueber den Zustand."""
    b = Bericht()
    for tr in sel.xpath("//table[not(.//table)][contains(normalize-space(.),'gespurt am')]//tr"):
        td = [_text(t) for t in tr.xpath("./td|./th")]
        if len(td) < 6 or td[0] == "Loipe":
            continue
        name = re.sub(r"^Loipe (?=Kempter Wald)", "", td[0])
        tage = [parse_datum(t) if re.fullmatch(_TAG, t) else None for t in td[4:6]]
        letzter = max(filter(None, tage), default=None)
        # die aeltere Spur darf sich den Stand der juengeren nicht leihen
        td[4:6] = ["" if tag and letzter - tag > SPUR_GILT else t for t, tag in zip(td[4:6], tage, strict=True)]
        # "-" = diese Technik gibt es hier nicht, leer = keine Angabe, ein anderer Text wird gemeldet
        kl, sk = (None if t == "-" else "-" if t == "" else "gespurt" if tag else t for t, tag in zip(td[4:6], tage, strict=True))
        b.zeilen.append(Zeile(name, klassisch=kl, skating=sk, stand=letzter, stand_ist_spurung=True,
                              laenge_km=_km(td[1] if "km" in td[1] else f"{td[1]} km"), schwierigkeit=_leichter(td[3]),
                              nachtloipe=True if name.startswith("Flutlicht") else None, zusatz=f"Länge {td[1]}; {td[2]}"))
    return b


def _leichter(text: str) -> str:
    """'mittel bis schwer' ist keine einzelne Stufe und bleibt leer."""
    return "" if " bis " in text else text


def lese_dietmannsried(sel: Selector, url: str) -> Bericht:
    """dietmannsried.de, Loipennetz: Tabelle mit Kreuz in "Klassisch gespurt", "Skating gespurt" oder "nicht gespurt", darunter je
    Loipe Laenge, Schwierigkeit und Koordinaten. "Letzte Aktualisierung" setzt ein Skript auf den heutigen Tag, das ist kein Stand."""
    b = Bericht()
    texte: dict[str, str] = {}
    for h3 in sel.xpath("//h3[starts-with(normalize-space(.),'Loipe Nr.')]"):
        m = re.match(r"Loipe Nr\. (\d+):", _text(h3))
        if m:
            texte[m.group(1)] = _text(h3.xpath("./ancestor::div[contains(@class,'frame')][1]"))
    for tr in sel.xpath("//table[contains(.,'nicht gespurt')]//tr[td]"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) < 5 or not td[0].isdigit():
            continue
        text = texte.get(td[0], "")
        lage = re.search(r"ein:\s*(4\d\.\d+),\s*(1\d\.\d+)", text)
        angaben = re.search(r"Länge:\s*([\d,]+ km),\s*(\w+)", text)
        kreuze = [t.strip(" -–").lower() for t in td[2:5]]
        gespurt = [bool(k) for k in kreuze[:2]]
        z = Zeile(td[1], key=f"loipe-{td[0]}", technik=Technik.BEIDES if re.search(r"Klassisch (?:und|auch) Skating", text) else None,
                  laenge_km=_km(angaben.group(1)) if angaben else None, schwierigkeit=angaben.group(2) if angaben else "",
                  lage=(float(lage.group(1)), float(lage.group(2))) if lage else None, zusatz=td[5] if len(td) > 5 else "")
        if fremd := next((t for t, k in zip(td[2:5], kreuze, strict=True) if k not in ("", "x")), None):
            z.zustand = fremd  # kein Kreuz: unbekannt und gemeldet
        elif any(gespurt) and not kreuze[2]:
            z.klassisch, z.skating = ("gespurt" if g else "-" for g in gespurt)
        else:  # Kreuz bei "gespurt" und "nicht gespurt" zugleich widerspricht sich und bleibt unbekannt
            z.zustand = "nicht gespurt" if kreuze[2] and not any(gespurt) else "-"
        b.zeilen.append(z)
    return b


def _flutlicht(poi: dict, st: dict) -> bool | None:
    """Uhrzeiten im Feld floodlightFrom; der Text "Kein Flutlichtbetrieb!" (Buehler Loipe) geht vor."""
    if "kein flutlicht" in json.dumps(poi.get("description") or {}, ensure_ascii=False).lower():
        return False
    return True if st.get("floodlightFrom") else None


_ORT_IM_TITEL = re.compile(r"\s+(?:-\s+(?:Immenstadt|Burgberg|Sonthofen)\b|in Kranzegg/|\(Rettenberg\)).*$")  # der Ort steht schon im Gebiet


def _json_im_html(seite: str) -> str:
    """Anfuehrungszeichen in Beschreibungen stehen als &quot; im HTML; ohne Rueckstrich zerbricht das JSON beim Lesen (Gunzesried)."""
    return re.sub(r"(?<!\\)&quot;", r"\\&quot;", seite)


def lese_eo_detail(sel: Selector, url: str) -> Bericht:
    """stadt-immenstadt.de und oy-mittelberg.de, Detailseite je Loipe: dasselbe eo-POI-Objekt wie in Pfronten (eopoi.py) steht
    schon im HTML (div.eopoi-dv-widget-initial-data). Der Schluessel der Schnittstelle in der Seite wird nicht benutzt.
    Stand ist bei "geschlossen" die letzte Spur oder, wenn neuer, die letzte Aenderung des Eintrags durch den Ort (updatedAt), damit
    die Regel fuer ein "geschlossen" vom letzten Winter greift (D19 AK 14). Sonst zaehlt nur die Spur: updatedAt aendert sich auch,
    wenn der Ort nur den Text bearbeitet, und belegt kein "offen"."""
    b = Bericht()
    for roh in sel.css("div.eopoi-dv-widget-initial-data::text").getall():
        try:
            poi = json.loads(roh)
        except ValueError:
            continue
        st = poi.get("state") if isinstance(poi, dict) else None
        if not isinstance(st, dict) or not st.get("trackType") or not poi.get("title"):
            continue
        geo = poi.get("geo") or {}
        stufe = SCHWIERIGKEIT.get("difficult" if st.get("difficulty") == "hard" else st.get("difficulty") or "")
        spur, geaendert = _zeitpunkt(st.get("lastDateGroomed")), _zeitpunkt(poi.get("updatedAt"))
        stand = max((t for t in (spur, geaendert) if t), default=None) if st.get("state") == "closed" else spur
        b.zeilen.append(Zeile(_ORT_IM_TITEL.sub("", poi["title"]).strip(), key=poi.get("slug"), zustand=st.get("state") or "-",
                              stand=stand, stand_ist_spurung=stand is not None and stand == spur,
                              technik=TECHNIK.get(st["trackType"].lower(), Technik.UNBEKANNT), schwierigkeit=stufe.value if stufe else "",
                              laenge_km=round(st["length"] / 1000, 1) if st.get("length") else None,
                              nachtloipe=_flutlicht(poi, st),
                              lage=(round(float(geo["lat"]), 5), round(float(geo["lng"]), 5)) if geo.get("lat") and geo.get("lng") else None))
    return b


# --- P97: Westallgaeu ----------------------------------------------------------------------------------------------------

_UNKLAR = "Angabe nicht eindeutig"  # kein Zustandswort: bleibt unbekannt und wird gemeldet
_KEINE = re.compile(r"keine loipen (?:gespurt|präpariert|geöffnet)\.?"
                    r"|alle loipen (?:sind )?(?:aktuell |derzeit |noch )*nicht (?:mehr )?(?:gespurt|präpariert|geöffnet|befahrbar)\.?"
                    r"|alle loipen (?:sind )?(?:aktuell |derzeit |noch )*(?:geschlossen|gesperrt)\.?", re.I)
_ALLE_OFFEN = re.compile(r"alle loipen (?:sind )?(?:aktuell |derzeit |frisch )*(?:gespurt|präpariert|geöffnet|befahrbar)\.?", re.I)


def _seitenzustand(text: str) -> str | None:
    """Der Satz ueber alle Loipen der Seite. Weicht er von den bekannten Saetzen ab ("alle ... ausser ..."), bleibt der Zustand
    unbekannt und der Lauf meldet das."""
    if _KEINE.fullmatch(text):
        return "nicht gespurt"
    if _ALLE_OFFEN.fullmatch(text):
        return "gespurt"
    return _UNKLAR if re.match(r"(?:alle|keine) loipen\b", text, re.I) else None


_ZUSTANDSWORT = re.compile(r"gespurt|befahrbar|gesperrt|geschlossen|geöffnet|präpariert", re.I)
_NEBENSACHE = re.compile(r"parkpl|kiosk|gasth|gastst|hütte|lift|toilette|strasse|straße|bad\b", re.I)


def _technik_der_zeile(text: str) -> Technik:
    return _technik(re.sub("diagonal", "klassisch", text, flags=re.I))


def _eigener_zustand(absaetze: list[str]) -> str | None:
    """Der Zustand, den die Seite zu genau dieser Loipe nennt: in der Zeile mit Technik und Laenge oder in einem Satz ueber die
    Loipe. Saetze ueber Kiosk oder Parkplatz zaehlen nicht. Alles andere mit einem Zustandswort bleibt unbekannt, damit kein
    "gesperrt" hinter dem Satz fuer alle Loipen verschwindet."""
    if _UNKLAR in absaetze:
        return _UNKLAR
    for text in absaetze:
        if not _ZUSTANDSWORT.search(text):
            continue
        technik = _technik_der_zeile(text)
        if technik == Technik.UNBEKANNT:
            if re.search(r"loipe|spur\b", text, re.I) or _ZUSTANDSWORT.fullmatch(re.sub(r"^nicht |[.!]$", "", text, flags=re.I)):
                return text.rstrip(".! ")
            if _NEBENSACHE.search(text):
                continue
            return _UNKLAR
        # nur eine Technik im Zustandsteil genannt: nicht auf die ganze Loipe uebertragen
        zustandsteil = re.split(r"\d\s*km", text)[-1] if re.search(r"\d\s*km", text) else text.rsplit(",", 1)[-1]
        if len(_ZUSTANDSWORT.findall(text)) > 1 or _technik_der_zeile(zustandsteil) not in (Technik.UNBEKANNT, technik):
            return _UNKLAR
        rest = re.sub(r"\d+(?:,\d+)?\s*km|\b(?:klassisch|diagonal|skating|und)\b|[,/]", " ", text, flags=re.I)
        return re.sub(r"\s+", " ", rest).strip(" .")
    return None


def lese_westallgaeu(sel: Selector, url: str) -> Bericht:
    """westallgaeu.de/loipen-in-<ort>: je Loipe ein Absatz mit fettem Namen, darunter Technik, Laenge und manchmal der Zustand
    ("klassisch und skating, 3,3 km, nicht gespurt"). Lindenberg und Gruenenbach nennen oben einen Satz fuer alle Loipen und den
    Stand; Stiefenhofen nennt keinen Zustand. Winterwanderwege bleiben aussen vor."""
    b = Bericht()
    alle = None
    aktuell: Zeile | None = None
    texte: list[tuple[Zeile, list[str]]] = []
    for el in sel.xpath("//h1[starts-with(normalize-space(.),'Loipen')]/following::*[self::p or self::ul]"
                        "[not(ancestor::footer or ancestor::nav or ancestor::ul)]"):
        text = _text(el)
        fett = _text(el.xpath(".//strong[1]")) if el.root.tag == "p" else ""
        if not text:
            continue
        if m := re.match(rf"Stand:?\s*({_TAG})", text):
            b.stand = b.stand or parse_datum(m.group(1))
        elif aktuell is None and not texte and (satz := _seitenzustand(text)):
            alle = _UNKLAR if alle and alle != satz else satz  # zwei verschiedene Saetze
        elif fett and "wanderweg" in text.lower():
            aktuell = None
        elif fett == text and _ZUSTANDSWORT.search(text):  # fetter Hinweis, keine Loipe
            if texte:
                texte[-1][1].insert(0, _UNKLAR)  # nennt vielleicht eine andere Loipe
            else:
                alle = _UNKLAR
        elif fett and re.search(r"(?:loipe|runde)\b", text, re.I) and re.search(r"loipe|runde", fett, re.I) and ("Karte" in text or ":" in text):
            name = re.sub(r"\s*\((?:Karte|zur [^)]*|Verbindungsloipe[^)]*|kleine Erweiterung[^)]*)\)", "", text)
            aktuell = Zeile(name.rstrip(": ").strip())
            texte.append((aktuell, []))
        elif aktuell is not None:
            texte[-1][1].append(text)
        elif not texte and _ZUSTANDSWORT.search(text):  # Ausnahme vor der ersten Loipe
            alle = _UNKLAR
    for z, teile in texte:
        text = " ".join(teile)
        km = re.search(r"\d+(?:,\d+)?\s*km", text)
        z.laenge_km = _km(km.group(0)) if km else None
        z.technik = _technik(text[:km.start()] if km else text)
        z.zustand = _eigener_zustand(teile) or alle or "-"
        b.zeilen.append(z)
    return b


ALLGAEU_SEITEN = {
    "kaufbeuren": GemeindeseitenAdapter(lese_tablepress, stand_pflicht=True), "stoettwang": GemeindeseitenAdapter(lese_tablepress),
    "oberguenzburg": GemeindeseitenAdapter(lese_eschenloh, stand_pflicht=True), "eggenthal": GemeindeseitenAdapter(lese_eggenthal, stand_pflicht=True),
    "nesselwang": GemeindeseitenAdapter(lese_nesselwang), "wildpoldsried": GemeindeseitenAdapter(lese_wildpoldsried),
    "dietmannsried": GemeindeseitenAdapter(lese_dietmannsried), "eo_detail": GemeindeseitenAdapter(lese_eo_detail, vorab=_json_im_html),
    "westallgaeu": GemeindeseitenAdapter(lese_westallgaeu),
}
