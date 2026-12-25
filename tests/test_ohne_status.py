"""P103: Loipen ohne Status stehen auf einer eigenen Seite und zaehlen in den normalen Ansichten nicht mit."""

import functools
import http.server
import threading

import pytest
from sqlalchemy import select

from loipen import generator
from loipen.adapters.stammdaten import KEIN_ZUSTAND
from loipen.generator import ohnestatus, seiten, themen
from loipen.generator.daten import baue
from loipen.konfig import CONFIG_DIR
from loipen.models import Zustand
from tests.test_abo_ui import browser, neue_seite  # noqa: F401
from tests.test_plausibel import JETZT, Welt, loipen_nach_name


def stumm(w: Welt, gebiet, name: str, quelle: str = "liste", rang: int = 2, verlauf=None, km: float | None = 4.0, **kw):
    """Loipe aus einer Quelle, die nur Lage und Laenge fuehrt."""
    l = w.loipe(gebiet, name, quelle, rang, status="unbekannt", **kw)
    l.laenge_km = km
    l.verlauf = verlauf
    w.s.scalars(select(Zustand).where(Zustand.loipe_id == l.id)).one().rohtext = KEIN_ZUSTAND
    w.s.flush()
    return l


def linie(*punkte):
    return {"type": "LineString", "coordinates": [[lon, lat] for lat, lon in punkte]}


@pytest.mark.req("P103", ak=1)
def test_ohne_status_nur_wenn_keine_quelle_einen_zustand_liefert(session):
    w = Welt(session)
    g = w.gebiet("tal")
    stumm(w, g, "Waldrunde")
    stumm(w, g, "Seeloipe", lat=47.2)
    w.loipe(g, "Seeloipe", "bericht", 5, status="unbekannt", lat=47.2)  # zweite Quelle, die Zustaende meldet, heute nur nicht
    w.loipe(g, "Dorfloipe", "bericht", 5, status="unbekannt", lat=47.3)
    daten = baue(session, JETZT, CONFIG_DIR)
    l = loipen_nach_name(daten)
    assert {n: x["ohne_status"] for n, x in l.items()} == {"Waldrunde": True, "Seeloipe": False, "Dorfloipe": False}
    # kein Schnee: "geschlossen" ist bei der Dorfloipe D19 AK 9, bei der Waldrunde waere es nur eine Vermutung
    assert l["Dorfloipe"]["status"] == "geschlossen" and l["Dorfloipe"]["ohne_meldung"]
    assert l["Waldrunde"]["status"] == "unbekannt" and not l["Waldrunde"].get("ohne_meldung")
    assert [r["nur_ohne_status"] for r in daten["index"]["regionen"]] == [False]
    k = daten["index"]["kennzahlen"]
    assert (k["loipen"], k["ohne_status"], k["unbekannt"]) == (2, 1, 0)


@pytest.mark.req("P103", ak=1)
def test_sobald_die_quelle_meldet_kehrt_die_loipe_zurueck(session):
    w = Welt(session)
    l = stumm(w, w.gebiet("tal", schnee_cm=40.0, tmax=-2.0), "Waldrunde")
    session.scalars(select(Zustand).where(Zustand.loipe_id == l.id)).one().rohtext = "geschlossen"
    session.flush()
    daten = baue(session, JETZT, CONFIG_DIR)
    assert loipen_nach_name(daten)["Waldrunde"]["ohne_status"] is False
    assert daten["index"]["kennzahlen"]["ohne_status"] == 0


@pytest.mark.req("P103", ak=2)
def test_themenseiten_zaehlen_loipen_ohne_status_nicht():
    g = {"slug": "a", "loipen": [{"id": 1, "ohne_status": True}, {"id": 2, "ohne_status": False}]}
    leer = {"slug": "b", "loipen": [{"id": 3, "ohne_status": True}]}
    daten = {"regionen": {"r": {"region": {"slug": "r"}, "gebiete": [g, leer]}}}
    assert [[l["id"] for l in x["loipen"]] for _, x in themen._gebiete(daten)] == [[2]]
    assert len(g["loipen"]) == 2  # die Seitendaten bleiben, wie sie sind


