"""D28: Ableitungen aus der Strecke, Gebiets-Parkplaetze aus dem OSM-Auszug, Kernfelder aus gepflegten Stammdaten."""

from types import SimpleNamespace

import pytest

from loipen.generator.daten import _parken



def test_d40_gebietsparkplaetze_als_rueckfall_ehrlich_gekennzeichnet():
    gebiet = SimpleNamespace(parkplaetze=[])
    auszug = [{"name": None, "lat": 47.1, "lon": 11.1, "gebuehr_text": None, "fuss_min": 5},
              {"name": "P Tal", "lat": 47.1, "lon": 11.2, "gebuehr_text": "kostenlos laut OpenStreetMap", "fuss_min": 2}]
    p = _parken({"lat": None, "lon": None}, None, gebiet, [], auszug)
    assert [x["name"] for x in p] == ["P Tal", "Parkplatz im Gebiet"]
    assert p[0]["im_gebiet"] and p[0]["quelle"] == "OpenStreetMap" and p[0]["fuss_min"] == 2
    assert _parken({"lat": None, "lon": None}, None, gebiet, [], None) == []


def test_d40_parkplatz_am_start_geht_dem_gebietsrueckfall_vor():
    gebiet = SimpleNamespace(parkplaetze=[])
    nah = {"id": "node/1", "name": "Am Start", "lat": 47.1, "lon": 11.1, "gebuehr_text": None}
    p = _parken({"lat": 47.1001, "lon": 11.1}, None, gebiet, [nah],
                [{"name": "anderer", "lat": 47.2, "lon": 11.2, "fuss_min": 1}])
    assert [x["name"] for x in p] == ["Am Start"] and "im_gebiet" not in p[0]


@pytest.mark.req("D28", ak=[1])
def test_d28_handparkplatz_mit_gebuehr_unbekannt_gilt_als_ohne_angabe():
    p = SimpleNamespace(name="P1", lat=47.0, lon=11.0, gebuehr_eur_tag=None, gebuehr_text="unbekannt", quelle_url=None,
                        koordinate_geschaetzt=False)
    assert _parken({"lat": None, "lon": None}, None, SimpleNamespace(parkplaetze=[p]), [], None)[0]["gebuehr_text"] is None
