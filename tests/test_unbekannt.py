"""D40: Pruefung auf unbekannte Felder je Region."""

import json

from loipen.unbekannt import ist_sauber, pruefe


def loipe(i, **kw):
    voll = {"id": i, "name": f"L{i}", "laenge_km": 3.0, "schwierigkeit": "leicht", "technik": "beides", "rundkurs": True,
            "nachtloipe": False, "parken": [{"name": "P"}], "gespurt_km": 2.0, "status_klassisch": "offen",
            "status_skating": "offen"}
    return {**voll, **kw}


def seite(tmp_path, loipen):
    (tmp_path / "daten").mkdir()
    gebiet = {"slug": "g", "loipen": loipen, "parkplaetze": []}
    (tmp_path / "daten" / "a.json").write_text(json.dumps({"gebiete": [gebiet]}), encoding="utf-8")
    regionen = [{"slug": "a", "name": "A", "land": "AT", "bundesland": "Tirol", "datei": "daten/a.json"}]
    (tmp_path / "daten.json").write_text(json.dumps({"regionen": regionen}), encoding="utf-8")
    return tmp_path


def test_d28_vollstaendige_loipe_ist_sauber(tmp_path):
    e = pruefe(seite(tmp_path, [loipe(1)]))
    assert e.loipen == 1 and ist_sauber(e, live_streng=True) and not e.offen


def test_d28_zaehlt_jedes_fehlende_feld(tmp_path):
    e = pruefe(seite(tmp_path, [loipe(1, laenge_km=None, technik="unbekannt", rundkurs=None, nachtloipe=None, parken=[],
                                      schwierigkeit="unbekannt")]))
    assert e.offen[0]["fehlt"] == ["laenge", "schwierigkeit", "technik", "rundkurs", "flutlicht", "parkplatz"]
    assert not ist_sauber(e)


def test_d28_live_felder_nur_streng(tmp_path):
    e = pruefe(seite(tmp_path, [loipe(1, gespurt_km=None, status_klassisch="unbekannt", status_skating=None)]))
    assert ist_sauber(e) and not ist_sauber(e, live_streng=True)


def test_d28_gebietsparkplatz_zaehlt_nicht_wenn_geschaetzt(tmp_path):
    s = seite(tmp_path, [loipe(1, parken=[])])
    d = json.loads((s / "daten/a.json").read_text())
    d["gebiete"][0]["parkplaetze"] = [{"lat": 47.0, "lon": 11.0, "geschaetzt": True}]
    (s / "daten/a.json").write_text(json.dumps(d))
    assert not ist_sauber(pruefe(s))
    d["gebiete"][0]["parkplaetze"] = [{"lat": 47.0, "lon": 11.0}]
    (s / "daten/a.json").write_text(json.dumps(d))
    assert ist_sauber(pruefe(s))


def test_d28_filter_nach_region(tmp_path):
    s = seite(tmp_path, [loipe(1, laenge_km=None)])
    assert pruefe(s, regionen={"b"}).loipen == 0 and pruefe(s, regionen={"a"}).loipen == 1
