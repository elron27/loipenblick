"""GUI-Durchgang vom 22.12.2026: Verhalten, das es vorher nicht gab (Laden in zwei Schritten, Mehr anzeigen, Suche ohne
Sackgasse, gemeinsame Filter von Liste und Karte, eine Aussage auf der Startseite)."""

import json
import re

import pytest

from tests.test_website_ui import basis, browser  # noqa: F401  (Fixtures)

playwright = pytest.importorskip("playwright.sync_api")

ORT = "localStorage.getItem('ort') || localStorage.setItem('ort', JSON.stringify({name:'Holzkirchen', lat:47.885, lon:11.699, art:'ort'}))"


@pytest.fixture
def oeffne(browser, basis):  # noqa: F811
    offen = []

    def _oeffne(pfad, handy=False, ort=True, vorher=None):
        ctx = browser.new_context(viewport={"width": 390, "height": 844} if handy else {"width": 1440, "height": 900},
                                  is_mobile=handy, has_touch=handy, locale="de-DE", service_workers="block")
        page = ctx.new_page()
        page.fehler = []
        page.on("pageerror", lambda e: page.fehler.append(str(e)))
        if ort:
            page.add_init_script(ORT)
        if vorher:
            vorher(page)
        page.goto(f"{basis}/{pfad}")
        page.wait_for_selector("#view > *")
        page.wait_for_function("LB.S.teil === false")
        offen.append((ctx, page))
        return page

    yield _oeffne
    for ctx, page in offen:
        fehler = page.fehler
        ctx.close()
        assert fehler == []


@pytest.mark.req("U55", ak=1)
def test_mehr_anzeigen_und_zurueck_an_dieselbe_stelle(oeffne):
    p = oeffne("#/loipen", handy=True)
    assert p.locator("a.lp").count() == 50
    p.click("#mehr")
    assert p.locator("a.lp").count() == 100
    assert p.evaluate("document.activeElement === document.querySelectorAll('a.lp')[50]")
    p.locator("a.lp").nth(70).scroll_into_view_if_needed()
    p.wait_for_timeout(200)
    y = p.evaluate("scrollY")
    p.evaluate("(a => { location.hash = a.dataset.h || a.getAttribute('href'); })(document.querySelectorAll('a.lp')[70])")
    p.wait_for_selector(".hist")
    p.wait_for_function("scrollY === 0")
    p.go_back()
    p.wait_for_selector("a.lp")
    p.wait_for_timeout(200)
    assert p.locator("a.lp").count() == 100
    assert abs(p.evaluate("scrollY") - y) < 5


@pytest.mark.req("U55", ak=1)
def test_handy_filter_in_einer_zeile_und_gemeinsam_mit_der_karte(oeffne):
    p = oeffne("#/loipen", handy=True)
    assert p.locator(".fzeile").bounding_box()["height"] <= 60
    assert p.locator("#f-panel").is_hidden()
    p.click("#f-mehr")
    p.locator("#f-panel .tog", has_text="Skating").first.click()
    p.wait_for_function("location.hash.indexOf('technik=skating') > 0")
    p.locator("#f-mehr", has_text="Filter (1)").wait_for()  # die Adresse steht schon vor dem Neuzeichnen fest
    assert p.locator("#f-panel").is_visible()  # bleibt offen
    assert "Skating" in p.evaluate("document.activeElement.textContent")  # Fokus geht beim Neuzeichnen nicht verloren
    p.click(".tabs a[data-tab=karte]")
    p.wait_for_selector("#map .mkw")
    assert "technik=skating" in p.url
    assert p.evaluate("scrollY") == 0
    p.click(".tabs a[data-tab=heute]")
    p.wait_for_selector(".sky")
    p.click(".tabs a[data-tab=loipen]")
    p.wait_for_selector("a.lp")
    assert "technik" not in p.url  # die Startseite beginnt von vorn


@pytest.mark.req("U1")
def test_karte_merkt_sich_den_ausschnitt(oeffne):
    p = oeffne("#/karte")
    p.wait_for_selector("#map .mkw")
    p.locator(".leaflet-control-zoom-in").click()
    p.wait_for_timeout(500)
    vorher = p.evaluate("[__map.getZoom(), __map.getCenter().lat]")
    p.click(".tabs a[data-tab=statistik]")
    p.wait_for_function("!window.__map")
    p.click(".tabs a[data-tab=karte]")
    p.wait_for_selector("#map .mkw")
    p.wait_for_timeout(300)
    nachher = p.evaluate("[__map.getZoom(), __map.getCenter().lat]")
    assert nachher[0] == vorher[0] and abs(nachher[1] - vorher[1]) < 0.01


