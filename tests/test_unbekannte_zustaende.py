"""Unbekannte Zustaende aufloesen (Stefan 23.12.2026): Quelle nennt den Zustand, wir zeigten trotzdem "unbekannt".

Alle Belege sind Schnappschuesse vom 23.12.2026 (tests/fixtures/recherche-2026-12-23) oder nachgestellte Faelle der Live-Seite.
"""

import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from loipen import plausibel
from loipen.adapters.schweiz import MySwitzerlandAdapter
from loipen.dubletten import Eintrag, gleich
from loipen.generator.daten import baue
from loipen.konfig import CONFIG_DIR
from loipen.models import Gebiet, Status, Zustand
from loipen.statistik import tagesstatus
from tests.helpers import FIXTURES
from tests.test_adapter_tourinfra import lauf as tourinfra_lauf
from tests.test_plausibel import HEUTE, JETZT, Welt, loipen_nach_name
from tests.test_suedtirol import ODH_DATEI, odh

SCHNAPPSCHUSS = FIXTURES / "recherche-2026-12-23"
BERLIN = ZoneInfo("Europe/Berlin")
ABRUF = datetime(2026, 12, 23, 9, 45, tzinfo=BERLIN)


def schweiz(name: str, jetzt: datetime = ABRUF):
    html = (SCHNAPPSCHUSS / f"myswitzerland/{name}.html").read_text(encoding="utf-8")
    adapter = MySwitzerlandAdapter(uhr=lambda: jetzt.timestamp())
    return adapter.run("https://snow.example", {"orte": [{"pfad": f"/schneebericht/{name}/", "gebiet": "ort"}]},
                       type("F", (), {"get": lambda self, url: html})())


# ---------- Quellen lesen ----------

@pytest.mark.req("P29", ak=5)
def test_p29_keine_meldung_zur_qualitaet_mit_offenen_kilometern_ist_offen():
    erg = schweiz("melchsee-frutt-24")
    assert {d.name: d.status for d in erg.loipen} == {"Melchsee": Status.OFFEN, "Melchsee-Frutt - Tannalp": Status.OFFEN}
    assert not [b for d in erg.loipen for b in d.unbekannte_begriffe]


@pytest.mark.req("P29", ak=5)
def test_p29_keine_meldung_mit_symbol_geschlossen_ist_geschlossen():
    erg = schweiz("leysin-330")
    assert erg.loipen and {d.status for d in erg.loipen} == {Status.GESCHLOSSEN}


@pytest.mark.req("P29", ak=5)
@pytest.mark.parametrize("ort_meldet, erwartet", [(True, Status.GESCHLOSSEN), (False, Status.UNBEKANNT)])
def test_p29_null_kilometer_zaehlen_nur_bei_gepflegtem_bericht(ort_meldet, erwartet):
    from loipen.adapters.schweiz import _status

    zeile = {"zustand": "keine Meldung", "schnell": "no", "offen_km": 0.0}
    assert _status(zeile, ort_meldet) == (erwartet, True)
    assert _status({**zeile, "offen_km": None}, True) == (Status.UNBEKANNT, True)


@pytest.mark.req("P41", ak=7)
def test_p41_betriebszustand_zaehlt_wenn_die_qualitaet_unbekannt_ist():
    daten = json.loads((SCHNAPPSCHUSS / "tourinfra/bayerischer-wald-auszug.json").read_text(encoding="utf-8"))
    nach_tid = {d.source_key: d for d in tourinfra_lauf(daten).loipen}
    assert nach_tid["148466"].status == Status.GESCHLOSSEN
    assert nach_tid["148466"].status_rohtext == "Qualität Unbekannt, Betrieb: Geschlossen"
    # "nur Bereich Finsterau (ab Wistlberg) befahrbar"
    assert nach_tid["97620"].status == Status.EINGESCHRAENKT
    assert [d.status for t, d in nach_tid.items() if t not in ("148466", "97620")] == [Status.OFFEN]


@pytest.mark.req("P41", ak=7)
@pytest.mark.parametrize("text", ["Loipe ist nur bei ausreichender Schneelage befahrbar.", "Nur mit Steinski befahrbar",
                                  "Zur Zeit nicht befahrbar, nur Winterwanderweg befahrbar", "nur der Bereich Nord ist nicht befahrbar"])
