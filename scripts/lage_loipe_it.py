"""D28 AK 12: Startpunkt nur fuer vorhandene Loipen von loipe.it holen, nur Testseite (Stefan 24.12.2026).

robots.txt von loipe.it erlaubt alles. Es gibt weder Nutzungsbedingungen noch eine Suche ohne Skript. Gelesen wird deshalb
sparsam und langsam (Abstand 2,2 s, bei HTTP 429 Abbruch):

    python scripts/lage_loipe_it.py gebiete --ausgabe .lage/gebiete.jsonl [--sitemap-dir ...]
        Liest die Gebietsseiten (Titel, Loipennamen und -nummern, sonst nichts) und merkt sich den Stand; wiederholbar.

    python scripts/lage_loipe_it.py zuordnen --luecken .lage/luecken.json --gebiete .lage/gebiete.jsonl
        Nur fuer Loipen, die weder Lage noch Strecke haben: Gebiet ueber Wort im Titel, Loipe ueber den Namen (loipen/osm.py
        name_wert), dann EINE Loipenseite lesen und nur die Koordinate uebernehmen (keine Texte, Bilder, Berichte).
        Schreibt config/lage-loipe-it/lage.yaml. Eine Koordinate gilt nur, wenn sie hoechstens 15 km von der Gebietsmitte liegt.
"""

import argparse
import json
import logging
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen import osm  # noqa: E402
from loipen.lage_loipe_it import DATEI, koordinate_aus_seite  # noqa: E402
from loipen.lage_seite import zahlen_passen  # noqa: E402
from scripts.lage_luecken import suchname  # noqa: E402

log = logging.getLogger("lage_loipe_it")
UA = "Loipenblick/1.0 (Abgleich fehlender Lagen)"
BASIS = "https://loipe.it/de/"
ABSTAND_S = 2.2
UMKREIS_KM = 15.0
OHNE_GEWICHT = {"loipe", "loipen", "loipennetz", "langlauf", "langlaufen", "tourismus", "region", "ferienregion", "winter",
                "ski", "nordic", "gebiet", "langlaufgebiet", "skilanglauf", "und", "bei", "zentrum"}


