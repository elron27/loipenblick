"""Adapter fuer Ortsseiten im Salzburger Land ohne gemeinsamen Baukasten (P81, P84, 24.12.2026).

Befund der Schnappschuesse vom 24.12.2026:
- annaberg-lungoetz.com/de/winter/langlaufen.html (tests/fixtures/lammertal/2026-12-24/langlaufen.html): je Loipe eine Karte
  (article.compact-activity-card) mit Name, Strecke ("10,3 km"), Ort, Schwierigkeit und Zustand. Der Zustand steht als Klasse
  trail-open, trail-closed oder trail-unknown und als Wort (Geoeffnet, Gesperrt, Keine Meldung); mit Meldung nennt die Karte
  auch deren Tag ("Stand 24.12.2026", time[datetime]). Die Technik ist der erste Absatz im Aufklappteil. Die Seite fuehrt auch
  die Loipen der Nachbarorte (St. Martin, Gosau, Abtenau, Postalm); welche Orte zaehlen, sagt gebiet_map.
  Beschreibungen und Links zu Outdooractive werden nicht uebernommen (E-40).
- raurisertal.at/de/winter/aktiv-im-winter/langlauf (tests/fixtures/raurisertal/2026-12-24/langlauf.html): ein Absatz
  "Loipen Info: (Stand 21.12.2026) Folgende Langlauf Loipen sind im Raurisertal geoeffnet:" mit einer Liste ("L4 - Bodenhaus"),
  darunter eine Tabelle mit Nummer, Name, Laenge und Einstieg der vier Loipen. Wer nicht in der Liste steht, ist geschlossen.
  Seit 30.12.2026 (Schnappschuss 2027-01-01) steht der Satz in einem eigenen Absatz und die Liste nennt Namen statt Nummern
  ("Lohningwiese, Steinbruch", "Buchebenloipe").
"""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_schwierigkeit, parse_zahl
from loipen.adapters.tirolat import slug
from loipen.models import Status, Technik

WIEN = ZoneInfo("Europe/Vienna")
TAG = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
BEREICH = re.compile(r"\bL\s?\d+\s*(?:bis|-|–)\s*L?\s?\d")
SPERRE = re.compile(r"geschlossen|gesperrt|\bnicht\b|\bkeine?\b|\bab\b", re.I)
KARTE_ZUSTAND = {"trail-open": Status.OFFEN, "trail-closed": Status.GESCHLOSSEN, "trail-unknown": Status.UNBEKANNT}


def _text(sel) -> str:
    return re.sub(r"\s+", " ", sel.xpath("normalize-space()").get(default="")).strip()


def tag(text: str | None) -> datetime | None:
    """'Stand 24.12.2026' -> 24.12.2026 0 Uhr Ortszeit; ohne lesbares Datum None."""
    m = TAG.search(text or "")
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1]), tzinfo=WIEN)
    except ValueError:
        return None


def technik(text: str) -> Technik:
    klassisch, skating = "klassisch" in text.lower(), "skating" in text.lower()
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


class LammertalAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        for karte in sel.css("article.compact-activity-card"):
            name = _text(karte.css(".compact-card-image-title strong"))
            ort = _text(karte.css(".tile-town"))
            if not name or ort in config.get("auslassen_orte", []):
                continue
            gebiet = config["gebiet_map"].get(ort)
            if gebiet is None:
                ergebnis.warnungen.append(f"Loipe an unbekanntem Ort uebersprungen: {name} ({ort})")
                continue
            d = LoipenDaten(source_key=slug(f"{ort} {name}"), name=name, source_url=url, gebiet_slug=gebiet, startpunkt=ort)
            schilder = karte.css(".compact-card-labels > span")
            stufe = next((_text(s) for s in schilder if "compact-level" in (s.attrib.get("class") or "")), "")
            if stufe:
                d.schwierigkeit, bekannt = normiere_schwierigkeit(stufe)
                if not bekannt:
                    d.unbekannte_begriffe.append(("schwierigkeit", stufe))
            zustand = next((s for s in schilder if "trail-" in (s.attrib.get("class") or "")), None)
            wort = _text(zustand) if zustand is not None else ""
            klasse = next((k for k in (zustand.attrib["class"].split() if zustand is not None else []) if k.startswith("trail-")), "")
            if klasse in KARTE_ZUSTAND:
                d.status = KARTE_ZUSTAND[klasse]
            else:
                d.unbekannte_begriffe.append(("status", klasse or wort or "kein Zustand"))
            d.status_rohtext = wort or None
            strecke = karte.xpath(".//span[@title='Strecke']//span[@class='sr-only'][last()]")
            d.laenge_km = parse_zahl(_text(strecke))
            absaetze = [_text(p) for p in karte.css(".compact-card-body p")]
            d.technik = technik(absaetze[0]) if absaetze else Technik.UNBEKANNT
            d.quelle_aktualisiert_at = next((tag(a) for a in absaetze if a.startswith("Stand")), None)
            d.nachtloipe = True if "flutlicht" in name.lower() and "verbindung" not in name.lower() else None
            d.rohtext = f"{name} · {ort} · {wort}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipenkarten gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis


def _erstes_wort(name: str) -> str:
    """'Buchebenloipe' und 'Bucheben Loipe' -> 'bucheben'; '' wenn nichts uebrig bleibt ('alle Loipen')."""
    worte = re.sub(r"loipen?\b", " ", name.lower()).split()
    return worte[0] if worte else ""


class RaurisAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        info = sel.xpath("//p[contains(., 'Loipen Info')][1]")
        satz = _text(info)
        stand = tag(satz)
        if "Folgende" not in satz:  # Satz im naechsten Absatz (seit 30.12.2026)
            info = info.xpath("following-sibling::*[1][self::p][starts-with(normalize-space(), 'Folgende')]")
            satz = f"{satz} {_text(info)}".strip()
        punkte = [_text(li) for li in info.xpath("following-sibling::*[1][self::ul]/li")]
        punkte = [p for p in punkte if p]
        nummern = {}  # erstes Wort des Namens in der Tabelle -> Nummer
        for zeile in sel.xpath("//tr[td[1][starts-with(normalize-space(), 'Nr.')]]"):
            nr, wort = parse_zahl(_text(zeile.xpath("td[1]"))), _erstes_wort(_text(zeile.xpath("td[2]")).split("[")[0])
            if nr is not None and wort:
                nummern[wort] = int(nr)

        def genannt(punkt: str) -> set[int]:
            """Nummern eines Listenpunkts; ohne "L4" nach dem Namen. Ein Zusatz wie "Steinbruch" (Abschnitt der L3) stoert nicht."""
            mit_nummer = {int(n) for n in re.findall(r"\bL\s?(\d+)\b", punkt)}
            return mit_nummer or {nummern[w] for teil in re.split(r"[,/;]| und ", punkt) if (w := _erstes_wort(teil)) in nummern}
        offen = set().union(*(genannt(p) for p in punkte))
        # Nur ein Satz, der offene Loipen ankuendigt, mit Datum und lauter erkannten Nummern sagt etwas ueber die uebrigen
        # ("nicht geöffnet", "L1 bis L4" und Punkte ohne Nummer sind nicht eindeutig)
        klar = "geöffnet" in satz and not re.search(r"geschlossen|\bnicht\b|\bkeine?\b", satz)
        lesbar = bool(stand) and klar and all(genannt(p) and not BEREICH.search(p) and not SPERRE.search(p) for p in punkte)
        if not lesbar or not punkte:
            ergebnis.warnungen.append(f"Loipen Info nicht eindeutig lesbar: {satz[:160]} {punkte}")
        for zeile in sel.xpath("//tr[td[1][starts-with(normalize-space(), 'Nr.')]]"):
            nummer = parse_zahl(_text(zeile.xpath("td[1]")))
            angabe = _text(zeile.xpath("td[2]"))
            name = angabe.split("[")[0].strip()
            if nummer is None or not name:
                continue
            nummer = int(nummer)
            gebiet = config.get("gebiet_map", {}).get(nummer, config["default_gebiet"])
            d = LoipenDaten(source_key=f"l{nummer}", name=f"L{nummer} {name}", source_url=url, gebiet_slug=gebiet)
            d.laenge_km = parse_zahl(angabe[len(name):])
            d.startpunkt = _text(zeile.xpath("td[3]")).split("Achtung")[0].removeprefix("Einstieg").strip(" .") or None
            if lesbar and punkte:
                d.status = Status.OFFEN if nummer in offen else Status.GESCHLOSSEN
                d.quelle_aktualisiert_at = stand
                d.status_rohtext = "geöffnet" if nummer in offen else "nicht als geöffnet genannt"
            d.rohtext = f"{satz[:200]} {'; '.join(punkte)}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipentabelle gefunden, Seitenaufbau geaendert?")
            ergebnis.vollstaendig = False
        return ergebnis


__all__ = ["LammertalAdapter", "RaurisAdapter"]
