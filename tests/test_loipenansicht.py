"""Statische Loipenseite und App zeigen dieselben Felder und Begriffe (Stefan 15.12.2026, B17/E-44)."""

from pathlib import Path

from loipen.generator import ansicht

APP = (Path(__file__).parent.parent / "loipen/generator/static/app.js").read_text(encoding="utf-8")
LOIPE = {
    "id": 3458, "name": "Loipe Mühlau / Dörfl", "laenge_km": 8.2, "technik": "beides", "schwierigkeit": "unbekannt",
    "rundkurs": True, "nachtloipe": None, "status": "unbekannt", "gespurt_km": None, "status_klassisch": None,
    "status_skating": None, "abgerufen": "2026-12-14T19:00:00+00:00", "quelle_stand": None, "ohne_datum": True,
    "ohne_zustand": True, "hinweis": "Laut Tourismus Kiefersfelden (Stand 12.03.2026) geschlossen bis zur Saison 2026/27.",
    "hinweis_titel": "Hinweis der Quelle, ohne aktuellen Zustand (Status deshalb unbekannt)", "sperrgrund": None,
    "quelle": {"name": "Tourismus Kiefersfelden", "url": "https://example.org/"}, "historie": [], "parken": [],
    "keine_angabe": {"schwierigkeit": {"geprueft_am": "2026-12-01"}},
}
GEBIET = {"slug": "kiefersfelden", "name": "Kiefersfelden", "loipengebuehr": {}}


def test_kacheln_haben_die_beschriftungen_der_app():
    namen = [k["name"] for k in ansicht.kacheln(LOIPE)]
    assert namen == ["Länge", "Gespurt", "Klassisch", "Skating", "Schwierigkeit", "Rundkurs", "Flutlicht"]
    for n in namen:
        assert f"<small>{n}</small>" in APP, n  # dieselbe Beschriftung in app.js


def test_keine_angabe_und_pruefdatum_wie_in_der_app():
    k = {x["name"]: x for x in ansicht.kacheln(LOIPE)}
    assert k["Gespurt"]["wert"] == "keine Angabe der Quelle"
    assert "Quelle nennt keine Angabe, geprüft am 01.12.2026" in k["Schwierigkeit"]["notizen"]
    assert "Quelle nennt keine Angabe, geprüft am" in APP


def test_hinweis_bei_unbekanntem_status_widerspricht_dem_status_nicht():
    h = ansicht.hinweis(LOIPE)
    assert "ohne aktuellen Zustand" in h["titel"] and "unbekannt" in h["titel"]
    assert "l.hinweis_titel" in APP  # die App nutzt dieselbe Ueberschrift aus den Daten


def test_stand_nennt_pruefdatum_wie_die_app():
    assert ("Zuletzt von uns geprüft", "14.12.2026") in ansicht.quelle_stand(LOIPE)
    assert "Zuletzt von uns geprüft" in APP and "Stand laut Quelle" in APP


def test_anreise_ist_nach_auto_oeffis_und_ausruestung_gegliedert():
    g = dict(GEBIET, haltestellen=[{"name": "Ort", "art": "Bus", "lat": 47.7, "lon": 12.1}],
             verleih=[{"name": "Skischule X", "url": "https://x.example/", "lat": 47.7, "lon": 12.1},
                      {"name": "Verleih Y", "lat": 47.6, "lon": 12.0}])
    a = ansicht.anreise(LOIPE, g)
    assert a["auto"][0]["titel"] == "Parkplatz" and a["auto"][0]["text"] == "noch keiner bekannt"
    assert [z["titel"] for z in a["oev"]] == ["Ort"] and a["oev"][0]["knoepfe"][0][1] == "Fahrplan"
    # Skiverleih gehoert nicht zur Anreise; mit Website UND Koordinaten gibt es beide Knoepfe (Stefan 20.12.)
    assert [k[1] for k in a["ausruestung"][0]["knoepfe"]] == ["Website", "Navigation"]
    assert [k[1] for k in a["ausruestung"][1]["knoepfe"]] == ["Navigation"]
    assert not any("Verleih" in z["titel"] or "Skischule" in z["titel"] for z in a["auto"] + a["oev"])
    nur_osm = dict(GEBIET, verleih=[{"name": "Z", "url": "https://www.openstreetmap.org/node/1"}])
    assert [k[1] for k in ansicht.anreise(LOIPE, nur_osm)["ausruestung"][0]["knoepfe"]] == ["OpenStreetMap"]
    assert "Loipengebühr" not in str(a["auto"])


def test_loipengebuehr_ist_ein_band_mit_ja_nein_unbekannt_und_details():
    # Kachel zeigt nur ja/nein/unbekannt (Stefan 21.12.), der lange Text steht hinter "Details"; Technik hat keine Kachel mehr
    assert "Technik" not in [x["name"] for x in ansicht.kacheln(LOIPE, GEBIET)]
    assert [x["name"] for x in ansicht.kacheln(LOIPE)][-3:] == ["Schwierigkeit", "Rundkurs", "Flutlicht"]
    assert ansicht.gebuehr_info(GEBIET)["wort"] == "unbekannt"
    assert ansicht.gebuehr_info(dict(GEBIET, loipengebuehr={"eur": 7.5})) == {
        "wort": "ja", "kurz": "7,50 € pro Tag", "text": "", "url": "", "geprueft": "", "paesse": []}
    lang = {"eur": 0.0, "text": "nein (Merkmal 'Kostenfrei'); Shuttle kostenpflichtig", "url": "https://example.org/g", "geprueft_am": "2026-11-27"}
    i = ansicht.gebuehr_info(dict(GEBIET, loipengebuehr=lang))
    assert (i["wort"], i["kurz"], i["text"], i["geprueft"]) == ("nein", "kostenlos", lang["text"], "27.11.2026")
    assert ansicht.gebuehr_info({"loipengebuehr": {"eur": 10.0}})["kurz"] == "10 € pro Tag"
    assert "<small>Loipengebühr</small>" in APP and "function gebuehrKachel" in APP
    assert "gebuehrWort" not in APP


def test_kopf_der_statischen_seiten_hat_dieselben_tabs():
    vorlage = (Path(__file__).parent.parent / "loipen/generator/vorlagen/seite.html.j2").read_text(encoding="utf-8")
    index = (Path(__file__).parent.parent / "loipen/generator/static/index.html").read_text(encoding="utf-8")
    for tab in ("Heute", "Karte", "Loipen", "Statistik"):
        assert f">{tab}</a>" in vorlage and f">{tab}</a>" in index
    assert 'id="q"' in vorlage and 'name="suche"' in vorlage
