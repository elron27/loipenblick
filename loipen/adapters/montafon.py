"""Adapter montafon: Oeffnungsstatus der Loipen auf montafon.at (P62, 17.12.2026).

Befund des Schnappschusses vom 17.12.2026 (tests/fixtures/montafon/2026-12-17/langlaufen.html):
- montafon.at/de/weitere-erlebnisse/langlaufen hat ein Akkordeon "Oeffnungsstatus" mit div.area--opening-status,
  darin je Loipe div.item mit span.item--name ("Nr. 10: Grosse Lifinar Runde (klassisch & skating)") und
  span.item--status mit Klasse item--status--open oder item--status--closed. Die Seite ist reines HTML.
- Kein Stand, keine Laenge, keine Koordinate. Technik steht in Klammern am Namen.
- Das Gebiet kommt aus config["gebiet_regeln"]: Liste {muster: Regex, gebiet: slug}, die erste passende Regel gilt,
  sonst default_gebiet mit Warnung.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.tirolat import slug
from loipen.models import Status, Technik

STATUS = {"open": Status.OFFEN, "closed": Status.GESCHLOSSEN}
NUMMER = re.compile(r"^Nr\.\s*(\d+):?\s*")


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def technik(name: str) -> Technik:
    klammer = " ".join(re.findall(r"\(([^)]*)\)", name)).lower()
    klassisch, skating = "klassisch" in klammer, "skating" in klammer
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


class MontafonAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        regeln = [(re.compile(r["muster"], re.I), r["gebiet"]) for r in config.get("gebiet_regeln", [])]
        zeilen = sel.xpath("//div[contains(@class, 'area--opening-status')]//div[contains(@class, 'item')]"
                           "[span[contains(@class, 'item--status')]]")
        if not zeilen:
            ergebnis.warnungen.append("Keine Loipen im Oeffnungsstatus gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
            return ergebnis
        for z in zeilen:
            roh = _text(z.xpath("span[contains(@class, 'item--name')]"))
            if not roh:
                continue
            nummer = NUMMER.match(roh)
            name = f"Nr. {nummer.group(1)}: {roh[nummer.end():]}" if nummer else roh
            gebiet = next((g for muster, g in regeln if muster.search(name)), None)
            if gebiet is None:
                gebiet = config["default_gebiet"]
                ergebnis.warnungen.append(f"Loipe ohne Gebietsregel: {name}")
            d = LoipenDaten(source_key=slug(re.sub(r"\s*\([^)]*\)", "", name)), name=name, source_url=url,
                            gebiet_slug=gebiet)
            d.technik = technik(name)
            klassen = (z.xpath("span[contains(@class, 'item--status')]/@class").get() or "").split()
            anzeige = _text(z.xpath("span[contains(@class, 'item--status')]"))
            treffer = [STATUS[k.rsplit("--", 1)[-1]] for k in klassen
                       if k.startswith("item--status--") and k.rsplit("--", 1)[-1] in STATUS]
            if treffer:
                d.status = treffer[0]
            else:
                d.status = Status.UNBEKANNT
                d.unbekannte_begriffe.append(("status", " ".join(klassen) or anzeige))
            d.status_rohtext = anzeige or None
            d.rohtext = f"{roh} · {anzeige}".strip(" ·")
            ergebnis.loipen.append(d)
        return ergebnis
