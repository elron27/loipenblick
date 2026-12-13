"""Rechte-Bericht (Prueferplan 13.12.2026, Schritt 6), Logik in loipen/rechtebericht.py.

    python scripts/rechtebericht.py [--seite https://loipen-blick.de] [--ohne-robots] [--ausgabe datei.md]
"""

import argparse
import sys
import urllib.request
from datetime import date
from pathlib import Path

import yaml

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from loipen import rechtebericht as rb  # noqa: E402
from loipen.stichprobe import lade  # noqa: E402

UA = "LoipenblickPruefer/1.0 (+https://loipen-blick.de)"


def hole_robots(basen: set[str]) -> dict[str, str | None]:
    out = {}
    for b in sorted(basen):
        try:
            req = urllib.request.Request(b.rstrip("/") + "/robots.txt", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310
                out[b] = r.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 (nicht abrufbar = keine Aussage)
            out[b] = None
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", default="https://loipen-blick.de")
    ap.add_argument("--ohne-robots", action="store_true")
    ap.add_argument("--ausgabe", type=Path)
    a = ap.parse_args()
    quellen = yaml.safe_load((WURZEL / "config" / "sources.yaml").read_text(encoding="utf-8"))["quellen"]
    haupt, loipen = lade(a.seite)
    namen = {(l.get("quelle") or {}).get("name", "") for _, _, l in loipen}
    robots = None if a.ohne_robots else hole_robots({q["base_url"] for q in quellen if q.get("base_url")})
    r = rb.pruefe(quellen, haupt, namen, WURZEL, robots, ua="LoipenBot")
    text = rb.als_markdown(r, f"{date.today():%m/%Y}", haupt.get("erzeugt", "?"))
    if a.ausgabe:
        a.ausgabe.parent.mkdir(parents=True, exist_ok=True)
        a.ausgabe.write_text(text, encoding="utf-8")
    print(text)
    return 1 if r.rot else 0


if __name__ == "__main__":
    sys.exit(main())
