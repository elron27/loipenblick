"""D28: Detailseiten aller tirol.at-Loipen einmal lesen und als Stammdaten ablegen.

Der Worker liest je Lauf nur 40 Detailseiten (gut 6 Tage fuer alle). Dieses Skript holt alle auf einmal, damit
Laenge, Schwierigkeit, Technik, Rundkurs und Beleuchtung sofort im Repo stehen (config/stammdaten/tirolat.yaml,
Herkunft "quelle", Quelle: tirol.at, Freigabe vom 23.11.2026). Nur Fakten, keine Beschreibungstexte.
Laeuft im Workflow "Stammdaten" (Auftrag "tirolat") auf einem GitHub-Runner, weil die Cloud-Umgebung tirol.at
nicht erreicht. Mit HoeflicherFetcher (robots.txt, mindestens 5 s Abstand, P7), rund 1 Stunde.

    python scripts/tirolat_details.py [--max 50]
"""

import argparse
import json
import logging
import os
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen.adapters.tirolat import TirolAtAdapter  # noqa: E402
from loipen.fetcher import HoeflicherFetcher  # noqa: E402
from loipen.konfig import lade_yaml  # noqa: E402

ZIEL = ROOT / "config" / "stammdaten" / "tirolat.yaml"
# Plan Datenluecken Stufe 2: Streckenverlauf aus der Karte der Detailseite (Polylinie), je Loipe hoechstens 120 Punkte
ZIEL_VERLAUF = ROOT / "config" / "stammdaten" / "tirolat-verlauf.json"
KOPF = (
    "# D28/D21: Stammdaten der tirol.at-Loipen aus Liste und Detailseiten, erzeugt von scripts/tirolat_details.py.\n"
    "# Quelle: tirol.at (Tirol Werbung, Freigabe 23.11.2026). Nur Fakten. Von Hand nicht aendern:\n"
    "# Handangaben gehoeren nach config/stammdaten/hand.yaml (sie gehen vor, D21 AK 3).\n"
)
log = logging.getLogger("tirolat_details")


def baue_config() -> tuple[dict, str]:
    q = next(q for q in lade_yaml(ROOT / "config" / "sources.yaml")["quellen"] if q["key"] == "tirol")
    gebiete = lade_yaml(ROOT / "config" / "gebiete.yaml")
    config = dict(q["config"])
    config["gebiet_punkte"] = {g["slug"]: [g["lat"], g["lon"]] for g in gebiete["gebiete"]
                               if g["slug"] in config["gebiete"] and g.get("lat") is not None}
    config["details_pro_lauf"] = 100000  # alle Detailseiten
    return config, q["base_url"]


def eintrag(d, heute: str) -> dict:
    w = {"laenge_km": d.laenge_km, "rundkurs": d.rundkurs, "nachtloipe": d.nachtloipe}
    if d.schwierigkeit.value != "unbekannt":
        w["schwierigkeit"] = d.schwierigkeit.value
    if d.technik.value != "unbekannt":
        w["technik"] = d.technik.value
    w.update(d.stammdaten or {})
    w = {k: v for k, v in w.items() if v is not None}
    return {**w, "url": d.source_url, "geprueft_am": heute} if w else {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=0, help="nur so viele Loipen schreiben (Test)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    config, base = baue_config()
    ua = os.environ.get("LOIPEN_USER_AGENT") or "LoipenBot/0.1 (+https://github.com/elron27/loipenblick)"
    fetcher = HoeflicherFetcher(ua, delay_s=max(5.0, float(os.environ.get("LOIPEN_REQUEST_DELAY_S", "5"))))
    try:
        ergebnis = TirolAtAdapter().run(base, config, fetcher)
    finally:
        fetcher.close()
    heute = date.today().isoformat()
    loipen = {}
    for d in ergebnis.loipen:
        e = eintrag(d, heute)
        if e:
            loipen[d.source_key] = dict(sorted(e.items()))
    if args.max:
        loipen = dict(list(loipen.items())[: args.max])
    elif ZIEL.exists():
        # Loipen, deren Detailseite diesmal fehlte (Lauf 19: 38 von 606), behalten ihre Angaben vom letzten Lauf
        alt = ((lade_yaml(ZIEL).get("quellen") or {}).get("tirol") or {})
        behalten = {k: v for k, v in alt.items() if k not in loipen}
        log.info("%d Loipen vom letzten Lauf behalten", len(behalten))
        loipen.update(behalten)
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(KOPF + yaml.safe_dump({"herkunft": "quelle", "quellen": {"tirol": dict(sorted(loipen.items()))}},
                                           allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
    verlaeufe = {d.source_key: [list(p) for p in d.verlauf] for d in ergebnis.loipen if d.verlauf}
    if args.max:
        verlaeufe = {k: v for k, v in verlaeufe.items() if k in loipen}
    elif ZIEL_VERLAUF.exists():
        for k, v in json.loads(ZIEL_VERLAUF.read_text(encoding="utf-8")).get("verlaeufe", {}).items():
            verlaeufe.setdefault(k, v)   # Detailseite diesmal nicht gelesen: Verlauf vom letzten Lauf
    ZIEL_VERLAUF.write_text(json.dumps({
        "hinweis": "Streckenverlauf der tirol.at-Loipen (Polylinie der Detailseite, [lat, lon]), erzeugt von "
                   "scripts/tirolat_details.py. Quelle: tirol.at (Tirol Werbung, Freigabe 23.11.2026). Nicht von Hand aendern.",
        "geprueft_am": heute, "verlaeufe": dict(sorted(verlaeufe.items()))}, separators=(",", ":")) + "\n",
        encoding="utf-8")
    for w in ergebnis.warnungen:
        log.warning(w)
    log.info("%d Loipen gefunden, %d mit Stammdaten, %d mit Verlauf, %d Warnungen", len(ergebnis.loipen), len(loipen),
             len(verlaeufe), len(ergebnis.warnungen))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
