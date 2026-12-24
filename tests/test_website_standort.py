"""Oberflaeche nach Stefans NAS-Test vom 13.11.2026 im echten Browser: U33, U34, U35, U36, P21 AK 3.

Nutzt die Seite aus tests/test_website_ui.py (Beispielseiten aller Quellen). Die Online-Ortssuche
(photon.komoot.io) wird im Browser abgefangen und mit einer festen Antwort bedient; kein Test geht ins Netz.
"""

import json
import re

import pytest

from tests.test_website_ui import aktion, basis, browser, seite  # noqa: F401  (Fixtures)

playwright = pytest.importorskip("playwright.sync_api")

PHOTON = {"features": [{"geometry": {"coordinates": [11.6994, 47.8853]}, "properties": {
    "name": "Holzkirchen", "postcode": "83607", "county": "Landkreis Miesbach", "countrycode": "DE"}}]}


def neue_seite(browser, basis, **ctx_args):  # noqa: F811
    ctx = browser.new_context(locale="de-DE", **ctx_args)
    page = ctx.new_page()
    fehler = []
    page.on("pageerror", lambda e: fehler.append(str(e)))
    page.on("dialog", lambda d: fehler.append("Browser-Dialog: " + d.message))
    page.fehler = fehler
    page.basis = basis
    return ctx, page


def ortname(page) -> str:
    return page.locator("#ort").inner_text().replace("▾", "").strip()


@pytest.mark.req("U34", ak=1)
def test_u34_befahrbar_fuehrt_zur_liste_der_offenen(seite):
    seite.open("#/?demo=1")
    zahl = int(seite.locator("#k-offen b").inner_text())
    assert zahl > 0
    aktion(seite, lambda: seite.locator("#k-offen").click())
    assert "#/loipen?" in seite.url and "offen=1" in seite.url and "sort=entfernung" in seite.url
    assert seite.locator('.tog[data-k="offen"][aria-pressed="true"]').count() == 1
    stati = set(seite.locator(".lp .st").all_inner_texts())
    assert stati and stati <= {"Offen", "Eingeschränkt"}
    # U44: offene Sonderloipen stehen mit Kennzeichen hinten in der Liste, zaehlen aber nicht als befahrbar
    assert seite.evaluate("LB.S.loipen.filter(l => /^(offen|eing)/.test(l.status) && !l.sonder).length") == zahl
    assert seite.locator(".lp").count() == min(50, zahl)  # der Rest kommt mit "Mehr anzeigen"


UEBERLAPPUNG = """() => {
  const boxen = [...document.querySelectorAll('.sky svg text.s-t')].map(t => t.getBBox());
  const koepfe = [...document.querySelectorAll('.sky svg circle.kopf')].map(c => c.getBBox());
  const schneidet = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
  const fehler = [];
  boxen.forEach((a, i) => {
    boxen.forEach((b, j) => { if (j > i && schneidet(a, b)) fehler.push(['Name', i, j]); });
    koepfe.forEach((k, j) => { if (j !== i && schneidet(a, k)) fehler.push(['Kopf', i, j]); });
  });
  return {n: boxen.length, fehler};
}"""


@pytest.mark.req("U33", ak=1)
@pytest.mark.parametrize("ort", ["Tannheimer Tal", "Kufstein", "Rottach-Egern", "Seefeld"])
def test_u33_talprofil_ohne_ueberlappende_namen(seite, ort):
    seite.open(f"#/?ort={ort}")
    seite.wait_for_selector(".sky svg text.s-t", state="attached")
    r = seite.evaluate(UEBERLAPPUNG)
    assert 8 <= r["n"] <= 12
    assert r["fehler"] == [], r


