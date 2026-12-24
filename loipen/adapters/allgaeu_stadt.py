"""Loipenberichte der Staedte Kempten und Leutkirch (Allgaeu-Nachtrag 30.11.2026, nur Test).

Befund (Schnappschuesse vom 30.11.2026, tests/fixtures/kempten und leutkirch):
- Kempten (kempten.de/loipen-531.html): Seite der Stadt "Loipen in Kempten und Umgebung" mit je Loipe einem Absatz
  "Loipe <Name>", dann "Tour ist gespurt: Ja|Nein", Startpunkt, Parkmoeglichkeit, "Laenge der Tour: 5,26 Kilometer"
  und Hoehendifferenz. Der Betriebshof aktualisiert den Status donnerstags. Kein Stand je Loipe.
- Leutkirch (leutkirch.de/de/Urlaub/Natur-Bewegung/Langlaufen/Loipenbericht): Tabelle je Ortsteil (th-Zeile mit
  Ortsteil, Laufstil, "gespurt am", Zustand), je Loipe und Technik eine Zeile; Datum und Zustand (++, +, 0, -)
  tragen die ehrenamtlichen Loipenbetreuer ein. Leere Felder = nicht gespurt. Silbentrennzeichen (U+00AD) im Text.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import parse_datum, parse_zahl, slugify
from loipen.models import Status, Technik

_SHY = "­"


def _text(sel) -> str:
    t = " ".join(sel.xpath(".//text()").getall()).replace(_SHY, "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()


class KemptenAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        for strong in sel.xpath("//div[contains(@class,'sk-long-content')]//p/strong[starts-with(normalize-space(), 'Loipe ')]"):
            name = _text(strong).removeprefix("Loipe ").strip()
            # Absaetze bis zur naechsten Loipe
            absaetze = []
            for p in strong.xpath("../following-sibling::p"):
                if p.xpath("./strong[starts-with(normalize-space(), 'Loipe ')]"):
                    break
                absaetze.append(_text(p))
            block = " | ".join(a for a in absaetze if a)
            gespurt = re.search(r"Tour ist gespurt:\s*(\w+)", block)
            roh = gespurt.group(1) if gespurt else ""
            d = LoipenDaten(source_key=slugify(name), name=name, source_url=url, gebiet_slug=config["default_gebiet"])
            d.status_rohtext = roh or None
            if roh.lower() == "ja":
                d.status = Status.OFFEN
            elif roh.lower() == "nein":
                d.status = Status.GESCHLOSSEN
            elif roh:
                d.unbekannte_begriffe.append(("status", roh))
            laenge = re.search(r"L(?:ä|ae)nge der Tour:\s*([\d.,]+)\s*Kilometer", block)
            d.laenge_km = parse_zahl(laenge.group(1)) if laenge else None
            start = re.search(r"Startpunkt:\s*(.+?)(?:\s*\|\s*|$)", block)
            d.startpunkt = start.group(1).strip() if start else None
            d.technik = Technik.SKATING if "skating" in name.lower() else Technik.UNBEKANNT
            d.rohtext = block
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen auf der Kemptener Loipenseite gefunden, Seitenaufbau geaendert?")
        return ergebnis


_ZUSTAND = {"++": "sehr gut", "+": "gut", "0": "befriedigend", "-": "schlecht"}


class LeutkirchAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        ortsteil = ""
        gesehen: set[str] = set()
        for tr in sel.xpath("//table//tr"):
            ths = tr.xpath("./th[contains(@class,'headlineCell')]")
            if ths:
                ortsteil = _text(ths[0])
                continue
            tds = tr.xpath("./td")
            if len(tds) != 4 or tds[0].attrib.get("class") == "infoCell":
                continue
            name = _text(tds[0])
            technik = _technik(_text(tds[1]))
            datum_text, zustand = _text(tds[2]), _text(tds[3])
            gespurt_am = parse_datum(datum_text)
            if re.match(r"(?i)flutlichtangebot", name):
                continue
            schluessel = slugify(f"{ortsteil}-{name}")
            if schluessel in gesehen:
                # zweite Zeile derselben Loipe in der anderen Technik (Klassisch / Skating)
                vorher = next(x for x in ergebnis.loipen if x.source_key == schluessel)
                if vorher.technik != technik and technik != Technik.UNBEKANNT:
                    vorher.technik = Technik.BEIDES
                    vorher.rohtext += f" | {technik.value}"
                continue
            gesehen.add(schluessel)
            d = LoipenDaten(source_key=schluessel, name=name, source_url=url, gebiet_slug=config["default_gebiet"])
            d.technik = technik
            d.startpunkt = ortsteil or None
            d.quelle_aktualisiert_at = gespurt_am
            d.stand_ist_spurung = True
            km = re.search(r"([\d,.]+)\s*Ki\s*lo\s*meter|([\d,.]+)\s*km", name.replace(" ", " "))
            d.laenge_km = parse_zahl(next(g for g in km.groups() if g)) if km else None
            if gespurt_am is None:
                d.status = Status.GESCHLOSSEN
                d.status_rohtext = "kein Spurdatum"
            elif zustand == "-":
                d.status, d.status_rohtext = Status.EINGESCHRAENKT, "schlecht"
            else:
                d.status = Status.OFFEN
                d.status_rohtext = _ZUSTAND.get(zustand, zustand or None)
                if zustand and zustand not in _ZUSTAND:
                    d.unbekannte_begriffe.append(("status", zustand))
            d.rohtext = f"{ortsteil}; {name}; {technik.value}; gespurt am {datum_text}; Zustand {zustand}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen im Leutkircher Loipenbericht gefunden, Seitenaufbau geaendert?")
        return ergebnis


def _technik(text: str) -> Technik:
    t = text.lower()
    kl, sk = "klassisch" in t, "skating" in t
    return Technik.BEIDES if kl and sk else Technik.KLASSISCH if kl else Technik.SKATING if sk else Technik.UNBEKANNT
