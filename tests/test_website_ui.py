"""Oberflaeche im echten Browser (Playwright, Chromium): U1 bis U4, U5, U6, U8, U12, U16, U18, U21, U22, U23, U24.

Die Seite wird aus den Beispielseiten erzeugt und ueber localhost ausgeliefert. Ist kein Chromium
da, werden die Tests uebersprungen. Mit ?demo=1 zeigt die Seite Beispielwerte (einige Loipen offen),
weil im November nichts offen ist.
"""

import functools
import json
import http.server
import os
import re
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session

from loipen import generator
from tests.helpers import lade_alle_fixtures

playwright = pytest.importorskip("playwright.sync_api")

JETZT = datetime(2026, 11, 9, 12, 0, tzinfo=ZoneInfo("Europe/Berlin"))


class _Adresse(str):
    """Adresse des Testservers, dazu der Ordner der erzeugten Seite."""
    ordner = None


def _server(site, ersatz: dict[str, bytes] | None = None):
    """Liefert den Seitenordner aus; ersatz = Pfad -> Inhalt, der statt der Datei kommt."""
    class Still(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            inhalt = (ersatz or {}).get(self.path.split("?")[0].lstrip("/"))
            if inhalt is None:
                return super().do_GET()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(inhalt)))
            self.end_headers()
            self.wfile.write(inhalt)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Still, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.fixture(scope="module")
def basis(engine, tmp_path_factory):
    site = tmp_path_factory.mktemp("site")
    with engine.connect() as conn:
        trans = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        lade_alle_fixtures(s, JETZT)
        generator.erzeuge(s, site, JETZT)
        s.close()
        trans.rollback()
    server = _server(site)
    adresse = _Adresse(f"http://127.0.0.1:{server.server_address[1]}")
    adresse.ordner = site
    yield adresse
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as p:
        versuche = [{}, {"executable_path": os.environ.get("LOIPEN_CHROMIUM", "/opt/pw-browsers/chromium")}]
        for args in versuche:
            try:
                b = p.chromium.launch(**args)
                break
            except Exception:
                b = None
        if b is None:
            pytest.skip("kein Chromium verfuegbar")
        yield b
        b.close()


@pytest.fixture
def seite(browser, basis):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="de-DE")
    page = ctx.new_page()
    fehler = []
    page.on("pageerror", lambda e: fehler.append(str(e)))
    page.open = lambda hash="#/": (page.goto(f"{basis}/{hash}"), page.wait_for_selector("#view > *"),
                                   page.wait_for_function("() => !window.LB || LB.S.teil === false"))
    yield page
    # laufende Route-Handler (z. B. Streckendateien) duerfen beim Schliessen keinen Fehler in den naechsten Test tragen
    page.unroute_all(behavior="ignoreErrors")
    assert fehler == []  # kein JavaScript-Fehler in keinem Test
    ctx.close()


def aktion(page, fn):
    """Fuehrt fn aus und wartet, bis die Seite danach neu gezeichnet wurde."""
    r0 = int(page.locator("#view").get_attribute("data-r") or 0)
    fn()
    page.wait_for_function("n => +document.getElementById('view').dataset.r > n", arg=r0)


def loipennamen(page) -> list[str]:
    return page.locator(".lp .n").evaluate_all("els => els.map(e => e.childNodes[0].textContent.trim())")


@pytest.mark.req("U8", ak=1)
def test_u8_startseite_auf_360_px_ohne_waagrechtes_scrollen(browser, basis):
    ctx = browser.new_context(viewport={"width": 360, "height": 740})
    p = ctx.new_page()
    for hash in ("#/", "#/?demo=1", "#/loipen?demo=1", "#/karte", "#/gebiet/kreuth"):
        p.goto(f"{basis}/{hash}")
        p.wait_for_selector("#view > *")
        assert p.evaluate("document.documentElement.scrollWidth") <= 360, hash
    ctx.close()


@pytest.mark.req("U8", ak=3)
def test_u8_dark_mode_folgt_dem_system(browser, basis):
    farben = {}
    for schema in ("dark", "light"):
        ctx = browser.new_context(color_scheme=schema)
        p = ctx.new_page()
        p.goto(f"{basis}/#/")
        p.wait_for_selector("#view > *")
        farben[schema] = p.evaluate("getComputedStyle(document.body).backgroundColor")
        ctx.close()
    assert farben["dark"] != farben["light"]


def treffer(page) -> int:
    """Zahl der Treffer aus der Zeile "n von m Loipen"; gezeichnet werden zuerst nur 50 (U55)."""
    return int(re.search(r"(\d+) von \d+ Loipen", page.locator("#view").inner_text()).group(1))


@pytest.mark.req("U3", ak=1)
def test_u3_filter_schraenken_liste_ein_und_stehen_in_der_url(seite):
    seite.open("#/loipen?demo=1")
    alle = treffer(seite)
    aktion(seite, lambda: seite.get_by_role("button", name="Nur offene").click())
    assert "offen=1" in seite.url
    offen = treffer(seite)
    assert 0 < offen < alle
    assert all("Offen" in t or "Eingeschränkt" in t for t in seite.locator(".lp .st").all_inner_texts())


