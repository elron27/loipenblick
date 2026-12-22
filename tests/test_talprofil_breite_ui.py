"""Talprofil in Containerbreite (U54, 19.12.): gleich grosse Schrift auf jedem Bildschirm, mehr Gebiete bei viel Platz, Handy scrollt seitlich."""

import os
from pathlib import Path

import pytest

from tests.test_website_ui import basis, browser  # noqa: F401  (Fixtures)

HEUTE = "#/?demo=1&ort=Schliersee"
JS = """() => { const sky = document.querySelector('.sky'), svg = sky.querySelector('.scr svg'), t = svg.querySelector('.s-t');
  const vb = svg.viewBox.baseVal;
  return {skyB: sky.getBoundingClientRect().width, svgH: svg.getBoundingClientRect().height, vbB: vb.width,
    schrift: t.getBoundingClientRect().height / t.querySelectorAll('tspan').length,
    koepfe: svg.querySelectorAll('circle.kopf').length, karten: document.querySelectorAll('.cards .gc').length,
    heuteB: document.querySelector('.heute').getBoundingClientRect().width,
    seite: document.documentElement.scrollWidth, fenster: innerWidth, scr: document.querySelector('.sky .scr').scrollLeft,
    scrBreit: document.querySelector('.sky .scr').scrollWidth - document.querySelector('.sky .scr').clientWidth}; }"""


def _lade(browser, basis, w, h, handy=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=handy, has_touch=handy, locale="de-DE")
    p = ctx.new_page()
    p.goto(basis + "/index.html" + HEUTE)
    p.wait_for_selector(".sky svg circle.kopf", state="attached")
    p.wait_for_timeout(400)
    return ctx, p, p.evaluate(JS)


@pytest.mark.req("U54", ak=[1, 2])
def test_tal_hat_festes_mass_auf_jedem_bildschirm(browser, basis):
    r = {}
    for w in (1280, 1920, 2560, 3440):
        ctx, p, r[w] = _lade(browser, basis, w, 1440)
        ctx.close()
    for w, x in r.items():
        assert x["heuteB"] <= 1400 + 1, (w, x)
        assert 300 <= x["svgH"] <= 420, (w, x)  # Hoehe bleibt um 340 px
        assert abs(x["vbB"] - x["skyB"]) <= 4, (w, x)  # Zeichnung 1:1 in Containerbreite
    schriften = [round(x["schrift"]) for x in r.values()]
    assert max(schriften) - min(schriften) <= 2, schriften  # Schrift gleich gross
    assert r[2560]["skyB"] == r[3440]["skyB"]  # Deckel: Ultrawide wird nicht groesser


@pytest.mark.req("U54", ak=3)
def test_mehr_platz_mehr_gebiete(browser, basis):
    ctx, p, schmal = _lade(browser, basis, 1000, 900)
    ctx.close()
    ctx, p, breit = _lade(browser, basis, 2560, 1440)
    ctx.close()
    assert breit["koepfe"] >= schmal["koepfe"] and 8 <= breit["koepfe"] <= 12
    assert breit["karten"] == breit["koepfe"]


@pytest.mark.req("U54", ak=4)
def test_handy_tal_scrollt_seitlich_und_startet_in_der_mitte(browser, basis):
    ctx, p, r = _lade(browser, basis, 390, 800, handy=True)
    ctx.close()
    assert r["seite"] == r["fenster"], "Seite scrollt nie waagerecht"
    assert r["scrBreit"] > 100 and abs(r["scr"] - r["scrBreit"] / 2) <= 3, r


@pytest.mark.req("U54", ak=5)
def test_tal_ohne_zeichen_und_rot(browser, basis):
    ctx, p, _ = _lade(browser, basis, 1920, 1080)
    r = p.evaluate("() => ({text: document.querySelectorAll('.sky svg a text').length, kopfText: document.querySelectorAll('.sky svg circle.kopf ~ text.k').length, rot: [...document.querySelectorAll('.sky svg circle.kopf')].filter(c => /c9585a|#c0|rgb\\(2[0-9]{2}, ?[0-9]{1,2}, ?[0-9]{1,2}\\)/i.test(c.getAttribute('fill')||'')).length})")
    ctx.close()
    assert r["rot"] == 0 and r["kopfText"] == 0


def test_screenshots(browser, basis):
    ziel = os.environ.get("SCREENSHOT_DIR")
    if not ziel:
        pytest.skip("kein SCREENSHOT_DIR")
    Path(ziel).mkdir(parents=True, exist_ok=True)
    for n, w, h, m in [("390", 390, 844, True), ("1280", 1280, 800, False), ("1920", 1920, 1080, False), ("2560", 2560, 1440, False), ("3440", 3440, 1440, False)]:
        ctx, p, _ = _lade(browser, basis, w, h, handy=m)
        p.screenshot(path=f"{ziel}/{os.environ.get('PRAEFIX', 'nachher')}-{n}.png")
        ctx.close()
