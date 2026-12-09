"""Pflichtfelder je Loipe (D28): Wo zeigt die Seite noch "unbekannt"?

Liest die erzeugte Seite (daten.json, daten/*.json) wie loipen/datenluecken.py. Geprueft werden die Felder, die Stefan
am 09.12.2026 als Pflicht festgelegt hat: Parkplatz, Laenge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik,
Rundkurs, Flutlicht. Eine Loipe gilt als "ohne Angabe" bei einem Feld, wenn die Seite dort "unbekannt" zeigt.
Ein Feld mit ehrlichem Hinweis (Eintrag in config/pflichtfelder-ausnahmen.yaml, mit Begruendung) zaehlt als erledigt.
"""

from collections import defaultdict
from pathlib import Path
import json

import yaml

FELDER = [
    ("parken", "Parkplatz"), ("laenge", "Länge"), ("gespurt", "Gespurt"), ("klassisch", "Klassisch"),
    ("skating", "Skating"), ("schwierigkeit", "Schwierigkeit"), ("technik", "Technik"),
    ("rundkurs", "Rundkurs"), ("flutlicht", "Flutlicht"),
]


def _bekannt(w) -> bool:
    return w not in (None, "", "unbekannt")


def fehlende_felder(l: dict) -> list[str]:
    """Schluessel der Pflichtfelder, die bei dieser Loipe unbekannt sind."""
    fehlt = []
    if not l.get("parken"):
        fehlt.append("parken")
    if l.get("laenge_km") is None:
        fehlt.append("laenge")
    if not _bekannt(l.get("status")):
        fehlt.append("gespurt")
    if not _bekannt(l.get("status_klassisch")):
        fehlt.append("klassisch")
    if not _bekannt(l.get("status_skating")):
        fehlt.append("skating")
    if not _bekannt(l.get("schwierigkeit")):
        fehlt.append("schwierigkeit")
    if not _bekannt(l.get("technik")):
        fehlt.append("technik")
    if l.get("rundkurs") is None:
        fehlt.append("rundkurs")
    if l.get("nachtloipe") is None:
        fehlt.append("flutlicht")
    return fehlt


def lies_ausnahmen(pfad: Path) -> dict[tuple[str, str], str]:
    """(Gebiet-Slug, Feld) -> Begruendung."""
    if not pfad.exists():
        return {}
    roh = yaml.safe_load(pfad.read_text(encoding="utf-8")) or {}
    return {(e["gebiet"], e["feld"]): e["grund"] for e in roh.get("ausnahmen", [])}


def pruefe(site: Path, regionen: list[str] | None = None, bundesland: str | None = None,
           ausnahmen: dict | None = None) -> dict:
    """Zaehlt je Region und Feld die Loipen ohne Angabe. Rueckgabe: {'regionen': {slug: {...}}, 'loipen': [...]}."""
    site = Path(site)
    ausnahmen = ausnahmen or {}
    index = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    erg: dict = {"regionen": {}, "loipen": []}
    for r in index["regionen"]:
        if regionen and r["slug"] not in regionen:
            continue
        if bundesland and r.get("bundesland") != bundesland:
            continue
        z = {"name": r["name"], "loipen": 0, "fehlt": defaultdict(int)}
        daten = json.loads((site / r["datei"]).read_text(encoding="utf-8"))
        for g in daten["gebiete"]:
            for l in g["loipen"]:
                z["loipen"] += 1
                fehlt = [f for f in fehlende_felder(l) if (g["slug"], f) not in ausnahmen]
                for f in fehlt:
                    z["fehlt"][f] += 1
                if fehlt:
                    erg["loipen"].append({"region": r["slug"], "gebiet": g["slug"], "id": l["id"], "name": l["name"],
                                          "quelle": (l.get("quelle") or {}).get("name"), "fehlt": fehlt})
        z["fehlt"] = dict(z["fehlt"])
        erg["regionen"][r["slug"]] = z
    return erg


def als_markdown(erg: dict) -> str:
    kopf = ["Region", "Loipen"] + [n for _, n in FELDER]
    zeilen = ["| " + " | ".join(kopf) + " |", "| " + " | ".join(["---"] + ["---:"] * (len(kopf) - 1)) + " |"]
    summe = defaultdict(int)
    gesamt = 0
    for z in erg["regionen"].values():
        gesamt += z["loipen"]
        zeilen.append("| " + " | ".join([z["name"], str(z["loipen"])] + [str(z["fehlt"].get(k, 0)) for k, _ in FELDER]) + " |")
        for k, v in z["fehlt"].items():
            summe[k] += v
    zeilen.append("| **Summe** | **%d** | " % gesamt + " | ".join(f"**{summe.get(k, 0)}**" for k, _ in FELDER) + " |")
    return "\n".join(zeilen)