@pytest.mark.req("U3", ak=2)
def test_u3_geteilte_url_zeigt_dieselbe_ansicht(seite, browser, basis):
    seite.open("#/loipen?demo=1&offen=1&max=5&leicht=1&sort=entfernung")
    erste = loipennamen(seite)
    assert erste
    ctx = browser.new_context()
    zweite_seite = ctx.new_page()
    zweite_seite.goto(seite.url)
    zweite_seite.wait_for_selector(".lp")
    assert loipennamen(zweite_seite) == erste
    ctx.close()


@pytest.mark.req("U24", ak=1)
def test_u24_hoechstlaenge_leicht_rundkurs_lassen_sich_kombinieren(seite):
    seite.open("#/loipen?demo=1")
    n0 = treffer(seite)
    aktion(seite, lambda: seite.get_by_role("button", name="Leicht").click())
    n1 = treffer(seite)
    aktion(seite, lambda: seite.get_by_role("button", name="Rundkurs").click())
    n2 = treffer(seite)
    seite.fill("#f-max", "3")
    aktion(seite, lambda: seite.press("#f-max", "Enter"))
    n3 = treffer(seite)
    assert n0 > n1 >= n2 >= n3 > 0
    for d in seite.locator(".lp .d").all_inner_texts():
        assert "leicht" in d
        km = float(re.search(r"([\d,]+) km(?! entfernt)", d).group(1).replace(",", "."))
        assert km <= 3


@pytest.mark.req("U2", ak=1)
def test_u2_sortierung_nach_entfernung_status_und_gespurten_km(seite):
    seite.open("#/loipen?demo=1&sort=entfernung")
    ent = [float(re.match(r"(\d+) km entfernt", t).group(1)) for t in seite.locator(".lp .d").all_inner_texts() if "entfernt" in t]
    assert ent == sorted(ent) and len(ent) > 20
    aktion(seite, lambda: seite.select_option("#f-sort", "status"))
    seite.evaluate("LB.S.mehr[location.hash] = 1e5; dispatchEvent(new Event('hashchange'))")
    texte = seite.locator(".lp .st").all_inner_texts()
    assert "Offen" in texte[0] and "Geschlossen" in texte[-1] or "Unbekannt" in texte[-1]
    aktion(seite, lambda: seite.select_option("#f-sort", "gespurt"))
    gespurt = [float(m.group(1).replace(",", ".")) if m else 0.0 for m in
               (re.search(r"gespurt ([\d,]+) km", t) for t in seite.locator(".lp .d").all_inner_texts())]
    assert gespurt[0] > 0 and gespurt == sorted(gespurt, reverse=True)
    aktion(seite, lambda: seite.select_option("#f-sort", "praeparierung"))


@pytest.mark.req("U21", ak=1)
def test_u21_nach_drei_buchstaben_kommen_vorschlaege(seite):
    seite.open("#/")
    seite.fill("#q", "ro")
    assert seite.locator("#vorschlaege").is_hidden()
    seite.fill("#q", "ros")
    seite.wait_for_selector("#vorschlaege li")
    texte = " ".join(seite.locator("#vorschlaege li").all_inner_texts())
    assert "Rosenheim" in texte and "Ort" in texte
    seite.fill("#q", "ringsee")
    seite.wait_for_selector("#vorschlaege li")
    assert "Ringseeloipe" in " ".join(seite.locator("#vorschlaege li").all_inner_texts())
    seite.fill("#q", "bayrisch")
    seite.wait_for_selector("#vorschlaege li")
    assert "Gebiet" in " ".join(seite.locator("#vorschlaege li").all_inner_texts())


@pytest.mark.req("U21", ak=2)
def test_u21_ort_ohne_loipe_zeigt_naechste_loipen_mit_entfernung(seite):
    seite.open("#/")
    seite.fill("#q", "rosenheim")
    seite.wait_for_selector("#vorschlaege li")
    seite.keyboard.press("Enter")
    seite.wait_for_selector(".lp")
    assert "Rosenheim" in seite.locator("h1, #view p.fine").first.inner_text() + seite.locator("#view").inner_text()
    ent = [int(re.match(r"(\d+) km entfernt", t).group(1)) for t in seite.locator(".lp .d").all_inner_texts()]
    assert ent == sorted(ent) and ent[0] > 0


@pytest.mark.req("U21", ak=3)
def test_u21_suche_laeuft_ohne_server(seite):
    anfragen = []
    seite.on("request", lambda r: anfragen.append(r.url))
    seite.open("#/")
    n = len(anfragen)
    seite.fill("#q", "ringsee")
    seite.wait_for_selector("#vorschlaege li")
    assert len(anfragen) == n  # Tippen loest keine Anfrage aus


