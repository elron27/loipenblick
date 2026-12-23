"""U51: Darstellungsfehler aus der Seitenpruefung vom 11.12.2026 (Playwright, Chromium)."""

import re

import pytest

from loipen.adapters.normalisierung import bereinige_text
from tests.test_website_ui import aktion, basis, browser, seite  # noqa: F401  (Fixtures)

pytest.importorskip("playwright.sync_api")


@pytest.mark.req("U51", ak=1)
def test_u51_liste_ist_standardmaessig_nach_entfernung_sortiert(seite):
    seite.open("#/loipen")
    seite.wait_for_selector(".lp")
    assert seite.locator("#f-sort").input_value() == "entfernung"
    assert seite.locator(".rg").count() == 0  # nicht nach Region gruppiert
    km = [int(m.group(1)) for t in seite.locator(".lp .d").all_inner_texts() if (m := re.match(r"(\d+) km entfernt", t))]
    assert len(km) > 5 and km == sorted(km)
    aktion(seite, lambda: seite.select_option("#f-sort", "region"))
    assert seite.locator(".rg").count() > 0  # Land und Region bleibt wählbar


@pytest.mark.req("U51", ak=2)
def test_u51_suchvorschlaege_am_handy_breit(browser, basis):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="de-DE")
    p = ctx.new_page()
    p.goto(f"{basis}/#/")
    p.wait_for_selector("#view > *")
    p.fill(".suche input", "ber")
    p.wait_for_selector(".suche ul li")
    box = p.locator(".suche ul").bounding_box()
    assert box["width"] >= 390 - 40 and box["x"] >= 0 and box["x"] + box["width"] <= 390
    assert box["y"] >= p.locator(".suche input").bounding_box()["y"] + 40  # verdeckt das Feld nicht
    p.evaluate("location.hash = '#/karte'")
    p.wait_for_function("document.getElementById('vorschlaege').hidden")  # bleibt beim Wechsel nicht offen
    ctx.close()


@pytest.mark.req("B23", ak=2)
@pytest.mark.parametrize("breite,hoehe,kopf", [(390, 844, 0), (390, 844, 80), (360, 640, 0), (1280, 900, 0)])
def test_b23_kartenhinweis_verdeckt_weder_legende_noch_quelle(browser, basis, breite, hoehe, kopf):
    ctx = browser.new_context(viewport={"width": breite, "height": hoehe}, locale="de-DE")
    p = ctx.new_page()
    if kopf:  # hoeherer Kopf wie mit breiter Systemschrift oder Testhinweis: die Tab-Leiste darf die Karte nicht verdecken
        p.add_init_script("document.addEventListener('DOMContentLoaded', () => document.body.insertAdjacentHTML('afterbegin', "
                          f"'<p style=\"margin:0;height:{kopf}px\">Hinweis</p>'))")
    p.goto(f"{basis}/#/karte")
    p.wait_for_function("() => window.LB && LB.S.idx && !LB.S.teil")  # weiter entfernte Regionen sind nachgeladen
    p.wait_for_selector("#sel:not([hidden])")
    s = p.locator("#sel").bounding_box()
    lg = p.locator(".mapw .legende").bounding_box()
    assert s["y"] >= lg["y"] + lg["height"], (s, lg)
    if breite >= 980:  # am Rechner darf die Karte unter den Bildschirmrand reichen, dort verdeckt keine Leiste etwas
        p.locator(".leaflet-control-attribution").scroll_into_view_if_needed()
    # B23: die Quellenangabe der Karte ist ganz zu sehen (Hinweis, Tab-Leiste und Bildschirmrand verdecken nichts)
    frei = p.evaluate("""() => { const r = document.querySelector('.leaflet-control-attribution').getBoundingClientRect();
      return [[r.left + 3, r.top + 3], [r.left + r.width / 2, r.top + r.height / 2], [r.right - 3, r.bottom - 3]]
        .map(([x, y]) => { const e = document.elementFromPoint(x, y); return !!(e && e.closest('.leaflet-control-attribution')); }); }""")
    # die rechte untere Ecke darf der runde Kartenrand anschneiden
    assert frei[0] and frei[1], frei
    ctx.close()


