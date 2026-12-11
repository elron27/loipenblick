"""Adapter fuer den Hochschwarzwald (P51): Loipenliste von hochschwarzwald.de (toubiz-Tourenportal).

Befund der Schnappschuesse vom 2.12.2026 (tests/fixtures/hochschwarzwald/2026-12-02/): /planen-buchen/touren-finden/langlauf-loipen
liefert 12 Seiten (?page=n) mit zusammen 140 Loipen als HTML (Server gerendert). Je a.tb-teaser: Link
/touren/<name>-<id>, h3 Name, Schwierigkeit (Leicht/Mittel/Schwer), Facetten Laenge ("8.3 km"), Dauer ("02:20 h") und
Anstieg ("138 m"). Ein Ort steht nicht im Teaser, alle Loipen gehoeren zum Gebiet Hochschwarzwald.
Einen Zustand liefert die Liste nicht: Die Detailseiten tragen nur ein leeres snowReports-Feld, und der Schneebericht
(/service/schneebericht) laedt Loipenstatus per Skript aus der toubiz-Schnittstelle (mein.toubiz.de) mit einem
Token der Seite. Diese Schnittstelle wird ohne Zustimmung des Betreibers nicht abgerufen; bis dahin bleibt der Status
"unbekannt" (Stammdaten, wie berchtesgaden.de).
"""

import html as htmllib
import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit
from loipen.adapters.stammdaten import KEIN_ZUSTAND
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
                # D32: die Quelle liefert keinen Zustand; die Seite sagt das, statt "Unbekannt" zu zeigen
                d.rohtext = d.status_rohtext = KEIN_ZUSTAND
                ergebnis.loipen.append(d)
        if len(ergebnis.loipen) < config.get("mindestens", 100):
            ergebnis.warnungen.append(f"Nur {len(ergebnis.loipen)} Loipen gefunden, Seitenaufbau geaendert?")
        return ergebnis


HERO = re.compile(r'<span class="font-bold uppercase"[^>]*>Loipe</span><span[^>]*>\s*•\s*([^<]+?)\s*</span>')
FELD = re.compile(r'<p class="ml-3 leading-snug"[^>]*>(.*?)</p>', re.S)
KARTE = re.compile(r"daddr=(-?\d+(?:\.\d+)?)%2C(-?\d+(?:\.\d+)?)")
PARKPLATZ = re.compile(r"<!--\[-->([\d.,]+ ?(?:k?m))<!--\]-->.{0,400}?<p class=\"uppercase\">Parkplatz</p>.{0,400}?"
                       r"tb-w-line-teaser__title[^>]*><!--\[--><!---->(.*?)<!--\]-->.{0,300}?<p class=\"text-gray-700 font-bold\">(.*?)</p>",
                       re.S)


def _klar(t: str) -> str:
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def parse_detail(seite: str) -> dict:
    """D28: Pflichtfelder aus einer Detailseite (toubiz-Tourenportal). Fehlt eine Angabe, fehlt der Schluessel.

    Rundkurs: "Rundtour" = ja, "Streckentour"/"Etappe"/"Etappentour" = nein. Technik aus dem Feld "Skating, Klassisch".
    Flutlicht: nur ja, wenn die Seite ein Feld "Flutlicht" zeigt; Seiten ohne dieses Feld nennen kein Flutlicht
    (nachtloipe False, die Seite zeigt "keine Angabe der Quelle zu Flutlicht" nicht, sondern "nein").
    """
    d: dict = {}
    m = HERO.search(seite)
    if m:
        d["rundkurs"] = m.group(1).strip().lower() == "rundtour"
    felder = [_klar(f) for f in FELD.findall(seite)]
    technik = next((f for f in felder if f in ("Skating, Klassisch", "Klassisch, Skating", "Klassisch", "Skating")), None)
    if technik:
        d["technik"] = {"Klassisch": "klassisch", "Skating": "skating"}.get(technik, "beides")
    if felder:
        d["nachtloipe"] = any(f.startswith("Flutlicht") for f in felder)
    k = KARTE.search(seite)
    if k:
        d["lat"], d["lon"] = round(float(k.group(1)), 5), round(float(k.group(2)), 5)
    park = []
    for dist, name, ort in PARKPLATZ.findall(seite):
        m_ = re.match(r"([\d.,]+)\s*(k?m)", dist.strip())
        wert = float(m_.group(1).replace(",", ".")) if m_ else None
        meter = round(wert * (1000 if m_ and m_.group(2) == "km" else 1)) if wert is not None else None
        park.append({"name": _klar(name), "ort": _klar(ort), "entfernung_m": meter})
    if park:
        d["parkplaetze"] = park
    return d
