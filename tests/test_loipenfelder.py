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
def test_interner_beleg_erscheint_nicht_auf_der_seite():
    """Stefan 23.12.2026: Adresse nur intern, kein Link und kein Hinweis auf der Seite."""
    regel = {"gilt_fuer": "alle", "text": "kostenlos", "beleg_intern": "https://intern.example/a", "geprueft_am": "2026-12-23"}
    d = loipe(parken=[{"name": "P1", "lat": 47.7, "lon": 11.7}])
    loipenfelder.ergaenze(d, "q", "k", None, {("q", "k"): {"parkgebuehr": [regel]}})
    assert d["parken"][0]["gebuehr_text"] == "kostenlos"
    neu = loipe(lat=47.7, lon=11.7)
    loipenfelder.ergaenze(neu, "q", "k", None, {("q", "k"): {
        "parken": [{"name": "P2"}], "beleg_intern": "https://intern.example/b", "geprueft_am": "2026-12-23"}})
    assert neu["parken"][0]["name"] == "P2"
    assert "intern.example" not in repr(d) + repr(neu)


@pytest.mark.req("D27", ak=[1])
def test_alle_handdateien_sind_gueltig_und_belegt():
    from pathlib import Path

    erlaubt = {"schwierigkeit": {"leicht", "mittel", "schwer"}, "technik": {"klassisch", "skating", "beides"}}
    index = loipenfelder.lade(Path(__file__).resolve().parent.parent / "config")
    assert index
    for schluessel, h in index.items():
        if schluessel[0] == "parkplaetze":
            continue  # Nachschlageliste aus gebiete.yaml
        regeln = h.get("parkgebuehr") or []
        for r in regeln:   # jede Parkgebuehr-Regel hat Beleg, Datum und Text
            assert (r.get("url") or r.get("beleg_intern", "")).startswith("https://") and r.get("geprueft_am") and r.get("text"), schluessel
        for r in h.get("keine_angabe") or []:   # ehrliche Leer-Antwort: Beleg, Datum, Felder
            assert r.get("url", "").startswith("https://") and r.get("geprueft_am") and r.get("felder"), schluessel
        for feld in ("gpx_datei", "gpx_url"):   # Mitmach-Handschicht: Strecke nur mit Beleg (Quelle oder Link, Datum)
            if h.get(feld):
                b = (h.get("belege") or {}).get(feld) or {}
                assert (b.get("hinweis") or b.get("url")) and b.get("geprueft_am"), (schluessel, feld)
        if not set(h) <= {"parkgebuehr", "keine_angabe", "parkplatz_quelle", "gpx_datei", "gpx_url", "belege", "notizen"}:
            assert (h.get("url") or h.get("beleg_intern", "")).startswith("https://"), schluessel   # jeder Eintrag hat einen Beleg
            assert h.get("geprueft_am"), schluessel
        for feld, werte in erlaubt.items():
            assert h.get(feld) in (None, *werte), (schluessel, feld)
        for feld in ("rundkurs", "nachtloipe"):
            assert h.get(feld) in (None, True, False), (schluessel, feld)
        assert set(h) <= {*loipenfelder.FELDER, "parken", "parkgebuehr", "keine_angabe", "parkplatz_quelle", "url", "beleg_intern", "geprueft_am", "hinweis", "ersetze_im_gebiet",
                      "gpx_datei", "gpx_url", "belege", "notizen"}, schluessel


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
    for datei in loipenfelder.handdateien(Path(__file__).resolve().parent.parent / "config"):
        yaml.load(datei.read_text(encoding="utf-8"), Streng)


@pytest.mark.req("D28", ak=[1])
def test_parkgebuehr_je_loipe_fuellt_parkplaetze_ohne_gebuehr():
    hand = {("q", "k"): {"parkgebuehr": [{"text": "gebührenpflichtig, frei mit Ticket", "url": "http://x", "geprueft_am": "2026-12-10"}]}}
    d = loipe(parken=[{"name": "P", "lat": 1, "lon": 2, "gebuehr_text": None, "gebuehr_eur_tag": None},
                      {"name": "Q", "lat": 1, "lon": 2, "gebuehr_text": "2 €", "gebuehr_eur_tag": 2.0}])
    loipenfelder.ergaenze(d, "q", "k", None, hand)
    assert d["parken"][0]["gebuehr_text"] == "gebührenpflichtig, frei mit Ticket"
    assert d["parken"][1]["gebuehr_text"] == "2 €"  # eigene Angabe bleibt
    assert d["parken"][0]["gebuehr_von"]["url"] == "http://x"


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