def lies(url: str) -> str | None:
    """Eine Seite lesen; None bei 404. Bei 429 bricht der Lauf ab (kein Umgehen)."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise SystemExit("HTTP 429: loipe.it bittet um weniger Abrufe, Lauf beendet")
        if e.code == 404:
            return None
        raise


def woerter(text: str) -> set[str]:
    t = unicodedata.normalize("NFKD", text.lower().replace("ß", "ss")).encode("ascii", "ignore").decode()
    return {w for w in re.findall(r"[a-z]{4,}", t) if w not in OHNE_GEWICHT}


def gebiete_lesen(args) -> int:
    ids = [i.strip() for i in Path(args.ids).read_text().split() if i.strip()]
    ziel = Path(args.ausgabe)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    fertig = {json.loads(z)["id"] for z in ziel.read_text().splitlines()} if ziel.exists() else set()
    with ziel.open("a", encoding="utf-8") as f:
        for i in ids:
            if i in fertig:
                continue
            html = lies(f"{BASIS}ski-areas/{i}")
            time.sleep(ABSTAND_S)
            if html is None:
                continue
            titel = (re.findall(r"<title>(.*?)</title>", html) or [""])[0].split(" | ")[0]
            loipen = sorted(set(re.findall(r'href="/de/trails/(\d+)"[^>]*>([^<]*)<', html)))
            f.write(json.dumps({"id": i, "titel": titel, "loipen": loipen}, ensure_ascii=False) + "\n")
            f.flush()
    return 0


def zuordnen(args) -> int:
    zeilen = [z for z in json.loads(Path(args.luecken).read_text(encoding="utf-8"))
              if z["lat"] is None and not z["hat_strecke"] and z.get("gebiet_lat") is not None]
    areas = [json.loads(z) for z in Path(args.gebiete).read_text(encoding="utf-8").splitlines()]
    for a in areas:  # aelteres Format der Zwischenablage: title/trails
        a.setdefault("titel", (a.get("title") or "").split(" | ")[0])
        a["loipen"] = sorted({tuple(t) for t in (a.get("loipen") or a.get("trails") or [])})
    ziel = ROOT / "config" / "lage-loipe-it" / DATEI
    daten = (yaml.safe_load(ziel.read_text(encoding="utf-8")) if ziel.exists() else None) or {"quellen": {}}
    heute, neu, gelesen = date.today().isoformat(), 0, 0
    for z in zeilen:
        if z["source_key"] in daten["quellen"].get(z["quelle_key"], {}):
            continue
        gw = woerter(z["gebiet_name"]) | woerter(z["gebiet"].replace("-", " "))
        treffer: dict[str, tuple[float, str]] = {}
        for a in areas:
            if not gw & woerter(a["titel"]):
                continue
            for tid, name in a["loipen"]:
                wert = osm.name_wert(z["name"], [name], z["gebiet_name"])
                if wert >= osm.NAME_MIN and zahlen_passen(z["name"], name):
                    treffer[tid] = (wert, name)
        if not treffer:
            continue
        bester = max(w for w, _ in treffer.values())
        beste = [t for t, (w, _) in treffer.items() if w == bester]
        punkte = []
        for tid in beste[:3]:
            html = lies(f"{BASIS}trails/{tid}")
            time.sleep(ABSTAND_S)
            gelesen += 1
            p = koordinate_aus_seite(html) if html else None
            if p and osm.km(p, (z["gebiet_lat"], z["gebiet_lon"])) <= UMKREIS_KM:
                punkte.append((p, tid))
        if not punkte or any(osm.km(punkte[0][0], q[0]) > 1.0 for q in punkte[1:]):
            continue  # nichts Brauchbares oder mehrere verschieden gelegene Treffer: nicht raten
        (p, tid) = punkte[0]
        daten["quellen"].setdefault(z["quelle_key"], {})[z["source_key"]] = {
            "lat": p[0], "lon": p[1], "url": f"{BASIS}trails/{tid}", "geprueft_am": heute}
        neu += 1
        log.info("%s -> %s (Seite %s)", z["name"], p, tid)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text("# D28 AK 12: nur Testseite, siehe loipen/lage_loipe_it.py. Erzeugt von scripts/lage_loipe_it.py.\n"
                        + yaml.safe_dump(daten, allow_unicode=True, sort_keys=True), encoding="utf-8")
    # Derselbe Punkt bei verschiedenen Loipen einer Quelle ist eher ein gemeinsamer Ort (Dorf, Parkplatz) als der Start:
    # verwerfen (Klassisch/Skating derselben Loipe teilen sich legitim einen Punkt)
    namen = {(z["quelle_key"], z["source_key"]): suchname(z["name"]).lower() for z in zeilen}
    je_punkt: dict[tuple, list] = {}
    for q, eintraege in daten["quellen"].items():
        for k, e in eintraege.items():
            je_punkt.setdefault((q, e["lat"], e["lon"]), []).append(k)
    for (q, _, _), keys in je_punkt.items():
        if len({namen.get((q, k), k) for k in keys}) > 1:
            for k in keys:
                del daten["quellen"][q][k]
            neu -= len(keys)
            log.warning("%d verschiedene Loipen von %s mit demselben Punkt verworfen", len(keys), q)
    daten["quellen"] = {q: e for q, e in daten["quellen"].items() if e}
    if neu or ziel.exists():
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text("# D28 AK 12: nur Testseite, siehe loipen/lage_loipe_it.py. Erzeugt von scripts/lage_loipe_it.py.\n"
                        + yaml.safe_dump(daten, allow_unicode=True, sort_keys=True), encoding="utf-8")
    print(f"{gelesen} Loipenseiten gelesen, {neu} Startpunkte")
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("gebiete")
    a.add_argument("--ids", required=True, help="Datei mit Gebietsnummern aus der Sitemap (loipe.it/sitemap.xml)")
    a.add_argument("--ausgabe", required=True)
    b = sub.add_parser("zuordnen")
    b.add_argument("--luecken", required=True)
    b.add_argument("--gebiete", required=True)
    args = ap.parse_args()
    return gebiete_lesen(args) if args.cmd == "gebiete" else zuordnen(args)


if __name__ == "__main__":
    sys.exit(main())
