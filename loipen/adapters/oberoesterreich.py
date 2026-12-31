"""Adapter oberoesterreich: Loipengebiete auf oberoesterreich.at (Oberoesterreich Tourismus, tourdata) (P82, 24.12.2026).

Befund der Schnappschuesse vom 24.12.2026 (tests/fixtures/oberoesterreich/2026-12-24/<id>.html):
- Je Loipengebiet eine Seite /oesterreich-poi/detail/<id>/<name>.html mit dem Abschnitt "Loipenbericht" (Zeilen aus zwei Spalten:
  "Bericht vom:", "Loipen in Betrieb:" ja/nein, "Gespurte Loipen Klassisch:"/"Skating:" in km, "Schneehoehe:") und dem Abschnitt
  "Loipen" mit den Loipen des Gebiets. Laeuft eine Loipe, traegt sie das Schild "in Betrieb"; sonst fehlt das Schild.
- Viele Gebiete haben "Loipen in Betrieb: nein" ohne "Bericht vom". Sie gelten seit 31.12.2026 (Stefan) als geschlossen ohne
  Datum; liegen an der Schneestation mindestens 10 cm, zeigt die Seite sie wieder als unbekannt (config geschlossen_ohne_stand,
  D19 AK 15), denn dann kann die Meldung vom letzten Winter sein. Mit Bericht aus diesem Winter gilt: "nein" = alle geschlossen; "ja" mit Schildern = Loipen ohne
  Schild geschlossen; "ja" ohne jedes Schild = nur bei einer einzigen Loipe offen, sonst unbekannt (welche laeuft, fehlt).
- Offen zaehlt nur mit einem Bericht der letzten 7 Tage (BELEG_STAND_TAGE), auch bei Schild; Schneehoehe und gespurte km eines
  aelteren Berichts werden nicht uebernommen, sonst gaelten sie in ablauf.hat_beleg als Beleg von heute.
- Gebiete ohne Loipenliste (config ohne_liste: true) ergeben eine Zeile fuer das Loipennetz. Fehlt die Liste sonst, hat sich
  die Seite geaendert: Warnung statt Sammelzeile.
- Laenge, Schwierigkeit, Technik und Koordinate des Starts stehen auf den Seiten /oesterreich-tour/detail/<id>/. Sie aendern sich selten und kommen
  aus config/oberoesterreich-loipen.yaml (scripts/oberoesterreich_loipen.py), damit ein Lauf nicht 200 Seiten mehr abruft.
- robots.txt (24.12.2026) sperrt */poi/detail/ und *index.php*, nicht /oesterreich-poi/detail/; Crawl-delay 5. Die Seiten stehen in
  der Sitemap. Die Suchliste laeuft ueber index.php und wird nicht abgerufen; die Gebiete stehen deshalb in config["orte"].
"""

import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import parse_zahl
from loipen.adapters.salzburgerland_orte import tag
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from loipen.plausibel import winterbeginn

WIEN = ZoneInfo("Europe/Vienna")
TOUR = re.compile(r"/oesterreich-tour/detail/(\d+)/")
STAMMDATEN = "oberoesterreich-loipen.yaml"
IN_BETRIEB = "in Betrieb"
FRISCH = timedelta(days=8)  # "Bericht vom" nennt nur den Tag (0 Uhr): 7 volle Tage danach gelten noch


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def bericht(sel: Selector) -> dict[str, str]:
    """Zeilen des Abschnitts Loipenbericht: {"Bericht vom": "22.12.2026", ...}."""
    zeilen = {}
    for r in sel.xpath("//div[@id='ttgCollapseLoipenbericht']//div[contains(concat(' ', @class, ' '), ' row ')]"):
        spalten = [_text(s) for s in r.xpath("./div")]
        if len(spalten) == 2:
            zeilen[spalten[0].rstrip(":")] = spalten[1]
    return zeilen


def loipenliste(sel: Selector) -> list[dict]:
    """Loipen des Gebiets: id, name, url und Schild ("in Betrieb" oder leer)."""
    liste = []
    for e in sel.xpath("//div[@id='ttgCollapseLoipen']").css(".ttg-carousel-item"):
        url = e.xpath(".//a/@href").get() or ""
        m = TOUR.search(url)
        name = _text(e.css(".ttg-carousel-firstline"))
        if m and name:
            liste.append({"id": m[1], "name": name, "url": url, "schild": _text(e.css(".badge"))})
    return liste


def ist_frisch(stand: datetime | None, jetzt: datetime) -> bool:
    return stand is not None and jetzt - stand < FRISCH


