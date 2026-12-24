"""Toiletten an Parkplaetzen (OpenStreetMap, ODbL): config/osm-toiletten.yaml, erzeugt von scripts/osm_toiletten.py.

Gezeigt wird nur, was belegt ist: die naechste Toilette im Umkreis TOILETTE_NAH_M um den Parkplatz, mit Entfernung,
Gebuehr (nur wenn OSM sie nennt) und Hinweis "nur fuer Gaeste". Keine Schaetzung."""

from pathlib import Path

from loipen import osm

TOILETTE_NAH_M = 500


def lade(config_dir: Path) -> list[dict]:
    import yaml

    pfad = Path(config_dir) / "osm-toiletten.yaml"
    if not pfad.is_file():
        return []
    return (yaml.safe_load(pfad.read_text(encoding="utf-8")) or {}).get("toiletten") or []


def naechste(lat: float | None, lon: float | None, toiletten: list[dict]) -> dict | None:
    """Naechste Toilette bis TOILETTE_NAH_M; Gleichstand entscheidet die OSM-Id (stabile Ausgabe)."""
    if lat is None or lon is None:
        return None
    nah = [t for t in toiletten if abs(t["lat"] - lat) < 0.006 and abs(t["lon"] - lon) < 0.009]  # grober Vorfilter (ca. 650 m)
    best = min(((osm.km((lat, lon), (t["lat"], t["lon"])) * 1000, t["osm"], t) for t in nah), default=None)
    if not best or best[0] > TOILETTE_NAH_M:
        return None
    m, _, t = best
    erg = {"entfernung_m": max(10, int(round(m, -1)))}
    for k_in, k_out in (("gebuehr", "gebuehr"), ("nur_gaeste", "nur_gaeste"), ("rollstuhl", "rollstuhl")):
        if k_in in t:
            erg[k_out] = t[k_in]
    erg["osm"] = f"https://www.openstreetmap.org/{t['osm']}"
    return erg
