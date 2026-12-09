"""D40: Pruefung "keine unbekannten Daten mehr" je Region aus einer erzeugten Seite.

Gemeinsam fuer alle Regions-Threads (Stefan, 09.12.2026): Jede Loipe soll Laenge, Schwierigkeit, Technik, Rundkurs,
Flutlicht und einen Parkplatz zeigen. Gespurt, Klassisch und Skating sind Live-Angaben der Quelle; sie werden gezaehlt,
aber nur streng gewertet, wenn --live-streng gesetzt ist (die Seite zeigt dann "Quelle meldet nichts" statt "unbekannt").

Gezaehlt wird, was die Seite zeigt (daten.json, daten/*.json, strecken/*.json), wie bei loipen/datenluecken.py.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

# (Schluessel, Beschriftung, Gruppe)
FELDER = [
    ("laenge", "Länge", "stamm"), ("schwierigkeit", "Schwierigkeit", "stamm"), ("technik", "Technik", "stamm"),
    ("rundkurs", "Rundkurs", "stamm"), ("flutlicht", "Flutlicht", "stamm"), ("parkplatz", "Parkplatz", "stamm"),
    ("gespurt", "Gespurt", "live"), ("klassisch", "Klassisch (Status)", "live"), ("skating", "Skating (Status)", "live"),
]
LIVE = {k for k, _, g in FELDER if g == "live"}


def _leer(wert) -> bool:
    return wert in (None, "", "unbekannt")


def fehlende_felder(l: dict, g: dict) -> list[str]:
    """Felder, bei denen die Seite fuer diese Loipe 'unbekannt' bzw. nichts zeigt."""
    fehlt = []
    if l.get("laenge_km") is None:
        fehlt.append("laenge")
    if _leer(l.get("schwierigkeit")):
        fehlt.append("schwierigkeit")
    if _leer(l.get("technik")):
        fehlt.append("technik")
    if l.get("rundkurs") is None:
        fehlt.append("rundkurs")
    if l.get("nachtloipe") is None:
        fehlt.append("flutlicht")
    if not l.get("parken") and not any(not p.get("geschaetzt") and p.get("lat") is not None for p in g.get("parkplaetze") or []):
        fehlt.append("parkplatz")
    if l.get("gespurt_km") is None:
        fehlt.append("gespurt")
    if _leer(l.get("status_klassisch")):
        fehlt.append("klassisch")
    if _leer(l.get("status_skating")):
        fehlt.append("skating")
    return fehlt


@dataclass
class Ergebnis:
    loipen: int = 0
    je_feld: dict[str, int] = field(default_factory=dict)
    je_region: dict[str, dict] = field(default_factory=dict)
    offen: list[dict] = field(default_factory=list)   # je Loipe mit Luecken


def pruefe(site: Path, regionen: set[str] | None = None, laender: set[str] | None = None,
           bundeslaender: set[str] | None = None) -> Ergebnis:
    site = Path(site)
    index = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    e = Ergebnis(je_feld={k: 0 for k, _, _ in FELDER})
    for r in index["regionen"]:
        if regionen and r["slug"] not in regionen:
            continue
        if laender and r.get("land") not in laender:
            continue
        if bundeslaender and r.get("bundesland") not in bundeslaender:
            continue
        daten = json.loads((site / r["datei"]).read_text(encoding="utf-8"))
        rz = e.je_region.setdefault(r["slug"], {"name": r["name"], "loipen": 0, **{k: 0 for k, _, _ in FELDER}})
        for g in daten["gebiete"]:
            for l in g["loipen"]:
                e.loipen += 1
                rz["loipen"] += 1
                fehlt = fehlende_felder(l, g)
                for k in fehlt:
                    e.je_feld[k] += 1
                    rz[k] += 1
                if fehlt:
                    e.offen.append({"region": r["slug"], "gebiet": g["slug"], "id": l["id"], "name": l["name"], "fehlt": fehlt})
    return e


def als_text(e: Ergebnis, live_streng: bool = False, liste: int = 0) -> str:
    z = [f"{e.loipen} Loipen geprüft", "", "| Feld | unbekannt/fehlt | Anteil |", "| --- | ---: | ---: |"]
    for k, bez, g in FELDER:
        n = e.je_feld[k]
        z.append(f"| {bez}{' (live)' if g == 'live' else ''} | {n} | {round(100 * n / e.loipen) if e.loipen else 0} % |")
    z += ["", "| Region | Loipen | " + " | ".join(b for _, b, _ in FELDER) + " |",
          "| --- | ---: | " + " | ".join("---:" for _ in FELDER) + " |"]
    for slug, r in sorted(e.je_region.items()):
        z.append(f"| {r['name']} | {r['loipen']} | " + " | ".join(str(r[k]) for k, _, _ in FELDER) + " |")
    if liste:
        z += ["", f"Erste {liste} Loipen mit Lücken:"]
        z += [f"- {o['region']}/{o['gebiet']}: {o['name']} ({o['id']}): {', '.join(o['fehlt'])}" for o in e.offen[:liste]]
    z += ["", "Ergebnis: " + ("keine unbekannten Felder" if ist_sauber(e, live_streng) else "es fehlen noch Angaben")]
    return "\n".join(z) + "\n"


def ist_sauber(e: Ergebnis, live_streng: bool = False) -> bool:
    return all(n == 0 for k, n in e.je_feld.items() if live_streng or k not in LIVE)
