"""Adapter D: Landesportal tirol.at (Tirol Werbung, System Nefos), HTML (P14, P18, U30).

Befund der Schnappschuesse vom 12.11.2026 (tests/fixtures/tirol/2026-11-12/):
- Die Loipenliste enthaelt im Attribut data-markers eine JSON-Liste aller Tiroler Loipen
  (Name, Koordinate, Kennung addressbase_<n>). Ein Abruf reicht fuer ganz Tirol.
- Mit dem Filter addressbaseOpened=OPEN enthaelt dieselbe Liste nur die geoeffneten Loipen.
  tirol.at nennt kein Praeparierdatum (Blindspot 1), das Datum bleibt leer (U30).
- Der Filter kennt drei Werte (Schnappschuesse vom 23.12.2026): OPEN 180, PARTIALLY_OPEN 17 ("Teilweise
  geöffnet") und CLOSED 360 Loipen, ohne Ueberschneidung und passend zu den Detailseiten. Rund 75 Eintraege
  stehen in keiner der drei Listen: Fuer sie nennt tirol.at keinen Zustand, sie gelten als unbekannt. Bis
  dahin wurde nur OPEN gelesen und alles andere als geschlossen gezeigt, auch die teilweise geoeffneten.
- Laenge, Schwierigkeit, Stile, Beleuchtung, Startpunkt und Tourismusverband stehen nur auf der
  Detailseite. Je Lauf werden hoechstens config["details_pro_lauf"] Detailseiten im Wechsel
  abgerufen; Stammdaten bleiben in der Datenbank, bis eine neue Seite sie aendert.
- Die GPX-Strecken liegen auf tirol.mapservices.eu und sind dort per robots.txt gesperrt (P17):
  Die Detailseite selbst traegt den Verlauf aber als Polylinie im Attribut data-marker der Karte
  (Befund 10.12.2026, tests/fixtures/tirol/2026-11-13/snowfactory-loipe-seefeld.html). Den liest
  parse_detail; scripts/tirolat_details.py legt die Verlaeufe aller Loipen in
  config/stammdaten/tirolat-verlauf.json ab (config["verlauf_datei"]), damit Rundkurs, Laenge und Strecke
  auch fuer Loipen ohne Detailabruf im Lauf bekannt sind (Plan Datenluecken, Stufe 2).

Welche Loipen uebernommen werden, steht in sources.yaml: Jede Loipe gehoert zum naechsten Gebiet
aus config["gebiete"] (Koordinaten aus gebiete.yaml, hier als config["gebiet_punkte"]), wenn es
naeher als config["radius_km"] liegt. Eine neue Region = neue Gebiete in beiden Dateien (P14 AK 2).
Seit 12.11.2026 sind alle 701 Loipen der Karte zugeordnet (66 Tiroler Gebiete plus Bayrischzell, das
tirol.at mitfuehrt). Gleiche Namen teilen sich zunaechst eine geratene Detailadresse; die Kennungspruefung
meldet das, der richtige Pfad kommt dann aus den Listeneintraegen oder aus config["slugs"].

Tote Detailseiten (B29, Worker-Log vom 20.11.2026): Rund 15 geratene Detailadressen liefern 404, und
/loipen/bichlachrunde leitet auf /wandern/wandertouren/bichlachrunde um. Solche Loipen stehen weiter auf
der Karte und behalten Status und Lage aus der Liste. Ihre Detailseite wird aber TOTE_DETAILS_TAGE lang
nicht mehr abgerufen, damit sie nicht in jedem Lauf das Kontingent der Detailseiten aufbrauchen, und
die Daten einer Seite ausserhalb der Loipen (Wandertour) werden nicht uebernommen.
"""

import html as htmllib
import json
import logging
import math
import re
import time
from functools import lru_cache
from pathlib import Path

from loipen.details import merkmale_aus
from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.stammdaten import KEIN_ZUSTAND
from loipen.fetcher import HttpFehler
from loipen.adapters.normalisierung import normiere_schwierigkeit, normiere_zustand, parse_zahl, slugify
from loipen.models import Status, Technik

log = logging.getLogger("loipen.adapters.tirolat")