def test_d28_parkgebuehr_je_gebiet_fuellt_nur_fehlende_gebuehren():
    d = {"parken": [{"name": "A", "gebuehr_eur_tag": None, "gebuehr_text": None},
                    {"name": "B", "gebuehr_eur_tag": None, "gebuehr_text": None},
                    {"name": "C", "gebuehr_eur_tag": None, "gebuehr_text": "kostenpflichtig laut OpenStreetMap"}]}
    hand = {("gebiete", "g"): {"parkgebuehr": [{"gilt_fuer": ["A", "C"], "text": "kostenlos", "url": "https://x", "geprueft_am": "2026-12-10"}]}}
    loipenfelder.ergaenze(d, "q", "k", None, hand, gebiet_slug="g")
    assert d["parken"][0]["gebuehr_text"] == "kostenlos" and d["parken"][0]["gebuehr_von"]["url"] == "https://x"
    assert d["parken"][1]["gebuehr_text"] is None                      # nicht genannt
    assert d["parken"][2]["gebuehr_text"].startswith("kostenpflichtig")  # vorhandene Angabe bleibt


@pytest.mark.req("D28", ak=[1])
def test_d28_nachgelesener_betrag_ersetzt_osm_angabe_ohne_betrag():
    def parken(regel):
        d = {"parken": [{"name": "A", "gebuehr_eur_tag": None, "gebuehr_text": "gebührenpflichtig laut OpenStreetMap"},
                        {"name": "A", "gebuehr_eur_tag": None, "gebuehr_text": "Tagesticket 5 €"},
                        {"name": "B", "gebuehr_eur_tag": None, "gebuehr_text": "kostenpflichtig laut OpenStreetMap"}]}
        hand = {("gebiete", "g"): {"parkgebuehr": [{**regel, "url": "https://x", "geprueft_am": "2026-12-23"}]}}
        loipenfelder.ergaenze(d, "q", "k", None, hand, gebiet_slug="g")
        return [p["gebuehr_text"] for p in d["parken"]]
    osm_a, eigen, osm_b = "gebührenpflichtig laut OpenStreetMap", "Tagesticket 5 €", "kostenpflichtig laut OpenStreetMap"
    assert parken({"gilt_fuer": ["A"], "text": "8 € am Tag"}) == ["8 € am Tag", eigen, osm_b]
    assert parken({"gilt_fuer": "alle", "text": "8 € am Tag"}) == [osm_a, eigen, osm_b]        # gilt nicht sicher fuer jeden Parkplatz
    assert parken({"gilt_fuer": ["A"], "text": "gebührenpflichtig"}) == [osm_a, eigen, osm_b]  # nicht genauer


def test_d28_parkgebuehr_nach_lage_fuer_parkplatz_ohne_namen():
    osm_text = "kostenpflichtig laut OpenStreetMap"
    d = {"parken": [{"name": "Parkplatz", "lat": 47.3270, "lon": 11.1772, "gebuehr_eur_tag": None, "gebuehr_text": osm_text},
                    {"name": "Parkplatz", "lat": 47.3300, "lon": 11.1772, "gebuehr_eur_tag": None, "gebuehr_text": osm_text}]}
    regel = {"gilt_fuer_lage": [[47.32702, 11.17721]], "text": "1 € je Stunde", "url": "https://x", "geprueft_am": "2026-12-23"}
    loipenfelder.ergaenze(d, "q", "k", None, {("gebiete", "g"): {"parkgebuehr": [regel]}}, gebiet_slug="g")
    assert [p["gebuehr_text"] for p in d["parken"]] == ["1 € je Stunde", osm_text]