@pytest.mark.req("U33", ak=2)
@pytest.mark.parametrize("ort", ["Tannheimer Tal", "Kufstein", "Rottach-Egern", "Seefeld", "Berchtesgaden", "Holzkirchen", "Oberstdorf", "Innsbruck", "Mittenwald", "Schladming", "Immenstadt", "München", "Sölden", "Reutte"])
@pytest.mark.parametrize("breite", [360, 1280])
def test_u33_talprofil_nur_senkrechte_stiele_und_jeder_name_gehoert_zur_naechsten_nadel(seite, ort, breite):
    """Stefan 08.12.: im Talprofil gibt es je Nadel genau den senkrechten Stiel und sonst keine Linie (keine Verbindungslinie); der Name
    steht entweder ueber seiner Nadel oder hat seine eigene Nadel als naechste."""
    seite.set_viewport_size({"width": breite, "height": 800})
    seite.open(f"#/?ort={ort}")
    seite.wait_for_selector(".sky svg text.s-t", state="attached")
    r = seite.evaluate("""() => {
      const a = [...document.querySelectorAll('.sky svg a')];
      const koepfe = a.map(x => x.querySelector('circle.kopf'));
      const falsch = [];
      a.forEach((x, i) => {
        const t = x.querySelector('text'), bb = t.getBBox(), c = koepfe[i], cx = +c.getAttribute('cx'), cy = +c.getAttribute('cy');
        const dazwischen = koepfe.some((k, j) => j !== i && +k.getAttribute('cx') >= bb.x && +k.getAttribute('cx') <= bb.x + bb.width
          && +k.getAttribute('cy') > bb.y + bb.height - 11 && +k.getAttribute('cy') < cy);
        const mx = bb.x + bb.width / 2, my = bb.y + bb.height / 2, d = koepfe.map(k => Math.hypot(+k.getAttribute('cx') - mx, +k.getAttribute('cy') - my));
        if (Math.abs(bb.x + bb.width / 2 - cx) > 41 || cx < bb.x || cx > bb.x + bb.width || cy - (bb.y + bb.height) > 52 || dazwischen || d.indexOf(Math.min(...d)) !== i) falsch.push(t.textContent);
      });
      return {n: a.length, linien: document.querySelectorAll('.sky svg line').length, schraeg: [...document.querySelectorAll('.sky svg line')].filter(l => l.getAttribute('x1') !== l.getAttribute('x2')).length, falsch};
    }""")
    assert r["n"] >= 3
    assert r["linien"] == r["n"] and r["schraeg"] == 0 and r["falsch"] == [], r  # genau ein senkrechter Stiel je Nadel, keine Verbindungslinie


@pytest.mark.req("U33", ak=2)
def test_talprofil_breiter_name_steht_nicht_ueber_einem_gleich_hohen_nachbarn(seite):
    """24.12.: Der groessere Name des gewaehlten Orts reichte je nach Schrift ueber den Kopf daneben (Reit im Winkl, Ellmau)."""
    seite.open("#/")
    r = seite.evaluate("""() => window.__beschriftung([
      {name: 'Ellmau', x: 416, kopf: 195, r: 6, stiel: 24, schrift: .88},
      {name: 'Reit im Winkl am Kaiser', x: 500, kopf: 198, r: 11, stiel: 34, an: true, auf: true, schrift: 1.17}])[1]""")
    assert r["box"]["l"] > 416, r
    assert len(r["zeilen"]) == 2, r  # umgebrochen statt gekuerzt


def test_talprofil_beschriftung_einzeln(seite):
    """Drei Nadeln dicht nebeneinander, verschieden hoch: alle Namen frei, alle im Bild."""
    seite.open("#/")
    r = seite.evaluate("""() => window.__beschriftung([
      {name: 'Tannheimer Tal', x: 400, kopf: 150}, {name: 'Jungholz', x: 430, kopf: 170}, {name: 'Weißenbach', x: 460, kopf: 140},
      {name: 'Ganz links am Rand', x: 5, kopf: 160}])""")
    boxen = [b["box"] for b in r]
    for i, a in enumerate(boxen):
        assert a["l"] >= 0 and a["r"] <= 900 and a["o"] >= 0
        for b in boxen[i + 1:]:
            assert a["r"] <= b["l"] or b["r"] <= a["l"] or a["u"] <= b["o"] or b["u"] <= a["o"]


@pytest.mark.req("U35", ak=1)
def test_u35_standort_erst_nach_tippen_dann_still_aufgefrischt(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis, permissions=["geolocation"], geolocation={"latitude": 47.585, "longitude": 12.165})
    page.goto(f"{basis}/#/")
    page.wait_for_selector("#of-gps")
    page.wait_for_timeout(300)
    assert ortname(page) == "Ort wählen" and page.locator("h1").inner_text() == "Wo willst du laufen?"
    assert page.evaluate("localStorage.getItem('ort')") is None  # ohne Tippen keine Abfrage
    page.click("#of-gps")
    page.wait_for_function("document.getElementById('ort').textContent.indexOf('Mein Standort') >= 0")
    assert ortname(page) == "Mein Standort · bei Kufstein"
    gespeichert = page.evaluate("JSON.parse(localStorage.getItem('ort'))")
    assert gespeichert["art"] == "gps" and round(gespeichert["lat"], 2) == 47.59
    # beim naechsten Besuch frischt die Seite den Standort still auf
    ctx.set_geolocation({"latitude": 47.708, "longitude": 11.757})
    page.reload()
    page.wait_for_function("(t => t.indexOf('Mein Standort · bei ') >= 0 && t.indexOf('bei Kufstein') < 0)"
                           "(document.getElementById('ort').textContent)")
    assert ortname(page).startswith("Mein Standort · bei ")
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("U35", ak=1)
def test_u35_gewaehlter_ort_wird_nicht_ueberschrieben(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis, permissions=["geolocation"], geolocation={"latitude": 47.585, "longitude": 12.165})
    page.add_init_script("localStorage.setItem('ort', JSON.stringify({name: 'Rosenheim', lat: 47.86, lon: 12.12, art: 'ort'}))")
    page.goto(f"{basis}/#/")
    page.wait_for_selector("#view > *")
    page.wait_for_timeout(500)
    assert ortname(page) == "Rosenheim"
    ctx.close()


