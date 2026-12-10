"""Dateien fuer die Mitmach-Seite auf dem Webspace (E-47): PHP und JS aus loipen/generator/mithilfe, dazu
einstellungen.php (nur ein PBKDF2-Wert des Passworts, nie das Passwort), offen.php (offene Pflichtfelder je Gebiet,
meistbesuchte zuerst) und ziele.php (alle Loipen und Gebiete fuer den Entwicklermodus auf der Loipenseite).

Nur auf der Testseite: Mit LOIPEN_OEFFENTLICH=true oder ohne LOIPEN_MITHILFE_PASSWORT entsteht kein mithilfe/-Ordner
(auf der oeffentlichen Seite gibt es die Seite nie). Auf der lokalen Vorschau am NAS laeuft kein PHP.
"""

import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen.generator import zaehler
from loipen.mithilfe import lade_konfig, offene_gebiete, ziele
from loipen.models import Loipe

log = logging.getLogger(__name__)

PHP = Path(__file__).parent / "mithilfe"
MIN_LAENGE = 12


def passwort_ok(passwort: str | None) -> bool:
    if not passwort:
        return False
    if len(passwort) < MIN_LAENGE:
        log.warning("LOIPEN_MITHILFE_PASSWORT ist kuerzer als %d Zeichen, die Mitmach-Seite bleibt aus", MIN_LAENGE)
        return False
    return True


def dateien(session: Session, regionen: dict, passwort: str | None, oeffentlich: bool, seite: str = "",
            datenordner: str = "", config_dir: Path | None = None, jetzt: datetime | None = None) -> dict[str, bytes]:
    """Relativer Pfad unter site/ -> Inhalt. Leer auf der oeffentlichen Seite und ohne gueltiges Passwort."""
    if oeffentlich or not passwort_ok(passwort):
        return {}
    schluessel = _schluessel(session)
    konfig = lade_konfig(config_dir) if config_dir else {}
    karten = offene_gebiete(regionen, schluessel, konfig.get("zuerst"))
    out = {"mithilfe/" + d.relative_to(PHP).as_posix(): d.read_bytes() for d in sorted(PHP.rglob("*")) if d.is_file()}
    out["mithilfe/einstellungen.php"] = zaehler.php_json(
        zaehler.einstellungen(passwort, "mithilfe:" + seite, False, datenordner)).encode()
    out["mithilfe/offen.php"] = zaehler.php_json(
        {"stand": jetzt.isoformat(timespec="minutes") if jetzt else None, "gebiete": karten}).encode()
    out["mithilfe/ziele.php"] = zaehler.php_json(ziele(regionen, schluessel)).encode()
    return out


def _schluessel(session: Session) -> dict[int, tuple[str, str]]:
    return {l.id: (l.quelle.key, str(l.source_key)) for l in session.scalars(select(Loipe).where(Loipe.active))}
