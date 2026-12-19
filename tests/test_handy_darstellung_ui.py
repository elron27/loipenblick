"""Handy-Darstellung (14.12.): Kopfleiste und Talprofil laufen bei 360, 390 und 430 px nicht ueber (das Tal scrollt seitlich, U54)."""

import pytest

from tests.test_website_ui import basis, browser  # noqa: F401  (Fixtures)


@pytest.mark.parametrize("breite", [360, 390, 430])
def test_handy_kopfleiste_und_talprofil_ohne_abschneiden(browser, basis, breite):
    ctx = browser.new_context(viewport={"width": breite, "height": 800}, is_mobile=True, has_touch=True)
    p = ctx.new_page()
    p.goto(basis + "/index.html#/?demo=1&ort=Schliersee")
    p.wait_for_selector(".sky svg circle.kopf", state="attached")
    r = p.evaluate("""() => ({
      seite: document.documentElement.scrollWidth, fenster: innerWidth,
      name: getComputedStyle(document.querySelector('.logo span')).display,
      ortRechts: document.querySelector('#ort').getBoundingClientRect().right,
      ortAbgeschnitten: document.querySelector('#ort').scrollWidth > document.querySelector('#ort').clientWidth,
      scroll: document.querySelector('.sky .scr').scrollWidth > document.querySelector('.sky .scr').clientWidth + 1,
      koepfe: document.querySelectorAll('.sky svg circle.kopf').length})""")
    ctx.close()
    assert r["seite"] == r["fenster"]
    assert r["name"] != "none" and r["ortRechts"] <= breite and not r["ortAbgeschnitten"]
    # U54 (19.12.): das Tal ist am Handy breiter als der Bildschirm und scrollt seitlich, die Seite selbst nicht
    assert r["scroll"] and 1 <= r["koepfe"] <= 7
