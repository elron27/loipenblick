"""Mitmach-Seite (E-47): Stefan ergaenzt fehlende Pflichtfelder von Hand, mit Quelle und Datum.

Drei Teile, alle ohne Netz testbar:

1. `offene_gebiete`: die Liste der offenen Felder je Gebiet aus der erzeugten Seite (dieselben Regeln wie
   scripts/pflichtfelder.py), meistbesuchte Gebiete zuerst (config/mithilfe.yaml, `zuerst`). Der Generator legt sie
   als PHP-Datei auf den Webspace (loipen/generator/mithilfe.py); die Seite selbst liegt hinter einem Passwort.
2. `uebernehmen`: Export der Eingaben (JSON von der Seite) -> Handschicht `config/loipenfelder/mithilfe-stefan.yaml`
   (Loipen-Felder, Gebiets-Vorgaben, Parkplaetze). Jeder Wert behaelt Quelle (URL oder Freitext) und Pruefdatum.
3. `quellen_der_handschicht` / `vergleiche`: die gespeicherten Quellen-URLs spaeter erneut abrufen und melden,
   wenn sich die Seite an den relevanten Stellen geaendert hat (scripts/mithilfe_nachpruefung.py).

Eintragsformat (Export und Speicher auf dem Webspace), ein Eintrag je Feld:
    {"id", "art": "loipe"|"gebiet"|"parkplatz", "gebiet", "feld", "wert", "quelle", "quelle_url", "geprueft_am",
     "loipe_id", "quelle_key", "source_key", "loipe_name"}   # die letzten vier nur bei art == "loipe"
    feld: schwierigkeit | technik | rundkurs | nachtloipe | laenge_km | parkplatz
    wert: der Wert, oder "keine_angabe" (Quelle nennt nichts, quelle_url Pflicht);
          bei parkplatz ein Dict {name, lat, lon, gebuehr_text, gebuehr_eur_tag}
"""

from __future__ import annotations

import difflib
import hashlib
import base64
import binascii
import re
from datetime import date
from pathlib import Path

import yaml

from loipen.pflichtfelder import unbekannte

HAND_DATEI = "mithilfe-stefan.yaml"
KONFIG_DATEI = "mithilfe.yaml"
ABGELEITET = {"laenge": "laenge_km", "flutlicht": "nachtloipe", "schwierigkeit": "schwierigkeit", "technik": "technik",
              "rundkurs": "rundkurs"}
FELD_NAMEN = {"schwierigkeit": "Schwierigkeit", "technik": "Technik", "rundkurs": "Rundkurs",
              "nachtloipe": "Flutlicht", "laenge_km": "Länge"}
WERTE = {"schwierigkeit": ["leicht", "mittel", "schwer"], "technik": ["klassisch", "skating", "beides"],
         "rundkurs": [True, False], "nachtloipe": [True, False]}
KEINE_ANGABE = "keine_angabe"
# Nur von der Loipenseite der Testversion (Entwicklermodus): Zusatzangaben, die die Seite noch nicht selbst anzeigt.
# Sie landen mit Quelle in der Handschicht (gpx_url, notizen) und werden von Claude weiterverarbeitet.
ZUSATZ = ("gpx_url", "gpx_datei", "notiz")
ZUSATZ_NAMEN = {"gpx_url": "GPX-Link", "gpx_datei": "GPX-Datei", "notiz": "Notiz"}


# ---------------------------------------------------------------- 1. offene Felder

def lade_konfig(config_dir: Path) -> dict:
    pfad = Path(config_dir) / KONFIG_DATEI
    return (yaml.safe_load(pfad.read_text(encoding="utf-8")) or {}) if pfad.exists() else {}


