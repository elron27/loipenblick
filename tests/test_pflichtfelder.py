"""D28: Pflichtfelder der Loipen, Ableitungen und Stammdaten fuer Grundangaben."""

import json
from types import SimpleNamespace

import pytest

from loipen.ableitung import ableiten, rundkurs_aus_verlauf
from loipen.details import uebernimm_stammdaten
from loipen.pflichtfelder import als_text, pruefe, unbekannte

RUNDE = [[47.0 + 0.002 * (i % 10 if i < 10 else 20 - i), 11.0 + 0.002 * (i if i < 10 else 20 - i)] for i in range(0, 21)]
# Runde: erst eine Seite, dann ein anderer Weg zurueck
KREIS = [[47.0 + 0.004 * __import__("math").sin(t / 12 * 6.2832), 11.0 + 0.006 * __import__("math").cos(t / 12 * 6.2832)]
         for t in range(13)]
HIN_ZURUECK = [[47.0, 11.0 + 0.002 * i] for i in range(11)] + [[47.0, 11.0 + 0.002 * (10 - i)] for i in range(1, 11)]
OFFEN_NACH = [[47.0, 11.0 + 0.003 * i] for i in range(10)]


def loipe(**kw):
    return {"id": 1, "name": "L", "laenge_km": None, "schwierigkeit": "unbekannt", "technik": "unbekannt",
            "nachtloipe": None, "rundkurs": None, "status": "geschlossen", "status_klassisch": None,
            "status_skating": None, "gespurt_km": None, "parken": [], **kw}


@pytest.mark.req("D28", ak=[2])
def test_d28_rundkurs_aus_dem_streckenverlauf():
    assert rundkurs_aus_verlauf(KREIS) is True
    assert rundkurs_aus_verlauf(HIN_ZURUECK) is False  # Start = Ziel, aber derselbe Weg zurueck
    assert rundkurs_aus_verlauf(OFFEN_NACH) is False   # Start weit vom Ziel
    assert rundkurs_aus_verlauf([[47.0, 11.0], [47.0001, 11.0001]]) is None  # winzig: nicht entscheiden
    assert rundkurs_aus_verlauf(None) is None


@pytest.mark.req("D28", ak=[2])
def test_d28_laenge_und_rundkurs_tragen_ihre_herkunft():
    d = loipe(status="unbekannt")
    von = ableiten(d, KREIS)
    assert d["rundkurs"] is True and d["laenge_km"] > 1
    assert von == {"rundkurs": "aus dem Streckenverlauf berechnet", "laenge_km": "aus dem Streckenverlauf berechnet"}
    # eine Quelle, die Laenge und Rundkurs selbst nennt, wird nie ueberschrieben
    d = loipe(laenge_km=3.0, rundkurs=False, status="unbekannt")
    assert ableiten(d, KREIS) == {} and (d["laenge_km"], d["rundkurs"]) == (3.0, False)


@pytest.mark.req("D28", ak=[2])
def test_d28_klassisch_skating_gespurt_aus_status_und_technik():
    d = loipe(status="offen", technik="klassisch", laenge_km=4.0)
    ableiten(d, None)
    assert (d["status_klassisch"], d["status_skating"]) == ("offen", "nicht_angeboten")
    assert d["gespurt_geschaetzt_km"] == 4.0 and d["gespurt_km"] is None  # Summen der Seite bleiben unberuehrt
    assert "gespurt_km" not in d["abgeleitet"]  # geöffnet ist geöffnet: kein Hinweis "geschätzt"
    d = loipe(status="geschlossen")
    ableiten(d, None)
    assert (d["status_klassisch"], d["status_skating"], d["gespurt_km"]) == ("geschlossen", "geschlossen", 0.0)
    d = loipe(status="unbekannt", technik="beides")
    ableiten(d, None)
    assert d["status_klassisch"] is None and d["abgeleitet"] == {}  # ohne Status keine Ableitung
    d = loipe(status="offen", technik="beides", status_klassisch="eingeschraenkt", gespurt_km=2.0)
    ableiten(d, None)
    assert d["status_klassisch"] == "eingeschraenkt" and d["status_skating"] == "offen"  # Quellwert bleibt


@pytest.mark.req("D28", ak=[1])
def test_d28_unbekannte_pflichtfelder_je_loipe():
    leer = loipe(status="offen")
    assert unbekannte(leer) == ["parkplatz", "parkgebuehr", "laenge", "gespurt", "klassisch", "skating",
                                "schwierigkeit", "technik", "rundkurs", "flutlicht"]
    # geschlossen und ohne Status: Tageswerte werden nicht verlangt
    assert "gespurt" in unbekannte(loipe(status="offen")) and "gespurt" not in unbekannte(loipe(status="unbekannt"))
    voll = loipe(status="offen", laenge_km=5.0, schwierigkeit="leicht", technik="beides", nachtloipe=False,
                 rundkurs=True, gespurt_km=5.0, status_klassisch="offen", status_skating="offen",
                 parken=[{"name": "P1", "lat": 47.0, "lon": 11.0, "gebuehr_text": "kostenlos"}])
    assert unbekannte(voll) == []
    ohne_gebuehr = {**voll, "parken": [{"name": "P1", "lat": 47.0, "lon": 11.0}]}
    assert unbekannte(ohne_gebuehr) == ["parkgebuehr"]
    wort = {**voll, "parken": [{"name": "P1", "lat": 47.0, "lon": 11.0, "gebuehr_text": "unbekannt"}]}
    assert unbekannte(wort) == ["parkgebuehr"]  # das Wort "unbekannt" ist keine Angabe
    ohne_name = {**voll, "parken": [{"name": None, "lat": 47.0, "lon": 11.0, "gebuehr_text": "kostenlos"}]}
    assert unbekannte(ohne_name) == ["parkplatz", "parkgebuehr"]


@pytest.mark.req("D28", ak=[1])
def test_d28_pruefskript_je_region_und_exit_code(tmp_path):
    (tmp_path / "daten").mkdir()
    regionen = [{"slug": s, "name": s, "datei": f"daten/{s}.json"} for s in ("a", "b")]
    (tmp_path / "daten.json").write_text(json.dumps({"regionen": regionen}), encoding="utf-8")
    voll = loipe(status="unbekannt", laenge_km=1.0, schwierigkeit="leicht", technik="beides", nachtloipe=True,
                 rundkurs=True, parken=[{"name": "P", "lat": 1.0, "lon": 1.0, "gebuehr_eur_tag": 0.0}])
    for s, l in (("a", voll), ("b", loipe(id=2, name="Leer"))):
        (tmp_path / "daten" / f"{s}.json").write_text(json.dumps({"gebiete": [{"name": "G", "loipen": [l]}]}), encoding="utf-8")
    assert pruefe(tmp_path, ["a"])["liste"] == []
    e = pruefe(tmp_path, ["a", "b", "c"])
    assert e["loipen"] == 2 and [x[3] for x in e["liste"]] == ["Leer"] and e["unbekannt"] == ["c"]
    assert "WARNUNG: Region c" in als_text(e) and "Leer (2)" in als_text(e, mit_liste=True)


@pytest.mark.req("D28", ak=[3])
def test_d28_stammdaten_fuellen_nur_luecken_hand_geht_vor():
    l = SimpleNamespace(laenge_km=None, schwierigkeit="unbekannt", technik=None, rundkurs=None, nachtloipe=False,
                        herkunft=None, **{f: None for f in ("hoehenmeter", "hoechster_punkt_m", "tiefster_punkt_m",
                                                            "dauer_min", "kondition", "technik_note", "merkmale", "webcams")})
    werte = {"laenge_km": 2.5, "schwierigkeit": "leicht", "technik": "beides", "rundkurs": True, "nachtloipe": True}
    gesetzt = uebernimm_stammdaten(l, werte, "quelle", "https://www.tirol.at/x", "2026-12-09")
    # nachtloipe=False kommt von der Quelle der Loipe selbst und bleibt
    assert set(gesetzt) == {"laenge_km", "schwierigkeit", "technik", "rundkurs"} and l.nachtloipe is False
    assert l.herkunft["laenge_km"]["herkunft"] == "quelle"
    # Handangabe ueberschreibt, eine spaetere Quellangabe danach nicht mehr
    uebernimm_stammdaten(l, {"laenge_km": 3.1, "nachtloipe": True}, "hand", None, "2026-12-09")
    assert (l.laenge_km, l.nachtloipe) == (3.1, True)
    uebernimm_stammdaten(l, {"laenge_km": 9.9}, "quelle")
    assert l.laenge_km == 3.1


@pytest.mark.req("D28", ak=[2])
def test_d28_osm_auszug_parkplatz_bis_1_km_auch_ohne_osm_kennung():
    from loipen import osm
    auszug = [{"id": None, "name": None, "lat": 47.0050, "lon": 11.0, "gebuehr_text": "kostenlos laut OpenStreetMap", "fuss_min": 7},
              {"id": None, "name": "Fern", "lat": 47.0200, "lon": 11.0, "gebuehr_text": None, "fuss_min": 9}]
    p = osm.parkplaetze_bei((47.0, 11.0), auszug)
    assert [x["name"] for x in p] == ["Parkplatz"] and p[0]["url"] is None and p[0]["entfernung_m"] == 560
    # Overpass-Parkplaetze (ohne fuss_min) bleiben bei 500 m
    assert osm.parkplaetze_bei((47.0, 11.0), [{**auszug[0], "fuss_min": None, "id": "node/1"}]) == []


@pytest.mark.req("D28", ak=[1])
def test_d28_gruppe_nach_land_ergibt_sich_aus_daten_json(tmp_path):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("pflichtfelder_skript", Path(__file__).parent.parent / "scripts/pflichtfelder.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    regionen = [{"slug": "engadin", "land": "CH"}, {"slug": "liechtenstein", "land": "LI"},
                {"slug": "pustertal", "land": "IT", "bundesland": "Südtirol"},
                {"slug": "trentino", "land": "IT", "bundesland": "Trentino"}, {"slug": "tegernsee", "land": "DE"}]
    (tmp_path / "daten.json").write_text(json.dumps({"regionen": regionen}), encoding="utf-8")
    assert m.regionen_nach_land(tmp_path, "schweiz-li-suedtirol") == ["engadin", "liechtenstein", "pustertal"]


@pytest.mark.req("D28", ak=[1])
def test_d28_nur_gekennzeichnete_loipennetze_brauchen_keine_schwierigkeit_und_keinen_rundkurs():
    basis = loipe(status="unbekannt", laenge_km=1.0, technik="beides", nachtloipe=False,
                  parken=[{"name": "P", "lat": 1.0, "lon": 1.0, "gebuehr_eur_tag": 0.0}])
    assert unbekannte({**basis, "loipennetz": True}) == []
    # gleicher Name ohne Kennzeichen (andere Region, Einzelloipe): bleibt unbekannt
    assert unbekannte({**basis, "name": "Loipennetz X"}) == ["schwierigkeit", "rundkurs"]


@pytest.mark.req("D28", ak=[3])
def test_d28_stammdaten_setzen_startpunkt_nur_in_luecken():
    l = SimpleNamespace(lat=None, lon=None, laenge_km=None, schwierigkeit="unbekannt", technik="unbekannt", rundkurs=None,
                        nachtloipe=None, herkunft=None)
    uebernimm_stammdaten(l, {"lat": 47.9, "lon": 8.1}, "quelle", "http://x", "2026-12-09")
    assert (l.lat, l.lon) == (47.9, 8.1)
    uebernimm_stammdaten(l, {"lat": 1.0, "lon": 2.0}, "quelle", "http://x", "2026-12-09")
    assert (l.lat, l.lon) == (47.9, 8.1)


@pytest.mark.req("D28", ak=[2])
def test_d28_einzeltechnik_loipe_hat_fuer_die_andere_technik_keinen_zustand_auch_bei_unbekannt_und_geschlossen():
    # tourinfra (Bayerischer Wald): Loipe nur klassisch, Quelle meldet Skating "unbekannt", Gesamtstatus geschlossen
    d = loipe(status="geschlossen", technik="klassisch", status_klassisch="geschlossen", status_skating="unbekannt")
    ableiten(d, None)
    assert (d["status_klassisch"], d["status_skating"]) == ("geschlossen", "nicht_angeboten")
    d = loipe(status="geschlossen", technik="skating", status_klassisch="unbekannt", status_skating="geschlossen")
    ableiten(d, None)
    assert (d["status_klassisch"], d["status_skating"]) == ("nicht_angeboten", "geschlossen")


@pytest.mark.req("D28", ak=[2])
def test_d28_rundkurs_zuletzt_aus_dem_namen():
    for name, erwartet in (("Rundloipe Zöblen", True), ("17 Loipe Rundkurs Lechaschauer Feld", True), ("Abendrunde", True),
                           ("2 Verbindungsloipe Vils - Musau", False), ("Loipe Reith", None), ("Circuit du Lac", True), ("Zubringer zur Skiarena", False),
                           ("Niederdorf Bahnhof bis Welsberg", False), ("Loipe bis 12 km", None), ("Rundkurs bis Welsberg", True)):
        d = loipe(name=name, status="unbekannt")
        ableiten(d, None)
        assert d["rundkurs"] is erwartet, name
        assert ("rundkurs" in d["abgeleitet"]) == (erwartet is not None)
    # Verlauf und Quelle gehen vor
    d = loipe(name="Rundloipe X", rundkurs=False, status="unbekannt")
    ableiten(d, None)
    assert d["rundkurs"] is False and d["abgeleitet"] == {}

