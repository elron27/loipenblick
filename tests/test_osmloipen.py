"""D28: Loipen-Stammdaten aus OSM-Wegen mit piste:type=nordic (Fixture: kleiner OSM-Ausschnitt)."""

from loipen.osmloipen import lies_nordisch, stammdaten_aus, zuordnen

# Rundweg "Kirchbergloipe" (geschlossen, ~1,2 km) und eine Strecke "Almwiesenloipe" als Relation aus zwei Wegen
OSM = """<?xml version='1.0' encoding='UTF-8'?>
<osm version='0.6'>
 <node id='1' lat='47.0000' lon='11.0000'/><node id='2' lat='47.0030' lon='11.0000'/>
 <node id='3' lat='47.0030' lon='11.0030'/><node id='4' lat='47.0000' lon='11.0030'/>
 <node id='5' lat='47.1000' lon='11.1000'/><node id='6' lat='47.1050' lon='11.1000'/><node id='7' lat='47.1100' lon='11.1000'/>
 <way id='10'><nd ref='1'/><nd ref='2'/><nd ref='3'/><nd ref='4'/><nd ref='1'/>
  <tag k='piste:type' v='nordic'/><tag k='name' v='Kirchbergloipe'/><tag k='piste:grooming' v='classic+skating'/>
  <tag k='piste:difficulty' v='easy'/><tag k='lit' v='yes'/></way>
 <way id='11'><nd ref='5'/><nd ref='6'/><tag k='piste:type' v='nordic'/><tag k='piste:grooming' v='skating'/></way>
 <way id='12'><nd ref='6'/><nd ref='7'/><tag k='piste:type' v='nordic'/></way>
 <relation id='20'><member type='way' ref='11' role=''/><member type='way' ref='12' role=''/>
  <tag k='type' v='route'/><tag k='route' v='piste'/><tag k='piste:type' v='nordic'/><tag k='name' v='Almwiesenloipe'/>
  <tag k='piste:difficulty' v='intermediate'/></relation>
 <way id='13'><nd ref='1'/><nd ref='4'/><tag k='piste:type' v='nordic'/></way>
</osm>"""


def test_d40_liest_benannte_wege_und_relationen(tmp_path):
    datei = tmp_path / "a.osm"
    datei.write_text(OSM, encoding="utf-8")
    liste = {o["namen"][0]: o for o in lies_nordisch(str(datei))}
    assert set(liste) == {"Kirchbergloipe", "Almwiesenloipe"}                      # unbenannte Wege nie, Relationsglieder nicht doppelt
    see, wald = liste["Kirchbergloipe"], liste["Almwiesenloipe"]
    assert see["id"] == "way/10" and see["tags"] == {"grooming": "classic+skating", "difficulty": "easy", "lit": "yes", "roundtrip": None}
    assert wald["id"] == "relation/20" and len(wald["linien"]) == 2 and wald["tags"]["grooming"] is None  # nur die halbe Strecke traegt Technik
    assert wald["laenge_km"] == 1.11


def test_d40_stammdaten_aus_osm_eintrag():
    see = {"id": "way/10", "laenge_km": 1.2, "tags": {"grooming": "classic+skating", "difficulty": "easy", "lit": "yes", "roundtrip": None},
           "linien": [[[47.0, 11.0], [47.003, 11.0], [47.003, 11.003], [47.0, 11.003], [47.0, 11.0]]]}
    assert stammdaten_aus(see) == {"laenge_km": 1.2, "technik": "beides", "schwierigkeit": "leicht", "nachtloipe": True,
                                   "rundkurs": True, "lat": 47.0, "lon": 11.0, "url": "https://www.openstreetmap.org/way/10"}
    wald = {"id": "relation/20", "laenge_km": 1.1, "tags": {"grooming": None, "difficulty": "intermediate", "lit": "no", "roundtrip": None},
            "linien": [[[47.1, 11.1], [47.105, 11.1]], [[47.105, 11.1], [47.11, 11.1]]]}
    w = stammdaten_aus(wald)
    assert w["nachtloipe"] is False and "technik" not in w and "rundkurs" not in w and w["schwierigkeit"] == "mittel"


def test_d40_zuordnung_nach_name_und_naehe():
    o = {"id": "way/10", "namen": ["Kirchbergloipe"], "laenge_km": 1.2, "tags": {"grooming": "classic", "difficulty": None, "lit": None, "roundtrip": "yes"},
         "linien": [[[47.0, 11.0], [47.003, 11.0], [47.003, 11.003]]]}
    gebiet = {"name": "Testdorf", "lat": 47.0, "lon": 11.0}
    assert zuordnen({"name": "Kirchbergloipe", "lat": 47.0005, "lon": 11.0, "laenge_km": None}, gebiet, [o])["technik"] == "klassisch"
    assert zuordnen({"name": "Kirchbergloipe", "lat": 47.5, "lon": 11.5, "laenge_km": None}, gebiet, [o]) is None   # zu weit weg
    assert zuordnen({"name": "Talblickloipe", "lat": 47.0, "lon": 11.0, "laenge_km": None}, gebiet, [o]) is None   # anderer Name


def test_d28_werte_aus_wegen_in_der_naehe_auch_unbenannt(tmp_path):
    """Plan Datenluecken Stufe 2: alle nordischen Wege nahe am Start zaehlen, auch unbenannte; Mehrheit nach Laenge."""
    import pytest

    from loipen.osmloipen import IN_DER_NAEHE, umgebung_werte, wege_in_der_naehe

    datei = tmp_path / "a.osm"
    datei.write_text(OSM, encoding="utf-8")
    alle: list = []
    lies_nordisch(str(datei), alle)
    assert sorted(w["id"] for w in alle) == ["way/10", "way/11", "way/12", "way/13"]   # auch unbenannte und Relationsglieder
    # Start am unbenannten Weg 13 im Sueden der Kirchbergloipe
    assert {w["id"] for w in wege_in_der_naehe((47.0001, 11.0015), alle)} == {"way/10", "way/13"}
    w = umgebung_werte((47.0001, 11.0015), alle)
    assert (w["technik"], w["schwierigkeit"], w["nachtloipe"]) == ("beides", "leicht", True)
    assert set(w["hinweise"].values()) == {IN_DER_NAEHE} and "rundkurs" not in w and "laenge_km" not in w
    # Start am Weg 11 (skating, ohne Schwierigkeit am Weg): nur Technik
    w = umgebung_werte((47.1001, 11.1001), alle)
    assert w["technik"] == "skating" and "schwierigkeit" not in w
    # weit weg: nichts
    assert umgebung_werte((47.5, 11.5), alle) == {}
    # widerspruechliche Wege ohne klare Mehrheit: kein Wert
    streit = [{"id": "way/1", "laenge_km": 1.0, "tags": {"difficulty": "easy"}, "linien": [[[47.0, 11.0], [47.009, 11.0]]]},
              {"id": "way/2", "laenge_km": 0.9, "tags": {"difficulty": "advanced"}, "linien": [[[47.0, 11.0], [47.0, 11.012]]]}]
    assert "schwierigkeit" not in umgebung_werte((47.0, 11.0), streit)
    streit[1]["laenge_km"] = 0.4
    assert umgebung_werte((47.0, 11.0), streit)["schwierigkeit"] == "leicht"


def test_d40_teilwege_zaehlen_nur_mit_mehrheit_der_laenge():
    """Regression: ein kurzes beleuchtetes Teilstueck machte frueher die ganze Route zur Nachtloipe."""
    from loipen.osmloipen import _wegtags_mehrheit

    kurz = ({"lit": "yes", "piste:difficulty": "easy"}, [[47.0, 11.0], [47.001, 11.0]])
    lang = ({"piste:difficulty": "easy"}, [[47.001, 11.0], [47.05, 11.0]])
    assert _wegtags_mehrheit([kurz, lang]) == {"piste:difficulty": "easy"}
    assert _wegtags_mehrheit([({"lit": "yes"}, lang[1])]) == {"lit": "yes"}
    assert _wegtags_mehrheit([]) == {}


def test_d40_keine_werte_bei_stark_abweichender_laenge():
    gebiet = {"name": "Test", "lat": 47.0, "lon": 11.0}
    o = {"id": "relation/1", "namen": ["Sonnenloipe"], "linien": [[[47.0, 11.0], [47.04, 11.0]]], "laenge_km": 4.4,
         "tags": {"lit": "yes"}}
    loipe = {"name": "Sonnenloipe", "lat": 47.0, "lon": 11.0, "laenge_km": 4.6}
    assert zuordnen(loipe, gebiet, [o])["nachtloipe"] is True
    assert zuordnen({**loipe, "laenge_km": 8.2}, gebiet, [o]) is None
