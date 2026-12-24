"""D28 AK 11: Eine Loipe mit Streckenverlauf, aber ohne eigene Koordinate, bekommt den ersten Punkt der Strecke als Start."""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen import generator
from loipen.models import Gebiet, Loipe, Quelle, Region

JETZT = datetime(2026, 12, 24, 12, 0, tzinfo=ZoneInfo("Europe/Berlin"))
STRECKE = {"type": "LineString", "coordinates": [[8.1, 47.9], [8.2, 48.0]]}  # GeoJSON: lon, lat


@pytest.mark.req("D28", ak=11)
def test_start_der_loipe_aus_eigenem_streckenverlauf(session, tmp_path):
    region = Region(slug="testtal", name="Testtal", land="DE", bundesland="Bayern")
    session.add(region)
    session.flush()
    g = Gebiet(slug="testdorf", name="Testdorf", region_id=region.id, tourist_url="https://example.org",
               lat=47.5, lon=11.5)
    q = Quelle(key="portal", name="Testportal", base_url="https://example.org", adapter="x", enabled=True,
               config={"rang": 1})
    session.add_all([g, q])
    session.flush()
    for key, name, lat, lon, v in (("a", "Mit Strecke", None, None, STRECKE),
                                   ("b", "Eigene Lage", 47.6, 11.6, STRECKE),
                                   ("c", "Nichts", None, None, None)):
        session.add(Loipe(quelle_id=q.id, gebiet_id=g.id, source_key=key, name=name, lat=lat, lon=lon, verlauf=v,
                          source_url="https://example.org/" + key))
    session.flush()
    session.expire_all()
    generator.erzeuge(session, tmp_path, JETZT)
    index = json.loads((tmp_path / "daten.json").read_text(encoding="utf-8"))
    r = next(r for r in index["regionen"] if r["slug"] == "testtal")
    daten = json.loads((tmp_path / r["datei"]).read_text(encoding="utf-8"))
    loipen = {l["name"]: l for gg in daten["gebiete"] for l in gg["loipen"]}
    assert (loipen["Mit Strecke"]["lat"], loipen["Mit Strecke"]["lon"]) == (47.9, 8.1)
    assert loipen["Mit Strecke"]["lage_von"] == "Testportal"
    assert (loipen["Eigene Lage"]["lat"], loipen["Eigene Lage"]["lon"]) == (47.6, 11.6)  # Quelle geht vor
    assert loipen["Nichts"]["lat"] is None  # keine Schaetzung aus dem Gebiet
