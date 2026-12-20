"""Schneenetz (19.12.2026): jede Loipe soll eine Schneemessung in der Naehe haben.

Teil 1: Gebiete ohne Station im Schweizer und Suedtiroler Raum greifen auf die Stationen der Schneekarte zurueck.
Teil 2: das Zuordnungsskript fuer deutsche Gebiete (DWD-Liste, nur Stationen, die Schnee messen).
Beides mit Fixtures und Attrappen, kein Netz.
"""

import importlib.util
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from loipen.models import Gebiet, Region, SchneeMesswert, SchneeStation
from loipen.schnee.netz import schnee_von_station
from loipen.wetter import schnee_uebersicht

JETZT = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)


def station(session, quelle, kennung, lat, lon, hoehe, groessen=("hs", "hn24")):
    s = SchneeStation(quelle=quelle, kennung=kennung, name=f"Station {kennung}", lat=lat, lon=lon, hoehe_m=hoehe,
                      messgroessen=list(groessen))
    session.add(s)
    session.flush()
    return s


def wert(session, s, tag, groesse, w):
    session.add(SchneeMesswert(station_id=s.id, zeitpunkt=datetime(2026, 12, tag, 12, tzinfo=timezone.utc),
                               groesse=groesse, wert=w, einheit="cm"))


@pytest.mark.req("D11", ak=1)
def test_naechste_passende_station_gewinnt(session):
    nah_hoch = station(session, "slf-stationen", "NAH", 46.80, 9.80, 2400)  # 0,5 km, aber 900 m hoeher
    passend = station(session, "slf-stationen", "PASS", 46.84, 9.80, 1560)  # 4,5 km
    weit = station(session, "slf-stationen", "WEIT", 47.30, 9.80, 1500)  # 55 km
    for s in (nah_hoch, passend, weit):
        wert(session, s, 19, "hs", 40)
    session.flush()
    erg = schnee_von_station(session, 46.80, 9.80, 1500, JETZT)
    assert erg["station_id"] == "PASS" and erg["schneehoehe_cm"] == 40
    assert erg["messtag"] == date(2026, 12, 19) and erg["station_hoehe_m"] == 1560
    assert erg["station_abstand_km"] < 6


@pytest.mark.req("D11", ak=1)
def test_neuschnee_aus_hn24_und_fehlender_wert_bleibt_unbekannt(session):
    s = station(session, "suedtirol-stationen", "S1", 46.70, 11.90, 1300)
    for tag, hs, hn in ((17, 10, 2), (18, 14, 4), (19, 20, 6)):
        wert(session, s, tag, "hs", hs)
        wert(session, s, tag, "hn24", hn)
    t = station(session, "suedtirol-stationen", "S2", 46.71, 11.91, 1300)
    wert(session, t, 19, "hs", 0)  # kein hn24
    session.flush()
    erg = schnee_von_station(session, 46.70, 11.90, 1300, JETZT)
    assert (erg["neuschnee_24h_cm"], erg["neuschnee_48h_cm"], erg["neuschnee_72h_cm"]) == (6, 10, 12)
    assert erg["quelle"].startswith("Wetterdienst Südtirol")
    ohne = schnee_von_station(session, 46.71, 11.91, 1300, JETZT)
    assert ohne["station_id"] == "S2" and ohne["schneehoehe_cm"] == 0
    assert ohne["neuschnee_24h_cm"] is None  # fehlender Wert bleibt unbekannt, nie als 0 erfunden


@pytest.mark.req("D11", ak=1)
def test_zu_alte_messung_und_gesperrte_quellen_zaehlen_nicht(session):
    alt = station(session, "slf-stationen", "ALT", 46.80, 9.80, 1500)
    wert(session, alt, 10, "hs", 50)
    salz = station(session, "salzburg-stationen", "SBG", 46.80, 9.80, 1500)  # nur_test, keine Einnahmen
    wert(session, salz, 19, "hs", 50)
    session.flush()
    assert schnee_von_station(session, 46.80, 9.80, 1500, JETZT) is None


@pytest.mark.req("D11", ak=1)
def test_schnee_uebersicht_greift_nur_ohne_eigene_messung_zurueck(session):
    r = Region(slug="ch", name="Schweiz", land="CH")
    g = Gebiet(slug="engadin-x", name="X", region=r, tourist_url="https://example.org", lat=46.80, lon=9.80, hoehe_m=1500)
    session.add_all([r, g])
    s = station(session, "slf-stationen", "PASS", 46.84, 9.80, 1560)
    heute = datetime.now(timezone.utc)
    session.add(SchneeMesswert(station_id=s.id, zeitpunkt=heute, groesse="hs", wert=33, einheit="cm"))
    session.flush()
    u = schnee_uebersicht(session, g)
    assert u["schneehoehe_cm"] == 33 and u["station_id"] == "PASS"
    assert "SLF" in u["quelle"]


def _skript():
    pfad = Path(__file__).resolve().parent.parent / "scripts" / "wetterstationen_zuordnen.py"
    spec = importlib.util.spec_from_file_location("wetterstationen_zuordnen", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


LISTE = """Stations_id von_datum bis_datum Stationshoehe geoBreite geoLaenge Stationsname Bundesland
----------- --------- --------- ------------- --------- --------- ----------------------------------------- ----------
00001 20000101 20261218 800 47.50 11.50 Nur-Regen Bayern
00002 20000101 20261218 760 47.55 11.55 Mit-Schnee Bayern
00003 20000101 20261218 1700 47.51 11.51 Zu-Hoch Bayern
00004 20000101 20200101 800 47.50 11.50 Eingestellt Bayern
"""


@pytest.mark.req("D11", ak=1)
def test_zuordnung_ueberspringt_stationen_ohne_schneemessung():
    m = _skript()
    liste = m.stationen(LISTE, "20261201")
    assert [s["id"] for s in liste] == ["00001", "00002", "00003"]
    g = {"lat": 47.50, "lon": 11.50, "hoehe_m": 780}
    s = m.naechste(g, liste, pruefen=lambda i: i != "00001")
    assert s["id"] == "00002"  # 00001 ist naeher, misst aber keinen Schnee; 00003 liegt 900 m zu hoch
    assert m.naechste({"lat": 40.0, "lon": 5.0, "hoehe_m": 100}, liste, pruefen=lambda i: True) is None
