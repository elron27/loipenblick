"""Kopfzeile am Handy (21.12.): Herz immer in Zeile 2 neben der Suche, Standortname einzeilig ohne Auslassungspunkte."""

import json
import os

import pytest

from tests.test_website_ui import basis, browser  # noqa: F401  (Fixtures)

ORTE = [("gps", "bei Rosenheim"), ("gps", "bei Garmisch-Partenkirchen"), ("ort", "Bad Tölz"), ("ort", "Garmisch-Partenkirchen"), ("ort", "Bischofswiesen-Strub am Königssee"), ("ort", "Oberammergau Ettal Unterammergau Saulgrub")]


def _lade(browser, basis, breite, name, farbe="light", art="gps"):
    ctx = browser.new_context(viewport={"width": breite, "height": 800}, is_mobile=True, has_touch=True, color_scheme=farbe)
    p = ctx.new_page()
    ort = {"name": ("Mein Standort · " + name) if art == "gps" else name, "lat": 47.7, "lon": 12.1, "art": art}
    p.add_init_script("localStorage.setItem('ort', %s)" % json.dumps(json.dumps(ort)))
    p.goto(basis + "/index.html#/?demo=1")
    p.wait_for_selector(".sky svg circle.kopf", state="attached")
    p.evaluate("document.getElementById('spenden-kopf').hidden = false")
    return ctx, p


@pytest.mark.parametrize("breite", [360, 390, 430])
def test_herz_bleibt_in_zeile_zwei_und_standort_ohne_punkte(browser, basis, breite):
    ys = set()
    for art, name in ORTE:
        ctx, p = _lade(browser, basis, breite, name, art=art)
        r = p.evaluate("""() => { const b = e => document.querySelector(e).getBoundingClientRect(); const o = document.querySelector('#ort');
          return {herzY: b('#spenden-kopf').top, herzX: b('#spenden-kopf').left, sucheY: b('#q').top, ortY: b('#ort').top, logoY: b('.logo').top,
                  ortR: b('#ort').right, ortH: b('#ort').height, ortSchrift: parseFloat(getComputedStyle(o).fontSize), seite: document.documentElement.scrollWidth, fenster: innerWidth,
                  ueberlauf: o.scrollWidth > o.clientWidth + 1, ellipsis: getComputedStyle(o).textOverflow}; }""")
        if os.environ.get("KOPF_BILDER"):
            p.screenshot(path="%s/%d-%s-%s.png" % (os.environ["KOPF_BILDER"], breite, art, name.split()[-1]), clip={"x": 0, "y": 0, "width": breite, "height": 190})
        text = p.locator('#ort').inner_text().replace('▾', '').strip()
        ctx.close()
        if art == "gps":
            assert text == "Standort"
        assert "…" not in text and "..." not in text
        ys.add((round(r["herzY"]), round(r["herzX"])))
        assert abs(r["herzY"] - r["sucheY"]) < 2 and r["herzY"] > r["ortY"] + 20
        assert r["ortH"] <= 46 and r["ortSchrift"] >= 10  # einzeilig
        assert r["seite"] == r["fenster"] and r["ortR"] <= breite and not r["ueberlauf"] and r["ellipsis"] != "ellipsis"
    assert len(ys) == 1  # Herz sitzt bei jedem Ortsnamen an derselben Stelle
