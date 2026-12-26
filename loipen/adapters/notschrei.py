"""Adapter notschrei: Loipenbericht des Nordic-Centers Notschrei (P104, 25.12.2026).

Befund des Schnappschusses vom 25.12.2026 (tests/fixtures/notschrei/2026-12-25/startseite.html):
- Die Startseite zeigt "Letzte Aktualisierung" mit Datum und Uhrzeit und je Spur (Stuebenwasenspur, Schauinslandspur, Haldenspur) eine
  Zeile mit Status-Symbol (Dateiname unter /grafik/loipenstatus/) und Text. Im Schnappschuss steht bei allen Spuren "Nein" und
  "Sobald ausreichend Schnee faellt fuer eine Praeparation erfahren sie es hier."
- Gesichert ist nur "Nein" (nicht praepariert). Wie die Seite "praepariert" meldet, ist nicht belegt; jedes andere Symbol bleibt deshalb
  unbekannt und wird als unbekannter Begriff gemeldet, nie als offen geraten (Muenzingen-Regel).
- "Nein" mit Bericht aus diesem Winter heisst geschlossen; ohne lesbares Datum oder mit altem Bericht unbekannt.
- Eine Spur kann mehrere Loipen meinen (Haldenspur = kurz, mittel, lang); die Zuordnung steht in der Konfiguration (`aufteilen`).
"""

import re
import time
from datetime import datetime, timedelta
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.tirolat import slug
from loipen.models import Status
from loipen.plausibel import winterbeginn

BERLIN = ZoneInfo("Europe/Berlin")
ZEIT = re.compile(r"(\d{2}\.\d{2}\.\d{4})\s*-?\s*(\d{2}:\d{2})")


class NotschreiAdapter:
    def __init__(self, uhr=time.time):
        self._uhr = uhr

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        jetzt = datetime.fromtimestamp(self._uhr(), tz=BERLIN)
        url = base_url.rstrip("/") + config.get("pfad", "/")
        sel = Selector(fetcher.get(url))
        m = ZEIT.search(sel.xpath("normalize-space(//*[contains(., 'Letzte Aktualisierung')][not(.//*[contains(., 'Letzte Aktualisierung')])]/following::div[1])").get(default=""))
        bericht = None
        if m:
            try:
                bericht = datetime.strptime(" ".join(m.groups()), "%d.%m.%Y %H:%M").replace(tzinfo=BERLIN)
            except ValueError:
                pass
        if bericht is None or bericht > jetzt + timedelta(days=1):
            ergebnis.warnungen.append("Stand des Loipenberichts fehlt oder ist unlesbar, Seitenaufbau geaendert? Alle Spuren bleiben unbekannt.")
            ergebnis.vollstaendig = False
            bericht = None
        ueberspringen = set(config.get("ueberspringen", []))
        aufteilen = config.get("aufteilen", {})
        # Text und Kopfzeile in Dokumentreihenfolge: der Text gehoert zur davor stehenden Spur, nie zur naechsten
        texte: dict[int, str] = {}
        letzte = -1
        for i, el in enumerate(sel.xpath("//span[contains(@class, 'loipenzustandheadline') or contains(@class, 'loipenzustandtext')]")):
            if "loipenzustandheadline" in el.attrib.get("class", ""):
                letzte = i
            elif letzte >= 0 and letzte not in texte:
                texte[letzte] = " ".join(el.xpath("normalize-space()").get(default="").split())
        kopfzeilen = {el.root: i for i, el in enumerate(sel.xpath("//span[contains(@class, 'loipenzustandheadline') or contains(@class, 'loipenzustandtext')]"))}
        for zeile in sel.css("span.loipenzustandheadline"):
            name = " ".join(zeile.xpath("normalize-space()").get(default="").split())
            if not name or name in ueberspringen:
                continue
            kopf = zeile.xpath("ancestor::div[contains(@style, 'width: 520px')][1]")
            pfad = urlparse(kopf.xpath(".//img[contains(@src, 'loipenstatus')]/@src").get(default="")).path
            symbol = pfad.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            text = texte.get(kopfzeilen[zeile.root], "")
            if symbol.lower() == "nein" and bericht and bericht >= winterbeginn(jetzt):
                status = Status.GESCHLOSSEN
            else:
                status = Status.UNBEKANNT
            if symbol.lower() != "nein":
                unbekannt = ("status", symbol or "ohne Symbol")
            else:
                unbekannt = None
            for i, ziel in enumerate(aufteilen.get(name, [name])):
                d = LoipenDaten(source_key=slug(ziel), name=ziel, source_url=url, gebiet_slug=config["default_gebiet"])
                d.status = status
                d.quelle_aktualisiert_at = bericht
                d.status_rohtext = f"{symbol or 'ohne Symbol'}: {text}".strip()[:200]
                d.rohtext = f"{ziel} · {d.status_rohtext}"
                if unbekannt and i == 0:
                    d.unbekannte_begriffe.append(unbekannt)
                ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Spuren im Loipenbericht gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis
