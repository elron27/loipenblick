"""Adapter osttirol: Loipenliste von Osttirol Tourismus (osttirol.com), Querpruefung nur fuer die Testversion
(P33, E-24, Stand 19.11.2026).

Befund des Schnappschusses vom 19.11.2026 (tests/fixtures/osttirol/2026-11-19/alle-loipen.html):
- Eine Seite (/aktiv-outdoor/langlaufen-und-biathlon/alle-loipen) fuehrt alle 59 Loipen Osttirols als
  div.gsmap-list-item mit data-gsid (stabile Nummer), Name mit Link auf die Detailseite, Kaesten
  "Streckenlaenge", "Beschneit", "Schwierigkeit" und dem Status als div.intermaps-status
  ("Status: geschlossen", Klasse closed). Eine Loipe hat keinen Status (Verbindung Promenadenloipe und Talblickloipe Kals).
- Kein Datum, keine Schneehoehe, keine Koordinaten in der Liste. Die Lage kommt ueber die Dubletten-
  erkennung von tirol.at.
- Der Ort steht nur bei einem Teil der Loipen im Namen ("Sonnenloipe Sillian"). Das Gebiet kommt daher
  aus config["gebiet_map"] (Wort im Namen -> Gebiet), fuer die uebrigen aus config["gebiet_je_loipe"]
  (Schluessel -> Gebiet). Was beides nicht trifft, bekommt default_gebiet und eine Warnung, damit eine neue
  Loipe auffaellt.
- Der Loipenzustandsbericht von Osttirol liegt bei Intermaps (sdds4.intermaps.com). Intermaps wird nach P17
  nicht abgerufen; diese Seite ist die eigene Seite des Tourismusverbands.

Umbau vom 10.12.2026 (Schnappschuss tests/fixtures/osttirol/2026-12-11/alle-loipen.html): Die Liste ist weg. Die Seite
fuehrt nur noch 59 Kartenpunkte als span in div#otMapsListIds: data-id (== altes data-gsid, Schluessel bleibt), data-uid
(Detailseite /detail/tour-<uid>/), data-name, data-lat/-lng, data-status (1 offen, 0 geschlossen, -1 ohne Angabe),
data-closed, data-diversion (Umleitung), data-soon. Laenge und Schwierigkeit gibt es dort nicht mehr. Die alte
Listenform wird weiter gelesen, falls sie zurueckkommt.
"""

import re
from urllib.parse import urljoin

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit, normiere_zustand

PFAD = "/aktiv-outdoor/langlaufen-und-biathlon/alle-loipen"


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def kaesten(item) -> dict[str, str]:
    """{'Streckenlänge': '0.6 km', 'Beschneit': 'Nein', 'Schwierigkeit': 'Leicht'}; leere Werte fehlen."""
    werte = {}
    for kasten in item.css(".gsmap-list-item-box-inner"):
        label = _text(kasten.css(".gsmap-list-item-box-label"))
        wert = _text(kasten.css(".gsmap-list-item-box-value"))
        if label and wert:
            werte[label] = wert
    return werte


def km(text: str) -> float | None:
    """'0.6 km' -> 0.6, '11.2 km' -> 11.2, '23 km' -> 23.0 (Punkt als Dezimaltrenner, anders als parse_zahl)."""
    treffer = re.search(r"\d+(?:[.,]\d+)?", text or "")
    return float(treffer.group(0).replace(",", ".")) if treffer else None


def gebiet_fuer(name: str, key: str, config: dict) -> str | None:
    je_loipe = config.get("gebiet_je_loipe") or {}
    if key in je_loipe:
        return je_loipe[key]
    for wort, gebiet in (config.get("gebiet_map") or {}).items():
        if re.search(rf"\b{re.escape(wort)}", name, re.IGNORECASE):
            return gebiet
    return None