def test_d28_keine_angabe_mit_beleg_zaehlt_im_pruefskript_als_gefuellt():
    from loipen.pflichtfelder import unbekannte
    d = {"schwierigkeit": "unbekannt", "technik": "beides", "laenge_km": 3.0, "rundkurs": True, "nachtloipe": False,
         "status": "offen", "status_klassisch": "offen", "status_skating": "offen", "gespurt_km": 3.0,
         "parken": [{"name": "P", "lat": 1, "lon": 1, "gebuehr_text": None, "gebuehr_eur_tag": None}]}
    assert set(unbekannte(d)) == {"schwierigkeit", "parkgebuehr"}
    hand = {("gebiete", "g"): {"keine_angabe": [{"felder": ["parkgebuehr", "schwierigkeit"], "url": "https://x",
                                                 "geprueft_am": "2026-12-10", "hinweis": "Ortsseite nennt nichts"}]}}
    loipenfelder.ergaenze(d, "q", "k", None, hand, gebiet_slug="g")
    assert unbekannte(d) == []
    assert d["keine_angabe"]["parkgebuehr"]["geprueft_am"] == "2026-12-10"


def test_d28_parkplatz_aus_loipenmanager_wird_mit_gebuehr_ergaenzt():
    d = {"lat": 48.9, "lon": 13.5, "parken": [{"name": "Parkplatz", "gebuehr_eur_tag": None, "gebuehr_text": None}]}
    hand = {("q", "7"): {"parkplatz_quelle": {"name": "Sportzentrum X", "gebuehr": "gebuehrenpflichtig"},
                         "url": "https://m/details.php?id=7", "geprueft_am": "2026-12-10"}}
    loipenfelder.ergaenze(d, "q", "7", None, hand)
    neu = d["parken"][-1]
    assert neu["name"] == "Sportzentrum X" and neu["geschaetzt"] is True and neu["gebuehr_text"] == "gebührenpflichtig laut Loipenmanager"
    assert d["felder_von"]["parken"]["url"] == "https://m/details.php?id=7"


@pytest.mark.req("D27", ak=[1])
def test_keine_angabe_je_loipe_und_gebiet_mit_parken():
    # Loipe: Liste von Feldnamen mit url/geprueft_am der Loipe; Gebiet: Liste von Eintraegen mit felder. Beides in einer Datei.
    hand = {("q", "k"): {"parken": [{"name": "P1"}], "keine_angabe": [{"felder": ["parkgebuehr"], "url": "http://x", "geprueft_am": "2026-12-10"}]},
            ("gebiete", "g"): {"keine_angabe": [{"felder": ["flutlicht"], "url": "http://g", "geprueft_am": "2026-12-10"}]}}
    d = loipe(lat=48.6, lon=13.5)
    loipenfelder.ergaenze(d, "q", "k", None, hand, "g")
    assert d["parken"][0]["geschaetzt"] is True and d["parken"][0]["name"] == "P1"
    assert d["keine_angabe"]["parkgebuehr"]["url"] == "http://x" and d["keine_angabe"]["flutlicht"]["url"] == "http://g"


@pytest.mark.req("D28", ak=[1])
def test_keine_angabe_im_listenformat_geht_auch_mit_url_auf_loipenebene():
    """Eine Loipe mit eigener url/geprueft_am (z. B. wegen parken) und keine_angabe im Listenformat darf nicht abstuerzen."""
    from loipen.pflichtfelder import unbekannte
    hand = {("q", "k"): {"url": "https://x/", "geprueft_am": "2026-12-10",
                         "keine_angabe": [{"felder": ["parkplatz", "parkgebuehr"], "url": "https://x/tour", "geprueft_am": "2026-12-10",
                                           "hinweis": "Seite nennt keinen Parkplatz"}]}}
    d = {"schwierigkeit": "leicht", "technik": "beides", "laenge_km": 3.0, "rundkurs": True, "nachtloipe": False,
         "status": "offen", "status_klassisch": "offen", "status_skating": "offen", "gespurt_km": 3.0, "parken": []}
    loipenfelder.ergaenze(d, "q", "k", None, hand)
    assert d["keine_angabe"]["parkplatz"]["url"] == "https://x/tour"
    assert "parkplatz" not in unbekannte(d) and "parkgebuehr" not in unbekannte(d)
