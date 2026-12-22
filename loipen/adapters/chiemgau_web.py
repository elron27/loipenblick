"""Adapter fuer die Loipenliste auf chiemsee-chiemgau.info (Chiemgau Tourismus, TYPO3).

Befund der Schnappschuesse vom 17.12.2026 (tests/fixtures/chiemgau-web/2026-12-17/): /alle-loipen liefert in 8 Seiten
(?page=n) zusammen 79 Loipen als normales HTML (article.listItem-tour). Je Loipe stehen dort Name, Schwierigkeit, Status
("praepariert", "nicht praepariert", "Bedingt nutzbar" oder leer), Laenge, Hoehenmeter, Dauer, Startkoordinate und der
Streckenverlauf (data-kml). Den Ort (Reit im Winkl, Ruhpolding ...) zeigt nur die Detailseite, die darum je Loipe einmal
gelesen wird (li.tourData__infos__list__item: Status, Startpunkt, Ort). Der Status steht fest im HTML, es gibt keinen
Nachladeaufruf; robots.txt sperrt nur /typo3/, /typo3conf/ und /*?id=*. Einen Zeitstempel fuer den Status gibt es nicht.
Die Technik steht nicht in den Kennzahlen, sondern im Untertitel der Detailseite ("Klassisch/Skating • ..."), im Namen
oder in der Beschreibung ("Daten der Tour: ... - klassisch/Skating"), dort auch die Beleuchtung (Befund vom 22.12.2026).
Die Chiemgau GmbH erlaubte am 08.12.2026 die Nutzung nur nicht kommerziell (docs/erlaubnisse/chiemgau-2026-12-08.md).
"""

import json
import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import nennt_beleuchtung, normiere_schwierigkeit, normiere_zustand, parse_zahl
from loipen.fetcher import HttpFehler
from loipen.models import Technik


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


_STIL = r"(?:klassi(?:sch|k)\w*|skating)"
_BEIDE = re.compile(rf"{_STIL}(?:\W+(?:und|oder|als|auch|im|eine|stil))*\W+{_STIL}", re.I)
_FREMD = re.compile(r"\b(?:anschluss|verbindung zu|loipennetz)", re.I)   # Satz ueber andere Loipen
_DATENZEILE = re.compile(r"(?:Daten der Tou\s?r|Technik):(.{0,120}?)(?:Beschreibung|$)", re.I)


def _nennt(text: str) -> Technik:
    t = re.sub(r"\b(?:kein|nicht|ohne)\w*\s+(?:klassi\w*|skating\w*)", "", text.lower())
    klassisch, skating = "klassisch" in t or "klassik" in t, "skating" in t
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


def technik_aus(untertitel: str, name: str, beschreibung: str) -> Technik:
    """Technik aus den Texten der Detailseite, die genaueste Stelle zuerst. Im Fliesstext zaehlt nur eine Aussage ueber
    die Loipe selbst ("im klassischen oder Skating-Stil"), nicht jede Erwaehnung ("Anschluss an die Skating-Rundloipe")."""
    zeile = _DATENZEILE.search(beschreibung)
    for text in (untertitel, name, zeile.group(1) if zeile else ""):
        if (technik := _nennt(text)) != Technik.UNBEKANNT:
            return technik
    for satz in re.split(r"(?<=[.!?])\s", beschreibung):
        if not _FREMD.search(satz) and any(_nennt(m.group(0)) == Technik.BEIDES for m in _BEIDE.finditer(satz)):
            return Technik.BEIDES
    if "im klassischen stil" in beschreibung.lower() and "skating" not in beschreibung.lower():
        return Technik.KLASSISCH
    return Technik.UNBEKANNT


def parse_texte(seite: str) -> tuple[str, str]:
    """(Untertitel, Beschreibung) einer Detailseite."""
    sel = Selector(text=seite)
    return _text(sel.css(".hero__article__text p")), _text(sel.css("article.tourData__text__article .textBlock__wrap"))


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
                    detail = fetcher.get(d.source_url)
                    felder = parse_detail(detail)
                except HttpFehler as e:
                    ergebnis.warnungen.append(f"Detailseite {name} nicht gelesen: {e}")
                    ergebnis.vollstaendig = False
                    detail, felder = "", {}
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
                untertitel, beschreibung = parse_texte(detail)
                d.technik = technik_aus(untertitel, _text(a.css("h3")), beschreibung)
                if "nachtloipe" in name.lower() or "flutlicht" in name.lower() or nennt_beleuchtung(f"{untertitel}. {beschreibung}"):
                    d.nachtloipe = True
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