def test_p41_bedingung_oder_verneinung_ist_keine_teilweise_offene_loipe(text):
    daten = json.loads((SCHNAPPSCHUSS / "tourinfra/bayerischer-wald-auszug.json").read_text(encoding="utf-8"))
    daten = {k: {**e, "infotext": text} for k, e in daten.items() if e["tid"] == "97620"}
    assert [d.status for d in tourinfra_lauf(daten).loipen] == [Status.GESCHLOSSEN]


@pytest.mark.req("P24", ak=2)
def test_p24_offen_gilt_den_ganzen_winter_ab_der_umstellung():
    roh = json.loads(ODH_DATEI.read_text(encoding="utf-8"))
    laurin = next(e for e in roh["Items"] if "Laurin" in json.dumps(e.get("Detail"), ensure_ascii=False))
    assert laurin["IsOpen"] and laurin["LastChange"].startswith("2025-12-02")

    def status(jetzt, geaendert=None):
        e = {**laurin, "LastChange": geaendert or laurin["LastChange"]}
        return next(d for d in odh(jetzt=jetzt, ersetze=json.dumps({**roh, "Items": [e]})).loipen)

    d = status(datetime(2026, 1, 20, 8, tzinfo=BERLIN))
    assert d.status == Status.OFFEN and d.status_rohtext.endswith("so gemeldet seit 02.12.2025")
    assert status(ABRUF).status == Status.UNBEKANNT  # Rest vom letzten Winter


# ---------- Regeln beim Erzeugen ----------

def zeige(session, name):
    return loipen_nach_name(baue(session, JETZT, CONFIG_DIR))[name]


@pytest.mark.req("D19", ak=9)
def test_d19_fehlt_die_loipe_im_bericht_zaehlt_der_schnee_trotzdem(session):
    """Hochschwarzwald 23.12.2026: 61 Loipen der Tourismusliste grau, weil das Loipenportal im Gebiet fuehrt."""
    w = Welt(session)
    g = w.gebiet("gebiet")
    w.loipe(g, "Schwedenspur", "bericht", 2, status="geschlossen")
    w.loipe(g, "Holzhofrunde", "liste", 9, status="unbekannt", lat=47.2)
    l = zeige(session, "Holzhofrunde")
    assert l["nicht_im_bericht"] and l["status"] == "geschlossen" and l["ohne_meldung"]


@pytest.mark.req("D19", ak=9)
def test_d19_unbestaetigtes_offen_bleibt_grau(session):
    """Meldet die Quelle offen und wir glauben es nicht, ist das ein Widerspruch und kein "keine Meldung"."""
    w = Welt(session)
    g = w.gebiet("gebiet")
    w.loipe(g, "Schwedenspur", "bericht", 2, status="geschlossen")
    w.loipe(g, "Holzhofrunde", "tirol", 3, status="offen", lat=47.2)
    assert zeige(session, "Holzhofrunde")["status"] == "unbekannt"


@pytest.mark.req("P22", ak=3)
@pytest.mark.parametrize("quer, erwartet", [(True, "offen"), (False, "unbekannt")])
def test_p22_ortsseite_wird_nicht_vom_landesportal_zurueckgestuft(session, quer, erwartet):
    """Paznaun, Nauders, Pitztal, Oetztal: Betreiber vor Ort meldet offen, tirol.at kennt die Loipe nicht."""
    w = Welt(session)
    g = w.gebiet("gebiet", schnee_cm=30.0)
    w.loipe(g, "Schwedenspur", "tirol", 3, status="geschlossen")
    w.loipe(g, "L.9 Loipe Sedlsee", "paznaun", 4, status="offen", lat=47.2)
    w.quellen["paznaun"].config = {**w.quellen["paznaun"].config, "querpruefung": quer}
    assert zeige(session, "L.9 Loipe Sedlsee")["status"] == erwartet


def _alte_meldung(session, frische_nachbarn: int, stand: datetime):
    w = Welt(session)
    g = w.gebiet("davos", schnee_cm=30.0)
    for i in range(frische_nachbarn):
        w.loipe(g, f"Nachbarloipe {'ABCD'[i] * 5}", "davos", 1, stand=JETZT - timedelta(hours=5), lat=47.0 + i / 20)
    w.loipe(g, "Königsetappe", "davos", 1, stand=stand, lat=47.4)
    return w


