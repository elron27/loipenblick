"""Erzeugt die Seite aus den Schnappschuessen in tests/fixtures (ohne Netz), z. B. fuer scripts/pflichtfelder.py.

    LOIPEN_DATABASE_URL=postgresql+psycopg://loipen:loipen@localhost:5432/loipen_gen \
        python scripts/seite_aus_fixtures.py --ausgabe /tmp/site

Die Datenbank sollte leer sein (alembic upgrade head vorher). Ohne Wetter; Stand = heute 12:00 Uhr.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen import generator  # noqa: E402
from loipen.db import session_scope  # noqa: E402
from tests.helpers import lade_alle_fixtures  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ausgabe", type=Path, default=Path("/tmp/site"))
    args = ap.parse_args()
    jetzt = datetime.now(ZoneInfo("Europe/Berlin")).replace(hour=12, minute=0, second=0, microsecond=0)
    with session_scope() as s:
        lade_alle_fixtures(s, jetzt, mit_wetter=False)
        generator.erzeuge(s, args.ausgabe, jetzt)
    print("Seite in", args.ausgabe)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
