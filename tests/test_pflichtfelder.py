"""D28: Pflichtfeld-Pruefung (scripts/pflichtfelder.py)."""

import json

from loipen.pflichtfelder import fehlende_felder, lies_ausnahmen, pruefe

VOLL = {"id": 1, "name": "A", "laenge_km": 5.0, "status": "offen", "status_klassisch": "offen", "status_skating": "offen",
        "schwierigkeit": "mittel", "technik": "beides", "rundkurs": True, "nachtloipe": False,
        "parken": [{"name": "P", "lat": 1, "lon": 1}]}


def seite(tmp_path, loipen):
    (tmp_path / "daten").mkdir()
    (tmp_path / "daten" / "r.json").write_text(json.dumps({"gebiete": [{"slug": "g", "loipen": loipen}]}))
    (tmp_path / "daten.json").write_text(json.dumps({"regionen": [
        {"slug": "r", "name": "R", "bundesland": "Bayern", "datei": "daten/r.json"}]}))
    return tmp_path


def test_d28_vollstaendige_loipe_hat_keine_luecke():
    assert fehlende_felder(VOLL) == []


def test_d28_erkennt_jedes_unbekannte_pflichtfeld():
    leer = {"id": 2, "name": "B", "status": "unbekannt", "schwierigkeit": "unbekannt", "technik": "unbekannt"}
    assert fehlende_felder(leer) == ["parken", "laenge", "gespurt", "klassisch", "skating", "schwierigkeit", "technik",
                                     "rundkurs", "flutlicht"]


def test_d28_false_bei_rundkurs_und_flutlicht_gilt_als_bekannt():
    assert fehlende_felder({**VOLL, "rundkurs": False, "nachtloipe": False}) == []


def test_d28_ausnahme_mit_begruendung_zaehlt_als_erledigt(tmp_path):
    s = seite(tmp_path, [{**VOLL, "nachtloipe": None}])
    assert pruefe(s)["loipen"][0]["fehlt"] == ["flutlicht"]
    assert pruefe(s, ausnahmen={("g", "flutlicht"): "Quelle nennt nichts"})["loipen"] == []


def test_d28_filter_nach_region_und_bundesland(tmp_path):
    s = seite(tmp_path, [{**VOLL, "laenge_km": None}])
    assert pruefe(s, regionen=["x"])["regionen"] == {}
    assert pruefe(s, bundesland="Tirol")["regionen"] == {}
    assert pruefe(s, regionen=["r"], bundesland="Bayern")["regionen"]["r"]["fehlt"] == {"laenge": 1}


def test_d28_ausnahmedatei_wird_gelesen(tmp_path):
    f = tmp_path / "a.yaml"
    f.write_text("ausnahmen:\n  - {gebiet: g, feld: parken, grund: weil}\n")
    assert lies_ausnahmen(f) == {("g", "parken"): "weil"}
    assert lies_ausnahmen(tmp_path / "fehlt.yaml") == {}