@pytest.mark.req("D19", ak=11)
@pytest.mark.parametrize("nachbarn, stand, erwartet", [
    (3, datetime(2026, 11, 5, 8, tzinfo=BERLIN), "offen"),
    (2, datetime(2026, 11, 5, 8, tzinfo=BERLIN), "unbekannt"),   # zu wenig frische Meldungen
    (3, datetime(2026, 3, 5, 8, tzinfo=BERLIN), "unbekannt"),    # Rest vom letzten Winter
])
def test_d19_alter_stand_bei_gepflegter_quelle(session, nachbarn, stand, erwartet):
    _alte_meldung(session, nachbarn, stand)
    assert zeige(session, "Königsetappe")["status"] == erwartet


@pytest.mark.req("D19", ak=11)
def test_d19_stand_ist_datum_der_umstellung(session):
    w = _alte_meldung(session, 0, datetime(2026, 11, 5, 8, tzinfo=BERLIN))
    w.quellen["davos"].config = {**w.quellen["davos"].config, "stand_ist_aenderung": True}
    assert zeige(session, "Königsetappe")["status"] == "offen"


@pytest.mark.req("D19", ak=11)
@pytest.mark.parametrize("km", [None, 8.0])  # Kilometer aus der alten Meldung sind kein Beleg fuer heute
def test_d19_schneeregel_gilt_auch_bei_gepflegter_quelle(km):
    z = Zustand(status="offen", gespurt_gesamt_km=km, quelle_aktualisiert_at=datetime(2026, 11, 5, 8, tzinfo=BERLIN))
    schnee = {"messtag": HEUTE, "schneehoehe_cm": 0.0, "neuschnee_72h_cm": 0.0, "station_name": "Mayrhofen"}
    gruende = plausibel.gruende(z, "offen", None, schnee, 3.0, [], JETZT, betreiber_pflegt=True)
    assert len(gruende) == 1 and "0 cm" in gruende[0]


MESSUNG = {"messtag": HEUTE, "schneehoehe_cm": 0.0, "neuschnee_72h_cm": 0.0, "station_name": "Feldberg"}


@pytest.mark.req("D19", ak=12)
@pytest.mark.parametrize("lat, hoehe, messtag, erwartet", [
    (47.1, 1000, HEUTE, "Feldberg"),
    (47.1, 940, HEUTE, None),                        # Station liegt mehr als 50 m tiefer
    (47.4, 1000, HEUTE, None),                       # 33 km weg
    (47.1, 1000, HEUTE - timedelta(days=4), None),   # zu alt
])
def test_d19_nachbarstation(lat, hoehe, messtag, erwartet):
    m = {"lat": lat, "lon": 11.8, "station_hoehe_m": hoehe, "schnee": {**MESSUNG, "messtag": messtag}}
    s = plausibel.nachbar_schnee(1000, (47.1, 11.8), [m], JETZT)
    assert (s and s["station_name"]) == erwartet


@pytest.mark.req("D19", ak=12)
@pytest.mark.parametrize("eigene, hoehe_eigene, erwartet", [
    (None, None, True),                                                # keine Messung
    ({**MESSUNG, "messtag": HEUTE - timedelta(days=9)}, 1000, True),   # zu alt
    (MESSUNG, 600, True),                                              # Talstation, Loipe liegt oben
    ({**MESSUNG, "schneehoehe_cm": 40.0}, 600, False),                 # schon unten liegt Schnee
    ({**MESSUNG, "schneehoehe_cm": 15.0}, 1000, False),                # eigene Station misst Schnee
])
def test_d19_nachbarstation_nur_wenn_die_eigene_nichts_sagt(eigene, hoehe_eigene, erwartet):
    gruende = plausibel.ohne_meldung(eigene, None, JETZT, name="Loipe", loipe_hoehe_m=1000, station_hoehe_m=hoehe_eigene,
                                     nachbar=MESSUNG)
    assert bool(gruende) == erwartet
    assert not gruende or "Feldberg" in gruende[0]


