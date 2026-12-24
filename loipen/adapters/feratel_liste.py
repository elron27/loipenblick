"""Adapter feratel_liste: Loipenstatus-Liste, die eine Ortsseite mit dem feratel-Shortcode ausgibt (P61, 17.12.2026).

Erste Quelle: oberwiesenthal.de/langlauf (Kurort Oberwiesenthal, Erzgebirge). Die Seite rendert den Abschnitt
"Status der Loipen" serverseitig, wir lesen nur die Ortsseite selbst, nicht feratel.

Befund des Schnappschusses vom 17.12.2026 (tests/fixtures/oberwiesenthal/2026-12-17/langlauf.html):
- div.liste > div.fer_row je Loipe: span.fer_name "L2 Aussichtsloipe 6,8 km mittelschwer" (Kuerzel, Name, Laenge,
  Schwierigkeit in einem Text), span.fer_type "Langlaufloipe" oder "Wanderweg" (Skiwanderweg, nur im Rohtext),
  div.fer_anz mit Klasse "status open" (geoeffnet) oder "status closed" (geschlossen).
- Kein Stand und keine Uhrzeit: quelle_aktualisiert_at bleibt leer, die Seite zeigt dann die Abrufzeit (B6).
- Keine Technik, keine Koordinaten.
- Am 23.12.2026 standen zwei der zwoelf Loipen anders als am 17.12. (L2 zu, S2 offen): Die Stadt pflegt die Liste.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.tirolat import slug
from loipen.models import Schwierigkeit, Status

STATUS = {"open": Status.OFFEN, "closed": Status.GESCHLOSSEN}
KM = re.compile(r"\s*(\d+(?:[.,]\d+)?)\s*km\b", re.I)
SCHWIERIGKEIT = re.compile(r"\s+(leicht|mittelschwer|mittel|schwer)\s*$", re.I)
STUFE = {"leicht": Schwierigkeit.LEICHT, "mittel": Schwierigkeit.MITTEL, "mittelschwer": Schwierigkeit.MITTEL,
         "schwer": Schwierigkeit.SCHWER}


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def zerlege(roh: str) -> tuple[str, float | None, Schwierigkeit]:
    """'L2 Aussichtsloipe 6,8 km mittelschwer' -> ('L2 Aussichtsloipe', 6.8, MITTEL)."""
    rest, stufe = roh.strip(), Schwierigkeit.UNBEKANNT
    m = SCHWIERIGKEIT.search(rest)
    if m:
        stufe, rest = STUFE[m.group(1).lower()], rest[:m.start()]
    laenge = None
    m = KM.search(rest)
    if m:
        laenge, rest = float(m.group(1).replace(",", ".")), (rest[:m.start()] + rest[m.end():])
    return re.sub(r"\s+", " ", rest).strip(), laenge, stufe


class FeratelListeAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        zeilen = sel.css("div.liste div.fer_row")
        if not zeilen:
            ergebnis.warnungen.append("Keine Loipen in der Statusliste gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
            return ergebnis
        for z in zeilen:
            roh = _text(z.css("span.fer_name"))
            if not roh:
                continue
            name, laenge, stufe = zerlege(roh)
            art = _text(z.css("span.fer_type"))
            if art.lower() == "wanderweg":
                art = "Skiwanderweg"
            # Schluessel ohne Laenge und Schwierigkeit, damit eine korrigierte km-Angabe keine neue Loipe ergibt
            d = LoipenDaten(source_key=slug(name), name=name, source_url=url, gebiet_slug=config["default_gebiet"])
            d.laenge_km, d.schwierigkeit = laenge, stufe
            klassen = (z.css("div.fer_anz::attr(class)").get() or "").split()
            anzeige = _text(z.css("div.fer_anz")).lstrip("x ").strip()
            treffer = [STATUS[k] for k in klassen if k in STATUS]
            if treffer:
                d.status = treffer[0]
            else:
                d.status = Status.UNBEKANNT
                d.unbekannte_begriffe.append(("status", " ".join(klassen) or anzeige))
            d.status_rohtext = anzeige or None
            d.rohtext = f"{roh} · {art} · {anzeige}".strip(" ·")
            # Die Art (Skiwanderweg) steht nur im Rohtext: hinweis bleibt frei fuer den Beleg-Hinweis (offen_beleg)
            ergebnis.loipen.append(d)
        return ergebnis
