"""U50: geschlossen und unbekannt auf Karte und Talprofil unterscheidbar, Legende, Marker mit 44-px-Tippflaeche.

Nutzt die Seite aus tests/test_website_ui.py (Beispielseiten aller Quellen, Vorschau mit ?demo=1).
"""

import pytest

from tests.test_website_ui import basis, browser, seite  # noqa: F401  (Fixtures)

playwright = pytest.importorskip("playwright.sync_api")

MARKER = """sel => [...document.querySelectorAll(sel)].map(e => {
  const cs = getComputedStyle(e);
  return {s: e.dataset.s, bg: cs.backgroundColor, rand: cs.borderTopStyle, kreuz: !!e.querySelector('path[d^="M17 7 7 17"]')};
})"""


def _je_status(eintraege):
    return {e["s"]: e for e in eintraege}


@pytest.mark.req("U50", ak=1)
def test_u50_geschlossen_und_unbekannt_auf_der_karte_unterscheidbar(seite):
    seite.open("#/karte?demo=1&region=tegernseer-tal")
    seite.wait_for_selector("#map .mk, #map .mkc")
    seite.evaluate("window.__map.setZoom(17, {animate: false})")
    seite.wait_for_timeout(300)
    # alle Zustaende sicher im Bild: die Legende der Karte nutzt dieselben Marker
    je = _je_status(seite.evaluate(MARKER, ".mapw .legende .mk"))
    assert set(je) == {"offen", "eingeschraenkt", "geschlossen", "unbekannt"}
    assert je["geschlossen"]["bg"] != je["unbekannt"]["bg"]
    assert je["geschlossen"]["kreuz"] and not je["unbekannt"]["kreuz"]
    assert je["unbekannt"]["rand"] == "solid" and je["geschlossen"]["rand"] == "solid"
    r, g, b = [int(x) for x in je["geschlossen"]["bg"][4:-1].split(",")]
    assert r > g + 60 and r > b + 60  # Karte: geschlossen gedaempftes Rot (Stefan 22.12.)
    # echte Marker folgen derselben Darstellung
    for m in seite.evaluate(MARKER, "#map .leaflet-marker-icon .mk"):
        assert m["bg"] == je[m["s"]]["bg"] and m["rand"] == je[m["s"]]["rand"] and m["kreuz"] == (m["s"] == "geschlossen")


@pytest.mark.req("U50", ak=1)
def test_u50_talprofil_kopf_zeigt_zustand_mit_farbe_und_form(seite):
    # um Berchtesgaden melden die Beispielquellen Gebiete geschlossen und andere ohne Angabe
    seite.open("#/?ort=Berchtesgaden")
    seite.wait_for_selector(".sky svg circle.kopf", state="attached")
    koepfe = seite.evaluate("""() => [...document.querySelectorAll('.sky svg circle.kopf')].map(c => ({
      s: c.dataset.s, fill: c.getAttribute('fill'), strich: c.getAttribute('stroke-dasharray'),
      kreuz: !!c.parentNode.querySelector('path[d^="M17 7 7 17"]')}))""")
    assert "geschlossen" in {k["s"] for k in koepfe}
    farbe = {}
    for k in koepfe:
        farbe.setdefault(k["s"], set()).add(k["fill"])
        assert not k["kreuz"]  # im Talprofil keine Zeichen in den Koepfen (Stefan 29.11.)
        if k["s"] == "geschlossen":
            r, g, b = [int(k["fill"][i:i + 2], 16) for i in (1, 3, 5)]
            assert abs(r - g) < 30 and b >= r and max(r, g, b) < 140  # Schiefergrau, kein Rot (Stefan 21.12.)
        assert not k["strich"]  # unbekannt ist nirgends gestrichelt (Stefan 09.12.)
    assert all(len(f) == 1 for f in farbe.values())
    assert len({next(iter(f)) for f in farbe.values()}) == len(farbe)  # je Zustand eine eigene Farbe


@pytest.mark.req("U50", ak=1)
def test_u50_nadel_unbekannt_zaehlt_nie_gegen_geschlossen(seite):
    # Stefan 21.12.: eine unbekannte Loipe darf die Nadel nicht auf "unbekannt" ziehen
    seite.open("#/")
    seite.wait_for_function("typeof window.__LB_nadel === 'function'")
    f = lambda *s: seite.evaluate("l => window.__LB_nadel(l)", list(s))  # noqa: E731
    assert f("geschlossen", "unbekannt", "geschlossen") == "geschlossen"
    assert f("unbekannt", "geschlossen") == "geschlossen"
    assert f("unbekannt", "geschlossen", "offen") == "offen"  # irgendeine offen: gruen
    assert f("geschlossen", "eingeschraenkt", "unbekannt") == "eingeschraenkt"  # gelb bleibt
    assert f("unbekannt", "unbekannt") == "unbekannt"
    assert f() == "unbekannt"