class OsttirolAdapter:
    @staticmethod
    def _kartenpunkte(sel, url: str, config: dict, ergebnis: AdapterErgebnis, gesehen: set[str]) -> None:
        basis = sel.css("#otMapsListIds").attrib.get("data-show-base") if sel.css("#otMapsListIds") else None
        for punkt in sel.css("#otMapsListIds > span[data-status]"):
            name = re.sub(r"\s+", " ", punkt.attrib.get("data-name", "")).strip()
            key = punkt.attrib.get("data-id")
            if not name or not key or key in gesehen:
                continue
            gesehen.add(key)
            gebiet = gebiet_fuer(name, key, config)
            if gebiet is None:
                gebiet = config["default_gebiet"]
                ergebnis.warnungen.append(f"Loipe {name!r} ({key}) ohne Gebiet, Standardgebiet {gebiet}")
            uid = punkt.attrib.get("data-uid")
            detail = f"{(basis or PFAD.replace('alle-loipen', 'detail')).rstrip('/')}/tour-{uid}/" if uid else url
            d = LoipenDaten(source_key=key, name=name, source_url=urljoin(url, detail), gebiet_slug=gebiet)
            roh = punkt.attrib.get("data-status")
            wort = "geschlossen" if punkt.attrib.get("data-closed") == "1" else {"1": "geöffnet", "0": "geschlossen"}.get(roh)
            if wort:
                d.status, _ = normiere_zustand(wort)
                d.status_rohtext = wort
            elif roh != "-1":
                d.unbekannte_begriffe.append(("status", f"data-status={roh}"))
            try:
                d.lat, d.lon = float(punkt.attrib["data-lat"]), float(punkt.attrib["data-lng"])
            except (KeyError, ValueError):
                pass
            d.nachtloipe = True if re.search(r"beleuchtet|nachtloipe", name, re.IGNORECASE) else None
            hinweise = [t for a, t in (("data-diversion", "Umleitung"), ("data-soon", "bald")) if punkt.attrib.get(a) == "1"]
            if hinweise:
                d.hinweis = ", ".join(hinweise)
            d.rohtext = f"data-status={roh}; data-closed={punkt.attrib.get('data-closed')}"
            ergebnis.loipen.append(d)

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config.get("pfad", PFAD)
        html = fetcher.get(url)
        sel = Selector(html)
        gesehen: set[str] = set()
        self._kartenpunkte(sel, url, config, ergebnis, gesehen)
        for item in sel.css("div.gsmap-list-item"):
            link = item.css(".gsmap-list-item-title a")[:1]
            name = _text(link)
            href = link.attrib.get("href") if link else None
            if not name or not href:
                continue
            key = item.attrib.get("data-gsid") or href.rstrip("/").rsplit("/", 1)[-1]
            if key in gesehen:
                continue
            gesehen.add(key)
            gebiet = gebiet_fuer(name, key, config)
            if gebiet is None:
                gebiet = config["default_gebiet"]
                ergebnis.warnungen.append(f"Loipe {name!r} ({key}) ohne Gebiet, Standardgebiet {gebiet}")
            d = LoipenDaten(source_key=key, name=name, source_url=urljoin(url, href), gebiet_slug=gebiet)
            roh = _text(item.css(".intermaps-status"))
            wort = re.sub(r"^Status:\s*", "", roh)
            if wort:
                d.status, bekannt = normiere_zustand(wort)
                if not bekannt:
                    d.unbekannte_begriffe.append(("status", wort))
                d.status_rohtext = wort
            werte = kaesten(item)
            if "Streckenlänge" in werte:
                d.laenge_km = km(werte["Streckenlänge"])
            if "Schwierigkeit" in werte:
                d.schwierigkeit, ok = normiere_schwierigkeit(werte["Schwierigkeit"])
                if not ok:
                    d.unbekannte_begriffe.append(("schwierigkeit", werte["Schwierigkeit"]))
            d.nachtloipe = True if re.search(r"beleuchtet|nachtloipe", name, re.IGNORECASE) else None
            d.rohtext = "; ".join([roh or "ohne Status", *(f"{k}: {v}" for k, v in werte.items())])
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            # Diagnose fuer die Live-Pruefung (09.12.2026: live 0 Loipen, Fixture ok): Titel, Laenge, Treffer
            titel = _text(sel.css("title"))[:80]
            ergebnis.warnungen.append(
                f"Keine Loipen in der Liste gefunden, Seitenaufbau geaendert? "
                f"(Titel '{titel}', {len(html)} Zeichen, gsmap-Treffer {html.count('gsmap-list-item')}, Kartenpunkte {html.count('data-status=')})"
            )
        return ergebnis