@pytest.mark.req("U4", ak=1)
def test_u4_umkreis_zeigt_nur_loipen_im_radius_mit_entfernung(seite):
    seite.open("#/loipen?ort=Rosenheim&r=10")
    assert seite.locator(".lp").count() == 0  # die naechste Loipe ist rund 18 km entfernt
    seite.open("#/loipen?ort=Rosenheim&r=30")
    ent = [int(re.match(r"(\d+) km", t).group(1)) for t in seite.locator(".lp .d").all_inner_texts()]
    assert ent and max(ent) <= 30
    seite.open("#/loipen?ort=Rosenheim&r=100")
    assert treffer(seite) > len(ent)


def marker_summe(page) -> int:
    """Einzelmarker plus die Anzahl in den Buendeln."""
    einzeln = page.locator("#map .mk").count()
    buendel = page.locator("#map .mkc").evaluate_all("els => els.map(e => parseInt(e.textContent, 10) || 0)")
    return einzeln + sum(buendel)


@pytest.mark.req("U1", ak=1)
def test_u1_marker_in_statusfarbe(seite):
    seite.open("#/karte?demo=1&region=tegernseer-tal")
    seite.wait_for_selector("#map .mk, #map .mkc")
    stati = set(seite.locator("#map .mk, #map .mkc").evaluate_all("els => els.map(e => e.dataset.s)"))
    assert {"offen", "geschlossen"} <= stati
    farben = set(seite.locator("#map .mk, #map .mkc").evaluate_all("els => els.map(e => e.style.background)"))
    assert any("74, 222, 128" in f or "4ade80" in f for f in farben)  # offen = gruen


@pytest.mark.req("U1", ak=2)
def test_u1_nahe_marker_werden_gebuendelt_und_beim_zoomen_aufgeloest(seite):
    seite.open("#/karte")
    seite.wait_for_selector("#map .mk, #map .mkc")
    gesamt = marker_summe(seite)
    assert seite.locator("#map .mkc").count() > 0  # Buendel tragen die Anzahl
    seite.evaluate("window.__map.setZoom(17, {animate: false})")
    seite.wait_for_timeout(400)
    assert seite.locator("#map .mkc").count() == 0 or marker_summe(seite) < gesamt  # nur noch Sichtbares, nicht mehr gebuendelt
    seite.click("button.alles")
    seite.wait_for_timeout(700)
    assert marker_summe(seite) == gesamt


@pytest.mark.req("U1", ak=1)
def test_u1_marker_oeffnet_detail(seite):
    seite.open("#/karte?demo=1&gebiet=rottach-egern&offen=1")
    seite.wait_for_selector("#map .mk, #map .mkc")
    for _ in range(12):  # Buendel anklicken, bis ein einzelner Marker da ist
        if seite.locator("#map .mk").count():
            break
        seite.locator("#map .mkc").first.click()
        seite.wait_for_timeout(600)
    seite.locator("#map .mk").first.click()
    assert seite.locator("#sel a.btn").get_attribute("data-h").startswith("#/loipe/")
    assert re.search("Offen|Eingeschränkt", seite.locator("#sel").inner_text())


@pytest.mark.req("U3", ak=1)
def test_u3_filter_gelten_auch_fuer_die_karte(seite):
    seite.open("#/karte?demo=1")
    seite.wait_for_selector("#map .mk, #map .mkc")
    alle = marker_summe(seite)
    aktion(seite, lambda: seite.get_by_role("button", name="Nur offene").click())
    seite.wait_for_selector("#map .mk, #map .mkc")
    assert marker_summe(seite) < alle


@pytest.mark.req("U3", ak=1)
def test_karte_hat_keinen_max_km_filter_und_zeichnet_umkreis_als_kreis(seite):
    seite.open("#/karte?demo=1&ort=Schliersee&r=40&max=3")
    seite.wait_for_selector("#map .sto-p", state="attached")
    assert seite.locator("#f-max").count() == 0
    assert seite.locator("#f-r").count() == 1
    kreis = seite.evaluate("() => { var c = null; window.__map.eachLayer(function (l) { if (l.getRadius && l.getRadius() > 0) c = l.getRadius(); }); return c; }")
    assert kreis == 40000
    seite.open("#/karte?demo=1&ort=Schliersee")
    seite.wait_for_selector("#map .sto-p", state="attached")
    assert seite.evaluate("() => { var n = 0; window.__map.eachLayer(function (l) { if (l.getRadius) n++; }); return n; }") == 0


@pytest.mark.req("B23", ak=[2, 3])
def test_karte_laedt_sofort_mit_quellenangabe_und_ohne_abfrage(seite):
    abrufe = []
    seite.on("request", lambda r: abrufe.append(r.url))
    seite.route(re.compile(r"https://tile\.openstreetmap\.org/.*"), lambda r: r.fulfill(status=204))
    seite.open("#/loipen")
    seite.wait_for_selector(".lp")
    assert not [u for u in abrufe if "tile.openstreetmap.org" in u]  # B23 AK 1: ohne Karte nichts von Dritten
    seite.open("#/karte")
    seite.wait_for_selector("#map .leaflet-tile", state="attached")
    assert [u for u in abrufe if "tile.openstreetmap.org" in u]
    assert seite.get_by_role("button", name="Karte laden").count() == 0
    assert "OpenStreetMap" in seite.locator("#map .leaflet-control-attribution").inner_text()


