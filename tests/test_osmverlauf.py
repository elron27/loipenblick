"""D28 AK 9: Angaben aus OpenStreetMap entlang der bekannten Strecke (loipen/osmverlauf.py). Mock: erfundene Wege."""

import pytest

from loipen.osmverlauf import Raster, parkplaetze_an, wege_raster, werte_auf_der_strecke

STRECKE = [[47.0, 11.0], [47.02, 11.0]]   # gut 2 km nach Norden


def weg(nr: int, von: float, bis: float, lon: float = 11.0, **tags) -> dict:
    return {"id": f"way/{nr}", "tags": {"piste:type": "nordic", **tags}, "linie": [[von, lon], [bis, lon]]}


@pytest.mark.req("D28", ak=[9])
def test_d28_werte_nur_von_wegen_auf_der_strecke():
    raster = wege_raster([weg(1, 47.0, 47.015, grooming="classic", lit="no"), weg(2, 47.0, 47.02, lon=11.002, grooming="skating")])
    e = werte_auf_der_strecke([STRECKE], raster)
    assert (e["technik"], e["nachtloipe"]) == ("klassisch", False) and "schwierigkeit" not in e
    assert e["url"].endswith("/way/1") and set(e["hinweise"]) == {"technik", "nachtloipe"}


@pytest.mark.req("D28", ak=[9])
def test_d28_zu_wenig_deckung_oder_widerspruch_bleibt_leer():
    assert werte_auf_der_strecke([STRECKE], wege_raster([weg(1, 47.0, 47.008, grooming="classic")])) == {}
    streit = [weg(1, 47.0, 47.01, difficulty="easy"), weg(2, 47.01, 47.02, difficulty="advanced")]
    assert werte_auf_der_strecke([STRECKE], wege_raster(streit)) == {}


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


@pytest.mark.req("D28", ak=[9])
def test_d28_luecke_zwischen_zwei_teilstrecken_zaehlt_nicht():
    """Der Weg liegt nur in der Luecke zwischen den Teilstuecken und darf nichts ueber die Loipe sagen."""
    teile = [[[47.0, 11.0], [47.002, 11.0]], [[47.02, 11.0], [47.022, 11.0]]]
    assert werte_auf_der_strecke(teile, wege_raster([weg(1, 47.003, 47.019, grooming="skating")])) == {}


@pytest.mark.req("D28", ak=[9])
def test_d28_neuer_osm_auszug_behaelt_parkplaetze_entlang_der_strecke(tmp_path):
    from scripts.osm_auszug import behalte_strecken_parkplaetze
    datei = tmp_path / "x.yaml"
    datei.write_text("gebiete:\n  a:\n    parkplaetze:\n    - {name: Alt, lat: 47.0, lon: 11.0}\n"
                     "    - {name: Weg, lat: 47.1, lon: 11.0, herkunft: osm}\n    - {name: Doppelt, lat: 47.2, lon: 11.0, herkunft: osm}\n")
    ergebnis = {"a": {"parkplaetze": [{"name": "Neu", "lat": 47.2, "lon": 11.0}]}}
    behalte_strecken_parkplaetze(datei, ergebnis)
    assert [p["name"] for p in ergebnis["a"]["parkplaetze"]] == ["Neu", "Weg"]


@pytest.mark.req("P48", ak=8)
@pytest.mark.parametrize("satz,erwartet", [
    ("Die Loipe ist von 17 bis 21 Uhr beleuchtet.", True), ("Keine der Loipen ist beleuchtet.", False),
    ("Die Loipe ist nicht abends beleuchtet.", False), ("Sie ist nicht mit Flutlicht ausgestattet.", False),
])
def test_p48_beleuchtung_verneint(satz, erwartet):
    from loipen.adapters.normalisierung import nennt_beleuchtung
    assert nennt_beleuchtung(satz) is erwartet