@pytest.mark.req("U35", ak=2)
def test_u35_ortssuche_lokal_und_online(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis)
    anfragen = []

    def photon(route):
        anfragen.append(route.request.url)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(PHOTON),
                      headers={"Access-Control-Allow-Origin": "*"})

    page.route(re.compile(r"https://photon\.komoot\.io/.*"), photon)
    page.goto(f"{basis}/#/")
    page.wait_for_selector("#view > *")
    page.locator("#ort").click()
    page.locator("#ortq").fill("Rosen")
    namen = page.locator("#ortliste button.o").all_inner_texts()
    assert namen and all("Rosen" in n for n in namen)
    page.locator("#ortq").fill("83607")
    page.locator("#ortsuche button[type=submit]").click()
    page.wait_for_selector("#ortliste button.o")
    assert "q=83607" in anfragen[0]
    eintrag = page.locator("#ortliste button.o").first
    assert "Holzkirchen" in eintrag.inner_text() and "Online" in eintrag.inner_text()
    eintrag.click()
    assert page.locator("#ortwahl").is_hidden()
    assert ortname(page) == "Holzkirchen"
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("U35", ak=3)
def test_u35_ohne_https_hinweis_statt_fehler(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis)
    page.add_init_script("Object.defineProperty(window, 'isSecureContext', {get: () => false})")
    page.goto(f"{basis}/#/")
    page.wait_for_selector("#view > *")
    page.locator("#ort").click()
    assert "nur über https" in page.locator("#geo").inner_text()
    page.locator("#geo").click()
    assert "https" in page.locator("#geo-info").inner_text()
    assert page.locator("#ortq").is_visible()
    assert page.fehler == []  # kein alert(), kein JavaScript-Fehler
    ctx.close()


@pytest.mark.req("U35", ak=3)
def test_u35_standort_verweigert_nennt_den_grund(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis)  # keine Freigabe: der Browser lehnt ab
    page.goto(f"{basis}/#/")
    page.wait_for_selector("#view > *")
    page.locator("#ort").click()
    page.locator("#geo").click()
    page.wait_for_function("document.getElementById('geo-info').textContent.indexOf('nicht') >= 0")
    assert "Suche" in page.locator("#geo-info").inner_text() or "suche" in page.locator("#geo-info").inner_text()
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("U36", ak=1)
def test_u36_karte_zeigt_strecken_auch_fern_vom_standort(seite):
    seite.abrufe = []
    seite.on("request", lambda r: seite.abrufe.append(r.url))
    seite.open("#/karte?ort=Rottach-Egern")  # Tannheimer Tal liegt rund 90 km entfernt
    seite.wait_for_selector("#map path.leaflet-interactive", state="attached")
    seite.wait_for_timeout(300)
    geladen = {re.search(r"strecken/([^/?.]+)(?:\.[0-9a-f]{12})?\.json", u).group(1) for u in seite.abrufe if "/strecken/" in u}
    # alle Regionen mit Strecken (U36), auch die tourinfra-Regionen von E-20
    assert geladen >= {"chiemgau", "ausserfern", "seefeld-mieming", "engadin", "davos-klosters", "goms",
                       "gasteinertal", "schladming-dachstein", "bayerischer-wald", "fichtelgebirge", "ammergauer-alpen", "fraenkische-schweiz"}  # P44, P45, P46; weitere Regionen kommen mit D28 dazu
    assert seite.locator("#map path.leaflet-interactive").count() >= 80


@pytest.mark.req("U36", ak=2)
def test_u36_tiroler_loipe_ohne_strecke_nennt_den_grund(seite):
    seite.open("#/gebiet/thiersee")   # tirol.at-Loipen ohne Polylinie auf der Detailseite (Stand 10.12.2026)
    aktion(seite, lambda: seite.locator("#gloipen a[data-h]", has_text="HT4 Sonnseit").first.click())
    seite.wait_for_selector("#ohne-strecke")
    assert "robots.txt" in seite.locator("#ohne-strecke").inner_text()


