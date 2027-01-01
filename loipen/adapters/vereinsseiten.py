"""Vereins- und Gemeindeseiten ausserhalb des Allgaeus mit Loipenbericht (P110 Schweiz, P107 Oesterreich, P108 Bayern und Sachsen, 31.12.2026).

Leseregeln wie in gemeindeseiten.py, eine Funktion lese_* je Seitenaufbau. Schnappschuesse vom 31.12.2026 liegen unter
tests/fixtures/<quelle>/2026-12-31 (gekuerzt, ohne Kontaktdaten), der Befund je Seite steht an der Leseregel. An diesem Tag lag fast
nirgends Schnee: wie die Seiten "offen" schreiben, ist nur bei wenigen belegt. Ein unbekanntes Wort bleibt deshalb unbekannt und wird gemeldet.

Seiten mit einem Satz fuer das ganze Netz laufen ueber den NetzAdapter. Heisst die Loipe dort wie ein Netz aus OpenStreetMap (P85) und liegt
im selben Gebiet, legt die Dublettenregel (D15) beide zusammen: Zustand vom Betreiber, Strecke von OpenStreetMap.
"""

import re
from datetime import datetime, timedelta

from parsel import Selector

from loipen.adapters.gemeindeseiten import _MONATE, Bericht, GemeindeseitenAdapter, Zeile, _datum_wort, _laenge, _text, deute_zustand
from loipen.adapters.normalisierung import BERLIN, parse_datum
from loipen.adapters.sueddeutschland import _TAG, _UNKLAR, NetzAdapter, _heute, _zeitpunkt
from loipen.models import Status, Technik


def _zeilen(html: str) -> list[str]:
    """Sichtbarer Text, je Absatz, Tabellenzelle und <br> eine Zeile."""
    text = re.sub(r"</(?:p|div|td|tr|li|h\d)>|<br\s*/?>", "\n", re.sub(r"\s+", " ", html))
    return [z for t in text.split("\n") if (z := _text(Selector(f"<p>{t}</p>")).replace("\u200b", "").strip())]


def _wort_stand(text: str) -> datetime | None:
    """"Aktualisiert am 10. Dezember 2026, 18:10 Uhr" -> Zeitpunkt; ohne Uhrzeit nur der Tag."""
    tag = _datum_wort(text)
    uhr = re.search(r"\d{4},\s*(\d{1,2}):(\d{2})", text)
    return tag.replace(hour=int(uhr.group(1)), minute=int(uhr.group(2))) if tag and uhr else tag


def _einer(zeile: Zeile | None, stand: datetime | None = None) -> Bericht:
    return Bericht([zeile] if zeile else [], stand=stand)


def _wort(text: str) -> str:
    """Ein einzelnes Zustandswort ausserhalb der eigenen Liste der Seite ("offen"): das Wort, falls bekannt, sonst unklar."""
    status, bekannt = deute_zustand(text)
    return text if bekannt and status != Status.UNBEKANNT else _UNKLAR


# --- P110: Schweiz ---------------------------------------------------------------------------------------------------------


def lese_gibswil(sel: Selector, url: str) -> Bericht:
    """panoramaloipe.ch, Kasten "Loipeninfo": je Loipe ein Symbol mit title "Geschlossen" und "Name (0 km)", darunter der Bericht
    "30.12.2026: 08:30 Uhr, ...". Die Kilometer sind die offenen, nicht die Laenge."""
    kasten = sel.xpath("//div[contains(@class,'card-body')][h2[normalize-space(.)='Loipeninfo']]")
    b = Bericht(stand=_zeitpunkt(_text(kasten.xpath("./div[contains(@class,'card-text')][not(.//i)]")[:1])))
    for span in kasten.xpath(".//span[i[@title]]"):
        m = re.match(r"(.+?)\s*\(([\d.,]+) km\)$", _text(span))
        if m:
            b.zeilen.append(Zeile(m.group(1), zustand=span.xpath("./i/@title").get(), zusatz=f"{m.group(2)} km offen"))
    return b


