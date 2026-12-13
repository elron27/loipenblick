"""Monatlicher Rechte-Bericht fuer den Rechte-Pruefer (Prueferplan 13.12.2026, Schritt 6).

Vergleicht config/sources.yaml (nutzung.erlaubnis, beleg, robots) mit dem, was die Live-Seite wirklich zeigt (daten.json
-> quellen, und Quellennamen an den Loipen). Regeln (AGENT.md 8, Stefan 10.12.2026):
- abgelehnt: nie sichtbar (B30)
- nur_test: nie auf der oeffentlichen Seite (B27/E-24)
- liegt_vor: braucht einen Beleg unter docs/erlaubnisse/ (B31)
- ausstehend oder ohne Angabe: sichtbar mit Quellenhinweis erlaubt (Stefan 10.12.2026), aber offen in der Liste,
  damit die Erlaubnismail nicht vergessen wird
- robots.txt: aktueller Abruf darf die Basisadresse der Quelle nicht sperren (sonst Abruf einstellen, CLAUDE.md 20)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from urllib.robotparser import RobotFileParser


@dataclass
class Rechte:
    rot: list[str] = field(default_factory=list)
    gelb: list[str] = field(default_factory=list)
    offen: list[str] = field(default_factory=list)  # sichtbar ohne Zustimmung


def pruefe(quellen_yaml: list[dict], haupt: dict, loipen_quellnamen: set[str], wurzel: Path,
           robots: dict[str, str | None] | None = None, ua: str = "LoipenBot") -> Rechte:
    """`robots`: {basis_url: Inhalt von robots.txt oder None (nicht abrufbar)}."""
    r = Rechte()
    live_keys = {q.get("key") for q in haupt.get("quellen", []) if isinstance(q, dict)}
    for q in quellen_yaml:
        key, name = q["key"], q.get("name", "")
        n = q.get("nutzung") or {}
        e = n.get("erlaubnis")
        sichtbar = key in live_keys or name in loipen_quellnamen
        if e == "abgelehnt" and sichtbar:
            r.rot.append(f"{key}: abgelehnt, aber auf der Live-Seite sichtbar")
        elif e == "nur_test" and sichtbar and not haupt.get("testversion"):
            r.rot.append(f"{key}: nur_test, aber auf der öffentlichen Seite sichtbar")
        elif e == "liegt_vor":
            beleg = n.get("beleg")
            if not beleg or not (wurzel / beleg).exists():
                r.rot.append(f"{key}: liegt_vor ohne Beleg-Datei ({beleg or 'kein Eintrag'})")
        elif e in (None, "ausstehend") and sichtbar:
            r.offen.append(f"{key} ({name}): {e or 'keine Angabe'}" + (f"; Bedingung: {n['bedingung']}" if n.get("bedingung") else ""))
        if e != "abgelehnt" and q.get("enabled", True) and robots is not None:
            basis = q.get("base_url")
            inhalt = robots.get(basis) if basis else None
            if basis and inhalt is not None:
                rp = RobotFileParser()
                rp.parse(inhalt.splitlines())
                if not rp.can_fetch(ua, basis.rstrip("/") + "/"):
                    r.gelb.append(f"{key}: robots.txt von {basis} sperrt den Abruf jetzt (in sources.yaml: {n.get('robots')})")
    return r


def als_markdown(r: Rechte, monat: str, stand: str) -> str:
    ampel = "Rot" if r.rot else ("Gelb" if r.gelb else "Grün")
    z = [f"# Rechte-Prüfung {monat}: {ampel}", "", f"Live-Seite Stand {stand}. Regeln: AGENT.md Abschnitt 8, Stefan 10.12.2026.", ""]
    for titel, liste in (("Rot (sofort beheben)", r.rot), ("Gelb (prüfen)", r.gelb),
                         ("Sichtbar ohne Zustimmung (erlaubt seit 10.12., Mail nicht vergessen)", r.offen)):
        z += [f"**{titel}:** {len(liste)}"] + [f"- {x}" for x in liste] + [""]
    return "\n".join(z)
