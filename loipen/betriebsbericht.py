"""Taeglicher Betriebsbericht fuer den Betriebspruefer (Prueferplan 13.12.2026, Schritt 3).

Liest nur, was von aussen sichtbar ist: daten.json der Live-Seite (Quellenstatus, Erzeugungszeit, Image, Kennzahlen),
die letzten GitHub-Laeufe (Live-Pruefung, Datenqualitaet, Tests auf main) und config/bekannte-stoerungen.yaml. Daraus
entsteht ein kurzer Bericht mit Ampel und der Vergleich mit dem Vortag (verlauf.csv). Ohne NAS-Zugang; sobald der Worker
eine geschwaerzte betrieb.json hochlaedt (Schritt 7), kommen Upload-Dauer und Abstuerze dazu.

Ampel:
- rot: Seite aelter als 3 Stunden, Quelle neu mit Fehler oder 0 Loipen, Tests auf main rot, Eintrag in
  bekannte-stoerungen.yaml abgelaufen
  Formulare und Meldungen auf dem Webspace gesperrt oder kaputt (abo/*.php, siehe WEBSPACE)
- gelb: Quelle liefert weniger als die Haelfte des Vortags, Image der Seite aelter als main um mehr als 3 Tage,
  Warnungen neu dazugekommen
  Plausibilitaetsregel D19 schliesst mehr als UNPLAUSIBEL_MAX Loipen oder mehr als UNPLAUSIBEL_ANTEIL der Offen-Meldungen
  (Fehlalarm-Waechter nach Sulztal Loipe Gries, 19.12.2026)
- gruen: sonst
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

MAX_ALTER_H = 3
UNPLAUSIBEL_MAX = 30  # 19.12.2026: vor dem Fix 59 (davon 39 Fehlalarme), danach rund 20
UNPLAUSIBEL_ANTEIL = 0.08  # Anteil an allen Offen-Meldungen (offen + eingeschraenkt + unplausibel)
UNPLAUSIBEL_ANTEIL_AB = 100  # der Anteil zaehlt erst ab so vielen Offen-Meldungen (Saisonanfang)
GRAU_ANTEIL_MAX = 0.25  # 19.12.2026: 534 von 2692 grau (20 %); Stefan: "Unbekannt ist schlecht"
EINBRUCH = 0.5
# Skripte, die Besucher aufrufen: ein GET ohne Angaben muss das Skript selbst beantworten. 403 oder 404 kommt vom Webserver
# (22.12.2026: die Langlaeufer-Meldungen fehlten in abo/.htaccess und blieben unbemerkt aus), 5xx ist ein PHP-Fehler.
WEBSPACE = {"abo": ("anmelden", "bestaetigen", "abmelden", "melden"), "meldungen": ("meldungen", "meldung", "beanstanden")}
WEBSPACE_OK = (200, 400, 405)


@dataclass
class Befund:
    stufe: str  # rot | gelb | info
    text: str


@dataclass
class Bericht:
    tag: date
    erzeugt: str
    alter_h: float | None
    image: str | None
    kennzahlen: dict
    quellen: list[dict]
    befunde: list[Befund] = field(default_factory=list)
    betrieb: dict | None = None

    @property
    def ampel(self) -> str:
        stufen = {b.stufe for b in self.befunde}
        return "rot" if "rot" in stufen else ("gelb" if "gelb" in stufen else "gruen")


def _zeit(t: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(t) if t else None
    except ValueError:
        return None


def vortag(verlauf_csv: str, tag: date) -> dict[str, int]:
    """Anzahl Loipen je Quelle aus dem juengsten Eintrag vor `tag` (Spalten datum, quelle, anzahl, status)."""
    zeilen = [r for r in csv.DictReader(io.StringIO(verlauf_csv)) if r.get("datum", "") < tag.isoformat()]
    if not zeilen:
        return {}
    letzter = max(r["datum"] for r in zeilen)
    return {r["quelle"]: int(r["anzahl"] or 0) for r in zeilen if r["datum"] == letzter}


def vortag_status(verlauf_csv: str, tag: date) -> dict[str, str]:
    zeilen = [r for r in csv.DictReader(io.StringIO(verlauf_csv)) if r.get("datum", "") < tag.isoformat()]
    if not zeilen:
        return {}
    letzter = max(r["datum"] for r in zeilen)
    return {r["quelle"]: r["status"] for r in zeilen if r["datum"] == letzter}


BEKANNTE_STOERUNGEN = Path(__file__).resolve().parent.parent / "config" / "bekannte-stoerungen.yaml"


def lade_bekannte(pfad: Path = BEKANNTE_STOERUNGEN) -> list[dict]:
    """Bekannte Stoerungen (Prueferplan 13.12.2026, Schritt 1): jeder Eintrag hat quelle, muster, grund, bis.
    Gemeinsam fuer Live-Pruefung und Betriebsbericht; braucht nur pyyaml."""
    import yaml

    if not pfad.exists():
        return []
    return list((yaml.safe_load(pfad.read_text(encoding="utf-8")) or {}).get("stoerungen") or [])


def webspace_skripte(haupt: dict) -> list[str]:
    """Skripte, die laut daten.json eingeschaltet sind."""
    return [f"abo/{n}.php" for schalter, namen in WEBSPACE.items() if haupt.get(schalter) for n in namen]


def pruefe(haupt: dict, jetzt: datetime, verlauf_csv: str = "", laeufe: dict | None = None,
           main_sha: str | None = None, main_datum: date | None = None, image_datum: date | None = None,
           bekannte: list[dict] | None = None, betrieb: dict | None = None,
           webspace: dict[str, int | None] | None = None) -> Bericht:
    """Erzeugt den Bericht. `laeufe`: {workflow-name: conclusion} der letzten Laeufe auf main."""
    tag = jetzt.date()
    erzeugt = haupt.get("erzeugt", "")
    t = _zeit(erzeugt)
    alter = round((jetzt - t.replace(tzinfo=None)).total_seconds() / 3600, 1) if t else None
    quellen = [q for q in haupt.get("quellen", []) if isinstance(q, dict)]
    b = Bericht(tag, erzeugt, alter, haupt.get("image"), haupt.get("kennzahlen") or {}, quellen)

    if alter is None or alter > MAX_ALTER_H:
        b.befunde.append(Befund("rot", f"Seite nicht aktualisiert: erzeugt {erzeugt or '?'} "
                                       f"({alter if alter is not None else '?'} h alt, erwartet stündlich)"))
    vor = vortag(verlauf_csv, tag)
    vor_st = vortag_status(verlauf_csv, tag)
    bekannte = bekannte or []
    for q in quellen:
        key, st, n = q.get("key"), q.get("status"), q.get("anzahl") or 0
        text = q.get("fehler") or ""
        bekannt = next((e for e in bekannte if e.get("quelle") == key and str(e.get("muster", "")) in text), None)
        if st == "fehler" or n == 0:
            if bekannt:
                b.befunde.append(Befund("info", f"{key}: bekannte Störung bis {bekannt.get('bis')} ({text[:120]})"))
            elif vor_st.get(key) == "fehler" or vor.get(key) == 0:
                b.befunde.append(Befund("gelb", f"{key}: weiter gestört seit Vortag ({text[:160] or '0 Loipen'})"))
            else:
                b.befunde.append(Befund("rot", f"{key}: neu gestört ({text[:160] or '0 Loipen'})"))
        elif key in vor and vor[key] and n < vor[key] * EINBRUCH:
            b.befunde.append(Befund("gelb", f"{key}: Einbruch {vor[key]} → {n} Loipen"))
        elif st == "warnung" and vor_st.get(key) not in (None, "warnung"):
            b.befunde.append(Befund("gelb", f"{key}: neue Warnung ({text[:160]})"))
    for e in bekannte:
        bis = e.get("bis")
        bis = bis if isinstance(bis, date) else (date.fromisoformat(str(bis)) if bis else None)
        if bis and tag > bis:
            b.befunde.append(Befund("rot", f"bekannte-stoerungen.yaml: Eintrag {e.get('quelle')} seit {bis} abgelaufen"))
    for name, ergebnis in (laeufe or {}).items():
        if name == "Tests" and ergebnis not in ("success", None):
            b.befunde.append(Befund("rot", f"Tests auf main: {ergebnis}"))
        elif ergebnis not in ("success", None):
            b.befunde.append(Befund("gelb", f"Workflow {name}: letzter Lauf {ergebnis}"))
    if image_datum and main_datum and (main_datum - image_datum) > timedelta(days=3):
        b.befunde.append(Befund("gelb", f"NAS-Image {b.image} ist {(main_datum - image_datum).days} Tage älter als "
                                        f"main {main_sha or ''}: Image-Update am NAS nötig"))
    for skript, code in (webspace or {}).items():
        if code not in WEBSPACE_OK:
            b.befunde.append(Befund("rot", f"Webspace: {skript} antwortet mit {code or 'keiner Antwort'} (erwartet 200, 400 oder 405)"))
    _plausibel(b)
    _betrieb(b, betrieb)
    return b


def _plausibel(b: Bericht) -> None:
    """Fehlalarm-Waechter fuer D19: zu viele Offen-Meldungen, die die Regel als fraglich (AK 8) zeigt. Dazu die
    Kennzahl graue Loipen (Status unbekannt: fraglich oder keine Meldung), die moeglichst klein werden soll."""
    k = b.kennzahlen
    n = k.get("unplausibel") or 0
    gemeldet = n + (k.get("offen") or 0) + (k.get("eingeschraenkt") or 0)
    if n > UNPLAUSIBEL_MAX or (gemeldet >= UNPLAUSIBEL_ANTEIL_AB and n / gemeldet > UNPLAUSIBEL_ANTEIL):
        b.befunde.append(Befund("gelb", f"Plausibilitätsregel D19 zeigt {n} von {gemeldet} Offen-Meldungen als fraglich "
                                        f"(Grenze {UNPLAUSIBEL_MAX} bzw. {UNPLAUSIBEL_ANTEIL:.0%}): auf Fehlalarme prüfen"))
    gesamt, grau = k.get("loipen") or 0, k.get("unbekannt") or 0
    if gesamt:
        stufe = "gelb" if grau / gesamt > GRAU_ANTEIL_MAX else "info"
        b.befunde.append(Befund(stufe, f"Graue Loipen: {grau} von {gesamt} ({grau / gesamt:.0%}), davon {n} fraglich; "
                                       f"{k.get('ohne_meldung') or 0} ohne Meldung wegen Wetter geschlossen"
                                       + (f" (Grenze {GRAU_ANTEIL_MAX:.0%})" if stufe == "gelb" else "")))


MAX_LAUF_S = 50 * 60  # stuendlicher Lauf muss vor dem naechsten fertig sein
MAX_UPLOAD_S = 15 * 60


def _betrieb(b: Bericht, betrieb: dict | None) -> None:
    """Schritt 7: betrieb.json vom NAS (fehlt sie, laeuft noch ein Image ohne diese Datei)."""
    if not betrieb:
        b.befunde.append(Befund("info", "betrieb.json fehlt (NAS-Image älter als Prüfer-Plan Schritt 7)"))
        return
    b.betrieb = betrieb
    dauer = betrieb.get("lauf_dauer_s")
    if isinstance(dauer, (int, float)) and dauer > MAX_LAUF_S:
        b.befunde.append(Befund("gelb", f"Lauf dauerte {round(dauer / 60)} min (Grenze {MAX_LAUF_S // 60} min)"))
    harte = betrieb.get("hart_beendet") or []
    if harte:
        b.befunde.append(Befund("gelb", f"Worker hart beendet (zuletzt {harte[-1]}, {len(harte)} in der Liste); "
                                        "Ursache im NAS-Log worker.log bzw. in der Absturz-Mail"))
    for f in (betrieb.get("fehler") or [])[:10]:
        b.befunde.append(Befund("info", f"Worker {f.get('stufe')}: {f.get('logger')} {f.get('klasse') or ''} "
                                        f"{f.get('code') or ''} {f.get('stelle') or ''} (x{f.get('anzahl')})".replace("  ", " ")))
    wege = betrieb.get("meldewege") or {}
    if wege and not (wege.get("push") or wege.get("mail")):
        b.befunde.append(Befund("gelb", "Das NAS kann keine Störung melden: weder Push noch Mail eingerichtet"))
    for weg, name in (("push", "Push"), ("mail", "Mail")):
        if wege.get(f"test_{weg}") is False:
            b.befunde.append(Befund("gelb", f"Testmeldung per {name} vom NAS ist fehlgeschlagen"))
    if wege.get("abo") and not wege.get("mail"):
        b.befunde.append(Befund("gelb", "Mail-Abo ist an, aber das NAS hat keinen Mailversand (LOIPEN_SMTP_*)"))
    abo = betrieb.get("abo_vorher") or {}
    if wege.get("abo") and abo.get("ok") is False:
        b.befunde.append(Befund("gelb", f"Mail-Abo: Abgleich oder Versand am {abo.get('zeit')} fehlgeschlagen"))
    up = betrieb.get("upload_vorher") or {}
    if up and up.get("ok") is False:
        ursache = " ".join(str(x) for x in (up.get("klasse"), up.get("code")) if x) or "Ursache nur im NAS-Log"
        b.befunde.append(Befund("gelb", f"Upload am {up.get('zeit')} fehlgeschlagen ({ursache})"))
    if isinstance(up.get("dauer_s"), (int, float)) and up["dauer_s"] > MAX_UPLOAD_S:
        b.befunde.append(Befund("gelb", f"Upload dauerte {round(up['dauer_s'] / 60)} min (Grenze {MAX_UPLOAD_S // 60} min)"))


def verlauf_zeilen(b: Bericht) -> list[dict]:
    return [{"datum": b.tag.isoformat(), "quelle": q.get("key"), "anzahl": q.get("anzahl") or 0,
             "status": q.get("status")} for q in b.quellen]


def fortschreiben(verlauf_csv: str, b: Bericht) -> str:
    alt = [r for r in csv.DictReader(io.StringIO(verlauf_csv)) if r.get("datum") != b.tag.isoformat()] \
        if verlauf_csv else []
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=["datum", "quelle", "anzahl", "status"], lineterminator="\n")
    w.writeheader()
    grenze = (b.tag - timedelta(days=60)).isoformat()
    for r in alt + verlauf_zeilen(b):
        if r["datum"] >= grenze:
            w.writerow(r)
    return out.getvalue()


AMPEL = {"rot": "Rot", "gelb": "Gelb", "gruen": "Grün"}


def als_markdown(b: Bericht) -> str:
    k = b.kennzahlen
    z = [f"# Betrieb {b.tag:%d.%m.%Y}: {AMPEL[b.ampel]}", "",
         f"Seite erzeugt {b.erzeugt} ({b.alter_h} h alt), Image `{b.image}`. "
         f"{k.get('loipen', '?')} Loipen: {k.get('offen', '?')} offen, {k.get('eingeschraenkt', '?')} eingeschränkt, "
         f"{k.get('geschlossen', '?')} geschlossen, {k.get('unbekannt', '?')} unbekannt, {k.get('veraltet', '?')} veraltet, "
         f"{k.get('unplausibel', '?')} unplausibel.", ""]
    ok = sum(1 for q in b.quellen if q.get("status") == "ok")
    if b.betrieb:
        up = b.betrieb.get("upload_vorher") or {}
        z.append(f"Lauf {b.betrieb.get('lauf_dauer_s', '?')} s, Upload vorher "
                 f"{'ok' if up.get('ok') else 'Fehler' if up else '?'} ({up.get('dauer_s', '?')} s).")
    z.append(f"Quellen: {len(b.quellen)}, davon {ok} ok, "
             f"{sum(1 for q in b.quellen if q.get('status') == 'warnung')} mit Warnung, "
             f"{sum(1 for q in b.quellen if q.get('status') == 'fehler')} mit Fehler.")
    for stufe, titel in (("rot", "Rot"), ("gelb", "Gelb"), ("info", "Bekannt")):
        teil = [x.text for x in b.befunde if x.stufe == stufe]
        if teil:
            z += ["", f"**{titel}:**"] + [f"- {t}" for t in teil]
    if not b.befunde:
        z += ["", "Keine Auffälligkeiten."]
    # Fehlertexte stammen aus gescrapten Quellen: ein "@name" darin wuerde im Issue jemanden benachrichtigen
    return "\n".join(z).replace("@", "@\u200b") + "\n"
