"""Adapter Waldsportpark Ebersberg: zwei Loipen mit Zustand und Stand (Foerderverein Waldsportpark Ebersberg e.V.).

Befund des Schnappschusses vom 13.12.2026 (tests/fixtures/waldsportpark/2026-12-13/skilanglauf.html, WordPress):
- Die Seite waldsportpark-ebersberg.de/index.php/sportangebot/skilanglauf/ nennt in zwei Ueberschriften "Strecke 1 Loipe
  Ludwigshoehe" und "Strecke 2 Loipe Egglburg" und danach je Loipe einen Textblock mit "Streckenlaenge: 4,5 km",
  "Start: ...", "Streckenbeschreibung" und "Loipenzustand: nicht gespurt (Stand: 18.01.24)".
- Der Zustand wird von Hand gepflegt (Stand Januar 2024 am 13.12.2026, die Saison 2026/27 ist noch nicht eingetragen).
  Der Stand wird als quelle_aktualisiert_at gelesen: ein so alter Eintrag zaehlt nie als aktueller Beleg fuer "offen".
- robots.txt (Yoast) sperrt nichts. Die Seite nennt keine Technik und keine Schwierigkeit; die Koordinaten stehen nur in
  einer eingebetteten Google-Karte und werden nicht gelesen (Lage kommt aus der Konfiguration, Parkplatz-Start).
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import bereinige_text, normiere_zustand, parse_datum, parse_zahl, slugify
from loipen.fetcher import HttpFehler
from loipen.models import Status, Technik

NAME = re.compile(r"Strecke\s*\d+\s*(Loipe\s+.+)", re.I)
BLOCK = re.compile(r"Streckenl[äa]nge:\s*([\d.,]+)\s*km\s*Start:\s*(.+?)\s*Streckenbeschreibung:\s*(.+?)\s*"
                   r"Loipenzustand:\s*(.+?)\s*(?:\(\s*Stand:?\s*([\d.]+)\s*\))?\s*$", re.S)


def parse_seite(seite: str) -> list[dict]:
    """Die Loipen der Seite: Name, Laenge, Start, Zustandstext und Stand (Fehlendes ist None)."""
    sel = Selector(seite)
    namen = [m.group(1).strip() for h in sel.css("h1") if (m := NAME.search(" ".join(h.xpath(".//text()").getall())))]
    bloecke = []
    for p in sel.css("div.x-text"):
        text = bereinige_text(" ".join(p.xpath(".//text()").getall())) or ""
        if "Streckenlänge" in text and "Loipenzustand" in text:
            m = BLOCK.search(text)
            if m:
                bloecke.append({"laenge": parse_zahl(m.group(1)), "start": m.group(2).strip(),
                                "beschreibung": m.group(3).strip(), "zustand": m.group(4).strip(), "stand": m.group(5)})
    return [{"name": n, **b} for n, b in zip(namen, bloecke)]


class WaldsportparkAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config.get("pfad", "/index.php/sportangebot/skilanglauf/")
        try:
            liste = parse_seite(fetcher.get(url))
        except HttpFehler as ex:
            ergebnis.warnungen.append(f"{url}: {ex}")
            ergebnis.vollstaendig = False
            return ergebnis
        if len(liste) < int(config.get("mindestens", 2)):
            ergebnis.warnungen.append(f"Nur {len(liste)} Loipen auf der Seite, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        extra = config.get("loipen", {})
        for e in liste:
            fest = extra.get(slugify(e["name"]), {})
            d = LoipenDaten(source_key=slugify(e["name"]), name=e["name"], source_url=url,
                            gebiet_slug=config["default_gebiet"])
            d.laenge_km = e["laenge"]
            d.startpunkt = e["start"]
            d.lat, d.lon = fest.get("lat"), fest.get("lon")
            d.rundkurs = fest.get("rundkurs")
            if "technik" in fest:
                d.technik = Technik(fest["technik"])
            if re.fullmatch(r"(frisch )?gespurt", e["zustand"].strip(), re.I):  # die Seite sagt nur "gespurt"/"nicht gespurt"
                d.status, unbekannt = Status.OFFEN, False
            else:
                d.status, unbekannt = normiere_zustand(e["zustand"])
            if unbekannt:
                d.unbekannte_begriffe.append(("status", e["zustand"]))
            d.status_rohtext = e["zustand"]
            d.quelle_aktualisiert_at = parse_datum(e["stand"]) if e["stand"] else None
            d.rohtext = f"{e['zustand']} (Stand: {e['stand']})" if e["stand"] else e["zustand"]
            ergebnis.loipen.append(d)
        return ergebnis
