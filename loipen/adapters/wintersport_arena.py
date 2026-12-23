"""Adapter wintersport_arena: Loipengebiete der Wintersport-Arena Sauerland (P64, 23.12.2026).

Das Loipenportal nennt fuer die meisten Sauerland-Loipen nur Lage, Strecke und Laenge, aber keinen Zustand (110 von 116 ohne
aktuelle Meldung am 23.12.2026). Die Seite des Betreiberverbunds zeigt denselben Bestand mit Zustand je Loipe.

Befund des Schnappschusses vom 23.12.2026 (tests/fixtures/wintersport-arena-sauerland/2026-12-23/loipengebiete.html):
- table.fold-table: je Loipengebiet eine Kopfzeile (tr.loipen-tab, 4. Zelle = Name des Gebiets) und eine Klappzeile
  (tr.loipen-tab-content) mit einer inneren Tabelle.
- Dort je Loipe tr[data-oaid] (die Kennung fehlt bei manchen, stabil ist der Pfad der Detailseite): Zustand (span.loipe-status mit Klasse closed und Text "Geschlossen"), gespurte km, Laenge, Name mit
  Link auf die Detailseite, Hinweise.
- Kein Stand. "Offen" zaehlt deshalb nur mit gespurten Kilometern (offen_beleg pflicht).
- Die Namen weichen vom Loipenportal ab ("Bremberg Loipe 3 (rot)" = "Brembergloipe 3"). config["zuordnung"] nennt je Loipe Name und
  Lage im Loipenportal, damit dieselbe Loipe nur einmal erscheint (von Hand geprueft: gleiches Gebiet, gleiche Laenge).
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import slugify
from loipen.models import Status

STATUS = {"open": Status.OFFEN, "opened": Status.OFFEN, "geöffnet": Status.OFFEN, "offen": Status.OFFEN,
          "partly": Status.EINGESCHRAENKT, "partial": Status.EINGESCHRAENKT, "teilweise geöffnet": Status.EINGESCHRAENKT,
          "closed": Status.GESCHLOSSEN, "geschlossen": Status.GESCHLOSSEN}


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def _km(text: str) -> float | None:
    m = re.search(r"\d+(?:[.,]\d+)?", text)
    return float(m.group().replace(",", ".")) if m else None


class WintersportArenaAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        zuordnung = config.get("zuordnung") or {}
        gruppe = ""
        for tr in Selector(fetcher.get(url)).css("table.fold-table > tbody > tr"):
            if "loipen-tab-content" not in (tr.attrib.get("class") or "").split():
                zellen = tr.xpath("./td")
                gruppe = _text(zellen[3]) if len(zellen) > 3 else ""
                if gruppe and gruppe not in config["gebiet_map"]:
                    ergebnis.warnungen.append(f"Loipengebiet ohne Zuordnung: {gruppe}")
                continue
            for zeile in tr.css("tr[data-oaid]"):
                zellen = zeile.xpath("./td")
                if len(zellen) < 4 or gruppe not in config["gebiet_map"]:
                    continue
                name = _text(zellen[3])
                pfad = zellen[3].css("a::attr(href)").get()
                kennung = (pfad or slugify(name)).rstrip("/").rsplit("/", 1)[-1]
                treffer = zuordnung.get(kennung) or {}
                d = LoipenDaten(source_key=kennung, name=treffer.get("name") or name, gebiet_slug=config["gebiet_map"][gruppe],
                                source_url=base_url.rstrip("/") + pfad if pfad and pfad.startswith("/") else url)
                d.lat, d.lon = treffer.get("lat"), treffer.get("lon")
                d.laenge_km = _km(_text(zellen[2]))
                klassen = (zellen[0].css("span::attr(class)").get() or "").lower().split()
                wort = _text(zellen[0])
                d.status = next((STATUS[k] for k in [*klassen, wort.lower()] if k in STATUS), Status.UNBEKANNT)
                if d.status == Status.UNBEKANNT:
                    d.unbekannte_begriffe.append(("status", wort or " ".join(klassen)))
                d.status_rohtext = wort or None
                d.gespurt_gesamt_km = _km(_text(zellen[1]))
                d.hinweis = " ".join(_text(p) for p in zellen[4].css("p") if _text(p)) or None if len(zellen) > 4 else None
                d.rohtext = f"{gruppe} · {name} · {wort} · {_text(zellen[1])} gespurt"
                ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen in der Tabelle der Loipengebiete gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis
