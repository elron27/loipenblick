"""Loipen-Ansichten (U54, 19.12.): Reiter Liste, Tabelle, Gebiete, Heute fahrbar mit gemeinsamer Filterleiste,
Mehrfachsortierung und Merken-Stern in der Tabelle."""

import pytest

from tests.test_website_ui import basis, browser  # noqa: F401  (Fixtures)

BASIS = "/index.html#/loipen?demo=1"


def _seite(browser, basis, w=1280, h=900, query="", handy=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=handy, has_touch=handy, locale="de-DE")
    p = ctx.new_page()
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.goto(basis + BASIS + query)
    p.wait_for_selector("#view .ansicht")
    p.fehler = fehler
    return ctx, p


def test_reiter_und_gemeinsame_filter(browser, basis):
    ctx, p = _seite(browser, basis)
    namen = p.eval_on_selector_all(".ansicht a", "els => els.map(e => e.textContent)")
    assert namen == ["Liste", "Tabelle", "Gebiete", "Heute fahrbar"]
    filter_je_ansicht = {}
    for v in ("", "&v=tabelle", "&v=gebiete", "&v=heute"):
        p.goto(basis + BASIS + v)
        p.wait_for_selector("#view .filter")
        filter_je_ansicht[v] = p.eval_on_selector_all(".filter .tog", "els => els.map(e => e.textContent)")
    ctx.close()
    ref = filter_je_ansicht[""]
    assert "Gemerkte" in ref and "Nur offene" in ref
    assert all(f == ref for f in filter_je_ansicht.values()), filter_je_ansicht
    assert p.fehler == []


def test_tabelle_mehrfachsortierung_und_adresse(browser, basis):
    ctx, p = _seite(browser, basis, query="&v=tabelle")
    p.wait_for_selector("table.ltab tbody tr")
    assert p.eval_on_selector("#sf0", "e => e.value") == "status"
    p.select_option("#sf1", "stand")
    p.wait_for_function("location.hash.indexOf('sort=status%2Cstand') >= 0 || location.hash.indexOf('sort=status,stand') >= 0")
    # Zustand zuerst (Sonderloipen zaehlen eine Stufe schlechter und sind hier ausgenommen)
    zustaende = p.eval_on_selector_all("table.ltab tbody tr:not(:has(.badge.sonder)) td:first-child", "els => els.map(e => e.textContent.trim())")
    ctx.close()
    ordnung = [z for z in zustaende]
    rang = {"Offen": 0, "Eingeschränkt": 1, "Unbekannt": 2, "Geschlossen": 3}
    zahlen = [rang[z] for z in ordnung if z in rang]
    assert zahlen == sorted(zahlen)


def test_tabelle_stern_merkt_und_filter_gemerkte(browser, basis):
    ctx, p = _seite(browser, basis, query="&v=tabelle")
    p.wait_for_selector("button.stern")
    p.locator("button.stern").first.click()
    assert p.locator("button.stern").first.get_attribute("aria-pressed") == "true"
    p.goto(basis + BASIS + "&v=heute&gemerkt=1")
    p.wait_for_selector("#view .filter")
    n = p.eval_on_selector_all("#view .bz, #view .kz", "e => e.length")
    ctx.close()
    assert n == 1


def test_gebiete_zeigt_gewaehltes_gebiet(browser, basis):
    ctx, p = _seite(browser, basis, query="&v=gebiete")
    p.wait_for_selector(".gnav button")
    erstes = p.eval_on_selector(".gkopf h2", "e => e.textContent")
    n = p.locator(".gnav button").count()
    assert n > 1
    p.locator(".gnav button").nth(1).click()
    p.wait_for_function("t => document.querySelector('.gkopf h2').textContent !== t", arg=erstes)
    ctx.close()
    assert p.fehler == []


def test_heute_fahrbar_drei_spalten(browser, basis):
    ctx, p = _seite(browser, basis, w=1600, query="&v=heute")
    p.wait_for_selector(".hsp")
    xs = p.eval_on_selector_all(".hsp", "els => els.map(e => Math.round(e.getBoundingClientRect().left))")
    nur_befahrbare = p.eval_on_selector_all(".hsp:first-child .bz .st", "els => els.map(e => e.textContent.trim())")
    ctx.close()
    assert len(xs) == 3 and xs[0] < xs[1] < xs[2]
    assert nur_befahrbare and set(nur_befahrbare) == {"Offen"}


@pytest.mark.parametrize("ansicht", ["tabelle", "gebiete", "heute"])
def test_handy_ohne_waagerechtes_scrollen(browser, basis, ansicht):
    ctx, p = _seite(browser, basis, w=390, h=800, query=f"&v={ansicht}", handy=True)
    p.wait_for_timeout(300)
    r = p.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
    ctx.close()
    assert r[0] == r[1]


@pytest.mark.skipif(not __import__("os").environ.get("SCREENSHOT_DIR"), reason="nur fuer Bilder")
def test_screenshots(browser, basis):
    import os
    from pathlib import Path
    ziel = Path(os.environ["SCREENSHOT_DIR"])
    ziel.mkdir(parents=True, exist_ok=True)
    pre = os.environ.get("SCREENSHOT_PREFIX", "nachher")
    for schema in ("light", "dark"):
        for v in ("", "tabelle", "gebiete", "heute"):
            for name, (w, h, handy) in {"desk": (2560, 1440, False), "laptop": (1280, 800, False), "handy": (390, 800, True)}.items():
                ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=schema, is_mobile=handy, has_touch=handy, locale="de-DE")
                p = ctx.new_page()
                p.goto(basis + BASIS + ("&v=" + v if v else ""))
                p.wait_for_selector("#view .ansicht")
                p.wait_for_timeout(400)
                p.screenshot(path=str(ziel / f"{pre}-{v or 'liste'}-{name}-{'hell' if schema == 'light' else 'dunkel'}.png"))
                ctx.close()
