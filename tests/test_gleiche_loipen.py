"""P91: Loipen, die zwei Quellen unter verschiedenen Namen fuehren (config/gleiche-loipen.yaml), und P22 AK 3 fuer den Open Data Hub.

Die Namen stammen von der Testseite vom 24.12.2026; die Namen der Verbaende prueft der Test an den Schnappschuessen.
"""

from datetime import datetime

import pytest

from loipen.adapters import ADAPTERS
from loipen.generator.daten import baue
from loipen.gleiche import lade, seiten, zustand_aus_teilen
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Zustand
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher
from tests.test_plausibel import BERLIN, JETZT, Welt, loipen_nach_name
from tests.test_unbekannte_zustaende import zeige_dezember

SPORT, SPORT_ORT = "Sport Loipe Lüsens", "Sport Loipe (klassisch & skating)"
VERWALL = next(t for t in lade(CONFIG_DIR)["teile"] if t["ganz"]["name"] == "Loipe Verwall")


def zeige(session) -> dict[str, dict]:
    return loipen_nach_name(baue(session, JETZT, CONFIG_DIR))


@pytest.mark.req("P91", ak=1)
def test_p91_dieselbe_loipe_unter_zwei_namen_wird_einmal_mit_zustand_gezeigt(session):
    w = Welt(session)
    g = w.gebiet("sellraintal", schnee_cm=40.0)
    w.loipe(g, SPORT, "tirol", 3, status="unbekannt")
    w.loipe(g, SPORT_ORT, "innsbruck", 4, status="geschlossen", stand=JETZT, lat=None)
    loipen = zeige(session)
    assert set(loipen) == {SPORT}
    l = loipen[SPORT]
    assert (l["status"], l["zustand_von"]) == ("geschlossen", "Quelle innsbruck")
    assert [a["name"] for a in l["auch_bei"]] == [SPORT_ORT]


@pytest.mark.req("P91", ak=1)
def test_p91_zuordnung_gilt_nur_im_genannten_gebiet(session):
    w = Welt(session)
    g = w.gebiet("anderswo", schnee_cm=40.0)
    w.loipe(g, SPORT, "tirol", 3, status="unbekannt")
    w.loipe(g, SPORT_ORT, "innsbruck", 4, status="geschlossen", stand=JETZT, lat=None)
    assert set(zeige(session)) == {SPORT, SPORT_ORT}


@pytest.mark.req("P91", ak=1)
def test_p91_hochschwarzwald_liste_ohne_zustand_verschwindet_hinter_dem_portal(session):
    """Die Loipenliste fuehrt Loipen aus dem Ferienland und dem Suedschwarzwald im Gebiet hochschwarzwald."""
    w = Welt(session)
    hs, sued = w.gebiet("hochschwarzwald", schnee_cm=40.0), w.gebiet("suedschwarzwald", schnee_cm=40.0)
    for i, name in enumerate(("Rundspur Schluchsee", "Grafenhausen Signau Loipe", "Mösleloipe I", "Mösleloipe II", "Seesträßle")):
        w.loipe(hs, name, "hochschwarzwald", 9, status="unbekannt", lat=47.8 + i / 10)
    w.loipe(hs, "Rundspur", "loipenportal", 4, status="offen", stand=JETZT, lat=47.8)
    w.loipe(sued, "Signau Loipe", "loipenportal", 4, status="offen", stand=JETZT, lat=47.9)
    w.loipe(sued, "Mösleloipe", "loipenportal", 4, status="offen", stand=JETZT, lat=48.0).technik = "klassisch"
    session.flush()
    loipen = zeige(session)
    assert set(loipen) == {"Rundspur", "Signau Loipe", "Mösleloipe", "Seesträßle"}
    assert {a["name"] for a in loipen["Mösleloipe"]["auch_bei"]} == {"Mösleloipe I", "Mösleloipe II"}


@pytest.mark.req("P91", ak=2)
def test_p91_umbenannte_loipe_wird_gemeldet(session, caplog):
    w = Welt(session)
    g = w.gebiet("koessen", schnee_cm=40.0)
    w.loipe(g, "Loipe Kössen", "tirol", 3, status="offen")
    w.loipe(g, "Beschneite Loipe Neu", "kaiserwinkl", 2, status="offen", lat=47.5)
    zeige(session)
    assert any("Hochau Motorikpark" in m and "umbenannt" in m for m in caplog.messages)


@pytest.mark.req("P91", ak=2)
def test_p91_datei_passt_zu_quellen_gebieten_und_schnappschuessen():
    regeln = lade(CONFIG_DIR)
    quellen = {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    namen: dict[str, set[str]] = {}
    for key in ("st-anton", "innsbruck", "hochschwarzwald"):
        q = quellen[key]
        lauf = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], FixtureFetcher(key, q["base_url"], seiten=SEITEN_QUELLEN[key]))
        namen[key] = {d.name for d in lauf.loipen}
    neu = {"Trainingsloipe (klassisch & skating)"}  # erst seit Dezember in der Liste
    for r in regeln["gleich"]:
        paar = seiten(r)
        assert len(paar) == 2 and {q for q, _, _ in paar} <= set(quellen) and {g for _, g, _ in paar} <= gebiete and r["beleg"], r
        assert all(n in namen[k] | neu for k, _, n in paar if k in namen), r
    for r in regeln["teile"]:
        assert r["ganz"]["quelle"] in quellen and set(r["teile"]) <= namen[r["teile_quelle"]] and len(r["teile"]) > 1


