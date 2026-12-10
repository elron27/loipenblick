"""Datenqualitaet der Pflichtfelder (Plan Datenluecken 10.12.2026, Stufe 1).

Misst auf der erzeugten Seite (daten.json, daten/*.json) je Pflichtfeld, ob eine Loipe einen echten Wert hat. Anders als
loipen/pflichtfelder.py (D28, "steht irgendwo noch unbekannt?") zaehlt "Quelle nennt keine Angabe" hier NICHT als
gefuellt: Das ist eine ehrliche Antwort, aber kein Wert.

Zustand je Loipe und Feld:
- echt: die Seite zeigt einen Wert (Quelle, Detailseite, OSM, Handangabe oder Berechnung, auch "geschaetzt")
- keine_angabe: kein Wert, aber belegte Leerstelle (url und geprueft_am)
- offen: weder Wert noch Beleg
- nicht verlangt (zaehlt in keinem Nenner): Schwierigkeit und Rundkurs bei Netz-Zeilen (loipennetz), Gespurt/Klassisch/
  Skating bei Loipen ohne bekannten Status

"Fehlende echte Werte" = keine_angabe + offen. Am 09.12.2026 abends waren das 3.923 (Plan-Doc).
"""

import csv
import io
import json
import math
from collections import defaultdict
from pathlib import Path

from loipen.pflichtfelder import FELDER, LIVE, _bekannt, parkplatz_ok

ZUSTAENDE = ("echt", "keine_angabe", "offen")
# Schwellwerte fuer die Testphase (Anteil echter Werte, Plan 10.12.2026); Tageswerte haben keine Schwelle
SCHWELLE = {"parkplatz": 0.95, "laenge": 0.90, "technik": 0.90, "schwierigkeit": 0.75, "flutlicht": 0.75,
            "parkgebuehr": 0.75, "rundkurs": 0.70}
KA_NAME = {"laenge_km": "laenge", "nachtloipe": "flutlicht"}
BEZ = dict(FELDER)


def zustaende(l: dict) -> dict[str, str | None]:
    """{feld: "echt" | "keine_angabe" | "offen" | None (nicht verlangt)} fuer eine Loipe der Seite."""
    park, gebuehr = parkplatz_ok(l.get("parken"))
    echt = {
        "parkplatz": park, "parkgebuehr": gebuehr, "laenge": l.get("laenge_km") is not None,
        "gespurt": l.get("gespurt_km") is not None or l.get("gespurt_geschaetzt_km") is not None,
        "klassisch": _bekannt(l.get("status_klassisch")), "skating": _bekannt(l.get("status_skating")),
        "schwierigkeit": _bekannt(l.get("schwierigkeit")), "technik": _bekannt(l.get("technik")),
        "rundkurs": l.get("rundkurs") is not None, "flutlicht": l.get("nachtloipe") is not None,
    }
    belegt = {KA_NAME.get(k, k) for k, b in (l.get("keine_angabe") or {}).items()
              if isinstance(b, dict) and b.get("url") and b.get("geprueft_am")}
    erg: dict[str, str | None] = {}
    for k, _ in FELDER:
        erg[k] = "echt" if echt[k] else ("keine_angabe" if k in belegt else "offen")
    if l.get("loipennetz"):
        erg["schwierigkeit"] = erg["rundkurs"] = None
    if l.get("status") in (None, "unbekannt"):
        for k in LIVE:
            erg[k] = None
    return erg


def _leer() -> dict:
    return {k: dict.fromkeys(ZUSTAENDE, 0) for k, _ in FELDER}


