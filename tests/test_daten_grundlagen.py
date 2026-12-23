"""Daten fuer die Seite: nur die noetige Historie laden, keine Interna und nur Weblinks ausgeben,
entfernte Parkplaetze nicht weiter zeigen."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from loipen.generator.daten import _historie, _stoerung, _zustaende, nur_weblinks
from loipen.konfig import lade_und_abgleichen
from loipen.models import Gebiet, Herkunft, Loipe, Parkplatz, Quelle, Zustand

BERLIN = ZoneInfo("Europe/Berlin")


@pytest.mark.req("U5", ak=1)
def test_u5_nur_der_gezeigte_zeitraum_und_der_letzte_zustand_davor(session):
    lade_und_abgleichen(session)
    quelle, gebiet = session.scalar(select(Quelle).limit(1)), session.scalar(select(Gebiet).limit(1))
    loipen = [Loipe(quelle=quelle, gebiet=gebiet, source_key=k, name=k, source_url="https://x") for k in ("a", "b")]
    session.add_all(loipen)
    session.flush()
    heute = date(2026, 12, 23)
    beginn = datetime(2026, 12, 3, 0, 0, tzinfo=BERLIN)  # erster der 21 gezeigten Tage
    zeiten = [beginn - timedelta(days=30), beginn - timedelta(days=5), beginn - timedelta(seconds=1), beginn,
              beginn + timedelta(days=3)]
    for i, t in enumerate(zeiten):
        session.add(Zustand(loipe_id=loipen[0].id, status="offen" if i % 2 else "geschlossen", abgerufen_at=t))
    session.add(Zustand(loipe_id=loipen[1].id, status="offen", abgerufen_at=zeiten[0]))  # seit Wochen unveraendert
    session.flush()
    geladen = _zustaende(session, heute)
    assert [z.abgerufen_at for z in geladen[loipen[0].id]] == zeiten[2:]
    assert [z.abgerufen_at for z in geladen[loipen[1].id]] == zeiten[:1]
    for l in loipen:  # die gezeigte Historie ist dieselbe wie mit allen Zustaenden
        alle = session.scalars(select(Zustand).where(Zustand.loipe_id == l.id).order_by(Zustand.abgerufen_at)).all()
        assert _historie(geladen[l.id], heute) == _historie(alle, heute)


@pytest.mark.req("B2")
@pytest.mark.parametrize("status,anzahl,text,kurz", [
    ("ok", 5, None, None),
    ("fehler", 0, "HttpFehler: https://intern.example/pfad?key=1: HTTP 410", "HTTP 410"),
    ("fehler", 0, "RobotsVerbot: robots.txt verbietet https://intern.example/x", "robots.txt verbietet den Abruf"),
    ("fehler", 0, "ConnectError: [Errno -2] intern.example", "Abruf fehlgeschlagen"),
    ("warnung", 0, "Quelle lieferte 0 Loipen", "0 Loipen"),
    ("warnung", 7, "Loipe X (123) ohne Gebiet", "Warnung"),
])
def test_oeffentliche_daten_nennen_nur_die_art_der_stoerung(status, anzahl, text, kurz):
    assert _stoerung(Quelle(last_status=status, last_count=anzahl, last_error=text)) == kurz


@pytest.mark.req("B7")
def test_nur_weblinks_werden_ausgegeben():
    daten = {"r": {"gebiete": [{"tourist_url": "javascript:alert(1)", "name": "javascript:x", "loipen": [
        {"quelle": {"url": "https://example.org/a"}, "auch_bei": [{"url": "data:text/html,x"}, {"url": None}]}]}]}}
    g = nur_weblinks(daten)["r"]["gebiete"][0]
    assert g["tourist_url"] is None and g["name"] == "javascript:x"
    assert g["loipen"][0]["quelle"]["url"] == "https://example.org/a"
    assert [a["url"] for a in g["loipen"][0]["auch_bei"]] == [None, None]


@pytest.mark.req("D8")
def test_entfernter_parkplatz_verschwindet_aus_der_datenbank(session):
    lade_und_abgleichen(session)
    vorher = session.query(Parkplatz).count()
    g = session.scalars(select(Parkplatz)).first().gebiet
    session.add(Parkplatz(gebiet=g, name="Gibt es nicht mehr", lat=47.0, lon=11.0, herkunft=Herkunft.HAND))
    session.flush()
    lade_und_abgleichen(session)
    session.expire_all()
    assert session.query(Parkplatz).count() == vorher
    assert "Gibt es nicht mehr" not in [p.name for p in g.parkplaetze]
