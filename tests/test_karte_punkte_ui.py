"""U61: Schalter "Punkte" auf der Karte. Aus = Loipen mit Strecke zeigen nur die Strecke, Loipen ohne Strecke behalten
einen kleinen Punkt (sonst waeren sie unsichtbar), die Wahl bleibt im Browser.

Nutzt die Seite aus tests/test_website_ui.py (Beispielseiten, Vorschau mit ?demo=1).
"""

import pytest

from tests.test_website_ui import basis, browser, seite  # noqa: F401  (Fixtures)

playwright = pytest.importorskip("playwright.sync_api")

ZAEHLEN = """() => ({
  gross: document.querySelectorAll('#map .leaflet-marker-icon .mk:not(.klein), #map .leaflet-marker-icon .mkc').length,  // Punkte und Buendel
  klein: document.querySelectorAll('#map .leaflet-marker-icon .mk.klein').length,
  strecken: document.querySelectorAll('#map path.leaflet-interactive').length,
})"""


def _oeffne(seite, ziel="#/karte?demo=1"):
    seite.open(ziel)
    seite.wait_for_selector("#pk-schalter")
    seite.wait_for_selector("#map path.leaflet-interactive")
    seite.wait_for_timeout(500)


@pytest.mark.req("U61", ak=[1, 2])
def test_u61_punkte_aus_zeigt_strecken_und_kleine_punkte_ohne_strecke(seite):
    _oeffne(seite)
    assert seite.get_attribute("#pk-schalter", "aria-pressed") == "true"  # Standard: Punkte an
    an = seite.evaluate(ZAEHLEN)
    assert an["gross"] > 0 and an["klein"] == 0 and an["strecken"] > 0
    assert seite.evaluate("document.getElementById('pk-schalter').getBoundingClientRect().height") >= 44
    seite.click("#pk-schalter")
    seite.wait_for_timeout(300)
    assert seite.get_attribute("#pk-schalter", "aria-pressed") == "false"
    aus = seite.evaluate(ZAEHLEN)
    assert aus["strecken"] == an["strecken"]  # die Strecken bleiben
    assert aus["gross"] < an["gross"]  # die Punkte der Loipen mit Strecke sind weg
    assert aus["klein"] > 0  # Loipen ohne Strecke behalten einen kleinen Punkt (die Beispielseiten haben welche)
    # Loipe ohne Strecke: Punkt bleibt antippbar (44 px)
    if aus["klein"]:
        flaeche = seite.evaluate("(() => { const r = document.querySelector('#map .mk.klein').parentElement.getBoundingClientRect(); return [r.width, r.height]; })()")
        assert min(flaeche) >= 44
    seite.click("#pk-schalter")
    seite.wait_for_timeout(300)
    assert seite.evaluate(ZAEHLEN) == an


@pytest.mark.req("U61", ak=3)
def test_u61_hinweis_nennt_loipen_ohne_strecke(seite):
    _oeffne(seite)
    assert seite.evaluate("document.getElementById('punkte-hinweis').hidden") is True  # Punkte an: kein Hinweis
    seite.click("#pk-schalter")
    seite.wait_for_timeout(300)
    klein = seite.evaluate(ZAEHLEN)["klein"]
    hinweis = seite.evaluate("(() => { const h = document.getElementById('punkte-hinweis'); return [h.hidden, h.textContent]; })()")
    assert klein > 0
    assert hinweis[0] is False and "ohne Strecke" in hinweis[1] and "kleiner Punkt" in hinweis[1]


@pytest.mark.req("U61", ak=4)
def test_u61_wahl_bleibt_im_browser_und_wirkt_mit_zustandsfilter(seite):
    _oeffne(seite)
    seite.click("#pk-schalter")
    seite.reload()
    seite.wait_for_selector("#pk-schalter")
    assert seite.get_attribute("#pk-schalter", "aria-pressed") == "false"
    seite.wait_for_selector("#map path.leaflet-interactive")
    assert seite.evaluate(ZAEHLEN)["klein"] > 0
    # der Schalter ist unabhaengig von den Zustandsfiltern: Zustaende bleiben einzeln schaltbar
    seite.click('.mapw .legende .lgb[data-s="geschlossen"]')
    seite.wait_for_timeout(300)
    assert seite.get_attribute("#pk-schalter", "aria-pressed") == "false"
    assert seite.get_attribute('.mapw .legende .lgb[data-s="geschlossen"]', "aria-pressed") == "false"
    seite.click("#pk-schalter")  # zurueck auf Standard, damit Folgetests nicht davon abhaengen
