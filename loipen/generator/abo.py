"""Dateien fuer den Abo-Teil auf dem Webspace (E-18): die PHP-Skripte aus loipen/generator/abo,
dazu einstellungen.php (ohne Geheimnisse, nur der SHA-256 des Abgleich-Schluessels) und ziele.php
(welche Loipen und Gebiete man abonnieren oder melden kann).

Ohne fertige Abo-Konfiguration (seite_url, Schluessel, Absender) entsteht kein abo/-Ordner und
die Seite zeigt keine Formulare. So bleibt die lokale Vorschau auf dem NAS (B12) unveraendert.
"""

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen.generator.daten import sichtbar
from loipen.konfig import CONFIG_DIR, ausgeblendet, lade_yaml
from loipen.mailabo import AboKonfig
from loipen.models import Gebiet, Loipe

log = logging.getLogger(__name__)

PHP = Path(__file__).parent / "abo"
# E-46: Skripte der Langlaeufer-Meldungen, nur wenn Meldungen eingeschaltet sind (M9 AK 1)
MELDE_SKRIPTE = {"_meldungen.php", "meldung.php", "meldungen.php", "beanstanden.php", "moderation.php"}
# E-49, E-50: Betreiber-Bereich mit Meldungen, Besucherzahlen und Push (M11-M13), nur mit Passwort. angabe.php (M14)
# gehoert dazu, weil jede Angabe dort bestaetigt werden muss
PRUEF_SKRIPTE = {"angabe.php", "_pruefen.php", "_push.php", "pruefen.php", "pruefen.js", "pruefen.css"}
PASSWORT_MIN = 12


@dataclass
class MeldungenKonfig:
    """Langlaeufer-Meldungen (E-46). ntfy_url ist Stefans Betriebsthema fuer den Sofort-Push mit Loeschlink (M5),
    passwort oeffnet die Uebersicht abo/pruefen.php (M11); leer = keine Uebersicht."""

    aktiv: bool = False
    vorab: bool = False
    stunden: int = 168
    ntfy_url: str | None = None
    ntfy_token: str | None = None
    passwort: str | None = None

    @classmethod
    def aus_settings(cls, s) -> "MeldungenKonfig":
        aktiv = bool(s.meldungen_aktiv) and (not s.oeffentlich or bool(s.meldungen_oeffentlich))
        return cls(aktiv=aktiv, vorab=bool(s.meldungen_vorab_freigabe), stunden=int(s.meldungen_stunden or 168),
                   ntfy_url=s.ntfy_url, ntfy_token=None, passwort=s.meldungen_passwort or s.zaehler_passwort)

    @property
    def uebersicht(self) -> bool:
        if not (self.aktiv and self.passwort):
            return False
        if len(self.passwort) < PASSWORT_MIN:
            log.warning("LOIPEN_MELDUNGEN_PASSWORT ist kuerzer als %d Zeichen, die Meldungs-Uebersicht bleibt aus", PASSWORT_MIN)
            return False
        return True


def php_str(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def php_array(d: dict[str, str]) -> str:
    zeilen = ",\n".join(f"  {php_str(k)} => {php_str(v)}" for k, v in d.items())
    return "<?php\n// Erzeugt vom NAS bei jedem Lauf. Nicht von Hand aendern.\nreturn [\n" + zeilen + "\n];\n"


def ziele(session: Session, config_dir: Path = CONFIG_DIR) -> dict[str, str]:
    """Was man abonnieren und melden kann. Ausgeblendete Gebiete und Loipen sowie abgelehnte Quellen
    fehlen (B30), damit keine Mail ueber sie verschickt wird. Abo-Mails gehen nach aussen, deshalb fehlen auch die
    nur_test-Gebiete und Loipen aus nur_test-Quellen, in der Testversion ebenso (B30 AK 5)."""
    gebiete_aus, loipen_aus = ausgeblendet(lade_yaml(config_dir / "gebiete.yaml"))
    z: dict[str, str] = {}
    for g in session.scalars(select(Gebiet).order_by(Gebiet.slug)):
        if g.slug not in gebiete_aus:
            z[f"g:{g.slug}"] = f"Alle Loipen im Gebiet {g.name}"
    for l in session.scalars(select(Loipe).where(Loipe.active).order_by(Loipe.id)):
        if (l.gebiet.slug in gebiete_aus or (l.gebiet.slug, l.name) in loipen_aus
                or not sichtbar(l.quelle, oeffentlich=True)):
            continue
        z[f"l:{l.id}"] = f"{l.name} ({l.gebiet.name})"
    return z


def meldeziele(session: Session, ziel_namen: dict[str, str]) -> dict[str, str]:
    """Ziel -> Gebiet fuer die Meldungen (M2 AK 1): eine Loipe gehoert zu ihrem Gebiet."""
    gebiet_von = {f"l:{lid}": slug for lid, slug in session.execute(select(Loipe.id, Gebiet.slug).join(Gebiet))}
    return {z: (z[2:] if z.startswith("g:") else gebiet_von[z]) for z in ziel_namen if z.startswith("g:") or z in gebiet_von}


def dateien(session: Session, cfg: AboKonfig, meldungen_an: str | None = None,
            datenschutz: str = "datenschutz.html", datenordner: str = "",
            meldungen: MeldungenKonfig | None = None) -> dict[str, bytes]:
    """Relativer Pfad unter site/ -> Inhalt. Leer, wenn das Abo nicht eingerichtet ist."""
    if not cfg.aktiv:
        return {}
    meldungen = meldungen or MeldungenKonfig()
    uebersicht = meldungen.uebersicht
    out: dict[str, bytes] = {}
    for datei in sorted(PHP.rglob("*")):
        if datei.is_file() and (meldungen.aktiv or datei.name not in MELDE_SKRIPTE) and (
                uebersicht or datei.name not in PRUEF_SKRIPTE):
            out["abo/" + datei.relative_to(PHP).as_posix()] = datei.read_bytes()
    einstellungen = {
        "seitenname": cfg.seitenname,
        "seite_url": cfg.basis,
        "absender": cfg.absender or "",
        "schluessel_sha256": hashlib.sha256((cfg.schluessel or "").encode()).hexdigest(),
        "datenschutz": datenschutz,
        "meldungen_an": meldungen_an or "",
        "datenordner": datenordner,
        "meldungen_aktiv": "1" if meldungen.aktiv else "0",
        "meldungen_vorab": "1" if meldungen.vorab else "0",
        "meldungen_stunden": str(meldungen.stunden),
        "meldungen_ntfy": (meldungen.ntfy_url or "") if meldungen.aktiv else "",
        "meldungen_ntfy_token": (meldungen.ntfy_token or "") if meldungen.aktiv else "",
    }
    if uebersicht:
        from loipen.generator import zaehler  # dort steht das Verfahren (PBKDF2); zaehler importiert dieses Modul

        p = zaehler.einstellungen(meldungen.passwort, "meldungen:" + cfg.basis, False)
        einstellungen |= {f"pruefen_{k}": str(p[f"passwort_{k}"]) for k in ("pbkdf2", "salz", "runden")}
    z = ziele(session)
    out["abo/einstellungen.php"] = php_array(einstellungen).encode()
    out["abo/ziele.php"] = php_array(z).encode()
    if meldungen.aktiv:
        out["abo/meldeziele.php"] = php_array(meldeziele(session, z)).encode()
    return out
