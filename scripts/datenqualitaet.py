"""Datenqualitaet messen (Plan Datenluecken, Stufe 1): echte Werte je Feld, Region und Quelle.

    python scripts/datenqualitaet.py --seite site --ausgabe out [--datum 2026-12-10]

Schreibt in --ausgabe: bericht.md (Stand je Feld/Region/Quelle, Abstand zu den Schwellwerten), arbeitsliste.csv
(Gebiete nach fehlenden echten Werten), verlauf.csv (eine Zeile pro Tag) und schneetest.csv (Loipen ohne Meldung trotz
Schnee, loipen/schneetest.py). verlauf.csv und schneetest.csv werden fortgeschrieben.
Laeuft taeglich nach der Live-Pruefung (.github/workflows/datenqualitaet.yml) und legt die Dateien auf den Branch
`datenqualitaet`. Ohne --ausgabe nur die Kurzfassung auf stdout.
"""

import argparse
import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loipen import datenqualitaet as dq  # noqa: E402
from loipen import schneetest  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", type=Path, default=Path("site"))
    ap.add_argument("--ausgabe", type=Path)
    ap.add_argument("--datum", help="Tag der Messung (Standard: Erzeugungstag der Seite)")
    a = ap.parse_args()
    m = dq.messe(a.seite)
    datum = a.datum or (m["stand"] or "")[:10]
    if not datum:
        ap.error("--datum fehlt und daten.json nennt kein Erzeugungsdatum")
    print(f"{datum}: {m['loipen']} Loipen, fehlende echte Werte {dq.fehlend(m['felder'])}")
    for k, bez in dq.FELDER:
        print(f"  {bez}: fehlend {dq.fehlend(m['felder'], k)}, Anteil echt {dq._pz(dq.anteil(m['felder'], k))}")
    if a.ausgabe:
        a.ausgabe.mkdir(parents=True, exist_ok=True)
        pfad = a.ausgabe / "verlauf.csv"
        alt = pfad.read_text(encoding="utf-8") if pfad.exists() else ""
        vorher = [r for r in csv.DictReader(io.StringIO(alt)) if r.get("datum", "") < datum] if alt else []
        ohne, mit_schnee = schneetest.messe(a.seite, datum)
        print(f"  Schneetest: {len(ohne)} von {mit_schnee} Loipen bei Schnee ohne Meldung")
        (a.ausgabe / "bericht.md").write_text(dq.bericht(m, datum, vorher[-1] if vorher else None)
                                              + schneetest.bericht(ohne, mit_schnee), encoding="utf-8")
        liste = a.ausgabe / "schneetest.csv"
        liste.write_text(schneetest.fortschreiben(liste.read_text(encoding="utf-8") if liste.exists() else "", ohne, datum),
                         encoding="utf-8")
        (a.ausgabe / "arbeitsliste.csv").write_text(dq.arbeitsliste_csv(m), encoding="utf-8")
        pfad.write_text(dq.verlauf_fortschreiben(alt, dq.verlauf_zeile(m, datum)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