@pytest.mark.req("U50", ak=2)
@pytest.mark.parametrize("ziel,ort", [("#/", ".sky .legende"), ("#/karte", ".mapw .legende")])
def test_u50_legende_an_karte_und_talprofil(seite, ziel, ort):
    seite.open(ziel)
    seite.wait_for_selector(ort)
    text = seite.locator(ort).inner_text()
    for wort in ("Offen", "Eingeschränkt", "Geschlossen", "Keine Angabe"):
        assert wort in text


@pytest.mark.req("U50", ak=3)
@pytest.mark.parametrize("breite", [1280, 360])
def test_u50_marker_haben_44_px_tippflaeche(browser, basis, breite):  # noqa: F811
    ctx = browser.new_context(viewport={"width": breite, "height": 800}, locale="de-DE")
    p = ctx.new_page()
    p.goto(f"{basis}/#/karte?demo=1&region=tegernseer-tal")
    p.wait_for_selector("#map .leaflet-marker-icon .mk, #map .leaflet-marker-icon .mkc")
    groessen = p.evaluate("""() => [...document.querySelectorAll('#map .leaflet-marker-icon.mkw')].map(e => {
      const r = e.getBoundingClientRect(); return [r.width, r.height]; })""")
    assert groessen and all(w >= 44 and h >= 44 for w, h in groessen), groessen
    # die Legende verdeckt am Handy weder Zoom-Knoepfe noch "Alles zeigen"
    leg, zoom, alles = (p.locator(s).bounding_box() for s in (".mapw .legende", ".leaflet-control-zoom", "button.alles"))
    for k in (zoom, alles):
        assert leg["x"] + leg["width"] <= k["x"] or k["x"] + k["width"] <= leg["x"] or leg["y"] >= k["y"] + k["height"] or leg["y"] + leg["height"] <= k["y"]
    ctx.close()


# ---- Issues #97, #98, #99: Hinweis schliessen, Legende als Zustandsfilter, Auswahl schliessen ----

KARTE = "#/karte?demo=1&region=tegernseer-tal"


def _seite_karte(browser, basis, breite=360):  # noqa: F811
    ctx = browser.new_context(viewport={"width": breite, "height": 800}, locale="de-DE")
    p = ctx.new_page()
    p.goto(f"{basis}/{KARTE}")
    p.wait_for_selector("#map .leaflet-marker-icon")
    return ctx, p


def _einzelmarker(p):
    """Zoomt in ein Buendel hinein, bis ein einzelner Marker da ist."""
    for _ in range(10):
        if p.locator("#map .leaflet-marker-icon .mk").count():
            break
        p.evaluate("document.querySelector('#map .leaflet-marker-icon .mkc').click()")
        p.wait_for_timeout(400)


def _marker_antippen(p):
    _einzelmarker(p)
    p.evaluate("document.querySelector('#map .leaflet-marker-icon .mk').click()")
    p.wait_for_selector("#sel .zu[data-zu=auswahl]")


def _groesse(p, sel):
    b = p.locator(sel).bounding_box()
    return b["width"], b["height"]


@pytest.mark.req("U50", ak=4)
@pytest.mark.parametrize("breite", [1280, 360])
def test_issue97_hinweis_ist_schliessbar_und_wird_gemerkt(browser, basis, breite):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, breite)
    assert p.locator(".kartefrage").is_visible() and p.locator("#sel").is_hidden()  # nie zwei Felder uebereinander (22.12.)
    p.locator(".kartefrage button").click()
    assert "Tippe auf einen Marker" in p.locator("#sel").inner_text()
    knopf = p.get_by_role("button", name="Hinweis schließen")
    w, h = _groesse(p, "#sel .zu")
    assert w >= 44 and h >= 44
    knopf.focus()  # per Tastatur erreichbar
    p.keyboard.press("Enter")
    assert p.locator("#sel").is_hidden()
    assert p.locator("#sel").evaluate("e => e.offsetHeight") == 0
    # Weg zu den Loipen ohne Standort bleibt, falls es welche gibt
    assert p.locator("#ohne-standort a").count() <= 1
    # gemerkt: neu laden, Hinweis bleibt zu
    p.reload()
    p.wait_for_selector("#map .leaflet-marker-icon")
    assert p.locator("#sel").is_hidden()
    ctx.close()


@pytest.mark.req("U50", ak=4)
def test_issue97_karte_nutzt_den_platz_ohne_hinweis(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 360)
    p.evaluate("localStorage.setItem('karte_hinweis_zu', 'true')")
    p.reload()
    p.wait_for_selector("#map .leaflet-marker-icon")
    assert p.locator("#sel").is_hidden() and p.locator("#sel").evaluate("e => e.innerHTML") == ""
    ctx.close()


