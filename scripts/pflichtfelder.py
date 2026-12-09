"""Prueft die Pflichtfelder (D28) einer erzeugten Seite. Exit-Code 1, solange irgendwo "unbekannt" steht.

    python scripts/pflichtfelder.py --seite site --bundesland Bayern --region osm-rhoen --region fichtelgebirge
    python scripts/pflichtfelder.py --seite site --liste      # zusaetzlich jede betroffene Loipe

Gemeinsam fuer alle Regions-Threads. Seite erzeugen: scripts/live_pruefung.py (siehe docs/testumgebung.md).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loipen.pflichtfelder import als_markdown, lies_ausnahmen, pruefe  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", type=Path, default=Path("site"))
    ap.add_argument("--region", action="append", help="Regions-Slug, mehrfach moeglich; Standard alle")
    ap.add_argument("--bundesland")
    ap.add_argument("--ausnahmen", type=Path, default=Path("config/pflichtfelder-ausnahmen.yaml"))
    ap.add_argument("--liste", action="store_true")
    args = ap.parse_args()
    erg = pruefe(args.seite, args.region, args.bundesland, lies_ausnahmen(args.ausnahmen))
    print(als_markdown(erg))
    if args.liste:
        for l in erg["loipen"]:
            print(f"- {l['region']}/{l['gebiet']} #{l['id']} {l['name']}: {', '.join(l['fehlt'])}")
    return 1 if erg["loipen"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
