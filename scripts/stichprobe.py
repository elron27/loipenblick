"""Stichprobe fuer den Datenpruefer (Prueferplan 13.12.2026, Schritt 2).

    python scripts/stichprobe.py [--seite https://loipen-blick.de | site/] [--anzahl 20] [--datum 2026-12-13]
                                 [--ausgabe docs/pruefberichte/daten-2026-12-13.md]

Liest die erzeugte Seite (Standard: die Live-Seite), waehlt die Stichprobe (loipen/stichprobe.py) und schreibt den
Pruefauftrag als Markdown. Die Spalten "Quelle sagt" und "Ergebnis" fuellt der Datenpruefer nach dem Oeffnen der
Quellseiten (.claude/agents/datenpruefer.md). Aendert nichts an Daten oder Code.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from loipen import stichprobe as sp  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", default="https://loipen-blick.de", help="Adresse der Seite oder Ordner mit daten.json")
    ap.add_argument("--anzahl", type=int, default=20)
    ap.add_argument("--datum", type=date.fromisoformat, default=date.today())
    ap.add_argument("--ausgabe", type=Path)
    a = ap.parse_args()
    haupt, loipen = sp.lade(a.seite)
    altbestand = {z.strip() for z in (WURZEL / "tests" / "offen_beleg_altbestand.txt").read_text(encoding="utf-8")
                  .splitlines() if z.strip() and not z.startswith("#")}
    name_zu_key = {q["name"]: q["key"] for q in haupt.get("quellen", []) if isinstance(q, dict)}
    proben = sp.waehle(loipen, altbestand, name_zu_key, a.anzahl, a.datum)
    text = sp.als_markdown(proben, haupt.get("erzeugt", "?"), a.seite, a.datum)
    if a.ausgabe:
        a.ausgabe.parent.mkdir(parents=True, exist_ok=True)
        a.ausgabe.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