def offene_gebiete(regionen: dict, schluessel: dict[int, tuple[str, str]], zuerst: list[str] | None = None) -> list[dict]:
    """regionen: daten["regionen"] des Generators; schluessel: Loipen-ID -> (quelle_key, source_key).

    Je Gebiet mit mindestens einer offenen Loipe eine Karte. Parkplatz und Gebuehr gelten fuers Gebiet (gebiete.yaml),
    die uebrigen Felder je Loipe. Gespurt, Klassisch und Skating sind Tageswerte der Quelle und werden nie abgefragt."""
    rang = {slug: i for i, slug in enumerate(zuerst or [])}
    karten = []
    for rslug, r in regionen.items():
        for g in r["gebiete"]:
            loipen, ohne_park, ohne_gebuehr = [], 0, {}
            for l in g["loipen"]:
                fehlt = unbekannte(l)
                felder = [ABGELEITET[k] for k in fehlt if k in ABGELEITET]
                if "parkplatz" in fehlt:
                    ohne_park += 1
                elif "parkgebuehr" in fehlt:
                    for p in l.get("parken") or []:
                        if p.get("name") and not (p.get("gebuehr_eur_tag") is not None or p.get("gebuehr_text")):
                            ohne_gebuehr.setdefault(p["name"], 0)
                            ohne_gebuehr[p["name"]] += 1
                if felder:
                    qk, sk = schluessel.get(l["id"], (None, None))
                    loipen.append({"id": l["id"], "name": l["name"], "fehlt": felder,
                                   "quelle_url": (l.get("quelle") or {}).get("url"), "qk": qk, "sk": sk})
            if not (loipen or ohne_park or ohne_gebuehr):
                continue
            karten.append({"slug": g["slug"], "name": g["name"], "region": rslug, "region_name": r["region"]["name"],
                           "land": r["region"]["land"], "tourist_url": g.get("tourist_url"), "anzahl": len(g["loipen"]),
                           "parkplaetze": sorted(ohne_gebuehr), "ohne_parkplatz": ohne_park, "loipen": loipen})
    karten.sort(key=lambda k: (rang.get(k["slug"], len(rang)), -(len(k["loipen"]) + len(k["parkplaetze"]) + k["ohne_parkplatz"]),
                               k["name"]))
    return karten


def ziele(regionen: dict, schluessel: dict[int, tuple[str, str]]) -> dict:
    """Alle Loipen und Gebiete der Seite fuer den Entwicklermodus auf der Loipenseite (ziele.php):
    {"loipen": {id: [quelle_key, source_key, name, gebiet, region]}, "gebiete": {slug: region}}."""
    loipen, gebiete = {}, {}
    for rslug, r in regionen.items():
        for g in r["gebiete"]:
            gebiete[g["slug"]] = rslug
            for l in g["loipen"]:
                qk, sk = schluessel.get(l["id"], (None, None))
                if qk and sk:
                    loipen[str(l["id"])] = [qk, str(sk), l["name"], g["slug"], rslug]
    return {"loipen": loipen, "gebiete": gebiete}


# ---------------------------------------------------------------- 2. Export -> Handschicht

