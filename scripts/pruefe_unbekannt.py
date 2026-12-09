"""Prueft, ob in einer Region noch Felder "unbekannt" sind (D40). Gemeinsam fuer alle Regions-Threads.

    python scripts/pruefe_unbekannt.py --seite site --region oetztal-pitztal --region lungau [--land AT] [--bundesland Tirol]
        [--live-streng] [--liste 50] [--json offen.json]

Exit-Code 1, solange Pflichtfelder (Laenge, Schwierigkeit, Technik, Rundkurs, Flutlicht, Parkplatz) fehlen;
mit --live-streng auch Gespurt/Klassisch/Skating. Seite: Ordner mit daten.json (z. B. .live/site aus der Live-Pruefung
oder eine Seite aus den Fixtures: LOIPEN_UMLEITUNG=<Attrappe> python scripts/live_pruefung.py --erlaube-umleitung).
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loipen.unbekannt import als_text, ist_sauber, pruefe  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", type=Path, default=Path("site"))
    ap.add_argument("--region", action="append", help="Regions-Slug, mehrfach moeglich")
    ap.add_argument("--land", action="append")
    ap.add_argument("--bundesland", action="append")
    ap.add_argument("--live-streng", action="store_true")
    ap.add_argument("--liste", type=int, default=0, help="die ersten n Loipen mit Luecken auflisten")
    ap.add_argument("--json", type=Path, help="alle Loipen mit Luecken als JSON")
    a = ap.parse_args()
    e = pruefe(a.seite, set(a.region or []), set(a.land or []), set(a.bundesland or []))
    print(als_text(e, a.live_streng, a.liste))
    if a.json:
        a.json.write_text(json.dumps(e.offen, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if ist_sauber(e, a.live_streng) else 1


if __name__ == "__main__":
    raise SystemExit(main())