@pytest.mark.req("P21", ak=3)
def test_p21_loipenseite_zeigt_abweichende_meldung_von_tirol(seite):
    seite.open("#/gebiet/tannheimer-tal")
    assert "Offen" not in seite.locator("#gloipen tbody .st").all_inner_texts()
    aktion(seite, lambda: seite.locator("#gloipen a[data-h]", has_text="Gaichtpass").click())
    seite.wait_for_selector(".hist")
    t = seite.locator("#view").inner_text()
    assert "Tourismusverband Tannheimer Tal" in t
    assert re.search(r"Auch gemeldet von\s+Tirol Werbung \(tirol\.at\) meldet Offen, abweichend", t)
    assert seite.locator("#minimap path.leaflet-interactive").count() == 1  # Streckenverlauf aus dem Loipenbericht


# ---- U56: Standortpunkt auf der Karte ----
STO = "const e = document.querySelector('.sto-p'); if (!e) return null; const r = e.getBoundingClientRect(), k = document.getElementById('map').getBoundingClientRect();"
STO_JS = "() => {" + STO + """ return {x: r.x + r.width / 2, y: r.y + r.height / 2, in: r.x > k.x && r.right < k.right && r.y > k.y && r.bottom < k.bottom,
  zoom: window.__map.getZoom(), pe: getComputedStyle(e.closest('.leaflet-pane')).pointerEvents, label: document.querySelector('.sto-t').textContent,
  bg: getComputedStyle(e).backgroundColor, sichtbare: [...document.querySelectorAll('.leaflet-marker-pane .mk, .leaflet-marker-pane .mkc')].filter(m => { const b = m.getBoundingClientRect(); return b.x > k.x && b.right < k.right && b.y > k.y && b.bottom < k.bottom; }).length}; }"""


@pytest.mark.req("U56", ak=1)
def test_u56_ohne_gesetzten_standort_kein_punkt(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis)
    page.goto(basis + "/#/karte")
    page.wait_for_selector("#map .leaflet-marker-pane .mk, #map .leaflet-marker-pane .mkc", state="attached")
    assert page.locator(".sto").count() == 0
    ctx.close()


@pytest.mark.req("U56", ak=[1, 2, 4])
def test_u56_gps_standort_punkt_mit_beschriftung_und_passendem_ausschnitt(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis, permissions=["geolocation"], geolocation={"latitude": 47.708, "longitude": 11.757})
    page.add_init_script("localStorage.getItem('ort') || localStorage.setItem('ort', JSON.stringify({name:'Mein Standort', lat:47.7, lon:11.75, art:'gps'}))")
    page.goto(basis + "/#/karte")
    page.wait_for_selector(".sto-p", state="attached")
    page.wait_for_timeout(600)
    r = page.evaluate(STO_JS)
    assert r["label"] == "Dein Standort"
    assert r["in"] and r["pe"] == "none"
    assert r["bg"] == "rgb(27, 95, 214)"  # blau, kein Statusrot
    assert r["zoom"] >= 10 and r["sichtbare"] >= 1  # Standort und nahe Loipen im Ausschnitt
    # "Alles zeigen" bleibt wie bisher: zoomt auf alle Loipen heraus
    page.locator("button.alles").click()
    page.wait_for_timeout(400)
    assert page.evaluate("window.__map.getZoom()") <= r["zoom"]
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("U56", ak=[1, 3])
def test_u56_gewaehlter_ort_und_aenderung_ohne_serveraufruf(browser, basis):  # noqa: F811
    ctx, page = neue_seite(browser, basis)
    page.add_init_script("localStorage.setItem('ort', JSON.stringify({name:'Holzkirchen', lat:47.885, lon:11.699, art:'ort'}))")
    anfragen = []
    page.on("request", lambda r: anfragen.append(r))
    page.goto(basis + "/#/karte")
    page.wait_for_selector(".sto-p", state="attached")
    assert page.locator(".sto-t").inner_text() == "Holzkirchen"
    page.locator("#ort").click()
    page.locator("#ortq").fill("Kufstein")
    page.locator("#ortliste button.o").first.click()
    page.wait_for_function("document.querySelector('.sto-t') && document.querySelector('.sto-t').textContent.indexOf('Kufstein') >= 0")
    assert page.locator(".sto").count() == 1
    # Standort steckt in keiner Anfrage an den eigenen Server
    assert not [r for r in anfragen if r.url.startswith(basis) and ("Kufstein" in r.url or "47.5" in r.url or r.method != "GET")]
    ctx.close()
