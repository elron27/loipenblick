"""Datenluecken je Feld und Region (D27): Wie vollstaendig sind die Angaben je Loipe und je Gebiet?

Liest die erzeugte Seite (daten.json, daten/*.json, strecken/*.json), also genau das, was Besucher sehen. Ergaenzt
loipen/bestandsaufnahme.py (Strecken und Parkinfos je Quelle) um die uebrigen Felder und gruppiert nach Land,
Bundesland und Region. Laeuft ueber scripts/datenluecken.py.

"Fehlt" heisst hier "die Seite zeigt nichts dazu". Ob es die Angabe in der Wirklichkeit gibt, sagt die Zahl nicht:
Eine Webcam, die es nicht gibt, steht ebenso als Luecke da wie eine, die noch niemand eingetragen hat.
"""

import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

# (Schluessel, Beschriftung) in der Reihenfolge der Tabellen
LOIPEN_FELDER = [
    ("laenge", "Länge"), ("schwierigkeit", "Schwierigkeit"), ("technik", "Technik klassisch/Skating"),
    ("nacht", "Beleuchtung (ja/nein bekannt)"), ("lage", "Startpunkt (Koordinate)"), ("strecke", "Streckenverlauf (GPX/Route)"),
    ("hoehe", "Höhenangabe"), ("dauer", "Gehzeit"), ("merkmale", "Merkmale"), ("parken", "Parkplatz an der Loipe"),
]
GEBIET_FELDER = [
    ("gebuehr", "Loipengebühr"), ("parkplatz", "Parkplatz im Gebiet"), ("parkinfo", "Parkinfo (Text) ohne Koordinate"),
    ("haltestelle", "Haltestelle"), ("webcam", "Webcam"), ("verleih", "Langlaufverleih"),
    ("hunde", "Hunderegel"), ("beleuchtet", "beleuchtete Loipen"), ("wetter", "Wetterstation mit Schneehöhe"),
]


@dataclass
class Zaehl:
    loipen: int = 0
    gebiete: int = 0
    loipe: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    gebiet: dict[str, int] = field(default_factory=lambda: defaultdict(int))


@dataclass
class Luecken:
    erzeugt: str
    gesamt: Zaehl
    je_land: dict[str, Zaehl]
    je_bundesland: dict[str, Zaehl]
    je_region: dict[tuple[str, str], Zaehl]   # (Bundesland, Regionsname)
    gebiete: list[dict]                       # je Gebiet: Region, Land, Name, Loipen, fehlende Felder


def _bekannt(wert) -> bool:
    return wert not in (None, "", "unbekannt")


def loipen_felder(l: dict, punkte) -> set[str]:
    """Felder, zu denen die Seite bei dieser Loipe etwas zeigt."""
    d = l.get("details") or {}
    da = set()
    if l.get("laenge_km") is not None:
        da.add("laenge")
    if _bekannt(l.get("schwierigkeit")):
        da.add("schwierigkeit")
    if _bekannt(l.get("technik")):
        da.add("technik")
    if l.get("nachtloipe") is not None:
        da.add("nacht")
    if l.get("lat") is not None:
        da.add("lage")
    if punkte:
        da.add("strecke")
    if d.get("hoehenmeter") is not None or d.get("hoechster_punkt_m") is not None:
        da.add("hoehe")
    if d.get("dauer_min") is not None:
        da.add("dauer")
    if d.get("merkmale"):
        da.add("merkmale")
    if l.get("parken"):
        da.add("parken")
    return da


def gebiet_felder(g: dict) -> set[str]:
    gb = g.get("loipengebuehr") or {}
    da = set()
    if gb.get("eur") is not None or gb.get("text"):
        da.add("gebuehr")
    if any(not p.get("geschaetzt") for p in g.get("parkplaetze") or []):
        da.add("parkplatz")
    if g.get("parken_gebiet"):
        da.add("parkinfo")
    if g.get("haltestellen"):
        da.add("haltestelle")
    if g.get("webcams"):
        da.add("webcam")
    if g.get("verleih"):
        da.add("verleih")
    if g.get("hunde"):
        da.add("hunde")
    if g.get("beleuchtet"):
        da.add("beleuchtet")
    if (g.get("schnee") or {}).get("station_id"):
        da.add("wetter")
    return da


def lies_seite(site: Path) -> Luecken:
    site = Path(site)
    index = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    gesamt = Zaehl()
    je_land, je_bl, je_region = defaultdict(Zaehl), defaultdict(Zaehl), defaultdict(Zaehl)
    gebiete = []
    for r in index["regionen"]:
        daten = json.loads((site / r["datei"]).read_text(encoding="utf-8"))
        sd = site / r["strecken"]
        strecken = json.loads(sd.read_text(encoding="utf-8")) if sd.exists() else {}
        bl, land = r.get("bundesland") or "", r.get("land") or ""
        for g in daten["gebiete"]:
            if not g["loipen"]:
                continue
            ziele = (gesamt, je_land[land], je_bl[(land, bl)], je_region[(land, bl, r["name"])])
            gf = gebiet_felder(g)
            fehlt_l: set[str] = set()
            for z in ziele:
                z.gebiete += 1
                for k in gf:
                    z.gebiet[k] += 1
            for l in g["loipen"]:
                lf = loipen_felder(l, strecken.get(str(l["id"])))
                for z in ziele:
                    z.loipen += 1
                    for k in lf:
                        z.loipe[k] += 1
                fehlt_l |= {k for k, _ in LOIPEN_FELDER} - lf
            gebiete.append({"region": r["name"], "land": land, "bundesland": bl, "gebiet": g["name"], "slug": g["slug"],
                            "loipen": len(g["loipen"]), "fehlt_gebiet": [k for k, _ in GEBIET_FELDER if k not in gf],
                            "fehlt_loipe": [k for k, _ in LOIPEN_FELDER if k in fehlt_l]})
    return Luecken(index.get("erzeugt", ""), gesamt, dict(je_land), dict(je_bl), dict(je_region), gebiete)


