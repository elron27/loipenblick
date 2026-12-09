"""OSM-Inventur (loipen/inventur.py): Regeln ohne Netz, mit kleinen selbstgebauten GeoJSON-Zeilen.

Mock: ja. Die Eingaben sind erfundene Linien und Landkreise, kein echter OSM-Auszug; der echte Lauf ist der
Workflow "Inventur" (docs/inventur-loipen.md).
"""

import json

from loipen.inventur import als_markdown, bewerten, je_kreis, kreis_von, lies_kreise, lies_orte, lies_wege, netze


def zeile(feature: dict) -> str:
    return json.dumps(feature)


def weg(lat: float, lon: float, laenge_grad: float = 0.02, **tags) -> str:
    return zeile({"type": "Feature", "properties": {"piste:type": "nordic", **tags},
                  "geometry": {"type": "LineString", "coordinates": [[lon, lat], [lon + laenge_grad, lat]]}})


def test_wege_nur_nordic_mit_laenge():
    text = "\n".join([weg(47.7, 11.7, name="A"),
                      zeile({"type": "Feature", "properties": {"piste:type": "downhill"},
                             "geometry": {"type": "LineString", "coordinates": [[11, 47], [11.1, 47]]}})])
    wege = lies_wege("\x1e" + text)
    assert len(wege) == 1 and wege[0]["name"] == "A"
    assert 1.4 < wege[0]["laenge_km"] < 1.6  # 0,02 Grad Laenge auf 47,7 Grad Breite


def test_netze_fasst_nahe_wege_zusammen_und_trennt_ferne():
    wege = lies_wege("\n".join([weg(47.70, 11.70), weg(47.705, 11.72), weg(48.50, 12.50)]))
    gruppen = netze(wege)
    assert sorted(len(g) for g in gruppen) == [1, 2]


def test_kreis_zuordnung_und_luecke_gegen_gebiet():
    quadrat = {"type": "Feature", "properties": {"boundary": "administrative", "admin_level": "6", "name": "Landkreis X"},
               "geometry": {"type": "Polygon", "coordinates": [[[11.0, 47.0], [12.0, 47.0], [12.0, 48.0], [11.0, 48.0], [11.0, 47.0]]]}}
    kreise = lies_kreise(zeile(quadrat))
    assert kreis_von(47.5, 11.5, kreise) == "Landkreis X"
    assert kreis_von(49.0, 11.5, kreise) == "ausserhalb"
    wege = lies_wege("\n".join([weg(47.50, 11.50), weg(47.90, 11.90)]))
    orte = lies_orte(zeile({"type": "Feature", "properties": {"place": "village", "name": "Loipendorf"},
                            "geometry": {"type": "Point", "coordinates": [11.51, 47.5]}}))
    ergebnis = bewerten(wege, orte, kreise, [{"slug": "bekannt", "lat": 47.5, "lon": 11.5}])
    abgedeckt = {n["abgedeckt"]: n for n in ergebnis}
    assert abgedeckt[True]["ort"] == "Loipendorf" and abgedeckt[False]["naechstes_gebiet"] == "bekannt"
    k = je_kreis(ergebnis)[0]
    assert k["kreis"] == "Landkreis X" and k["netze"] == 2 and k["km"] > k["km_abgedeckt"] > 0
    assert "Landkreis X" in als_markdown("Bayern", ergebnis)


def test_d28_netz_attribute_aus_tags_und_verlauf():
    from loipen.inventur import netz_attribute
    runde = zeile({"type": "Feature", "properties": {"piste:type": "nordic", "piste:grooming": "classic", "piste:difficulty": "easy", "lit": "yes"},
                   "geometry": {"type": "LineString", "coordinates": [[11.7, 47.7], [11.72, 47.7], [11.72, 47.71], [11.7, 47.71], [11.7, 47.7005]]}})
    skate = weg(47.70, 11.70, laenge_grad=0.01, **{"piste:grooming": "skating", "piste:difficulty": "advanced"})
    a = netz_attribute(lies_wege("\n".join([runde, skate])))
    assert a["technik"] == "beides" and a["schwierigkeit"] == "leicht" and a["nachtloipe"] is True and a["rundkurs"] is True
    leer = netz_attribute(lies_wege(weg(47.7, 11.7)))
    assert leer["technik"] is None and leer["schwierigkeit"] is None and leer["nachtloipe"] is None and leer["rundkurs"] is False
    getaggt = netz_attribute(lies_wege(weg(47.7, 11.7, lit="no")))
    assert getaggt["nachtloipe"] is False