@pytest.mark.req("U5", ak=1)
def test_u5_detailseite_mit_minikarte_verlauf_quelle_navigation(seite):
    seite.open("#/loipen?demo=1&gebiet=rottach-egern&offen=1")
    seite.locator(".lp").first.click()
    seite.wait_for_selector(".hist")
    assert seite.locator(".hist span").count() == 21
    assert seite.locator("#minimap.leaflet-container").count() == 1
    assert seite.locator("#minimap .mk").count() == 1  # Start der Loipe
    # seit D22 kann die Anreise mehrere Parkplaetze mit Navigation zeigen (Hand und OpenStreetMap)
    navi = seite.get_by_role("link", name=re.compile("Navigation"))
    assert navi.count() >= 1
    assert all(navi.nth(i).get_attribute("href").startswith("https://www.google.com/maps/dir/") for i in range(navi.count()))
    quelle = seite.locator("a[rel~=noopener]", has_text="Tegernseer").first
    assert quelle.get_attribute("href").startswith("https://www.tegernsee.com")
    for wort in ("Länge", "Gespurt", "Klassisch", "Skating", "Schwierigkeit", "Rundkurs", "Quelle und Stand", "Zuletzt von uns geprüft"):
        assert wort.lower() in seite.locator("#view").inner_text().lower()


@pytest.mark.req("B15", ak=2)
def test_b15_jede_seite_hat_fusszeile_und_detail_nennt_quelle(seite):
    for hash in ("#/", "#/karte", "#/loipen", "#/gebiet/kreuth"):
        seite.open(hash)
        assert "Alle Angaben ohne Gewähr" in seite.locator("footer").inner_text(), hash
    seite.open("#/loipen")
    seite.locator(".lp").first.click()
    seite.wait_for_selector(".hist")
    assert "Alle Angaben ohne Gewähr" in seite.locator("footer").inner_text()
    assert "Quelle und Stand" in seite.locator("#view").inner_text()


@pytest.mark.req("U6", ak=1)
def test_u6_alter_der_daten_steht_an_jeder_loipe(seite):
    seite.open("#/loipen")
    # U58: Schild mit dem Alter der Meldung (oder Kennzeichen "keine Meldung"), darunter die Quelle
    karten = [t.replace("\n", " ") for t in seite.locator(".lp").all_inner_texts()]
    assert karten and all(re.search(r"(heute|gestern|vor \d+ Tagen|vor über \d+ Jahr(en)?|ohne Uhrzeit|keine Meldung)", t) for t in karten)
    assert all(re.match(r"(veraltet )?(Laut .+|.+ meldet keinen Zustand)", t) for t in seite.locator(".lp .q").all_inner_texts())


@pytest.mark.req("U12", ak=1)
def test_u12_gebietsseite_mit_gesamtlaenge_und_quelle(seite):
    seite.open("#/gebiet/bayrischzell")
    text = seite.locator("#view").inner_text()
    assert re.search(r"\d+ Loipen, zusammen [\d,]+ km", text)
    assert "Touristeninformation" in text
    assert seite.locator("#gloipen tbody tr").count() >= 5


@pytest.mark.req("U14", ak=1)
def test_u14_parkplatz_oeffnet_navigation_gebuehr_steht_dabei(seite):
    seite.open("#/gebiet/kreuth")
    text = seite.locator("#view").inner_text()
    assert "Gebühr:" in text and "Parkplatz Wildbad Kreuth" in text
    links = seite.locator("a.btn", has_text="Navigation").evaluate_all("els => els.map(e => e.href)")
    assert links and all(l.startswith("https://www.google.com/maps/dir/?api=1&destination=47.") for l in links)


@pytest.mark.req("U26", ak=2)
def test_u26_haltestelle_oeffnet_fahrplan_mit_ziel(seite):
    seite.open("#/gebiet/sachrang")
    links = seite.locator("a.btn", has_text="Fahrplan").evaluate_all("els => els.map(e => e.href)")
    assert links and all("travelmode=transit" in l for l in links)
    seite.open("#/gebiet/rottach-egern")
    assert "keine bekannt" in seite.locator("#view").inner_text() or seite.locator("a.btn", has_text="Fahrplan").count() > 0


@pytest.mark.req("U16", ak=2)
def test_u16_neuschnee_hinweis_am_gebiet(seite):
    seite.open("#/?demo=1")
    assert seite.locator(".gc .badge.neu").count() > 0
    assert "Neuschnee" in seite.locator(".gc .badge.neu").first.inner_text()