def lese_heiden(sel: Selector, url: str) -> Bericht:
    """loipen-heiden-bodensee.ch, Loipenbericht: fett der Name des Netzes, darunter je Spur "skating 3.35 km" und in der naechsten Zeile
    der Zustand. Klassisch und Skating derselben Runde werden eine Loipe. "Aktualisiert am 31.12.2026, 07:00 Uhr"."""
    kasten = sel.xpath("//div[contains(@class,'widget_execphp')][contains(.,'Loipenbericht')]")
    zeilen = _zeilen(kasten.get() or "")
    stand = next((_zeitpunkt(z) for z in zeilen if z.startswith("Aktualisiert")), None)
    runden: dict[str, Zeile] = {}
    netz = ""
    for i, z in enumerate(zeilen):
        m = re.match(r"(?:–\s*)?(.*?)\s*(\d+(?:[.,]\d+)?) km(?:,\s*(klassisch|skating))?(?:\s*\(.*\))?$", z, re.I)
        if not m:
            if re.search(r"Bissau|Langenegg", z):
                netz = "Bissau" if "Bissau" in z else "Langenegg – Bensol"
            continue
        technik = (m.group(3) or m.group(1)).lower()
        art = "" if m.group(1).lower() in ("klassisch", "skating") else m.group(1)
        rest = [t for t in zeilen[i + 1:i + 3] if not re.search(r"beleuchtet", t)]
        r = runden.setdefault(f"{netz} {art}".strip(), Zeile(f"{netz} {art}".strip(), laenge_km=_laenge(m.group(2).replace(".", ",") + " km"),
                                                            nachtloipe=True if "nachtloipe" in art.lower() else None))
        zustand = rest[0] if rest else ""
        if technik in ("klassisch", "skating"):
            setattr(r, technik, zustand)
        else:
            r.zustand = zustand
    return Bericht(list(runden.values()), stand=stand)


def lese_urnerboden(sel: Selector, url: str) -> Bericht:
    """urnerboden.ch, Tabelle auf der Startseite: "Gulispur (Langlauf)" mit "4 km Argseeli Gut / 3 Km Mättenwang fahrbar gut / 3 Km Unterport
    fahrbar schlecht", "Nachgeführt am 31.12.2026". Drei Abschnitte einer Spur: offen nur, wenn alle gut sind."""
    zelle = sel.xpath("//tr[td[1][contains(.,'Gulispur')]]/td[2]")
    teile = _zeilen(zelle.get() or "")
    if not teile:
        return Bericht()
    stufen = set()
    for t in teile:
        wort = re.sub(r"^\d+(?:[.,]\d+)?\s*km\s+\S+\s+", "", t, flags=re.I).lower()
        stufen.add({"gut": "gespurt", "sehr gut": "gespurt", "fahrbar gut": "gespurt", "fahrbar": "eingeschränkt", "fahrbar schlecht": "eingeschränkt",
                    "schlecht": "eingeschränkt"}.get(wort) or _wort(wort))
    arten = {deute_zustand(s)[0] for s in stufen}
    zustand = _UNKLAR if _UNKLAR in stufen else sorted(stufen)[0] if len(arten) == 1 else "eingeschränkt"
    stand = _zeitpunkt(_text(sel.xpath("//p[starts-with(normalize-space(.),'Nachgeführt am')]")[:1]))
    return _einer(Zeile("Gulispur", zustand=zustand, zusatz="; ".join(teile)), stand)