@pytest.mark.req("D19", ak=9)
@pytest.mark.parametrize("cm, neu, text", [(4.0, 0.0, "nur 4 cm Schnee"), (0.0, 1.0, "nur 0 cm Schnee"), (0.0, 0.0, "kein Neuschnee"),
                                           (6.0, 6.0, None)])
def test_d19_bis_5_cm_ohne_meldung_geschlossen(cm, neu, text):
    schnee = {**MESSUNG, "schneehoehe_cm": cm, "neuschnee_72h_cm": neu}
    gruende = plausibel.ohne_meldung(schnee, None, JETZT, name="Loipe", loipe_hoehe_m=1000, station_hoehe_m=1000)
    assert (text in gruende[0]) if text else gruende == []


@pytest.mark.req("D19", ak=9)
def test_d19_offen_meldung_bei_wenig_schnee_bleibt_offen():
    """Die 5 cm gelten nur ohne Meldung; meldet der Betreiber offen, zaehlt weiter nur 0 cm dagegen."""
    z = Zustand(status="offen", zuletzt_bestaetigt_at=JETZT)
    assert plausibel.gruende(z, "offen", None, {**MESSUNG, "schneehoehe_cm": 4.0}, 3.0, [], JETZT) == []


# ---------- Doppelte Eintraege ----------

@pytest.mark.req("P22", ak=4)
@pytest.mark.parametrize("name, km, lat, erwartet", [
    ("Schlittenloipe Gasse in Leutasch | A7", 4.7, 47.37, True),
    ("Schlittenloipe Gasse in Leutasch | A7", 2.0, 47.37, False),   # viel kuerzer
    ("Schlittenloipe Gasse in Leutasch | A7", 4.7, 47.39, False),   # 2 km weg
    ("Schlittenloipe Moos in Leutasch | A8", 5.5, 47.37, False),
])
def test_p22_gleiche_verbandsnummer_am_selben_start(name, km, lat, erwartet):
    def eintrag(i, n, quelle, rang, laenge, breite):
        return Eintrag(i, n, quelle, rang, "leutasch", "Leutasch", breite, 11.14, "seefeld", laenge_km=laenge)
    assert gleich(eintrag(1, "A7 Gasse", "seefeld-tourinfra", 1, 5.5, 47.37), eintrag(2, name, "tirol", 3, km, lat)) == erwartet


# ---------- D19 AK 14: "geschlossen" vom letzten Winter ----------

MAERZ = datetime(2026, 3, 16, 9, tzinfo=BERLIN)
DIESER_WINTER = datetime(2026, 12, 5, 9, tzinfo=BERLIN)


@pytest.mark.req("D19", ak=14)
@pytest.mark.parametrize("stand, monat, geaendert, erwartet", [
    (MAERZ, 12, 0, True), (MAERZ, 12, 1, True),
    (MAERZ, 12, 2, False),            # der Betreiber stellt in diesem Winter um
    (MAERZ, 11, 0, False),            # vor der Saison ist "geschlossen" vom Fruehjahr plausibel
    (DIESER_WINTER, 12, 0, False), (None, 12, 0, False),
])
def test_d19_geschlossen_vom_vorwinter(stand, monat, geaendert, erwartet):
    jetzt = datetime(2026, monat, 23, 12, tzinfo=BERLIN)
    assert plausibel.geschlossen_vom_vorwinter("geschlossen", stand, jetzt, geaendert) is erwartet
    assert not plausibel.geschlossen_vom_vorwinter("offen", stand, jetzt, geaendert)


def zeige_dezember(session, name, tage: int = 1):
    """Welt spielt am 19.11.; hier zaehlt der Dezember, die Abrufe bleiben frisch genug (stale_days)."""
    return loipen_nach_name(baue(session, datetime(2026, 12, tage, 12, tzinfo=BERLIN), CONFIG_DIR, stale_days=30))[name]


@pytest.mark.req("D19", ak=14)
def test_d19_vorwinter_zeigt_unbekannt_mit_datum(session):
    w = Welt(session)
    g = w.gebiet("toblach", schnee_cm=None)
    w.loipe(g, "Val Fonda Runde", "odh", 3, status="geschlossen", stand=MAERZ)
    l = zeige_dezember(session, "Val Fonda Runde")
    assert l["status"] == "unbekannt" and l["hinweis_titel"] == "Geschlossen gemeldet seit dem 16.03.2026"


