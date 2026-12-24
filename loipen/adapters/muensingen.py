"""Adapter fuer Muensingen und Umgebung (Schwaebische Alb): Loipenliste und Status von muensingen.com (toubiz-Tourenportal).

Befund der Schnappschuesse vom 10.12.2026 (tests/fixtures/muensingen/2026-12-10/): /aktivitaeten/winter/langlaufloipen-1
liefert 2 Seiten (?page=n) mit zusammen 22 Loipen als HTML (a.tb-teaser wie beim Hochschwarzwald: Link /tour/<name>-<id>,
Name "Ort: Loipe", Schwierigkeit, Laenge). Den Zustand zeigt nur die Detailseite: im eingebetteten JSON steht je Loipe
`"status":"open"|"closed"|"none"` (auf der Seite als Schild "Aktuell gesperrt"/"Offen"), ausserdem Lage, Laenge in Metern und
der hoechste Punkt. Einen Zeitstempel fuer den Zustand gibt es nicht, `quelle_aktualisiert_at` bleibt leer.
Die Seite hat je Loipe eine eigene Detailseite, also 22 Abrufe je Lauf (mit Pause im Fetcher); robots.txt sperrt nur /neos/.
Die Seite hat zwei Listen, "Klassische Langlaufloipen" und "Skating-Loipen"; sechs Loipen stehen in beiden (22.12.2026).
GPX (15.12.2026): 21 der 22 Detailseiten nennen im eingebetteten JSON eine GPX-Datei (mein.toubiz.de/api/v1/file/.../view,
robots.txt sperrt dort nur /storage/); sie liefert den Streckenverlauf, Quelle bleibt muensingen.com (nur_test).
"""

import json
import re
from datetime import datetime, timezone
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit
from loipen.fetcher import HttpFehler, RobotsVerbot
from loipen.models import Status, Technik

STATUS = {"open": Status.OFFEN, "closed": Status.GESCHLOSSEN, "none": Status.UNBEKANNT}
STATUS_FELD = re.compile(r'"status":"(\w+)"')
LAGE = re.compile(r'"(?:longitude|latitude)":(-?[\d.]+),"(?:longitude|latitude)":(-?[\d.]+)')
LAGE_LON_ZUERST = re.compile(r'"longitude":(-?[\d.]+),"latitude":(-?[\d.]+)')
DISTANZ = re.compile(r'"trackInformation":\{"distance":(\d+)')
GPX_DATEI = re.compile(r'"trackInformation":\{.*?"file":\{"id":"[^"]+","name":"[^"]*\.gpx","description":"[^"]*","url":"([^"]+)"', re.S)
HOECHSTER = re.compile(r'"highestPoint":(\d+)')
# 11.12.2026: `status` ist in toubiz ein von Hand gesetztes Feld ohne Zeitstempel und stand bei Muensingen auf "open",
# waehrend `currentInformation` "Schneehoehe: 0 cm Stand: 07.01.2025" nannte. Dieser Stand ist der einzige Beleg.
AKTUELL = re.compile(r'"currentInformation":"((?:[^"\\]|\\.)*)"')
STAND = re.compile(r"Stand:?\s*(\d{1,2})\.(\d{1,2})\.(\d{4})")
SCHNEE = re.compile(r"Schnee\w*:?\s*(\d+)\s*cm")


def jetzt_utc() -> datetime:
    return datetime.now(timezone.utc)


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


def techniken(seiten: list[Selector]) -> dict[str, Technik]:
    """{Link der Detailseite: Technik} aus den Listen "Klassische Langlaufloipen" und "Skating-Loipen" aller Seiten."""
    listen: dict[str, set[str]] = {}
    for sel in seiten:
        for a in sel.css("a.tb-teaser"):
            titel = _text(a.xpath("(preceding::h2[contains(@class, 'c-intro__title')])[last()]")).lower()
            stil = "klassisch" if titel.startswith("klassische") else "skating" if titel.startswith("skating") else None
            if stil:
                listen.setdefault(a.attrib.get("href", ""), set()).add(stil)
    return {href: Technik.BEIDES if len(stile) == 2 else Technik(stile.pop()) for href, stile in listen.items()}


def parse_detail(seite: str) -> dict:
    """Status (open/closed/none), Lage, Laenge in m und hoechster Punkt aus einer Detailseite; Fehlendes fehlt im Ergebnis."""
    d: dict = {}
    treffer = STATUS_FELD.findall(seite)
    if treffer:
        d["status"] = treffer[0]
        d["status_anzahl"] = len(treffer)
    m = LAGE_LON_ZUERST.search(seite)
    if m:
        d["lon"], d["lat"] = float(m.group(1)), float(m.group(2))
    m = DISTANZ.search(seite)
    if m:
        d["laenge_m"] = int(m.group(1))
    m = GPX_DATEI.search(seite)
    if m:
        d["gpx_url"] = json.loads('"' + m.group(1) + '"')
    m = HOECHSTER.search(seite)
    if m:
        d["hoechster_punkt_m"] = int(m.group(1))
    m = AKTUELL.search(seite)
    if m:
        try:
            text = re.sub(r"<[^>]+>", " ", json.loads('"' + m.group(1) + '"'))
        except ValueError:
            text = ""
        st = STAND.search(text)
        if st:
            try:
                d["stand"] = datetime(int(st.group(3)), int(st.group(2)), int(st.group(1)), 12, tzinfo=timezone.utc)
            except ValueError:
                pass
        sc = SCHNEE.search(text)
        if sc:
            d["schnee_cm"] = int(sc.group(1))
    return d


class MuensingenAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/") + config["pfad"]
        orte = config["gebiet_map"]  # Namenspraefix vor dem Doppelpunkt -> Gebiets-Slug
        gesehen: set[str] = set()
        seiten: list[Selector] = []
        nach_link: dict[str, LoipenDaten] = {}
        for n in range(1, int(config.get("seiten", 2)) + 1):
            url = basis if n == 1 else f"{basis}?page={n}"
            try:
                sel = Selector(fetcher.get(url))
            except HttpFehler as e:
                ergebnis.warnungen.append(f"Seite {n} nicht gelesen: {e}")
                ergebnis.vollstaendig = False
                continue
            seiten.append(sel)
            for a in sel.css("a.tb-teaser"):
                href = a.attrib.get("href", "")
                name = _text(a.css(".tb-teaser__title"))
                if not name or href in gesehen:
                    continue
                gesehen.add(href)
                ort = name.split(":", 1)[0].strip()
                gebiet = orte.get(ort)
                if gebiet is None:
                    ergebnis.warnungen.append(f"Ort '{ort}' ({name}) ohne Gebiet in der Konfiguration, uebersprungen")
                    continue
                schluessel = href.rstrip("/").rsplit("/", 1)[-1]
                d = LoipenDaten(source_key=f"muensingen-{schluessel}", name=name, source_url=urljoin(basis, href), gebiet_slug=gebiet)
                d.schwierigkeit, _ = normiere_schwierigkeit(_text(a.css(".tb-teaser__difficulty-wrapper")))
                facetten = [_text(f) for f in a.css(".tb-teaser-facet__label")]
                km = next((re.match(r"(\d+(?:[.,]\d+)?)\s*km", f) for f in facetten if f.endswith("km")), None)
                d.laenge_km = float(km.group(1).replace(",", ".")) if km else None
                nach_link[href] = d
                d.rohtext = " | ".join(facetten)
                try:
                    det = parse_detail(fetcher.get(d.source_url))
                except HttpFehler as e:
                    ergebnis.warnungen.append(f"Detailseite {name} nicht gelesen: {e}")
                    ergebnis.vollstaendig = False
                    ergebnis.loipen.append(d)
                    continue
                roh = det.get("status")
                if roh is None or det.get("status_anzahl", 1) != 1:
                    ergebnis.warnungen.append(f"Status bei {name} nicht eindeutig gefunden (Seitenaufbau geaendert?)")
                else:
                    d.status = STATUS.get(roh, Status.UNBEKANNT)
                    d.status_rohtext = roh
                    if roh not in STATUS:
                        d.unbekannte_begriffe.append(("status", roh))
                if "stand" in det:
                    d.quelle_aktualisiert_at = det["stand"]
                    if det.get("schnee_cm") is not None and (jetzt_utc() - det["stand"]).days <= 7:
                        d.schneehoehe_cm = det["schnee_cm"]
                if "lat" in det:
                    d.lat, d.lon = det["lat"], det["lon"]
                if det.get("gpx_url"):
                    # Stand 15.12.2026: die Seite bietet je Loipe die GPX-Datei zum Download an (der Datei-Host kann sie per robots.txt sperren, dann ohne Verlauf)
                    try:
                        from loipen.gpx import lies_gpx  # lokal: loipen.gpx zieht loipen.osm und damit die Adapter
                        punkte = lies_gpx(fetcher.get_bytes(det["gpx_url"]).decode("utf-8", "replace"))
                        d.verlauf = [(p[0], p[1]) for p in punkte] if len(punkte) >= 2 else None
                    except (HttpFehler, RobotsVerbot) as e:
                        # RobotsVerbot (24.12.2026, mein.toubiz.de): Datei nicht abrufen, Zustaende bleiben nutzbar
                        ergebnis.warnungen.append(f"GPX {name} nicht gelesen: {e}")
                if "hoechster_punkt_m" in det:
                    d.stammdaten["hoechster_punkt_m"] = det["hoechster_punkt_m"]
                ergebnis.loipen.append(d)
        # Fehlt eine Listenseite, koennte eine Loipe aus beiden Listen faelschlich als nur klassisch gelten
        for href, technik in (techniken(seiten) if len(seiten) == int(config.get("seiten", 2)) else {}).items():
            if href in nach_link:
                nach_link[href].technik = technik
        if len(ergebnis.loipen) < config.get("mindestens", 15):
            ergebnis.warnungen.append(f"Nur {len(ergebnis.loipen)} Loipen gefunden, Seitenaufbau geaendert?")
        return ergebnis