@pytest.mark.req("U50", ak=5)
@pytest.mark.parametrize("breite", [1280, 360])
def test_issue98_legende_ist_schalter_mit_44_px(browser, basis, breite):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, breite)
    knoepfe = p.locator(".mapw .legende button.lgb[data-s]")
    assert knoepfe.count() == 4
    for i in range(4):
        b = knoepfe.nth(i)
        assert b.get_attribute("aria-pressed") == "true"
        bb = b.bounding_box()
        assert bb["width"] >= 44 and bb["height"] >= 44, bb
    # Talprofil: weiter reine Anzeige
    p.goto(f"{basis}/#/")
    p.wait_for_selector(".sky .legende")
    assert p.locator(".sky .legende button").count() == 0
    ctx.close()


@pytest.mark.req("U50", ak=5)
def test_issue98_filter_blendet_marker_und_strecken_aus_und_ein(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 1280)
    _einzelmarker(p)
    z = p.evaluate("document.querySelector('#map .leaflet-marker-icon .mk').dataset.s")
    p.locator(f".mapw .legende .lgb[data-s={z}]").click()
    p.wait_for_timeout(300)
    assert p.locator(f".mapw .legende .lgb[data-s={z}]").get_attribute("aria-pressed") == "false"
    assert p.locator(f"#map .leaflet-marker-icon .mk[data-s={z}]").count() == 0
    # ausgeschaltet: nicht nur Farbe, der Name ist durchgestrichen und das Zeichen leer
    assert p.locator(f".legende .lgb[data-s={z}] .lbl").evaluate("e => getComputedStyle(e).textDecorationLine") == "line-through"
    assert p.locator(f".legende .lgb[data-s={z}] .mk").evaluate("e => getComputedStyle(e).backgroundColor") == "rgba(0, 0, 0, 0)"
    p.locator(f".mapw .legende .lgb[data-s={z}]").click()
    p.wait_for_timeout(300)
    assert p.locator(f"#map .leaflet-marker-icon .mk[data-s={z}]").count() >= 1
    ctx.close()


@pytest.mark.req("U50", ak=5)
def test_issue98_strecken_folgen_dem_filter(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 1280)
    p.wait_for_timeout(1500)
    strecken = lambda: p.locator("#map path.leaflet-interactive").count()  # noqa: E731
    n = strecken()
    if n == 0:
        ctx.close()
        pytest.skip("Beispieldaten haben hier keine Strecken")
    for s in ("offen", "eingeschraenkt", "geschlossen", "unbekannt"):
        p.locator(f".mapw .legende .lgb[data-s={s}]").click()
    assert strecken() == 0
    p.get_by_role("button", name="Alle einblenden").click()
    assert strecken() == n
    ctx.close()


@pytest.mark.req("U50", ak=5)
def test_issue98_buendel_zaehlen_nur_sichtbare_und_alle_aus_zeigt_hinweis(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 1280)
    p.wait_for_timeout(500)
    zaehl = lambda: p.evaluate("[...document.querySelectorAll('#map .leaflet-marker-icon .mkc, #map .leaflet-marker-icon .mk')].reduce((n, e) => n + (e.classList.contains('mkc') ? +e.textContent : 1), 0)")  # noqa: E731
    alle = zaehl()
    p.locator(".mapw .legende .lgb[data-s=offen]").click()
    p.wait_for_timeout(300)
    assert zaehl() < alle
    for s in ("eingeschraenkt", "geschlossen", "unbekannt"):
        p.locator(f".mapw .legende .lgb[data-s={s}]").click()
    p.wait_for_timeout(300)
    assert p.locator("#sel").is_visible() and "Alle Zustände ausgeblendet" in p.locator("#sel").inner_text()
    assert zaehl() == 0
    # Weg zurueck
    p.get_by_role("button", name="Alle einblenden").click()
    p.wait_for_timeout(300)
    assert zaehl() == alle
    assert p.locator(".mapw .legende .lgb[data-s][aria-pressed=true]").count() == 4
    ctx.close()


@pytest.mark.req("U50", ak=5)
def test_issue98_filter_bleibt_beim_ansichtswechsel_erhalten(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 1280)
    p.locator(".mapw .legende .lgb[data-s=unbekannt]").click()
    p.evaluate("location.hash = '#/loipen?demo=1'")
    p.wait_for_selector(".lp")
    p.evaluate(f"location.hash = '{KARTE}'")
    p.wait_for_selector("#map .leaflet-marker-icon")
    assert p.locator(".mapw .legende .lgb[data-s=unbekannt]").get_attribute("aria-pressed") == "false"
    ctx.close()


