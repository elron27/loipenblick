"""GPX-Liste (Artifact "Loipenblick GPX-Liste") in die Handschicht uebernehmen.

    python scripts/gpx_liste_uebernehmen.py --datei gpx-liste.json --ziele ziele.json [--laden]
    LOIPEN_MITHILFE_PASSWORT=... python scripts/gpx_liste_uebernehmen.py --datei gpx-liste.json --abholen https://test.loipen-blick.de

--datei: JSON-Liste der Eintraege aus der Sammlung `gpx` des Artifacts (Felder loipe_id, name, gpx_url, gpx_text, gpx_name, quelle, am).
--ziele: JSON der Mitmach-Seite (mithilfe/ziele.php, Schluessel "loipen") oder --abholen (fragt die Testseite, Passwort aus der Umgebung).
--laden: Links, die auf eine GPX-Datei zeigen, herunterladen (hoechstens 1,5 MB, <gpx> muss drinstehen); sonst bleibt der Link ein Vermerk.
Ergebnis: config/loipenfelder/mithilfe-stefan.yaml und config/loipenfelder/gpx/*.gpx. Die Seite zeigt die Strecke mit Quelle und Datum
(loipen/loipenfelder.py hand_verlauf). Exit-Code 1, wenn etwas nicht uebernommen wurde.
"""

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen.mithilfe import HAND_DATEI, MAX_GPX_BYTES, gpx_liste_zu_eintraege, uebernehmen  # noqa: E402

UA = "LoipenBot/0.1 (+https://loipen-blick.de)"


def ziele_holen(basis: str, passwort: str) -> dict:
    def post(daten: dict) -> dict:
        req = urllib.request.Request(basis.rstrip("/") + "/mithilfe/api.php", data=json.dumps(daten).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())

    token = post({"aktion": "anmelden", "passwort": passwort})["token"]
    return post({"aktion": "ziele", "token": token})


def lade_url(url: str) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            roh = r.read(MAX_GPX_BYTES + 1)
    except Exception:
        return None
    text = roh.decode("utf-8", errors="replace")
    return text if len(roh) <= MAX_GPX_BYTES and "<gpx" in text[:4000].lower() else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datei", type=Path, required=True)
    ap.add_argument("--ziele", type=Path)
    ap.add_argument("--abholen", metavar="URL", help="Adresse der Testseite")
    ap.add_argument("--laden", action="store_true")
    ap.add_argument("--ziel", type=Path, default=ROOT / "config" / "loipenfelder" / HAND_DATEI)
    a = ap.parse_args()
    if bool(a.ziele) == bool(a.abholen):
        ap.error("entweder --ziele oder --abholen")
    if a.ziele:
        ziele = json.loads(a.ziele.read_text(encoding="utf-8"))
    else:
        passwort = os.environ.get("LOIPEN_MITHILFE_PASSWORT")
        if not passwort:
            ap.error("LOIPEN_MITHILFE_PASSWORT fehlt in der Umgebung")
        try:
            ziele = ziele_holen(a.abholen, passwort)
        except Exception as e:  # falsches Passwort, Netz, alte Version ohne Aktion `ziele`
            print(f"Ziele konnten nicht geholt werden: {e}")
            return 1
    docs = json.loads(a.datei.read_text(encoding="utf-8"))
    eintraege, meldungen = gpx_liste_zu_eintraege(docs, ziele.get("loipen", ziele), lade_url=lade_url if a.laden else None)
    erg = uebernehmen(eintraege, a.ziel)
    print(f"{erg['uebernommen']} Eintraege uebernommen nach {a.ziel}")
    for m in meldungen:
        print(f"NICHT UEBERNOMMEN {m}")
    for x in erg["abgelehnt"]:
        print(f"ABGELEHNT {x['id']}: {', '.join(x['fehler'])}")
    return 1 if (meldungen or erg["abgelehnt"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
