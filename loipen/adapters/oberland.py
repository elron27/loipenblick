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
from loipen.models import Technik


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
            ergebnis.loipen.append(d)
        if not ergebnis.loipen and not ergebnis.warnungen:
            ergebnis.warnungen.append("Keine Loipenseiten konfiguriert")
        return ergebnis
