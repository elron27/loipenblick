"""Themenseiten und eigene Gebietstexte (B17 AK 11 und 12), ohne Datenbank und Netz."""

import re
import sys
from datetime import date
from pathlib import Path

import pytest

from loipen.generator import seiten
from loipen.generator.themen import MIN_SCHNEETAGE, baue_themen
from loipen.konfig import CONFIG_DIR, lade_yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import schneetage  # noqa: E402


def loipe(nr, name, status="offen", nacht=False):
    return {"id": nr, "name": name, "status": status, "nachtloipe": nacht, "laenge_km": 3.0, "technik": "beides",
            "quelle": {"name": f"Quelle {nr}", "url": f"https://example.org/{nr}"}}


def gebiet(slug, *loipen, **extra):
    return {"slug": slug, "name": slug.title(), "loipen": list(loipen), "beleuchtet": [], "nur_test": None, **extra}


def daten(*gebiete):
    return {"regionen": {"r": {"region": {"slug": "r", "name": "R", "land": "DE", "bundesland": "Bayern"},
                               "gebiete": list(gebiete)}}}


def messung(tage):
    return {"station": "Station", "hoehe_m": 900, "dienst": "dwd", "tage": tage, "min": 5, "max": 121, "winter": 10}


@pytest.mark.req("B17", ak=11)
def test_nachtloipen_mit_zeiten_quellen_und_ohne_testgebiete():
    d = daten(gebiet("a", loipe(1, "Flutlicht", nacht=True), loipe(2, "Tagloipe"),
                     beleuchtet=[{"name": "Flutlicht", "zeiten": "Di 17 bis 20 Uhr"}, {"name": "Ohne Zeit"}]),
              gebiet("b", loipe(3, "Zu", status="geschlossen", nacht=True)),
              gebiet("geheim", loipe(4, "Test", nacht=True), nur_test="nur Test"))
    t = baue_themen(d, {})["nachtloipen"]
    assert t["absaetze"][0].startswith("2 Loipen") and "1 davon" in t["absaetze"][0]
    zeiten, bayern = t["gruppen"]
    assert [e["rechts"] for e in zeiten["eintraege"]] == ["Di 17 bis 20 Uhr"]
    assert [e["id"] for e in bayern["eintraege"]] == [1, 3] and bayern["offen"] == 1  # befahrbare zuerst
    assert [q["name"] for q in t["quellen"]] == ["Quelle 1", "Quelle 3"]
    assert t["gebiete"] == {"a", "b"}


@pytest.mark.req("B17", ak=11)
def test_schneesicher_nur_mit_messwerten_und_absteigend():
    d = daten(*(gebiet(s, loipe(i, s)) for i, s in enumerate(["wenig", "genau", "viel", "ohne"])))
    tage = {"von": "2016/17", "bis": "2025/26",
            "gebiete": {"wenig": messung(MIN_SCHNEETAGE - 1), "genau": messung(MIN_SCHNEETAGE), "viel": messung(100)}}
    t = baue_themen(d, tage)["schneesichere-loipen"]
    assert [e["slug"] for e in t["gruppen"][0]["eintraege"]] == ["viel", "genau"]
    assert [q["name"] for q in t["quellen"]] == ["Deutscher Wetterdienst"]


@pytest.mark.req("B17", ak=11)
def test_mit_hund_nennt_loipen_und_verbote():
    regel = {"erlaubt": False, "text": "nicht erlaubt", "url": "https://www.example.org/regeln"}
    d = daten(gebiet("a", loipe(1, "Hundeloipe Dorf"), loipe(2, "Rennstrecke Schlittenhunderennen")),
              gebiet("b", {**loipe(3, "Waldrunde", status="geschlossen"), "details": {"merkmale": ["hundeloipe"]}}),
              gebiet("c", loipe(4, "Talrunde"), hunde=regel),
              gebiet("d", loipe(5, "Moos"), hunde={**regel, "erlaubt": True, "text": "nur auf der Hundeloipe A3"}))
    t = baue_themen(d, {})["langlaufen-mit-hund"]
    hundeloipen, regeln = t["gruppen"]
    assert [e["id"] for e in hundeloipen["eintraege"]] == [1, 3]
    assert {e["slug"]: e["rechts"] for e in regeln["eintraege"]} == {"c": "nicht erlaubt", "d": "nur Hundeloipe"}
    assert any(q["name"] == "example.org" for q in t["quellen"]) and t["gebiete"] == {"a", "b", "c", "d"}