@pytest.mark.req("D19", ak=14)
def test_d19_vorwinter_widerspricht_einer_offenen_meldung_nicht(session):
    w = Welt(session)
    g = w.gebiet("gebiet", schnee_cm=None)
    w.loipe(g, "Schwedenspur", "tirol", 3, status="offen")
    w.loipe(g, "Schwedenspur", "ort", 4, status="geschlossen", stand=MAERZ)
    w.quellen["ort"].config = {**w.quellen["ort"].config, "querpruefung": True}
    assert zeige_dezember(session, "Schwedenspur")["status"] == "offen"


# ---------- D19 AK 15: "geschlossen" ohne Datum (Oberoesterreich) ----------

def _ohne_datum(session, schnee_cm, *, stand=None, flag=True, **kw):
    w = Welt(session)
    w.loipe(w.gebiet("molln", schnee_cm=schnee_cm, tmax=2.0, station="Molln", **kw), "Loipennetz Molln", "ooe", 3,
            status="geschlossen", stand=stand)
    w.quellen["ooe"].config = {**w.quellen["ooe"].config, "geschlossen_ohne_stand": flag}
    return w


@pytest.mark.req("D19", ak=15)
@pytest.mark.parametrize("schnee_cm, erwartet", [(0.0, "geschlossen"), (9.0, "geschlossen"), (10.0, "unbekannt"), (None, "geschlossen")])
def test_d19_geschlossen_ohne_datum_gilt_nur_ohne_schnee(session, schnee_cm, erwartet):
    _ohne_datum(session, schnee_cm)
    l = zeige(session, "Loipennetz Molln")
    assert (l["status"], l["quelle_stand"], l["ohne_datum"]) == (erwartet, None, True)
    if erwartet == "unbekannt":
        assert l["hinweis_titel"] == "Geschlossen gemeldet ohne Datum"
        assert l["hinweis"] == "Station Molln misst am 19.11. 10 cm Schnee, die Meldung kann veraltet sein"


@pytest.mark.req("D19", ak=15)
@pytest.mark.parametrize("kw", [
    {"flag": False},                                       # andere Quellen: ein "geschlossen" ohne Datum gilt weiter
    {"stand": JETZT - timedelta(days=1)},                  # mit Datum gilt die Meldung auch bei Schnee
    {"messtag": JETZT.date() - timedelta(days=9)},         # alte Messung sagt nichts
])
def test_d19_geschlossen_bleibt_trotz_schnee(session, kw):
    _ohne_datum(session, 40.0, **kw)
    assert zeige(session, "Loipennetz Molln")["status"] == "geschlossen"


@pytest.mark.req("D19", ak=15)
def test_d19_geschlossen_ohne_datum_springt_bei_schnee_nicht_ein(session):
    """Fuehrt eine andere Quelle ohne Zustand, darf das undatierte "geschlossen" sie bei Schnee nicht ersetzen (AK 13)."""
    w = _ohne_datum(session, 40.0)
    g = session.query(Gebiet).filter_by(slug="molln").one()
    w.loipe(g, "Loipennetz Molln", "ort", 1, status="unbekannt")
    l = zeige(session, "Loipennetz Molln")
    assert l["status"] == "unbekannt" and l["zustand_von"] is None and l["auch_bei"][0]["status"] == "unbekannt"


@pytest.mark.req("D19", ak=15)
def test_d19_warmer_tag_macht_die_loipe_bei_schnee_nicht_wieder_geschlossen(session):
    w = Welt(session)
    w.loipe(w.gebiet("molln", schnee_cm=15.0, tmax=11.0), "Loipennetz Molln", "ooe", 3, status="geschlossen")
    w.quellen["ooe"].config = {**w.quellen["ooe"].config, "geschlossen_ohne_stand": True}
    l = zeige(session, "Loipennetz Molln")
    assert l["status"] == "unbekannt" and not l.get("ohne_meldung")