@pytest.mark.req("U50", ak=5)
def test_issue98_ausgeblendeter_zustand_schliesst_die_auswahl(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 1280)
    _marker_antippen(p)
    z = p.evaluate("document.querySelector('#sel .st').className.split(' ')[1]")
    p.locator(f".mapw .legende .lgb[data-s={z}]").click()
    p.wait_for_timeout(300)
    assert p.locator("#sel .zu[data-zu=auswahl]").count() == 0
    ctx.close()


@pytest.mark.req("U50", ak=6)
@pytest.mark.parametrize("breite", [1280, 360])
def test_issue99_auswahl_schliessen_per_knopf_escape_und_freier_karte(browser, basis, breite):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, breite)
    p.evaluate("localStorage.setItem('karte_hinweis_zu', 'true')")
    p.reload()
    p.wait_for_selector("#map .leaflet-marker-icon")
    _marker_antippen(p)
    w, h = _groesse(p, "#sel .zu")
    assert w >= 44 and h >= 44
    assert p.locator("#sel .zu").get_attribute("aria-label") == "Auswahl schließen"
    # Knopf
    p.locator("#sel .zu").click()
    assert p.locator("#sel").is_hidden()  # Hinweis kommt nicht zurueck, er war zu
    # Escape
    _marker_antippen(p)
    p.keyboard.press("Escape")
    assert p.locator("#sel").is_hidden()
    # freie Karte (links oben ohne Marker, unter der Legende ist Platz am unteren Rand)
    _marker_antippen(p)
    p.wait_for_timeout(800)  # Zoom-Animation des Markerklicks beenden (CI langsamer)
    karte = p.locator("#map").bounding_box()
    frei = p.evaluate("""() => {
      const r = document.getElementById('map').getBoundingClientRect();
      for (let fy = .3; fy < .9; fy += .05) for (let fx = .95; fx > .04; fx -= .05) {  // von rechts: links liegt die Kartenfrage, deren Breite sich beim Laden der Schrift aendert
        const x = r.left + r.width * fx, y = r.top + r.height * fy;
        const e = document.elementFromPoint(x, y);
        if (e && (e.classList.contains('leaflet-tile') || e.classList.contains('leaflet-container') || e.classList.contains('leaflet-zoom-animated'))) return [x, y];
      }
      return null; }""")
    assert frei, "keine freie Stelle auf der Karte"
    p.mouse.click(*frei)
    p.wait_for_timeout(300)
    diag = p.evaluate("""([x, y]) => { const e = document.elementFromPoint(x, y); return {frei: [x, y], ziel: e && (e.className || e.tagName), sel: document.getElementById('sel').outerHTML.slice(0, 200),
      frage: (document.querySelector('.kartefrage') || {getBoundingClientRect: () => null}).getBoundingClientRect(), karte: document.getElementById('map').getBoundingClientRect().toJSON()}; }""", frei)
    assert p.locator("#sel").is_hidden(), diag
    ctx.close()


@pytest.mark.req("U50", ak=6)
def test_issue99_fokus_geht_beim_schliessen_zurueck(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 1280)
    p.evaluate("localStorage.setItem('karte_hinweis_zu', 'true')")
    p.reload()
    p.wait_for_selector("#map .leaflet-marker-icon")
    _marker_antippen(p)
    p.keyboard.press("Escape")
    aktiv = p.evaluate("(document.activeElement.classList.contains('mkw') || document.activeElement.classList.contains('leaflet-container'))")
    assert aktiv
    ctx.close()


@pytest.mark.req("U50", ak=6)
def test_issue99_auswahl_verdeckt_am_handy_die_tableiste_nicht(browser, basis):  # noqa: F811
    ctx, p = _seite_karte(browser, basis, 360)
    _marker_antippen(p)
    p.wait_for_timeout(400)
    sel = p.locator("#sel").bounding_box()
    tabs = p.locator(".tabs").bounding_box()
    assert sel["y"] + sel["height"] <= tabs["y"] + 1, (sel, tabs)
    ctx.close()


@pytest.mark.req("U50", ak=1)
def test_unbekannt_ist_nirgends_gestrichelt_marker_buendel_und_linien(seite):
    seite.open("#/karte?demo=1&region=tegernseer-tal")
    seite.wait_for_selector("#map .mk, #map .mkc")
    rand = seite.evaluate("""() => [...document.querySelectorAll('.mk[data-s=unbekannt], .mkc[data-s=unbekannt]')]
      .map(e => getComputedStyle(e).borderTopStyle)""")
    assert rand and set(rand) == {"solid"}
    # Strecken: kein dashArray mehr in der Karte
    js = open("loipen/generator/static/app.js", encoding="utf-8").read()
    assert "dashArray" not in js and "STRICH" not in js
