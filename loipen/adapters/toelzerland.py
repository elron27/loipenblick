"""Adapter Tölzer Land: Loipenseiten von toelzer-land.de (Tölzer Land Tourismus, imx-Plattform), P58.

Befund der Schnappschuesse vom 19.12.2026 (tests/fixtures/toelzerland/2026-12-19/):
- Je Loipe eine Seite /a-<name> (Sitemap data/_toelzerland/sitemaps/de/tour.xml, rund 25 Loipenseiten).
- Im Kopf (div.tourArticle__subline) stehen Art, Schwierigkeit und der Status als Wort ("Geschlossen") mit dem Symbol
  span.tourData__status--closed bzw. --open. Ein Datum nennt die Seite nicht.
- div.tourArticle__keyData nennt Dauer, Strecke ("27.27 km"), Auf- und Abstieg.
- Der Streckenverlauf steht in data-geometry; er wird nicht uebernommen. Die Lage kommt aus der Konfiguration.
- robots.txt sperrt nur /admin/, /ServiceInterface/ und /data/ (Sitemaps erlaubt).
Welche Seiten gelesen werden, steht in config["seiten"] (Pfad, Gebiet, Name, Lage); weitere Orte kommen dort dazu.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import bereinige_text, normiere_schwierigkeit, slugify
from loipen.fetcher import HttpFehler
from loipen.models import Status, Technik

STATUS = {"open": Status.OFFEN, "closed": Status.GESCHLOSSEN}


def parse_seite(seite: str) -> dict | None:
    """{'titel', 'status_klasse', 'status_text', 'schwierigkeit', 'laenge'} oder None, wenn die Seite keine Loipe ist."""
    sel = Selector(seite)
    titel = bereinige_text(" ".join(sel.css("div.tourArticle__titleContainer h1::text").getall()))
    if not titel:
        return None
    sub = sel.css("div.tourArticle__subline")
    klasse = re.search(r"tourData__status--(\w+)", sub.get() or "")
    texte = [bereinige_text(" ".join(s.xpath(".//text()").getall())) or "" for s in sub.css("span.tourArticle__subline__text")]
    schwer = next((re.sub(r"^Schwierigkeit:\s*", "", t) for t in texte if t.startswith("Schwierigkeit")), None)
    status_span = sub.xpath('.//span[contains(@class, "tourData__status")]/ancestor::span[contains(@class, "tourArticle__subline__text")][1]')
    status_text = bereinige_text(" ".join(status_span.xpath(".//text()").getall())) if status_span else None
    laenge = None
    for item in sel.css("div.tourArticle__keyData__item"):
        if (item.css("span.tourArticle__keyData__label::text").get() or "").strip() == "Strecke":
            m = re.search(r"\d+(?:\.\d+)?", item.css("span.tourArticle__keyData__value::text").get() or "")  # "27.27 km", Punkt = Dezimal
            laenge = round(float(m.group(0)), 1) if m else None
    return {"titel": titel, "status_klasse": klasse.group(1) if klasse else None, "status_text": status_text,
            "schwierigkeit": schwer, "laenge": laenge}


class ToelzerlandAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/")
        for ort in config["seiten"]:
            url = basis + ort["pfad"]
            try:
                daten = parse_seite(fetcher.get(url))
            except HttpFehler as ex:
                ergebnis.warnungen.append(f"{url}: {ex}")
                ergebnis.vollstaendig = False
                continue
            if daten is None or daten["status_klasse"] is None:
                ergebnis.warnungen.append(f"{url}: Seitenaufbau geaendert (keine Loipe oder kein Status)")
                ergebnis.vollstaendig = False
                continue
            d = LoipenDaten(source_key=slugify(ort["pfad"].strip("/")), name=ort.get("name") or daten["titel"],
                            source_url=url, gebiet_slug=ort["gebiet"])
            d.status = STATUS.get(daten["status_klasse"], Status.UNBEKANNT)
            if daten["status_klasse"] not in STATUS:
                d.unbekannte_begriffe.append(("status", daten["status_text"] or daten["status_klasse"]))
            d.status_rohtext = daten["status_text"] or daten["status_klasse"]
            d.rohtext = d.status_rohtext
            d.laenge_km = daten["laenge"]
            schwierigkeit, bekannt = normiere_schwierigkeit(daten["schwierigkeit"])
            d.schwierigkeit = schwierigkeit
            if not bekannt and daten["schwierigkeit"]:
                d.unbekannte_begriffe.append(("schwierigkeit", daten["schwierigkeit"]))
            d.technik = Technik(ort.get("technik", "unbekannt"))
            d.lat, d.lon = ort.get("lat"), ort.get("lon")
            d.startpunkt = ort.get("startpunkt")
            d.nachtloipe = ort.get("nachtloipe")
            d.hinweis = ort.get("hinweis")
            ergebnis.loipen.append(d)
        return ergebnis
