"""Pflichtfelder je Loipe (Ziel: nirgends "unbekannt"): Handangaben und berechnete Werte.

Die Quellen liefern oft nicht alles (Technik, Schwierigkeit, Rundkurs, Flutlicht, Parkplatz). Von Hand gepflegte Werte (Herkunft in `felder_von` je Loipe):

- config/loipenfelder/*.yaml, eine Datei je Region (damit parallele Arbeit nicht kollidiert):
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
            keine_angabe: [parkgebuehr, schwierigkeit, ...]   # Quelle (url) nennt das Feld nicht, geprueft_am gilt als Beleg
            parkgebuehr: {text: '...', eur_tag: 5.0}          # Quelle (url) nennt die Gebuehr fuer die vorhandenen Parkplaetze der Loipe
            ersetze_im_gebiet: true                           # "parken" ersetzt Parkplaetze, die nur "im Gebiet" liegen (Quelle nennt den echten Startparkplatz)
      gebiete:                           # Vorgabe fuer alle Loipen eines Gebiets (nur wo die Loipe selbst nichts hat)
        <gebiet_slug>: {technik: beides, nachtloipe: false, url: ..., geprueft_am: ...}
  Eine Handangabe fuellt nur eine Luecke; was die Quelle selbst liefert, bleibt (Quelle geht vor).
Berechnete Werte (Rundkurs aus dem Verlauf u. a.) kommen aus loipen/ableitung.py (D28).

Das Pruefskript scripts/pflichtfelder.py zaehlt, was danach noch fehlt.
"""

from functools import lru_cache
from pathlib import Path

import yaml

FELDER = ("schwierigkeit", "technik", "rundkurs", "nachtloipe", "laenge_km")
UNBEKANNT = (None, "", "unbekannt")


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
    return index


def lade(config_dir: Path) -> dict[tuple[str, str], dict]:
    """Handangaben: {(quelle_key, source_key): werte}, {("gebiete", slug): werte} und
    {("parkplaetze", name): eintrag} (benannte Parkplaetze ohne Koordinate aus config/gebiete.yaml, nur zum Nachschlagen)."""
    index: dict[tuple[str, str], dict] = {}
    verz = Path(config_dir) / "loipenfelder"
    if verz.is_dir():
        index.update(_lies(tuple((str(p), p.stat().st_mtime) for p in sorted(verz.glob("*.yaml")))))
    gebiete = Path(config_dir) / "gebiete.yaml"
    if gebiete.exists() and index:
        index.update(_namen_ohne_koordinate(str(gebiete), gebiete.stat().st_mtime))
    return index


@lru_cache(maxsize=2)
def _namen_ohne_koordinate(pfad: str, _stand: float) -> dict:
    inhalt = yaml.safe_load(Path(pfad).read_text(encoding="utf-8")) or {}
    gebiete = inhalt.get("gebiete", inhalt)
    gebiete = list(gebiete.values()) if isinstance(gebiete, dict) else gebiete
    return {("parkplaetze", p["name"]): p for g in gebiete if isinstance(g, dict)
            for p in g.get("parkplaetze_ohne_koordinate") or [] if isinstance(p, dict) and p.get("name")}


def ergaenze(d: dict, quelle_key: str, source_key: str, punkte: list | None, hand: dict,
             gebiet_slug: str | None = None) -> None:
    """Fuellt Luecken in d (Loipe der Seite) und vermerkt die Herkunft in d["felder_von"].

    Reihenfolge: Angabe der Loipe, dann Vorgabe fuer das ganze Gebiet (Schluessel "gebiete" in der YAML)."""
    von: dict[str, dict] = {}
    quellen = [hand.get((quelle_key, str(source_key))) or {}]
    if gebiet_slug and ("gebiete", gebiet_slug) in hand:
        quellen.append(hand[("gebiete", gebiet_slug)])
    for h in quellen:
        beleg = {k: h[k] for k in ("url", "geprueft_am", "hinweis") if h.get(k)}
        for feld in FELDER:
            if d.get(feld) in UNBEKANNT and h.get(feld) not in UNBEKANNT:
                d[feld] = h[feld]
                von[feld] = {"art": "hand", **beleg}
        for feld in h.get("keine_angabe") or []:
            # Ehrliche Antwort statt "unbekannt": Quelle (url) und Pruefdatum sind Pflicht (Stefan 10.12.2026).
            if h.get("url") and h.get("geprueft_am") and d.get(feld) in UNBEKANNT and feld not in ("parkplatz", "parkgebuehr"):
                d.setdefault("keine_angabe", {}).setdefault(feld, {"url": h["url"], "geprueft_am": str(h["geprueft_am"])})
            elif h.get("url") and h.get("geprueft_am") and feld in ("parkplatz", "parkgebuehr"):
                d.setdefault("keine_angabe", {}).setdefault(feld, {"url": h["url"], "geprueft_am": str(h["geprueft_am"])})
        pg = h.get("parkgebuehr")
        if pg and h.get("url") and h.get("geprueft_am") and d.get("parken"):
            # Gebuehr aus der Quelle (url) fuer Parkplaetze, die noch keine Gebuehr haben
            for p in d["parken"]:
                if p.get("gebuehr_eur_tag") is None and not p.get("gebuehr_text"):
                    p["gebuehr_text"] = pg.get("text")
                    p["gebuehr_eur_tag"] = pg.get("eur_tag")
                    p["url"] = p.get("url") or h["url"]
            von["parkgebuehr"] = {"art": "hand", **beleg}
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
