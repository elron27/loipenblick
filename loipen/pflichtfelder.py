"""Pflichtfelder je Loipe (D28): Wo steht auf der Seite noch "unbekannt"?

Prueft die erzeugte Seite (daten.json, daten/*.json) fuer eine oder mehrere Regionen (Slugs aus daten.json).
Pflichtfelder laut Stefan (09.12.2026): Parkplatz (Name, Koordinate, Gebuehr oder kostenlos), Laenge, Gespurt,
Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht.

Gespurt, Klassisch und Skating sind Tageswerte der Quelle (Zustand). Ein Feld zaehlt als bekannt, wenn die Seite
einen Wert zeigt, auch einen abgeleiteten ("geschaetzt"); abgeleitete Werte tragen eine Kennzeichnung unter
details.herkunft bzw. in den Feldern *_von. Exit-Code 1, solange ein Pflichtfeld fehlt.
"""

import json
from collections import defaultdict
from pathlib import Path

FELDER = [
    ("parkplatz", "Parkplatz"), ("parkgebuehr", "Parkplatz: Gebühr oder kostenlos"), ("laenge", "Länge"),
    ("gespurt", "Gespurt"), ("klassisch", "Klassisch"), ("skating", "Skating"), ("schwierigkeit", "Schwierigkeit"),
    ("technik", "Technik"), ("rundkurs", "Rundkurs"), ("flutlicht", "Flutlicht"),
]


LIVE = ("gespurt", "klassisch", "skating")


def _bekannt(w) -> bool:
    return w not in (None, "", "unbekannt")


def parkplatz_ok(parken) -> tuple[bool, bool]:
    """(Parkplatz mit Name und Koordinate vorhanden, Gebuehr oder 'kostenlos' bekannt)."""
    gut = [p for p in parken or [] if p.get("lat") is not None and p.get("lon") is not None and p.get("name")]
    if not gut:
        return False, False
    return True, any(p.get("gebuehr_eur_tag") is not None or _bekannt(p.get("gebuehr_text")) for p in gut)


def unbekannte(l: dict) -> list[str]:
    """Schluessel der Pflichtfelder, die bei dieser Loipe unbekannt sind."""
    park, gebuehr = parkplatz_ok(l.get("parken"))
    ok = {
        "parkplatz": park, "parkgebuehr": gebuehr, "laenge": l.get("laenge_km") is not None,
        "gespurt": l.get("gespurt_km") is not None or l.get("gespurt_geschaetzt_km") is not None, "klassisch": _bekannt(l.get("status_klassisch")),
        "skating": _bekannt(l.get("status_skating")), "schwierigkeit": _bekannt(l.get("schwierigkeit")),
        "technik": _bekannt(l.get("technik")), "rundkurs": l.get("rundkurs") is not None,
        "flutlicht": l.get("nachtloipe") is not None,
    }
    # Belegte Leerstelle (D28, Stefan 10.12.): "Quelle nennt keine Angabe, geprueft am <Datum>" zaehlt als ehrliche Antwort.
    # Die Seite zeigt den Hinweis mit Quelle und Datum; ohne beides setzt der Generator das Feld nicht.
    for k, b in (l.get("keine_angabe") or {}).items():
        k = {"laenge_km": "laenge", "nachtloipe": "flutlicht"}.get(k, k)
        if k in ok and b.get("url") and b.get("geprueft_am"):
            ok[k] = True
    if l.get("loipennetz"):
        # Ort-Loipennetz (Schweiz Tourismus, D28): mehrere Loipen in einer Zeile, ohne einheitliche Schwierigkeit/Rundkurs;
        # die Seite zeigt "Netz aus mehreren Loipen". Nur dieses Kennzeichen zaehlt, keine Namensraterei im Skript.
        ok["schwierigkeit"] = ok["rundkurs"] = True
    if l.get("status") in (None, "unbekannt"):
        # Tageswerte ohne bekannten Status (Quelle meldet keinen Zustand oder ist veraltet): kein Pflichtfeld,
        # die Seite zeigt "keine Angabe der Quelle". Sie werden getrennt gezaehlt (ohne_status).
        for k in LIVE:
            ok[k] = True
    # "Quelle nennt keine Angabe, geprueft am ..." (Stefan 10.12.2026): ehrliche Antwort mit Beleg zaehlt als gefuellt
    nichts = l.get("keine_angabe") or {}
    return [k for k, _ in FELDER if not ok[k] and k not in nichts]


def pruefe(site: Path, regionen: list[str] | None = None) -> dict:
    """{"loipen": n, "fehlt": {feld: n}, "liste": [(region, gebiet, loipe-id, name, [felder])], "je_region": {...}}"""
    site = Path(site)
    index = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    fehlt, je_region, liste, n, ohne_status = defaultdict(int), {}, [], 0, 0
    for r in index["regionen"]:
        if regionen and r["slug"] not in regionen:
            continue
        daten = json.loads((site / r["datei"]).read_text(encoding="utf-8"))
        rf, rn = defaultdict(int), 0
        for g in daten["gebiete"]:
            for l in g["loipen"]:
                rn += 1
                ohne_status += l.get("status") in (None, "unbekannt")
                u = unbekannte(l)
                for k in u:
                    rf[k] += 1
                    fehlt[k] += 1
                if u:
                    liste.append((r["slug"], g["name"], l["id"], l["name"], u))
        n += rn
        je_region[r["slug"]] = {"loipen": rn, "fehlt": dict(rf)}
    unbekannt_regionen = sorted(set(regionen or []) - {r["slug"] for r in index["regionen"]})
    return {"loipen": n, "fehlt": dict(fehlt), "liste": liste, "je_region": je_region, "unbekannt": unbekannt_regionen,
            "ohne_status": ohne_status}


def als_text(e: dict, mit_liste: bool = False) -> str:
    z = [f"{e['loipen']} Loipen geprüft; unbekannte Pflichtfelder je Feld:"]
    for k, bez in FELDER:
        z.append(f"  {bez}: {e['fehlt'].get(k, 0)}")
    z.append(f"Loipen ohne bekannten Status (Gespurt/Klassisch/Skating nicht verlangt): {e['ohne_status']}")
    z.append(f"Summe Loipen mit mindestens einem unbekannten Feld: {len({(a, c) for a, _, c, _, _ in e['liste']})}")
    for s in e["unbekannt"]:
        z.append(f"WARNUNG: Region {s} nicht in daten.json")
    if mit_liste:
        for reg, geb, i, name, u in e["liste"]:
            z.append(f"  {reg} | {geb} | {name} ({i}): {', '.join(u)}")
    return "\n".join(z)