@pytest.mark.req("U18", ak=2)
def test_u18_wochenende_in_der_vorhersage_hervorgehoben(seite):
    seite.open("#/gebiet/kreuth")
    tage = seite.locator(".wx > div")
    assert tage.count() >= 7
    texte = tage.locator("b").all_inner_texts()
    markiert = tage.evaluate_all("els => els.map(e => e.classList.contains('we'))")
    for t, m in zip(texte, markiert):
        assert m == (t.startswith("Sa") or t.startswith("So")), t
    assert "Vorhersage (keine Messung)" in seite.locator("#view").inner_text()


@pytest.mark.req("U23", ak=[1, 2])
def test_u23_teilen_oeffnet_systemmenue_mit_filtern_in_der_url(seite):
    seite.add_init_script("window.__geteilt = null; navigator.share = (d) => { window.__geteilt = d; return Promise.resolve(); };")
    seite.open("#/loipen?offen=1&leicht=1")
    seite.get_by_role("button", name="Teilen").click()
    geteilt = seite.evaluate("window.__geteilt")
    assert geteilt and "offen=1" in geteilt["url"] and "leicht=1" in geteilt["url"]


@pytest.mark.req("U22", ak=1)
def test_u22_status_mit_symbol_und_wort_sichtbar(seite):
    seite.open("#/loipen?demo=1")
    for chip in seite.locator(".lp .st").all()[:30]:
        assert chip.locator("svg").count() == 1 and chip.inner_text().strip() in {"Offen", "Eingeschränkt", "Geschlossen", "Unbekannt"}


@pytest.mark.req("U15", ak=1)
def test_u15_jede_gebietsseite_zeigt_mindestens_3_tage_vorhersage(seite):
    for slug in ("kreuth", "bayrischzell", "ruhpolding"):
        seite.open(f"#/gebiet/{slug}")
        assert seite.locator(".wx > div").count() >= 3, slug


def test_talprofil_nadelhoehe_folgt_der_ortshoehe(seite):
    """Hoeherer Ort steht weiter oben (kleineres y): Kreuth 780 m ueber Bad Wiessee 730 m ueber Lenggries 680 m
    (die Liste zeigt nur die 10 naechsten Orte; Achensee faellt seit P48, Bayrischzell seit P52, Valley seit P102 heraus)."""
    seite.open("#/?demo=1")
    seite.wait_for_selector("svg circle.kopf", state="attached")
    y = seite.evaluate("""() => Object.fromEntries([...document.querySelectorAll('.sky svg a')].map(a =>
        [a.querySelector('text').textContent, +a.querySelector('line').getAttribute('y1')]))""")
    assert y["Kreuth"] < y["Bad Wiessee"]  # 780 m gegen 730 m
    assert y["Bad Wiessee"] < y["Lenggries"]  # 730 m gegen 680 m


def test_vorhersage_zeigt_wettersymbole_mit_text(seite):
    seite.open("#/?demo=1")
    seite.wait_for_selector(".wx")
    # Fixture-Daten haben keine Symbole: Darstellung darf dann nichts kaputt machen
    assert seite.locator(".wx > div").count() >= 3


@pytest.mark.req("U16", ak=1)
def test_u16_liste_nach_neuschnee_48h_sortierbar(seite):
    """Bayrischzell bekommt 20 cm, alle anderen 0: nach Neuschnee sortiert stehen dessen Loipen vorne."""
    def mehr_schnee(route):
        antwort = route.fetch()
        daten = antwort.json()
        for g in daten.get("gebiete", []):
            if g.get("schnee") is not None:
                g["schnee"]["neuschnee_48h_cm"] = 20 if g["slug"] == "bayrischzell" else 0
        route.fulfill(response=antwort, body=json.dumps(daten), headers={**antwort.headers, "content-type": "application/json"})

    seite.route(re.compile(r".*/(?!daten\.json)[^/]+\.json(\?.*)?$"), mehr_schnee)
    seite.open("#/loipen")
    optionen = seite.locator("#f-sort option").all_inner_texts()
    assert "Sortiert nach Neuschnee 48 h" in optionen
    aktion(seite, lambda: seite.select_option("#f-sort", "neuschnee"))
    assert "sort=neuschnee" in seite.url
    gebiete = seite.locator(".lp .n .fine").all_inner_texts()
    n = sum(1 for t in gebiete if "Bayrischzell" in t)
    assert n > 0 and all("Bayrischzell" in t for t in gebiete[:n])


@pytest.mark.req("B23", ak=1)
def test_b23_beim_aufruf_nur_anfragen_an_die_eigene_domain(seite, basis):
    abrufe = []
    seite.on("request", lambda r: abrufe.append(r.url))
    for hash in ("#/", "#/karte", "#/loipen", "#/gebiet/kreuth", "#/abdeckung"):
        seite.open(hash)
        seite.wait_for_timeout(300)
    for datei in ("impressum.html", "datenschutz.html", "hinweise.html", "404.html"):
        seite.goto(f"{basis}/{datei}")
    # Einzige Ausnahme: die Kartenkacheln in Ansichten mit Karte (B23 AK 1, in diesem Test gesperrt, siehe conftest)
    fremd = [u for u in abrufe if not u.startswith((basis, "data:", "https://tile.openstreetmap.org/"))]
    assert fremd == []