@pytest.mark.req("P91", ak=3)
@pytest.mark.parametrize("teile, erwartet", [
    (["offen", "offen"], "offen"), (["geschlossen", "geschlossen"], "geschlossen"), (["offen", "geschlossen"], "eingeschraenkt"),
    (["offen", "eingeschraenkt"], "eingeschraenkt"), (["offen", "unbekannt"], "unbekannt"), ([], "unbekannt")])
def test_p91_zustand_aus_teilen(teile, erwartet):
    assert zustand_aus_teilen(teile) == erwartet


@pytest.mark.req("P91", ak=3)
@pytest.mark.parametrize("letztes, erwartet, km", [("offen", "offen", 7.5), ("geschlossen", "eingeschraenkt", 5.0), ("unbekannt", "unbekannt", None)])
def test_p91_ganze_loipe_bekommt_den_zustand_der_teilstuecke(session, letztes, erwartet, km):
    w = Welt(session)
    g = w.gebiet("st-anton", schnee_cm=40.0)
    w.loipe(g, "Loipe Verwall", "tirol", 3, status="unbekannt")
    for i, (name, status) in enumerate(zip(VERWALL["teile"], ("offen", "offen", letztes), strict=True)):
        w.loipe(g, name, "st-anton", 2, status=status, stand=JETZT, lat=47.2 + i / 10).laenge_km = 2.5
    session.flush()
    loipen = zeige(session)
    l = loipen["Loipe Verwall"]
    assert len(loipen) == 4 and (l["status"], l["gespurt_km"]) == (erwartet, km)
    if erwartet == "unbekannt":
        assert l["zustand_von"] is None
    else:
        assert l["zustand_von"] == "Quelle st-anton" and l["nicht_im_bericht"] is None and l["historie"][-1]["status"] == erwartet
        assert l["auch_bei"] == [{"quelle": "Quelle st-anton", "name": "3 Teilstücke", "url": l["auch_bei"][0]["url"], "status": erwartet}]


@pytest.mark.req("P91", ak=3)
@pytest.mark.req("D19", ak=14)
def test_p91_geschlossen_vom_letzten_winter_zaehlt_auch_fuer_teilstuecke_nicht(session):
    w = Welt(session)
    g = w.gebiet("st-anton", schnee_cm=40.0)
    w.loipe(g, "Loipe Verwall", "tirol", 3, status="unbekannt")
    for i, name in enumerate(VERWALL["teile"]):
        w.loipe(g, name, "st-anton", 2, status="geschlossen", stand=datetime(2026, 4, 5, 8, tzinfo=BERLIN), lat=47.2 + i / 10)
    assert zeige_dezember(session, "Loipe Verwall")["status"] == "unbekannt"


@pytest.mark.req("P91", ak=3)
def test_p91_fehlt_ein_teilstueck_bleibt_die_ganze_loipe_unbekannt(session):
    w = Welt(session)
    g = w.gebiet("st-anton", schnee_cm=40.0)
    w.loipe(g, "Loipe Verwall", "tirol", 3, status="unbekannt")
    w.loipe(g, VERWALL["teile"][0], "st-anton", 2, status="offen", stand=JETZT, lat=47.2)
    assert zeige(session)["Loipe Verwall"]["status"] == "unbekannt"


@pytest.mark.req("P22", ak=3)
@pytest.mark.parametrize("stand, aenderung, erwartet", [
    (datetime(2026, 11, 9, 8, tzinfo=BERLIN), True, "offen"),       # der Verein hat diesen Winter auf offen gestellt
    (datetime(2026, 3, 9, 8, tzinfo=BERLIN), True, "unbekannt"),    # Rest vom letzten Winter
    (datetime(2026, 11, 18, 8, tzinfo=BERLIN), False, "unbekannt")])  # Stand ist nicht das Datum der Umstellung
def test_p22_selbst_auf_offen_gestellte_loipe_wird_nicht_zurueckgestuft(session, stand, aenderung, erwartet):
    """Gsieser Tal und Groeden 24.12.2026: im Open Data Hub offen seit 22.12., Dolomiti NordicSki fuehrt das Teilstueck nicht."""
    w = Welt(session)
    g = w.gebiet("gsies", schnee_cm=40.0)
    w.loipe(g, "Gsiesertal Loipe", "dolomiti-nordicski", 2, status="offen", stand=JETZT)
    w.loipe(g, "Anbindung Drei Zinnen", "opendatahub", 3, status="offen", stand=stand, lat=47.3)
    w.quellen["opendatahub"].config = {**w.quellen["opendatahub"].config, "stand_ist_aenderung": aenderung}
    l = zeige(session)["Anbindung Drei Zinnen"]
    assert (l["status"], l["nicht_im_bericht"]) == (erwartet, "Quelle dolomiti-nordicski")
    assert session.query(Zustand).count() == 2
