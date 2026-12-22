"""D28 AK 9: Angaben aus OpenStreetMap entlang der bekannten Strecke (loipen/osmverlauf.py). Mock: erfundene Wege."""

import pytest

from loipen.osmverlauf import Raster, parkplaetze_an, wege_raster, werte_auf_der_strecke

STRECKE = [[47.0, 11.0], [47.02, 11.0]]   # gut 2 km nach Norden


def weg(nr: int, von: float, bis: float, lon: float = 11.0, **tags) -> dict:
    return {"id": f"way/{nr}", "tags": {"piste:type": "nordic", **tags}, "linie": [[von, lon], [bis, lon]]}


@pytest.mark.req("D28", ak=[9])
def test_d28_werte_nur_von_wegen_auf_der_strecke():
    raster = wege_raster([weg(1, 47.0, 47.015, grooming="classic", lit="no"), weg(2, 47.0, 47.02, lon=11.002, grooming="skating")])
    e = werte_auf_der_strecke(STRECKE, raster)
    assert (e["technik"], e["nachtloipe"]) == ("klassisch", False) and "schwierigkeit" not in e
    assert e["url"].endswith("/way/1") and set(e["hinweise"]) == {"technik", "nachtloipe"}


@pytest.mark.req("D28", ak=[9])
def test_d28_zu_wenig_deckung_oder_widerspruch_bleibt_leer():
    assert werte_auf_der_strecke(STRECKE, wege_raster([weg(1, 47.0, 47.008, grooming="classic")])) == {}
    streit = [weg(1, 47.0, 47.01, difficulty="easy"), weg(2, 47.01, 47.02, difficulty="advanced")]
    assert werte_auf_der_strecke(STRECKE, wege_raster(streit)) == {}


@pytest.mark.req("D28", ak=[9])
def test_d28_parkplatz_am_start_vor_parkplatz_an_der_strecke():
    def raster(*plaetze):
        r = Raster()
        for i, (lat, lon, name) in enumerate(plaetze):
            r.lege((lat, lon), {"id": f"node/{i}", "lat": lat, "lon": lon, "name": name})
        return r
    am_start, am_weg, fern = (47.001, 11.001, "Start"), (47.015, 11.002, "Weg"), (47.015, 11.02, "Fern")
    assert [p["name"] for _, p in parkplaetze_an([STRECKE], None, raster(am_start, am_weg, fern))] == ["Start"]
    assert [p["name"] for _, p in parkplaetze_an([STRECKE], None, raster(am_weg, fern))] == ["Weg"]
    assert parkplaetze_an([], None, raster(am_start)) == []