def lese_vaettis(sel: Selector, url: str) -> Bericht:
    """sc-vaettis.ch, Startseite: Tabelle "Kunkels: | geschlossen", "Nachtloipe: | geschlossen", "Aktualisiert: 19. Dezember 2026"."""
    b = Bericht(stand=_wort_stand(_text(sel.xpath("//p[starts-with(normalize-space(.),'Aktualisiert')]")[:1])))
    for tr in sel.xpath("//table[contains(.,'Kunkels')]//tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) == 2 and td[0].endswith(":"):
            name = td[0].rstrip(": ")
            b.zeilen.append(Zeile(name, zustand=td[1], nachtloipe=True if name == "Nachtloipe" else None))
    return b


def lese_menzingen(sel: Selector, url: str) -> Bericht:
    """skiklubmenzingen.ch/loipenbericht: der erste Absatz ist der Zustand ("geschlossen"). Der Verein schreibt jede Aenderung, ein Datum
    steht nicht im Bericht."""
    p = sel.xpath("(//div[contains(@class,'entry-content')])[1]/p[1]")
    return _einer(Zeile("", zustand=_text(p)) if p else None)


def lese_alpthal(sel: Selector, url: str) -> Bericht:
    """langlauf-alpthal.ch, Startseite: Brief "Donnerstag, 24.12.2026 6Uhr", darin der Satz "Unsere Loipe ist geschlossen."
    oder, am 01.01.2027, nur "Zum Langlaufen reicht es noch nicht." (geschlossen)."""
    for block in sel.xpath("//div[contains(@class,'j-text')][contains(.,'Loipe')]"):
        zeilen = _zeilen(block.get())
        satz = next((z for z in zeilen if re.match(r"(?:Unsere|Die) Loipen? (?:ist|sind)\b", z)), None)
        stand = next((d for z in zeilen[:3] if (d := _zeitpunkt(z) or _wort_stand(z))), None)
        if satz is None and any(re.match(r"Zum Langlaufen reicht es (?:leider )?(?:noch )?nicht[.!]?$", z) for z in zeilen):
            satz = "geschlossen"
        if satz and stand:
            return _einer(Zeile("Loipe Alpthal", zustand=satz.rstrip(". !")), stand)
    return Bericht()


def lese_sigriswil(sel: Selector, url: str) -> Bericht:
    """ski-schwanden-sigriswil.ch, Startseite: Karten mit h3 "Langlauf Justistal" und div.dot-text "geschlossen"; kein Stand."""
    return Bericht([Zeile(_text(k.xpath("./h3")).replace("Langlauf", "Loipe"), zustand=_text(k.css(".dot-text")[:1]))
                    for k in sel.xpath("//div[contains(@class,'card-text')][h3[starts-with(normalize-space(.),'Langlauf')]]")])


def lese_loipe_titel(sel: Selector, url: str) -> Bericht:
    """rossbergoberwil.ch und skiriege-wasen.ch: Ueberschrift h3 "Loipe geschlossen"; kein Stand."""
    h3 = sel.xpath("//h3[starts-with(normalize-space(.),'Loipe ')]")
    return _einer(Zeile("", zustand=re.sub(r"^Loipe (?:ist )?", "", _text(h3[0]))) if h3 else None)


def lese_safiental(sel: Selector, url: str) -> Bericht:
    """safiental.ch, Langlauf: farbiger Kasten "Status: geöffnet"; kein Stand."""
    m = next((m for k in sel.css("div.highlightBox") if (m := re.match(r"Status:\s*(.+)$", _text(k)))), None)
    return _einer(Zeile("", zustand=m.group(1)) if m else None)


def lese_saentisloipe(sel: Selector, url: str) -> Bericht:
    """saentisloipe.ch, Startseite: Felder je Technik ("- / 8 km", "geschlossen"), "Letzte Präparation 26.11.2026 / 20:00" und drei
    Abschnitte. Die letzte Praeparation ist der Tag der Spur; ein "geschlossen" ist juenger, deshalb hat es dann keinen Stand."""
    def feld(name: str) -> str:
        return _text(sel.css(f".ptb_loipenbericht_{name}")[:1])
    if not sel.css(".ptb_loipenbericht_skating_zustand_dropdown"):
        return Bericht()
    kl, sk = feld("klassisch_zustand_dropdown"), feld("skating_zustand_dropdown")
    zu = all(deute_zustand(z)[0] == Status.GESCHLOSSEN for z in (kl, sk))
    spur = _zeitpunkt(" ".join(_text(t) for t in sel.css(".ptb_loipenbericht_letzte_praeparation_datum_datepicker")))
    teile = [f"{_text(h.xpath('.//h5'))} {_text(h.xpath('./following-sibling::div[1]'))}" for h in sel.xpath("//div[h5/a[contains(@href,'loipenniveau')]]")]
    z = Zeile("Säntisloipe", klassisch=kl, skating=sk, laenge_km=8.0, stand=None if zu else spur, stand_ist_spurung=not zu and spur is not None,
              zusatz="; ".join(teile + ([f"letzte Präparation {spur:%d.%m.%Y}"] if spur else [])))
    return _einer(z)


def lese_speicher(sel: Selector, url: str) -> Bericht:
    """loipe-speicher.ch (Wix), Startseite: "Letzte Aktualisierung: 12.12.2026", dann "Skating" und "Klassisch", jeweils mit dem Zustand
    in der naechsten Zeile und einem Gruss darunter."""
    zeilen = [z for t in sel.css("div.wixui-rich-text") for z in _zeilen(t.get())]
    stand = next((_zeitpunkt(z) for z in zeilen if z.startswith("Letzte Aktualisierung")), None)
    if "Loipenzustand" not in zeilen or stand is None:
        return Bericht()
    werte = {z.lower(): zeilen[i + 1] for i, z in enumerate(zeilen[:-1]) if z in ("Skating", "Klassisch") and i > zeilen.index("Loipenzustand")}
    return _einer(Zeile("Loipe Speicher", klassisch=werte.get("klassisch", _UNKLAR), skating=werte.get("skating", _UNKLAR), laenge_km=3.0) if werte else None, stand)


def _tag_ohne_jahr(text: str) -> datetime | None:
    """"Donnerstag, 19. November" -> der letzte 19. November, der schon vorbei ist (morgen gilt noch als heute: Zeitzone)."""
    if re.search(r"\b20\d\d\b", text):
        return _datum_wort(text)
    m = re.search(r"(\d{1,2})\.\s*([A-Za-zä]+)", text)
    if not m or m.group(2).lower() not in _MONATE:
        return None
    for jahr in (_heute().year, _heute().year - 1):
        try:
            tag = datetime(jahr, _MONATE.index(m.group(2).lower()) + 1, int(m.group(1)), tzinfo=BERLIN)
        except ValueError:
            continue
        if tag <= _heute() + timedelta(days=1):
            return tag
    return None


def lese_schauenberg(sel: Selector, url: str) -> Bericht:
    """loipen-schauenberg.ch, Loipenbericht: "Stand: Donnerstag, 19. November" ohne Jahr, Tabelle "Waldloipe (7 km) | geschlossen"."""
    b = Bericht(stand=_tag_ohne_jahr(_text(sel.xpath("//p[@data-stand]")[:1])))
    for tr in sel.xpath("//tr[td[@data-loipe]]"):
        name, zustand = (_text(t) for t in tr.xpath("./td")[:2])
        m = re.match(r"(.+?)\s*\((\d+(?:,\d+)?) km\)", name)
        if m:
            nacht = m.group(1) == "Nachtloipe"
            b.zeilen.append(Zeile(m.group(1), zustand=zustand, laenge_km=_laenge(f"{m.group(2)} km"), nachtloipe=True if nacht else None,
                                  technik=Technik.SKATING if m.group(1).startswith("Skating") else Technik.BEIDES))
    return b


def lese_rickenbach(sel: Selector, url: str) -> Bericht:
    """langlauf-team.ch, Loipenstatus: je Technik und Stufe eine Zelle mit "3,6 km" und dem Text "Klassisch leicht: Die Loipe ist geschlossen",
    "Stand: 10.12.2026, 11:03". Klassisch und Skating derselben Stufe sind gleich lang und werden eine Loipe."""
    b = Bericht(stand=_zeitpunkt(_text(sel.css(".checkit-loipe__updated")[:1])))
    runden: dict[str, Zeile] = {}
    for zelle in sel.css(".checkit-loipe__cell"):
        m = re.match(r"(Klassisch|Skating) (leicht|mittel|schwer): (.+)$", _text(zelle.css(".checkit-loipe__sr")[:1]))
        if m:
            z = runden.setdefault(m.group(2), Zeile(f"Loipe Rickenbach {m.group(2)}", schwierigkeit=m.group(2),
                                                    laenge_km=_laenge(_text(zelle.css(".checkit-loipe__km")[:1]))))
            setattr(z, m.group(1).lower(), re.sub(r"^Die Loipe ist ", "", m.group(3)))
    b.zeilen = list(runden.values())
    return b


def lese_roemerswil(sel: Selector, url: str) -> Bericht:
    """igsr.ch (Wix), Startseite: Kasten "LOIPE", darunter "GESCHLOSSEN" und "zu wenig Schnee"; kein Stand."""
    texte = [_text(t) for t in sel.css("div.wixui-rich-text")]
    i = texte.index("LOIPE") if "LOIPE" in texte else -1
    return _einer(Zeile("Panoramaloipe Herlisberg-Römerswil", zustand=texte[i + 1]) if 0 <= i < len(texte) - 1 else None)


def lese_wiliberg(sel: Selector, url: str) -> Bericht:
    """loipe-kalthof-wiliberg.ch, Startseite: Kasten "Status Loipe" mit dem Zustand. Das Datum darueber (cms_atd_currentDate) ist immer der
    heutige Tag, kein Stand."""
    kasten = sel.xpath("//div[contains(@class,'cms_atd_box')][contains(.,'Status Loipe')]")
    return _einer(Zeile("Loipe Kalthof-Wiliberg", zustand=_text(kasten.css(".cms_atd_status")[:1])) if kasten else None)


def lese_vorderpraettigau(sel: Selector, url: str) -> Bericht:
    """loipe-vp.ch, Loipenticker: "Aktualisiert am 10. Dezember 2026, 18:10 Uhr" und Ueberschrift "Aktueller Loipenzustand: Geschlossen"."""
    m = next((m for h in sel.xpath("//h2") if (m := re.match(r"Aktueller Loipenzustand:\s*(.+)$", _text(h)))), None)
    stand = _wort_stand(_text(sel.xpath("//div[contains(@class,'j-text')][starts-with(normalize-space(.),'Aktualisiert am')]")[:1]))
    return _einer(Zeile("Loipe Vorderprättigau (Schiers – Grüsch)", zustand=m.group(1), laenge_km=7.2, technik=Technik.BEIDES) if m else None, stand)


def lese_schwedentritt(sel: Selector, url: str) -> Bericht:
    """schwedentritt.ch, Loipenzustand: Tabelle mit einer Runde je Laenge ("12 km", "Gross 5 km") und je Technik einer Zeile. Darueber die
    Nachricht mit ihrem Tag als Ueberschrift ("31.12.2026"); sie ist der Stand."""
    tag = next((t for h in sel.xpath("//h2") if re.fullmatch(_TAG, t := _text(h))), None)
    b = Bericht(stand=parse_datum(tag) if tag else None)
    zeile = None
    for tr in sel.xpath("//div[h2[normalize-space(.)='Loipenzustand']]//tr"):
        td = [_text(t) for t in tr.xpath("./td")]
        if len(td) == 3:
            m = re.match(r"(Gross )?(\d+(?:[.,]\d+)?) km$", td[0])
            zeile = Zeile(f"Schwedentritt {td[0].replace('.', ',')}", laenge_km=_laenge(f"{m.group(2).replace('.', ',')} km")) if m else None
            b.zeilen += [zeile] if zeile else []
        if zeile and len(td) >= 2 and td[-2] in ("Klassisch", "Skating"):
            setattr(zeile, td[-2].lower(), td[-1])
    return b


# --- P107: Oesterreich -----------------------------------------------------------------------------------------------------


def lese_gutenbrunn(sel: Selector, url: str) -> Bericht:
    """gutenbrunn.com, Schneebericht: je Loipe ein Bild ja.png (gespurt) oder nein.png und "Drei-Seen-Loipe (11 km)", "Aktualisiert am
    30.12.2026 um 11:00". Rodelbahn und Winterwanderwege stehen in eigenen Kaesten und zaehlen nicht."""
    b = Bericht(stand=_zeitpunkt(_text(sel.css(".schneedatum")[:1]).replace(" um ", " ")))
    for kasten in sel.xpath("//div[@class='loipencon' or @class='praepariertcon' or @class='verbindungcon']"):
        titel = _text(kasten.xpath(".//h3")[:1])
        if not re.match(r"Gespurte|Präpariert:", titel):
            continue
        for reihe in kasten.css(".schneegespurt"):
            bild = re.search(r"/(ja|nein)\.png", reihe.css("img::attr(src)").get() or "")
            m = re.match(r"(.+?)(?:\s*\((\d+(?:,\d+)?) km\))?$", _text(reihe.css("p.loipe")[:1]))
            if not m:
                continue
            name = f"Verbindungsloipe {m.group(1)}" if "Verbindung" in titel else m.group(1)
            hinweis = _text(reihe.xpath("./following-sibling::div[contains(@class,'schneebericht')][1]"))
            b.zeilen.append(Zeile(name, zustand={"ja": "gespurt", "nein": "nicht gespurt"}[bild.group(1)] if bild else _UNKLAR,
                                  laenge_km=_laenge(f"{m.group(2)} km") if m.group(2) else None,
                                  technik=Technik.SKATING if "skating" in name.lower() else None, zusatz=hinweis))
    return b


def _freigabe(eigen: str, auf_dem_see: bool, kopf: str) -> str:
    """Eigene Angabe der Karte: "nicht freigegeben (Stand ...)" -> geschlossen, "freigegeben (Stand ...)" -> geoeffnet, anderes ist unklar.
    Ohne eigene Angabe gilt die Zeile fuer beide Loipen; auf dem Eis aber nie ein "offen", das niemand fuer den See gesagt hat."""
    if eigen:
        m = re.match(r"(?:derzeit |aktuell )?(nicht )?freigegeben\b\W*(?:Stand\W*[\d. ]+\W*)?$", eigen, re.I)
        return _UNKLAR if not m else "geschlossen" if m.group(1) else "geöffnet"
    return _UNKLAR if auf_dem_see and deute_zustand(kopf)[0] != Status.GESCHLOSSEN else kopf


def lese_falkert(sel: Selector, url: str) -> Bericht:
    """heidialm.at, Langlauf: unter der Ueberschrift "Höhenloipe & Falkertsee-Loipe" steht "- aktuell nicht gespurt -" fuer beide; die Karte der
    Falkertsee-Loipe nennt dazu "nicht freigegeben (Stand 30.12.2026)". Ihre Freigabe haengt am Eis, deshalb geht die eigene Angabe vor."""
    b = Bericht()
    kopf = next((m.group(1) for t in sel.css("div.text-area > p") if (m := re.match(r"-\s*(.+?)\s*-$", _text(t)))), "")
    for name in sel.xpath("//p[contains(@class,'headline-h3')][contains(.,'oipe')]"):
        karte = name.xpath("./parent::div")
        eigen = next((t for p in karte.xpath(".//p") if re.search(r"\bfreigegeben\b", t := _text(p), re.I)), "")
        tag = re.search(_TAG, eigen)
        km = re.search(r"Länge ca\. (\d+(?:,\d+)?) (km|Meter)", _text(karte))
        laenge = float(km.group(1).replace(",", ".")) / (1 if km.group(2) == "km" else 1000) if km else None
        technik = _text(karte.xpath("./p")[:1])
        b.zeilen.append(Zeile(_text(name), zustand=_freigabe(eigen, "see" in _text(name).lower(), re.sub(r"^aktuell ", "", kopf)), laenge_km=laenge,
                              stand=parse_datum(tag.group()) if tag else None,
                              technik=Technik.BEIDES if "Skating" in technik else Technik.KLASSISCH))
    return b


def lese_zoebern(sel: Selector, url: str) -> Bericht:
    """zoebern.at, Langlaufloipen: fett "Loipe Zöbern - 1,6 km DERZEIT NICHT IN BETRIEB:" (auch "DERZEICHT"), darunter Technik und Schwierigkeit.
    Kein Stand. Ohne den Zusatz verweist die Gemeinde auf bergfex; dann bleibt der Zustand unbekannt."""
    b = Bericht()
    for p in sel.xpath("//p[.//strong][contains(.,'Schwierigkeit')]"):
        text = _text(p)
        kopf = text.split("Schwierigkeit")[0]
        m = re.match(r"(.+?)(?:\s+[-–]\s*(?:(\d+(?:,\d+)?) km\b\s*)?(.*?))?\s*:\s*(Klassisch(?:\s*,\s*Skating)?|Skating)", kopf)
        if not m:
            continue
        art = re.match(r"\s*(leicht|mittel|schwer)", text.split("Schwierigkeit")[1])
        zu = re.fullmatch(r"derzei(?:t|cht) nicht in betrieb", m.group(3) or "", re.I)
        b.zeilen.append(Zeile(m.group(1), zustand="geschlossen" if zu else m.group(3) or "-", laenge_km=_laenge(f"{m.group(2)} km") if m.group(2) else None,
                              technik=Technik.BEIDES if "," in m.group(4) else Technik.KLASSISCH, schwierigkeit=art.group(1) if art else "",
                              nachtloipe=True if "Nachtloipe" in text else None))
    return b


# --- P108: Bayern und Sachsen ----------------------------------------------------------------------------------------------


def lese_baierbrunn(sel: Selector, url: str) -> Bericht:
    """altschuetzen-baierbrunn.de, Loipe: Kasten section.loipe-status.is-closed mit "Keine Loipe" und "Stand: 9. Dezember 2026"."""
    kasten = sel.css("section.loipe-status")
    if not kasten:
        return Bericht()
    titel = _text(kasten.css("h2")[:1])
    zu = "is-closed" in kasten[0].attrib.get("class", "").split()
    return _einer(Zeile("", zustand="geschlossen" if zu else titel, zusatz=titel), _wort_stand(_text(kasten.css("span.small")[:1])))


def lese_hohenfurch(sel: Selector, url: str) -> Bericht:
    """sc-hohenfurch.de, Skilift und Loipe: der Skiclub schreibt den Zustand in den Titel der Seite ("... Die Loipe ist zur Zeit leider nicht
    gespurt"); kein Stand."""
    m = re.search(r"Die Loipe ist ((?:(?!Die Loipe|Der Skilift).)+)$", _text(sel.xpath("//title")))
    return _einer(Zeile("", zustand=f"ist {re.sub(r'(?:zur Zeit|zurzeit|derzeit|leider|aktuell) ', '', m.group(1))}") if m else None)


def lese_peiting(sel: Selector, url: str) -> Bericht:
    """peiting.de, Langlauf: fetter Satz "Derzeit sind keine Loipen gespurt und befahrbar (20.02.2026)." fuer das ganze Netz. Nur dieser Satz
    und sein Gegenstueck "Derzeit sind alle Loipen ..." zaehlen, "die Loipen" ohne "alle" laesst Ausnahmen offen."""
    for p in sel.xpath("//p[contains(.,'Loipen')]"):
        m = re.fullmatch(rf"Derzeit sind (.+?) gespurt(?: und befahrbar)? \(({_TAG})\)\.?", _text(p))
        if m:
            zustand = {"keine Loipen": "nicht gespurt", "alle Loipen": "gespurt"}.get(m.group(1), _UNKLAR)
            return _einer(Zeile("", zustand=zustand), parse_datum(m.group(2)))
    return Bericht()


ALTENBERGER_ORTE = ("Zinnwald", "Rehefeld", "Geising", "Altenberg")


def lese_osterzgebirge(sel: Selector, url: str) -> Bericht:
    """osterzgebirge.net, Schneebericht: je Ort eine Karte mit "Loipe nicht gespurt" und dem Zeitpunkt der Meldung. Welche Loipe eines Ortes
    gespurt ist, steht dort nicht. Fuer die einzelnen Loipen von Altenberg gilt deshalb nur "in keinem der vier Orte gespurt"; es zaehlt die
    aelteste der vier Meldungen. Sonst bleibt der Zustand unbekannt."""
    orte, stand = {}, []
    for karte in sel.css("article.sb-karte"):
        ort = _text(karte.css(".sb-karte__ort")[:1])
        wert = next((_text(li) for li in karte.css("li.sb-status .sb-status__text") if _text(li).startswith("Loipe")), None)
        zeit = karte.css(".sb-karte__stand time::attr(datetime)").get()
        if ort in ALTENBERGER_ORTE and wert:
            orte[ort] = re.sub(r"^Loipe\s+", "", wert)
            stand += [datetime.fromisoformat(zeit)] if zeit else []
    if not orte:
        return Bericht()
    alle_da = set(orte) == set(ALTENBERGER_ORTE)
    zu = alle_da and all(deute_zustand(w)[0] == Status.GESCHLOSSEN for w in orte.values())
    return _einer(Zeile("", zustand="nicht gespurt" if zu else "-", zusatz="; ".join(f"{o}: {w}" for o, w in orte.items())),
                  min(stand) if len(stand) == len(orte) else None)


NICHT_JETZT = re.compile(r"\b(?:nichts?|kein\w*|wird|werden|ab|erst|sobald|wenn|falls|bis auf|morgen)\b", re.I)


def lese_gruenbach(sel: Selector, url: str) -> Bericht:
    """gruenbach.de, Loipenbericht Grünbach-Muldenberg: Absaetze "Datum: 17.12. 2026", "Loipenzustand: gut", "Loipe präpariert: Ganzjahresloipe
    gewalzt und gespurt, ... und teilweise 3 km Runde gespurt". Offen ist nur, was der Absatz "Loipe präpariert" als gespurt nennt; er steht
    im Rohtext. Der Zustand des Netzes ist deshalb hoechstens eingeschraenkt."""
    felder: dict[str, str] = {}
    name = ""
    for p in sel.xpath("//div[@id='centerContent']/p | //body/p"):
        text = _text(p)
        m = re.match(r"([A-ZÄÖÜa-zäöü][^:]{2,30}):\s*(.*)$", text)
        if m:
            name = m.group(1)
            felder[name] = m.group(2)
        elif text and name == "Loipe präpariert":
            felder[name] += f" {text}"
    if "Loipenzustand" not in felder:
        return Bericht()
    zustand, spur = felder["Loipenzustand"], felder.get("Loipe präpariert", "")
    if zustand and deute_zustand(zustand)[0] != Status.GESCHLOSSEN:
        gespurt = any(re.search(r"\bgespurt\b", teil) and not NICHT_JETZT.search(teil) for teil in spur.split(","))
        zustand = "eingeschränkt" if gespurt else _UNKLAR
    stand = _zeitpunkt(re.sub(r"\.\s+", ".", felder.get("Datum", "")))
    return _einer(Zeile("Loipen Grünbach-Muldenberg", zustand=zustand or "-", zusatz=f"Zustand {felder['Loipenzustand']}; präpariert {spur}"), stand)


VEREINSSEITEN = {
    # P110: Schweiz
    "gibswil": GemeindeseitenAdapter(lese_gibswil, stand_pflicht=True), "heiden": GemeindeseitenAdapter(lese_heiden, stand_pflicht=True),
    "urnerboden": GemeindeseitenAdapter(lese_urnerboden, stand_pflicht=True), "vaettis": GemeindeseitenAdapter(lese_vaettis, stand_pflicht=True),
    "menzingen": NetzAdapter(lese_menzingen), "alpthal": GemeindeseitenAdapter(lese_alpthal, stand_pflicht=True),
    "sigriswil": GemeindeseitenAdapter(lese_sigriswil), "loipe_titel": NetzAdapter(lese_loipe_titel), "safiental": NetzAdapter(lese_safiental),
    "saentisloipe": GemeindeseitenAdapter(lese_saentisloipe), "speicher": GemeindeseitenAdapter(lese_speicher, stand_pflicht=True),
    "schauenberg": GemeindeseitenAdapter(lese_schauenberg, stand_pflicht=True), "rickenbach": GemeindeseitenAdapter(lese_rickenbach, stand_pflicht=True),
    "roemerswil": GemeindeseitenAdapter(lese_roemerswil), "wiliberg": GemeindeseitenAdapter(lese_wiliberg),
    "vorderpraettigau": GemeindeseitenAdapter(lese_vorderpraettigau, stand_pflicht=True),
    "schwedentritt": GemeindeseitenAdapter(lese_schwedentritt, stand_pflicht=True),
    # P107: Oesterreich
    "gutenbrunn": GemeindeseitenAdapter(lese_gutenbrunn, stand_pflicht=True), "falkert": GemeindeseitenAdapter(lese_falkert),
    "zoebern": GemeindeseitenAdapter(lese_zoebern),
    # P108: Bayern und Sachsen
    "baierbrunn": NetzAdapter(lese_baierbrunn, stand_pflicht=True), "hohenfurch": NetzAdapter(lese_hohenfurch),
    "peiting": NetzAdapter(lese_peiting, stand_pflicht=True), "osterzgebirge": NetzAdapter(lese_osterzgebirge, stand_pflicht=True),
    "gruenbach": GemeindeseitenAdapter(lese_gruenbach, stand_pflicht=True),
}