@pytest.mark.req("U50", ak=3)
def test_buendel_zeigt_anteile_statt_nur_den_besten_zustand(oeffne):
    p = oeffne("#/karte?demo=1")
    p.wait_for_selector("#map .mkc")
    stil = p.locator("#map .mkc").evaluate_all("els => els.map(e => e.style.background)")
    assert all(s.startswith("conic-gradient(") for s in stil)
    # volle Torte ohne helle Mitte (Stefan 23.12.); ohne befahrbare Loipe kleiner
    assert set(p.locator("#map .mkc b").evaluate_all("els => els.map(e => getComputedStyle(e).backgroundColor)")) == {"rgba(0, 0, 0, 0)"}
    assert p.evaluate("[...document.querySelectorAll('#map .mkc')].every(e => e.classList.contains('zu') === !['offen', 'eingeschraenkt'].includes(e.dataset.s))")
    assert re.search(r"Loipen, davon \d+ offen", p.locator("#map .mkw:has(.mkc)").first.text_content())
    # Leaflet macht das aeussere Element zum Knopf; innen darf kein zweiter stecken
    assert p.locator("#map .mkw [role=button], #map .mkw [tabindex]").count() == 0


@pytest.mark.req("U21", ak=[1, 3])
def test_suche_findet_orte_ohne_loipe_und_sucht_online_nur_nach_klick(oeffne):
    anfragen = []

    def photon(page):
        def antwort(route):
            anfragen.append(route.request.url)
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps(
                {"features": [{"properties": {"name": "Gmunden", "postcode": "4810", "countrycode": "AT"}, "geometry": {"coordinates": [13.8, 47.92]}}]}))
        page.route("https://photon.komoot.io/**", antwort)

    p = oeffne("#/", vorher=photon)
    p.evaluate("LB.S.leere.push({name: 'Leertal', slug: 'leertal', lat: 47.7, lon: 11.75, loipen: []})")
    p.fill("#q", "leertal")
    assert "Leertal" in p.locator("#vorschlaege li").first.inner_text()
    p.fill("#q", "gmunden")
    p.wait_for_timeout(300)
    assert anfragen == []  # Tippen allein fragt nirgends an
    p.locator("#vorschlaege li", has_text="Ort „gmunden“ suchen").click()
    p.locator("#vorschlaege li", has_text="4810").click()
    p.wait_for_function("location.hash.indexOf('sort=entfernung') > 0")
    assert len(anfragen) == 1 and "Gmunden" in p.locator("#ort").inner_text()


@pytest.mark.req("U32", ak=1)
def test_startseite_wartet_nicht_auf_ferne_regionen(browser, basis):  # noqa: F811
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="de-DE", service_workers="block")
    p = ctx.new_page()
    p.add_init_script(ORT)
    zurueckgehalten = []
    p.route(re.compile(r"/daten/hochschwarzwald"), lambda r: zurueckgehalten.append(r))
    p.goto(f"{basis}/#/")
    p.wait_for_selector(".sky .scr svg")  # steht, obwohl eine ferne Region fehlt
    assert p.evaluate("LB.S.teil") is True
    assert int(p.locator("#k-offen b").inner_text()) == p.evaluate("LB.S.idx.kennzahlen.befahrbar")
    p.click(".tabs a[data-tab=loipen]")
    p.wait_for_selector("#view .lpt tbody tr, #view .lp, #view table tbody tr")  # die Liste wartet auch nicht
    assert p.evaluate("LB.S.teil") is True
    p.click(".tabs a[data-tab=statistik]")
    p.wait_for_function("document.getElementById('view').childNodes.length === 0")  # zaehlt ueber alles: wartet
    p.wait_for_timeout(200)
    assert zurueckgehalten
    for r in zurueckgehalten:
        r.continue_()
    p.wait_for_selector("#view h1")
    assert p.locator("#view h1").inner_text() == "Statistik"
    assert p.evaluate("LB.S.gebiete.some(g => g.region === 'hochschwarzwald')")
    ctx.close()


@pytest.mark.req("U34", ak=1)
def test_empfehlung_bevorzugt_lohnende_laenge_und_nennt_die_naehere_eingeschraenkte(oeffne):
    p = oeffne("#/")
    r = p.evaluate("""() => {
      const g = {name: 'G', lat: 47.885, lon: 11.699}, o = {lat: 47.885, lon: 11.699};
      const l = (id, status, dLat, km) => ({id, status, lat: 47.885 + dLat, lon: 11.699, laenge_km: km, gebiet: g});
      const e = LB.empfehlung(o, [l(1, 'offen', .1, 1), l(2, 'offen', .15, 9), l(3, 'eingeschraenkt', .02, 8)]);
      const fern = LB.empfehlung(o, [l(4, 'offen', 2, 9), l(5, 'eingeschraenkt', .1, 8)]);
      return [e.l.id, e.alt.id, fern.l.id, fern.alt.id];
    }""")
    assert r == [2, 3, 5, 4]


