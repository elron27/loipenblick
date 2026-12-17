"""Adapter intermaps_bericht: Intermaps-Wintersportbericht im Layout "basic_report" (Bergerlebnis Berchtesgaden, 17.12.2026).

berchtesgaden.de/schneebericht bettet per iframe sdds4.intermaps.com/Berchtesgaden/Berchtesgaden.aspx?lang=de ein.
Die Innsbrucker Seite (intermaps.py) und die Zugspitz Arena (intermaps_schneebericht.py) haben einen anderen Aufbau.

Befund des Schnappschusses vom 17.12.2026 (tests/fixtures/berchtesgaden-schneebericht/2026-12-17/):
- Kopf: p#last-act "letzte Aktualisierung: 17.12.2026 09:04" (Stand der ganzen Meldung).
- Abschnitte als h1 (SKIGEBIETE, LANGLAUFEN, RODELN & EISHALLE). Unter LANGLAUFEN je Loipengebiet ein h2
  (zweimal: Bildschirm und Druck, nur das erste zaehlt), darunter div.twoCols mit je Loipe einem div:
  img Status (Icons/open.png, closed.png, inprep.png), img Schwierigkeit/Technik (loipen_blue/red/black =
  leicht/mittel/schwer, classic_* und skating_* zusaetzlich mit Technik), span.info "Name: " und span "0,7/0,7 km"
  (gespurt/Gesamtlaenge). Danach div.snow-info mit "Schneequalität" und "Zustand" je Loipengebiet.
- Das Status-Symbol je Loipe ist fuehrend; der Gebiets-"Zustand" (z. B. "gut", "geschlossen") geht nur in den Rohtext.
Keine Koordinaten; die Lage kommt ueber die Stammdaten von berchtesgaden.de (gleiches Gebiet).
Gebiet ueber den h2-Titel aus config["gebiet_map"], sonst default_gebiet mit Warnung.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import parse_datum
from loipen.adapters.tirolat import slug
from loipen.models import Schwierigkeit, Status, Technik

STATUS_BILD = {"open": (Status.OFFEN, "offen"), "closed": (Status.GESCHLOSSEN, "geschlossen"),
               # in Vorbereitung = heute noch nicht befahrbar
               "inprep": (Status.GESCHLOSSEN, "in Vorbereitung")}
FARBE = {"blue": Schwierigkeit.LEICHT, "red": Schwierigkeit.MITTEL, "black": Schwierigkeit.SCHWER}
TECHNIK = {"classic": Technik.KLASSISCH, "skating": Technik.SKATING}
KM = re.compile(r"(?P<gespurt>\d+(?:[.,]\d+)?)\s*/\s*(?P<laenge>\d+(?:[.,]\d+)?)\s*km")


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def _zahl(text: str) -> float:
    return float(text.replace(",", "."))


def _bild(src: str) -> str:
    treffer = re.search(r"/([a-z_]+)\.(?:png|svg)$", src or "")
    return treffer.group(1) if treffer else ""


def _gebietswerte(zeile) -> dict[str, str]:
    """{'Schneequalität': '-', 'Zustand': 'geschlossen'} aus dem div.snow-info neben der Liste."""
    werte = {}
    for info in zeile.css("div.snow-info span.info"):
        wert = info.xpath("following-sibling::span[1]")
        werte[_text(info).rstrip(":").strip()] = _text(wert) if wert else ""
    return werte


class IntermapsBerichtAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        kopf = _text(sel.css("#last-act"))
        stand = parse_datum(kopf)
        if stand is None:
            ergebnis.warnungen.append("Kein Stand (letzte Aktualisierung) gefunden")
        gebiet_map = config.get("gebiet_map") or {}
        im_langlauf = False
        gebietsname = None
        gesehen: set[str] = set()
        for zeile in sel.xpath("//div[contains(concat(' ', normalize-space(@class), ' '), ' row ')]"):
            h1 = _text(zeile.css("h1"))
            if h1:
                im_langlauf = h1.upper().startswith("LANGLAUF")
                continue
            if not im_langlauf:
                continue
            h2 = zeile.css("h2")
            if h2:
                gebietsname = _text(h2[0])
                continue
            eintraege = zeile.css("div.twoCols > div")
            if not eintraege or not gebietsname:
                continue
            werte = _gebietswerte(zeile)
            gebiet = gebiet_map.get(gebietsname)
            if gebiet is None:
                gebiet = config["default_gebiet"]
                ergebnis.warnungen.append(f"Loipengebiet {gebietsname!r} ohne Gebiet, Standardgebiet {gebiet}")
            for eintrag in eintraege:
                name = _text(eintrag.css("span.info")).rstrip(":").strip()
                if not name:
                    continue
                key = slug(f"{gebietsname} {name}")
                if key in gesehen:
                    continue
                gesehen.add(key)
                d = LoipenDaten(source_key=key, name=name, source_url=url, gebiet_slug=gebiet,
                                loipengebiet=gebietsname, startpunkt=gebietsname)
                bilder = [_bild(src) for src in eintrag.css("img::attr(src)").getall()]
                status = next((b for b in bilder if b in STATUS_BILD), None)
                if status:
                    d.status, d.status_rohtext = STATUS_BILD[status]
                else:
                    d.unbekannte_begriffe.append(("status", ", ".join(bilder) or "kein Symbol"))
                for b in bilder:
                    art, _, farbe = b.partition("_")
                    if farbe in FARBE and art in ("loipen", "classic", "skating"):
                        d.schwierigkeit = FARBE[farbe]
                        if art in TECHNIK:
                            d.technik = TECHNIK[art]
                km = KM.search(_text(eintrag))
                if km:
                    d.laenge_km = _zahl(km.group("laenge"))
                    d.gespurt_gesamt_km = _zahl(km.group("gespurt"))
                d.nachtloipe = True if "nacht" in name.lower() else None
                d.quelle_aktualisiert_at = stand
                zustand = werte.get("Zustand", "")
                d.rohtext = (f"{d.status_rohtext or status}; {name} {km.group(0) if km else ''}; "
                             f"Gebiet {gebietsname}: Zustand {zustand or '-'}, Schnee {werte.get('Schneequalität') or '-'}; "
                             f"Stand {kopf}")
                ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen unter LANGLAUFEN im Intermaps-Bericht gefunden, Seitenaufbau geaendert?")
        return ergebnis


__all__ = ["IntermapsBerichtAdapter"]