def pruefe_eintrag(e: dict) -> list[str]:
    """Fehler eines Eintrags (leer = in Ordnung). Dieselben Regeln prueft auch das PHP auf dem Webspace."""
    f = []
    quelle = str(e.get("quelle") or "").strip()
    if len(quelle) < 3:
        f.append("Quelle fehlt")
    art, feld, wert = e.get("art"), e.get("feld"), e.get("wert")
    if not re.fullmatch(r"[a-z0-9-]+", str(e.get("gebiet") or "")):
        f.append("Gebiet fehlt")
    if not e.get("geprueft_am"):
        f.append("Pruefdatum fehlt")
    if art == "parkplatz":
        if not (isinstance(wert, dict) and str(wert.get("name") or "").strip()):
            f.append("Parkplatz ohne Name")
        elif not (wert.get("gebuehr_text") or wert.get("gebuehr_eur_tag") is not None):
            f.append("Parkplatz ohne Gebuehr")
    elif art == "loipe" and feld in ZUSATZ:
        if feld == "gpx_datei":
            try:
                roh = base64.b64decode(str((wert or {}).get("daten") or ""), validate=True)
            except (ValueError, binascii.Error, AttributeError):
                roh = b""
            if not roh or len(roh) > 1_500_000 or b"<gpx" not in roh[:4000].lower():
                f.append("GPX-Datei ungueltig (bis 1,5 MB, muss <gpx> enthalten)")
        elif feld == "gpx_url" and not re.fullmatch(r"https?://[^\s<>\"']{4,480}", str(wert or "")):
            f.append("GPX-Link muss eine https-Adresse sein")
        if feld == "notiz" and not 3 <= len(str(wert or "").strip()) <= 500:
            f.append("Notiz: 3 bis 500 Zeichen")
        if not (e.get("quelle_key") and e.get("source_key")):
            f.append("Loipe ohne Quelle-Schluessel")
    elif art in ("loipe", "gebiet"):
        if feld not in FELD_NAMEN:
            f.append(f"unbekanntes Feld {feld}")
        elif wert == KEINE_ANGABE:
            if not e.get("quelle_url"):
                f.append("keine Angabe braucht eine Quell-URL")
        elif feld == "laenge_km":
            if not isinstance(wert, (int, float)) or isinstance(wert, bool) or not 0.1 <= wert <= 200:
                f.append("Laenge ausserhalb 0,1 bis 200 km")
        elif wert not in WERTE[feld] or (isinstance(wert, bool) and feld in ("schwierigkeit", "technik")):
            f.append(f"Wert {wert!r} fuer {feld} nicht erlaubt")
        if art == "loipe" and not (e.get("quelle_key") and e.get("source_key")):
            f.append("Loipe ohne Quelle-Schluessel")
        if art == "gebiet" and feld == "laenge_km":
            f.append("Laenge gilt nur je Loipe")
    else:
        f.append(f"unbekannte Art {art}")
    return f


def _beleg(e: dict) -> dict:
    b = {"geprueft_am": str(e["geprueft_am"])[:10]}
    if e.get("quelle_url"):
        b["url"] = e["quelle_url"]
    freitext = str(e.get("quelle") or "").strip()
    if freitext and freitext != e.get("quelle_url"):
        b["hinweis"] = freitext[:240]
    return b


def lade_hand(pfad: Path) -> dict:
    d = (yaml.safe_load(Path(pfad).read_text(encoding="utf-8")) or {}) if Path(pfad).exists() else {}
    d.setdefault("quellen", {})
    d.setdefault("gebiete", {})
    d.setdefault("parkplaetze", {})
    return d


def _sicher(text) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(text))[:80]


def uebernehmen(eintraege: list[dict], pfad: Path) -> dict:
    """Schreibt gueltige Eintraege in die Handschicht (spaetere gewinnen) und gibt {"uebernommen": n, "abgelehnt": [...]}."""
    hand = lade_hand(pfad)
    ok, abgelehnt = 0, []
    for e in sorted(eintraege, key=lambda x: str(x.get("erfasst") or x.get("geprueft_am") or "")):
        fehler = pruefe_eintrag(e)
        if fehler:
            abgelehnt.append({"id": e.get("id"), "fehler": fehler})
            continue
        art, feld, wert, b = e["art"], e.get("feld"), e.get("wert"), _beleg(e)
        if art == "parkplatz":
            liste = hand["parkplaetze"].setdefault(e["gebiet"], [])
            p = {"name": wert["name"].strip()}
            for k in ("lat", "lon", "gebuehr_text", "gebuehr_eur_tag"):
                if wert.get(k) not in (None, ""):
                    p[k] = wert[k]
            p.update({"geprueft_am": b["geprueft_am"]})
            if b.get("url"):
                p["url"] = b["url"]
            if b.get("hinweis"):
                p["quelle_hinweis"] = b["hinweis"]
            liste[:] = [x for x in liste if x.get("name") != p["name"]] + [p]
        elif art == "loipe" and feld in ZUSATZ:
            satz = hand["quellen"].setdefault(e["quelle_key"], {}).setdefault(str(e["source_key"]), {})
            if feld == "gpx_datei":
                rel = f"gpx/{_sicher(e['quelle_key'])}-{_sicher(e['source_key'])}.gpx"
                ziel = pfad.parent / rel
                ziel.parent.mkdir(parents=True, exist_ok=True)
                ziel.write_bytes(base64.b64decode(wert["daten"]))
                satz["gpx_datei"] = rel
                satz.setdefault("belege", {})["gpx_datei"] = b
            elif feld == "gpx_url":
                satz["gpx_url"] = wert
                satz.setdefault("belege", {})["gpx_url"] = b
            else:
                text = str(wert).strip()
                liste = satz.setdefault("notizen", [])
                liste[:] = [n for n in liste if n.get("text") != text] + [{"text": text, **b}]
        else:
            if art == "loipe":
                satz = hand["quellen"].setdefault(e["quelle_key"], {}).setdefault(str(e["source_key"]), {})
            else:
                satz = hand["gebiete"].setdefault(e["gebiet"], {})
            satz.setdefault("belege", {})[feld] = b
            ka = satz.setdefault("keine_angabe", [])
            if wert == KEINE_ANGABE:
                satz.pop(feld, None)
                if feld not in ka:
                    ka.append(feld)
            else:
                satz[feld] = wert
                if feld in ka:
                    ka.remove(feld)
            if not ka:
                del satz["keine_angabe"]
        ok += 1
    schreibe_hand(pfad, hand)
    return {"uebernommen": ok, "abgelehnt": abgelehnt}


