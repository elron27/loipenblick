"""Adapter fuer den Hochschwarzwald (P48): Loipenliste von hochschwarzwald.de (toubiz-Tourenportal).

Befund der Schnappschuesse vom 2.12.2026 (tests/fixtures/hochschwarzwald/2026-12-02/): /planen-buchen/touren-finden/langlauf-loipen
liefert 12 Seiten (?page=n) mit zusammen 140 Loipen als HTML (Server gerendert). Je a.tb-teaser: Link
/touren/<name>-<id>, h3 Name, Schwierigkeit (Leicht/Mittel/Schwer), Facetten Laenge ("8.3 km"), Dauer ("02:20 h") und
Anstieg ("138 m"). Ein Ort steht nicht im Teaser, alle Loipen gehoeren zum Gebiet Hochschwarzwald.
Einen Zustand liefert die Liste nicht: Die Detailseiten tragen nur ein leeres snowReports-Feld, und der Schneebericht
(/service/schneebericht) laedt Loipenstatus per Skript aus der toubiz-Schnittstelle (mein.toubiz.de) mit einem
Token der Seite. Diese Schnittstelle wird ohne Zustimmung des Betreibers nicht abgerufen; bis dahin bleibt der Status
"unbekannt" (Stammdaten, wie berchtesgaden.de).
"""

import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit
from loipen.fetcher import HttpFehler
from loipen.models import Technik


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


class HochschwarzwaldListeAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/") + config["pfad"]
        gesehen: set[str] = set()
        seiten = int(config.get("seiten", 12))
        for n in range(1, seiten + 1):
            url = basis if n == 1 else f"{basis}?page={n}"
            try:
                sel = Selector(fetcher.get(url))
            except HttpFehler as e:
                ergebnis.warnungen.append(f"Seite {n} nicht gelesen: {e}")
                ergebnis.vollstaendig = False
                continue
            for a in sel.css("a.tb-teaser"):
                href = a.attrib.get("href", "")
                name = _text(a.css(".tb-teaser__title"))
                if not name or href in gesehen:
                    continue
                gesehen.add(href)
                d = LoipenDaten(source_key=href.rstrip("/").rsplit("/", 1)[-1], name=name, source_url=urljoin(basis, href),
                                gebiet_slug=config["default_gebiet"])
                d.schwierigkeit, bekannt = normiere_schwierigkeit(_text(a.css(".tb-teaser__difficulty-wrapper")))
                facetten = [_text(f) for f in a.css(".tb-teaser-facet__label")]
                km = next((re.match(r"(\d+(?:[.,]\d+)?)\s*km", f) for f in facetten if f.endswith("km")), None)
                d.laenge_km = float(km.group(1).replace(",", ".")) if km else None
                lower = name.lower()
                d.technik = (Technik.SKATING if "skating" in lower or "skatingloipe" in lower else Technik.UNBEKANNT)
                d.nachtloipe = True if "nachtloipe" in lower or "flutlicht" in lower else None
                d.rohtext = " | ".join(facetten)
                ergebnis.loipen.append(d)
        if len(ergebnis.loipen) < config.get("mindestens", 100):
            ergebnis.warnungen.append(f"Nur {len(ergebnis.loipen)} Loipen gefunden, Seitenaufbau geaendert?")
        return ergebnis
