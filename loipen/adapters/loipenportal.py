"""Adapter fuer das Loipenportal (loipenportal.de) der Stiftung Sicherheit im Skisport / DSV (P48).

Befund der Schnappschuesse vom 02.12.2026 (tests/fixtures/loipenportal/2026-12-02/):
- Je Region eine Seite (/tegernsee-schliersee, /allgaeu) mit allen Loipen als Block "track" (data-sid = Kennung).
  Ort steht in der Ueberschrift h5, Status als data-status (-1 geschlossen, 0 unbekannt, 1 offen) und als
  Symbol-Titel, Stand als "(Stand: 2.12.26 07:58 Uhr)", Laenge in data-laenge (Meter), Technik als
  data-klassisch / data-skating, Schneehoehe und Spurlaengen im Freitext der Statusanzeige.
- robots.txt liefert 404 (nichts verboten). Keine Nutzungsbedingungen, keine Lizenz: Stiftung Sicherheit im Skisport hat am 19.12.2026 zugestimmt (liegt_vor).
- Es werden nur Orte uebernommen, die in config["gebiet_map"] stehen. Orte, die wir aus besseren Quellen haben
  (Tegernsee, Bayrischzell, Fischbachau, Oberstdorf), stehen nicht darin und werden uebersprungen.
Koordinaten gibt die Seite nicht her. Den Streckenverlauf liefert das Skript /data/<kuerzel>/loipen_data.js der
Regionsseite (Stand 15.12.2026, siehe loipenportal_strecke.py).
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.loipenportal_strecke import hole_strecken
from loipen.adapters.normalisierung import parse_datum
from loipen.fetcher import HttpFehler
from loipen.models import Status, Technik

_STATUS = {"-1": Status.GESCHLOSSEN, "0": Status.UNBEKANNT, "1": Status.OFFEN}
_SCHNEE = re.compile(r"Schneeh[öo]he:\s*(\d+)\s*cm", re.I)


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


class LoipenportalAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        gebiet_map = config["gebiet_map"]
        gesehen: set[str] = set()
        for pfad in config["seiten"]:
            url = base_url.rstrip("/") + "/" + pfad.lstrip("/")
            try:
                html = fetcher.get(url)
                sel = Selector(html)
            except HttpFehler as e:
                ergebnis.warnungen.append(f"{pfad}: HTTP {e.status}")
                ergebnis.vollstaendig = False
                continue
            bloecke = sel.xpath("//div[contains(@class, 'track') and @data-sid]")
            if not bloecke:
                ergebnis.warnungen.append(f"{pfad}: keine Loipen gefunden, Seitenaufbau geaendert?")
                continue
            strecken, warnung = hole_strecken(fetcher, url, html)
            if warnung:
                ergebnis.warnungen.append(f"{pfad}: {warnung}")
            for b in bloecke:
                sid = b.xpath("@data-sid").get()
                ort = _text(b.xpath(".//h5[contains(@class, 'th5')]"))
                gebiet = gebiet_map.get(ort)
                if not gebiet or sid in gesehen:
                    continue
                gesehen.add(sid)
                name = _text(b.xpath(".//span[contains(@class, 'track-title')]"))
                if not name:
                    continue
                roh = b.xpath(".//*[contains(@class, 'track-icon')]/img/@title").get(default="").strip()
                d = LoipenDaten(source_key=sid, name=name, source_url=url, gebiet_slug=gebiet)
                kennzahl = b.xpath("@data-status").get()
                d.status = _STATUS.get(kennzahl, Status.UNBEKANNT)
                if kennzahl not in _STATUS:
                    d.unbekannte_begriffe.append(("status", f"{kennzahl}: {roh}"))
                d.status_rohtext = roh or None
                klassisch, skating = b.xpath("@data-klassisch").get() == "1", b.xpath("@data-skating").get() == "1"
                d.technik = (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
                             else Technik.SKATING if skating else Technik.UNBEKANNT)
                laenge = b.xpath("@data-laenge").get()
                d.laenge_km = round(int(laenge) / 1000, 2) if laenge and laenge.isdigit() and int(laenge) > 0 else None
                status_text = _text(b.xpath(".//div[starts-with(@id, 'nav-status')]"))
                d.quelle_aktualisiert_at = parse_datum(status_text) if "Stand:" in status_text else None
                schnee = _SCHNEE.search(status_text)
                d.schneehoehe_cm = int(schnee.group(1)) if schnee else None
                d.nachtloipe = True if "nachtloipe" in name.lower() or "flutlicht" in name.lower() else None
                d.rohtext = status_text or None
                d.verlauf = strecken.get(sid)
                ergebnis.loipen.append(d)
        return ergebnis