KOPF = ("# Handschicht der Mitmach-Seite (E-47): Angaben, die Stefan von Hand ergaenzt hat. Jede Angabe nennt Quelle\n"
        "# (url oder hinweis) und Pruefdatum je Feld (belege). Erzeugt von scripts/mithilfe_uebernehmen.py, nicht von Hand\n"
        "# aendern; die Quellen prueft scripts/mithilfe_nachpruefung.py regelmaessig. Fuellt nur Luecken\n"
        "# (loipen/loipenfelder.py), was die Quelle selbst liefert, gilt weiter.\n")


def schreibe_hand(pfad: Path, hand: dict) -> None:
    hand = {k: v for k, v in hand.items() if v}
    text = yaml.safe_dump(hand, allow_unicode=True, sort_keys=True, default_flow_style=False, width=120)
    Path(pfad).write_text(KOPF + text, encoding="utf-8")


# ---------------------------------------------------------------- 3. Quellen spaeter erneut ansehen

def quellen_der_handschicht(hand: dict) -> dict[str, list[dict]]:
    """URL -> Eintraege, die sich auf diese Seite stuetzen: [{"ziel", "feld", "wert", "geprueft_am"}]."""
    aus: dict[str, list[dict]] = {}

    def add(url, ziel, feld, wert, tag):
        if url:
            aus.setdefault(url, []).append({"ziel": ziel, "feld": feld, "wert": wert, "geprueft_am": tag})

    for qk, loipen in (hand.get("quellen") or {}).items():
        for sk, satz in (loipen or {}).items():
            for feld, b in (satz.get("belege") or {}).items():
                add(b.get("url"), f"{qk}/{sk}", feld, satz.get(feld, KEINE_ANGABE), b.get("geprueft_am"))
            for n in satz.get("notizen") or []:
                add(n.get("url"), f"{qk}/{sk}", "Notiz", n.get("text"), n.get("geprueft_am"))
    for slug, satz in (hand.get("gebiete") or {}).items():
        for feld, b in (satz.get("belege") or {}).items():
            add(b.get("url"), f"Gebiet {slug}", feld, satz.get(feld, KEINE_ANGABE), b.get("geprueft_am"))
    for slug, liste in (hand.get("parkplaetze") or {}).items():
        for p in liste or []:
            add(p.get("url"), f"Gebiet {slug}", f"Parkplatz {p['name']}",
                p.get("gebuehr_text") or p.get("gebuehr_eur_tag"), p.get("geprueft_am"))
    return aus