def _p(teil: int, ganz: int) -> str:
    return f"{round(100 * teil / ganz)} %" if ganz else "–"


def _tabelle(zeilen: list[tuple[str, Zaehl]], felder, art: str, kopf: str) -> list[str]:
    """Eine Zeile je Gruppe, je Feld 'vorhanden von gesamt (Anteil)'."""
    z = [f"| {kopf} | {'Loipen' if art == 'loipe' else 'Gebiete'} | " + " | ".join(b for _, b in felder) + " |",
         "| --- | ---: | " + " | ".join("---:" for _ in felder) + " |"]
    for name, c in zeilen:
        n = c.loipen if art == "loipe" else c.gebiete
        werte = c.loipe if art == "loipe" else c.gebiet
        z.append(f"| {name} | {n} | " + " | ".join(f"{werte[k]} ({_p(werte[k], n)})" for k, _ in felder) + " |")
    return z


def als_markdown(b: Luecken, titel: str = "Datenlücken je Feld und Region", hinweis: str = "") -> str:
    namen_l, namen_g = dict(LOIPEN_FELDER), dict(GEBIET_FELDER)
    ges = b.gesamt
    z = [f"# {titel}", "", f"Datenstand der Seite: {b.erzeugt}." + (f" {hinweis}" if hinweis else ""), "",
         "Gezählt wird, was die Seite zeigt. „Fehlt“ heißt: Die Seite zeigt nichts dazu. Ob es die Angabe in der "
         "Wirklichkeit gibt (eine Webcam, ein Verleih), sagt die Zahl nicht.", "",
         "## Gesamt", "", "| Feld | Ebene | vorhanden | fehlt | Anteil vorhanden |", "| --- | --- | ---: | ---: | ---: |"]
    for k, bez in LOIPEN_FELDER:
        z.append(f"| {bez} | Loipe | {ges.loipe[k]} | {ges.loipen - ges.loipe[k]} | {_p(ges.loipe[k], ges.loipen)} |")
    for k, bez in GEBIET_FELDER:
        z.append(f"| {bez} | Gebiet | {ges.gebiet[k]} | {ges.gebiete - ges.gebiet[k]} | {_p(ges.gebiet[k], ges.gebiete)} |")
    z += ["", f"Grundlage: {ges.loipen} Loipen in {ges.gebiete} Gebieten.", "", "## Je Land, Loipen", ""]
    land = sorted(b.je_land.items(), key=lambda x: (x[0] != "DE", x[0]))
    bl = sorted(b.je_bundesland.items(), key=lambda x: (x[0][0] != "DE", x[0]))
    z += _tabelle(land, LOIPEN_FELDER, "loipe", "Land")
    z += ["", "## Je Land, Gebiete", ""] + _tabelle(land, GEBIET_FELDER, "gebiet", "Land")
    z += ["", "## Je Bundesland, Loipen", ""]
    z += _tabelle([(f"{lnd} {n}", c) for (lnd, n), c in bl], LOIPEN_FELDER, "loipe", "Bundesland")
    z += ["", "## Je Bundesland, Gebiete", ""]
    z += _tabelle([(f"{lnd} {n}", c) for (lnd, n), c in bl], GEBIET_FELDER, "gebiet", "Bundesland")
    de = sorted(((k, c) for k, c in b.je_region.items() if k[0] == "DE"), key=lambda x: (x[0][1], x[0][2]))
    z += ["", "## Deutsche Regionen, Loipen", ""]
    z += _tabelle([(f"{n} ({bl_})", c) for (_, bl_, n), c in de], LOIPEN_FELDER, "loipe", "Region")
    z += ["", "## Deutsche Regionen, Gebiete", ""]
    z += _tabelle([(f"{n} ({bl_})", c) for (_, bl_, n), c in de], GEBIET_FELDER, "gebiet", "Region")
    z += ["", "## Deutsche Gebiete mit den meisten Lücken", "",
          "Je Gebiet die Felder, die bei mindestens einer Loipe bzw. im Gebiet fehlen.", "",
          "| Region | Gebiet | Loipen | fehlt im Gebiet | fehlt bei Loipen |", "| --- | --- | ---: | --- | --- |"]
    for g in sorted((g for g in b.gebiete if g["land"] == "DE"),
                    key=lambda g: (-(len(g["fehlt_gebiet"]) + len(g["fehlt_loipe"])), g["region"], g["gebiet"])):
        z.append(f"| {g['region']} | {g['gebiet']} | {g['loipen']} | "
                 f"{', '.join(namen_g[k] for k in g['fehlt_gebiet']) or '–'} | "
                 f"{', '.join(namen_l[k] for k in g['fehlt_loipe']) or '–'} |")
    return "\n".join(z) + "\n"
