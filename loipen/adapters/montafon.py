"""Adapter montafon: Oeffnungsstatus der Loipen auf montafon.at (P62, 17.12.2026).

Befund des Schnappschusses vom 17.12.2026 (tests/fixtures/montafon/2026-12-17/langlaufen.html):
- montafon.at/de/weitere-erlebnisse/langlaufen hat ein Akkordeon "Oeffnungsstatus" mit div.area--opening-status,
  darin je Loipe div.item mit span.item--name ("Nr. 10: Grosse Lifinar Runde (klassisch & skating)") und
  span.item--status mit Klasse item--status--open oder item--status--closed. Die Seite ist reines HTML.
- Kein Stand, keine Laenge, keine Koordinate. Technik steht in Klammern am Namen.
- Dieselbe Seite hat darunter (#loipen) eine Liste der Loipen als Karten (article.teaser.tour) mit Schwierigkeit
  (data-categories level_easy|level_medium|level_difficult), Laenge ("7,89 km"), Hoehenmetern, Rundtour-Hinweis und dem Link
  zur Detailseite. Die Liste hat 9 Karten je Seite und Seitenlinks ?page=2 ff.; ?page=1 ist die Seite selbst. Diese Angaben
  ergaenzen die Loipen des Oeffnungsstatus (Zuordnung ueber den Namen). Fehlt eine Seite, bleibt es bei einer Warnung.
- Das Gebiet kommt aus config["gebiet_regeln"]: Liste {muster: Regex, gebiet: slug}, die erste passende Regel gilt,
  sonst default_gebiet mit Warnung.

Dieselbe Seite nutzt die Alpenregion Vorarlberg (P83, 24.12.2026, tests/fixtures/alpenregion-{klostertal,brandnertal}/2026-12-24/
loipenbericht.html). Dort stehen im selben Kasten auch Winterwanderwege, Rodelbahnen und ein Lift: config["nur_muster"] (Regex)
laesst nur Loipen durch. Der Ort steht am Namen ("Uebungsloipe | Wald am Arlberg") und wird Startpunkt.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.tirolat import slug
from loipen.adapters.normalisierung import parse_zahl
from loipen.models import Schwierigkeit, Status, Technik

MAX_LISTENSEITEN = 12
SEITENLINK = re.compile(r"[?&]page=(\d+)")
STUFEN = {"easy": Schwierigkeit.LEICHT, "medium": Schwierigkeit.MITTEL, "difficult": Schwierigkeit.SCHWER}

STATUS = {"open": Status.OFFEN, "closed": Status.GESCHLOSSEN}
NUMMER = re.compile(r"^Nr\.\s*(\d+):?\s*")


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def technik(name: str) -> Technik:
    klammer = " ".join(re.findall(r"\(([^)]*)\)", name)).lower()
    klassisch, skating = "klassisch" in klammer, "skating" in klammer
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


def _schluessel(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower().replace("ß", "ss"))


def karten(sel: Selector, url: str) -> dict[str, dict]:
    """Loipenkarten einer Listenseite: {Namensschluessel: Angaben}."""
    ergebnis = {}
    for k in sel.xpath("//article[contains(@class, 'teaser') and contains(@class, 'tour')]"):
        name = _text(k.xpath(".//h3"))
        if not name:
            continue
        kategorien = (k.xpath("@data-categories").get() or "").split(",")
        spalten = [_text(s) for s in k.xpath(".//div[contains(@class, 'tour-details')]//span")]
        km = next((parse_zahl(t) for t in spalten if t.endswith("km")), None)
        stufe = next((STUFEN[c[6:]] for c in kategorien if c.startswith("level_") and c[6:] in STUFEN), None)
        href = k.xpath(".//a/@href").get()
        ergebnis[_schluessel(name)] = {
            "laenge_km": km, "schwierigkeit": stufe,
            "rundkurs": True if "Rundtour" in _text(k.xpath(".//p")) else None,
            "url": f"{url.split('/de/')[0]}{href}" if href and href.startswith("/") else None,
        }
    return ergebnis


class MontafonAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        liste = karten(sel, url)
        seiten = sorted({int(m.group(1)) for h in sel.xpath("//a/@href").getall() if "#loipen" in h
                         for m in [SEITENLINK.search(h)] if m and int(m.group(1)) > 1})[:MAX_LISTENSEITEN]
        for n in seiten:
            try:
                liste.update(karten(Selector(fetcher.get(f"{url}?page={n}")), url))
            except Exception as fehler:  # noqa: BLE001 - die Karten ergaenzen nur, der Status steht im Akkordeon
                ergebnis.warnungen.append(f"Listenseite {n} nicht gelesen: {fehler}")
        regeln = [(re.compile(r["muster"], re.I), r["gebiet"]) for r in config.get("gebiet_regeln", [])]
        nur = re.compile(config["nur_muster"], re.I) if config.get("nur_muster") else None
        zeilen = sel.xpath("//div[contains(@class, 'area--opening-status')]//div[contains(@class, 'item')]"
                           "[span[contains(@class, 'item--status')]]")
        if not zeilen:
            ergebnis.warnungen.append("Keine Loipen im Oeffnungsstatus gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
            return ergebnis
        for z in zeilen:
            roh = _text(z.xpath("span[contains(@class, 'item--name')]"))
            if not roh or (nur and not nur.search(roh)):
                continue
            nummer = NUMMER.match(roh)
            name = f"Nr. {nummer.group(1)}: {roh[nummer.end():]}" if nummer else roh
            gebiet = next((g for muster, g in regeln if muster.search(name)), None)
            if gebiet is None:
                gebiet = config["default_gebiet"]
                ergebnis.warnungen.append(f"Loipe ohne Gebietsregel: {name}")
            titel, _, ort = name.partition(" | ")
            d = LoipenDaten(source_key=slug(re.sub(r"\s*\([^)]*\)", "", name)), name=titel, source_url=url,
                            gebiet_slug=gebiet, startpunkt=ort or None)
            d.technik = technik(name)
            karte = liste.get(_schluessel(name))
            if karte:
                d.laenge_km = karte["laenge_km"]
                d.rundkurs = karte["rundkurs"]
                if karte["schwierigkeit"]:
                    d.schwierigkeit = karte["schwierigkeit"]
                if karte["url"]:
                    d.source_url = karte["url"]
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
