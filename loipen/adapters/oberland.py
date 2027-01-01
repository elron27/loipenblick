"""Adapter fuer das bayerische Oberland (P45): Alpenwelt Karwendel und Zwei-Seen-Land (Kochel, Walchensee).

Befund der Schnappschuesse vom 30.11.2026 (tests/fixtures/alpenwelt-karwendel/2026-11-30/,
tests/fixtures/zwei-seen-land/2026-11-30/):
- alpenwelt-karwendel.de/loipen-pistenbericht-bayern fuehrt alle Loipen von Mittenwald, Kruen, Wallgau,
  Klais und Kaltenbrunn in einem Abschnitt "Loipenbericht": je Zeile Status ("Geschlossen", "Geöffnet"),
  Name mit Link, Typ ("Skating und Klassisch") und Laenge. Ein Stand steht einmal oben ("Letzte
  Aktualisierung am 17.11.2026"). Koordinaten gibt es auf der Seite nicht; Pisten und Eisplaetze im selben
  Bericht werden uebersprungen.
- zwei-seen-land.de (Kochel am See, Walchensee) hat je Loipe nur eine Tourenseite mit Status ("Geschlossen"),
  Strecke und Schwierigkeit. Die Adressen der Seiten stehen als Daten in config["seiten"].
Der Ort steht im Namen und wird ueber config["gebiet_map"] einem Gebiet zugeordnet.
"""

import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit, normiere_zustand, parse_datum, parse_zahl
from loipen.fetcher import HttpFehler
from loipen.models import Status, Technik


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


def _gebiet(name: str, gebiet_map: dict[str, str], default: str) -> str:
    return next((g for wort, g in gebiet_map.items() if wort.lower() in name.lower()), default)


def _technik(text: str) -> Technik:
    t = text.lower()
    klassisch, skating = "klassisch" in t, "skating" in t
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


class AlpenweltKarwendelAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config.get("pfad", "/loipen-pistenbericht-bayern")
        sel = Selector(fetcher.get(url))
        stand = parse_datum(_text(sel.xpath("//div[contains(@class, 'snowReport__lastChangeDate')]")))
        gebiet_map = config.get("gebiet_map", {})
        gesehen: set[str] = set()
        for art in sel.xpath("//section[contains(@class, 'snowReport__section') and contains(@class, 'crosscountry')]"
                             "//article[contains(@class, 'snowReport__section__item')]"):
            name = _text(art.xpath(".//h3"))
            href = art.xpath(".//a/@href").get()
            if not name or not href or href in gesehen:
                continue
            gesehen.add(href)
            roh = _text(art.xpath(".//div[contains(@class, 'itemStatus')]"))
            typ = _text(art.xpath(".//div[contains(@class, 'itemType')]"))
            d = LoipenDaten(source_key=href.rstrip("/").rsplit("/", 1)[-1], name=name, source_url=urljoin(url, href),
                            gebiet_slug=_gebiet(name, gebiet_map, config["default_gebiet"]))
            d.status, bekannt = normiere_zustand(roh)
            if not bekannt:
                d.unbekannte_begriffe.append(("status", roh))
            d.status_rohtext = roh
            d.technik = _technik(typ)
            d.laenge_km = parse_zahl(_text(art.xpath(".//div[contains(@class, 'itemData')]")))
            d.nachtloipe = True if "nachtloipe" in name.lower() else None
            d.quelle_aktualisiert_at = stand
            d.rohtext = f"{roh}; {typ}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipenzeilen gefunden, Seitenaufbau geaendert?")
        return ergebnis


class ZweiSeenLandAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        gebiet_map = config.get("gebiet_map", {})
        for pfad in config.get("seiten", []):
            url = base_url.rstrip("/") + "/" + pfad.lstrip("/")
            try:
                sel = Selector(fetcher.get(url))
            except HttpFehler as e:
                ergebnis.warnungen.append(f"{pfad}: HTTP {e.status}")
                ergebnis.vollstaendig = False
                continue
            kopf = sel.xpath("//div[contains(@class, 'tourArticle__titleContainer')]")
            name = _text(kopf.xpath(".//h1"))
            zeile = kopf.xpath(".//div[contains(@class, 'tourArticle__subline')]")
            roh = _text(zeile.xpath("./text()[normalize-space()] | ./span[not(contains(@class, 'subline__text'))]"
                                    "| ./span[.//span[contains(@class, 'tourData__status')]]"))
            if not name or not roh:
                ergebnis.warnungen.append(f"{pfad}: Seitenaufbau geaendert?")
                continue
            d = LoipenDaten(source_key=pfad.strip("/"), name=name, source_url=url,
                            gebiet_slug=_gebiet(name, gebiet_map, config["default_gebiet"]))
            d.status, bekannt = normiere_zustand(roh)
            if not bekannt:
                d.unbekannte_begriffe.append(("status", roh))
            d.status_rohtext = roh
            d.technik = _technik(sel.xpath("//meta[@name='description']/@content").get(default=""))
            schw = re.search(r"Schwierigkeit:\s*(\w+)", _text(zeile))
            if schw:
                d.schwierigkeit, ok = normiere_schwierigkeit(schw.group(1))
                if not ok:
                    d.unbekannte_begriffe.append(("schwierigkeit", schw.group(1)))
            for item in sel.xpath("//div[contains(@class, 'tourArticle__keyData__item')]"):
                if _text(item.xpath(".//*[contains(@class, '__label')]")) == "Strecke":
                    km = re.search(r"\d+(?:\.\d+)?", _text(item.xpath(".//*[contains(@class, '__value')]")))
                    d.laenge_km = float(km.group(0)) if km else None  # Punkt als Dezimalzeichen ("5.23 km")
            d.rohtext = _text(zeile)
            gpx = sel.xpath("//a[contains(@class, 'fileDownload') and substring(@href, string-length(@href) - 3) = '.gpx']/@href").get()
            if gpx:  # 15.12.2026: GPX-Download der Tourenseite, robots.txt der Seite erlaubt den Abruf
                try:
                    from loipen.gpx import lies_gpx  # lokal: loipen.gpx zieht loipen.osm und damit die Adapter
                    punkte = lies_gpx(fetcher.get_bytes(gpx).decode("utf-8", "replace"))
                    d.verlauf = [(p[0], p[1]) for p in punkte] if len(punkte) >= 2 else None
                except HttpFehler as e:
                    ergebnis.warnungen.append(f"{pfad}: GPX nicht gelesen ({e})")
            ergebnis.loipen.append(d)
        if not ergebnis.loipen and not ergebnis.warnungen:
            ergebnis.warnungen.append("Keine Loipenseiten konfiguriert")
        return ergebnis


