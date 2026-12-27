"""Loipen-Ansichten (U55, 19.12.): Reiter Liste, Tabelle, Gebiete, Heute fahrbar mit gemeinsamer Filterleiste,
Mehrfachsortierung und Merken-Stern in der Tabelle."""

import json

import pytest

from tests.test_website_ui import _server, basis, browser  # noqa: F401  (Fixtures)

BASIS = "/index.html#/loipen?demo=1"


def _seite_ohne_reiter(browser, basis):
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True, locale="de-DE")
    p = ctx.new_page()
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.goto(basis + BASIS)
    p.wait_for_selector("#view .lg")
    p.fehler = fehler
    return ctx, p


def _seite(browser, basis, w=1280, h=900, query="", handy=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=handy, has_touch=handy, locale="de-DE")
    p = ctx.new_page()
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.goto(basis + BASIS + query)
    p.wait_for_selector("#view .ansicht, #view .lg")
    p.fehler = fehler
    return ctx, p


def test_reiter_je_fensterbreite(browser, basis):
    # mittel (1280): vier Reiter, Liste zuerst, wie bisher
    ctx, p = _seite(browser, basis)
    assert p.eval_on_selector_all(".ansicht a", "els => els.map(e => e.textContent)") == ["Liste", "Tabelle", "Gebiete", "Heute fahrbar"]
    assert p.locator(".lg").count() == 1 and p.locator("table.ltab").count() == 0
    ctx.close()
    # breit (1920): keine Liste, Tabelle ist Standard mit Sortierfolge Zustand, Entfernung, Stand
    ctx, p = _seite(browser, basis, w=1920, h=1080)
    assert p.eval_on_selector_all(".ansicht a", "els => els.map(e => e.textContent)") == ["Tabelle", "Gebiete", "Heute fahrbar"]
    p.wait_for_selector("table.ltab tbody tr")
    assert p.locator(".lg").count() == 0
    assert p.locator("#view .sfolge").count() == 0, "keine eigene Sortierleiste mehr"
    aktiv = p.eval_on_selector_all("th[data-s][aria-sort=ascending]", "els => els.map(e => e.dataset.s)")
    assert aktiv == ["status", "entfernung", "stand"]
    ctx.close()
    # schmal (Handy): keine Reiter, nur die Kachelliste
    ctx, p = _seite_ohne_reiter(browser, basis)
    assert p.locator(".ansicht").count() == 0 and p.locator(".lg .lp").count() > 0 and p.locator("table.ltab").count() == 0
    ctx.close()
    assert p.fehler == []


def test_spaltenfilter_und_gemeinsamer_filterzustand(browser, basis):
    ctx, p = _seite(browser, basis, w=1920, h=1080)
    p.wait_for_selector("table.ltab tbody tr")
    assert p.locator(".fbar select[data-fk=zustand]").count() == 1 and p.locator("tr.fz").count() == 0
    p.select_option("select[data-fk=zustand]", "geschlossen")
    p.wait_for_function("location.hash.indexOf('zustand=geschlossen') >= 0")
    p.wait_for_selector("table.ltab tbody tr")
    st = set(p.eval_on_selector_all("table.ltab tbody tr td:first-child", "els => els.map(e => e.textContent.trim())"))
    assert st == {"Geschlossen"}
    # derselbe Filter gilt in Gebiete und steht dort im eingeklappten Feld "Filter"
    p.click(".ansicht a:has-text('Gebiete')")
    p.wait_for_selector(".gnav button")
    assert "1 aktiv" in p.inner_text("details.fkomp > summary")
    st2 = set(p.eval_on_selector_all(".gseite .bz .st", "els => els.map(e => e.textContent.trim())"))
    ctx.close()
    assert st2 == {"Geschlossen"}
    assert p.fehler == []


