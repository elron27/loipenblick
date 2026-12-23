"""Stammdaten einer Loipe mit Herkunft (D21, P42, P43, E-40).

Stammdaten sind Angaben, die sich selten aendern: Hoehenmeter, hoechster und tiefster Punkt, Dauer,
Kondition, Technikbewertung, Merkmale, Webcams. Sie kommen aus Detailseiten der Quellen (herkunft
"quelle"), aus dem Hoehenmodell ("berechnet"), aus OpenStreetMap ("osm") oder von Hand ("hand").

Regeln (D21):
- Jede Angabe traegt in Loipe.herkunft ihre Herkunft, eine Quell-URL und ein Pruefdatum.
- Eine Handangabe geht vor, eine automatische ueberschreibt sie nie. Eine Quellangabe geht einer
  berechneten vor.
- Gepflegte Stammdaten liegen als YAML unter config/stammdaten/ und werden bei jedem Lauf uebernommen:
  {quellen: {<quelle_key>: {<source_key>: {feld: wert, ..., url, geprueft_am}}}}
"""

from datetime import date
from pathlib import Path

from functools import lru_cache

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen.models import Loipe, Quelle

FELDER = ("hoehenmeter", "hoechster_punkt_m", "tiefster_punkt_m", "dauer_min", "kondition", "technik_note",
          "merkmale", "webcams")
# D28: Grundangaben der Loipe. Sie fuellen nur Luecken; eine Handangabe (hand.yaml) ueberschreibt auch Werte der Quelle.
SKALARE = ("laenge_km", "schwierigkeit", "technik", "rundkurs", "nachtloipe", "lat", "lon")
LEER = (None, "", "unbekannt")
RANG = {"hand": 4, "quelle": 3, "osm": 2, "berechnet": 1}

# D21 AK 2: feste Liste der Merkmale. Schluessel = gespeicherter Wert, Wert = Anzeigetext.
MERKMALE = {
    "einkehr": "Einkehr",
    "familientauglich": "familientauglich",
    "hoehenloipe": "Höhenloipe",
    "bergbahn": "mit Bergbahn erreichbar",
    "schneesicher": "schneesicher",
    "hundeloipe": "Hunde erlaubt",
    "kunstschnee": "Kunstschnee",
    "nachtloipe": "Nachtloipe",
    "kostenlos": "kostenlos",
}

# Begriffe der Quellen (klein geschrieben, ohne Klammerzusatz) -> Merkmal
BEGRIFFE = {
    "einkehrmöglichkeit": "einkehr",
    "einkehrmöglichkeiten": "einkehr",
    "mit einkehrmöglichkeit": "einkehr",
    "familientauglich": "familientauglich",
    "familienfreundlich": "familientauglich",
    "für familien geeignet": "familientauglich",
    "für kinder geeignet": "familientauglich",
    "höhenloipe": "hoehenloipe",
    "mit bergbahn/lift erreichbar": "bergbahn",
    "mit bergbahn erreichbar": "bergbahn",
    "mit lift erreichbar": "bergbahn",
    "schneesicher": "schneesicher",
    "hundeloipe": "hundeloipe",
    "hunde erlaubt": "hundeloipe",
    "mit hund": "hundeloipe",
    "kunstschnee": "kunstschnee",
    "beschneit": "kunstschnee",
    "nachtloipe": "nachtloipe",
    "beleuchtet": "nachtloipe",
    "flutlicht": "nachtloipe",
    "kostenfrei": "kostenlos",
    "kostenlos": "kostenlos",
}

# Merkmale der Quellen, die bewusst nicht uebernommen werden (Werbeetiketten ohne Nutzen fuer die Wahl)
IGNORIERT = {"highlight tour", "top tour", "ausgewiesene loipe", "geführte tour", "rundtour",
             "streckentour", "kulturell / historisch", "botanische highlights", "faunistische highlights",
             "geologische highlights", "aussichtsreich", "kulturell/historisch", "loipengütesiegel",
             "tiroler langlaufspezialisten",
             # tourinfra-Abzeichen ohne eigenes Merkmal (Sammellauf 24.11.2026)
             "marathonloipe", "senioren geeignet", "tourtipp", "umziehmöglichkeit", "überwiegend sonnig",
             "überwiegend schattig", "laufrichtungsempfehlung beachten", "schweiz mobil loipen"}


def normiere_merkmal(text: str) -> str | None:
    """'Höhenloipe (Großteil über 1000m)' -> 'hoehenloipe'; unbekannt -> None."""
    t = text.strip().lower()
    t = t.split("(")[0].strip()
    return BEGRIFFE.get(t)


def merkmale_aus(texte: list[str]) -> tuple[list[str], list[str]]:
    """Gibt (Merkmale der festen Liste, unbekannte Begriffe) zurueck."""
    gefunden: list[str] = []
    unbekannt: list[str] = []
    for text in texte:
        m = normiere_merkmal(text)
        if m:
            if m not in gefunden:
                gefunden.append(m)
        elif text.strip() and text.strip().lower().split("(")[0].strip() not in IGNORIERT:
            unbekannt.append(text.strip())
    return gefunden, unbekannt


def uebernimm_stammdaten(loipe: Loipe, werte: dict, herkunft: str, url: str | None = None,
                         geprueft_am: date | str | None = None) -> list[str]:
    """Setzt die Felder aus werte, die nicht leer sind und keine hoeherrangige Angabe ueberschreiben.

    Gibt die gesetzten Felder zurueck."""
    if herkunft not in RANG:
        raise ValueError(f"unbekannte Herkunft {herkunft!r}")
    stand = str(geprueft_am or date.today().isoformat())
    bisher = dict(loipe.herkunft or {})
    gesetzt = []
    for feld in SKALARE:
        wert = werte.get(feld)
        if wert in LEER:
            continue
        alt = bisher.get(feld)
        if alt and RANG.get(alt.get("herkunft"), 0) > RANG[herkunft]:
            continue
        if getattr(loipe, feld) not in LEER and herkunft != "hand":
            continue  # die Quelle der Loipe nennt den Wert selbst: Stammdaten fuellen nur Luecken
        setattr(loipe, feld, wert)
        bisher[feld] = {"herkunft": herkunft, "url": url or werte.get("url"), "geprueft_am": stand}
        if (werte.get("hinweise") or {}).get(feld):   # D28: eigener Satz zur Kennzeichnung ("Quelle nennt keine Beleuchtung")
            bisher[feld]["hinweis"] = werte["hinweise"][feld]
        if werte.get("intern"):   # Stefan 23.12.2026: Herkunft nur fuer uns, die Seite zeigt weder Hinweis noch Adresse
            bisher[feld]["intern"] = True
        gesetzt.append(feld)
    for feld in FELDER:
        wert = werte.get(feld)
        if wert is None or wert == []:
            continue
        alt = bisher.get(feld)
        if alt and RANG.get(alt.get("herkunft"), 0) > RANG[herkunft]:
            continue
        if feld == "merkmale":
            wert = [m for m in wert if m in MERKMALE]
            if not wert:
                continue
        setattr(loipe, feld, wert)
        bisher[feld] = {"herkunft": herkunft, "url": url or werte.get("url"), "geprueft_am": stand}
        gesetzt.append(feld)
    verlauf = werte.get("verlauf")
    if verlauf and len(verlauf) >= 2 and not loipe.verlauf:
        # D28: Streckenverlauf der Quelle (GPX), nur wenn die Loipe noch keinen hat; GeoJSON [lon, lat]
        loipe.verlauf = {"type": "LineString", "coordinates": [[p[1], p[0]] for p in verlauf]}
        bisher["verlauf"] = {"herkunft": herkunft, "url": url or werte.get("url"), "geprueft_am": stand}
        gesetzt.append("verlauf")
    if gesetzt:
        loipe.herkunft = bisher  # neues Objekt, damit SQLAlchemy die JSON-Aenderung sieht
    return gesetzt


def gepflegte_stammdaten(verzeichnis: Path) -> dict[tuple[str, str], list[tuple[str, dict]]]:
    """config/stammdaten/*.yaml -> {(quelle_key, source_key): [(herkunft, werte), ...]}, je Dateistand nur einmal gelesen."""
    if not Path(verzeichnis).is_dir():
        return {}
    dateien = tuple((str(p), p.stat().st_mtime) for p in sorted(Path(verzeichnis).glob("*.yaml")))
    return _lies_stammdaten(dateien)


@lru_cache(maxsize=4)
def _lies_stammdaten(dateien: tuple) -> dict:
    index: dict[tuple[str, str], list[tuple[str, dict]]] = {}
    for pfad, _ in dateien:
        inhalt = yaml.safe_load(Path(pfad).read_text(encoding="utf-8")) or {}
        herkunft = inhalt.get("herkunft", "quelle")
        for quelle_key, loipen in (inhalt.get("quellen") or {}).items():
            for source_key, werte in (loipen or {}).items():
                if werte:
                    index.setdefault((quelle_key, str(source_key)), []).append((werte.get("herkunft", herkunft), werte))
    return index


def nimm_ueberholte_osm_werte_zurueck(loipe: Loipe, eintraege: list[tuple[str, dict]]) -> bool:
    """Leert Felder mit Herkunft "osm", deren Wert nicht mehr in config/stammdaten steht. Stammdaten fuellen nur Luecken:
    Ohne diesen Schritt bliebe ein berichtigter oder entfernter OSM-Wert fuer immer in der Datenbank."""
    bisher = dict(loipe.herkunft or {})
    osm = [werte for herkunft, werte in eintraege if herkunft == "osm"]
    ueberholt = []
    for feld in SKALARE:
        if (bisher.get(feld) or {}).get("herkunft") != "osm":
            continue
        soll = next((w[feld] for w in osm if w.get(feld) not in LEER), None)
        if getattr(loipe, feld) != soll:
            setattr(loipe, feld, "unbekannt" if feld in ("technik", "schwierigkeit") else None)
            del bisher[feld]
            ueberholt.append(feld)
    if ueberholt:
        loipe.herkunft = bisher
    return bool(ueberholt)


def wende_gepflegte_an(loipe: Loipe, quelle_key: str, verzeichnis: Path) -> bool:
    """D21: gepflegte Stammdaten einer Loipe uebernehmen; auch fuer Loipen, die erst beim Abruf neu entstehen."""
    index = gepflegte_stammdaten(verzeichnis)
    if not index:
        return False    # Ordner fehlt: nichts uebernehmen, aber auch nichts zuruecknehmen
    eintraege = index.get((quelle_key, str(loipe.source_key)), [])
    geaendert = nimm_ueberholte_osm_werte_zurueck(loipe, eintraege)
    for herkunft, werte in eintraege:
        geaendert |= bool(uebernimm_stammdaten(loipe, werte, herkunft, werte.get("url"), werte.get("geprueft_am")))
    return geaendert


def lade_stammdaten(session: Session, verzeichnis: Path) -> int:
    """Uebernimmt config/stammdaten/*.yaml fuer alle vorhandenen Loipen. Gibt die Zahl der geaenderten Loipen zurueck."""
    if not gepflegte_stammdaten(verzeichnis):
        return 0
    quellen = {q.id: q.key for q in session.scalars(select(Quelle))}
    anzahl = 0
    for loipe in session.scalars(select(Loipe)):
        # auch Loipen ohne Eintrag: ihr frueherer OSM-Wert kann inzwischen entfernt sein
        if loipe.quelle_id in quellen:
            anzahl += wende_gepflegte_an(loipe, quellen[loipe.quelle_id], verzeichnis)
    session.flush()
    return anzahl
