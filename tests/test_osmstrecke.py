"""GPX-Plan C: OSM-Strecke ohne Namen, nach Lage und Laenge (loipen/osmstrecke.py). Kleiner OSM-Ausschnitt, kein Mock der Zuordnung."""

import json

import pytest

from loipen import osmstrecke
from loipen.osmloipen import lies_nordisch

# Netz A: zwei beruehrende unbenannte Wege, ~1,1 km. Netz B: ein einzelner Weg ~0,55 km. Netz C: weit entfernt, ~1,1 km.
OSM = """<?xml version='1.0' encoding='UTF-8'?>
<osm version='0.6'>
 <node id='1' lat='47.1000' lon='11.1000'/><node id='2' lat='47.1050' lon='11.1000'/><node id='3' lat='47.1100' lon='11.1000'/>
 <node id='4' lat='47.2000' lon='11.2000'/><node id='5' lat='47.2050' lon='11.2000'/>
 <node id='6' lat='47.3000' lon='11.3000'/><node id='7' lat='47.3050' lon='11.3000'/><node id='8' lat='47.3100' lon='11.3000'/>
 <way id='11'><nd ref='1'/><nd ref='2'/><tag k='piste:type' v='nordic'/></way>
 <way id='12'><nd ref='2'/><nd ref='3'/><tag k='piste:type' v='nordic'/></way>
 <way id='13'><nd ref='4'/><nd ref='5'/><tag k='piste:type' v='nordic'/></way>
 <way id='14'><nd ref='6'/><nd ref='7'/><nd ref='8'/><tag k='piste:type' v='nordic'/></way>
</osm>"""


@pytest.fixture
def netze(tmp_path):
    datei = tmp_path / "a.osm"
    datei.write_text(OSM, encoding="utf-8")
    wege: list = []
    lies_nordisch(str(datei), wege)
    return osmstrecke.komponenten(wege)


def loipe(schluessel, start, laenge, gruppe="q"):
    return {"schluessel": schluessel, "gruppe": gruppe, "start": start, "laenge_km": laenge}


def test_beruehrende_wege_bilden_ein_netz(netze):
    assert sorted(round(n["laenge_km"], 1) for n in netze) == [0.6, 1.1, 1.1]
    assert sorted(len(n["ids"]) for n in netze) == [1, 1, 2]


def test_zuordnung_nach_lage_und_laenge(netze):
    z = osmstrecke.zuordnen([loipe("a", (47.1001, 11.1001), 1.1), loipe("b", (47.2001, 11.2001), 0.55)], netze)
    assert set(z) == {"a", "b"}
    assert osmstrecke.eintrag(netze[z["a"]])["osm"] == ["way/11", "way/12"]


def test_falsche_laenge_oder_lage_gibt_keine_strecke(netze):
    assert osmstrecke.zuordnen([loipe("lang", (47.1001, 11.1001), 3.0)], netze) == {}      # Netz nur 1,1 km
    assert osmstrecke.zuordnen([loipe("weit", (47.15, 11.15), 1.1)], netze) == {}          # kein Weg in 300 m
    assert osmstrecke.zuordnen([loipe("ohne", (47.1001, 11.1001), None)], netze) == {}     # ohne Laenge nie


def test_zwei_loipen_derselben_quelle_auf_einem_netz_bekommen_nichts(netze):
    z = osmstrecke.zuordnen([loipe("x", (47.1001, 11.1001), 1.1), loipe("y", (47.1099, 11.1001), 1.1)], netze)
    assert z == {}
    z2 = osmstrecke.zuordnen([loipe("x", (47.1001, 11.1001), 1.1, "q1"), loipe("y", (47.1099, 11.1001), 1.1, "q2")], netze)
    assert set(z2) == {"x", "y"}   # verschiedene Quellen: Dublette derselben Loipe ist erlaubt


def test_lade_liest_die_datei(tmp_path, netze):
    (tmp_path / "stammdaten").mkdir()
    e = {**osmstrecke.eintrag(netze[0]), "geprueft_am": "2026-12-15"}
    (tmp_path / "stammdaten" / osmstrecke.DATEI).write_text(json.dumps({"strecken": {"q": {"7": e}}}), encoding="utf-8")
    assert osmstrecke.lade(tmp_path)[("q", "7")]["laenge_km"] == e["laenge_km"]
    assert osmstrecke.lade(tmp_path / "leer") == {}
