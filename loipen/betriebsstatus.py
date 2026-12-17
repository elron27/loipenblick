"""Pruefer-Plan Schritt 7: kurzer, geschwaerzter Betriebszustand ``betrieb.json`` auf der Seite.

Der Betriebspruefer (GitHub Action, ohne NAS-Zugang) liest damit Laufdauer und Upload-Ergebnis des
Workers. Bewusst nur Zahlen und Zeiten: keine Pfade, keine Hosts, keine Fehlertexte (die koennen Adressen
oder Zugangsnamen enthalten). Fehlertexte je Quelle stehen schon in ``daten.json``.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)

DATEI = "betrieb.json"


def _upload(status_datei: Path) -> dict | None:
    try:
        roh = json.loads(status_datei.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(roh, dict):
        return None
    zeit = roh.get("zeit")
    return {
        "ok": bool(roh.get("ok")),
        "zeit": datetime.fromtimestamp(zeit, timezone.utc).isoformat(timespec="seconds") if zeit else None,
        "dauer_s": round(roh["dauer_s"]) if isinstance(roh.get("dauer_s"), (int, float)) else None,
    }


def _hart_beendet(log_dir: Path | None) -> list[str]:
    """Zeiten (UTC) der letzten harten Abbrueche, aus neustarts.json des Betriebslogs. Nur Zeiten."""
    if not log_dir:
        return []
    try:
        roh = json.loads((Path(log_dir) / "neustarts.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [z for z in roh if isinstance(z, str) and len(z) <= 40][-10:] if isinstance(roh, list) else []


def schreibe(site_dir, backup_dir, beginn: datetime, ende: datetime, quellen_fehler: int,
             version: str | None = None, log_dir=None) -> None:
    """Schreibt betrieb.json in den Seitenordner. ``upload`` ist der Upload des vorigen Laufs, weil dieser
    Lauf erst nach dem Schreiben hochlaedt. Ein Fehler hier darf den Lauf nie stoppen."""
    try:
        daten = {
            "lauf_beginn": beginn.astimezone(timezone.utc).isoformat(timespec="seconds"),
            "lauf_dauer_s": round((ende - beginn).total_seconds()),
            "quellen_mit_fehler": quellen_fehler,
            "upload_vorher": _upload(Path(backup_dir) / "upload-status.json"),
            "version": (version or "")[:7] or None,
            "hart_beendet": _hart_beendet(log_dir or Path(backup_dir) / "logs"),
        }
        Path(site_dir).mkdir(parents=True, exist_ok=True)
        (Path(site_dir) / DATEI).write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    except Exception:
        log.exception("betrieb.json nicht geschrieben")
