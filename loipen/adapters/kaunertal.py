"""Adapter Kaunertal: Loipenliste und Detailseiten von kaunertal.com (TVB Tiroler Oberland, Erlebnisraum Kaunertal).

Befund der Schnappschuesse vom 11.12.2026 (tests/fixtures/kaunertal/2026-12-11/), Pimcore/Valantic wie tiroler-oberland.com:
- Die Seite /de/Ihr-Kaunertal/im-Winter/Langlaufen enthaelt serverseitig eine Teaserliste (`a.teaser__title`, Link mit
  `_t-<id>`): Schwierigkeit (Leicht/Mittel/Schwer), Aufstieg und Laenge ("123m | 8.3km"), Kategorie, Start und Ende.
  Der Slider wiederholt die Eintraege, ausserdem stehen dort Sportgeschaefte und Hotels (`_i-<id>`, werden ignoriert).
  9 Loipen, vier davon als Schlittenlanglauf-Loipen (Technik laut Detailseite "Klassisch & Skating").
- Die Detailseite je Loipe nennt "Öffnungsstatus | Geschlossen/Geöffnet" (span.status--closed/--open), Technik und
  Schwierigkeit im Textblock und den hoechsten Punkt. Die Lage im Kartenlink (.../detail/11/<lat>/<lon>/...) ist fuer
  mehrere Loipen derselbe Einstieg (Feichten Quellalpin) und wird nicht uebernommen: mit Koordinaten wuerde die
  Dublettenregel (300 m, aehnlicher Name) Kaser- und Grasse-Runde verwechseln; ohne Koordinaten greift die Regel
  "gleiches Gebiet, gleicher Name" und tirol.at bleibt fuehrend (Lage kommt von dort).
- Der Status hat KEINEN Zeitstempel (am 11.12.2026 standen Kaser- und Anger-Runde auf "Geöffnet"). Die Quelle laeuft
  deshalb mit config.offen_beleg: pflicht (AGENT.md Abschnitt 9); `quelle_aktualisiert_at` bleibt leer.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.tirol_orte import gebiet, km, setze_schwierigkeit, setze_status, technik
from loipen.fetcher import HttpFehler
from loipen.models import Status

KLASSE = {"open": Status.OFFEN, "closed": Status.GESCHLOSSEN}
TOUR_ID = re.compile(r"_t-(\d+)")


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space(.)").get(default="")).strip()


def _aufstieg_laenge(roh: str) -> tuple[int | None, float | None]:
    """'123m | 8.3km' -> (123, 8.3); '3.5km' (ohne Aufstieg) -> (None, 3.5)."""
    m = re.search(r"(\d+)\s*m\b", roh)
    k = re.search(r"(\d+(?:[.,]\d+)?)\s*km", roh)
    return (int(m.group(1)) if m else None, km(k.group(0)) if k else None)


def parse_liste(seite: str) -> list[dict]:
    """Die Loipen der Teaserliste (ohne Wiederholungen des Sliders und ohne Betriebe)."""
    sel = Selector(seite)
    gesehen: dict[str, dict] = {}
    for item in sel.css("div.slide__item"):
        a = item.css("a.teaser__title")
        href = a.attrib.get("href", "")
        treffer = TOUR_ID.search(href)
        if not treffer or treffer.group(1) in gesehen:
            continue
        abzeichen = [_text(b) for b in item.css(".img-teaser__badge")]
        aufstieg, laenge = _aufstieg_laenge(abzeichen[1] if len(abzeichen) > 1 else "")
        beschreibung = [_text(x) for x in item.css(".teaser__description div")]
        gesehen[treffer.group(1)] = {
            "id": treffer.group(1), "href": href, "name": _text(a),
            "schwierigkeit": abzeichen[0] if abzeichen else None, "aufstieg": aufstieg, "laenge": laenge,
            "kategorie": _text(item.css(".teaser__category")),
            "start": next((b.split(":", 1)[1].strip() for b in beschreibung if b.startswith("Start")), None),
            "ende": next((b.split(":", 1)[1].strip() for b in beschreibung if b.startswith("Ende")), None),
        }
    return list(gesehen.values())


def parse_detail(seite: str) -> dict:
    """Status, Technik und hoechster Punkt einer Detailseite; Fehlendes fehlt im Ergebnis."""
    sel = Selector(seite)
    d: dict = {}
    klasse = sel.css("span.status::attr(class)").get(default="")
    art = next((k.split("--", 1)[1] for k in klasse.split() if k.startswith("status--")), "")
    wort = _text(sel.xpath("//span[contains(@class, 'status--')]/following-sibling::span[1]")).split("|")[-1].strip()
    if art or wort:
        d["status_art"], d["status_wort"] = art, wort
    punkte = [_text(li) for li in sel.css(".wysiwyg li")]
    t = next((p for p in punkte if re.search(r"klassisch|skating", p, re.I)), None)
    if t:
        d["technik"] = t
    hoechster = sel.xpath("//strong[normalize-space()='Höchster Punkt']/ancestor::div[contains(@class, 'row')][1]"
                          "//div[contains(@class, 'col-8')]")
    m = re.search(r"(\d+)\s*m", _text(hoechster)) if hoechster else None
    if m:
        d["hoechster_punkt_m"] = int(m.group(1))
    return d


class KaunertalAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/")
        liste = parse_liste(fetcher.get(basis + config.get("pfad", "/de/Ihr-Kaunertal/im-Winter/Langlaufen")))
        if len(liste) < int(config.get("mindestens", 5)):
            ergebnis.warnungen.append(f"Nur {len(liste)} Loipen in der Liste, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        for e in liste:
            url = basis + e["href"] if e["href"].startswith("/") else e["href"]
            d = LoipenDaten(source_key=f"t-{e['id']}", name=re.sub(r"\s*\|\s*Kaunertal$", "", e["name"]),
                            source_url=url, gebiet_slug=gebiet(e["name"], None, config))
            d.laenge_km = e["laenge"]
            setze_schwierigkeit(d, e["schwierigkeit"])
            if e["start"] and e["ende"]:
                d.rundkurs = e["start"] == e["ende"]
                d.startpunkt = e["start"]
            if e["aufstieg"] is not None:
                d.stammdaten["hoehenmeter"] = e["aufstieg"]
            d.technik = technik(e["kategorie"])
            try:
                det = parse_detail(fetcher.get(url))
            except HttpFehler as ex:  # eine fehlende Detailseite haelt den Lauf nicht auf; ohne Status bleibt "unbekannt"
                ergebnis.warnungen.append(f"{url}: {ex}")
                ergebnis.vollstaendig = False
                ergebnis.loipen.append(d)
                continue
            if det.get("status_art") in KLASSE:
                setze_status(d, det.get("status_wort") or det["status_art"], KLASSE[det["status_art"]])
            elif det.get("status_wort"):
                setze_status(d, det["status_wort"])
            if det.get("technik"):
                d.technik = technik(det["technik"])
            if "hoechster_punkt_m" in det:
                d.stammdaten["hoechster_punkt_m"] = det["hoechster_punkt_m"]
            d.rohtext = f"{det.get('status_wort')}; {e['schwierigkeit']}; {e['kategorie']}; {det.get('technik')}"
            ergebnis.loipen.append(d)
        return ergebnis
