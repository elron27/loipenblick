"""Ausfall-Wache ausserhalb des NAS (B37): merkt, wenn die Seite oder eine wichtige Quelle stehen bleibt.

Der Quellen-Waechter (B26) laeuft auf dem NAS und kann nichts melden, wenn das NAS selbst steht oder seine
Mail- und Push-Werte fehlen. Die Wache laeuft als GitHub-Workflow, liest nur daten.json der Live-Seite und
haelt ein Issue mit dem Label `ausfall` offen, solange etwas steht. Die Erwaehnung darin schickt GitHub als
Mail bzw. App-Nachricht an den Betreiber; gemeldet wird nur, wenn sich etwas aendert.

Hier nur die Regeln, Netz und GitHub in scripts/ausfallwache.py.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

MAX_ALTER_H = 3  # wie der Betriebsbericht: der Lauf kommt stuendlich
WICHTIG_AB = 30  # so viele Loipen macht eine Quelle wichtig
ABRUF_MAX_H = 30  # laengster Abstand zwischen zwei Zeitplan-Abrufen ist rund 14 h
BEFUNDE = {"fehler": "Abruf schlägt fehl", "leer": "liefert 0 Loipen", "einbruch": "liefert deutlich weniger Loipen"}
MARKE = re.compile(r"<!-- ausfall-wache: ([^>]*) -->")


@dataclass(frozen=True)
class Problem:
    schluessel: str  # "seite" oder "quelle:<key>"
    text: str


def _zeit(wert: str | None) -> datetime | None:
    try:
        t = datetime.fromisoformat(wert) if wert else None
    except (TypeError, ValueError):
        return None
    return t if t and t.tzinfo else None


def _wann(t: datetime, jetzt: datetime) -> str:
    return t.astimezone(jetzt.tzinfo).strftime("%d.%m. %H:%M Uhr")


def _bekannt(quelle: dict, bekannte: list[dict], tag: date) -> bool:
    for e in bekannte:
        bis = e.get("bis")
        bis = bis if isinstance(bis, date) else (date.fromisoformat(str(bis)) if bis else None)
        if (e.get("quelle") == quelle.get("key") and str(e.get("muster", "")) in str(quelle.get("fehler") or "")
                and (bis is None or tag <= bis)):
            return True
    return False


def pruefe(daten: dict | None, jetzt: datetime, bekannte: list[dict] | None = None) -> tuple[list[Problem], bool]:
    """(Probleme, Quellen beurteilbar). daten None = die Seite war nicht erreichbar. Steht die Seite, sagen
    die Quellenangaben nichts mehr aus."""
    if daten is None:
        return [Problem("seite", "Die Seite ist nicht erreichbar (daten.json ließ sich nicht laden).")], False
    erzeugt = _zeit(daten.get("erzeugt"))
    if erzeugt is None:
        return [Problem("seite", "Die Seite nennt keine Erzeugungszeit.")], False
    if jetzt - erzeugt > timedelta(hours=MAX_ALTER_H):
        return [Problem("seite", f"Die Seite steht seit {_wann(erzeugt, jetzt)}: Das NAS lädt nichts Neues hoch.")], False
    probleme = []
    for q in daten.get("quellen") or []:
        if not isinstance(q, dict) or not q.get("key") or _bekannt(q, bekannte or [], jetzt.date()):
            continue
        if max(q.get("anzahl") or 0, q.get("ueblich") or 0) < WICHTIG_AB:
            continue
        name = str(q.get("name") or q["key"])
        lauf, seit = _zeit(q.get("letzter_lauf")), _zeit(q.get("alarm_seit"))
        if q.get("alarm") in BEFUNDE:
            satz = f"{name}: {BEFUNDE[q['alarm']]}" + (f" seit {_wann(seit, jetzt)}." if seit else ".")
        elif lauf and jetzt - lauf > timedelta(hours=ABRUF_MAX_H):
            satz = f"{name}: wird seit {_wann(lauf, jetzt)} nicht mehr abgerufen."
        else:
            continue
        probleme.append(Problem(f"quelle:{q['key']}", satz))
    return probleme, True


def offene(text: str | None) -> set[str]:
    """Die im Issue gemerkten Probleme."""
    m = MARKE.search(text or "")
    return {s for s in m.group(1).strip().split(",") if s} if m else set()


def vergleiche(probleme: list[Problem], vorher: set[str], quellen_beurteilbar: bool):
    """(neu, behoben, offen). Ohne beurteilbare Quellen bleiben deren Probleme gemerkt, statt als behoben zu gelten."""
    offen = {p.schluessel for p in probleme}
    if not quellen_beurteilbar:
        offen |= {s for s in vorher if s.startswith("quelle:")}
    neu = [p for p in probleme if p.schluessel not in vorher]
    return neu, vorher - offen, offen


def marke(offen: set[str]) -> str:
    return f"<!-- ausfall-wache: {','.join(sorted(offen))} -->"


def _ohne_erwaehnung(text: str) -> str:
    return text.replace("@", "@\u200b")


def _hilfe(probleme: list[Problem]) -> list[str]:
    z = []
    if any(p.schluessel == "seite" for p in probleme):
        z += ["", "**Was du tun kannst:** Ist das NAS an? Läuft im Container Manager der Worker von Loipenblick? "
                  "Sonst `logs/worker.log` ansehen oder im Projekt Claude fragen."]
    if any(p.schluessel.startswith("quelle:") for p in probleme):
        z += ["", "Bei Quellen: im Projekt Claude bitten, die Quelle zu prüfen. Kommt sie von selbst zurück, "
                  "steht das hier."]
    return z


def text_neu(an: str, probleme: list[Problem]) -> str:
    z = [f"@{an} bei Loipenblick steht etwas:", ""] + [f"- {_ohne_erwaehnung(p.text)}" for p in probleme]
    z += _hilfe(probleme) + ["", "Bitte offen lassen: Das Issue schließt sich selbst, wenn alles wieder läuft."]
    return "\n".join(z + ["", marke({p.schluessel for p in probleme})])


def text_aenderung(an: str, neu: list[Problem], behoben: set[str], offen: set[str]) -> str:
    z = [f"@{an} neu dazugekommen:", ""] + [f"- {_ohne_erwaehnung(p.text)}" for p in neu] if neu else []
    if behoben:
        z += ([""] if z else []) + ["Wieder in Ordnung: " + ", ".join(_name(s) for s in sorted(behoben)) + "."]
    return "\n".join(z + _hilfe(neu))


def text_entwarnung(an: str, behoben: set[str]) -> str:
    return f"@{an} alles wieder in Ordnung: " + ", ".join(_name(s) for s in sorted(behoben)) + "."


def _name(schluessel: str) -> str:
    return "Seite" if schluessel == "seite" else _ohne_erwaehnung(schluessel.removeprefix("quelle:"))
