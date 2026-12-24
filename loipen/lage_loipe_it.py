"""D28 AK 12: Startpunkte, die nur loipe.it nennt (Stefan 24.12.2026: nur fuer vorhandene Loipen, nur Testseite).

config/stammdaten/loipe-it-lage.yaml: {quellen: {<quelle_key>: {<source_key>: {lat, lon, url, geprueft_am}}}}.
Nur Fakten (eine Koordinate je Loipe), keine Texte, Bilder oder Berichte. Die Werte erscheinen nie auf der oeffentlichen Seite
(Erlaubnis liegt nicht vor, wie eine Quelle unter nur_test) und fuellen nur Loipen, die sonst keine Lage haben.
"""

from pathlib import Path

import yaml

DATEI = "loipe-it-lage.yaml"
QUELLE = "loipe.it (nur Test)"


def lade(config_dir: Path) -> dict[tuple[str, str], tuple[float, float]]:
    datei = Path(config_dir) / "stammdaten" / DATEI
    if not datei.exists():
        return {}
    d = yaml.safe_load(datei.read_text(encoding="utf-8")) or {}
    return {(q, str(k)): (float(e["lat"]), float(e["lon"]))
            for q, eintraege in (d.get("quellen") or {}).items() for k, e in eintraege.items()}
