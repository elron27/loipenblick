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
    assert wald["id"] == "relation/20" and len(wald["linien"]) == 2 and wald["tags"]["grooming"] == "skating"  # Technik von den Wegen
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