LISTE = "/aktivitaeten/sport/langlaufen/loipen"
TOTE_DETAILS_TAGE = 7
OFFEN_FILTER = "addressbaseOpened%5B209%5D%5B%5D=OPEN"
TEIL_FILTER = "addressbaseOpened%5B209%5D%5B%5D=PARTIALLY_OPEN"
ZU_FILTER = "addressbaseOpened%5B209%5D%5B%5D=CLOSED"
# Eintraege der Karte, die keine Loipen sind (Skischulen, Verleih, Geschaefte)
# Zeigt die gefilterte Liste praktisch alles, wirkt der Filter nicht mehr: dann waeren alle Loipen faelschlich "offen"
FILTER_VERDACHT_AB, FILTER_VERDACHT_ANTEIL = 20, 0.98
# Stehen so viele Loipen zugleich in zwei der Listen (offen, teilweise, geschlossen), wirkt ein Filter nicht mehr
FILTER_DOPPELT_MAX = 5
KEINE_LOIPE = re.compile(r"schule|rental|store|verleih|shop|sport mit style", re.I)

TECHNIK = {
    "klassisch": Technik.KLASSISCH,
    "skating": Technik.SKATING,
    "skating / klassisch": Technik.BEIDES,
    "klassisch / skating": Technik.BEIDES,
}


def slug(titel: str) -> str:
    """Adresse der Detailseite wie bei tirol.at: 'KU1 Weissach I' -> 'ku1-weissach-i'.

    Bei gleichen Namen haengt tirol.at -2, -3 an; das laesst sich nicht ableiten. Dann prueft der
    Adapter die Kennung auf der Seite und meldet eine Warnung; config["slugs"] legt den Pfad fest.
    Pfade aus den mitgelieferten Listeneintraegen (data-ident + Link) gehen vor.
    """
    return slugify(titel)


def listen_pfade(seite: str) -> dict[str, str]:
    """Kennung -> Pfad der Detailseite aus den Listeneintraegen einer Listenseite."""
    pfade = {}
    for ident, pfad in re.findall(
            r'<article class="list__article[^"]*" data-ident="([^"]+)"[\s\S]*?href="[^"]*/loipen/([^"/?#]+)"', seite):
        pfade.setdefault(ident, pfad)
    return pfade


_LISTEN_ARTIKEL = re.compile(r'<article class="list__article[^"]*" data-ident="([^"]+)"([\s\S]*?)</article>')
_LISTEN_FELD = re.compile(r'<span class="hide">([^<]*)</span>\s*<span class="text">([^<]*)</span>')


def listen_daten(seite: str) -> dict[str, dict]:
    """Kennung -> Laenge, Schwierigkeit, Stile aus den Listeneintraegen (13.11.2026).

    Jeder Eintrag der Liste nennt dieselben Kerndaten wie die Detailseite. Ueber die Liste der
    geoeffneten Loipen kommen so alle offenen Loipen in wenigen Abrufen zu ihrer Laenge, statt erst
    nach Tagen ueber die Detailseiten im Wechsel."""
    daten: dict[str, dict] = {}
    for ident, rumpf in _LISTEN_ARTIKEL.findall(seite):
        felder = {_text(k).rstrip(":").strip(): _text(v) for k, v in _LISTEN_FELD.findall(rumpf)}
        d: dict = {}
        if felder.get("Länge"):
            d["laenge_km"] = laenge_km(felder["Länge"])
        if felder.get("Schwierigkeit"):
            d["schwierigkeit"] = felder["Schwierigkeit"]
        stil = next((v for v in felder.values() if v.lower().startswith("stil:")), None)
        if stil:
            d["stile"] = stil.split(":", 1)[1].strip()
        daten.setdefault(ident, d)
    return daten


def naechste_seite(seite: str) -> str | None:
    """Adresse der naechsten Listenseite (data-pagination-next), sonst None."""
    m = re.search(r'data-pagination-next="([^"]+)"', seite)
    return htmllib.unescape(m.group(1)) if m else None


def technik_aus_stilen(stile: str) -> Technik:
    """'skating, klassisch' (Liste) oder 'Skating / Klassisch' (Detailseite) -> Technik."""
    t = stile.lower()
    if t in TECHNIK:
        return TECHNIK[t]
    k, s = "klassisch" in t, "skating" in t
    return Technik.BEIDES if k and s else Technik.KLASSISCH if k else Technik.SKATING if s else Technik.UNBEKANNT


def marker(seite: str) -> list[dict]:
    treffer = re.search(r'data-markers="([^"]*)"', seite)
    if not treffer:
        raise ValueError("tirol.at: Liste ohne data-markers, Seitenaufbau geaendert?")
    return json.loads(htmllib.unescape(treffer.group(1)))


def _abstand_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot((a[0] - b[0]) * 111.2, (a[1] - b[1]) * 111.2 * math.cos(math.radians(a[0])))


def laenge_km(text: str) -> float | None:
    """'2,5 km' -> 2.5, '700 m' -> 0.7 (kurze Loipen gibt tirol.at in Metern an)."""
    zahl = parse_zahl(text)
    if zahl is None:
        return None
    return round(zahl / 1000, 2) if re.search(r"\d\s*m\b", text) and "km" not in text else zahl


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _ort(text: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]+", "", text.lower())


VERLAUF_MAX_PUNKTE = 120


def verlauf_aus_karte(seite: str) -> list[tuple[float, float]] | None:
    """Streckenverlauf aus der Karte der Detailseite (data-marker, "polylines"), ausgeduennt; None ohne genau eine Linie."""
    from loipen.adapters.tourinfra import _vereinfache

    for roh in re.findall(r'data-marker="([^"]*polylines[^"]*)"', seite):
        try:
            m = json.loads(htmllib.unescape(roh))
        except ValueError:
            continue
        linien = [l for l in (m.get("polylines") or []) if isinstance(l, list) and len(l) >= 2] if isinstance(m, dict) else []
        if len(linien) == 1:
            return _vereinfache(linien[0], VERLAUF_MAX_PUNKTE)
    return None


@lru_cache(maxsize=2)
def gespeicherte_verlaeufe(pfad: str) -> dict[str, list]:
    p = Path(pfad)
    if not p.is_absolute():
        p = Path(__file__).resolve().parent.parent.parent / p
    return json.loads(p.read_text(encoding="utf-8")).get("verlaeufe", {}) if p.exists() else {}


def parse_detail(seite: str) -> dict:
    """Felder einer Detailseite. Fehlt ein Feld, fehlt der Schluessel."""
    d: dict = {}
    # "Heute geöffnet" gehoert zu einem Gastbetrieb, den die Seite unten empfiehlt, nicht zur Loipe (Mieming, 23.12.2026)
    if (m := re.search(r"data-openinghours-text>([^<]*)<", seite)) and not _text(m.group(1)).startswith("Heute"):
        d["status"] = _text(m.group(1))
    if m := re.search(r'Schwierigkeitsgrad:</span>([^<]*)<', seite):
        d["schwierigkeit"] = _text(m.group(1))
    if m := re.search(r'Streckenlänge:</span>([^<]*)<', seite):
        d["laenge_km"] = laenge_km(m.group(1))
    for feld, kopf in (("startpunkt", "Ausgangspunkt"), ("endpunkt", "Endpunkt"), ("stile", "Stile")):
        if m := re.search(rf'<h3 class="headline">{kopf}</h3><div class="text">([\s\S]*?)</div>', seite):
            d[feld] = _text(m.group(1))
    merkmale = []
    for block in re.findall(r'<section class="factsCheckmarks">([\s\S]*?)</section>', seite):
        merkmale += [_text(x) for x in re.findall(r'<li class="listItem">([\s\S]*?)</li>', block)]
    d["merkmale"] = merkmale
    # P43: hoechster Punkt, Kondition und Technik (1 bis 6), Einkehr
    if m := re.search(r'<span class="label">Höchster Punkt</span><span class="data">([\d.]+)\s*m<', seite):
        d["hoechster_punkt_m"] = int(m.group(1).replace(".", ""))
    for feld, kopf in (("kondition", "Kondition"), ("technik_note", "Technik")):
        if m := re.search(rf'<span class="label">{kopf}\s*</span><span class="data">(\d)\s*/\s*6<', seite):
            d[feld] = int(m.group(1))
    d["einkehr"] = "Einkehrmöglichkeiten" in seite
    if m := re.search(r"Quelle: ([^<]*)<", seite):
        d["verband"] = _text(m.group(1))
    if m := re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', seite):
        try:
            ld = json.loads(m.group(1))
            geo = ld.get("geo") or {}
            if geo.get("latitude") is not None:
                d["lat"], d["lon"] = float(geo["latitude"]), float(geo["longitude"])
            if ld.get("identifier") is not None:
                d["kennung"] = str(ld["identifier"])
            if ld.get("url"):
                d["url"] = ld["url"]
        except (ValueError, TypeError):
            pass
    if verlauf := verlauf_aus_karte(seite):
        d["verlauf"] = verlauf
    return d


class TirolAtAdapter:
    braucht_bestand = True  # der Ablauf gibt config["_mit_laenge"] mit (siehe _details)

    def __init__(self, uhr=time.time):
        self._uhr = uhr
        # Kennung -> Zeitpunkt, seit dem die Detailseite 404 liefert oder keine Loipe mehr ist (B29).
        # Lebt im Speicher des Workers; nach einem Neustart wird jede tote Seite einmal neu versucht.
        self._tote_details: dict[str, float] = {}

    def _tot(self, ident: str) -> bool:
        seit = self._tote_details.get(ident)
        if seit is None:
            return False
        if self._uhr() - seit > TOTE_DETAILS_TAGE * 86400:
            del self._tote_details[ident]
            return False
        return True

    def _details(self, gewaehlt: list[tuple[dict, str]], je_lauf: int, mit_laenge: set | None,
                 aus_liste: dict[str, dict]) -> set[int]:
        """Detailseiten dieses Laufs. Kennt der Ablauf den Bestand (config["_mit_laenge"]), kommen zuerst
        Loipen ohne Laenge dran, die auch die Liste nicht nennt; der Rest des Kontingents im Wechsel."""
        block = list(self._auswahl(len(gewaehlt), je_lauf))
        if mit_laenge is None:
            return {i for i in block if not self._tot(gewaehlt[i][0]["ident"])}
        fehlend = [i for i, (m, _) in enumerate(gewaehlt)
                   if m["ident"] not in mit_laenge and not self._tot(m["ident"]) and (aus_liste.get(m["ident"]) or {}).get("laenge_km") is None]
        auswahl = set(fehlend[:je_lauf])
        for i in block:
            if len(auswahl) >= je_lauf:
                break
            if not self._tot(gewaehlt[i][0]["ident"]):
                auswahl.add(i)
        return auswahl

    def _auswahl(self, n: int, je_lauf: int) -> range:
        """Welche Detailseiten in diesem Lauf drankommen: Bloecke im Wechsel nach Stunde."""
        if n == 0 or je_lauf <= 0:
            return range(0)
        bloecke = math.ceil(n / je_lauf)
        block = int(self._uhr() // 3600) % bloecke
        return range(block * je_lauf, min(n, (block + 1) * je_lauf))

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        basis = base_url.rstrip("/")
        liste_url = basis + config.get("liste_pfad", LISTE)
        liste = fetcher.get(liste_url)
        offen_seite = fetcher.get(f"{liste_url}?{config.get('offen_filter', OFFEN_FILTER)}")
        teil_seite = fetcher.get(f"{liste_url}?{config.get('teil_filter', TEIL_FILTER)}")
        zu_seite = fetcher.get(f"{liste_url}?{config.get('zu_filter', ZU_FILTER)}")
        alle = marker(liste)
        offen, teil, zu = ({m["ident"] for m in marker(s)} for s in (offen_seite, teil_seite, zu_seite))
        kennungen = {m["ident"] for m in alle if m.get("ident")}
        doppelt = len(offen & teil | offen & zu | teil & zu)
        # Stehen alle Loipen unter "geschlossen", obwohl einige offen sind, wirkt dieser Filter nicht (auch bei wenigen offenen)
        filter_defekt = (len(kennungen) >= FILTER_VERDACHT_AB
                         and (len((offen | teil) & kennungen) >= FILTER_VERDACHT_ANTEIL * len(kennungen)
                              or doppelt > FILTER_DOPPELT_MAX or (bool(offen | teil) and kennungen <= zu)))
        if filter_defekt:
            ergebnis.vollstaendig = False  # B28: der letzte bekannte Zustand bleibt stehen
            ergebnis.warnungen.append(
                f"Filter nach Zustand wirkt nicht ({len((offen | teil) & kennungen)} von {len(kennungen)} offen "
                f"oder teilweise offen, {doppelt} in zwei Listen), Status nicht übernommen")
        # Listeneintraege: erste Seite der Gesamtliste und alle Seiten der geoeffneten Loipen
        aus_liste = {**listen_daten(liste), **listen_daten(zu_seite), **listen_daten(teil_seite), **listen_daten(offen_seite)}
        weitere = int(config.get("offen_seiten_max", 20)) - 1
        for art, seite in (("geöffneten", offen_seite), ("teilweise geöffneten", teil_seite)):
            while weitere > 0 and (naechste := naechste_seite(seite)):
                weitere -= 1
                try:
                    seite = fetcher.get(naechste)
                except Exception as e:  # fehlt eine Folgeseite, bleiben die Daten der ersten
                    ergebnis.warnungen.append(f"Liste der {art} Loipen: {naechste} nicht lesbar ({type(e).__name__})")
                    break
                for k, v in listen_daten(seite).items():
                    aus_liste.setdefault(k, v)
        bekannte_pfade = {**listen_pfade(liste), **listen_pfade(zu_seite), **listen_pfade(teil_seite), **listen_pfade(offen_seite),
                          **(config.get("slugs") or {})}

        punkte = {s: tuple(p) for s, p in (config.get("gebiet_punkte") or {}).items()}
        erlaubt = [s for s in config.get("gebiete", []) if s in punkte]
        for s in config.get("gebiete", []):
            if s not in punkte:
                ergebnis.warnungen.append(f"Gebiet {s} ohne Koordinate in gebiete.yaml, nicht zugeordnet")
        radius = float(config.get("radius_km", 5))

        gewaehlt: list[tuple[dict, str]] = []
        for m in alle:
            titel = re.sub(r"\s+", " ", m.get("title") or "").strip()
            if not titel or not m.get("ident") or not m.get("latlng"):
                continue
            if not (m.get("icon") or {}).get("id", "").startswith("ski-langlauf") or KEINE_LOIPE.search(titel):
                continue
            pos = (float(m["latlng"][0]), float(m["latlng"][1]))
            naechstes = min(erlaubt, key=lambda s: _abstand_km(pos, punkte[s]), default=None)
            if naechstes and _abstand_km(pos, punkte[naechstes]) <= radius:
                gewaehlt.append(({**m, "title": titel}, naechstes))
        gewaehlt.sort(key=lambda x: x[0]["ident"])

        mit_laenge = config.get("_mit_laenge")
        details = self._details(gewaehlt, int(config.get("details_pro_lauf", 20)),
                                set(mit_laenge) if mit_laenge is not None else None, aus_liste)
        tot: list[str] = []
        for i, (m, gebiet) in enumerate(gewaehlt):
            pfad = bekannte_pfade.get(m["ident"]) or slug(m["title"])
            url = f"{basis}{config.get('liste_pfad', LISTE)}/{pfad}"
            d = LoipenDaten(source_key=m["ident"], name=m["title"], source_url=url, gebiet_slug=gebiet)
            d.lat, d.lon = float(m["latlng"][0]), float(m["latlng"][1])
            if m["ident"] in offen:
                d.status, d.status_rohtext = Status.OFFEN, "tirol.at: geöffnet"
            elif m["ident"] in teil:
                d.status, d.status_rohtext = Status.EINGESCHRAENKT, "tirol.at: teilweise geöffnet"
            elif m["ident"] in zu:
                d.status, d.status_rohtext = Status.GESCHLOSSEN, "tirol.at: geschlossen"
            else:
                d.status, d.status_rohtext = Status.UNBEKANNT, "tirol.at: kein Zustand angegeben"
                d.rohtext = None if filter_defekt else KEIN_ZUSTAND  # P103: Seite erklaert "Quelle meldet keinen Zustand"
            if filter_defekt:
                d.status, d.status_rohtext = Status.UNBEKANNT, "tirol.at: Filter nach Zustand wirkt nicht"
            self._liste(d, aus_liste.get(m["ident"]))
            if config.get("verlauf_datei") and (v := gespeicherte_verlaeufe(config["verlauf_datei"]).get(m["ident"])):
                d.verlauf = [tuple(p) for p in v]
            if i in details:
                try:
                    if not self._detail(d, fetcher.get(url), ergebnis):
                        self._tote_details[m["ident"]] = self._uhr()
                except HttpFehler as e:
                    if e.status in (404, 410):
                        self._tote_details[m["ident"]] = self._uhr()
                        tot.append(m["title"])
                    else:
                        ergebnis.warnungen.append(f"{m['title']}: Detailseite nicht lesbar (HTTP {e.status})")
                except Exception as e:  # eine fehlende Detailseite stoppt die anderen nicht
                    ergebnis.warnungen.append(f"{m['title']}: Detailseite nicht lesbar ({type(e).__name__}: {e})")
            ergebnis.loipen.append(d)
        if tot:
            # eine Sammelwarnung statt einer je Seite; die Loipen bleiben mit den Daten der Liste
            ergebnis.warnungen.append(
                f"{len(tot)} Detailseiten nicht gefunden (404), {TOTE_DETAILS_TAGE} Tage ausgesetzt: "
                + ", ".join(tot[:5]) + (" …" if len(tot) > 5 else ""))
        return ergebnis

    @staticmethod
    def _liste(d: LoipenDaten, f: dict | None) -> None:
        """Kerndaten aus dem Listeneintrag; eine abgerufene Detailseite ueberschreibt sie danach."""
        if not f:
            return
        d.laenge_km = f.get("laenge_km")
        if f.get("schwierigkeit"):
            d.schwierigkeit, _ = normiere_schwierigkeit(f["schwierigkeit"])
        if f.get("stile"):
            d.technik = technik_aus_stilen(f["stile"])

    @staticmethod
    def _detail(d: LoipenDaten, seite: str, ergebnis: AdapterErgebnis) -> bool:
        """Uebernimmt die Detailseite. False, wenn sie keine Loipe (mehr) beschreibt."""
        f = parse_detail(seite)
        if f.get("url") and LISTE not in f["url"]:
            # Umleitung auf eine andere Kategorie (z. B. Wandertour): nichts uebernehmen
            ergebnis.warnungen.append(f"{d.name}: Detailseite leitet auf {f['url']} um, keine Loipe mehr")
            return False
        if f.get("kennung") and f"addressbase_{f['kennung']}" != d.source_key:
            ergebnis.warnungen.append(
                f"{d.name}: Detailseite {d.source_url} gehoert zu addressbase_{f['kennung']}, "
                "Pfad in config.slugs eintragen")
            return True
        if "status" in f:
            _, bekannt = normiere_zustand(f["status"])
            if not bekannt:
                d.unbekannte_begriffe.append(("status", f["status"]))
        if f.get("schwierigkeit"):
            d.schwierigkeit, bekannt = normiere_schwierigkeit(f["schwierigkeit"])
            if not bekannt:
                d.unbekannte_begriffe.append(("schwierigkeit", f["schwierigkeit"]))
        if f.get("laenge_km") is not None:
            d.laenge_km = f["laenge_km"]
        if f.get("stile"):
            d.technik = technik_aus_stilen(f["stile"])
            if d.technik == Technik.UNBEKANNT:
                d.unbekannte_begriffe.append(("technik", f["stile"]))
        d.nachtloipe = "Beleuchtet" in f["merkmale"]
        if f.get("startpunkt"):
            d.startpunkt = f["startpunkt"]
            if f.get("endpunkt"):
                # D28: gleiche Orte = Rundkurs, verschiedene = kein Rundkurs (Schreibweise ohne Leer- und Satzzeichen)
                d.rundkurs = _ort(f["endpunkt"]) == _ort(f["startpunkt"])
        if "lat" in f:
            d.lat, d.lon = f["lat"], f["lon"]
        if f.get("verlauf"):
            d.verlauf = f["verlauf"]
        if f.get("url"):
            d.source_url = f["url"]
        d.rohtext = json.dumps({k: f.get(k) for k in ("status", "verband", "merkmale")}, ensure_ascii=False)
        # P43: Stammdaten bleiben an der Loipe, auch wenn spaetere Laeufe die Detailseite nicht lesen
        merkmale, unbekannt = merkmale_aus(f["merkmale"] + (["Einkehrmöglichkeit"] if f.get("einkehr") else []))
        d.unbekannte_begriffe += [("merkmal", u) for u in unbekannt]
        d.stammdaten = {k: f[k] for k in ("hoechster_punkt_m", "kondition", "technik_note") if f.get(k) is not None}
        if merkmale:
            d.stammdaten["merkmale"] = merkmale
        return True
