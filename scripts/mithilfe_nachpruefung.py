"""Mitmach-Seite (E-47): die gespeicherten Quellen erneut ansehen und Abweichungen listen.

    python scripts/mithilfe_nachpruefung.py --ausgabe nachpruefung.md            # pruefen, Stand fortschreiben
    python scripts/mithilfe_nachpruefung.py --ausgabe nachpruefung.md --nur-bericht  # Stand nicht speichern

Liest alle Quell-URLs aus config/loipenfelder/mithilfe-stefan.yaml, ruft jede Seite hoeflich ab (Pause, eigener
User-Agent) und vergleicht die Fundstellen (Zeilen mit Gebuehren, Schwierigkeit, Technik, Laengen ...) mit dem Stand in
config/mithilfe-pruefstand.json. Beim ersten Abruf wird nur der Stand angelegt. Der Bericht (Markdown) wird vom
Workflow "Mithilfe-Nachpruefung" als GitHub-Issue geoeffnet, wenn es einen Befund gibt (Exit-Code 1 = Befund).
Freitext-Quellen ohne Link (Telefonat) lassen sich nicht pruefen und stehen nicht im Bericht.
--stand-aktualisieren nimmt den aktuellen Zustand aller Seiten als neuen Ausgangspunkt an, ohne Bericht (nach Sichtung).
"""

import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen.mithilfe import HAND_DATEI, bericht, lade_hand, quellen_der_handschicht, vergleiche  # noqa: E402

STAND = ROOT / "config" / "mithilfe-pruefstand.json"


def abrufen(url: str, agent: str) -> tuple[int | None, str | None]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": agent})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:  # noqa: BLE001 - Netzfehler zaehlt als nicht erreichbar
        return None, None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ausgabe", type=Path, default=Path("nachpruefung.md"))
    ap.add_argument("--hand", type=Path, default=ROOT / "config" / "loipenfelder" / HAND_DATEI)
    ap.add_argument("--stand", type=Path, default=STAND)
    ap.add_argument("--nur-bericht", action="store_true")
    ap.add_argument("--stand-aktualisieren", action="store_true")
    a = ap.parse_args()
    agent = os.environ.get("LOIPEN_USER_AGENT", "LoipenBot/0.1 (+https://github.com/elron27/loipenblick)")
    pause = float(os.environ.get("LOIPEN_REQUEST_DELAY_S", "3"))
    heute = date.today()
    quellen = quellen_der_handschicht(lade_hand(a.hand))
    stand = json.loads(a.stand.read_text(encoding="utf-8")) if a.stand.exists() else {}
    ergebnisse = []
    for url, eintraege in sorted(quellen.items()):
        status, html = abrufen(url, agent)
        erg = vergleiche(url, stand.get(url), status, html, heute)
        stand[url] = erg["stand"]
        if a.stand_aktualisieren:
            erg["befund"] = []
        ergebnisse.append({"url": url, "eintraege": eintraege, "befund": erg["befund"], "diff": erg["diff"]})
        time.sleep(pause)
    for url in set(stand) - set(quellen):  # Quelle nicht mehr in der Handschicht
        del stand[url]
    if not a.nur_bericht:
        a.stand.write_text(json.dumps(stand, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    text = bericht(ergebnisse, heute)
    a.ausgabe.write_text(text, encoding="utf-8")
    befunde = sum(1 for e in ergebnisse if e["befund"])
    print(f"{len(ergebnisse)} Quellen, {befunde} mit Befund")
    return 1 if befunde else 0


if __name__ == "__main__":
    raise SystemExit(main())