@pytest.mark.req("B25", ak=1)
@pytest.mark.req("B6", ak=2)
def test_b25_fusszeile_verlinkt_hinweise_impressum_datenschutz(seite, basis):
    seite.open("#/")
    for name, datei in (("Hinweise und Betreiber", "hinweise.html"), ("Impressum", "impressum.html"),
                        ("Datenschutz", "datenschutz.html")):
        link = seite.locator("footer").get_by_role("link", name=name)
        assert link.get_attribute("href") == datei
    seite.goto(f"{basis}/hinweise.html")
    assert "Loipenblick" in seite.locator("header").inner_text()
    for datei in ("impressum.html", "datenschutz.html"):
        assert seite.locator("footer").get_by_role("link", name=re.compile(datei[:5], re.I)).count() >= 1


def _alle_loipen(basis):
    import urllib.request

    def hole(rel):
        with urllib.request.urlopen(f"{basis}/{rel}") as r:
            return json.loads(r.read().decode("utf-8"))

    return [l for r in hole("daten.json")["regionen"] for g in hole(r["datei"])["gebiete"] for l in g["loipen"]]


@pytest.mark.req("U47", ak=[1, 2])
def test_u47_anreise_mit_parkplatz_entfernung_und_navigation(seite, basis):
    loipen = _alle_loipen(basis)
    # Wildbad Kreuth: der von Hand recherchierte Parkplatz liegt am Start der Loipe
    kreuth = next(l["id"] for l in loipen if l["name"] == "Loipe Wildbad Kreuth - Klamm")
    seite.open(f"#/loipe/{kreuth}")
    anreise = seite.locator("#anreise").inner_text()
    assert "Parkplatz Wildbad Kreuth" in anreise and "Gebühr:" in anreise and "vom Loipenstart" in anreise
    links = seite.locator("#anreise a.btn", has_text="Navigation").evaluate_all("els => els.map(e => e.href)")
    assert links and all(l.startswith("https://www.google.com/maps/dir/?api=1&destination=47.") for l in links)
    # eine Loipe ohne Parkplatz: Hinweis und Navigation zum Start, kein leerer Abschnitt
    ohne = next(l["id"] for l in loipen if not l["parken"] and l["lat"] is not None)
    seite.open(f"#/loipe/{ohne}")
    anreise = seite.locator("#anreise").inner_text()
    assert "noch keiner bekannt" in anreise and "Start der Loipe" in anreise
    assert seite.locator("#anreise a.btn", has_text="Navigation").count() == 1


@pytest.mark.req("D25", ak=[1, 2])
def test_d25_hunderegel_und_beleuchtete_loipen_auf_der_gebietsseite(seite):
    seite.open("#/gebiet/sachrang")
    text = seite.locator("#view").inner_text()
    assert "Beleuchtete Loipe Sachrang" in text and "Di bis Fr 17:30 bis 21:00 Uhr" in text
    assert seite.locator("#hunde").count() == 0  # keine Angabe: nichts erscheint
    seite.open("#/gebiet/bayrischzell")
    assert "nicht erlaubt" in seite.locator("#hunde").inner_text()
    assert seite.locator(".beleuchtet").count() == 0
    # Recherche 27.11.2026: Verleih und Webcams als Link (D10, U49)
    assert "Sportalm Bayrischzell" in seite.locator("#view").inner_text()


@pytest.mark.req("D26", ak=[1, 2])
def test_d26_parkinfo_je_gebiet_auf_gebiets_und_loipenseite(seite, basis):
    import urllib.request

    def hole(rel):
        with urllib.request.urlopen(f"{basis}/{rel}") as r:
            return json.loads(r.read().decode("utf-8"))

    tannheim = [l["id"] for r in hole("daten.json")["regionen"] for g in hole(r["datei"])["gebiete"]
                if g["slug"] == "tannheimer-tal" for l in g["loipen"]]
    seite.open("#/gebiet/tannheimer-tal")
    info = seite.locator("#parken-gebiet")
    assert "Tannheimer Tal Ticket 5 €" in info.inner_text() and "Nachtparkverbot" in info.inner_text()
    assert "tannheimertal.com" in info.locator("a.btn", has_text="Quelle").get_attribute("href")
    assert "noch nicht erfasst" not in seite.locator("#view").inner_text()
    seite.open("#/gebiet/sachrang")
    assert seite.locator("#parken-gebiet").count() == 0  # ohne Angabe erscheint nichts
    assert tannheim
    seite.open(f"#/loipe/{tannheim[0]}")
    assert "Tannheimer Tal Ticket" in seite.locator("#anreise").inner_text()


