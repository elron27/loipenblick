"""Volle Seitenbreite am Desktop (17.12.): Karte und Listen nutzen breite Bildschirme, Fliesstext bleibt lesbar, Handy unveraendert."""

import os
from pathlib import Path

import pytest

from tests.test_website_ui import basis, browser  # noqa: F401  (Fixtures)

ANSICHTEN = {"heute": "#/?demo=1&ort=Schliersee", "karte": "#/karte?demo=1&region=tegernseer-tal", "loipen": "#/loipen?demo=1"}


def _seite(browser, basis, w, h, ziel, schema="light", handy=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=schema, is_mobile=handy, has_touch=handy, locale="de-DE")
    p = ctx.new_page()
    p.goto(basis + "/index.html" + ziel)
    p.wait_for_selector("#view > *")
    p.wait_for_timeout(600)
    return ctx, p


@pytest.mark.parametrize("ansicht", list(ANSICHTEN))
def test_breiter_bildschirm_nutzt_breite(browser, basis, ansicht):
    ctx, p = _seite(browser, basis, 2520, 1200, ANSICHTEN[ansicht])
    r = p.evaluate("() => ({v: document.querySelector('#view').getBoundingClientRect().width, s: document.documentElement.scrollWidth, f: innerWidth})")
    ctx.close()
    assert r["v"] >= 1800 and r["v"] <= 2000, r
    assert r["s"] == r["f"], "kein waagerechtes Scrollen"


def test_normaler_laptop_unveraendert(browser, basis):
    ctx, p = _seite(browser, basis, 1280, 800, ANSICHTEN["karte"])
    v = p.evaluate("document.querySelector('#view').getBoundingClientRect().width")
    ctx.close()
    assert v <= 1240


def test_handy_unveraendert(browser, basis):
    ctx, p = _seite(browser, basis, 390, 800, ANSICHTEN["loipen"], handy=True)
    r = p.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
    ctx.close()
    assert r[0] == r[1]


def test_fliesstext_bleibt_lesbar(browser, basis):
    ctx = browser.new_context(viewport={"width": 2520, "height": 1200})
    p = ctx.new_page()
    p.goto(basis + "/datenschutz.html")
    w = p.evaluate("document.querySelector('main.text p').getBoundingClientRect().width")
    ctx.close()
    assert w <= 760


@pytest.mark.skipif(not os.environ.get("SCREENSHOT_DIR"), reason="nur fuer Vorher/Nachher-Bilder")
def test_screenshots(browser, basis):
    ziel = Path(os.environ["SCREENSHOT_DIR"])
    ziel.mkdir(parents=True, exist_ok=True)
    pre = os.environ.get("SCREENSHOT_PREFIX", "nachher")
    for schema in ("light", "dark"):
        for a, h in ANSICHTEN.items():
            for name, (w, hh, handy) in {"desk": (2520, 1200, False), "handy": (390, 800, True)}.items():
                ctx, p = _seite(browser, basis, w, hh, h, schema, handy)
                p.screenshot(path=str(ziel / f"{pre}-{name}-{a}-{'hell' if schema == 'light' else 'dunkel'}.png"))
                ctx.close()