def parkplatz(name, text, quelle="OpenStreetMap", entfernung=100, **extra):
    return {"name": name, "lat": 47.0, "lon": 11.0, "gebuehr_text": text, "quelle": quelle, "entfernung_m": entfernung,
            "url": f"https://example.org/{name}", **extra}


@pytest.mark.req("B17", ak=11)
def test_frei_parken_nur_ohne_bedingung_und_nah_an_der_loipe():
    osm = "kostenlos laut OpenStreetMap"
    d = daten(
        gebiet("hand", {**loipe(1, "x"), "parken": [parkplatz("Nah", osm)]},
               parkplaetze=[parkplatz("Bad", "kostenfrei", "hand", None)], loipengebuehr={"eur": 0}),
        gebiet("osm", {**loipe(2, "x"), "parken": [parkplatz("Weit", osm, entfernung=501), parkplatz("Wald", osm)]}),
        gebiet("haken", {**loipe(3, "x"), "parken": [
            parkplatz("A", "1 Stunde kostenlos, dann 5 €"), parkplatz("B", "4 € am Tag, für Gäste kostenlos"),
            parkplatz("C", "in der Wintersaison gebührenfrei, nur 1 € Buchungsgebühr", "hand", gebuehr_eur_tag=0),
            parkplatz("D", osm, entfernung=None),
            {**parkplatz("E", "kostenlos", entfernung=501), "url": "https://www.openstreetmap.org/node/1"}]}))
    t = baue_themen(d, {})["kostenlos-parken"]
    hand, bayern = t["gruppen"]
    assert [(e["slug"], e["klein"], e["befahrbar"]) for e in hand["eintraege"]] == [("hand", "Bad", "Loipe auch ohne Gebühr")]
    assert [(e["slug"], e["klein"], e["rechts"]) for e in bayern["eintraege"]] == [
        ("osm", "Wald, 100 m von der Loipe", "1 Parkplatz")]
    assert t["gebiete"] == {"hand", "osm"} and t["quellen"][-1]["name"] == "© OpenStreetMap-Mitwirkende"


@pytest.mark.req("B17", ak=11)
def test_heute_offen_sortiert_nach_kilometern_und_bleibt_ohne_offene_loipe():
    d = daten(gebiet("klein", {**loipe(1, "x"), "quelle_stand": "2026-12-21T16:37+01:00"}),
              gebiet("gross", loipe(2, "x"), {**loipe(3, "y", status="eingeschraenkt"), "laenge_km": 20.0}),
              gebiet("zu", loipe(4, "x", status="geschlossen")))
    themen = baue_themen(d, {})
    t = themen["heute-offen-bayern"]
    offen, zu = t["gruppen"]
    assert [(e["slug"], e["rechts"], e["klein"]) for e in offen["eintraege"]] == [
        ("gross", "23 km", "R · Quelle ohne Datum"), ("klein", "3 km", "R · Stand 21.12.")]
    assert [e["slug"] for e in zu["eintraege"]] == ["zu"]
    assert t["absaetze"][0].startswith("3 von 4 Loipen in Bayern")
    assert "heute-offen-tirol" not in themen  # kein Gebiet dort, keine leere Seite
    alles_zu = baue_themen(daten(gebiet("zu", loipe(4, "x", status="geschlossen"))), {})["heute-offen-bayern"]
    assert "gerade keine" in alles_zu["absaetze"][0]


@pytest.mark.req("B17", ak=11)
def test_thema_ohne_treffer_erzeugt_keine_seite():
    assert set(baue_themen(daten(gebiet("a", loipe(1, "Tagloipe"))), {})) == {"heute-offen-bayern"}


@pytest.mark.req("B17", ak=12)
def test_gebietstexte_halten_die_regeln_ein():
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    tage = lade_yaml(CONFIG_DIR / "schneetage.yaml")["gebiete"]
    texte = lade_yaml(CONFIG_DIR / "gebietstexte.yaml")
    assert texte
    for slug, eintrag in texte.items():
        assert slug in gebiete, slug
        t = seiten.eigener_text(eintrag, tage.get(slug))
        assert t, f"{slug}: Text braucht Schneetage, die es nicht gibt"
        assert 200 <= len(t["text"]) <= 700, f"{slug}: {len(t['text'])} Zeichen"
        assert not re.search(r"€|\bEuro\b|\d Uhr|\d:\d\d", t["text"]), f"{slug}: Preis oder Uhrzeit veraltet im Text"
        assert t["quellen"] and all(q["url"].startswith("https://") for q in t["quellen"]), slug
    anfaenge = [t["text"].split()[:4] for t in texte.values()]
    assert len({tuple(a) for a in anfaenge}) == len(anfaenge)  # keine Schablone