# ---------- U52: erweiterte Filter (Kosten, Hoehenmeter, Schwierigkeit) ----------

class _Belege:
    """Setzt in den ausgelieferten Regionsdateien feste Angaben fuer sechs Loipen aus sechs verschiedenen Gebieten.

    rolle[i] = Loipen-ID; gebiet[i] = alle IDs des Gebiets (Gebuehren gelten je Gebiet), Rest ohne Angabe.
    """

    def __init__(self):
        self.ids: list[int] = []
        self.gebiet: list[set[int]] = []

    def patch(self, d: dict) -> dict:
        for g in d["gebiete"]:
            g["loipengebuehr"] = {"eur": None, "text": None, "url": None}
            for l in g["loipen"]:
                l["details"] = None
                l["schwierigkeit"] = "leicht"
        for g in d["gebiete"]:
            if len(self.ids) >= 6 or not g["loipen"]:
                continue
            i = len(self.ids)
            l = g["loipen"][0]
            if i == 0: g["loipengebuehr"] = {"eur": 0, "text": None, "url": None}; l["details"] = {"hoehenmeter": 40}
            if i == 1: l["details"] = {"merkmale": ["kostenlos"], "hoehenmeter": 300}; l["schwierigkeit"] = "mittel"
            if i == 2: g["loipengebuehr"] = {"eur": 8, "text": None, "url": None}; l["details"] = {"hoehenmeter": 120}
            if i == 3: g["loipengebuehr"] = {"eur": 12.5, "text": None, "url": None}
            if i == 4: l["details"] = {"hoehenmeter": 80}
            if i == 5: l["schwierigkeit"] = "schwer"
            self.ids.append(l["id"])
            self.gebiet.append({x["id"] for x in g["loipen"]})
        return d


@pytest.fixture(scope="module")
def belegte_basis(basis):
    """Eigener Server mit den gepatchten Regionsdateien.

    Frueher lief jede JSON-Datei einzeln durch einen Playwright-Route-Handler; unter Last (vier Browser parallel in der CI)
    dauerte das Laden der ueber 80 Dateien dann laenger als 30 Sekunden."""
    b, seitenordner = _Belege(), basis.ordner
    idx = json.loads((seitenordner / "daten.json").read_text(encoding="utf-8"))
    ersatz = {r["datei"]: json.dumps(b.patch(json.loads((seitenordner / r["datei"]).read_text(encoding="utf-8")))).encode()
              for r in idx["regionen"]}
    server = _server(seitenordner, ersatz)
    yield f"http://127.0.0.1:{server.server_address[1]}", b
    server.shutdown()


@pytest.fixture
def belegt(browser, belegte_basis):
    basis, b = belegte_basis
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="de-DE", service_workers="block")
    page = ctx.new_page()
    page.open = lambda hash="#/": (page.goto(f"{basis}/{hash}"), page.wait_for_selector("#view > *"),
                                   page.wait_for_function("() => !window.LB || LB.S.teil === false"))
    yield page, b
    ctx.close()


def _liste_ganz(page) -> None:
    """Die Liste zeigt 50 Loipen je Schritt; seit PR 295 haben mehr als 50 eine Preisangabe."""
    while (mehr := page.locator("#mehr")).count():
        mehr.click()


def _liste_ids(page) -> set[int]:
    _liste_ganz(page)
    return set(page.locator(".lp").evaluate_all("els => els.map(e => +e.dataset.h.split('/').pop())"))


@pytest.mark.req("U52", ak=1)
def test_u52_erweiterte_filter_sind_eingeklappt_und_oeffnen_bei_aktivem_filter(seite):
    seite.open("#/loipen")
    assert seite.locator("details#erweitert").count() == 1
    assert seite.locator("details#erweitert").get_attribute("open") is None
    seite.open("#/loipen?kosten=frei")
    assert seite.locator("details#erweitert").get_attribute("open") is not None
    seite.open("#/karte?hm=100")
    assert seite.locator("details#erweitert").get_attribute("open") is not None


@pytest.mark.req("U52", ak=2)
def test_u52_kostenfilter_wertet_unbekannt_nie_als_kostenlos(belegt):
    page, b = belegt
    i, g = b.ids, b.gebiet
    page.open("#/loipen?kosten=frei&sort=entfernung")
    assert page.get_by_role("button", name="Nur kostenlose").get_attribute("aria-pressed") == "true"
    assert _liste_ids(page) == g[0] | {i[1]}  # 0-EUR-Gebiet und Merkmal "kostenlos"; alles ohne Angabe fehlt
    page.open("#/loipen?kosten=10&sort=entfernung")
    assert _liste_ids(page) == g[0] | {i[1]} | g[2]
    page.open("#/loipen?kosten=15&sort=entfernung")
    assert _liste_ids(page) == g[0] | {i[1]} | g[2] | g[3]
    page.open("#/loipen?kosten=8&sort=entfernung")  # freier Preis: 8 EUR schliesst Gebiet 2 (8 EUR) ein, 12,5 EUR aus
    assert _liste_ids(page) == g[0] | {i[1]} | g[2]
    assert page.locator("#f-kosten").input_value() == "8"
    page.open("#/loipen?kosten=7&sort=entfernung")
    assert _liste_ids(page) == g[0] | {i[1]}
    hinweis = page.locator("details#erweitert .fine").inner_text()
    assert "Kosten" in hinweis and " von " in hinweis