def test_tabelle_sortierpfeile_in_den_spaltenkoepfen(browser, basis):
    ctx, p = _seite(browser, basis, query="&v=tabelle")
    p.wait_for_selector("table.ltab tbody tr")
    # Standard: Zustand, Entfernung, Stand mit Rang 1 bis 3
    assert p.eval_on_selector_all("th[data-s] sup.rg", "els => els.map(e => e.textContent)") == ["1", "2", "3"]
    # Klick auf "Länge": wird erstes Kriterium, die anderen folgen
    p.click("th[data-s=laenge]")
    p.wait_for_function("decodeURIComponent(location.hash).indexOf('sort=laenge,status,entfernung') >= 0")
    # Klick auf das erste Kriterium kippt die Richtung
    p.wait_for_selector("th[data-s=laenge][aria-sort=ascending]")
    p.click("th[data-s=laenge]")
    p.wait_for_selector("th[data-s=laenge][aria-sort=descending]")
    # Zustand zuerst nach Wiederherstellen der Standardsortierung
    p.goto(basis + BASIS + "&v=tabelle")
    p.wait_for_selector("table.ltab tbody tr")
    zustaende = p.eval_on_selector_all("table.ltab tbody tr:not(:has(.badge.sonder)) td:first-child", "els => els.map(e => e.textContent.trim())")
    ctx.close()
    rang = {"Offen": 0, "Eingeschränkt": 1, "Unbekannt": 2, "Geschlossen": 3}
    zahlen = [rang[z] for z in zustaende if z in rang]
    assert zahlen == sorted(zahlen)
    assert p.fehler == []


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


def test_heute_fahrbar_zwei_spalten(browser, basis):
    ctx, p = _seite(browser, basis, w=1600, query="&v=heute")
    p.wait_for_selector(".hsp")
    xs = p.eval_on_selector_all(".hsp", "els => els.map(e => Math.round(e.getBoundingClientRect().left))")
    nur_befahrbare = p.eval_on_selector_all(".hsp:first-child .bz .st", "els => els.map(e => e.textContent.trim())")
    ctx.close()
    assert len(xs) == 2 and xs[0] < xs[1]
    assert nur_befahrbare and set(nur_befahrbare) == {"Offen"}


@pytest.mark.parametrize("ansicht", ["tabelle", "gebiete", "heute"])
def test_handy_ohne_waagerechtes_scrollen(browser, basis, ansicht):
    ctx, p = _seite(browser, basis, w=390, h=800, query=f"&v={ansicht}", handy=True)  # am Handy gilt immer die Liste
    p.wait_for_timeout(300)
    assert p.locator(".ansicht").count() == 0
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
        for v in ("tabelle", "gebiete", "heute"):
            for name, (w, h, handy) in {"desk": (2560, 1440, False), "ultrawide": (3440, 1440, False), "handy": (390, 800, True)}.items():
                ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=schema, is_mobile=handy, has_touch=handy, locale="de-DE")
                p = ctx.new_page()
                p.goto(basis + BASIS + ("&v=" + v if v else ""))
                p.wait_for_selector("#view .ansicht, #view .lg")
                p.wait_for_timeout(400)
                p.screenshot(path=str(ziel / f"{pre}-{v or 'liste'}-{name}-{'hell' if schema == 'light' else 'dunkel'}.png"))
                ctx.close()


