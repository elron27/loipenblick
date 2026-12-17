"""Adapter intermaps_srm: Intermaps-Schneebericht im Layout "srm" (Damuels-Mellau, P63, 17.12.2026).

srm.intermaps.com/reports/damuels/snowreport_damuels.aspx?lang=de ist der Schneebericht von Damuels Faschina
Tourismus (Fusszeile). Innsbruck (intermaps.py), Zugspitz Arena (intermaps_schneebericht.py) und Berchtesgaden
(intermaps_bericht.py) haben andere Layouts.

Befund des Schnappschusses vom 17.12.2026 (tests/fixtures/damuels-mellau/2026-12-17/snowreport.html):
- Kopf: "<b>Letzte Aktualisierung:</b> 17.12.2026 - 17:00" (Stand der ganzen Meldung).
- Abschnitt h3 "Langlaufloipen", darunter div.infra mit je Eintrag einem div: img Status (images/icons/169.png =
  geoeffnet, 94.png = geschlossen, 126.png = in Vorbereitung laut Legende), img Anlagenart, div Name, div Laenge
  ("5,0 km").
- 500.png ist kein Status, sondern eine Gruppenzeile ("Langlaufloipen Mellau", Summe der Laengen): alle folgenden
  Loipen gehoeren zu dieser Gruppe. Vor der ersten Gruppenzeile gilt config["default_gebiet"].
- Keine Koordinaten, keine gespurten km. Technik steht teils im Namen ("klassisch und skating", "skating").
Gebiet: Gruppenname ueber config["gebiet_map"], sonst default_gebiet mit Warnung.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import parse_datum
from loipen.adapters.tirolat import slug
from loipen.models import Status, Technik

# in Vorbereitung = heute noch nicht befahrbar (wie intermaps_bericht)
STATUS_ICON = {"169": (Status.OFFEN, "geöffnet"), "94": (Status.GESCHLOSSEN, "geschlossen"),
               "126": (Status.GESCHLOSSEN, "in Vorbereitung")}
GRUPPE_ICON = "500"
ICON = re.compile(r"images/icons/(\d+)\.png")
KM = re.compile(r"(\d+(?:[.,]\d+)?)\s*km")


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def technik(name: str) -> Technik:
    n = name.lower()
    klassisch, skating = "klassisch" in n, "skating" in n
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


class IntermapsSrmAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        kopf = _text(sel.xpath("//div[b[contains(., 'Letzte Aktualisierung')]]"))
        stand = parse_datum(re.sub(r"(\d{4})\s*-\s*(\d{1,2}:\d{2})", r"\1 um \2", kopf))
        zeilen = sel.xpath("//h3[normalize-space()='Langlaufloipen']/../following-sibling::div[contains(@class, 'col-12')][1]"
                           "//div[contains(@class, 'infra')]/div")
        if not zeilen:
            ergebnis.warnungen.append("Abschnitt Langlaufloipen nicht gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
            return ergebnis
        if stand is None:
            ergebnis.warnungen.append("Kein Stand ('Letzte Aktualisierung') gefunden")
        gebiet_map = config.get("gebiet_map", {})
        gebiet = config["default_gebiet"]
        for z in zeilen:
            icon = ICON.search(z.xpath("img[1]/@src").get(default=""))
            felder = [_text(d) for d in z.xpath("div")]
            name = felder[0] if felder else ""
            if not name:
                continue
            code = icon.group(1) if icon else ""
            if code == GRUPPE_ICON:
                gebiet = gebiet_map.get(name)
                if gebiet is None:
                    gebiet = config["default_gebiet"]
                    ergebnis.warnungen.append(f"Loipengruppe ohne Gebiet: {name}")
                continue
            km = KM.search(felder[1]) if len(felder) > 1 else None
            d = LoipenDaten(source_key=slug(name), name=name, source_url=url, gebiet_slug=gebiet)
            d.technik = technik(name)
            if km:
                d.laenge_km = float(km.group(1).replace(",", "."))
            if code in STATUS_ICON:
                d.status, anzeige = STATUS_ICON[code]
            else:
                d.status, anzeige = Status.UNBEKANNT, f"Symbol {code or 'fehlt'}"
                d.unbekannte_begriffe.append(("status", anzeige))
            d.status_rohtext = anzeige
            d.quelle_aktualisiert_at = stand
            d.rohtext = " · ".join(f for f in [name, *felder[1:], anzeige] if f)
            ergebnis.loipen.append(d)
        return ergebnis
