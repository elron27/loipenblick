"""Streckenverlauf der Loipen aus dem Loipenportal (loipenportal.de, Stiftung Sicherheit im Skisport / DSV).

Befund 15.12.2026: Jede Regionsseite (/schwarzwald, /allgaeu, /tegernsee-schliersee, /nordschwarzwald) bindet ein
Skript /data/<kuerzel>/loipen_data.js ein. Es enthaelt je Loipe (sid = data-sid des Blocks, zid = Zentrum) die Strecke
als codierten Linienzug (Google Polyline, Genauigkeit 5 Stellen). Die Seite selbst zeigt damit ihre Karte; wir lesen
dieselbe Datei wie jeder Besucher, hoechstens einmal je Seite und mit dem Abstand des hoeflichen Fetchers.
robots.txt liefert 404 (nichts verboten), Erlaubnis der Stiftung steht aus (Quelle bleibt nur_test).
"""

import re

from loipen.adapters.base import Fetcher
from loipen.adapters.tourinfra import _vereinfache
from loipen.fetcher import HttpFehler

_SKRIPT = re.compile(r'src="(/data/[A-Za-z0-9_-]+/loipen_data\.js)')
_EINTRAG = re.compile(r'\{zid:"(\d+)",sid:"(\d+)",points:"((?:[^"\\]|\\.)*)"')
# Regionen des Portals reichen vom Allgaeu bis Harz und Sauerland (17.12.2026, P60); die Grenzen (grob Deutschland)
# filtern kaputte Linienzuege aus
_BBOX = (45.5, 5.5, 55.1, 15.5)


def dekodiere(text: str) -> list[tuple[float, float]]:
    """Google-Polyline (5 Stellen) -> [(lat, lon)]."""
    i = lat = lon = 0
    punkte = []
    while i < len(text):
        for achse in (0, 1):
            schub = wert = 0
            while True:
                b = ord(text[i]) - 63
                i += 1
                wert |= (b & 31) << schub
                schub += 5
                if b < 32:
                    break
            diff = ~(wert >> 1) if wert & 1 else wert >> 1
            if achse == 0:
                lat += diff
            else:
                lon += diff
        punkte.append((lat / 1e5, lon / 1e5))
    return punkte


def lies_skript(js: str) -> dict[str, list[tuple[float, float]]]:
    """{sid: Strecke}; mehrere Eintraege einer sid werden hintereinandergehaengt. Unplausible Linien fallen weg."""
    strecken: dict[str, list[tuple[float, float]]] = {}
    for _zid, sid, roh in _EINTRAG.findall(js):
        try:
            punkte = dekodiere(roh.replace("\\\\", "\\").replace("\\/", "/"))
        except IndexError:
            continue
        if len(punkte) < 2 or not all(_BBOX[0] <= la <= _BBOX[2] and _BBOX[1] <= lo <= _BBOX[3] for la, lo in punkte):
            continue
        strecken.setdefault(sid, []).extend(punkte)
    return strecken


def hole_strecken(fetcher: Fetcher, seite_url: str, seite_html: str) -> tuple[dict[str, list[tuple[float, float]]], str | None]:
    """Strecken der Regionsseite -> ({sid: verdichteter Verlauf}, Warnung oder None)."""
    m = _SKRIPT.search(seite_html)
    if not m:
        return {}, "Streckenskript nicht gefunden, Seitenaufbau geaendert?"
    basis = re.match(r"https?://[^/]+", seite_url).group(0)
    try:
        js = fetcher.get(basis + m.group(1))
    except HttpFehler as e:
        return {}, f"Streckenskript: HTTP {e.status}"
    return {sid: v for sid, p in lies_skript(js).items() if (v := _vereinfache(p, 150))}, None