STICHWORTE = re.compile(
    r"€|eur\b|euro|geb[üu]hr|parkplatz|parken|tagesticket|kostenlos|kostenfrei|leicht|mittel|schwer|schwierig|flutlicht|"
    r"beleucht|nachtloipe|rundkurs|rundloipe|skating|klassisch|\b\d+(?:[.,]\d+)?\s*km\b", re.I)


def text_der_seite(html: str) -> str:
    """Sichtbarer Text ohne Skripte, Stile und Tags; eine Zeile je Block."""
    html = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|aside)\b.*?</\1>", " ", html)  # Menues und Fussleisten
    html = re.sub(r"(?i)</?(br|p|div|li|tr|h\d|td|th|section|article|header|main|ul|ol|table|form)\b[^>]*>", "\n", html)
    t = re.sub(r"<[^>]+>", " ", html)
    for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&euro;", "€"), ("&auml;", "ä"), ("&ouml;", "ö"), ("&uuml;", "ü"),
                 ("&Auml;", "Ä"), ("&Ouml;", "Ö"), ("&Uuml;", "Ü"), ("&szlig;", "ß"), ("&#8211;", "–"), ("&ndash;", "–")):
        t = t.replace(a, b)
    zeilen = [re.sub(r"\s+", " ", z).strip() for z in t.split("\n")]
    return "\n".join(z for z in zeilen if z)


def fundstellen(html: str, max_zeilen: int = 60) -> list[str]:
    """Die Zeilen, auf denen eine Handangabe stehen kann (Gebuehren, Schwierigkeit, Technik, Laengen ...).
    Menues, Datumsangaben und Werbung fallen weg, damit nur echte Aenderungen auffallen."""
    return [z[:300] for z in text_der_seite(html).split("\n") if STICHWORTE.search(z)][:max_zeilen]


def fingerabdruck(zeilen: list[str]) -> str:
    return hashlib.sha256("\n".join(zeilen).encode()).hexdigest()[:16]


def vergleiche(url: str, alt: dict | None, status: int | None, html: str | None, heute: date) -> dict:
    """Befund einer Quelle gegen den gespeicherten Stand: {"befund": [...], "stand": neuer Stand, "diff": [...]}.
    Erster Abruf legt nur den Stand an (Ausgangspunkt), ohne Befund."""
    stand = dict(alt or {})
    if status is None or status >= 400 or html is None:
        stand["fehler_seit"] = stand.get("fehler_seit") or heute.isoformat()
        return {"befund": [f"Seite nicht erreichbar ({status or 'keine Antwort'})"], "stand": stand, "diff": []}
    zeilen = fundstellen(html)
    neu = {"hash": fingerabdruck(zeilen), "zeilen": zeilen, "abgerufen": heute.isoformat(),
           "seit": (alt or {}).get("seit") or heute.isoformat()}
    if not alt or "hash" not in alt:
        return {"befund": [], "stand": neu, "diff": []}
    if not zeilen:
        neu["zeilen"] = alt.get("zeilen", [])
        neu["hash"] = alt["hash"]
        return {"befund": ["Seite nennt keine der erwarteten Angaben mehr (Gebühr, Schwierigkeit, Technik ...)"],
                "stand": neu, "diff": []}
    if neu["hash"] == alt["hash"]:
        return {"befund": [], "stand": neu, "diff": []}
    diff = [d for d in difflib.unified_diff(alt.get("zeilen", []), zeilen, lineterm="", n=0)
            if d[:1] in "+-" and d[:3] not in ("+++", "---")]
    return {"befund": [f"Seite hat sich seit {alt.get('abgerufen', '?')} an relevanten Stellen geändert"],
            "stand": neu, "diff": diff[:12]}


