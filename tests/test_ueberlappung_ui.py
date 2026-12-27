"""Nichts liegt uebereinander (U60, 24.12.2026): sucht auf allen Ansichten nach ueberdecktem, abgeschnittenem oder
herausragendem Text.

Anlass: Auf Stefans Handy lag das Zustandsschild ueber dem Namen "Suttenrunde". Eine feste Pruefung je Stelle findet nur,
was schon einmal kaputt war. Darum misst tests/ueberlappung.js die gemalten Zeilen und Kaesten jeder Ansicht, und die
Beispieldaten bekommen hier absichtlich lange Namen und lange Schilder. Neue Ansichten bitte in ANSICHTEN eintragen.
"""

import json
import re
import shutil
from pathlib import Path

import pytest

from tests.test_meldungen_uebersicht import anmelden as betreiber_anmelden, fuelle
from tests.test_meldungen_php import PASSWORT, webspace_starten
from tests.test_mithilfe import PASSWORT as MITHILFE_PASSWORT, webspace as mithilfe_webspace
from tests.test_website_ui import JETZT, _server, basis, browser  # noqa: F401  (Fixtures)

SUCHE = (Path(__file__).parent / "ueberlappung.js").read_text(encoding="utf-8")
STATIC = Path(__file__).resolve().parent.parent / "loipen" / "generator" / "static"
ohne_php = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")

ORT = "location.origin !== 'null' && localStorage.setItem('ort', JSON.stringify({name: 'Rottach-Egern', lat: 47.69, lon: 11.77, art: 'ort'}))"
FILTER = "() => { const b = document.getElementById('f-mehr'); if (b && b.offsetWidth && b.getAttribute('aria-expanded') !== 'true') b.click(); document.querySelectorAll('.erweitert').forEach(d => { d.open = true; }); }"
AUF = "() => document.querySelectorAll('details').forEach(d => { d.open = true; })"
NAMEN = ["Suttenrunde", "Nr. 8 Panorama Hemmersuppenalm klassisch", "Fernskiwanderweg Hinterzarten/Schluchsee - Teilstück ab Äulemer Kreuz",
         "Falkenandresenhöhe", "A1", "Langlauflehrparcours Schwarzenbachtalsperre (4,2 km Skating u. klassisch)"]
ZUSTAND = ["eingeschraenkt", "offen", "offen", "geschlossen", "unbekannt"]
# (Adresse, was vor dem Messen passiert); {loipe} und {gebiet} setzt der Test ein
ANSICHTEN = [("#/", None), ("#/", "() => document.getElementById('ort').click()"), ("#/loipen", None), ("#/loipen", AUF), ("#/loipen?r=50", FILTER), ("#/karte", FILTER),
             ("#/loipen?v=tabelle", None), ("#/loipen?v=gebiete", None), ("#/loipen?v=heute", None), ("#/karte", None),
             ("#/statistik", None), ("#/abdeckung", None), ("#/meine", None), ("#/gebiet/{gebiet}", AUF), ("#/loipe/{loipe}", AUF)]


def _erschwert(ordner: Path) -> dict[str, bytes]:
    """Beispieldaten mit langen Namen, allen Zustaenden und langen Zeitangaben im Schild (heute und gestern mit Uhrzeit, alt, ohne)."""
    neu, stand = {}, ["2026-11-09T07:42:00+01:00", "2026-11-08T12:11:00+01:00", None, "2026-10-28T07:00:00+01:00"]
    for datei in sorted((ordner / "daten").glob("*.json")):
        d = json.loads(datei.read_text(encoding="utf-8"))
        nr = 0
        for g in d["gebiete"]:
            for l in g.get("loipen", []):
                l.update(name=NAMEN[nr % 6], status=ZUSTAND[nr % 5], quelle_stand=stand[nr % 4], ohne_datum=False, sonder=False, unplausibel=False)
                l.pop("ohne_meldung", None)
                l.pop("ohne_zustand", None)
                nr += 1
        neu[f"daten/{datei.name}"] = json.dumps(d).encode()
    return neu


@pytest.fixture(scope="module")
def seite(basis):  # noqa: F811
    server = _server(basis.ordner, _erschwert(basis.ordner))
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def _oeffne(browser, breite, gross=False, dunkel=False):  # noqa: F811
    handy = breite < 900
    ctx = browser.new_context(viewport={"width": breite, "height": 850}, is_mobile=handy, has_touch=handy, locale="de-DE",
                              timezone_id="Europe/Berlin", service_workers="block", color_scheme="dark" if dunkel else "light")
    page = ctx.new_page()
    page.clock.set_fixed_time(JETZT)
    page.add_init_script(ORT)
    if gross:  # wie "Schriftgroesse 130 %" in Chrome auf dem Handy
        page.add_init_script("""document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style');
          s.textContent = 'html{-webkit-text-size-adjust:130%!important;text-size-adjust:130%!important}'; document.head.append(s); })""")
    return ctx, page


