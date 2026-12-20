"""Unabhaengige Stichprobe fuer den Datenpruefer (Prueferplan 13.12.2026, Schritt 2).

Der Datenpruefer prueft die Seite so, wie ein Besucher sie sieht: Er liest nur die erzeugte Seite (daten.json und
daten/*.json, live von loipen-blick.de oder aus einem Ordner) und die Quellseiten, nie die Datenbank oder die Arbeit
eines Region-Threads. Dieses Modul waehlt die Stichprobe und macht die Pruefungen, die ohne Quellseite gehen. Den
Abgleich mit der Quellseite macht der Agent (.claude/agents/datenpruefer.md) und traegt ihn in den Bericht ein.

Auswahl (fester Zufall je Datum, damit ein Lauf wiederholbar ist):
- Haelfte "offen" oder "eingeschraenkt": eine falsche Offen-Meldung ist der teuerste Fehler (Muensingen 11.12.2026).
- ein Viertel aus Quellen im Altbestand ohne Offen-Beleg (tests/offen_beleg_altbestand.txt, AGENT.md Abschnitt 9).
- Rest aus allen Loipen, hoechstens drei Loipen je Quelle.

Automatische Befunde je Loipe (ohne Netz):
- offen ohne eigenen Stand der Quelle, ohne gespurte km und ohne Schneehoehe (Beleg fehlt, AGENT.md 9)
- offen, aber Stand der Quelle aelter als 7 Tage
- offen, Station misst 0 cm Schnee
- eine Zweitquelle (auch_bei) meldet einen anderen Zustand
- Pflichtfeld-Beleg (keine_angabe) ohne Link oder Datum
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

OFFEN = {"offen", "eingeschraenkt"}
JE_QUELLE = 3
ALTER_TAGE = 7


@dataclass
class Probe:
    region: str
    gebiet: str
    name: str
    status: str
    quelle: str
    quelle_url: str | None
    quelle_stand: str | None
    gespurt_km: float | None
    schnee_cm: float | None
    auch_bei: list[dict]
    grund: str
    befunde: list[str] = field(default_factory=list)


def _lies(basis: str, pfad: str, ua: str) -> dict:
    if basis.startswith("http"):
        req = Request(basis.rstrip("/") + "/" + pfad, headers={"User-Agent": ua})
        with urlopen(req, timeout=60) as r:  # noqa: S310 (feste https-Adresse der eigenen Seite)
            return json.loads(r.read().decode("utf-8"))
    return json.loads((Path(basis) / pfad).read_text(encoding="utf-8"))


def lade(basis: str, ua: str = "LoipenblickPruefer/1.0") -> tuple[dict, list[tuple[dict, dict, dict]]]:
    """Gibt daten.json und alle Loipen als (region, gebiet, loipe) zurueck."""
    haupt = _lies(basis, "daten.json", ua)
    loipen = []
    for r in haupt.get("regionen", []):
        teil = _lies(basis, r["datei"], ua)
        for g in teil.get("gebiete", []):
            for l in g.get("loipen", []):
                loipen.append((r, g, l))
    return haupt, loipen


def _zeit(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


UNPLAUSIBEL_JE_PROBE = 3


def befunde(l: dict, g: dict, jetzt: datetime) -> list[str]:
    out = []
    status = l.get("status") or "unbekannt"
    schnee = (g.get("schnee") or {}).get("schneehoehe_cm")
    if status in OFFEN:
        stand = _zeit(l.get("quelle_stand"))
        if not stand and not l.get("gespurt_km") and not l.get("schneehoehe_berg_cm"):
            out.append("offen ohne Beleg (kein Stand der Quelle, keine gespurten km, keine Schneehoehe)")
        if stand and jetzt - stand.replace(tzinfo=None) > timedelta(days=ALTER_TAGE):
            out.append(f"offen, Stand der Quelle aelter als {ALTER_TAGE} Tage ({l['quelle_stand'][:10]})")
        if schnee == 0 and not l.get("sonder"):
            out.append("offen, Station misst 0 cm Schnee")
    if l.get("unplausibel"):  # D19: die Regel hat eine Offen-Meldung geschlossen; Fehlalarm? (19.12.2026)
        out.append(f"von der Plausibilitaetsregel fraglich oder geschlossen, Quelle meldet {l.get('status_laut_quelle')}: "
                   + "; ".join(l["unplausibel"]))
    for z in l.get("auch_bei") or []:
        zs = z.get("status")
        if zs and status in {"offen", "eingeschraenkt", "geschlossen"} and zs in {"offen", "geschlossen"} \
                and (zs == "offen") != (status in OFFEN):
            out.append(f"Zweitquelle {z.get('quelle')} meldet {zs}")
    for feld, wert in (l.get("keine_angabe") or {}).items():
        if isinstance(wert, dict) and not (wert.get("url") and wert.get("geprueft_am")):
            out.append(f"Beleg fuer fehlende Angabe '{feld}' ohne Link oder Datum")
    return out


def waehle(loipen: list[tuple[dict, dict, dict]], altbestand: set[str], quellname_zu_key: dict[str, str],
           anzahl: int = 20, tag: date | None = None) -> list[Probe]:
    """Waehlt die Stichprobe, fester Zufall je Tag."""
    rnd = random.Random((tag or date.today()).isoformat())
    je_quelle: dict[str, int] = {}
    gewaehlt: list[tuple[dict, dict, dict, str]] = []
    gesehen: set[int] = set()

    def nimm(kandidaten, n, grund):
        kandidaten = [k for k in kandidaten if id(k[2]) not in gesehen]
        rnd.shuffle(kandidaten)
        for r, g, l in kandidaten:
            if n <= 0:
                break
            q = (l.get("quelle") or {}).get("name", "")
            if je_quelle.get(q, 0) >= JE_QUELLE:
                continue
            je_quelle[q] = je_quelle.get(q, 0) + 1
            gesehen.add(id(l))
            gewaehlt.append((r, g, l, grund))
            n -= 1

    offen = [t for t in loipen if (t[2].get("status") or "") in OFFEN]
    alt = [t for t in loipen if quellname_zu_key.get((t[2].get("quelle") or {}).get("name", "")) in altbestand]
    # 19.12.2026 (Fehlalarm Sulztal Loipe Gries): jede Stichprobe prueft auch Loipen, die D19 geschlossen hat
    unplausibel = [t for t in loipen if t[2].get("unplausibel")]
    nimm(unplausibel, UNPLAUSIBEL_JE_PROBE, "von Plausibilitaetsregel fraglich oder geschlossen")
    nimm(offen, anzahl // 2, "offen")
    nimm(alt, anzahl // 4, "Altbestand ohne Offen-Beleg")
    nimm(loipen, anzahl - len(gewaehlt), "Zufall")

    jetzt = datetime.combine(tag or date.today(), datetime.min.time()) + timedelta(hours=12)
    proben = []
    for r, g, l, grund in gewaehlt:
        q = l.get("quelle") or {}
        proben.append(Probe(
            region=r.get("name", r.get("slug", "")), gebiet=g.get("name", ""), name=l.get("name", ""),
            status=l.get("status") or "unbekannt", quelle=q.get("name", ""), quelle_url=q.get("url"),
            quelle_stand=l.get("quelle_stand"), gespurt_km=l.get("gespurt_km"),
            schnee_cm=(g.get("schnee") or {}).get("schneehoehe_cm"), auch_bei=l.get("auch_bei") or [],
            grund=grund, befunde=befunde(l, g, jetzt)))
    return proben


def _zelle(text) -> str:
    """Senkrechte Striche im Namen (tirol.at: "Loipe Obergurgl | Abschnitt #3") wuerden die Tabelle zerlegen."""
    return str(text).replace("|", "\\|")


def als_markdown(proben: list[Probe], erzeugt: str, basis: str, tag: date) -> str:
    z = [f"# Datenprüfung {tag:%d.%m.%Y}", "",
         f"Stichprobe von {len(proben)} Loipen aus `{basis}` (Seite erzeugt {erzeugt}). "
         "Spalte „Quelle sagt“ und „Ergebnis“ füllt der Datenprüfer nach dem Öffnen der Quellseite: "
         "`stimmt`, `abweichend`, `nicht prüfbar` (Grund).", "",
         "| Nr. | Loipe | Gebiet | Seite zeigt | Stand Quelle | Auswahl | Automatische Befunde | Quelle | Quelle sagt | Ergebnis |",
         "| ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for i, p in enumerate(proben, 1):
        quelle = f"[{_zelle(p.quelle)}]({p.quelle_url})" if p.quelle_url else _zelle(p.quelle)
        zeige = p.status + (f", {p.gespurt_km} km gespurt" if p.gespurt_km else "")
        bef = _zelle("; ".join(p.befunde) or "–")
        z.append(f"| {i} | {_zelle(p.name)} | {_zelle(p.gebiet)} ({_zelle(p.region)}) | {zeige} | "
                 f"{(p.quelle_stand or '–')[:16]} | {p.grund} | {bef} | {quelle} |  |  |")
    n_bef = sum(1 for p in proben if p.befunde)
    z += ["", f"**Automatische Befunde:** {n_bef} von {len(proben)} Loipen.", "",
          "**Trefferquote:** wird nach dem Abgleich eingetragen (stimmt / geprüft).", ""]
    return "\n".join(z)
