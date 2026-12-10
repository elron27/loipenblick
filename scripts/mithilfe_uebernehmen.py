"""Mitmach-Seite (E-47): Eingaben in die Handschicht uebernehmen.

    python scripts/mithilfe_uebernehmen.py --datei mithilfe-export-2026-12-10.json
    LOIPEN_MITHILFE_PASSWORT=... python scripts/mithilfe_uebernehmen.py --abholen https://test.loipen-blick.de

Die Datei ist der Export der Seite ("Eingaben exportieren"); --abholen holt sie selbst von der Testseite (Passwort aus
der Umgebung, nie als Argument). Ergebnis: config/loipenfelder/mithilfe-stefan.yaml (Quelle und Pruefdatum je Feld).
Ungueltige Eintraege werden gemeldet und uebersprungen. Exit-Code 1, wenn etwas abgelehnt wurde.
"""

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen.mithilfe import HAND_DATEI, uebernehmen  # noqa: E402


def abholen(basis: str, passwort: str) -> dict:
    def post(daten: dict) -> dict:
        req = urllib.request.Request(basis.rstrip("/") + "/mithilfe/api.php", data=json.dumps(daten).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "LoipenBot/0.1"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())

    token = post({"aktion": "anmelden", "passwort": passwort})["token"]
    return post({"aktion": "export", "token": token})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datei", type=Path)
    ap.add_argument("--abholen", metavar="URL", help="Adresse der Testseite")
    ap.add_argument("--ziel", type=Path, default=ROOT / "config" / "loipenfelder" / HAND_DATEI)
    a = ap.parse_args()
    if bool(a.datei) == bool(a.abholen):
        ap.error("entweder --datei oder --abholen")
    if a.datei:
        export = json.loads(a.datei.read_text(encoding="utf-8"))
    else:
        passwort = os.environ.get("LOIPEN_MITHILFE_PASSWORT")
        if not passwort:
            ap.error("LOIPEN_MITHILFE_PASSWORT fehlt in der Umgebung")
        export = abholen(a.abholen, passwort)
    erg = uebernehmen(export.get("eintraege") or [], a.ziel)
    print(f"{erg['uebernommen']} Eintraege uebernommen nach {a.ziel}")
    for x in erg["abgelehnt"]:
        print(f"ABGELEHNT {x['id']}: {', '.join(x['fehler'])}")
    return 1 if erg["abgelehnt"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