def _fertig(page):
    page.wait_for_selector("#view > *")
    page.wait_for_function("LB.S.teil === false")
    page.wait_for_timeout(150)


def funde(page) -> list[str]:
    return page.evaluate(SUCHE)


@pytest.mark.req("U60", ak=[1, 2])
@pytest.mark.parametrize("breite,gross", [(320, False), (360, False), (360, True), (412, False), (412, True), (768, False),
                                          (980, False), (1100, False), (1280, False), (1920, False)])
def test_auf_keiner_ansicht_liegt_etwas_uebereinander(browser, seite, breite, gross):  # noqa: F811
    ctx, page = _oeffne(browser, breite, gross)
    page.goto(f"{seite}/#/loipen")
    _fertig(page)
    ziel = page.evaluate("""() => { const l = LB.S.loipen.filter(l => l.status === 'eingeschraenkt' && l.parken && l.parken.length)[0] || LB.S.loipen[0];
      return {loipe: String(l.id), gebiet: l.gebiet.slug}; }""")
    alle = []
    for adresse, davor in ANSICHTEN:
        page.goto("about:blank")
        page.goto(f"{seite}/{adresse.format(**ziel)}")
        _fertig(page)
        if davor:
            page.evaluate(davor)
            page.wait_for_timeout(100)
        alle += [f"{adresse}: {f}" for f in funde(page)]
    ctx.close()
    assert alle == []


@pytest.mark.req("U60", ak=1)
def test_startseite_zeigt_dabei_wirklich_schilder(browser, seite):  # noqa: F811
    """Ohne Schilder auf der Startseite wuerde der Test oben nichts pruefen."""
    ctx, page = _oeffne(browser, 390)
    page.goto(f"{seite}/#/")
    _fertig(page)
    schilder = page.eval_on_selector_all(".ortl .schild", "els => els.map(e => e.innerText.replace(/\\s+/g, ' '))")
    ctx.close()
    assert schilder and any(re.search(r"\d Uhr", s) for s in schilder), schilder


@pytest.mark.req("U60", ak=3)
@pytest.mark.parametrize("breite", [320, 390, 1000, 1280])
def test_statische_seiten_ohne_ueberlappung(browser, basis, breite):  # noqa: F811
    ordner = basis.ordner
    gebiete = sorted(p.parent for p in ordner.glob("*/index.html") if any(p.parent.glob("*/index.html")) and p.parent.name not in ("themen", "region"))
    # das Gebiet mit den meisten Loipen, davon die Loipe mit dem laengsten Namen
    gebiet = max(gebiete, key=lambda g: len(list(g.glob("*/index.html"))))
    loipe = max(gebiet.glob("*/index.html"), key=lambda p: len(p.parent.name)).parent
    pfade = [f"{gebiet.name}/", f"{gebiet.name}/{loipe.name}/", "gebiete/", "entdecken/", "ohne-status/", *(f"entstehung/#{v}" for v in ("film", "etappen", "tagebuch", "kurve")),
             "hinweise.html", "impressum.html", "datenschutz.html"]
    pfade += [f"themen/{p.parent.name}/" for p in sorted(ordner.glob("themen/*/index.html"))]
    ctx, page = _oeffne(browser, breite)
    # Die Seiten haben eine feste Basisadresse; CSS und Skripte sollen trotzdem vom Testserver kommen
    alle = []
    for pfad in pfade:
        if not (ordner / pfad.split("#")[0]).exists():
            continue
        page.goto(f"{basis}/{pfad}")
        assert page.evaluate("getComputedStyle(document.body).display") == "flex", f"{pfad}: app.css fehlt"
        page.wait_for_timeout(500)  # Einblendung der Flaechen
        alle += [f"{pfad}: {f}" for f in funde(page)]
    ctx.close()
    assert alle == []


