"""Seit wann ist welches Gebiet dabei? Liest die Git-Historie von config/gebiete.yaml und schreibt
config/gebiete-seit.yaml (Seite /entstehung/, B17 AK 15).

Der Image-Workflow ruft das Skript vor jedem Bau mit der ganzen Historie auf, darum muss niemand die Datei von Hand
pflegen. Es braucht nur git und die Standardbibliothek. Es zaehlt der Tag, an dem ein Gebiet nach main kam.
"""

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

WURZEL = Path(__file__).resolve().parent.parent
QUELLE = "config/gebiete.yaml"
ZIEL = WURZEL / "config" / "gebiete-seit.yaml"
# Nur umbenannt: neuer Name -> alter Name
UMBENANNT = {"boehmerwald-schoeneben": "osm-boehmerwald-schoeneben"}


def _git(*befehl: str) -> str:
    return subprocess.run(["git", "-C", str(WURZEL), *befehl], check=True, capture_output=True, text=True).stdout


def slugs(yaml_text: str) -> list[str]:
    """Kurznamen der Gebiete (nicht der Regionen) in der Reihenfolge der Datei."""
    teile = re.split(r"(?m)^gebiete:\s*$", yaml_text, maxsplit=1)
    if len(teile) < 2:
        return []
    block = re.split(r"(?m)^[A-Za-z_]+:", teile[1], maxsplit=1)[0]
    return re.findall(r"(?m)^\s*- slug: [\"']?([a-z0-9-]+)", block)


def erste_tage(staende: list[tuple[str, str]]) -> dict[str, str]:
    """staende: (Zeitpunkt ISO, Inhalt der gebiete.yaml), aelteste zuerst. Ergebnis nur fuer heutige Gebiete."""
    seit: dict[str, str] = {}
    jetzt: list[str] = []
    for zeit, inhalt in staende:
        jetzt = slugs(inhalt)
        tag = datetime.fromisoformat(zeit).astimezone(ZoneInfo("Europe/Berlin")).date().isoformat()
        for s in jetzt:
            seit.setdefault(s, tag)
    for neu, alt in UMBENANNT.items():
        if neu in seit and alt in seit:
            seit[neu] = min(seit[neu], seit[alt])
    return {s: seit[s] for s in jetzt}


def main() -> int:
    if _git("rev-parse", "--is-shallow-repository").strip() == "true":
        print("Die Git-Historie ist unvollstaendig (shallow), gebiete-seit.yaml bleibt wie sie ist.", file=sys.stderr)
        return 1
    zeilen = _git("log", "--first-parent", "--reverse", "--format=%H %cI", "--", QUELLE).splitlines()
    seit = erste_tage([(z.split()[1], _git("show", f"{z.split()[0]}:{QUELLE}")) for z in zeilen])
    if not seit:
        print("Keine Gebiete gefunden.", file=sys.stderr)
        return 1
    kopf = ("# Erzeugt von scripts/gebiete_seit.py aus der Git-Historie, nicht von Hand aendern.\n"
            "# Der Image-Workflow erneuert die Datei vor jedem Bau.\n")
    ZIEL.write_text(kopf + "".join(f"{s}: '{t}'\n" for s, t in sorted(seit.items(), key=lambda x: (x[1], x[0]))),
                    encoding="utf-8")
    print(f"{len(seit)} Gebiete, letzter Zugang {max(seit.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