def messe(site: Path) -> dict:
    """Zaehlt die Zustaende gesamt, je Region, je Quelle und je Gebiet."""
    site = Path(site)
    index = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    gesamt, je_region, je_quelle, je_gebiet = _leer(), {}, {}, {}
    n = 0
    for r in index["regionen"]:
        daten = json.loads((site / r["datei"]).read_text(encoding="utf-8"))
        reg = je_region.setdefault(r["slug"], {"name": r.get("name", r["slug"]), "loipen": 0, "felder": _leer()})
        for g in daten["gebiete"]:
            geb = je_gebiet.setdefault((r["slug"], g["slug"]), {"region": r["slug"], "gebiet": g["slug"],
                                                                "name": g.get("name", g["slug"]), "loipen": 0,
                                                                "felder": _leer(), "quellen": defaultdict(int)})
            for l in g["loipen"]:
                n += 1
                qname = (l.get("quelle") or {}).get("name") or "ohne Quelle"
                q = je_quelle.setdefault(qname, {"loipen": 0, "felder": _leer()})
                for ziel in (reg, geb, q):
                    ziel["loipen"] += 1
                geb["quellen"][qname] += 1
                for k, z in zustaende(l).items():
                    if z is None:
                        continue
                    for ziel in (gesamt, reg["felder"], geb["felder"], q["felder"]):
                        ziel[k][z] += 1
    return {"stand": index.get("erzeugt"), "loipen": n, "felder": gesamt, "je_region": je_region,
            "je_quelle": je_quelle, "je_gebiet": je_gebiet}


def fehlend(felder: dict, k: str | None = None) -> int:
    if k:
        return felder[k]["keine_angabe"] + felder[k]["offen"]
    return sum(fehlend(felder, f) for f, _ in FELDER)


def anteil(felder: dict, k: str) -> float | None:
    z = felder[k]
    nenner = sum(z.values())
    return z["echt"] / nenner if nenner else None


def bis_schwelle(felder: dict, k: str) -> int | None:
    """Wie viele echte Werte bis zur Schwelle fehlen (0 = erreicht), None ohne Schwelle."""
    if k not in SCHWELLE:
        return None
    nenner = sum(felder[k].values())
    return max(0, math.ceil(SCHWELLE[k] * nenner - 1e-9) - felder[k]["echt"])


def _pz(x: float | None) -> str:
    return "–" if x is None else f"{x * 100:.0f} %"


def _z(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def arbeitsliste(m: dict) -> list[dict]:
    """Gebiete nach fehlenden echten Werten absteigend, mit kumuliertem Anteil an allen Luecken."""
    gesamt = fehlend(m["felder"]) or 1
    zeilen, kum = [], 0
    for g in sorted(m["je_gebiet"].values(), key=lambda g: (-fehlend(g["felder"]), g["region"], g["gebiet"])):
        f = fehlend(g["felder"])
        if not f:
            continue
        kum += f
        z = {"region": g["region"], "gebiet": g["gebiet"], "name": g["name"], "loipen": g["loipen"], "fehlend": f,
             "anteil_kumuliert": f"{kum / gesamt * 100:.1f}"}
        for k, _ in FELDER:
            z[k] = fehlend(g["felder"], k)
        z["davon_keine_angabe"] = sum(g["felder"][k]["keine_angabe"] for k, _ in FELDER)
        z["quellen"] = "; ".join(f"{q} ({n})" for q, n in sorted(g["quellen"].items(), key=lambda x: -x[1]))
        zeilen.append(z)
    return zeilen


def arbeitsliste_csv(m: dict) -> str:
    spalten = ["region", "gebiet", "name", "loipen", "fehlend", "anteil_kumuliert", *(k for k, _ in FELDER),
               "davon_keine_angabe", "quellen"]
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=spalten, lineterminator="\n")
    w.writeheader()
    w.writerows(arbeitsliste(m))
    return out.getvalue()


