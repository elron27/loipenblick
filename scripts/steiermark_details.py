"""D28: Streckenverlauf der steiermark.com-Langlauftouren aus den GPX-Schnappschuessen -> config/stammdaten/steiermark.yaml.

    python scripts/steiermark_details.py [--details tests/fixtures/steiermark/details-2026-12-09] [--gpx .../gpx-2026-12-09]
        [--liste tests/fixtures/steiermark/2026-11-14]

Der Schluessel einer Loipe (source_key) ist der Name aus der Liste (wie loipen/adapters/steiermark.py). Der Verlauf kommt
als Stammdatum "verlauf" ([[lat, lon], ...], hoechstens 120 Punkte) mit Herkunft "quelle"; Laenge, Rundkurs und Start
leitet der Generator daraus ab (D28).
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen.adapters.steiermark import _schluessel, steiermark_teaser  # noqa: E402
from loipen.gpx import lies_gpx  # noqa: E402
from loipen.steiermark_text import werte_aus_beschreibung  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "steiermark"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", type=Path, default=FIX / "2026-11-14")
    ap.add_argument("--details", type=Path, default=FIX / "details-2026-12-09")
    ap.add_argument("--gpx", type=Path, default=FIX / "gpx-2026-12-09")
    ap.add_argument("--stand", default="2026-12-09")
    ap.add_argument("--ziel", type=Path, default=ROOT / "config" / "stammdaten" / "steiermark.yaml")
    a = ap.parse_args()
    eintraege: dict[str, dict] = {}
    for seite in sorted(a.liste.glob("tourenportal-langlauf-p*.html")):
        for t in steiermark_teaser(seite.read_text(encoding="utf-8")):
            m = re.search(r"_tour_(\d+)", t["href"])
            gpx = a.gpx / f"{m.group(1)}.gpx" if m else None
            if not gpx or not gpx.exists():
                continue
            verlauf = lies_gpx(gpx.read_text(encoding="utf-8", errors="replace"))
            detail = a.details / f"{m.group(1)}.html"
            text = werte_aus_beschreibung(detail.read_text(encoding="utf-8"), t["name"]) if detail.exists() else {}
            if "nachtloipe" not in text and detail.exists():
                # Die Beschreibung nennt keine Beleuchtung: "nein", mit Hinweis (Regel D28 fuer Quellen mit voller Beschreibung)
                text["nachtloipe"] = False
                text["hinweise"] = {"nachtloipe": "Beschreibung nennt keine Beleuchtung"}
            if len(verlauf) >= 2:
                eintraege[_schluessel(t["name"])] = {
                    "verlauf": verlauf, **text, "url": "https://www.steiermark.com" + t["href"], "geprueft_am": a.stand}
    kopf = ("# D28: Streckenverlauf der steiermark.com-Langlauftouren (GPX-Download der Tourenseite), erzeugt von\n"
            "# scripts/steiermark_details.py aus den Schnappschuessen. Nicht von Hand aendern.\n")
    a.ziel.write_text(kopf + yaml.safe_dump({"herkunft": "quelle", "quellen": {"steiermark": dict(sorted(eintraege.items()))}},
                                            allow_unicode=True, sort_keys=False, default_flow_style=None), encoding="utf-8")
    print(f"{len(eintraege)} Strecken -> {a.ziel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
