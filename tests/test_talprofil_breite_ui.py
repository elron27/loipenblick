"""Talprofil in Containerbreite (U54, 19.12.): gleich grosse Schrift auf jedem Bildschirm, mehr Gebiete bei viel Platz, am Handy seitlich wischbar (Stefan 23.12.)."""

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
        assert 340 <= x["svgH"] <= 360, (w, x)  # Hoehe bleibt um 350 px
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
def test_handy_tal_laesst_sich_wischen(browser, basis):
    """Stefan 23.12. abends: am Handy wieder links und rechts wischen; die Seite selbst bleibt stehen."""
    ctx, p, r = _lade(browser, basis, 390, 800, handy=True)
    assert r["seite"] == r["fenster"], "Seite scrollt nie waagerecht"
    assert r["scrBreit"] > 200 and r["koepfe"] >= 8, r
    mitte = """() => { const s = document.querySelector('.sky .scr'), k = s.querySelector('a[aria-pressed=true] .kopf').getBoundingClientRect(), b = s.getBoundingClientRect();
      return {sichtbar: k.left >= b.left && k.right <= b.right, x: s.scrollLeft, max: s.scrollWidth - s.clientWidth, y: b.top + b.height / 2}; }"""
    start = p.evaluate(mitte)
    assert start["sichtbar"], "der gewaehlte Ort steht zu Beginn im Bild"

    def wische(dx):  # echte Beruehrung, nicht scrollLeft
        cdp, x = ctx.new_cdp_session(p), 195 - dx / 2
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": start["y"]}]})
        for i in range(1, 11):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * i / 10, "y": start["y"]}]})
            p.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        p.wait_for_timeout(600)

    hin = -200 if start["x"] < start["max"] / 2 else 200
    wische(hin)
    nach = p.evaluate(mitte)["x"]
    assert abs(nach - start["x"]) > 100, (start, nach)
    # Tippen auf einen Ort behaelt die Stelle, an der man gerade ist
    p.evaluate("""() => { const b = document.querySelector('.sky .scr').getBoundingClientRect();
      [...document.querySelectorAll('.sky a[aria-pressed=false]')].filter(a => { const r = a.querySelector('.kopf').getBoundingClientRect(); return r.left > b.left && r.right < b.right; })[0].dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true})); }""")
    assert abs(p.evaluate(mitte)["x"] - nach) <= 1
    ctx.close()


@pytest.mark.req("U54", ak=5)
def test_tal_ohne_zeichen_und_rot(browser, basis):
    ctx, p, _ = _lade(browser, basis, 1920, 1080)
    r = p.evaluate("() => ({text: document.querySelectorAll('.sky svg a text').length, kopfText: document.querySelectorAll('.sky svg circle.kopf ~ text.k').length, rot: [...document.querySelectorAll('.sky svg circle.kopf')].filter(c => /c9585a|#c0|rgb\\(2[0-9]{2}, ?[0-9]{1,2}, ?[0-9]{1,2}\\)/i.test(c.getAttribute('fill')||'')).length})")
    ctx.close()
    assert r["rot"] == 0 and r["kopfText"] == 0


WETTER = """w => { const d = new Date(), heute = d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
  LB.S.gebiete.forEach(g => { g.vorhersage = [{datum: heute, symbol: w, tmin: -5, tmax: 1}]; }); LB.S.heuteHtml = null; dispatchEvent(new Event('hashchange')); }"""
HIMMEL = """() => { const h = document.querySelector('.himmel'), n = s => [...h.querySelectorAll(s)].filter(e => getComputedStyle(e).display !== 'none').length;
  return {wetter: h.dataset.wetter, sonne: n('.h-sonne'), mond: n('path.h-nacht'), wolken: n('.h-wo'), flocken: n('.h-flocken'), regen: n('.h-regen')}; }"""


@pytest.mark.req("U54", ak=7)
@pytest.mark.parametrize("wetter,sonne,wolken,flocken,regen", [("sonne", 1, 0, 0, 0), ("wolkig", 1, 1, 0, 0), ("bedeckt", 0, 1, 0, 0),
                                                              ("schnee", 0, 1, 1, 0), ("regen", 0, 1, 0, 1), ("schneeregen", 0, 1, 1, 1)])
def test_himmel_zeigt_das_wetter_von_heute(browser, basis, wetter, sonne, wolken, flocken, regen):
    """Stefan 23.12.: Sonne und Wolken passen am PC, wenn sie das Wetter zeigen; am Handy sind sie ihm zu viel."""
    ctx, p, _ = _lade(browser, basis, 1440, 900)
    p.evaluate(WETTER, wetter)
    p.wait_for_function("w => document.querySelector('.himmel').dataset.wetter === w", arg=wetter)
    h = p.evaluate(HIMMEL)
    assert (h["sonne"], min(h["wolken"], 1), h["flocken"], h["regen"]) == (sonne, wolken, flocken, regen), h
    p.emulate_media(color_scheme="dark")
    h = p.evaluate(HIMMEL)
    assert (h["sonne"], h["mond"]) == (0, sonne), h
    ctx.close()


