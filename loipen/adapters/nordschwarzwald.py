"""Adapter fuer den Nordschwarzwald (P49): Loipenportal Nordschwarzwald und Loipenfoerderverein Freudenstadt.

Befund der Schnappschuesse vom 2.12.2026 (tests/fixtures/recherche-2026-12-02/bw/):
- loipenportal.de/nordschwarzwald (Stiftung Sicherheit im Skisport, Pflege durch Kommunen und Vereine) liefert
  60 Eintraege als HTML (kein Skript noetig). Je Loipe ein div.track mit data-Attributen: data-sid (stabile Nummer),
  data-status (-1 = geschlossen, 0 = unbekannt, 1 = geoeffnet), data-lastset (Stand der Meldung), data-laenge (Meter),
  data-schwierigkeit. Der Ort steht in h5.th5, die Technik als Klasse des div.icon_technik
  (<schwierigkeit>_<technik>, z. B. mittel_klassisch, fernloipe_klassisch, mittel_skating); eine Loipe fuer beide
  Techniken hat zwei dieser Symbole (Familien-Loipe, 23.12.2026). Die Attribute
  data-klassisch/data-skating stehen bei "unbekannt" immer auf 1 und taugen nicht. Verbindungsstuecke
  ("Verbindung A - B", je Richtung ein Eintrag) sind keine Loipen und werden ueber config["ueberspringen"] ausgelassen.
- freudenstadt-loipen.de (Loipenfoerderverein Freudenstadt und Umgebung e.V.) ist eine Tabelle: Loipe, Zustand als
  Bild (alt = "geschlossen"), "zuletzt praepariert", Technik als Bilder (alt = klassisch/skating), Laenge ("2.3 km").
  Kopf: "Letzte Aktualisierung : 29.11.2026 10:35:00" und "Schneehoehe : 0 cm".
Keine Koordinaten. Dieselben Loipen stehen auf beiden Seiten (Kniebis, Zollstock); Dubletten erkennt der Generator
am Namen im selben Gebiet (D15), darum hat der Verein Rang 2 und das Portal Rang 3.
"""

import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.loipenportal_strecke import hole_strecken
from loipen.adapters.normalisierung import normiere_schwierigkeit, normiere_zustand, parse_datum, parse_zahl
from loipen.models import Status, Technik

# Wortlaut des Loipenportals (Tooltip am Status-Symbol), den die allgemeine Tabelle nicht kennt
PORTAL_STATUS = {"loipe geschlossen": Status.GESCHLOSSEN, "status unbekannt": Status.UNBEKANNT,
                 "loipe geöffnet": Status.OFFEN}


def _technik_aus(text: str) -> Technik:
    t = text.lower()
    klassisch, skating = "klassisch" in t, "skating" in t
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


class LoipenportalNordschwarzwaldAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        html = fetcher.get(url)
        sel = Selector(html)
        strecken, warnung = hole_strecken(fetcher, url, html)
        if warnung:
            ergebnis.warnungen.append(warnung)
        gebiet_map = config.get("gebiet_map", {})
        ueberspringen = tuple(config.get("ueberspringen", []))
        for el in sel.css("div.track"):
            a = el.attrib
            name = " ".join(el.css("span.track-title a::text").get(default="").split())
            if not name or name.startswith(ueberspringen):
                continue
            ort = " ".join(el.css("h5.th5::text").get(default="").split())
            gebiet = gebiet_map.get(ort)
            if gebiet is None:
                ergebnis.warnungen.append(f"gebiet_map: Ort '{ort}' ({name}) fehlt")
                gebiet = config["default_gebiet"]
            d = LoipenDaten(source_key=f"loipenportal-{a.get('data-sid') or name}", name=name, source_url=url,
                            gebiet_slug=gebiet)
            roh = " ".join(el.css("span.track-icon img::attr(title)").get(default="").split())
            if roh.lower() in PORTAL_STATUS:
                d.status = PORTAL_STATUS[roh.lower()]
            else:
                d.status, bekannt = normiere_zustand(roh)
                if not bekannt:
                    d.unbekannte_begriffe.append(("status", roh))
            d.status_rohtext = roh or None
            meter = parse_zahl(a.get("data-laenge"))
            d.laenge_km = round(meter / 1000, 1) if meter else None
            klassen = [k.replace("icon_technik", "").strip() for k in el.css("div.icon_technik::attr(class)").getall()]
            klasse = " ".join(klassen)
            grad = klasse.partition("_")[0]
            d.technik = _technik_aus(klasse)
            d.schwierigkeit, bekannt = normiere_schwierigkeit(grad)
            if not bekannt and grad not in ("verbindung", "fernloipe", ""):
                d.unbekannte_begriffe.append(("schwierigkeit", grad))
            if d.status != Status.UNBEKANNT and a.get("data-lastset"):
                d.quelle_aktualisiert_at = parse_datum(a["data-lastset"])
            d.rohtext = f"{roh}; {klasse}"
            d.verlauf = strecken.get(a.get("data-sid"))
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen gefunden, Seitenaufbau geaendert?")
        return ergebnis


class FreudenstadtLoipenAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config.get("pfad", "/")
        html = fetcher.get(url)
        sel = Selector(html)
        stand = parse_datum(" ".join(sel.xpath("//b[contains(., 'Letzte Aktualisierung')]/following-sibling::text()[1]")
                                     .get(default="").split()))
        schnee = parse_zahl(sel.xpath("//b[contains(., 'Schneeh')]/following-sibling::text()[1]").get())
        for zeile in sel.css("tbody tr"):
            zellen = zeile.css("td")
            if len(zellen) < 5:
                continue
            name = " ".join(zellen[0].xpath("string(.)").get(default="").split())
            if not name:
                continue
            href = zeile.xpath(".//a[@href and not(contains(@href, '.pdf'))]/@href").get()
            d = LoipenDaten(source_key=f"freudenstadt-{(href or name).rsplit('/', 1)[-1]}", name=name,
                            source_url=urljoin(url, href) if href else url, gebiet_slug=config["default_gebiet"])
            roh = zellen[1].css("img::attr(alt)").get(default="").strip() or zellen[1].xpath("string(.)").get(default="").strip()
            d.status, bekannt = normiere_zustand(roh)
            if not bekannt:
                d.unbekannte_begriffe.append(("status", roh))
            d.status_rohtext = roh or None
            d.technik = _technik_aus(" ".join(zellen[3].css("img::attr(alt)").getall()))
            km = re.search(r"(\d+(?:[.,]\d+)?)\s*km", zellen[4].xpath("string(.)").get(default=""))
            d.laenge_km = float(km.group(1).replace(",", ".")) if km else None  # "2.3 km" mit Punkt als Dezimalzeichen
            d.quelle_aktualisiert_at = stand
            d.schneehoehe_cm = int(schnee) if schnee is not None else None
            d.rohtext = f"{roh}; praepariert: {' '.join(zellen[2].xpath('string(.)').get(default='').split())}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipenzeilen gefunden, Seitenaufbau geaendert?")
        return ergebnis
