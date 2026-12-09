"""D28: Detailseiten der Hochschwarzwald-Loipen (Schnappschuss-Ordner) als Stammdaten ablegen.

    python scripts/hochschwarzwald_details.py [--aus tests/fixtures/hochschwarzwald/2026-12-09/touren]

Liest die per Workflow "Schnappschuss" geholten Detailseiten (scripts/schnappschuss.txt) und schreibt
config/stammdaten/hochschwarzwald.yaml: Technik, Rundkurs, Flutlicht, Startpunkt und Parkplaetze mit Entfernung zum Start.
Nur Fakten, keine Beschreibungstexte (E-40). Quelle: hochschwarzwald.de, Erlaubnis nur_test.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen.adapters.hochschwarzwald import parse_detail  # noqa: E402

KOPF = (
    "# D28: Stammdaten der Hochschwarzwald-Loipen aus den Detailseiten, erzeugt von scripts/hochschwarzwald_details.py.\n"
    "# Quelle: hochschwarzwald.de (Hochschwarzwald Tourismus, nur_test). Nur Fakten. Von Hand nicht aendern:\n"
    "# Handangaben gehoeren nach config/stammdaten/hand.yaml (sie gehen vor, D21 AK 3).\n"
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aus", type=Path, default=ROOT / "tests/fixtures/hochschwarzwald/2026-12-09/touren")
    ap.add_argument("--stand", default=date.today().isoformat())
    a = ap.parse_args()
    ergebnis = {}
    for f in sorted(a.aus.glob("*.html")):
        d = parse_detail(f.read_text(encoding="utf-8"))
        if d:
            ergebnis[f.stem] = {**d, "url": f"https://www.hochschwarzwald.de/touren/{f.stem}", "geprueft_am": a.stand}
    text = KOPF + yaml.safe_dump({"herkunft": "quelle", "quellen": {"hochschwarzwald": ergebnis}}, allow_unicode=True, sort_keys=False)
    (ROOT / "config" / "stammdaten" / "hochschwarzwald.yaml").write_text(text, encoding="utf-8")
    print(f"{len(ergebnis)} Loipen geschrieben")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
