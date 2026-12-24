"""Pruefer-Plan Schritt 7: kurzer, geschwaerzter Betriebszustand ``betrieb.json`` auf der Seite.

Der Betriebspruefer (GitHub Action, ohne NAS-Zugang) liest damit Laufdauer und Upload-Ergebnis des
Workers. Bewusst nur Zahlen und Zeiten: keine Pfade, keine Hosts, keine Fehlertexte (die koennen Adressen
oder Zugangsnamen enthalten). Fehlertexte je Quelle stehen schon in ``daten.json``.
"""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)

DATEI = "betrieb.json"
MAX_FEHLER = 20
_BEZEICHNER = re.compile(r"^[A-Za-z0-9_.]{1,80}$")


def klasse_von(ex: BaseException | None) -> str | None:
    """Nur der Typname einer Ausnahme (z. B. ``error_perm``), nie ihr Text."""
    name = type(ex).__name__ if ex is not None else None
    return name if name and _BEZEICHNER.match(name) else None


def code_von(ex: BaseException | None) -> int | None:
    """HTTP-/FTP-Statuscode, wenn die Ausnahme einen traegt (Zahl, nie Text)."""
    if ex is None:
        return None
    for obj in (ex, getattr(ex, "response", None)):
        for attr in ("status_code", "status", "code"):
            wert = getattr(obj, attr, None)
            if isinstance(wert, int) and not isinstance(wert, bool) and 100 <= wert <= 999:
                return wert
    m = re.match(r"^(\d{3})\b", str(ex)) if type(ex).__name__ == "error_perm" else None  # ftplib: "530 Login..."
    return int(m.group(1)) if m else None


def _stelle(tb) -> str | None:
    """Modul:Zeile des innersten Frames im eigenen Code, ohne Verzeichnisse ausserhalb von loipen/."""
    stelle = None
    while tb is not None:
        pfad = tb.tb_frame.f_code.co_filename.replace("\\", "/")
        if "/loipen/" in pfad:
            stelle = f"loipen/{pfad.rsplit('/loipen/', 1)[1]}:{tb.tb_lineno}"
        tb = tb.tb_next
    return stelle


class FehlerSammler(logging.Handler):
    """Sammelt WARNING/ERROR eines Laufs als feste Felder: Logger, Ausnahmeklasse, Statuscode, Codestelle, Anzahl.
    Nie der Meldungstext, denn betrieb.json ist oeffentlich."""

    def __init__(self):
        super().__init__(logging.WARNING)
        self.eintraege: dict[tuple, dict] = {}
        self.phasen: dict[str, int] = {}
        self._t = time.monotonic()

    def phase(self, name: str) -> None:
        """Haelt fest, wie lange die Phase seit dem letzten Aufruf dauerte."""
        jetzt = time.monotonic()
        self.phasen[name] = round(jetzt - self._t)
        self._t = jetzt

    def emit(self, record):
        try:
            ex = record.exc_info[1] if record.exc_info else None
            logger = record.name if _BEZEICHNER.match(record.name or "") else None
            stelle = _stelle(record.exc_info[2]) if record.exc_info else None
            pfad = (record.pathname or "").replace("\\", "/")
            if not stelle and "/loipen/" in pfad:
                stelle = f"loipen/{pfad.rsplit('/loipen/', 1)[1]}:{record.lineno}"
            schluessel = (record.levelname, logger, klasse_von(ex), code_von(ex), stelle)
            e = self.eintraege.get(schluessel)
            if e:
                e["anzahl"] += 1
            elif len(self.eintraege) < MAX_FEHLER:
                self.eintraege[schluessel] = {
                    "zeit": datetime.now(timezone.utc).isoformat(timespec="seconds"), "stufe": record.levelname,
                    "logger": logger, "klasse": schluessel[2], "code": schluessel[3], "stelle": stelle, "anzahl": 1}
        except Exception:  # pragma: no cover - logging darf nie stoeren
            pass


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
        "klasse": roh["klasse"] if isinstance(roh.get("klasse"), str) and _BEZEICHNER.match(roh["klasse"]) else None,
        "code": roh["code"] if isinstance(roh.get("code"), int) and not isinstance(roh.get("code"), bool) else None,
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
             version: str | None = None, log_dir=None, sammler: FehlerSammler | None = None,
             meldewege: dict | None = None, abo_vorher: dict | None = None) -> None:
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
            "phasen_s": dict(sammler.phasen) if sammler else {},
            "fehler": list(sammler.eintraege.values()) if sammler else [],
            "meldewege": meldewege,  # B38: nur Wahrheitswerte je Weg
            "abo_vorher": abo_vorher,  # Abgleich und Versand des vorigen Laufs
        }
        Path(site_dir).mkdir(parents=True, exist_ok=True)
        (Path(site_dir) / DATEI).write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    except Exception:
        log.exception("betrieb.json nicht geschrieben")
