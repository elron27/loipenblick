"""Pflichtfelder-Pruefung (D28): meldet je Region, wie viele Loipen noch "unbekannte" Pflichtfelder haben.

    python scripts/pflichtfelder.py --seite site --region achensee-karwendel --region zillertal [--liste]
    python scripts/pflichtfelder.py --seite site --gruppe tirol-nord-ost

Exit-Code 1, solange mindestens ein Pflichtfeld fehlt. Gruppen stehen in GRUPPEN (eine Zeile je Thread/Region).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loipen.pflichtfelder import als_text, pruefe  # noqa: E402

GRUPPEN = {
    "oberbayern-ost": ["tegernseer-tal", "leitzachtal", "priental", "chiemgau", "berchtesgadener-land", "bayerisches-inntal",
                       "schlierseer-land", "osm-miesbacher-land", "osm-rosenheimer-land"],
    "tirol-nord-ost": ["achensee-karwendel", "alpbachtal-wildschoenau", "ausserfern", "innsbruck-umgebung", "kaiserwinkl",
                       "kitzbueheler-alpen", "kufsteinerland", "osttirol", "seefeld-mieming", "wilder-kaiser", "zillertal"],
    "nordbayern": ["bayerischer-wald", "fichtelgebirge", "fraenkische-schweiz", "osm-franken", "osm-frankenwald",
                   "osm-oberpfalz", "osm-rhoen", "osm-spessart"],
    "baden-wuerttemberg": ["hochschwarzwald", "nordschwarzwald", "schwaebische-alb", "wuerttembergisches-allgaeu"],
    "tirol-west-salzburg-steiermark-kaernten": [
        "oetztal-pitztal", "oberland-arlberg", "fuschlseeregion", "gasteinertal", "lungau", "nassfeld-gailtal", "weissensee",
        "ausseerland", "gesaeuse", "hochsteiermark", "lipizzanerheimat", "murtal", "oststeiermark", "murau", "schladming-dachstein"],
    "oberland-allgaeu": ["oberallgaeu", "ostallgaeu", "kleinwalsertal", "alpenwelt-karwendel", "ammergauer-alpen",
                         "zwei-seen-land"],
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", type=Path, default=Path("site"))
    ap.add_argument("--region", action="append", default=[])
    ap.add_argument("--gruppe", choices=sorted(GRUPPEN))
    ap.add_argument("--liste", action="store_true", help="jede betroffene Loipe auflisten")
    a = ap.parse_args()
    regionen = a.region + (GRUPPEN[a.gruppe] if a.gruppe else [])
    e = pruefe(a.seite, regionen or None)
    print(als_text(e, a.liste))
    return 1 if e["liste"] or e["unbekannt"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
