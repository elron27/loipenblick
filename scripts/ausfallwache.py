"""Ausfall-Wache (B37), Regeln in loipen/ausfallwache.py.

    python scripts/ausfallwache.py [--seite https://loipen-blick.de] [--repo owner/name] [--an benutzer] [--test]

Braucht `gh` mit Schreibrecht auf Issues (GitHub-Runner: GH_TOKEN). --test legt ein Probe-Issue an und schliesst es
gleich wieder, damit man sieht, ob die Nachricht von GitHub ankommt.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from loipen import ausfallwache as aw  # noqa: E402
from loipen.betriebsbericht import lade_bekannte  # noqa: E402
from loipen.stichprobe import _lies  # noqa: E402

LABEL = "ausfall"


def gh(pfad: str, daten: dict | None = None, methode: str | None = None):
    befehl = ["gh", "api", pfad] + (["-X", methode] if methode else []) + (["--input", "-"] if daten else [])
    r = subprocess.run(befehl, input=json.dumps(daten) if daten else None, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:  # ein stiller Fehler hier hiesse: niemand erfaehrt vom Ausfall
        raise RuntimeError(f"gh api {pfad}: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def lade_daten(seite: str, lies=_lies, warte=time.sleep, versuche: int = 3) -> dict | None:
    for versuch in range(versuche):
        try:
            daten = lies(seite, "daten.json", "LoipenblickPruefer/1.0")
            return daten if isinstance(daten, dict) else None
        except Exception as e:  # Netz, HTTP-Fehler, kaputtes JSON: alles heisst "nicht erreichbar"
            print(f"Versuch {versuch + 1}: {type(e).__name__}: {e}")
            if versuch < versuche - 1:
                warte(60)
    return None


def anlegen(repo: str, an: str, titel: str, text: str, api=gh) -> int:
    nummer = api(f"repos/{repo}/issues", {"title": titel, "body": text, "labels": [LABEL], "assignees": [an]})
    return nummer["number"]


def melde(repo: str, an: str, probleme: list[aw.Problem], beurteilbar: bool, api=gh) -> str:
    """Haelt das Issue aktuell. Gibt zurueck, was passiert ist: angelegt, geaendert, entwarnt oder nichts."""
    # nur eigene Issues anfassen: die Liste enthaelt auch Pull Requests und von Hand angelegte mit dem Label
    offene_issues = [i for i in api(f"repos/{repo}/issues?labels={LABEL}&state=open&per_page=100") or []
                     if "pull_request" not in i and aw.MARKE.search(i.get("body") or "")]
    if not offene_issues:
        if not probleme:
            return "nichts"
        titel = "Ausfall: " + ("Seite steht" if probleme[0].schluessel == "seite" else "Quelle gestört")
        anlegen(repo, an, titel, aw.text_neu(an, probleme), api)
        return "angelegt"
    issue = offene_issues[0]
    nr, body = issue["number"], issue.get("body") or ""
    vorher = aw.offene(body)
    neu, behoben, offen = aw.vergleiche(probleme, vorher, beurteilbar)
    if not offen:
        api(f"repos/{repo}/issues/{nr}/comments", {"body": aw.text_entwarnung(an, behoben or vorher)})
        api(f"repos/{repo}/issues/{nr}", {"state": "closed"}, "PATCH")
        return "entwarnt"
    if not neu and not behoben:
        return "nichts"
    api(f"repos/{repo}/issues/{nr}/comments", {"body": aw.text_aenderung(an, neu, behoben, offen)})
    api(f"repos/{repo}/issues/{nr}", {"body": aw.MARKE.sub(aw.marke(offen), body)}, "PATCH")
    return "geaendert"


def probe(repo: str, an: str, api=gh) -> None:
    nr = anlegen(repo, an, "Test der Ausfall-Wache", f"@{an} das ist nur ein Test: So kommt eine Ausfall-Meldung an. "
                 "Nichts zu tun.", api)
    api(f"repos/{repo}/issues/{nr}", {"state": "closed"}, "PATCH")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", default="https://loipen-blick.de")
    ap.add_argument("--repo", default="elron27/loipenblick")
    ap.add_argument("--an", default="elron27")
    ap.add_argument("--test", action="store_true")
    # Ein GitHub-Rechner erreicht die Seite manchmal allein nicht: dann noch nicht melden, sondern
    # den Workflow auf einem zweiten Rechner nachsehen lassen
    ap.add_argument("--erstpruefung", action="store_true")
    a = ap.parse_args()
    if a.test:
        probe(a.repo, a.an)
        print("Probe-Issue angelegt und geschlossen")
        return 0
    jetzt = datetime.now(ZoneInfo("Europe/Berlin"))
    daten = lade_daten(a.seite)
    if daten is None and a.erstpruefung:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("nachpruefen=true\n")
        print("Seite nicht erreichbar: ein zweiter Rechner prueft nach")
        return 0
    probleme, beurteilbar = aw.pruefe(daten, jetzt, lade_bekannte())
    for p in probleme:
        print(p.text)
    print(melde(a.repo, a.an, probleme, beurteilbar))
    return 0


if __name__ == "__main__":
    sys.exit(main())