@pytest.mark.req("U51", ak=4)
def test_u51_entitaeten_werden_bereinigt():
    assert bereinige_text("Fiesch - Fieschertal (Klassisch &amp;amp;amp; Skating)") == "Fiesch - Fieschertal (Klassisch & Skating)"
    assert bereinige_text("Nordic Segnas, 5 km skating &amp; klassisch") == "Nordic Segnas, 5 km skating & klassisch"
    assert bereinige_text("Rottach-Egern") == "Rottach-Egern"
    assert bereinige_text("  A &lt;B&gt; ") == "A <B>"


@pytest.mark.req("U51", ak=4)
def test_u51_keine_entitaeten_in_namen_der_seite(seite):
    seite.open("#/loipen")
    seite.wait_for_selector(".lp")
    namen = seite.evaluate("LB.S.loipen.map(l => l.name)")
    assert namen and not [n for n in namen if re.search(r"&(amp|lt|gt|quot|#\d+);", n)]


@pytest.mark.req("U51", ak=5)
def test_u51_statistik_rangliste_ohne_sonderloipen(seite):
    seite.open("#/statistik?demo=1")
    seite.wait_for_selector("#s-loipen")
    erste = int(seite.locator("#s-loipen tbody th a").first.get_attribute("href").rsplit("/", 1)[1])
    seite.evaluate("id => { LB.S.loipen.filter(l => l.id === id)[0].sonder = {art: 'gruppen', kurz: 'Nur für Gruppen', text: 'x'}; }", erste)
    seite.evaluate("location.hash = '#/statistik?demo=1&neu=1'")
    seite.wait_for_selector("#s-loipen")
    # nach Id pruefen: derselbe Name kann in zwei Gebieten vorkommen (z. B. "Herzloipe Isel")
    assert seite.locator(f'#s-loipen tbody th a[href$="/{erste}"]').count() == 0


@pytest.mark.req("U51", ak=6)
def test_u51_quellenzaehler_zaehlt_nur_quellen_in_ordnung(seite):
    seite.open("#/")
    seite.wait_for_selector("#zahlen a")
    ok = seite.evaluate("LB.S.idx.quellen.filter(q => q.status === 'ok').length")
    gesamt = seite.evaluate("LB.S.idx.quellen.length")
    text = seite.locator("#zahlen").inner_text()
    assert f"{ok} von {gesamt}" in text and "Quellen in Ordnung" in text


@pytest.mark.req("U51", ak=7)
def test_u51_gebiete_ohne_loipen_werden_ausgeblendet(seite):
    seite.open("#/")
    seite.wait_for_selector(".sky svg")
    r = seite.evaluate("""() => {
      const g = LB.S.gebiete[0];
      LB.mache([g, {slug: 'leer', name: 'Leergebiet', region: g.region, lat: g.lat, lon: g.lon, loipen: []}]);
      return LB.S.gebiete.map(x => x.slug);
    }""")
    assert "leer" not in r and len(r) == 1


@pytest.mark.req("U51", ak=8)
def test_u51_kleine_funde(seite):
    seite.open("#/")
    assert seite.title() == "Loipenblick: Welche Loipen sind heute offen?"
    assert seite.locator("#demo-knopf").is_hidden()  # kein Beispielknopf mehr in der Fußzeile
    assert seite.locator(".suche input").get_attribute("placeholder") == "Suchen"
    lid = seite.evaluate("LB.S.loipen[0].id")
    seite.open(f"#/loipe/{lid}")
    seite.wait_for_selector("h1")
    assert seite.evaluate("document.title") == seite.evaluate("LB.S.loipen[0].name") + " – Loipenblick"
    seite.open("#/loipen")
    assert seite.title() == "Loipen – Loipenblick"
    # Belegdatum deutsch
    seite.evaluate("""() => { const l = LB.S.loipen[0]; l.keine_angabe = {technik: {url: 'x', geprueft_am: '2026-12-10'}}; }""")
    seite.evaluate("location.hash = '#/loipe/' + LB.S.loipen[0].id + '?x=1'")
    seite.wait_for_function("document.title.endsWith('Loipenblick')")
    assert "2026-12-10" not in seite.locator("#view").inner_text()
