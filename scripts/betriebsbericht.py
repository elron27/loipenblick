"""Taeglicher Betriebsbericht (Prueferplan 13.12.2026, Schritt 3), Logik in loipen/betriebsbericht.py.

    python scripts/betriebsbericht.py [--seite https://loipen-blick.de] [--verlauf verlauf.csv] [--ausgabe ordner]
                                      [--repo elron27/loipenblick]

Liest daten.json der Live-Seite und, wenn `gh` angemeldet ist (GitHub-Runner: GH_TOKEN), die letzten Laeufe auf main.
Schreibt bericht.md und schreibt verlauf.csv fort (60 Tage). Rueckgabe 0 bei Gruen/Gelb, 1 bei Rot.
"""

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "scripts"))

from loipen import betriebsbericht as bb  # noqa: E402
from loipen.stichprobe import _lies  # noqa: E402


def gh(pfad: str) -> dict | list | None:
    try:
        r = subprocess.run(["gh", "api", pfad], capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def laeufe(repo: str) -> dict:
    out = {}
    for datei, name in (("tests.yml", "Tests"), ("live.yml", "Live-Pruefung"), ("datenqualitaet.yml", "Datenqualitaet")):
        par = "?branch=main&per_page=1&status=completed" if name == "Tests" else "?per_page=1&status=completed"
        d = gh(f"repos/{repo}/actions/workflows/{datei}/runs{par}")
        if d and d.get("workflow_runs"):
            out[name] = d["workflow_runs"][0].get("conclusion")
    return out


def commit_datum(repo: str, sha: str | None) -> date | None:
    if not sha:
        return None
    d = gh(f"repos/{repo}/commits/{sha}")
    try:
        return date.fromisoformat(d["commit"]["committer"]["date"][:10]) if d else None
    except (KeyError, TypeError, ValueError):
        return None


def betrieb_json(seite: str) -> dict | None:
    try:
        return _lies(seite, "betrieb.json", "LoipenblickPruefer/1.0")
    except Exception:  # aeltere Images schreiben die Datei noch nicht
        return None


def webspace(seite: str, haupt: dict) -> dict[str, int | None]:
    """Statuscode je Skript auf ein GET ohne Angaben; es loest nichts aus. None = keine Antwort."""
    codes: dict[str, int | None] = {}
    for skript in bb.webspace_skripte(haupt):
        anfrage = urllib.request.Request(f"{seite.rstrip('/')}/{skript}", headers={"User-Agent": "LoipenblickPruefer/1.0"})
        try:
            with urllib.request.urlopen(anfrage, timeout=30) as r:
                codes[skript] = r.status
        except urllib.error.HTTPError as e:
            codes[skript] = e.code
        except OSError:
            codes[skript] = None
    return codes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", default="https://loipen-blick.de")
    ap.add_argument("--verlauf", type=Path)
    ap.add_argument("--ausgabe", type=Path)
    ap.add_argument("--repo", default="elron27/loipenblick")
    a = ap.parse_args()

    haupt = _lies(a.seite, "daten.json", "LoipenblickPruefer/1.0")
    jetzt = datetime.now(ZoneInfo("Europe/Berlin")).replace(tzinfo=None)
    verlauf = a.verlauf.read_text(encoding="utf-8") if a.verlauf and a.verlauf.exists() else ""
    main_c = gh(f"repos/{a.repo}/commits/main")
    main_sha = main_c["sha"][:7] if main_c else None
    main_datum = date.fromisoformat(main_c["commit"]["committer"]["date"][:10]) if main_c else None
    b = bb.pruefe(haupt, jetzt, verlauf, laeufe(a.repo), main_sha, main_datum,
                  commit_datum(a.repo, haupt.get("image")), bb.lade_bekannte(), betrieb_json(a.seite), webspace(a.seite, haupt))
    text = bb.als_markdown(b)
    print(text)
    if a.ausgabe:
        a.ausgabe.mkdir(parents=True, exist_ok=True)
        (a.ausgabe / "bericht.md").write_text(text, encoding="utf-8")
        (a.ausgabe / f"betrieb-{b.tag.isoformat()}.md").write_text(text, encoding="utf-8")
        (a.ausgabe / "verlauf.csv").write_text(bb.fortschreiben(verlauf, b), encoding="utf-8")
        (a.ausgabe / "ampel.txt").write_text(b.ampel + "\n", encoding="utf-8")
    return 1 if b.ampel == "rot" else 0


if __name__ == "__main__":
    sys.exit(main())
