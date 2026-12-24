"""Stammdaten der Loipen in Oberoesterreich (P82): Laenge, Schwierigkeit, Technik und Start aus den Tourenseiten.

    python scripts/oberoesterreich_loipen.py --ordner <leerer Ordner>

Liest die Loipengebiete aus config/sources.yaml (Quelle oberoesterreich), ruft je Loipe einmal
/oesterreich-tour/detail/<id>/ ab (5 s Abstand laut robots.txt) und schreibt config/oberoesterreich-loipen.yaml. Seiten im
Ordner <id>.html werden nicht erneut geholt. Nur Zahlen und feste Woerter, keine Beschreibungen, Bilder oder Strecken.
Einmal je Saison reicht.
"""

import argparse
import re
import sys
from pathlib import Path

import yaml
from parsel import Selector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loipen.adapters.normalisierung import normiere_schwierigkeit, parse_zahl  # noqa: E402
from loipen.adapters.oberoesterreich import STAMMDATEN, loipenliste  # noqa: E402
from loipen.adapters.salzburgerland_orte import technik  # noqa: E402
from loipen.konfig import CONFIG_DIR, lade_yaml  # noqa: E402
from loipen.models import Schwierigkeit, Technik  # noqa: E402

KOPF = """# Stammdaten der Loipen in Oberoesterreich (P82), erzeugt von scripts/oberoesterreich_loipen.py aus den Tourenseiten von
# oberoesterreich.at. Nur Einzelangaben: km, Schwierigkeit, Technik, Start. Nicht von Hand aendern.
"""


def lies_tour(html: str) -> dict:
    """Laenge, Schwierigkeit, Technik und Start einer Tourenseite; was fehlt, fehlt."""
    zeilen = [re.sub(r"\s+", " ", t).strip() for t in Selector(html).xpath("//body//text()[not(ancestor::script or ancestor::style)]").getall()]
    zeilen = [z for z in zeilen if z]

    def wert(name: str) -> str | None:
        return next((zeilen[i + 1] for i, z in enumerate(zeilen[:-1]) if z == name), None)

    tour: dict = {}
    km = parse_zahl(wert("Länge:"))
    if km:
        tour["km"] = km
    stufe, bekannt = normiere_schwierigkeit(wert("Schwierigkeit:"))
    if bekannt and stufe != Schwierigkeit.UNBEKANNT:
        tour["schwierigkeit"] = stufe.value
    art = next((z for z in zeilen if z.startswith("Loipenart:")), "")
    stil = technik(art.replace("klassischer", "klassisch"))
    if stil != Technik.UNBEKANNT:
        tour["technik"] = stil.value
    geo = re.search(r'"geo":\{"@type":"GeoCoordinates","longitude":"([\d.]+)","latitude":"([\d.]+)"', html)
    if geo:
        tour["lat"], tour["lon"] = round(float(geo[2]), 5), round(float(geo[1]), 5)
    return tour


def main() -> int:
    from loipen.config import get_settings
    from loipen.fetcher import HoeflicherFetcher

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--ordner", type=Path, required=True, help="Zwischenspeicher fuer die abgerufenen Seiten")
    ordner = p.parse_args().ordner
    ordner.mkdir(parents=True, exist_ok=True)
    quelle = next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == "oberoesterreich")
    holen = HoeflicherFetcher(get_settings().user_agent, delay_s=5.0)

    def seite(datei: Path, url: str) -> str:
        if not datei.exists():
            datei.write_text(holen.get(url), encoding="utf-8")
        return datei.read_text(encoding="utf-8")

    loipen = {}
    for ort in quelle["config"]["orte"]:
        nummer = ort["pfad"].split("/")[0]
        html = seite(ordner / f"poi-{nummer}.html", f"{quelle['base_url']}/oesterreich-poi/detail/{ort['pfad']}.html")
        for e in loipenliste(Selector(html)):
            if e["id"] not in loipen and (tour := lies_tour(seite(ordner / f"{e['id']}.html", e["url"]))):
                loipen[e["id"]] = tour
    text = KOPF + yaml.safe_dump({"loipen": dict(sorted(loipen.items()))}, allow_unicode=True, sort_keys=False)
    (CONFIG_DIR / STAMMDATEN).write_text(text, encoding="utf-8")
    print(f"{len(loipen)} Loipen geschrieben")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
