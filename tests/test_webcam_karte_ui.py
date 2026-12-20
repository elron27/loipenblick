"""Webcam-Ebene auf der Karte: Kamerasymbol je Gebiet, Schalter in der Legende, nur Links (U49).

Nutzt die Seite aus tests/test_website_ui.py (Beispielseiten, Vorschau mit ?demo=1).
Webcams haben keine eigenen Koordinaten: das Symbol sitzt auf der Gebietsmitte.
"""

import pytest

from tests.test_website_ui import basis, browser, seite  # noqa: F401  (Fixtures)

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.req("U49", ak=1)
def test_webcam_symbole_und_schalter_auf_der_karte(seite):
    seite.open("#/karte?demo=1")
    seite.wait_for_selector("#map .mk, #map .mkc")
    seite.wait_for_selector("#wc-schalter")
    # Standard: aus, keine Webcam-Symbole
    assert seite.get_attribute("#wc-schalter", "aria-pressed") == "false"
    assert seite.evaluate("document.querySelectorAll('#map .wcm').length") == 0
    seite.click("#wc-schalter")
    n = seite.evaluate("document.querySelectorAll('#map .wcm').length")
    assert n > 0
    # Tippflaeche mindestens 44 px, Schalter 44 px hoch, Farbe nicht rot
    flaeche = seite.evaluate("(() => { const r = document.querySelector('#map .wcm').parentElement.getBoundingClientRect(); return [r.width, r.height]; })()")
    assert min(flaeche) >= 44
    assert seite.evaluate("document.getElementById('wc-schalter').getBoundingClientRect().height") >= 44
    bg = seite.evaluate("getComputedStyle(document.querySelector('#map .wcm')).backgroundColor")
    r, g, b = [int(x) for x in bg[4:-1].split(",")[:3]]
    assert b > r  # blau/cyan, nie rot
    # Schalter blendet die Ebene aus und wieder ein
    assert seite.get_attribute("#wc-schalter", "aria-pressed") == "true"
    seite.click("#wc-schalter")
    assert seite.evaluate("document.querySelectorAll('#map .wcm').length") == 0
    assert seite.get_attribute("#wc-schalter", "aria-pressed") == "false"
    seite.click("#wc-schalter")
    assert seite.evaluate("document.querySelectorAll('#map .wcm').length") == n


@pytest.mark.req("U49", ak=1)
def test_webcam_links_nur_verlinkt_ohne_bild(seite):
    seite.open("#/karte?demo=1")
    seite.wait_for_selector("#wc-schalter")
    assert seite.evaluate("document.querySelectorAll('#map img[src*=webcam], #map iframe').length") == 0