def bericht(m: dict, datum: str, vorher: dict | None = None) -> str:
    """Markdown-Bericht: Stand je Feld mit Abstand zur Schwelle, je Region, je Quelle, die 20 groessten Gebiete."""
    f = m["felder"]
    z = [f"# Datenqualität {datum}", "",
         f"Seite erzeugt {m['stand'] or '?'}, {_z(m['loipen'])} Loipen. **Fehlende echte Werte: {_z(fehlend(f))}**"
         + (f" (Vortag {_z(int(vorher['fehlend']))})" if vorher else "") + ".", "",
         "„Quelle nennt keine Angabe“ zählt hier als fehlend. Nicht verlangt: Schwierigkeit und Rundkurs bei Netz-Zeilen,"
         " Gespurt/Klassisch/Skating bei Loipen ohne bekannten Status.", "",
         "## Je Feld", "",
         "| Feld | Echt | Keine Angabe | Offen | Anteil echt | Schwelle | Bis zur Schwelle |",
         "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k, bez in FELDER:
        b = bis_schwelle(f, k)
        z.append(f"| {bez} | {_z(f[k]['echt'])} | {_z(f[k]['keine_angabe'])} | {_z(f[k]['offen'])} | {_pz(anteil(f, k))} | "
                 f"{_pz(SCHWELLE.get(k))} | {'–' if b is None else ('erreicht' if b == 0 else _z(b))} |")
    kurz = [k for k, _ in FELDER if k not in LIVE]
    kopf = " | ".join(BEZ[k].split(":")[0] if k != "parkgebuehr" else "Gebühr" for k in kurz)
    z += ["", "## Je Region (Anteil echt)", "", f"| Region | Loipen | Fehlend | {kopf} |",
          "| --- | ---: | ---: |" + " ---: |" * len(kurz)]
    for slug, r in sorted(m["je_region"].items(), key=lambda x: -fehlend(x[1]["felder"])):
        z.append(f"| {r['name']} | {r['loipen']} | {_z(fehlend(r['felder']))} | "
                 + " | ".join(_pz(anteil(r["felder"], k)) for k in kurz) + " |")
    z += ["", "## Je Quelle (Anteil echt)", "", f"| Quelle | Loipen | Fehlend | {kopf} |",
          "| --- | ---: | ---: |" + " ---: |" * len(kurz)]
    for name, q in sorted(m["je_quelle"].items(), key=lambda x: -fehlend(x[1]["felder"])):
        z.append(f"| {name} | {q['loipen']} | {_z(fehlend(q['felder']))} | "
                 + " | ".join(_pz(anteil(q["felder"], k)) for k in kurz) + " |")
    liste = arbeitsliste(m)
    z += ["", f"## Gebiets-Arbeitsliste (Top 20 von {len(liste)}, ganze Liste in arbeitsliste.csv)", "",
          "| Gebiet | Region | Loipen | Fehlend | kumuliert |", "| --- | --- | ---: | ---: | ---: |"]
    for g in liste[:20]:
        z.append(f"| {g['name']} | {g['region']} | {g['loipen']} | {g['fehlend']} | {g['anteil_kumuliert']} % |")
    return "\n".join(z) + "\n"


VERLAUF_SPALTEN = ["datum", "stand", "loipen", "fehlend", *(f"echt_{k}" for k, _ in FELDER),
                   *(f"fehlend_{k}" for k, _ in FELDER)]


def verlauf_zeile(m: dict, datum: str) -> dict:
    f = m["felder"]
    z = {"datum": datum, "stand": m["stand"] or "", "loipen": m["loipen"], "fehlend": fehlend(f)}
    for k, _ in FELDER:
        a = anteil(f, k)
        z[f"echt_{k}"] = "" if a is None else f"{a * 100:.1f}"
        z[f"fehlend_{k}"] = fehlend(f, k)
    return z


def verlauf_fortschreiben(alt: str, zeile: dict) -> str:
    """Eine Zeile pro Tag: gleicher Tag wird ersetzt, sortiert nach Datum."""
    zeilen = [r for r in csv.DictReader(io.StringIO(alt)) if r.get("datum") and r["datum"] != zeile["datum"]] if alt else []
    zeilen.append({k: str(v) for k, v in zeile.items()})
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=VERLAUF_SPALTEN, lineterminator="\n", extrasaction="ignore", restval="")
    w.writeheader()
    w.writerows(sorted(zeilen, key=lambda r: r["datum"]))
    return out.getvalue()
