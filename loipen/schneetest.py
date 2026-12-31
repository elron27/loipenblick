"""Schneetest (D28 AK 13, Stefan 31.12.2026): Welche Loipen bleiben ohne Meldung, obwohl Schnee liegt?

Ohne Schnee pflegt kaum ein Ort seinen Loipenbericht, darum sagt "keine Meldung" dort nichts ueber die Quelle. Misst die Station
des Gebiets mindestens SCHNEE_AB_CM, sollte der Betreiber melden. Tut er es an mehreren Tagen nicht, fehlt uns eine Quelle:
Nur diese Loipen gehen in die Nachsuche. Gelesen wird die erzeugte Seite (daten.json, daten/*.json), keine Quelle.

schneetest.csv fuehrt je Loipe die Tage mit Schnee ohne Meldung fort. "heute" sagt, ob sie am letzten Messtag dabei war.
"""

import csv
import io
import json
from datetime import date
from pathlib import Path

# Gleich wie plausibel.SCHNEE_GEGEN_ZU_CM und MESSUNG_MAX_TAGE; nicht importiert, weil der Workflow nur pyyaml installiert
SCHNEE_AB_CM = 10
MESSUNG_MAX_TAGE = 3
SPALTEN = ["region", "gebiet", "loipe", "quelle", "tage", "zuerst", "zuletzt", "heute", "grund", "schnee_cm", "station", "laenge_km", "url"]
SCHLUESSEL = ("region", "gebiet", "loipe", "quelle")


def grund(l: dict) -> str | None:
    """Warum die Loipe keine verwertbare Meldung hat, sonst None."""
    if l.get("ohne_status") or l.get("ohne_zustand"):
        return "keine Quelle mit Zustand"
    if l.get("unplausibel") and l.get("status") == "unbekannt":
        return "Offen-Meldung fraglich"
    if l.get("ohne_meldung"):
        return "Quelle meldet nichts"
    if l.get("status") in (None, "unbekannt"):
        return "Meldung zu alt oder ohne Datum" if l.get("quelle_stand") or (l.get("hinweis_titel") or "").startswith("Geschlossen gemeldet") \
            else "Quelle meldet nichts"
    return None


def messe(site: Path, tag: str) -> tuple[list[dict], int]:
    """(Loipen ohne Meldung trotz Schnee, alle Loipen in Gebieten mit Schnee)."""
    site = Path(site)
    zeilen, mit_schnee = [], 0
    for r in json.loads((site / "daten.json").read_text(encoding="utf-8"))["regionen"]:
        for g in json.loads((site / r["datei"]).read_text(encoding="utf-8"))["gebiete"]:
            s = g.get("schnee") or {}
            if (s.get("schneehoehe_cm") or 0) < SCHNEE_AB_CM or not s.get("messtag"):
                continue
            if (date.fromisoformat(tag) - date.fromisoformat(s["messtag"])).days > MESSUNG_MAX_TAGE:
                continue
            mit_schnee += len(g["loipen"])
            for l in g["loipen"]:
                if warum := grund(l):
                    q = l.get("quelle") or {}
                    zeilen.append({"region": r["slug"], "gebiet": g["slug"], "loipe": l["name"], "quelle": q.get("name") or "",
                                   "grund": warum, "schnee_cm": f"{s['schneehoehe_cm']:.0f}", "station": s.get("station_name") or "",
                                   "laenge_km": "" if l.get("laenge_km") is None else str(l["laenge_km"]), "url": q.get("url") or ""})
    return zeilen, mit_schnee


def fortschreiben(alt: str, zeilen: list[dict], tag: str) -> str:
    """Zaehlt je Loipe die Tage. Derselbe Tag zaehlt nur einmal; wer heute eine Meldung hat, bleibt mit heute = nein stehen."""
    stand = {tuple(r[k] for k in SCHLUESSEL): {**r, "heute": "nein"} for r in csv.DictReader(io.StringIO(alt))} if alt else {}
    for z in zeilen:
        k = tuple(z[x] for x in SCHLUESSEL)
        vorher = stand.get(k)
        tage = int(vorher["tage"]) + (vorher["zuletzt"] != tag) if vorher else 1
        stand[k] = {**z, "tage": str(tage), "zuerst": vorher["zuerst"] if vorher else tag, "zuletzt": tag, "heute": "ja"}
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=SPALTEN, lineterminator="\n", extrasaction="ignore", restval="")
    w.writeheader()
    w.writerows(sorted(stand.values(), key=lambda r: (-int(r["tage"]), *(r[k] for k in SCHLUESSEL))))
    return out.getvalue()


def bericht(zeilen: list[dict], mit_schnee: int) -> str:
    """Abschnitt fuer bericht.md."""
    kopf = [f"\n## Schneetest (Loipen ohne Meldung trotz mindestens {SCHNEE_AB_CM} cm Schnee)\n",
            f"{len(zeilen)} von {mit_schnee} Loipen in Gebieten mit Schnee haben keine verwertbare Meldung. "
            "Alle mit Anzahl der Tage in schneetest.csv.\n"]
    if not zeilen:
        return "\n".join(kopf)
    je: dict[tuple[str, str], int] = {}
    for z in zeilen:
        je[(z["gebiet"], z["grund"])] = je.get((z["gebiet"], z["grund"]), 0) + 1
    tabelle = ["| Gebiet | Grund | Loipen |", "| --- | --- | ---: |",
               *(f"| {g} | {w} | {n} |" for (g, w), n in sorted(je.items(), key=lambda x: (-x[1], x[0]))[:20])]
    return "\n".join([*kopf, *tabelle]) + "\n"