@pytest.mark.req("P103", ak=3)
def test_zeichnung_folgt_dem_verlauf_und_trennt_spruenge():
    lat = 1 / 111.320  # ein Kilometer
    gerade = [[47 + i * lat / 10, 11.0] for i in range(21)]
    t = ohnestatus.linien([gerade])
    assert len(t) == 1 and len(t[0]) == 2  # gerade Strecke: nur Anfang und Ende
    b = ohnestatus.zeichnung(t, (200, 150, 10))
    assert b["km"] == 65.0 and b["d"] == "M100 140L100 10"  # 2 km auf 130 Punkte, Norden ist oben
    assert len(ohnestatus.linien([[*gerade, *[[p[0] + 5 * lat, 11.0] for p in gerade]]])) == 2
    assert ohnestatus.linien([[gerade, gerade[:5]], []]) and ohnestatus.zeichnung([], (200, 150, 10)) is None


@pytest.fixture
def seite(session, tmp_path):
    w = Welt(session)
    tal, still = w.gebiet("tal"), w.gebiet("stille")
    w.loipe(tal, "Dorfloipe", "bericht", 5, status="geschlossen", lat=47.3)
    stumm(w, tal, "Waldrunde", lat=47.15, km=6.0)
    stumm(w, still, "Hochmoor", lat=47.0, km=12.5, verlauf=linie(*((47 + i * 0.004, 11.8) for i in range(6))))
    generator.erzeuge(session, tmp_path, JETZT, oeffentlich=True, basis_url="https://loipen-blick.de")
    handler = functools.partial(type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}),
                                directory=str(tmp_path))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield tmp_path, f"http://127.0.0.1:{srv.server_port}/"
    srv.shutdown()


@pytest.mark.req("P103", ak=[3, 4])
def test_sammelseite_mit_zeichnung_zeile_quelle_und_verweisen(seite):
    ordner, _ = seite
    h = (ordner / "ohne-status/index.html").read_text(encoding="utf-8")
    assert "2 Loipen ohne Status" in h and "In 2 Gebieten" in h
    bilder, zeilen = h.split('<ul class="sfeld">')[1].split('<ul class="orte">')
    assert 'href="stille/"' in bilder and "<svg" in bilder and "Stille" in bilder and "12 km" in bilder
    assert 'href="tal/"' in zeilen and "<svg" not in zeilen.split("</ul>")[0]  # Verlauf unbekannt: nur Name und Laenge
    assert "Quelle liste" in h and "Dorfloipe" not in h
    assert "https://loipen-blick.de/ohne-status/" in (ordner / "sitemap.xml").read_text(encoding="utf-8")
    assert seiten.gebiet_pfad("ohne-status") == "ohne-status-loipen"
    tal = (ordner / "tal/index.html").read_text(encoding="utf-8")
    assert "0 von 1 offen" in tal and "0 von 1 Loipen sind als befahrbar" in tal and "Ohne Status" in tal
    still = (ordner / "stille/index.html").read_text(encoding="utf-8")
    assert "Verlauf und Länge | Loipenblick" in still and "Keine unserer Quellen meldet" in still and "von 0" not in still


@pytest.mark.req("P103", ak=[2, 4])
@pytest.mark.parametrize("breite, handy", [(1400, False), (390, True)])
def test_app_zaehlt_sie_nicht_findet_sie_aber(seite, browser, breite, handy):  # noqa: F811
    _, url = seite
    ctx, p = neue_seite(browser, breite, 844, handy)
    p.goto(url + "#/loipen")
    p.wait_for_selector("h1")
    p.wait_for_selector('a[href$="ohne-status/"]')
    assert "1 von 1 Loipen, dazu 2 ohne Status" in p.inner_text("#view")
    assert "Waldrunde" not in p.inner_text("#view") and "Hochmoor" not in p.inner_text("#view")
    p2 = ctx.new_page()  # Ort im Link: wird gesucht, bevor die Gebiete geladen sind
    p2.goto(url + "#/?ort=Tal")
    p2.wait_for_selector(".sky")
    p2.close()
    p.fill("#q", "hochmoor")
    p.wait_for_selector("#vorschlaege li")
    assert "Hochmoor" in p.inner_text("#vorschlaege")
    p.goto(url + "#/gebiet/stille")
    p.wait_for_selector("#gohne")
    assert "Ohne Status" in p.inner_text("#gohne") and p.locator("#gloipen").count() == 0
    assert p.locator("#ohne-status a").get_attribute("href") == "ohne-status/"
    p.goto(url + "#/gebiet/tal")
    p.wait_for_selector("#gloipen a")
    assert "Dorfloipe" in p.inner_text("#gloipen") and "Waldrunde" in p.inner_text("#gohne")
    p.locator("#gohne a").click()
    p.wait_for_selector("#stand-zeile")
    assert "Ohne Status" in p.inner_text(".titel ~ p")
    p.goto(url + "ohne-status/")
    assert p.evaluate("document.documentElement.scrollWidth") <= breite and p.fehler == []
    ctx.close()
