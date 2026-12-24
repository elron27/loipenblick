"""Adapter hohtann: Loipenbericht der LLG Hohtann-Belchen (P65, 23.12.2026).

Befund des Schnappschusses vom 23.12.2026 (tests/fixtures/hohtann-belchen/2026-12-23/startseite.html):
- Die Startseite zeigt unter "Loipenbericht" Datum und Uhrzeit des Berichts ("21.12.2026 12:28"), "Aktuelle Schneehoehe" und sechs
  Kaesten mit Name (h3), Laenge (p.loipe-km) und "gespurt am: 04.04.2026 05:00 Uhr".
- Ein Zustandswort gibt es nicht, nur ein Symbol aus dem Baukasten, dessen Bedeutung die Seite nicht erklaert. Massgeblich ist
  deshalb das Datum der letzten Spurung:
  gespurt in den letzten 7 Tagen = offen, mit diesem Datum als Stand; seit dem 1. November noch nicht gespurt und der Bericht ist aus
  diesem Winter = geschlossen (in dieser Saison noch nicht gespurt); sonst unbekannt, auch bei unlesbarem Datum.
"""

import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.tirolat import slug
from loipen.models import Status
from loipen.plausibel import winterbeginn

BERLIN = ZoneInfo("Europe/Berlin")
ZEIT = re.compile(r"(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})")
FRISCH_TAGE = 7


def _zeit(text: str) -> datetime | None:
    m = ZEIT.search(text or "")
    return datetime.strptime(" ".join(m.groups()), "%d.%m.%Y %H:%M").replace(tzinfo=BERLIN) if m else None


class HohtannAdapter:
    def __init__(self, uhr=time.time):
        self._uhr = uhr

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        jetzt = datetime.fromtimestamp(self._uhr(), tz=BERLIN)
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        bericht = _zeit(sel.xpath("normalize-space(//h2[contains(., 'Loipenbericht')]/following::p[1])").get(default=""))
        for kasten in sel.xpath("//p[contains(@class, 'loipe-km')]/.."):
            name = kasten.xpath("normalize-space(./h3)").get(default="").strip()
            if not name:
                continue
            text = kasten.xpath("normalize-space()").get(default="")
            gespurt = _zeit(text)
            d = LoipenDaten(source_key=slug(name), name=name, source_url=url, gebiet_slug=config["default_gebiet"])
            m = re.search(r"(\d+(?:,\d+)?)\s*km", kasten.css("p.loipe-km::text").get(default=""))
            d.laenge_km = float(m.group(1).replace(",", ".")) if m else None
            d.quelle_aktualisiert_at = bericht
            if gespurt and jetzt - gespurt <= timedelta(days=FRISCH_TAGE):
                d.status, d.quelle_aktualisiert_at, d.stand_ist_spurung = Status.OFFEN, gespurt, True
            elif not (gespurt is None and re.search(r"gespurt am:?\s*\d", text)) and bericht and bericht >= winterbeginn(jetzt) and (gespurt is None or gespurt < winterbeginn(jetzt)):
                d.status = Status.GESCHLOSSEN
            else:
                d.status = Status.UNBEKANNT
            d.status_rohtext = f"gespurt am {gespurt:%d.%m.%Y %H:%M}" if gespurt else "keine Spurung genannt"
            d.rohtext = f"{name} · {d.status_rohtext}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen im Loipenbericht gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis
