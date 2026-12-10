"""Pflichtfelder je Loipe: Handangaben fuellen Luecken."""

import pytest

from loipen import loipenfelder


def loipe(**kw):
    return {"schwierigkeit": "unbekannt", "technik": "unbekannt", "rundkurs": None, "nachtloipe": None,
            "laenge_km": None, "parken": [], **kw}


@pytest.mark.req("D27", ak=[1])
def test_hand_fuellt_nur_luecken_und_vermerkt_herkunft():
    hand = {("q", "k"): {"technik": "beides", "schwierigkeit": "leicht", "nachtloipe": False, "url": "http://x",
                         "geprueft_am": "2026-12-09"}}
    d = loipe(schwierigkeit="schwer")  # Quelle gibt "schwer": bleibt
    loipenfelder.ergaenze(d, "q", "k", None, hand)
    assert (d["schwierigkeit"], d["technik"], d["nachtloipe"]) == ("schwer", "beides", False)
    assert set(d["felder_von"]) == {"technik", "nachtloipe"}
    assert d["felder_von"]["technik"] == {"art": "hand", "url": "http://x", "geprueft_am": "2026-12-09"}


@pytest.mark.req("D27", ak=[1])
def test_hand_parken_wird_uebernommen():
    hand = {("q", "k"): {"parken": [{"name": "P1", "lat": 47.7, "lon": 11.7}]}}
    d = loipe()
    loipenfelder.ergaenze(d, "q", "k", None, hand)
    assert d["parken"][0]["name"] == "P1" and d["parken"][0]["quelle"] == "hand"
    assert d["felder_von"]["parken"]["art"] == "hand"


@pytest.mark.req("D27", ak=[1])
def test_gebietsvorgabe_und_parken_ohne_koordinate_nimmt_loipenstart_als_geschaetzt():
    hand = {("gebiete", "g"): {"technik": "beides", "nachtloipe": False, "hinweis": "keine beleuchtete Loipe genannt",
                               "parken": [{"name": "Parkplatz X"}]}}
    d = loipe(lat=47.7, lon=11.7)
    loipenfelder.ergaenze(d, "q", "k", None, hand, gebiet_slug="g")
    assert (d["technik"], d["nachtloipe"]) == ("beides", False)
    assert d["felder_von"]["nachtloipe"]["hinweis"] == "keine beleuchtete Loipe genannt"
    p = d["parken"][0]
    assert (p["name"], p["lat"], p["geschaetzt"]) == ("Parkplatz X", 47.7, True)
    ohne = loipe()  # ohne Loipenstart kein Parkplatz ohne Koordinate
    loipenfelder.ergaenze(ohne, "q", "k", None, hand, gebiet_slug="g")
    assert ohne["parken"] == []


@pytest.mark.req("D27", ak=[1])
def test_alle_handdateien_sind_gueltig_und_belegt():
    from pathlib import Path

    erlaubt = {"schwierigkeit": {"leicht", "mittel", "schwer"}, "technik": {"klassisch", "skating", "beides"}}
    index = loipenfelder.lade(Path(__file__).resolve().parent.parent / "config")
    assert index
    for schluessel, h in index.items():
        if schluessel[0] == "parkplaetze":
            continue  # Nachschlageliste aus gebiete.yaml
        assert h.get("url", "").startswith("https://"), schluessel   # jeder Eintrag hat einen Beleg
        assert h.get("geprueft_am"), schluessel
        for feld, werte in erlaubt.items():
            assert h.get(feld) in (None, *werte), (schluessel, feld)
        for feld in ("rundkurs", "nachtloipe"):
            assert h.get(feld) in (None, True, False), (schluessel, feld)
        assert set(h) <= {*loipenfelder.FELDER, "parken", "url", "geprueft_am", "hinweis", "keine_angabe", "parkgebuehr",
                     "ersetze_im_gebiet"}, schluessel


@pytest.mark.req("D27", ak=[1])
def test_handdateien_haben_keine_doppelten_schluessel():
    """Ein doppelter Schluessel in YAML ueberschreibt still den ersten Eintrag."""
    from collections import Counter
    from pathlib import Path

    import yaml

    class Streng(yaml.SafeLoader):
        pass

    def mapping(loader, node, deep=False):
        doppelt = [k for k, n in Counter(loader.construct_object(k) for k, _ in node.value).items() if n > 1]
        assert not doppelt, doppelt
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    Streng.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    for datei in (Path(__file__).resolve().parent.parent / "config" / "loipenfelder").glob("*.yaml"):
        yaml.load(datei.read_text(encoding="utf-8"), Streng)


@pytest.mark.req("D28", ak=[1])
def test_parkgebuehr_aus_quelle_fuellt_parkplaetze_ohne_gebuehr():
    hand = {("q", "k"): {"parkgebuehr": {"text": "gebührenpflichtig, frei mit Ticket", "eur_tag": None},
                         "url": "http://x", "geprueft_am": "2026-12-10"}}
    d = loipe(parken=[{"name": "P", "lat": 1, "lon": 2, "gebuehr_text": None, "gebuehr_eur_tag": None},
                      {"name": "Q", "lat": 1, "lon": 2, "gebuehr_text": "2 €", "gebuehr_eur_tag": 2.0}])
    loipenfelder.ergaenze(d, "q", "k", None, hand)
    assert d["parken"][0]["gebuehr_text"] == "gebührenpflichtig, frei mit Ticket"
    assert d["parken"][1]["gebuehr_text"] == "2 €"  # eigene Angabe bleibt
    assert d["felder_von"]["parkgebuehr"]["url"] == "http://x"
    ohne_beleg = loipe(parken=[{"name": "P", "lat": 1, "lon": 2}])
    loipenfelder.ergaenze(ohne_beleg, "q", "k", None, {("q", "k"): {"parkgebuehr": {"text": "x"}}})
    assert "gebuehr_text" not in ohne_beleg["parken"][0]


@pytest.mark.req("D28", ak=[1])
def test_hand_parken_ersetzt_nur_parkplaetze_im_gebiet():
    hand = {("q", "k"): {"ersetze_im_gebiet": True, "parken": [{"name": "Gasthof X", "gebuehr_text": "kostenlos"}]}}
    d = loipe(lat=47.4, lon=15.7, parken=[{"name": "Parkplatz im Gebiet", "lat": 1, "lon": 2, "im_gebiet": True}])
    loipenfelder.ergaenze(d, "q", "k", None, hand)
    assert [p["name"] for p in d["parken"]] == ["Gasthof X"]
    echt = loipe(lat=47.4, lon=15.7, parken=[{"name": "OSM-Parkplatz", "lat": 1, "lon": 2}])
    loipenfelder.ergaenze(echt, "q", "k", None, hand)
    assert [p["name"] for p in echt["parken"]] == ["OSM-Parkplatz"]
    ohne_start = loipe(parken=[{"name": "Parkplatz im Gebiet", "lat": 1, "lon": 2, "im_gebiet": True}])
    loipenfelder.ergaenze(ohne_start, "q", "k", None, hand)
    assert [p["name"] for p in ohne_start["parken"]] == ["Parkplatz im Gebiet"]