@pytest.mark.req("U6")
def test_loipenseite_stand_wetter_und_verlauf_mit_tagen(oeffne):
    p = oeffne("#/gebiet/bayrischzell")
    p.locator("#gloipen a[data-h^='#/loipe/']").first.click()
    p.wait_for_selector("#stand-zeile")
    assert re.match(r"(Stand|Geprüft) .+", p.locator("#stand-zeile").inner_text())
    karte, verlauf = p.locator("#minimap").bounding_box(), p.locator(".verlauf").bounding_box()
    assert verlauf["x"] > karte["x"] + karte["width"] - 1  # am Rechner nebeneinander
    assert abs(karte["height"] - verlauf["height"]) < 10  # und gleich hoch (Stefan 23.12.)
    kalender = """els => { const r = els.map(e => e.getBoundingClientRect());
      return [r.length, new Set(r.map(x => Math.round(x.left))).size, new Set(r.map(x => Math.round(x.top))).size]; }"""
    assert p.locator(".hist span").evaluate_all(kalender) == [21, 7, 3]  # drei Wochen, je Zeile sieben Tage
    # Leiste unter der Karte: Saison unter der Karte, Wetter unter dem Kalender, Felder gleich breit; danach die Anreise
    saison, wetter = p.locator(".leiste section").first.bounding_box(), p.locator("#wetter-kurz").bounding_box()
    assert min(saison["y"], wetter["y"]) > karte["y"] + karte["height"] - 1
    assert abs(saison["x"] - karte["x"]) < 2 and abs(wetter["x"] - verlauf["x"]) < 2
    for teil in ("#saison", "#wetter-kurz"):
        breiten = p.locator(f"{teil} .felder > div").evaluate_all("els => els.map(e => e.getBoundingClientRect().width)")
        assert breiten and max(breiten) - min(breiten) < 2, teil
    assert p.locator("#anreise").bounding_box()["y"] > max(saison["y"] + saison["height"], wetter["y"] + wetter["height"]) - 1
    assert re.match(r"(An \d+ von \d+ Tagen( mit Angabe)? befahrbar|Letzte 21 Tage: keine Angabe)$", p.locator(".verlauf h2").inner_text())
    p.set_viewport_size({"width": 390, "height": 844})
    assert p.locator(".hist span").evaluate_all(kalender) == [21, 7, 3]


@pytest.mark.req("U8")
def test_tastatur_sprunglink_sortieren_und_ortsdialog(oeffne):
    p = oeffne("#/loipen")
    p.evaluate("document.querySelector('.skip').focus()")
    p.keyboard.press("Enter")
    assert p.evaluate("document.activeElement.id") == "view" and "#/loipen" in p.url
    p.locator("th[data-s=name] button").focus()
    p.keyboard.press("Enter")
    p.wait_for_function("document.querySelector('th[data-s=name]').getAttribute('aria-sort') === 'ascending'")
    assert p.evaluate("document.activeElement.closest('th').dataset.s") == "name"
    p.click("#ort")
    p.keyboard.press("Escape")
    assert p.evaluate("document.activeElement.id") == "ort"
    b = p.evaluate("(t => [t.scrollWidth, t.clientWidth])(document.querySelector('.tabw'))")
    assert b[0] <= b[1]  # Tabelle passt bei 1440 px ohne waagerechtes Scrollen


@pytest.mark.req("U34", ak=2)
@pytest.mark.req("U54", ak=6)
def test_startseite_tippen_im_tal_zeigt_den_ort(oeffne):
    """Entwurf C (Stefan 23.12.): Tal ganz oben mit Datum und Ort, darunter die Angaben zum gewaehlten Ort."""
    p = oeffne("#/?demo=1")
    p.wait_for_selector("#ortpanel")
    p.wait_for_function("LB.S.teil === false")
    assert p.evaluate("document.querySelector('.heute > .sky, .demo + .sky') !== null")
    assert re.search(r"\d+\. \w+ · Bester Ort heute", p.locator(".sky .eyebrow").inner_text())
    assert p.locator(".sky .marke").inner_text() == "Bester Ort heute"
    bester = p.locator("#ortpanel").get_attribute("data-ort")
    assert p.locator(".sky a[aria-pressed=true]").evaluate_all("els => els.map(e => e.dataset.ort)") == [bester]
    assert p.locator("#ortpanel .fakten4 > div").count() >= 2
    # jeder Ort im Tal hat seinen Namen
    assert all(p.locator(".sky a[data-ort]").evaluate_all("els => els.map(e => e.querySelector('text').textContent.trim())"))
    anderer = p.locator(".sky a[aria-pressed=false]").first
    slug, hash_ = anderer.get_attribute("data-ort"), p.evaluate("location.hash")
    anderer.focus()
    p.keyboard.press("Space")
    p.wait_for_selector(f"#ortpanel[data-ort='{slug}']")
    assert p.locator(".sky .marke").count() == 0 and p.evaluate("location.hash") == hash_
    assert p.evaluate("document.activeElement.dataset.ort") == slug  # Fokus bleibt am Kopf
    p.locator(f".sky a[data-ort='{bester}'] .kopf").click()
    p.wait_for_selector(f"#ortpanel[data-ort='{bester}']")
    assert p.locator(".sky .marke").count() == 1


