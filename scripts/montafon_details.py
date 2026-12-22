"""P62: Start, Strecke, Beleuchtung und Technik der Montafon-Loipen aus den Detailseiten -> config/stammdaten/montafon.yaml.

    python scripts/montafon_details.py [--ordner .montafon] [--stand 2026-12-22]

Liest die Loipenliste (Karten des Adapters montafon), je Loipe die Detailseite und deren GPX-Datei. Schon geladene Dateien in
--ordner werden nicht noch einmal geholt. HoeflicherFetcher prueft robots.txt und haelt Abstand. Die Parkhinweise stehen in der
Ausgabe; benannte Parkplaetze gehoeren mit Beleg nach config/loipenfelder/gebiete/montafon-*.yaml.
"""

import argparse
import logging
import os
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loipen.adapters.montafon import MontafonAdapter  # noqa: E402
from loipen.fetcher import HoeflicherFetcher  # noqa: E402
from loipen.gpx import lies_gpx  # noqa: E402
from loipen.konfig import lade_yaml  # noqa: E402
from loipen.montafon_text import lies_detail  # noqa: E402

ZIEL = ROOT / "config" / "stammdaten" / "montafon.yaml"
KOPF = ("# P62: Start, Strecke, Beleuchtung der Montafon-Loipen aus den Detailseiten von montafon.at (Montafon Tourismus),\n"
        "# erzeugt von scripts/montafon_details.py. Nicht von Hand aendern.\n")
MINDESTENS = 30   # von 37 Loipen; darunter ist der Abruf gescheitert
KEIN_LICHT = "montafon.at nennt eine Beleuchtung nur bei der Rifabecken Runde und der Dorfloipe Silbertal"


def eintrag(detail: dict, gpx: str, url: str, stand: str) -> dict:
    """Stammdaten einer Loipe. Die Detailseiten sind gleich aufgebaut und nennen Beleuchtung dort, wo es sie gibt: sonst "nein" mit Hinweis."""
    verlauf = lies_gpx(gpx)
    werte: dict = {"nachtloipe": bool(detail["nachtloipe"])}
    hinweise = {} if detail["nachtloipe"] else {"nachtloipe": KEIN_LICHT}
    if detail["technik"]:
        werte["technik"] = detail["technik"]
        hinweise["technik"] = "hauptsächlich klassisch gespurt, Teilstücke auch für Skating"
    if len(verlauf) >= 2:
        werte |= {"lat": verlauf[0][0], "lon": verlauf[0][1], "verlauf": verlauf}
    if hinweise:
        werte["hinweise"] = hinweise
    return {**werte, "url": url, "geprueft_am": stand}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ordner", type=Path, default=Path(".montafon"))
    ap.add_argument("--stand", default=date.today().isoformat())
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)
    a.ordner.mkdir(parents=True, exist_ok=True)
    q = next(q for q in lade_yaml(ROOT / "config" / "sources.yaml")["quellen"] if q["key"] == "montafon")
    ua = os.environ.get("LOIPEN_USER_AGENT") or "LoipenBot/0.1 (+https://github.com/elron27/loipenblick)"
    fetcher = HoeflicherFetcher(ua, delay_s=max(2.0, float(os.environ.get("LOIPEN_REQUEST_DELAY_S", "2"))))

    def hole(url: str, datei: Path) -> str:
        if not datei.exists():
            datei.write_text(fetcher.get(url), encoding="utf-8")
        return datei.read_text(encoding="utf-8")

    eintraege = {}
    try:
        for d in MontafonAdapter().run(q["base_url"], q["config"], fetcher).loipen:
            nummer = re.search(r"_vc(\d+)$", d.source_url)
            if not nummer:
                print(f"ohne Detailseite: {d.name}")
                continue
            detail = lies_detail(hole(d.source_url, a.ordner / f"{nummer.group(1)}.html"))
            gpx = hole(f"{q['base_url'].rstrip('/')}/de/gpx/{nummer.group(1)}", a.ordner / f"{nummer.group(1)}.gpx") if detail["gpx"] else ""
            eintraege[d.source_key] = eintrag(detail, gpx, d.source_url, a.stand)
            print(f"{d.name} | Start: {detail['startpunkt']} | Parken: {detail['parken']}")
    finally:
        fetcher.close()
    if len(eintraege) < MINDESTENS:
        print(f"nur {len(eintraege)} Loipen gelesen, {ZIEL.name} bleibt unveraendert (Seitenaufbau geaendert?)")
        return 1
    ZIEL.write_text(KOPF + yaml.safe_dump({"herkunft": "quelle", "quellen": {"montafon": dict(sorted(eintraege.items()))}},
                                          allow_unicode=True, sort_keys=False, default_flow_style=None, width=150), encoding="utf-8")
    print(f"{len(eintraege)} Loipen -> {ZIEL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