@pytest.mark.req("D19", ak=15)
def test_d19_geschlossen_ohne_datum_belegt_keinen_tag(session):
    """Verlauf und Statistik zaehlen es wie unbekannt; mit Datum oder bei anderen Quellen zaehlt es."""
    _ohne_datum(session, 0.0)
    assert zeige(session, "Loipennetz Molln")["historie"][-1]["status"] == "unbekannt"
    z = session.query(Zustand).one()
    flag = {"geschlossen_ohne_stand": True}
    assert list(tagesstatus([z], flag).values()) == ["unbekannt"] and list(tagesstatus([z]).values()) == ["geschlossen"]
    z.quelle_aktualisiert_at = JETZT
    assert plausibel.tageswert(z, flag) == "geschlossen"


@pytest.mark.req("D19", ak=15)
def test_d19_nachbarstation_zaehlt_ohne_eigene_messung():
    jetzt = datetime(2026, 12, 31, 12, tzinfo=BERLIN)
    s = {"messtag": jetzt.date(), "schneehoehe_cm": 25.0, "station_name": "Nachbar"}
    assert "Nachbar" in plausibel.geschlossen_trotz_schnee("geschlossen", None, None, s, jetzt)
    eigene = {**s, "schneehoehe_cm": 2.0, "station_name": "Eigen"}
    assert plausibel.geschlossen_trotz_schnee("geschlossen", None, eigene, s, jetzt) is None
    assert plausibel.geschlossen_trotz_schnee("offen", None, s, None, jetzt) is None


@pytest.mark.req("D19", ak=8)
def test_d19_offen_ohne_beleg_gegen_den_schnee_ist_fraglich(session):
    """Der Abruf speichert "offen" ohne Beleg als unbekannt mit Hinweis. Das ist keine fehlende Meldung: nicht geschlossen zeigen."""
    w = Welt(session)
    g = w.gebiet("gebiet")
    fraglich = w.loipe(g, "Höhenloipe", "ort", 2, status="unbekannt")
    alt = w.loipe(g, "Talrunde", "ort", 2, status="unbekannt", stand=datetime(2025, 1, 7, 13, tzinfo=BERLIN), lat=47.2)
    session.query(Zustand).filter(Zustand.loipe_id.in_([fraglich.id, alt.id])).update({"hinweis": plausibel.OFFEN_OHNE_BELEG})
    l = zeige(session, "Höhenloipe")
    assert (l["status"], l["status_laut_quelle"], l["hinweis"]) == ("unbekannt", "offen", None)
    assert "0 cm" in l["unplausibel"][0] and not l.get("ohne_meldung")
    # Muensingen: Meldung aus dem Januar 2025 sagt nichts ueber heute, dort zaehlt der Schnee
    assert zeige(session, "Talrunde")["status"] == "geschlossen"


@pytest.mark.req("D28", ak=1)
def test_d28_geschlossene_loipe_hat_keine_gespurten_kilometer(session):
    """Sachrang meldet "Geschlossen" und "gespurt: 3,1 km von 3,1 km" zugleich."""
    w = Welt(session)
    w.loipe(w.gebiet("gebiet"), "Lengauer Feld", "ort", 1, status="geschlossen", km=3.1)
    assert zeige(session, "Lengauer Feld")["gespurt_km"] == 0


@pytest.mark.req("D19", ak=9)
def test_d19_sonderloipe_wird_nicht_zurueckgestuft_weil_der_ortsbericht_sie_nie_fuehrt(session):
    """SnowFactory Loipe Seefeld 26.12.2026: tirol.at meldet OPEN (Snowfarming), der Seefeld-Bericht fuehrt sie nie."""
    w = Welt(session)
    g = w.gebiet("gebiet", schnee_cm=30.0)
    w.loipe(g, "Schwedenspur", "bericht", 2, status="geschlossen")
    w.loipe(g, "Snowfarming Loipe", "tirol", 3, status="offen", lat=47.2)
    w.loipe(g, "Holzhofrunde", "tirol", 3, status="offen", lat=47.3)
    assert zeige(session, "Snowfarming Loipe")["status"] == "offen"
    assert zeige(session, "Holzhofrunde")["status"] == "unbekannt"  # gewoehnliche Loipe bleibt zurueckgestuft