def _region_fehlt(*welche):
    """Diese Regionsdateien antworten mit 404 (welche = Stellen in der Liste der Regionen nach Entfernung vom Ort)."""
    def vorher(page):
        page.route(re.compile(r"/daten/(" + "|".join(welche) + r")(\.[0-9a-f]+)?\.json"), lambda r: r.fulfill(status=404, body=""))
    return vorher


@pytest.mark.parametrize("fehlt", ["tegernseer-tal", "tessin"])  # nahe Region (erster Schritt), ferne Region (zweiter Schritt)
def test_fehlende_regionsdatei_nimmt_die_anderen_nicht_mit(oeffne, basis, fehlt):  # noqa: F811
    slugs = [r["slug"] for r in json.loads((basis.ordner / "daten.json").read_text())["regionen"]]
    assert fehlt in slugs
    p = oeffne("#/loipen", vorher=_region_fehlt(fehlt))
    assert sorted(p.evaluate("Object.keys(LB.S.regionen)")) == sorted(s for s in slugs if s != fehlt)
    assert p.locator("#view tbody tr").count() > 0
    assert "ein Teil der Gebiete ließ sich nicht laden" in p.locator("#view").inner_text()


def test_ohne_jede_regionsdatei_erscheint_die_fehlermeldung(browser, basis):  # noqa: F811
    ctx = browser.new_context(locale="de-DE", service_workers="block")
    page = ctx.new_page()
    _region_fehlt("[^/]+")(page)
    page.goto(f"{basis}/#/")
    page.wait_for_selector("#view .leer")
    assert "konnten nicht geladen werden" in page.locator("#view").inner_text()
    ctx.close()


@pytest.mark.parametrize("pfad", ["#/loipen?text=100%", "#/gebiet/50%", "#/loipe/50%", "?suche=100%#/"])
def test_beschaedigter_link_laesst_die_seite_nicht_leer(oeffne, pfad):
    p = oeffne(pfad)
    assert p.locator("#ansicht-fehler").count() == 0
    assert "nicht geladen" not in p.locator("#view").inner_text()


def test_beispielwerte_nur_auf_der_testseite(oeffne, basis):  # noqa: F811
    daten = json.loads((basis.ordner / "daten.json").read_text())
    assert daten["testversion"] is True
    daten["testversion"] = False

    def oeffentlich(page):
        page.route(re.compile(r"/daten\.json"), lambda r: r.fulfill(json=daten))

    p = oeffne("#/loipen?demo=1", vorher=oeffentlich)
    r0 = p.evaluate("performance.getEntriesByType('navigation').length && performance.timeOrigin")
    p.wait_for_timeout(500)
    assert p.evaluate("performance.timeOrigin") == r0  # keine Neulade-Schleife
    assert p.evaluate("LB.S.demo") is False
    assert p.locator(".demo").count() == 0
    assert oeffne("#/loipen?demo=1").evaluate("LB.S.demo") is True


@pytest.mark.req("U6")
def test_gebuehr_details_kleben_nicht_am_wert(oeffne):
    p = oeffne("#/gebiet/bayrischzell")
    p.locator("#gloipen a[data-h^='#/loipe/']").first.click()
    p.wait_for_selector("#gebuehr")
    p.evaluate("""() => { const k = document.getElementById('gebuehr');
      k.innerHTML = '<small>Loipengebühr</small><b>unbekannt</b><button type="button" class="dt gtog">Details</button>'; }""")
    for breite in (1440, 390):
        p.set_viewport_size({"width": breite, "height": 844})
        waagrecht, senkrecht = p.evaluate("""() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('#gebuehr b'));
          const w = r.getBoundingClientRect(), d = document.querySelector('#gebuehr .gtog').getBoundingClientRect(); return [d.left - w.right, d.top - w.bottom]; }""")
        assert waagrecht >= 8 or senkrecht >= -1, breite  # daneben mit Abstand oder in eigener Zeile