@pytest.mark.req("U55", ak=[1, 2])
def test_loipen_im_gebiet_als_tabelle_mit_filterknopf(browser, basis):
    """Stefan 20.12.2026: Gebietsseite zeigt die Loipen als Tabelle; die Filter der Tabellenansicht erscheinen erst nach Klick."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="de-DE")
    p = ctx.new_page()
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.goto(basis + "/index.html#/gebiet/kreuth")
    p.wait_for_selector("#gloipen table.ltab")
    assert p.locator("#gloipen .lp").count() == 0
    assert p.locator("#gloipen .fbar").count() == 0  # Filter noch nicht eingeblendet
    gesamt = p.locator("#gloipen tbody tr").count()
    assert gesamt > 1
    assert "Gebiet" not in p.locator("#gloipen thead").inner_text()  # gilt fuers ganze Gebiet
    p.locator("#gl-filter").click()
    assert p.locator("#gloipen .fbar").count() == 1 and p.locator("#gl-filter").get_attribute("aria-expanded") == "true"
    p.locator('#gloipen [data-gk="text"]').fill("zzz-keine-loipe")
    p.locator('#gloipen [data-gk="text"]').press("Enter")
    p.wait_for_selector("#gloipen .leer")
    assert "Filter (1 aktiv)" in p.locator("#gl-filter").inner_text()
    p.locator("#gl-weg").click()
    p.wait_for_selector("#gloipen tbody tr")
    assert p.locator("#gloipen tbody tr").count() == gesamt
    assert fehler == []
    ctx.close()


def test_loipen_im_gebiet_bleiben_am_handy_kacheln(browser, basis):
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True, locale="de-DE")
    p = ctx.new_page()
    p.goto(basis + "/index.html#/gebiet/kreuth")
    p.wait_for_selector("#gloipen .lg .lp")
    assert p.locator("#gloipen table").count() == 0 and p.locator("#gl-filter").count() == 0
    ctx.close()


@pytest.mark.req("U12", ak=[2])
@pytest.mark.parametrize("breite, zuerst, eintrag", [(390, 8, "#gloipen .lp"), (1280, 15, "#gloipen tbody tr")])
def test_loipen_stehen_vor_schnee_und_grosse_gebiete_gekuerzt(browser, basis, breite, zuerst, eintrag):
    """Stefan 27.12.2026: Loipen direkt nach den Kennzahlen; 30 Loipen schieben Schnee und Anreise nicht weg."""
    neu = {}
    for datei in (basis.ordner / "daten").glob("*.json"):
        d = json.loads(datei.read_text(encoding="utf-8"))
        for g in d["gebiete"]:
            if g["slug"] == "kreuth":
                l = g["loipen"][0]
                g["loipen"] = [{**l, "id": 900000 + i, "name": f"Loipe {i:02d}", "status": "offen" if i == 29 else "geschlossen"} for i in range(30)]
                neu[f"daten/{datei.name}"] = json.dumps(d).encode()
    assert neu
    server = _server(basis.ordner, neu)
    adresse = f"http://127.0.0.1:{server.server_address[1]}"
    ctx = browser.new_context(viewport={"width": breite, "height": 800}, locale="de-DE", service_workers="block")
    p = ctx.new_page()
    p.goto(adresse + "/index.html#/gebiet/kreuth")
    p.wait_for_selector(eintrag)
    p.wait_for_function("LB.S.teil === false")
    titel = p.locator("#view h2.sec").all_inner_texts()
    assert titel[0] == "Loipen" and titel.index("Schnee") == 1
    assert p.locator(eintrag).count() == zuerst
    assert "Loipe 29" in p.locator(eintrag).first.inner_text()  # die einzige offene steht oben
    p.get_by_role("button", name="Alle 30 Loipen zeigen").click()
    assert p.locator(eintrag).count() == 30 and p.locator("#gl-alle").count() == 0
    assert "Loipe" in p.evaluate("document.activeElement.textContent")  # Tastatur: weiter bei der ersten neuen Loipe
    p.goto(adresse + "/index.html#/loipen")
    p.wait_for_selector("h1:has-text('Loipen')")
    p.go_back()
    p.wait_for_selector(eintrag)
    assert p.locator(eintrag).count() == 30
    ctx.close()
    server.shutdown()


@pytest.mark.req("U55", ak=[1])
def test_filter_am_handy_im_raster(browser, basis):
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True, locale="de-DE")
    p = ctx.new_page()
    p.goto(basis + "/index.html#/loipen")
    p.click("#f-mehr")
    reihen = p.evaluate("""() => { const r = {}; document.querySelectorAll('#f-panel > .filter > :not(.vh)').forEach(e => {
      const b = e.getBoundingClientRect(); (r[Math.round(b.top)] = r[Math.round(b.top)] || []).push([Math.round(b.left), Math.round(b.right)]); });
      return Object.keys(r).sort((a, b) => a - b).map(k => r[k]); }""")
    assert [len(r) for r in reihen] == [3, 3, 2, 2]
    assert len({r[0][0] for r in reihen}) == 1 and len({r[-1][1] for r in reihen}) == 1  # gemeinsame linke und rechte Kante
    ctx.close()
