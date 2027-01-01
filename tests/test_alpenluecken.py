"""P80-P84, P29 (24.12.2026): Luecken gegenueber loipe.it im Alpenraum. Alle Seiten sind echte Schnappschuesse vom 24.12.2026
(tests/fixtures/<quelle>/2026-12-24/, Oberoesterreich gekuerzt auf Ueberschrift, Loipenbericht und Loipenliste)."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.oberoesterreich import OberoesterreichAdapter, bericht, zustand
from loipen.adapters.salzburgerland_orte import tag
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, MCO_LISTE, SEITEN_QUELLEN, FixtureFetcher

WIEN = ZoneInfo("Europe/Vienna")
JETZT = datetime(2026, 12, 24, 14, 0, tzinfo=WIEN)
MCO = ("salzburger-sportwelt", "hochkoenig", "grossarltal", "mittersill", "wildkogel")
NEU = (*MCO, "lammertal", "raurisertal", "oberoesterreich", "alpenregion-klostertal", "alpenregion-brandnertal")
O, G, U = Status.OFFEN, Status.GESCHLOSSEN, Status.UNBEKANNT


def quelle(key: str) -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == key)


def lauf(key: str, ersetze: dict | None = None, config: dict | None = None, adapter=None):
    q = quelle(key)
    fetcher = FixtureFetcher(key, q["base_url"], seiten=SEITEN_QUELLEN.get(key), ersetze=ersetze)
    return (adapter or ADAPTERS[q["adapter"]]).run(q["base_url"], {**q["config"], **(config or {})}, fetcher)


def seite(key: str, datei: str) -> str:
    return (FIXTURES / key / "2026-12-24" / datei).read_text(encoding="utf-8")


def ooe(**kw):
    return lauf("oberoesterreich", adapter=OberoesterreichAdapter(uhr=lambda: JETZT.timestamp()), **kw)


def je_name(ergebnis) -> dict:
    return {d.name: d for d in ergebnis.loipen}


# ---------- P80: Tourenliste desselben Baukastens ----------

@pytest.mark.req("P80", ak=1)
def test_p80_sportwelt_zustand_laenge_und_gebiet():
    r = lauf("salzburger-sportwelt")
    d = je_name(r)
    assert len(r.loipen) == 40 and r.warnungen == [] and r.vollstaendig
    assert (d["Sonnenloipe Neuberg (64)"].status, d["Sonnenloipe Neuberg (64)"].gebiet_slug) == (O, "filzmoos")
    assert (d["Ortsloipe Flachau (43)"].status, d["Ortsloipe Flachau (43)"].laenge_km) == (G, 1.2)
    assert d["Gnadenalm Loipe schwarz (29)"].gebiet_slug == "gnadenalm"
    assert d["Gnadenalm Loipe schwarz (29)"].schwierigkeit == Schwierigkeit.SCHWER
    assert d["Höhenloipe Rossbrand (67)"].gebiet_slug == "rossbrand"
    assert d["Pöttlerloipe (35)"].gebiet_slug == "eben-im-pongau"  # Quelle: "35 | Poettlerloipe"
    assert all(47.2 < x.lat < 47.5 and 13.1 < x.lon < 13.6 for x in r.loipen)


@pytest.mark.req("P80", ak=1)
def test_p80_wildkogel_laenge_in_metern():
    d = je_name(lauf("wildkogel"))
    assert d["Loipe Markteinstieg Stockerfeld"].laenge_km == 0.91  # Quelle: "910,77 m"
    assert d["Loipe Einöd"].laenge_km == 5.12
    assert {x.status for x in d.values()} == {G}


@pytest.mark.req("P80", ak=1)
def test_p80_hochkoenig_und_grossarltal():
    d = je_name(lauf("hochkoenig"))
    assert len(d) == 11 and d["Birgkarloipe"].status == O and d["Birgkarloipe"].gebiet_slug == "dienten"
    assert d["Praterloipe"].status == G and d["Höhenloipe am Arthurhaus"].gebiet_slug == "arthurhaus"
    assert [x.status for x in lauf("grossarltal").loipen] == [G, G]


@pytest.mark.req("P80", ak=2)
def test_p80_doppelte_strecken_fehlen_und_ohne_zustand_bleibt_unbekannt():
    alle = {t["pageName"].rsplit("/", 1)[-1].removesuffix(".html")
            for t in json.loads(seite("salzburger-sportwelt", "touren.json"))["items"]}
    auslassen = quelle("salzburger-sportwelt")["config"]["auslassen"]
    assert set(auslassen) <= alle and not set(auslassen) & {d.source_key for d in lauf("salzburger-sportwelt").loipen}
    r = lauf("mittersill")
    assert len(r.loipen) == 7 and {d.status for d in r.loipen} == {U}
    assert all(not d.unbekannte_begriffe for d in r.loipen)


@pytest.mark.req("P80", ak=2)
def test_p80_jede_zuordnung_trifft_eine_loipe():
    for key in MCO:
        keys = {d.source_key for d in lauf(key).loipen}
        assert set(quelle(key)["config"].get("gebiet_je_loipe", {})) <= keys, key


@pytest.mark.req("P80", ak=3)
def test_p80_unvollstaendige_oder_leere_liste_wird_gemeldet():
    daten = json.loads(seite("hochkoenig", "touren.json"))
    daten["items"] = daten["items"][:5]
    r = lauf("hochkoenig", ersetze={f"{MCO_LISTE}7": json.dumps(daten)})
    assert len(r.loipen) == 5 and not r.vollstaendig and "6 Eintraege fehlen" in r.warnungen[0]
    r = lauf("hochkoenig", ersetze={f"{MCO_LISTE}7": '{"entries": 0, "items": []}'})
    assert not r.vollstaendig and r.warnungen


# ---------- P81: Lammertal ----------

@pytest.mark.req("P81", ak=1)
def test_p81_lammertal_zustand_tag_technik():
    r = lauf("lammertal")
    d = {(x.gebiet_slug, x.name): x for x in r.loipen}
    assert len(r.loipen) == 22 and r.warnungen == []
    x = d["st-martin-tennengebirge", "Panoramaloipe"]
    assert (x.status, x.laenge_km, x.technik, x.schwierigkeit) == (O, 5.4, Technik.KLASSISCH, Schwierigkeit.MITTEL)
    assert x.quelle_aktualisiert_at.date() == date(2026, 12, 24)
    assert d["postalm", "Panoramaloipe"].status == G and d["postalm", "Lienbachloipe"].status == O
    x = d["abtenau", "Egelseeloipe"]
    assert (x.status, x.quelle_aktualisiert_at, x.unbekannte_begriffe) == (U, None, [])
    assert len({x.source_key for x in r.loipen}) == 22  # Panoramaloipe gibt es in St. Martin und auf der Postalm


@pytest.mark.req("P81", ak=1)
def test_p81_unbekannte_zustandsklasse_wird_gemeldet():
    html = seite("lammertal", "langlaufen.html").replace("trail-open", "trail-maintenance")
    r = lauf("lammertal", ersetze={"de/winter/langlaufen.html": html})
    assert O not in {d.status for d in r.loipen} and ("status", "trail-maintenance") in r.loipen[0].unbekannte_begriffe


@pytest.mark.req("P81", ak=2)
def test_p81_gosau_ausgelassen_unbekannter_ort_gewarnt():
    assert not [d for d in lauf("lammertal").loipen if d.startpunkt == "Gosau"]
    r = lauf("lammertal", config={"auslassen_orte": []})
    assert len(r.loipen) == 22 and len([w for w in r.warnungen if "Gosau" in w]) == 5


@pytest.mark.req("P81", ak=3)
def test_p81_kein_verweis_auf_outdooractive():
    r = lauf("lammertal")
    assert not [d for d in r.loipen if "outdooractive" in f"{d.source_url} {d.rohtext} {d.hinweis}".lower()]
    leer = lauf("lammertal", ersetze={"de/winter/langlaufen.html": "<html><body>Wartung</body></html>"})
    assert not leer.vollstaendig and leer.warnungen


# ---------- P82: Oberoesterreich ----------

@pytest.mark.req("P82", ak=1)
def test_p82_loipenbericht_und_schild():
    r = ooe()
    d = je_name(r)
    assert r.warnungen == [] and r.vollstaendig and len(r.loipen) == 170
    x = d["Hinterstoder Talloipe - H1"]
    assert (x.status, x.quelle_aktualisiert_at.date(), x.schneehoehe_cm, x.gebiet_slug) == (O, date(2026, 12, 22), 20, "hinterstoder")
    assert d["Gosau Dorfloipe"].status == O and d["Gosau Sonnenloipe"].status == G  # Bericht "ja", ohne Schild
    assert d["Zölskogelloipe - RW1"].status == G                                    # Bericht "nein" vom 22.12.
    assert "Gosauschmied Winterwanderweg" not in d


@pytest.mark.req("P82", ak=2)
def test_p82_ohne_bericht_vom():
    d = je_name(ooe())
    x = d["Almtalloipe Mühldorf"]                         # "Loipen in Betrieb: nein" ohne Datum: geschlossen ohne Stand
    assert (x.status, x.quelle_aktualisiert_at) == (G, None)
    assert d["Loipennetz Weyer"].status == U              # "ja" ohne Datum
    assert d["Sepp Hones Loipe"].status == U              # Schild "in Betrieb", Bericht vom 02.12. sagt "nein"


@pytest.mark.req("P82", ak=2)
def test_p82_zustandsregeln():
    neu, alt = "22.12.2026", "10.03.2026"

    def z(schild, betrieb, vom, mit_schild=False, anzahl=3):
        return zustand(schild, {"Loipen in Betrieb": betrieb, "Bericht vom": vom}, mit_schild, anzahl, JETZT)

    assert z("in Betrieb", "ja", neu, True) == O
    assert z("in Betrieb", "ja", alt, True) == U and z("in Betrieb", "ja", "", True) == U
    assert z("in Betrieb", "ja", "17.12.2026", True) == O and z("in Betrieb", "ja", "16.12.2026", True) == U
    assert z("", "ja", "05.12.2026", anzahl=1) == U
    assert z("", "ja", neu, True) == G
    assert z("", "ja", neu) == U and z("", "ja", neu, anzahl=1) == O
    assert z("", "nein", neu) == G and z("", "nein", alt) == U
    assert z("", "nein", "") == G and z("in Betrieb", "nein", "", True) == U and z("", "", "") == U
    assert z("", "", neu) == U
    assert tag("Bericht vom: 31.02.2026") is None


@pytest.mark.req("P82", ak=3)
def test_p82_gebiet_ohne_liste_und_loipe_in_zwei_gebieten():
    r = ooe()
    assert je_name(r)["Loipennetz Langbathsee"].gebiet_slug == "langbathsee"
    assert len([d for d in r.loipen if d.name == "Verbindungsloipe Schwarzenberg - Klaffer"]) == 1
    # Nur das zweite Gebiet meldet: dessen Meldung zaehlt
    pfad = "430001699/loipennetz-schwarzenberg-am-boehmerwald"
    html = seite("oberoesterreich", "loipennetz-schwarzenberg-am-boehmerwald.html").replace(
        "<strong>Basis-Daten</strong>",
        '<strong>Basis-Daten</strong><div class="row"><div>Bericht vom:</div><div>23.12.2026</div></div>', 1)
    r = ooe(ersetze={f"oesterreich-poi/detail/{pfad}.html": html})
    x = je_name(r)["Verbindungsloipe Schwarzenberg - Klaffer"]
    assert (x.status, x.gebiet_slug) == (G, "schwarzenberg-boehmerwald")


@pytest.mark.req("P82", ak=4)
def test_p82_stammdaten_aus_der_tourenseite():
    import sys

    sys.path.insert(0, str(CONFIG_DIR.parent / "scripts"))
    from oberoesterreich_loipen import lies_tour

    tour = lies_tour(seite("oberoesterreich", "touren/430001063.html"))
    assert tour == {"km": 25.0, "schwierigkeit": "mittel", "technik": "klassisch", "lat": 47.70272, "lon": 14.15715}
    x = je_name(ooe())["Hinterstoder Talloipe - H1"]
    assert (x.laenge_km, x.technik, x.schwierigkeit) == (25.0, Technik.KLASSISCH, Schwierigkeit.MITTEL)
    stamm = lade_yaml(CONFIG_DIR / "oberoesterreich-loipen.yaml")["loipen"]
    assert len(stamm) > 130 and {k for v in stamm.values() for k in v} <= {"km", "schwierigkeit", "technik", "lat", "lon"}


@pytest.mark.req("P82", ak=5)
def test_p82_ausfall_eines_gebiets():
    r = ooe(ersetze={"oesterreich-poi/detail/430009608/langlaufloipen-hinterstoder.html": "<html><body>Wartung</body></html>"})
    assert not r.vollstaendig and "Loipenbericht fehlt" in r.warnungen[0] and len(r.loipen) == 166
    # B28: die Loipen der anderen Gebiete wurden gelesen, ihr "unbekannt" gilt trotz Teillauf
    assert all(d.zustand_gelesen for d in r.loipen)


@pytest.mark.req("P82", ak=1)
def test_p82_alter_bericht_ist_kein_beleg_fuer_heute():
    pfad = "oesterreich-poi/detail/430009608/langlaufloipen-hinterstoder.html"
    html = seite("oberoesterreich", "langlaufloipen-hinterstoder.html").replace("22.12.2026", "10.03.2026")
    x = je_name(ooe(ersetze={pfad: html}))["Hinterstoder Talloipe - H1"]
    assert (x.status, x.schneehoehe_cm, x.gespurt_klassisch_km) == (U, None, None)


@pytest.mark.req("P82", ak=3)
def test_p82_unerwartet_fehlende_loipenliste_wird_gemeldet():
    pfad = "oesterreich-poi/detail/430009608/langlaufloipen-hinterstoder.html"
    html = seite("oberoesterreich", "langlaufloipen-hinterstoder.html").replace("ttgCollapseLoipen'", "x'").replace('ttgCollapseLoipen"', 'x"')
    r = ooe(ersetze={pfad: html})
    assert not r.vollstaendig and "Loipenliste fehlt" in r.warnungen[0]



def test_p82_jede_seite_hat_einen_loipenbericht():
    from parsel import Selector

    for ort in quelle("oberoesterreich")["config"]["orte"]:
        html = seite("oberoesterreich", ort["pfad"].split("/")[1] + ".html")
        assert bericht(Selector(html)).get("Loipen in Betrieb") in ("ja", "nein"), ort


# ---------- P83: Klostertal und Brandnertal ----------

@pytest.mark.req("P83", ak=1)
def test_p83_nur_loipen_aus_dem_oeffnungsstatus():
    r = lauf("alpenregion-klostertal")
    d = {(x.gebiet_slug, x.name): x.status for x in r.loipen}
    assert r.warnungen == [] and d == {
        ("kloesterle", "Schattahalb Loipe"): O, ("kloesterle", "Sunnahalb Loipe"): G, ("kloesterle", "Übungsloipe"): G,
        ("dalaas", "Langlaufloipe Alfenz - 1. Abschnitt"): G, ("kloesterle", "Langlaufloipe Alfenz - 2. Abschnitt"): O,
        ("braz", "Tobelfeld & Oberfeld Loipe"): G}
    assert r.loipen[2].startpunkt == "Wald am Arlberg"
    r = lauf("alpenregion-brandnertal")
    assert {(x.gebiet_slug, x.status, x.laenge_km) for x in r.loipen} == {("buerserberg", G, 4.37), ("buers", G, 3.96)}


# ---------- P84: Rauris ----------

@pytest.mark.req("P84", ak=1)
def test_p84_genannte_loipe_offen_die_anderen_geschlossen():
    r = lauf("raurisertal")
    assert [(d.name, d.status, d.laenge_km, d.gebiet_slug) for d in r.loipen] == [
        ("L1 Rauris Loipe", G, 4.0, "rauris"), ("L2 Bucheben Loipe", G, 14.0, "rauris"),
        ("L3 Lohningwiese Loipe", G, 12.0, "rauris-bodenhaus"), ("L4 Bodenhaus Sonnenloipe", O, 4.0, "rauris-bodenhaus")]
    assert {d.quelle_aktualisiert_at.date() for d in r.loipen} == {date(2026, 12, 21)} and r.warnungen == []


@pytest.mark.req("P84", ak=2)
@pytest.mark.parametrize("alt, neu", [("(Stand 21.12.2026)", ""), ("L4 – Bodenhaus", "alle Loipen"),
                                      ("im Raurisertal geöffnet", "im Raurisertal geschlossen"),
                                      ("im Raurisertal geöffnet", "im Raurisertal nicht geöffnet"),
                                      ("L4 – Bodenhaus", "L1 bis L4")])
def test_p84_unklare_info_bleibt_unbekannt(alt, neu):
    html = seite("raurisertal", "langlauf.html")
    assert alt in html
    r = lauf("raurisertal", ersetze={"de/winter/aktiv-im-winter/langlauf": html.replace(alt, neu)})
    assert len(r.loipen) == 4 and {d.status for d in r.loipen} == {U} and r.warnungen


@pytest.mark.req("P84", ak=2)
def test_p84_seite_ohne_tabelle():
    r = lauf("raurisertal", ersetze={"de/winter/aktiv-im-winter/langlauf": "<html><body>Wartung</body></html>"})
    assert not r.vollstaendig and r.loipen == []


# ---------- P29: neun weitere Orte ----------

@pytest.mark.req("P29", ak=1)
def test_p29_neun_orte_ergaenzt():
    r = lauf("myswitzerland")
    neu = {"bivio": 3, "bugnenets-savagnieres": 3, "mont-soleil-mont-crosin": 9, "champery-morgins": 4, "pres-d-orvin": 5,
           "val-de-travers": 4, "la-brevine": 14, "la-sagne": 10, "vue-des-alpes": 5}  # Hundeloipe zaehlt nicht
    assert {g: len([d for d in r.loipen if d.gebiet_slug == g]) for g in neu} == neu
    assert {d.quelle_aktualisiert_at.date() for d in r.loipen if d.gebiet_slug in neu} == {date(2026, 12, 24)}


# ---------- gemeinsam ----------

@pytest.mark.req("P80", ak=4)
@pytest.mark.req("P81", ak=3)
@pytest.mark.req("P82", ak=5)
@pytest.mark.req("P83", ak=2)
@pytest.mark.req("P84", ak=2)
def test_neue_quellen_ausstehend_mit_beleg_regel_und_kontaktliste():
    kontakte = (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")
    belegt = set()
    for key in NEU:
        q = quelle(key)
        assert q["nutzung"]["erlaubnis"] in ("ausstehend", "liegt_vor") and q["nutzung"]["robots"] == "erlaubt", key
        assert q["base_url"].split("//www.")[1].split("/")[0] in kontakte, key
        if q["config"]["offen_beleg"] == "quelle_belegt":
            belegt.add(key)
    # neue Quellen starten mit pflicht (AGENT.md 9.2); Ausnahme: gepflegte, gemischte Listen (26.12.2026)
    assert belegt <= {"salzburger-sportwelt", "hochkoenig", "saalachtal", "lungau", "zell-am-see-kaprun"}


def test_neue_gebiete_haben_loipen_und_liegen_in_der_naehe():
    from loipen.osm import km

    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    for key in NEU:
        for d in lauf(key).loipen:
            g = gebiete[d.gebiet_slug]
            if d.lat:
                assert km((d.lat, d.lon), (g["lat"], g["lon"])) < 12, (d.name, d.gebiet_slug)


@pytest.mark.req("D27", ak=[1])
@pytest.mark.parametrize("gebiet,quelle,key,feld,wert", [
    ("rauris", "raurisertal", "l2", "schwierigkeit", "mittel"),
    ("vorderstoder", "oberoesterreich", "430001059", "rundkurs", True),
    ("dalaas", "alpenregion-klostertal", "langlaufloipe-alfenz-1-abschnitt-dalaas", "laenge_km", 8.4),
])
def test_belegte_handangaben_der_alpenquellen(gebiet, quelle, key, feld, wert):
    from pathlib import Path

    from loipen import loipenfelder

    hand = loipenfelder.lade(Path(__file__).resolve().parent.parent / "config")
    angabe = hand[(quelle, key)]
    assert angabe[feld] == wert and angabe["url"].startswith("https://") and angabe["geprueft_am"] == "2026-12-24"
    d = {"schwierigkeit": "unbekannt", "technik": "unbekannt", "rundkurs": None, "nachtloipe": None, "laenge_km": None,
         "parken": [], "lat": 47.1, "lon": 13.0}
    loipenfelder.ergaenze(d, quelle, key, None, hand, gebiet)
    assert d[feld] == wert and d["parken"] and d["parken"][0]["name"].startswith("Parkplatz")


# Schnappschuss 01.01.2027: Satz im eigenen Absatz, Namen statt Nummern (Zustandspruefung Ines)
def rauris_januar(alt: str = "", neu: str = ""):
    html = (FIXTURES / "raurisertal" / "2027-01-01" / "langlauf.html").read_text(encoding="utf-8")
    assert alt in html
    return lauf("raurisertal", ersetze={"de/winter/aktiv-im-winter/langlauf": html.replace(alt, neu) if alt else html})


@pytest.mark.req("P84", ak=1)
def test_p84_liste_mit_namen_statt_nummern():
    r = rauris_januar()
    assert [(d.name.split()[0], d.status) for d in r.loipen] == [("L1", G), ("L2", O), ("L3", O), ("L4", O)]
    assert {d.quelle_aktualisiert_at.date() for d in r.loipen} == {date(2026, 12, 30)} and r.warnungen == []


@pytest.mark.req("P84", ak=2)
@pytest.mark.parametrize("alt, neu", [("Buchebenloipe", "Waldrunde"), ("Buchebenloipe", "Buchebenloipe gesperrt"), ("Buchebenloipe", "alle Loipen"),
                                      ("gespurt und geöffnet", "gespurt"), ("und geöffnet", "und nicht geöffnet")])
def test_p84_unklare_namensliste_bleibt_unbekannt(alt, neu):
    r = rauris_januar(alt, neu)
    assert len(r.loipen) == 4 and {d.status for d in r.loipen} == {U} and r.warnungen