@pytest.mark.req("U60", ak=1)
@pytest.mark.parametrize("breite", [390, 1440])
def test_kopf_der_gebietskarten_hat_keinen_eigenen_rahmen(browser, seite, breite):  # noqa: F811
    """27.12.2026: Die Karte der Gebietsseiten hiess wie der Kartenkopf der Startseite (.gk) und vererbte ihm Rahmen und Abstand."""
    ctx, page = _oeffne(browser, breite)
    page.goto(f"{seite}/#/")
    _fertig(page)
    stile = page.eval_on_selector_all(".gc .gk", "els => els.map(e => { const s = getComputedStyle(e); return [s.borderTopWidth, s.marginTop, s.backgroundColor].join(' '); })")
    ctx.close()
    assert stile and set(stile) == {"0px 0px rgba(0, 0, 0, 0)"}


@ohne_php
@pytest.mark.req("U60", ak=3)
def test_betreiberbereich_ohne_ueberlappung(browser, tmp_path):  # noqa: F811
    with webspace_starten(tmp_path, passwort=PASSWORT, stunden=168) as ws:
        fuelle(ws)
        for breite in (320, 390, 1280):
            ctx = browser.new_context(viewport={"width": breite, "height": 850}, is_mobile=breite < 900, has_touch=breite < 900, bypass_csp=True)
            page = ctx.new_page()
            betreiber_anmelden(page, ws)
            for bereich in ("meldungen", "besucher", "push"):
                page.evaluate("b => { location.hash = '#' + b; }", bereich)
                page.wait_for_timeout(500)
                # die zweite Karte im Stapel schaut absichtlich hinter der ersten hervor
                page.evaluate("() => document.querySelectorAll('.karte.hinten').forEach(e => { e.style.display = 'none'; })")
                assert funde(page) == [], (breite, bereich)
            ctx.close()


@ohne_php
@pytest.mark.req("U60", ak=3)
def test_mitmachseite_ohne_ueberlappung(browser, tmp_path):  # noqa: F811
    with mithilfe_webspace(tmp_path) as (ordner, http):
        shutil.copy(STATIC / "app.css", ordner.parent / "app.css")
        for breite in (320, 390, 1280):
            ctx = browser.new_context(viewport={"width": breite, "height": 850}, is_mobile=breite < 900, has_touch=breite < 900, bypass_csp=True)
            page = ctx.new_page()
            page.goto(f"{http.base_url}/mithilfe/index.php".replace("//mithilfe", "/mithilfe"))
            page.fill("input[type=password]", MITHILFE_PASSWORT)
            page.keyboard.press("Enter")
            page.wait_for_selector(".mh-kopf")
            page.locator(".mh-kopf").first.click()
            page.evaluate(AUF)
            page.wait_for_timeout(500)
            assert funde(page) == [], breite
            ctx.close()


@pytest.mark.req("U60", ak=4)
def test_die_suche_findet_den_fehler_von_stefans_handy(browser, seite):  # noqa: F811
    """Gegenprobe: mit der alten Anordnung (Name und Schild im Raster nebeneinander) schlaegt die Suche an, sonst waere sie blind."""
    ctx, page = _oeffne(browser, 390)
    page.goto(f"{seite}/#/")
    _fertig(page)
    assert funde(page) == []
    page.add_style_tag(content=".ortl a{display:grid!important;grid-template-columns:minmax(0,1fr) auto!important}.ortl small{grid-column:1/-1}.ortl .n{overflow-wrap:normal!important}")
    assert any("Kasten ueber Text" in f and "schild" in f for f in funde(page))
    # und jede andere Fehlerart einmal
    page.set_content("""<body style="margin:0;font:16px sans-serif"><div style="height:20px">Erste Zeile</div><p id="a" style="margin:-20px 0 40px">Zweite Zeile</p>
      <div id="b" style="width:60px;overflow:hidden;white-space:nowrap">Abgeschnittener Satz</div>
      <div id="c" style="width:60px;border:1px solid red;white-space:nowrap">Herausragender Satz</div>
      <div id="d" style="width:50px;overflow-wrap:anywhere">Zerrissenes</div>
      <button style="margin-left:0">Knopf</button><button style="margin-left:-30px">Anderer</button>
      <div id="f" style="margin:40px 20px;border:1px solid red;border-radius:20px">Klebt am Rahmen</div>
      <div id="e" style="position:absolute;left:380px;white-space:nowrap">Zu weit rechts</div>""")
    arten = {f.split(":")[0] for f in funde(page)}
    ctx.close()
    assert {"Text ueber Text", "abgeschnitten", "ragt heraus", "mitten im Wort umbrochen", "Kasten ueber Kasten", "ausserhalb des Bildschirms", "klebt am Rand"} <= arten
