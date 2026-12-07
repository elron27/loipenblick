"""Adapter fuer die Schwaebische Alb (P50): Loipen- und Schneebericht von Sphaere-Online (biosphaere-alb.com).

Befund des Schnappschusses vom 2.12.2026 (tests/fixtures/alb-sphaere/2026-12-02/): ein WordPress-Beitrag mit einer von
Hand gepflegten Tabelle "ORT / LOIPEN | Spur | Schnee | Aktualisiert | Skilift-Info". Je Ort eine Zeile: in der ersten
Zelle der Ortsname und frei formatiert die Loipen (Namen, Laengen, "nein" je Loipe), danach EIN Zustand fuer den Ort
(Spur "nein"/"ja"), Schneehoehe ("0 cm") und Datum ("28.11.2026"). Die Loipenlisten sind nicht maschinell lesbar
(mal Links, mal Aufzaehlung, mal Fliesstext), darum stehen die Loipen je Ort als Daten in config["loipen"]
(Name, Laenge, Technik, aus dem Bericht abgeschrieben); der Adapter liest je Ortszeile nur Spur, Schnee und Datum.
Ist eine Ortszeile nicht mehr zu finden, gibt es eine Warnung und der Lauf gilt als unvollstaendig (B28).
"Nein" heisst "nicht gespurt" und wird als geschlossen gelesen, "ja" als offen (nie beobachtet); "k. A.", "Status"
und leere Zellen ergeben "unbekannt".
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import parse_datum, parse_zahl
from loipen.models import Status, Technik

SPUR = {"nein": Status.GESCHLOSSEN, "ja": Status.OFFEN}


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall())).strip()


class SphaereAlbAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        zeilen: dict[str, list[str]] = {}
        for tr in sel.css("table tr"):
            zellen = [_text(td) for td in tr.css("td")]
            if len(zellen) >= 4 and zellen[0]:
                zeilen[zellen[0]] = zellen
        for e in config["loipen"]:
            zelle = next((z for kopf, z in zeilen.items() if kopf.startswith(e["zeile"])), None)
            d = LoipenDaten(source_key=e["key"], name=e["name"], source_url=url, gebiet_slug=e["gebiet"])
            d.laenge_km = e.get("laenge_km")
            d.technik = Technik(e.get("technik", "unbekannt"))
            d.nachtloipe = e.get("nachtloipe")
            if zelle is None:
                ergebnis.warnungen.append(f"Ortszeile '{e['zeile']}' fehlt (Seitenaufbau geaendert?)")
                ergebnis.vollstaendig = False
                ergebnis.loipen.append(d)
                continue
            spur = zelle[1].strip().lower()
            d.status = SPUR.get(spur, Status.UNBEKANNT)
            d.status_rohtext = zelle[1].strip() or None
            if spur and spur not in SPUR and spur not in ("k. a.", "status"):
                d.unbekannte_begriffe.append(("status", zelle[1]))
            schnee = re.match(r"(?:Schneeh[öo]he:\s*)?(\d+)\s*cm", zelle[2])
            d.schneehoehe_cm = int(schnee.group(1)) if schnee else None
            d.quelle_aktualisiert_at = parse_datum(zelle[3]) if d.status != Status.UNBEKANNT else None
            d.rohtext = f"{zelle[1]}; {zelle[2][:20]}; {zelle[3][:20]}"
            ergebnis.loipen.append(d)
        return ergebnis