def bericht(ergebnisse: list[dict], heute: date) -> str:
    """Markdown fuer das GitHub-Issue. ergebnisse: [{"url", "eintraege", "befund", "diff"}]."""
    auffaellig = [e for e in ergebnisse if e["befund"]]
    z = [f"# Nachprüfung der Mitmach-Quellen {heute.isoformat()}", "",
         f"{len(ergebnisse)} Quellseiten abgerufen, {len(auffaellig)} mit Befund."
         + (" Kein Befund, alle Seiten wie beim letzten Mal." if not auffaellig else ""), ""]
    for e in auffaellig:
        z += [f"## {e['url']}", "", *[f"- {b}" for b in e["befund"]], "", "Betrifft:"]
        z += [f"- {x['ziel']}: {x['feld']} = {x['wert']} (geprüft am {x['geprueft_am']})" for x in e["eintraege"][:15]]
        if e["diff"]:
            z += ["", "```diff", *e["diff"], "```"]
        z.append("")
    if auffaellig:
        z.append("Nach der Sichtung die Werte in `config/loipenfelder/mithilfe-stefan.yaml` anpassen (oder auf der "
                 "Mitmach-Seite neu eintragen) und `scripts/mithilfe_nachpruefung.py --stand-aktualisieren` "
                 "ausführen, damit die Seite als geprüft gilt.")
    return "\n".join(z) + "\n"


# ---------------------------------------------------------------- 4. GPX-Liste (Artifact) -> Eintraege

MAX_GPX_BYTES = 1_500_000


def gpx_liste_zu_eintraege(docs: list[dict], ziele_loipen: dict, heute: str | None = None,
                           lade_url=None) -> tuple[list[dict], list[str]]:
    """Eintraege der GPX-Liste (Artifact-Sammlung `gpx`) -> Eintraege im Format der Mitmach-Seite.

    docs: [{"loipe_id", "name", "gpx_url", "gpx_text", "gpx_name", "quelle", "am"}]; ziele_loipen: {id: [quelle_key, source_key, name, gebiet, region]}.
    Eine Datei wird nur uebernommen, wenn sie mindestens zwei Streckenpunkte hat; die Loipe muss unter derselben ID noch denselben Namen
    tragen. lade_url(url) -> Text|None holt bei Bedarf die GPX hinter einem Link (--laden), der Link bleibt als Beleg.
    Rueckgabe: (Eintraege, Meldungen); Meldungen nennen alles, was nicht uebernommen wurde."""
    from loipen.gpx import lies_gpx

    heute = heute or date.today().isoformat()
    eintraege, meldungen = [], []
    for d in docs:
        lid, name = str(d.get("loipe_id")), d.get("name")
        z = ziele_loipen.get(lid)
        if not z:
            meldungen.append(f"{name} (ID {lid}): Loipe nicht mehr auf der Seite")
            continue
        if z[2] != name:
            meldungen.append(f"{name} (ID {lid}): heisst jetzt {z[2]!r}, bitte pruefen")
            continue
        quelle = str(d.get("quelle") or "").strip()
        if len(quelle) < 3:
            meldungen.append(f"{name}: Quelle fehlt")
            continue
        url, text = d.get("gpx_url") or None, d.get("gpx_text") or None
        if not text and url and lade_url:
            text = lade_url(url)
            if not text:
                meldungen.append(f"{name}: Link liefert keine GPX-Datei, nur als Link gemerkt")
        if not (text or url):
            continue
        basis = {"art": "loipe", "gebiet": z[3], "loipe_id": int(lid), "quelle_key": z[0], "source_key": z[1],
                 "loipe_name": z[2], "quelle": quelle, "geprueft_am": str(d.get("am") or heute)[:10],
                 "erfasst": str(d.get("am") or heute)[:10]}
        if url:
            basis["quelle_url"] = url
        if text:
            roh = text.encode("utf-8")
            if len(roh) > MAX_GPX_BYTES or len(lies_gpx(text)) < 2:
                meldungen.append(f"{name}: keine brauchbare GPX (weniger als 2 Punkte oder zu gross)")
                text = None
            else:
                eintraege.append({**basis, "id": f"gpx-{lid}-datei", "feld": "gpx_datei",
                                  "wert": {"name": str(d.get("gpx_name") or f"{lid}.gpx")[:80],
                                           "daten": base64.b64encode(roh).decode()}})
        if url and not text:
            eintraege.append({**basis, "id": f"gpx-{lid}-link", "feld": "gpx_url", "wert": url})
    return eintraege, meldungen
