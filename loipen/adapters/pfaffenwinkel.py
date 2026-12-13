"""Adapter Pfaffenwinkel: Loipenlisten je Gemeinde von pfaffen-winkel.de (Tourismusverband Pfaffenwinkel, Venus/we2p).

Befund der Schnappschuesse vom 13.12.2026 (tests/fixtures/pfaffenwinkel/2026-12-13/):
- /winter/langlaufen nennt unter "Aktuell gespurte Loipen:" einen Satz mit Gemeinden und Stand, z. B.
  "Aktuell sind keine Loipen gespurt in: Rottenbuch (Stand: 28.11.2025)". Der Wortlaut fuer gespurte Loipen war am
  13.12. nicht zu sehen; gelesen wird "Aktuell sind keine Loipen gespurt in: ..." und "Aktuell gespurt in: ...".
  Der Satz hat einen Stand, aber nur je Satz, nicht je Gemeinde.
- Die Gemeindeseiten /winter/langlaufen/loipen-<ort> (12 Stueck, verlinkt von der Uebersicht) listen die Touren
  (div.we2p-listing-result): Name, Dauer, Auf-/Abstieg, Laenge ("6,4 km") und Schwierigkeit (mäßig, sehr einfach, ...).
  Technik und Streckenverlauf stehen nur im Fliesstext oder in der Detailseite und werden nicht gelesen.
- robots.txt gibt es nicht (HTTP 404).
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import bereinige_text, parse_datum, parse_zahl, slugify
from loipen.fetcher import HttpFehler
from loipen.models import Schwierigkeit, Status

SCHWIERIGKEIT = {"sehr einfach": Schwierigkeit.LEICHT, "einfach": Schwierigkeit.LEICHT, "mäßig": Schwierigkeit.MITTEL,
                 "mittel": Schwierigkeit.MITTEL, "schwierig": Schwierigkeit.SCHWER, "sehr schwierig": Schwierigkeit.SCHWER}
GESPURT = re.compile(r"Aktuell\s+(?:sind\s+)?(keine Loipen gespurt|gespurt)\s+in:?\s*(.+?)\s*\(\s*Stand:?\s*([\d.]+)\s*\)", re.S)
LINK = re.compile(r"/winter/langlaufen/loipen-([a-z0-9-]+)")


def parse_gespurt(seite: str) -> dict:
    """{'keine': [Gemeinden] oder None, 'gespurt': [...] oder None, 'stand': 'dd.mm.yyyy' oder None}."""
    text = bereinige_text(" ".join(Selector(seite).xpath("//body//text()").getall())) or ""
    erg: dict = {"keine": None, "gespurt": None, "stand": None}
    for m in GESPURT.finditer(text):
        orte = [o.strip() for o in re.split(r",|\bund\b", m.group(2)) if o.strip()]
        erg["keine" if m.group(1).startswith("keine") else "gespurt"] = orte
        erg["stand"] = m.group(3)
    return erg


def parse_gemeinden(seite: str) -> list[str]:
    """Die Gemeindeseiten der Uebersicht (Reihenfolge der Seite, ohne Wiederholungen)."""
    return list(dict.fromkeys(LINK.findall(seite)))


def parse_touren(seite: str) -> list[dict]:
    sel = Selector(seite)
    touren = []
    for t in sel.css("div.we2p-listing-result"):
        name = bereinige_text(" ".join(t.css("span.we2p-listing-result__title::text").getall()))
        href = t.css("a.we2p-listing-result__title::attr(href)").get() or t.css("a::attr(href)").get()
        spans = [bereinige_text(s) or "" for s in t.css("p.my-1 span.mr-1 > span::text, p.my-1 span.we2p-difficulty-label::text").getall()]
        km = next((parse_zahl(s.replace("km", "")) for s in spans if s.endswith("km")), None)
        schwer = next((SCHWIERIGKEIT[s.lower()] for s in spans if s.lower() in SCHWIERIGKEIT), Schwierigkeit.UNBEKANNT)
        if name and km:
            touren.append({"name": name, "href": href, "laenge": km, "schwierigkeit": schwer})
    return touren


class PfaffenwinkelAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/")
        uebersicht = basis + config.get("pfad", "/winter/langlaufen")
        try:
            seite = fetcher.get(uebersicht)
        except HttpFehler as ex:
            ergebnis.warnungen.append(f"{uebersicht}: {ex}")
            ergebnis.vollstaendig = False
            return ergebnis
        gespurt = parse_gespurt(seite)
        stand = parse_datum(gespurt["stand"]) if gespurt["stand"] else None
        gemeinden = parse_gemeinden(seite)
        if len(gemeinden) < int(config.get("mindestens", 5)):
            ergebnis.warnungen.append(f"Nur {len(gemeinden)} Gemeinden in der Uebersicht, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        orte = config.get("gemeinden", {})
        gesehen: set[str] = set()  # eine Tour kann auf zwei Gemeindeseiten stehen (Anschlussloipe Rottenbuch-Wildsteig)
        for slug in gemeinden:
            fest = orte.get(slug)
            if not fest:  # nicht eingerichtete Gemeinde (z. B. Bad Bayersoien ueber die Ammergauer Alpen)
                continue
            url = f"{basis}/winter/langlaufen/loipen-{slug}"
            try:
                touren = parse_touren(fetcher.get(url))
            except HttpFehler as ex:
                ergebnis.warnungen.append(f"{url}: {ex}")
                ergebnis.vollstaendig = False
                continue
            if not touren:
                ergebnis.warnungen.append(f"{url}: keine Loipen gefunden")
                ergebnis.vollstaendig = False
            for e in touren:
                if e["href"] in gesehen:
                    continue
                gesehen.add(e["href"])
                d = LoipenDaten(source_key=slugify(e["name"]), name=e["name"],
                                source_url=basis + e["href"] if e["href"] and e["href"].startswith("/") else url,
                                gebiet_slug=fest["gebiet"])
                d.laenge_km, d.schwierigkeit = e["laenge"], e["schwierigkeit"]
                name_ort = fest["name"]
                if name_ort in (gespurt["keine"] or []):
                    d.status_rohtext, d.quelle_aktualisiert_at = "keine Loipen gespurt", stand
                elif name_ort in (gespurt["gespurt"] or []):
                    d.status, d.status_rohtext, d.quelle_aktualisiert_at = Status.OFFEN, "gespurt", stand
                d.status_rohtext = d.status_rohtext or "Quelle meldet keinen Zustand"
                d.rohtext = d.status_rohtext
                ergebnis.loipen.append(d)
        return ergebnis