class LenggriesAdapter:
    """Lenggries (11.12.2026): lenggries.de/aktiv/winter/schneebericht.

    Die Seite fuehrt die Loipen als Liste (Titel "Skating Loipe: Name (km)", Schwierigkeit, Laenge). Der Status je
    Loipe wird erst im Browser nachgeladen (Schnittstelle mit eingebettetem Zugangsschluessel, die rufen wir nicht
    ab). Im Text steht aber ein Gesamtstatus: "Die Loipen sind aktuell noch nicht geoeffnet" mit "Stand: TT.MM.JJJJ",
    seit Januar 2027 "Die Langlaufloipen sind nicht geoeffnet."
    Nur dieser Satz wird als geschlossen gelesen; sonst bleibt der Status unbekannt (nie "offen" ohne Beleg).
    Klassisch und Skating derselben Strecke stehen als zwei Eintraege und werden zu einer Loipe mit beiden Techniken.
    """

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config.get("pfad", "/aktiv/winter/schneebericht")
        sel = Selector(fetcher.get(url))
        seite = _text(sel)
        stand = None
        m = re.search(r"Stand:\s*(\d{1,2})\.(\d{1,2})\.+(\d{4})", seite)  # Quelle schreibt teils "11.12..2026"
        if m:
            stand = parse_datum(f"{m.group(1)}.{m.group(2)}.{m.group(3)}")
        satz = re.search(r"Die (?:Langlaufl|L)oipen sind (?:aktuell |derzeit )?(?:noch )?nicht ge[öo]ffnet", seite)
        gesamt = Status.GESCHLOSSEN if satz else Status.UNBEKANNT
        gebiet_map = config.get("gebiet_map", {})
        je_name: dict[str, LoipenDaten] = {}
        for li in sel.xpath("//li[contains(@class, 'listItem')]"):
            titel = _text(li.xpath(".//h2[contains(@class, 'listItem__title__title')]"))
            href = li.xpath(".//a[contains(@class, 'listItem__title__link')]/@href").get()
            if "loipe" not in titel.lower() or not href:
                continue
            typ, _, rest = titel.partition(":")
            name = re.sub(r"\s*\(\s*[\d.,]+\s*km\s*\)", "", rest).strip()
            technik = _technik(typ)
            km = None
            for zeile in li.xpath(".//tr[contains(@class, 'tourDetail__row')]"):
                if _text(zeile.xpath("./td[1]")) == "Streckenlänge":
                    m_km = re.search(r"\d+(?:\.\d+)?", _text(zeile.xpath("./td[2]")))
                    km = float(m_km.group(0)) if m_km else None  # Punkt als Dezimalzeichen ("9.31 km")
            schw = _text(li.xpath(".//span[contains(@class, 'difficulty')]"))
            d = je_name.get(name)
            if d is None:
                d = LoipenDaten(source_key=re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"), name=name,
                                source_url=urljoin(url, href), gebiet_slug=_gebiet(name, gebiet_map, config["default_gebiet"]))
                d.status = gesamt
                d.status_rohtext = satz.group(0) if satz else "Quelle meldet keinen Zustand"
                d.quelle_aktualisiert_at = stand
                d.nachtloipe = True if "nachtloipe" in name.lower() else None
                je_name[name] = d
                ergebnis.loipen.append(d)
            else:
                d.technik = Technik.BEIDES if d.technik != technik and Technik.UNBEKANNT not in (d.technik, technik) else d.technik
            if d.technik == Technik.UNBEKANNT:
                d.technik = technik
            if km and (d.laenge_km is None or km > d.laenge_km):
                d.laenge_km = km
            if schw and d.schwierigkeit.value == "unbekannt":
                d.schwierigkeit, ok = normiere_schwierigkeit(schw)
                if not ok:
                    d.unbekannte_begriffe.append(("schwierigkeit", schw))
            d.rohtext = f"{d.status_rohtext}; {titel}"
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen gefunden, Seitenaufbau geaendert?")
        if gesamt == Status.UNBEKANNT and ergebnis.loipen:
            ergebnis.warnungen.append("Kein Gesamtstatus im Text, Status bleibt unbekannt")
        return ergebnis