@pytest.mark.req("B17", ak=12)
def test_text_ohne_messreihe_bleibt_weg():
    eintrag = {"text": "An {station} lagen {tage} Tage.", "stand": date(2026, 12, 23), "quellen": []}
    assert seiten.eigener_text(eintrag, None) is None
    t = seiten.eigener_text(eintrag, messung(90))
    assert t["text"] == "An Station lagen 90 Tage." and t["quellen"][0]["name"] == "Deutscher Wetterdienst"
    assert seiten.eigener_text(None, messung(90)) is None
    hoch = seiten.eigener_text({**eintrag, "text": "Auf {hoehe} m."}, {**messung(90), "hoehe_m": 1560})
    assert hoch["text"] == "Auf 1.560 m."


@pytest.mark.req("B17", ak=11)
def test_schneetage_auswertung():
    assert schneetage.letzte_winter(date(2026, 12, 23)) == list(range(2016, 2026))
    assert schneetage.letzte_winter(date(2027, 3, 1))[-1] == 2025  # laufender Winter zaehlt noch nicht
    werte = {}
    for j in range(2016, 2026):
        for i, t in enumerate(schneetage.winter_tage(j)):
            werte[t] = 15.0 if i < 50 + (j - 2016) else 14.0
    e = schneetage.auswerten(werte, list(range(2016, 2026)))
    assert (e["min"], e["max"], e["winter"]) == (50, 59, 10) and e["tage"] == 54
    # drei Winter mit zu vielen Luecken: nur sieben brauchbar, also keine Angabe
    for j in (2016, 2017, 2018):
        for t in schneetage.winter_tage(j)[:30]:
            del werte[t]
    assert schneetage.auswerten(werte, list(range(2016, 2026))) is None


@pytest.mark.req("B17", ak=11)
def test_schneetage_station_muss_nah_und_auf_aehnlicher_hoehe_sein():
    ort = {"lat": 47.64, "lon": 11.75, "hoehe_m": 800}
    station = {"dienst": "dwd", "lat": 47.62, "lon": 11.68, "hoehe_m": 900}
    assert schneetage.passt(ort, station)
    assert not schneetage.passt(ort, {**station, "hoehe_m": 1001})
    assert not schneetage.passt(ort, {**station, "lat": 47.80})
    assert not schneetage.passt(ort, {**station, "dienst": "slf"})  # Schweiz: hoechstens 5 km


@pytest.mark.req("B17", ak=11)
def test_schneetage_leser():
    geo = "time,station,sh,sh_manu,substation\n2024-12-01T00:00+00:00,87,-1,,1\n2024-12-02T00:00+00:00,87,,12,1\n2024-12-03T00:00+00:00,87,,,1\n"
    assert schneetage.lies_geosphere(geo) == {date(2024, 12, 1): 0.0, date(2024, 12, 2): 12.0}
    slf = "station_code,measure_date,hyear,HS,HN_1D,HNW_1D\n5DF0,2026-12-19 06:00:00+00:00,2027,49.0,0.0,\n5DF0,2026-12-20 06:00:00+00:00,2027,,,\n"
    assert schneetage.lies_slf(slf) == {date(2026, 12, 19): 49.0}


@pytest.mark.req("B17", ak=11)
def test_heute_offen_fuer_alle_weiteren_laender():
    """Jedes Bundesland mit Gebieten hat eine eigene Seite, damit neue Regionen in Google und in der Sitemap stehen."""
    def regionen(*orte):
        return {"regionen": {name: {"region": {"slug": name, "name": name, "land": land, "bundesland": bl},
                                    "gebiete": [gebiet(name + "-g", loipe(i, "x"))]}
                             for i, (name, land, bl) in enumerate(orte)}}
    d = regionen(("vbg", "AT", "Vorarlberg"), ("ooe", "AT", "Oberösterreich"), ("bw", "DE", "Baden-Württemberg"),
                 ("th", "DE", "Thüringen"), ("sn", "DE", "Sachsen"), ("nrw", "DE", "Nordrhein-Westfalen"))
    themen = baue_themen(d, {})
    assert {a for a in themen if a.startswith("heute-offen")} == {
        "heute-offen-vorarlberg", "heute-offen-oberoesterreich-niederoesterreich",
        "heute-offen-baden-wuerttemberg", "heute-offen-mittelgebirge"}
    assert themen["heute-offen-mittelgebirge"]["absaetze"][0].startswith("3 von 3 Loipen in Thüringen, Sachsen")
    assert themen["heute-offen-vorarlberg"]["gebiete"] == {"vbg-g"}
