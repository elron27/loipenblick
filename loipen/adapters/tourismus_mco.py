"""Adapter: Loipenlisten der Tiroler Tourismusverbaende auf dem Next.js-Tourenportal (P32, E-24).

Befund der Schnappschuesse vom 19.11.2026 (tests/fixtures/hall-wattens/2026-11-19/,
tests/fixtures/silberregion-karwendel/2026-11-19/):
- hall-wattens.at/de/langlaufen.html und silberregion-karwendel.com/de/langlaufen.html laufen auf
  demselben Baukasten (Medien von tourism.<domain>, CSS-Modul-Klassen mit wechselnden Namen).
- Die Seiten liefern die Loipen als JSON im React-Server-Strom (self.__next_f.push([1, "..."])):
  je Loipe ein Objekt mit objectType "tour", title, statusType (open/closed), pageName,
  latitude/longitude, difficultyLevel (easy/medium/hard) und distance (Meter, Hall-Wattens) bzw.
  distanceString ("1,50 km", Karwendel). Karwendel vertauscht latitude und longitude.
- Kein Praeparierdatum, kein Stand der Meldung. Karwendel fuehrt einen Eintrag "TEST Loipe" ohne Status.
Gelesen wird das JSON, nicht das HTML, weil die Klassennamen bei jedem Neubau der Seite wechseln.

Zweiter Weg (P80, 24.12.2026, tests/fixtures/{salzburger-sportwelt,hochkoenig,grossarltal,mittersill}/2026-12-24/touren.json):
Aeltere Seiten desselben Baukastens laden ihre Tourenliste als JSON aus TourApi/List.api ("entries" = Anzahl, "items" = Touren
mit denselben Feldern). config["liste"] nennt den Pfad mit der Kategorie Langlauf; gelesen werden nur Touren mit
tourObjectType "crosscountry". Die Schnittstelle nennt keinen Stand. Fehlt statusType, meldet die Seite keinen Zustand.
"""

import json
import re

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit, normiere_zustand, parse_zahl
from loipen.models import Schwierigkeit

_PUSH = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)')
SCHWIERIGKEIT = {"easy": Schwierigkeit.LEICHT, "medium": Schwierigkeit.MITTEL, "hard": Schwierigkeit.SCHWER}


def touren(html: str) -> list[dict]:
    """Alle Tour-Objekte mit statusType aus dem Server-Strom, je id einmal."""
    strom = "".join(json.loads(f'"{teil}"') for teil in _PUSH.findall(html))
    dec = json.JSONDecoder()
    gefunden: dict = {}
    for m in re.finditer(r'"statusType":"', strom):
        pos = start = m.start()
        for _ in range(400):
            start = strom.rfind("{", 0, start)
            if start < 0:
                break
            try:
                obj, ende = dec.raw_decode(strom, start)
            except ValueError:
                continue
            if ende > pos and isinstance(obj, dict) and "statusType" in obj:
                if obj.get("objectType", "tour") == "tour" and obj.get("title"):
                    gefunden.setdefault(obj.get("id") or obj["title"], obj)
                break
    return list(gefunden.values())


def touren_liste(antwort: str) -> tuple[list[dict], int]:
    """Langlauftouren aus TourApi/List.api und die Zahl der Eintraege, die der Liste fehlen."""
    daten = json.loads(antwort)
    eintraege = daten.get("items") or []
    return ([t for t in eintraege if t.get("tourObjectType") == "crosscountry" and t.get("title")],
            max(0, (daten.get("entries") or 0) - len(eintraege)))


def _lage(obj: dict) -> tuple[float | None, float | None]:
    lat, lon = obj.get("latitude"), obj.get("longitude")
    if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
        return None, None
    # Alpenraum: Breite um 47, Laenge um 11; vertauschte Angaben (Karwendel) zuruecktauschen
    return (lon, lat) if lat < lon else (lat, lon)


class TourismusMcoAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/")
        url = basis + config["pfad"]
        karte = config.get("gebiet_map", {})
        je_loipe = config.get("gebiet_je_loipe", {})
        auslassen = set(config.get("auslassen", []))
        if config.get("liste"):
            liste, fehlend = touren_liste(fetcher.get(basis + config["liste"]))
            if fehlend:
                ergebnis.warnungen.append(f"Tourenliste unvollstaendig: {fehlend} Eintraege fehlen")
                ergebnis.vollstaendig = False
        else:
            liste = touren(fetcher.get(url))
        for obj in liste:
            name = re.sub(r"\s+", " ", obj["title"]).strip()
            name = re.sub(r"^(\d+) \| (.+)$", r"\2 (\1)", name)  # "35 | Poettlerloipe", sonst steht die Nummer hinten
            if name.lower().startswith("test "):
                continue
            seite = obj.get("pageName") or ""
            schluessel = seite.rsplit("/", 1)[-1].removesuffix(".html") or name
            if schluessel in auslassen:
                continue
            orte = [t.get("title", "") for t in obj.get("towns") or []]
            gebiet = je_loipe.get(schluessel) or next((karte[o] for o in reversed(orte) if o in karte),
                          next((g for wort, g in karte.items() if wort in name), config["default_gebiet"]))
            d = LoipenDaten(source_key=schluessel,
                            name=name, source_url=basis + seite if seite.startswith("/") else url,
                            gebiet_slug=gebiet, startpunkt=obj.get("startPoint") or (orte[0] if orte else None))
            roh = obj.get("statusTypeString") or obj.get("statusType") or ""
            d.status, bekannt = normiere_zustand(obj.get("statusType"))
            if not bekannt and obj.get("statusType"):
                d.unbekannte_begriffe.append(("status", roh))
            d.status_rohtext = roh or None
            stufe = obj.get("difficultyLevel")
            if stufe in SCHWIERIGKEIT:
                d.schwierigkeit = SCHWIERIGKEIT[stufe]
            elif stufe:
                d.schwierigkeit, ok = normiere_schwierigkeit(stufe)
                if not ok:
                    d.unbekannte_begriffe.append(("schwierigkeit", stufe))
            if isinstance(obj.get("distance"), (int, float)):
                d.laenge_km = round(obj["distance"] / 1000, 1)
            elif obj.get("distanceString"):
                zahl = parse_zahl(obj["distanceString"])  # "1,54 km", kurze Loipen "910,77 m" (Wildkogel)
                in_metern = re.search(r"\d\s*m$", obj["distanceString"].strip())
                d.laenge_km = round(zahl / 1000, 2) if zahl is not None and in_metern else zahl
            d.lat, d.lon = _lage(obj)
            d.rundkurs = obj.get("roundTrip")
            d.rohtext = f"{roh}; {obj.get('interfaceIdentifier')}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen im Server-Strom der Seite gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis


__all__ = ["TourismusMcoAdapter", "touren", "touren_liste"]
