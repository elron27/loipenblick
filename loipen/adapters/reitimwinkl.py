"""Adapter: Schneebericht der Tourist-Info Reit im Winkl (reitimwinkl.de/schneebericht, TYPO3), Loipen mit Stand.

Befund des Schnappschusses vom 31.12.2026 (tests/fixtures/reitimwinkl/2026-12-31/schneebericht.html): Eine Seite fuehrt
unter "Letzte Aktualisierung: TT.MM.JJJJ" die Gruppen Loipen, Winterwanderwege, Lifte und Rodeln. Je Loipe steht eine
Zeile mit Name, Technik und Laenge ("Nr. 2 Sonnen-Loipe klassisch + Skating | 3,8 km"), Link auf die Tourenseite und
ein Status-Symbol: icon-checkmark = praepariert, icon-bang = bedingt nutzbar, icon-closer = nicht praepariert (Abgleich
mit der Detailseite "Status" aller Loipen am 31.12.2026). Es sind dieselben Angaben wie bei chiemsee-chiemgau.info
(Quelle chiemgau-web), aber mit Stand der Seite und ohne 79 Detailabrufe. Koordinaten gibt es nicht, die Lage kommt von
der gleichnamigen Loipe der Chiemgau-Website (Dublettenregel). robots.txt sperrt nur /typo3/, /typo3conf/ und /*?id=*.
Der Stand gilt fuer die ganze Seite, nicht je Loipe.
"""

import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_zustand, parse_datum, parse_zahl
from loipen.models import Technik

SYMBOLE = {"icon-checkmark": "präpariert", "icon-bang": "Bedingt nutzbar", "icon-closer": "nicht präpariert"}


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


def technik_aus(name: str) -> Technik:
    t = name.lower()
    klassisch, skating = "klassisch" in t, "skating" in t
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


class ReitImWinklAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config.get("pfad", "/schneebericht")
        sel = Selector(text=fetcher.get(url))
        stand = parse_datum(_text(sel.xpath("//*[contains(text(), 'Letzte Aktualisierung')]")[:1]))
        if stand is None:
            ergebnis.warnungen.append("Kein Stand ('Letzte Aktualisierung') gefunden, Seitenaufbau geaendert?")
        gruppe = next((g for g in sel.css(".snowInfo__group")
                       if _text(g.css(".snowInfo__group__title")) == config.get("gruppe", "Loipen")), None)
        zeilen = gruppe.css(".snowInfo__group__element__item__wrapper__line") if gruppe else []
        gesehen: set[str] = set()
        for zeile in zeilen:
            link = zeile.css("a")[:1]
            href = link.attrib.get("href") if link else None
            roh_name = _text(link)
            if not href or not roh_name or href in gesehen:
                continue
            gesehen.add(href)
            name, _, rest = roh_name.partition("|")
            name = re.sub(r"\s+", " ", name).strip()
            d = LoipenDaten(source_key="reitimwinkl-" + href.strip("/"), name=name, source_url=urljoin(url, href),
                            gebiet_slug=config["default_gebiet"])
            d.laenge_km = parse_zahl(rest) if rest else None
            d.technik = technik_aus(name)
            if "flutlicht" in name.lower() or "nacht" in name.lower():
                d.nachtloipe = True
            symbol = next((c for c in zeile.css(".snowInfo__group__element__item__wrapper__line__status span::attr(class)").getall()
                           if c in SYMBOLE or c.startswith("icon-")), "")
            roh = SYMBOLE.get(symbol)
            if roh:
                d.status, _ = normiere_zustand(roh)
                d.status_rohtext = roh
                d.quelle_aktualisiert_at = stand
            else:
                d.unbekannte_begriffe.append(("status", symbol or "ohne Symbol"))
            d.rohtext = f"{roh_name}; {symbol or 'ohne Symbol'}"
            ergebnis.loipen.append(d)
        if len(ergebnis.loipen) < config.get("mindestens", 10):
            ergebnis.warnungen.append(f"Nur {len(ergebnis.loipen)} Loipen gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis
