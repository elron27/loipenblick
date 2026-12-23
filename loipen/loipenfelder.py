"""Pflichtfelder je Loipe (Ziel: nirgends "unbekannt"): Handangaben und berechnete Werte.

Die Quellen liefern oft nicht alles (Technik, Schwierigkeit, Rundkurs, Flutlicht, Parkplatz). Von Hand gepflegte Werte (Herkunft in `felder_von` je Loipe):

- config/loipenfelder/gebiete/<gebiet_slug>.yaml, eine Datei je Gebiet (Plan Datenluecken 10.12.2026, Stufe 1): damit
  parallele Arbeit nicht kollidiert und die Gebiets-Arbeitsliste (scripts/datenqualitaet.py) Datei fuer Datei abgearbeitet
  werden kann. Aufbau wie unten, nur ohne die Ebene `gebiete`: die Gebietsvorgabe steht unter `gebiet:`, Parkplaetze unter
  `parkplaetze:` als Liste; `quellen:` wie unten (die Loipen dieses Gebiets).
- config/loipenfelder/*.yaml (aeltere Dateien je Region, z. B. mithilfe-stefan.yaml von der Mitmach-Seite):
      quellen:
        <quelle_key>:
          <source_key>:
            schwierigkeit: leicht | mittel | schwer
            technik: klassisch | skating | beides
            rundkurs: true | false
            nachtloipe: true | false        # Flutlicht
            laenge_km: 3.2
            parken: [{name, lat, lon, gebuehr_text}]   # ohne lat/lon: Loipenstart, als geschaetzt gekennzeichnet
            url: <Beleg>
            geprueft_am: '2026-12-09'
            hinweis: kurzer Zusatz zur Herkunft
            beleg_intern: <Beleg>            # statt url, wenn die Seite keine Adresse zeigen soll (Stefan 23.12.2026), auch in parkgebuehr
            keine_angabe: [parkgebuehr, schwierigkeit, ...]   # Quelle (url) nennt das Feld nicht, geprueft_am gilt als Beleg
            belege:                          # optional, Beleg je Feld statt einer url fuer die ganze Loipe (Mitmach-Seite)
              schwierigkeit: {url: ..., geprueft_am: '2026-12-10', hinweis: 'Telefonat Tourist-Info'}
            parkgebuehr: [{text: '...', url: ..., geprueft_am: ...}]   # wie bei "gebiete" (Liste, gilt_fuer optional), hier je Loipe
            ersetze_im_gebiet: true                           # "parken" ersetzt Parkplaetze, die nur "im Gebiet" liegen (Quelle nennt den echten Startparkplatz)
      gebiete:                           # Vorgabe fuer alle Loipen eines Gebiets (nur wo die Loipe selbst nichts hat)
        <gebiet_slug>: {technik: beides, nachtloipe: false, url: ..., geprueft_am: ...}
        # Parkgebuehr fuer bereits vorhandene Parkplaetze ohne Gebuehrangabe (z. B. aus OSM ohne fee-Tag), je Gebiet:
        #   parkgebuehr: [{gilt_fuer: [Parkplatzname, ...] oder alle, text: "kostenlos", url: ..., geprueft_am: ..., hinweis: ...}]
        #   gilt_fuer_lage: [[lat, lon], ...] statt gilt_fuer, wenn der Parkplatz in OpenStreetMap keinen Namen hat (bis 40 m)
        # Ehrliche Antwort statt "unbekannt" (Stefan 10.12.2026), je Loipe oder je Gebiet:
        #   keine_angabe: [{felder: [parkgebuehr, schwierigkeit, technik, flutlicht, ...], url: <geprueft bei>, geprueft_am: ...,
        #                   hinweis: "Quelle X nennt keine Parkgebuehr"}]
        #   Wirkt nur auf Felder, die sonst unbekannt bleiben; die Seite zeigt "Quelle nennt keine Angabe (geprueft am ...)".
  Eine Handangabe fuellt nur eine Luecke; was die Quelle selbst liefert, bleibt (Quelle geht vor).
Berechnete Werte (Rundkurs aus dem Verlauf u. a.) kommen aus loipen/ableitung.py (D28).

Das Pruefskript scripts/pflichtfelder.py zaehlt, was danach noch fehlt.
"""

import re
from functools import lru_cache
from pathlib import Path

import yaml

from loipen.osm import km

FELDER = ("schwierigkeit", "technik", "rundkurs", "nachtloipe", "laenge_km")
UNBEKANNT = (None, "", "unbekannt")
OSM_OHNE_BETRAG = re.compile(r"(?:kosten|gebühren)pflichtig laut OpenStreetMap")
LAGE_TOLERANZ_KM = 0.04


@lru_cache(maxsize=4)
def _lies(dateien: tuple) -> dict:
    index: dict[tuple[str, str], dict] = {}
    for pfad, _ in dateien:
        inhalt = yaml.safe_load(Path(pfad).read_text(encoding="utf-8")) or {}
        for quelle, loipen in (inhalt.get("quellen") or {}).items():
            for key, werte in (loipen or {}).items():
                index[(quelle, str(key))] = werte or {}
        for slug, werte in (inhalt.get("gebiete") or {}).items():
            index[("gebiete", str(slug))] = werte or {}
        if inhalt.get("gebiet"):   # Datei je Gebiet: config/loipenfelder/gebiete/<slug>.yaml
            index[("gebiete", Path(pfad).stem)] = inhalt["gebiet"]
    return index


def handdateien(config_dir: Path) -> list[Path]:
    """Alle Dateien der Handschicht: je Region (loipenfelder/*.yaml) und je Gebiet (loipenfelder/gebiete/*.yaml)."""
    verz = Path(config_dir) / "loipenfelder"
    return sorted(verz.glob("*.yaml")) + sorted((verz / "gebiete").glob("*.yaml"))


def lade(config_dir: Path) -> dict[tuple[str, str], dict]:
    """Handangaben: {(quelle_key, source_key): werte}, {("gebiete", slug): werte} und
    {("parkplaetze", name): eintrag} (benannte Parkplaetze ohne Koordinate aus config/gebiete.yaml, nur zum Nachschlagen)."""
    index: dict[tuple[str, str], dict] = {}
    verz = Path(config_dir) / "loipenfelder"
    if verz.is_dir():
        index.update(_lies(tuple((str(p), p.stat().st_mtime) for p in handdateien(config_dir))))
    # D28: Parkplatz-Zeile der Detailseite (Loipenmanager), z. B. "Parkplatz (gebuehrenpflichtig): Ski-/Sportzentrum Finsterau"
    stamm = Path(config_dir) / "stammdaten" / "tourinfra.yaml"
    if stamm.exists():
        for quelle, loipen in _parkplaetze_aus_stammdaten(str(stamm), stamm.stat().st_mtime).items():
            for key, p in loipen.items():
                index.setdefault((quelle, key), {}).update(p)
    gebiete = Path(config_dir) / "gebiete.yaml"
    if gebiete.exists() and index:
        stand = (gebiete.stat().st_mtime, tuple(p.stat().st_mtime for p in handdateien(config_dir)))
        index.update(_namen_ohne_koordinate(str(gebiete), stand))
    return index


@lru_cache(maxsize=2)
def _parkplaetze_aus_stammdaten(pfad: str, _stand: float) -> dict:
    inhalt = yaml.safe_load(Path(pfad).read_text(encoding="utf-8")) or {}
    erg: dict[str, dict[str, dict]] = {}
    for quelle, loipen in (inhalt.get("quellen") or {}).items():
        for key, w in (loipen or {}).items():
            p = (w or {}).get("parkplatz")
            if isinstance(p, dict) and p.get("name") and p.get("gebuehr") and w.get("url") and w.get("geprueft_am"):
                erg.setdefault(quelle, {})[str(key)] = {"parkplatz_quelle": p, "url": w["url"], "geprueft_am": str(w["geprueft_am"])}
    return erg


@lru_cache(maxsize=2)
def _namen_ohne_koordinate(pfad: str, _stand: float) -> dict:
    inhalt = yaml.safe_load(Path(pfad).read_text(encoding="utf-8")) or {}
    from loipen.konfig import parkplaetze_ueberlagern  # Handschicht der Mitmach-Seite (Gebuehr, Beleg)

    parkplaetze_ueberlagern(inhalt, Path(pfad).parent)
    gebiete = inhalt.get("gebiete", inhalt)
    gebiete = list(gebiete.values()) if isinstance(gebiete, dict) else gebiete
    return {("parkplaetze", p["name"]): p for g in gebiete if isinstance(g, dict)
            for p in g.get("parkplaetze_ohne_koordinate") or [] if isinstance(p, dict) and p.get("name")}


def hand_verlauf(h: dict | None, config_dir: Path) -> tuple[list[list[float]], str] | None:
    """Streckenverlauf aus einer von Hand gelieferten GPX-Datei (gpx/<datei> neben der Handschicht): ([[lat, lon], ...], Herkunftstext).

    Nur mit Beleg (Quelle oder Link), sonst None. Fehlende oder unlesbare Datei: None, die Seite baut dann weiter ohne Strecke."""
    rel = (h or {}).get("gpx_datei")
    if not rel or ".." in str(rel) or Path(str(rel)).is_absolute():
        return None
    beleg = ((h.get("belege") or {}).get("gpx_datei")) or {}
    herkunft = beleg.get("hinweis") or beleg.get("url")
    pfad = Path(config_dir) / "loipenfelder" / str(rel)
    if not herkunft or not pfad.is_file():
        return None
    from loipen.gpx import lies_gpx

    try:
        punkte = lies_gpx(pfad.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None
    if len(punkte) < 2:
        return None
    return punkte, f"Hand-Eintrag (Quelle: {herkunft}, geprüft am {beleg.get('geprueft_am', '?')})"


def _liegt_bei(p: dict, lagen: list) -> bool:
    """Liegt der Parkplatz an einer der Koordinaten [[lat, lon], ...]? Kleine Verschiebungen in OpenStreetMap sind erlaubt."""
    return p.get("lat") is not None and any(km((p["lat"], p["lon"]), tuple(x)) <= LAGE_TOLERANZ_KM for x in lagen)


def ergaenze(d: dict, quelle_key: str, source_key: str, punkte: list | None, hand: dict,
             gebiet_slug: str | None = None) -> None:
    """Fuellt Luecken in d (Loipe der Seite) und vermerkt die Herkunft in d["felder_von"].

    Reihenfolge: Angabe der Loipe, dann Vorgabe fuer das ganze Gebiet (Schluessel "gebiete" in der YAML)."""
    von: dict[str, dict] = {}
    quellen = [hand.get((quelle_key, str(source_key))) or {}]
    if gebiet_slug and ("gebiete", gebiet_slug) in hand:
        quellen.append(hand[("gebiete", gebiet_slug)])
    for h in quellen:
        def beleg_von(feld: str, h=h) -> dict:
            # Beleg je Feld (h["belege"][feld]) geht vor dem Beleg der ganzen Angabe
            b = {**h, **((h.get("belege") or {}).get(feld) or {})}
            return {k: b[k] for k in ("url", "geprueft_am", "hinweis") if b.get(k)}

        beleg = beleg_von("")
        for feld in FELDER:
            if d.get(feld) in UNBEKANNT and h.get(feld) not in UNBEKANNT:
                d[feld] = h[feld]
                von[feld] = {"art": "hand", **beleg_von(feld)}
        for feld in [x for x in h.get("keine_angabe") or [] if isinstance(x, str)]:
            # Ehrliche Antwort statt "unbekannt": Quelle (url) und Pruefdatum sind Pflicht (Stefan 10.12.2026).
            b = beleg_von(feld)
            if b.get("url") and b.get("geprueft_am") and (d.get(feld) in UNBEKANNT or feld in ("parkplatz", "parkgebuehr")):
                d.setdefault("keine_angabe", {}).setdefault(feld, {"url": b["url"], "geprueft_am": str(b["geprueft_am"])})
        nur_im_gebiet = bool(d.get("parken")) and all(p.get("im_gebiet") for p in d["parken"])
        if (not d.get("parken") or (h.get("ersetze_im_gebiet") and nur_im_gebiet)) and h.get("parken"):
            start = (d.get("lat"), d.get("lon"))
            alt = d.get("parken") or []
            d["parken"] = []
            for p in h["parken"]:
                bekannt = hand.get(("parkplaetze", p.get("name"))) or {}  # Gebuehr und Beleg aus gebiete.yaml
                eintrag = {"quelle": "hand", "geschaetzt": False, "gebuehr_eur_tag": None,
                           "gebuehr_text": bekannt.get("gebuehr_text"), "url": bekannt.get("url") or h.get("url"),
                           "entfernung_m": None, **p}
                if eintrag.get("lat") is None and start[0] is not None:
                    # Koordinate fehlt: Loipenstart als Naeherung, als geschaetzt gekennzeichnet
                    eintrag.update(lat=start[0], lon=start[1], geschaetzt=True)
                if eintrag.get("lat") is not None:
                    d["parken"].append(eintrag)
            if d["parken"]:
                von["parken"] = {"art": "hand", **beleg}
            else:
                d["parken"] = alt
    h0 = quellen[0]
    if (pq := h0.get("parkplatz_quelle")) and d.get("lat") is not None and not any(
            p.get("gebuehr_eur_tag") is not None or p.get("gebuehr_text") for p in d.get("parken") or []):
        # Der Loipenmanager nennt den Parkplatz mit Gebuehr; Lage = Loipenstart (Naeherung, als geschaetzt gekennzeichnet)
        text = "kostenlos" if pq["gebuehr"] == "kostenlos" else "gebührenpflichtig"
        d.setdefault("parken", []).append({
            "name": pq["name"], "lat": d["lat"], "lon": d["lon"], "quelle": "Loipenmanager", "geschaetzt": True,
            "gebuehr_eur_tag": None, "gebuehr_text": f"{text} laut Loipenmanager", "url": h0.get("url"), "entfernung_m": None})
        d["felder_von"] = {**(d.get("felder_von") or {}), "parken": {"art": "quelle", "url": h0.get("url"),
                                                                    "geprueft_am": h0.get("geprueft_am")}}
    for h in quellen:
        for e in [x for x in h.get("keine_angabe") or [] if isinstance(x, dict)]:
            beleg = {k: e[k] for k in ("url", "geprueft_am", "hinweis") if e.get(k)}
            for feld in e.get("felder") or []:
                d.setdefault("keine_angabe", {}).setdefault(feld, beleg)
    for h in quellen:
        for regel in h.get("parkgebuehr") or []:
            lagen = regel.get("gilt_fuer_lage") or []
            gilt = regel.get("gilt_fuer", [] if lagen else "alle")
            for p in d.get("parken") or []:
                offen = p.get("gebuehr_eur_tag") is None and not p.get("gebuehr_text")
                # OpenStreetMap sagt nur "kostenpflichtig": ein nachgelesener Betrag fuer genau diesen Parkplatz ist genauer
                genauer = (gilt != "alle" and p.get("gebuehr_eur_tag") is None and OSM_OHNE_BETRAG.fullmatch(p.get("gebuehr_text") or "")
                           and any(z.isdigit() for z in regel["text"]))
                if (offen or genauer) and (gilt == "alle" or p.get("name") in gilt or _liegt_bei(p, lagen)):
                    p["gebuehr_text"] = regel["text"]
                    p["gebuehr_von"] = {"art": "hand", **{k: regel[k] for k in ("url", "geprueft_am", "hinweis") if regel.get(k)}}
    if von:
        d["felder_von"] = {**(d.get("felder_von") or {}), **von}


BELEGBARE_LUECKEN = ("laenge_km", "schwierigkeit", "technik", "rundkurs", "nachtloipe")


def belege_luecken(d: dict) -> None:
    """Ehrliche Antwort statt "unbekannt" (Stefan 10.12.2026): Ist ein Feld nach allen Schichten (Quelle, Detailseite, OSM,
    Handangabe, Berechnung) noch leer, steht in d["keine_angabe"][feld] die Quelle (url) und der Tag des Abrufs.
    Die Seite zeigt "Quelle nennt keine Angabe, geprueft am <Datum>"; das Pruefskript zaehlt das Feld als beantwortet.
    Ohne Quellen-URL oder Abrufdatum bleibt das Feld unbekannt. Parkplatz selbst (Name, Lage) wird nie so beantwortet."""
    url = (d.get("quelle") or {}).get("url")
    tag = (d.get("abgerufen") or "")[:10]
    if not (url and tag):
        return
    luecken = [f for f in BELEGBARE_LUECKEN if d.get(f) in UNBEKANNT]
    parken = d.get("parken") or []
    if parken and not any(p.get("gebuehr_eur_tag") is not None or p.get("gebuehr_text") for p in parken):
        luecken.append("parkgebuehr")
    for f in luecken:
        d.setdefault("keine_angabe", {}).setdefault(f, {"url": url, "geprueft_am": tag})
