"""Kann das NAS ueberhaupt melden? (B38)

Waechter, Fehler-Mails und Abo brauchen Werte in der .env, die von aussen niemand sieht. Darum:

- Testmeldung: Nach dem Einrichten oder Aendern der Werte schickt der Worker beim Start einmal eine Nachricht
  je Weg (Push an LOIPEN_NTFY_URL, Mail wie der Quellen-Waechter). Kommt sie nicht an, stimmt etwas nicht.
  Ein fehlgeschlagener Versand wird beim naechsten Start wiederholt, ein gelungener nicht.
- kanaele(): nur Ja/Nein je Weg fuer das oeffentliche betrieb.json, nie Adressen oder Zugaenge.
"""

import hashlib
import json
import logging
from collections.abc import Callable
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

from loipen.benachrichtigung import PushKonfig
from loipen.mailabo import AboKonfig

log = logging.getLogger("loipen.meldewege")

TEST_DATEI = "testmeldung.json"
ABO_DATEI = "abo-status.json"
TITEL = "Loipenblick: Test, Meldungen kommen an"
TEXT = ("Das ist eine einmalige Testmeldung vom NAS. So kommen ab jetzt Störungen an: eine Quelle liefert nicht "
        "mehr, der Upload scheitert oder der Worker stürzt ab. Nichts zu tun.")


def _empfaenger(s) -> str | None:
    return getattr(s, "waechter_mail", None) or getattr(s, "impressum_email", None)


def _lies(datei: Path) -> dict:
    try:
        d = json.loads(datei.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _kennung(*werte) -> str:
    """Erkennt geaenderte Werte. Langsam gerechnet, weil ein Passwort dabei ist."""
    roh = "\x1f".join(str(w or "") for w in werte).encode()
    return hashlib.pbkdf2_hmac("sha256", roh, b"loipenblick-testmeldung", 100_000).hex()[:32]


def testmeldung(s, push: Callable[[str, str], None] | None,
                mail: Callable[[EmailMessage], None] | None) -> dict[str, bool]:
    """Schickt je eingerichtetem Weg eine Testmeldung, wenn es fuer diese Werte noch keine gelungene gab.
    Gibt die versuchten Wege mit Erfolg zurueck."""
    datei = Path(s.backup_dir) / TEST_DATEI
    stand, versucht = _lies(datei), {}
    wege: dict[str, tuple[str, Callable[[], None]]] = {}
    if push and s.ntfy_url:
        wege["push"] = (_kennung(s.ntfy_url), lambda: push(TITEL, TEXT))
    an = _empfaenger(s)
    if mail and an and s.smtp_host:
        absender = s.abo_absender or an
        msg = EmailMessage()
        msg["Subject"], msg["To"], msg["Date"] = TITEL, an, formatdate(localtime=False)
        msg["From"] = formataddr(("Loipenblick Wächter", absender))
        msg["Message-ID"] = make_msgid(domain=absender.rpartition("@")[2] or "localhost")
        msg["Auto-Submitted"] = "auto-generated"
        msg.set_content(TEXT + "\n")
        werte = (s.smtp_host, s.smtp_port, s.smtp_benutzer, s.smtp_passwort, s.smtp_starttls, an, absender)
        wege["mail"] = (_kennung(*werte), lambda: mail(msg))
    for name, (kennung, sende) in wege.items():
        alt = stand.get(name) or {}
        if alt.get("kennung") == kennung and alt.get("ok"):
            continue
        try:
            sende()
            ok = True
            log.info("Testmeldung per %s gesendet", name)
        except Exception as e:
            ok = False
            log.warning("Testmeldung per %s fehlgeschlagen: %s", name, e)
        stand[name] = {"kennung": kennung, "ok": ok}
        versucht[name] = ok
    if versucht:
        try:
            datei.parent.mkdir(parents=True, exist_ok=True)
            datei.write_text(json.dumps(stand), encoding="utf-8")
        except OSError:
            log.exception("Stand der Testmeldung nicht gespeichert")
    return versucht


def kanaele(s) -> dict:
    """Nur Wahrheitswerte: betrieb.json ist oeffentlich. test_* fehlt, solange nie getestet wurde."""
    stand = _lies(Path(s.backup_dir) / TEST_DATEI)
    d = {"push": bool(s.ntfy_url), "mail": bool(s.smtp_host and _empfaenger(s)), "heartbeat": bool(s.heartbeat_url),
         "abo": AboKonfig.aus_settings(s).aktiv, "push_besucher": PushKonfig.aus_settings(s).aktiv}
    for name in ("push", "mail"):
        if d[name] and isinstance(stand.get(name), dict):
            d[f"test_{name}"] = bool(stand[name].get("ok"))
    return d


def merke_abo(backup_dir, ok: bool) -> None:
    """Ergebnis des Abo-Abgleichs samt Versand, fuer betrieb.json des naechsten Laufs."""
    try:
        Path(backup_dir).mkdir(parents=True, exist_ok=True)
        (Path(backup_dir) / ABO_DATEI).write_text(
            json.dumps({"ok": ok, "zeit": datetime.now(timezone.utc).isoformat(timespec="seconds")}), encoding="utf-8")
    except OSError:
        log.exception("Stand des Abos nicht gespeichert")


def abo_vorher(backup_dir) -> dict | None:
    d = _lies(Path(backup_dir) / ABO_DATEI)
    return {"ok": bool(d.get("ok")), "zeit": str(d.get("zeit"))[:25]} if "ok" in d else None
