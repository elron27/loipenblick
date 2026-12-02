"""Inventur aller Loipen in OpenStreetMap fuer Bayern und Baden-Wuerttemberg (Regeln: loipen/inventur.py).

Laeuft im Workflow "Inventur" auf einem GitHub-Runner (osmium-tool, Geofabrik bzw. Spiegel wie osm_auszug.py):

    python scripts/osm_inventur.py [--land bayern] [--land baden-wuerttemberg] [--arbeitsordner .inventur]

Ergebnis: docs/inventur-loipen.md (Tabelle je Landkreis) und docs/inventur/<land>.json (alle Netze mit Lage).
"""

import argparse
import json
import logging
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import osm_auszug  # noqa: E402
from loipen.inventur import als_markdown, bewerten, lies_kreise, lies_orte, lies_wege  # noqa: E402

LAENDER = {"bayern": "Bayern", "baden-wuerttemberg": "Baden-Württemberg"}
log = logging.getLogger("osm_inventur")


def sh(*befehl: str) -> None:
    log.info("$ %s", " ".join(befehl))
    subprocess.run(befehl, check=True)


def exportiere(pbf: Path, ausdruck: str, name: str, ordner: Path, extra: tuple[str, ...] = ()) -> str:
    gefiltert = ordner / f"{name}.osm.pbf"
    sh("osmium", "tags-filter", "--overwrite", "-o", str(gefiltert), str(pbf), ausdruck)
    geojson = ordner / f"{name}.geojson"
    sh("osmium", "export", "--overwrite", "-f", "geojsonseq", *extra, "-o", str(geojson), str(gefiltert))
    return geojson.read_text(encoding="utf-8")


def lade(land: str, ordner: Path) -> Path:
    pbf = ordner / f"{land}.osm.pbf"
    if pbf.exists():
        return pbf
    # Geofabrik war vom Runner aus oft nicht erreichbar: zusaetzlich der GWDG-Spiegel von Geofabrik
    gwdg = f"https://ftp5.gwdg.de/pub/misc/openstreetmap/download.geofabrik.de/{land}-latest.osm.pbf"
    for url in [*osm_auszug.AUSZUEGE[land], gwdg]:
        if isinstance(url, tuple):
            url = osm_auszug._aus_verzeichnis(*url)
            if not url:
                continue
        try:
            sh("curl", "-4", "-sSfL", "--retry", "3", "--connect-timeout", "30", "-o", str(pbf), url)
            return pbf
        except subprocess.CalledProcessError:
            pbf.unlink(missing_ok=True)
    raise RuntimeError(f"Auszug {land} von keinem Server erhaeltlich")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--land", action="append", choices=list(LAENDER))
    ap.add_argument("--arbeitsordner", type=Path, default=Path(".inventur"))
    ap.add_argument("--ausgabe", type=Path, default=ROOT / "docs" / "inventur-loipen.md")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args.arbeitsordner.mkdir(parents=True, exist_ok=True)
    gebiete = yaml.safe_load((ROOT / "config" / "gebiete.yaml").read_text(encoding="utf-8"))["gebiete"]
    teile = [f"# Inventur der Loipen in OpenStreetMap (Stand {date.today().strftime('%d.%m.%Y')})", "",
             "Quelle: OpenStreetMap-Auszüge von Geofabrik (Wege mit `piste:type=nordic`), © OpenStreetMap-Mitwirkende (ODbL). "
             "Erzeugt mit `scripts/osm_inventur.py`, Regeln in `loipen/inventur.py`. Eine Loipe in OSM ist keine "
             "Zusage, dass sie gespurt wird: viele sind alte oder private Spuren. Die Zahlen messen, wo Loipen "
             "*liegen* und wir *nichts* haben, nicht, wo ein Status online ist.", ""]
    (ROOT / "docs" / "inventur").mkdir(exist_ok=True)
    for land in args.land or list(LAENDER):
        pbf = lade(land, args.arbeitsordner)
        wege = lies_wege(exportiere(pbf, "w/piste:type=nordic", f"{land}-loipen", args.arbeitsordner))
        orte = lies_orte(exportiere(pbf, "n/place=city,town,village,hamlet,suburb", f"{land}-orte", args.arbeitsordner))
        kreise = lies_kreise(exportiere(pbf, "r/admin_level=6", f"{land}-kreise", args.arbeitsordner,
                                        ("--geometry-types=polygon",)))
        log.info("%s: %d Wege, %d Orte, %d Landkreise", land, len(wege), len(orte), len(kreise))
        eigene = [g for g in gebiete if g.get("lat") is not None]
        netze = bewerten(wege, orte, kreise, eigene)
        try:  # Hoehe der Netzmitte aus dem Copernicus-Hoehenmodell (wie scripts/hoehe_dem.py), auf 10 m gerundet
            from hoehe_dem import Hoehenmodell
            for n, h in zip(netze, Hoehenmodell().hoehen([(n["lat"], n["lon"]) for n in netze])):
                n["hoehe_m"] = round(h / 10) * 10 if h is not None else None
        except Exception as e:  # noqa: BLE001 - ohne Hoehe bleibt die Inventur gueltig
            log.warning("Hoehen nicht lesbar: %s", e)
        (ROOT / "docs" / "inventur" / f"{land}.json").write_text(
            json.dumps(netze, ensure_ascii=False, indent=0), encoding="utf-8")
        teile.append(als_markdown(LAENDER[land], netze, f"{len(wege)} Wege, {len(kreise)} Landkreise/kreisfreie Städte im Auszug."))
    args.ausgabe.write_text("\n".join(teile), encoding="utf-8")
    print("\n".join(teile))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