@pytest.mark.req("U54", ak=7)
def test_himmel_am_handy_ruhig(browser, basis):
    ctx, p, _ = _lade(browser, basis, 390, 800, handy=True)
    p.evaluate(WETTER, "schnee")
    p.wait_for_timeout(300)
    assert p.evaluate(HIMMEL) == {"wetter": "", "sonne": 0, "mond": 0, "wolken": 0, "flocken": 0, "regen": 0}
    ctx.close()


@pytest.mark.req("U54", ak=8)
@pytest.mark.parametrize("breite", [320, 390, 1000, 1440])
def test_ueberschrift_steht_frei_im_himmel(browser, basis, breite):
    """Auch ein langer Ortsname laeuft weder in die Ortsnamen des Tals noch aus dem Bild."""
    ctx, p, _ = _lade(browser, basis, breite, 850, handy=breite < 700)
    r = p.evaluate("""() => { const S = LB.S, slug = document.querySelector('#ortpanel').dataset.ort; S.gebiete.filter(g => g.slug === slug)[0].name = 'Hohenbogen, Furth im Wald und Waldmünchen';
      S.heuteHtml = null; dispatchEvent(new Event('hashchange'));
      const sky = document.querySelector('.sky').getBoundingClientRect(), box = e => { const m = document.createRange(); m.selectNodeContents(e); return m.getBoundingClientRect(); };
      const texte = [...document.querySelectorAll('.talk > *')].map(box), namen = [...document.querySelectorAll('.s-t')].map(e => e.getBoundingClientRect()).filter(n => n.right > sky.left && n.left < sky.right);
      return {titel: document.querySelector('.sky h1').textContent, raus: texte.some(t => t.right > sky.right || t.bottom > sky.bottom),
        treffer: namen.filter(n => texte.some(t => n.left < t.right && n.right > t.left && n.top < t.bottom && n.bottom > t.top)).length}; }""")
    ctx.close()
    assert r == {"titel": "Hohenbogen, Furth im Wald und Waldmünchen", "raus": False, "treffer": 0}


KETTE = """r => { LB.S.gebiete.forEach(g => { g.relief_m = r; }); LB.S.heuteHtml = null; dispatchEvent(new Event('hashchange')); }"""
KAMM = """() => { const y = document.querySelector('.himmel path[fill="url(#h-a)"]').getAttribute('d').match(/L\\S+ (\\S+?)(?=L|V)/g).map(t => +t.split(' ')[1]);
  let knick = 0; for (let i = 1; i < y.length - 1; i++) knick = Math.max(knick, Math.abs(y[i - 1] - 2 * y[i] + y[i + 1]));
  let steil = 0; for (let i = 1; i < y.length; i++) steil = Math.max(steil, Math.abs(y[i] - y[i - 1]) / 6);
  return {oben: Math.min(...y), steil, knick, n: y.length}; }"""


@pytest.mark.req("U54", ak=9)
@pytest.mark.parametrize("breite", [390, 1440])
def test_berge_je_nach_gegend(browser, basis, breite):
    ctx, p, _ = _lade(browser, basis, breite, 850, handy=breite < 700)
    r = {}
    for relief in (200, 550, 1000, 1400):
        p.evaluate(KETTE, relief)
        p.wait_for_function("r => document.querySelector('.himmel').dataset.relief === String(r)", arg=relief)
        r[relief] = p.evaluate(KAMM)
    ctx.close()
    assert all(x["n"] > 50 for x in r.values()), r
    werte = [r[k] for k in sorted(r)]
    assert all(a["oben"] > b["oben"] for a, b in zip(werte, werte[1:])), r  # bergiger = hoeher (kleineres y)
    assert all(a["steil"] < b["steil"] for a, b in zip(werte, werte[1:])) and r[1400]["steil"] > 2 * r[200]["steil"], r  # und steiler
    assert all(x["knick"] < 6 for x in r.values()), r  # runde Kuppen, keine Zacken


def test_screenshots(browser, basis):
    ziel = os.environ.get("SCREENSHOT_DIR")
    if not ziel:
        pytest.skip("kein SCREENSHOT_DIR")
    Path(ziel).mkdir(parents=True, exist_ok=True)
    for n, w, h, m in [("390", 390, 844, True), ("1280", 1280, 800, False), ("1920", 1920, 1080, False), ("2560", 2560, 1440, False), ("3440", 3440, 1440, False)]:
        ctx, p, _ = _lade(browser, basis, w, h, handy=m)
        p.screenshot(path=f"{ziel}/{os.environ.get('PRAEFIX', 'nachher')}-{n}.png")
        ctx.close()
