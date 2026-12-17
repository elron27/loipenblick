"""Adapter fuer die Loipenliste auf chiemsee-chiemgau.info (Chiemgau Tourismus, TYPO3).

Befund der Schnappschuesse vom 17.12.2026 (tests/fixtures/chiemgau-web/2026-12-17/): /alle-loipen liefert in 8 Seiten
(?page=n) zusammen 79 Loipen als normales HTML (article.listItem-tour). Je Loipe stehen dort Name, Schwierigkeit, Status
("praepariert", "nicht praepariert", "Bedingt nutzbar" oder leer), Laenge, Hoehenmeter, Dauer, Startkoordinate und der
Streckenverlauf (data-kml). Den Ort (Reit im Winkl, Ruhpolding ...) zeigt nur die Detailseite, die darum je Loipe einmal
gelesen wird (li.tourData__infos__list__item: Status, Startpunkt, Ort). Der Status steht fest im HTML, es gibt keinen
Nachladeaufruf; robots.txt sperrt nur /typo3/, /typo3conf/ und /*?id=*. Einen Zeitstempel fuer den Status gibt es nicht.
Die Chiemgau GmbH erlaubte am 08.12.2026 die Nutzung nur nicht kommerziell (docs/erlaubnisse/chiemgau-2026-12-08.md).
"""

import json
import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit, normiere_zustand, parse_zahl
from loipen.fetcher import HttpFehler
from loipen.models import Technik


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


def parse_detail(seite: str) -> dict[str, str]:
    """Felder der Kennzahlenliste einer Detailseite: {"Status": ..., "Startpunkt": ..., "Ort": ...}."""
    sel = Selector(text=seite)
    felder: dict[str, str] = {}
    for li in sel.css("li.tourData__infos__list__item"):
        name = _text(li.css(".tourData__infos__list__item__deko"))
        wert = _text(li.css(".tourData__infos__list__item__label"))
        if name and wert:
            felder[name] = wert
    return felder


def _verlauf(roh: str | None) -> list[tuple[float, float]] | None:
    try:
        punkte = [(float(a), float(b)) for a, b in json.loads(roh or "[]")]
    except (ValueError, TypeError):
        return None
    return punkte if len(punkte) >= 2 else None


class ChiemgauWebAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/") + config["pfad"]
        orte = config["gebiet_map"]
        gesehen: set[str] = set()
        hoechstens = int(config.get("seiten", 8)) + 12  # Sicherung gegen Endlosschleifen; gelesen wird bis zur ersten leeren Seite
        for n in range(1, hoechstens + 1):
            url = basis if n == 1 else f"{basis}?page={n}"
            try:
                sel = Selector(text=fetcher.get(url))
            except HttpFehler as e:
                if n > int(config.get("seiten", 8)):
                    break  # hinter den bekannten Seiten darf eine Seite fehlen
                ergebnis.warnungen.append(f"Seite {n} nicht gelesen: {e}")
                ergebnis.vollstaendig = False
                continue
            artikel = sel.css("article.listItem-tour")
            if not artikel:
                break
            if n == hoechstens:
                ergebnis.warnungen.append(f"Seite {n} hat noch Loipen, weitere Seiten werden nicht gelesen")
                ergebnis.vollstaendig = False
            elif n > int(config.get("seiten", 8)):
                ergebnis.warnungen.append(f"Mehr Seiten als erwartet (Seite {n}), Konfiguration 'seiten' anpassen")
            for a in artikel:
                href = a.css("a.buttonstyle__fakelink::attr(href)").get() or ""
                name = re.sub(r"\s*\|.*$", "", _text(a.css("h3")))
                if not href or not name or href in gesehen:
                    continue
                gesehen.add(href)
                d = LoipenDaten(
                    source_key="chiemgau-web-" + href.strip("/"),
                    name=name,
                    source_url=urljoin(basis, href),
                    gebiet_slug=config["default_gebiet"],
                )
                d.schwierigkeit, _ = normiere_schwierigkeit(re.sub(r"\s*\(.*\)", "", _text(a.css(".listItem__text__difficulty"))))
                d.technik = Technik.UNBEKANNT
                zeilen = [_text(li) for li in a.css("li.listItem__tourData__item")]
                km = next((z for z in zeilen if z.endswith("km")), None)
                d.laenge_km = parse_zahl(km)
                roh_status = _text(a.css(".listItem__text__snowReportCondition"))
                try:
                    lat, lon = float(a.attrib["data-lat"]), float(a.attrib["data-lng"])
                    d.lat, d.lon = lat, lon
                except (KeyError, ValueError):
                    pass
                d.verlauf = _verlauf(a.attrib.get("data-kml"))
                try:
                    felder = parse_detail(fetcher.get(d.source_url))
                except HttpFehler as e:
                    ergebnis.warnungen.append(f"Detailseite {name} nicht gelesen: {e}")
                    ergebnis.vollstaendig = False
                    felder = {}
                roh_status = roh_status or felder.get("Status", "")
                ort = felder.get("Ort")
                gebiet = orte.get(ort) if ort else None
                if gebiet is None:
                    # Ohne gelesenen Ort wuerde die Loipe ins Standardgebiet wandern (ablauf.py setzt das Gebiet je Lauf neu)
                    grund = f"Ort '{ort}' ohne Gebiet in der Konfiguration" if ort else "Ort auf der Detailseite nicht gefunden"
                    ergebnis.warnungen.append(f"{name}: {grund}, uebersprungen")
                    ergebnis.vollstaendig = False
                    continue
                d.gebiet_slug = gebiet
                d.startpunkt = felder.get("Startpunkt")
                if roh_status:
                    d.status, bekannt = normiere_zustand(roh_status)
                    d.status_rohtext = roh_status
                    if not bekannt:
                        d.unbekannte_begriffe.append(("status", roh_status))
                d.rohtext = " | ".join([name, roh_status or "ohne Status", *zeilen])
                ergebnis.loipen.append(d)
        if len(ergebnis.loipen) < config.get("mindestens", 40):
            ergebnis.warnungen.append(f"Nur {len(ergebnis.loipen)} Loipen gefunden, Seitenaufbau geaendert?")
        return ergebnis