@pytest.mark.req("D28", ak=[1])
def test_d28_naechster_parkplatz_mit_gebuehrangabe():
    from loipen.osmverlauf import parkplatz_mit_gebuehr
    r = Raster()
    for i, (lat, geb) in enumerate([(47.001, None), (47.004, "kostenlos"), (47.008, "gebührenpflichtig"), (47.05, "kostenlos")]):
        r.lege((lat, 11.0), {"id": f"node/{i}", "lat": lat, "lon": 11.0, "gebuehr_text": geb})
    assert parkplatz_mit_gebuehr([], (47.0, 11.0), r)["id"] == "node/1"
    assert parkplatz_mit_gebuehr([[(47.0, 11.1), (47.01, 11.1)]], None, r) is None


def test_d28_gebuehr_geht_nie_an_den_nachbarparkplatz(tmp_path):
    """Regression: ein Platz mit eigener OSM-Nummer bekam die Gebuehr des Nachbarn, der keine 50 m entfernt liegt."""
    import sys
    from pathlib import Path

    import yaml

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    from osm_verlauf import ergaenze_parkplaetze

    datei = tmp_path / "r.yaml"
    platz = {"name": None, "lat": 47.0, "lon": 11.0, "gebuehr_text": None}
    datei.write_text(yaml.safe_dump({"gebiete": {
        "a": {"parkplaetze": [{**platz, "id": "way/1"}, {**platz, "id": "way/2"}]},
        "b": {"parkplaetze": [dict(platz)]}}}), encoding="utf-8")
    neu = {"way/2": {**platz, "gebuehr_text": "kostenlos laut OpenStreetMap"}, "way/3": {**platz, "gebuehr_text": "gebührenpflichtig laut OpenStreetMap"}}
    ergaenze_parkplaetze(datei, {"a": neu, "b": {"way/2": neu["way/2"]}}, "2026-12-22")
    g = yaml.safe_load(datei.read_text(encoding="utf-8"))["gebiete"]
    assert [(p["id"], p["gebuehr_text"]) for p in g["a"]["parkplaetze"]] == [
        ("way/1", None), ("way/2", "kostenlos laut OpenStreetMap"), ("way/3", "gebührenpflichtig laut OpenStreetMap")]
    assert len(g["b"]["parkplaetze"]) == 1 and g["b"]["parkplaetze"][0]["gebuehr_text"] == "kostenlos laut OpenStreetMap"


@pytest.mark.req("D28")
def test_overpass_ersetzt_den_europa_auszug_fuer_einzelne_quellen():
    from scripts import osm_verlauf as skript

    assert skript.kacheln([(47.375, 13.375)]) == {(947, 267)}  # Mitte einer Kachel: der Rand reicht nicht in die Nachbarn
    assert skript.kacheln([(47.351, 13.375)]) == {(946, 267), (947, 267)}  # am Suedrand kommt die Nachbarkachel dazu
    abfrage = skript.overpass_abfrage([(947, 267)])
    assert 'nwr["amenity"="parking"](47.35,13.35,47.40,13.40);' in abfrage
    assert 'way["piste:type"="nordic"](47.35,13.35,47.40,13.40);' in abfrage
    roh = skript.lies_overpass([
        {"type": "way", "id": 1, "center": {"lat": 47.36, "lon": 13.36}, "tags": {"amenity": "parking", "fee": "no", "surface": "asphalt"}},
        {"type": "way", "id": 1, "center": {"lat": 47.36, "lon": 13.36}, "tags": {"amenity": "parking", "fee": "no"}},
        {"type": "node", "id": 2, "lat": 47.37, "lon": 13.37, "tags": {"amenity": "parking", "name": "P1"}},
        {"type": "way", "id": 3, "tags": {"piste:type": "nordic", "lit": "yes"},
         "geometry": [{"lat": 47.36, "lon": 13.36}, {"lat": 47.37, "lon": 13.37}]},
        {"type": "way", "id": 4, "tags": {"piste:type": "nordic"}, "geometry": [{"lat": 47.36, "lon": 13.36}]},
    ])
    assert [(p["id"], p["tags"]) for p in roh["parkplaetze"]] == [
        ("way/1", {"amenity": "parking", "fee": "no"}), ("node/2", {"amenity": "parking", "name": "P1"})]
    assert [w["id"] for w in roh["wege"]] == ["way/3"] and roh["wege"][0]["linie"] == [[47.36, 13.36], [47.37, 13.37]]
    assert roh["orte"] == []