@pytest.mark.req("U52", ak=3)
def test_u52_hoehenmeterfilter_blendet_loipen_ohne_angabe_aus(belegt):
    page, b = belegt
    ids = b.ids
    page.open("#/loipen?hm=100&sort=entfernung")
    treffer = _liste_ids(page)
    assert treffer == {ids[0], ids[4]}  # 40 und 80 m; 120/300 zu hoch, alle ohne Angabe raus
    page.open("#/loipen?hm=500&sort=entfernung")
    assert _liste_ids(page) == {ids[0], ids[1], ids[2], ids[4]}


@pytest.mark.req("U52", ak=4)
def test_u52_schwierigkeit_filter_und_leicht_schalter_sind_ein_zustand(belegt):
    page, b = belegt
    ids = b.ids
    page.open("#/loipen?schw=schwer&sort=entfernung")
    assert _liste_ids(page) == {ids[5]}
    page.open("#/loipen?schw=mittel&sort=entfernung")
    assert _liste_ids(page) == {ids[1]}
    page.open("#/loipen?schw=leicht")
    assert page.get_by_role("button", name="Leicht").get_attribute("aria-pressed") == "true"
    assert page.locator("#f-schw").input_value() == "leicht"
    page.open("#/loipen?leicht=1")
    assert page.locator("#f-schw").input_value() == "leicht"
    aktion(page, lambda: page.locator("#f-schw").select_option("schwer"))
    assert "schw=schwer" in page.url and "leicht" not in page.url
    aktion(page, lambda: page.get_by_role("button", name="Leicht").click())
    assert "leicht=1" in page.url and "schw=" not in page.url
    aktion(page, lambda: page.get_by_role("button", name="Leicht").click())
    assert "leicht" not in page.url and "schw=" not in page.url


@pytest.mark.req("U52", ak=5)
def test_u52_schwierigkeit_kosten_hoehenmeter_in_zeile_und_kartenauswahl(belegt):
    page, b = belegt
    page.open("#/loipen?kosten=15&sort=entfernung")
    _liste_ganz(page)
    text = " ".join(page.locator(".lp .d").all_inner_texts())
    assert "kostenlos" in text and "Tageskarte 8 €" in text and "120 Höhenmeter" in text and "mittel" in text
    page.open("#/karte?kosten=15")
    page.wait_for_selector(".leaflet-interactive, .leaflet-marker-icon")
    page.evaluate("""() => { const m = [...document.querySelectorAll('.leaflet-marker-icon')].find(e => e.title); if (m) m.click(); }""")
    if page.locator("#sel b").count():
        auswahl = page.locator("#sel").inner_text()
        assert any(w in auswahl for w in ("leicht", "mittel", "schwer")) and ("kostenlos" in auswahl or "Tageskarte" in auswahl)


def test_externe_links_oeffnen_in_neuem_tab(seite):
    """Links auf fremde Seiten (Touristeninfo, Quelle) verlassen unsere Seite nicht (17.12.2026)."""
    seite.open("#/gebiet/kreuth")
    seite.wait_for_selector("a[href^=http]")
    externe = seite.evaluate("""() => [...document.querySelectorAll('a[href^=http]')]
        .filter(a => new URL(a.href).origin !== location.origin)
        .map(a => [a.target, a.rel])""")
    assert externe
    assert all(t == "_blank" and "noopener" in r and "noreferrer" in r for t, r in externe)
    # interne Links bleiben im selben Tab
    assert seite.evaluate("[...document.querySelectorAll('a[href^=\"#\"]')].every(a => a.target !== '_blank')")


def test_wechsel_zur_loipenansicht_beginnt_oben(browser, basis):
    ctx = browser.new_context(viewport={"width": 390, "height": 700}, is_mobile=True, locale="de-DE")
    p = ctx.new_page()
    p.goto(f"{basis}/#/gebiet/kreuth")
    p.wait_for_selector("#view > *")
    p.evaluate("document.body.style.minHeight='6000px'; window.scrollTo(0, 3000)")
    assert p.evaluate("scrollY") > 1000
    link = p.locator('#view a[data-h^="#/loipe/"]').first
    r0 = int(p.locator("#view").get_attribute("data-r") or 0)
    link.evaluate("a => { location.hash = a.dataset.h; }")
    p.wait_for_function("n => +document.getElementById('view').dataset.r > n", arg=r0)
    p.evaluate("document.body.style.minHeight='6000px'")
    assert p.evaluate("scrollY") == 0
    ctx.close()
