"""D27: Datenluecken je Feld und Region aus einer erzeugten Seite."""

import json

import pytest

from loipen.datenluecken import als_markdown, lies_seite


def loipe(i, **kw):
    return {"id": i, "name": f"L{i}", "laenge_km": None, "schwierigkeit": "unbekannt", "technik": "unbekannt",
            "nachtloipe": None, "lat": None, "lon": None, "parken": [], "details": {}, **kw}


def gebiet(slug, loipen, **kw):
    return {"slug": slug, "name": slug.title(), "loipen": loipen, "loipengebuehr": {"eur": None, "text": None},
            "parkplaetze": [], "haltestellen": [], "webcams": [], "verleih": [], "hunde": None, "beleuchtet": [],
            "parken_gebiet": None, "schnee": {}, **kw}


@pytest.fixture
def seite(tmp_path):
    (tmp_path / "daten").mkdir()
    (tmp_path / "strecken").mkdir()
    regionen = [
        {"slug": "a", "name": "Region A", "land": "DE", "bundesland": "Bayern", "datei": "daten/a.json", "strecken": "strecken/a.json"},
        {"slug": "b", "name": "Region B", "land": "DE", "bundesland": "Baden-Württemberg", "datei": "daten/b.json", "strecken": "strecken/b.json"},
        {"slug": "c", "name": "Region C", "land": "AT", "bundesland": "Tirol", "datei": "daten/c.json", "strecken": "strecken/c.json"},
    ]
    (tmp_path / "daten.json").write_text(json.dumps({"erzeugt": "2026-12-02", "regionen": regionen}), encoding="utf-8")
    voll = loipe(1, laenge_km=5.0, schwierigkeit="leicht", technik="beides", nachtloipe=False, lat=47.0, lon=11.0,
                 parken=[{"name": "P"}], details={"hoehenmeter": 40, "dauer_min": 60, "merkmale": ["Kinderwagen"]})
    leer = loipe(2)
    gebiete_a = [gebiet("voll", [voll, leer], loipengebuehr={"eur": 0.0, "text": "kostenlos"},
                        parkplaetze=[{"name": "P", "geschaetzt": False}], haltestellen=[{"name": "H"}],
                        webcams=[{"name": "W"}], verleih=[{"name": "V"}], hunde={"erlaubt": True},
                        beleuchtet=[{"name": "N"}], schnee={"station_id": "1"}),
                implizit := gebiet("leer", [loipe(3)]), gebiet("ohne-loipen", [])]
    del implizit
    for slug, g in (("a", gebiete_a), ("b", [gebiet("bw", [loipe(4)])]), ("c", [gebiet("at", [loipe(5)])])):
        (tmp_path / "daten" / f"{slug}.json").write_text(json.dumps({"gebiete": g}), encoding="utf-8")
    (tmp_path / "strecken" / "a.json").write_text(json.dumps({"1": [[47.0, 11.0], [47.1, 11.1]]}), encoding="utf-8")
    return tmp_path


@pytest.mark.req("D27", ak=[1])
def test_d27_zaehlt_vorhandene_felder_je_loipe_und_gebiet(seite):
    b = lies_seite(seite)
    g = b.gesamt
    assert (g.loipen, g.gebiete) == (5, 4)  # Gebiet ohne Loipen zaehlt nicht
    assert {k: g.loipe[k] for k in ("laenge", "schwierigkeit", "technik", "nacht", "lage", "strecke", "hoehe", "dauer",
                                    "merkmale", "parken")} == {k: 1 for k in (
        "laenge", "schwierigkeit", "technik", "nacht", "lage", "strecke", "hoehe", "dauer", "merkmale", "parken")}
    assert g.gebiet["gebuehr"] == g.gebiet["webcam"] == g.gebiet["verleih"] == g.gebiet["hunde"] == 1
    assert g.gebiet["wetter"] == 1 and g.gebiet["beleuchtet"] == 1 and g.gebiet["parkplatz"] == 1


@pytest.mark.req("D27", ak=[2])
def test_d27_gruppiert_nach_land_bundesland_und_region(seite):
    b = lies_seite(seite)
    assert set(b.je_land) == {"DE", "AT"} and b.je_land["DE"].loipen == 4
    assert b.je_bundesland[("DE", "Baden-Württemberg")].loipen == 1
    assert b.je_region[("DE", "Bayern", "Region A")].gebiete == 2
    luecken = {g["slug"]: g for g in b.gebiete}
    assert luecken["voll"]["fehlt_gebiet"] == ["parkinfo"]
    assert "laenge" in luecken["voll"]["fehlt_loipe"] and "parken" in luecken["voll"]["fehlt_loipe"]


@pytest.mark.req("D27", ak=[3])
def test_d27_markdown_hat_tabellen_je_land_bundesland_und_region(seite):
    md = als_markdown(lies_seite(seite))
    assert "| Länge | Loipe | 1 | 4 | 20 % |" in md
    assert "| DE Baden-Württemberg | 1 |" in md and "| Region A (Bayern) | 3 |" in md
    assert "## Deutsche Gebiete mit den meisten Lücken" in md and "| Region B | Bw | 1 |" in md