def zustand(schild: str, zeilen: dict, mit_schild: bool, anzahl: int, jetzt: datetime) -> Status:
    stand = tag(zeilen.get("Bericht vom"))
    betrieb = zeilen.get("Loipen in Betrieb", "").lower()
    offen = Status.OFFEN if ist_frisch(stand, jetzt) else Status.UNBEKANNT
    if schild == IN_BETRIEB:  # Liebenau 24.12.2026: Schild an einer Loipe, der Bericht sagt "nein"
        return Status.UNBEKANNT if betrieb == "nein" else offen
    if stand is None and betrieb == "nein":
        return Status.GESCHLOSSEN  # ohne Datum; bei Schnee macht der Generator daraus wieder unbekannt (D19 AK 15)
    if stand is None or stand < winterbeginn(jetzt):
        return Status.UNBEKANNT
    if betrieb == "nein":
        return Status.GESCHLOSSEN
    if betrieb == "ja":
        return Status.GESCHLOSSEN if mit_schild else offen if anzahl == 1 else Status.UNBEKANNT
    return Status.UNBEKANNT


class OberoesterreichAdapter:
    def __init__(self, uhr=time.time):
        self._uhr = uhr

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        jetzt = datetime.fromtimestamp(self._uhr(), tz=WIEN)
        stamm = lade_yaml(CONFIG_DIR / STAMMDATEN).get("loipen", {})
        gesehen: dict[str, LoipenDaten] = {}
        for ort in config["orte"]:
            url = f"{base_url.rstrip('/')}/oesterreich-poi/detail/{ort['pfad']}.html"
            try:
                sel = Selector(fetcher.get(url))
            except Exception as fehler:  # noqa: BLE001 - ein Gebiet darf ausfallen, die anderen laufen weiter
                ergebnis.warnungen.append(f"Oberösterreich {ort['pfad']}: {fehler}")
                ergebnis.vollstaendig = False
                continue
            zeilen = bericht(sel)
            if "Loipen in Betrieb" not in zeilen:
                ergebnis.warnungen.append(f"Oberösterreich {ort['pfad']}: Loipenbericht fehlt")
                ergebnis.vollstaendig = False
                continue
            liste = loipenliste(sel)
            if not liste and not ort.get("ohne_liste"):
                ergebnis.warnungen.append(f"Oberösterreich {ort['pfad']}: Loipenliste fehlt")
                ergebnis.vollstaendig = False
                continue
            liste = liste or [{"id": f"gebiet-{ort['pfad'].split('/')[0]}", "name": ort["name"], "url": url, "schild": ""}]
            liste = [e for e in liste if e["id"] not in config.get("auslassen", [])]
            mit_schild = any(e["schild"] == IN_BETRIEB for e in liste)
            for e in liste:
                d = LoipenDaten(source_key=e["id"], name=e["name"], source_url=url, gebiet_slug=ort["gebiet"])
                if e["schild"] not in ("", IN_BETRIEB):
                    d.unbekannte_begriffe.append(("status", e["schild"]))
                d.zustand_gelesen = True  # die Seite dieses Gebiets war da, auch wenn eine andere ausfiel (B28)
                d.status = zustand(e["schild"], zeilen, mit_schild, len(liste), jetzt)
                stand = tag(zeilen.get("Bericht vom"))
                # Ohne Zustand gehoert das Datum des Berichts nicht an die Loipe (U30 sortiert sonst falsch ein)
                d.quelle_aktualisiert_at = stand if d.status != Status.UNBEKANNT else None
                d.status_rohtext = e["schild"] or f"Loipen in Betrieb: {zeilen['Loipen in Betrieb']}"
                frisch = ist_frisch(stand, jetzt)
                schnee = parse_zahl(zeilen.get("Schneehöhe")) if frisch else None
                d.schneehoehe_cm = int(schnee) if schnee is not None else None
                if frisch and len(liste) == 1:
                    d.gespurt_klassisch_km = parse_zahl(zeilen.get("Gespurte Loipen Klassisch"))
                    d.gespurt_skating_km = parse_zahl(zeilen.get("Gespurte Loipen Skating"))
                angaben = stamm.get(e["id"], {})
                d.laenge_km, d.lat, d.lon = angaben.get("km"), angaben.get("lat"), angaben.get("lon")
                d.technik = Technik(angaben.get("technik", "unbekannt"))
                d.schwierigkeit = Schwierigkeit(angaben.get("schwierigkeit", "unbekannt"))
                d.rohtext = "; ".join(f"{k}: {v}" for k, v in zeilen.items()) + (f"; {e['schild']}" if e["schild"] else "")
                # Verbindungsloipen stehen in beiden Nachbargebieten: es zaehlt die Zeile, die mehr weiss (offen vor
                # geschlossen vor unbekannt, dann der juengere Bericht)
                alt = gesehen.get(e["id"])
                if alt is None or _rang(d) > _rang(alt):
                    gesehen[e["id"]] = d
        ergebnis.loipen = list(gesehen.values())
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen gelesen, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis


def _rang(d: LoipenDaten) -> tuple[int, float]:
    return ({Status.OFFEN: 2, Status.GESCHLOSSEN: 1}.get(d.status, 0),
            d.quelle_aktualisiert_at.timestamp() if d.quelle_aktualisiert_at else 0)


__all__ = ["OberoesterreichAdapter"]
