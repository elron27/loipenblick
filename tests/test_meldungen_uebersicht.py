"""Uebersicht des Betreibers ueber alle Meldungen (M11, E-49): Anmeldung, Liste, Durchgehen, Zurueck.

Die PHP-Seite laeuft wie in test_meldungen_php.py auf dem eingebauten PHP-Server. Das Wischen wird im echten Browser
mit Zeigerbewegungen geprueft. Mit LOIPEN_SCREENSHOTS=<ordner> entstehen Bildschirmfotos.
"""

import json
import os
import shutil
import time
from pathlib import Path

import pytest

from loipen.generator import STATIC
from tests.test_abo_ui import browser, neue_seite  # noqa: F401  (Fixture und Helfer)
from tests.test_meldungen_php import JSON, PASSWORT, webspace_starten

pytestmark = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")


@pytest.fixture
def ws(tmp_path):
    with webspace_starten(tmp_path, passwort=PASSWORT, stunden=168) as w:
        yield w


def post(ws, von="127.0.0.1", **daten):
    return ws.client(von).post("/abo/pruefen.php", data=daten)


def token(ws) -> str:
    return post(ws, aktion="anmelden", passwort=PASSWORT).json()["token"]


def liste(ws, t) -> dict:
    return post(ws, aktion="liste", token=t).json()


def tu(ws, t, aktion, mid, sorte="langlauf", gesehen=0):
    return post(ws, aktion=aktion, sorte=sorte, id=mid, token=t, gesehen=gesehen)


def hinweis(ws, **kw):
    return ws.client().post("/abo/melden.php", headers=JSON, data={
        "ziel": "l:2", "art": "geschlossen", "text": "Schranke zu", "email": "gast@example.org", **kw})


# ---------- Zugang ----------

@pytest.mark.req("M11", ak=1)
def test_m11_ohne_passwort_eingerichtet_gibt_es_die_seite_nicht(tmp_path):
    with webspace_starten(tmp_path) as ws:
        assert ws.client().get("/abo/pruefen.php").status_code == 404
        assert post(ws, aktion="anmelden", passwort="").status_code == 404
        hinweis(ws)
        assert not (ws.wurzel / "abo" / "daten" / "hinweise_besucher.php").exists()


@pytest.mark.req("M11", ak=1)
def test_m11_nur_mit_passwort_und_gueltigem_token(ws):
    ws.melden(text="Geheim genug")
    seite = ws.client().get("/abo/pruefen.php")
    assert seite.status_code == 200 and "Geheim genug" not in seite.text
    assert "noindex" in seite.headers["X-Robots-Tag"] and "script-src 'self'" in seite.headers["Content-Security-Policy"]
    assert "Set-Cookie" not in seite.headers
    assert post(ws, aktion="anmelden", passwort="falsch").status_code == 403
    t = token(ws)
    assert liste(ws, t)["meldungen"][0]["text"] == "Geheim genug"
    mid = ws.daten()[0]["id"]
    bis, sig = t.split(".")
    for falsch in ("", "x", f"{int(bis) + 60}.{sig}", f"{bis}.{'0' * 64}", f"{int(time.time()) - 5}.{sig}", t + "\n"):
        assert post(ws, aktion="liste", token=falsch).status_code == 401, falsch
        assert tu(ws, falsch, "loeschen", mid).status_code == 401
    assert len(ws.liste().json()["meldungen"]) == 1
    # ein neues Passwort macht alte Anmeldungen ungueltig
    datei = ws.wurzel / "abo" / "einstellungen.php"
    datei.write_text(datei.read_text().replace("'pruefen_pbkdf2' => '", "'pruefen_pbkdf2' => 'f"))
    warte(lambda: post(ws, aktion="liste", token=t).status_code == 401)  # PHP sieht geaenderte Dateien erst nach 2 s (opcache)


@pytest.mark.req("M11", ak=1)
def test_m11_passwort_raten_wird_gebremst(ws):
    for _ in range(8):
        assert post(ws, von="127.0.0.7", aktion="anmelden", passwort="falsch").status_code == 403
    assert post(ws, von="127.0.0.7", aktion="anmelden", passwort=PASSWORT).status_code == 429
    # Ein einzelner Anschluss verbraucht das gemeinsame Kontingent nicht: Andere duerfen sich weiter vertippen
    for _ in range(60):
        assert post(ws, von="127.0.0.7", aktion="anmelden", passwort="falsch").status_code == 429
    assert post(ws, von="127.0.0.8", aktion="anmelden", passwort="vertippt").status_code == 403
    assert post(ws, von="127.0.0.8", aktion="anmelden", passwort=PASSWORT).status_code == 200


# ---------- Liste ----------

@pytest.mark.req("M1", ak=7)
@pytest.mark.req("M11", ak=2)
def test_m11_uebersicht_zeigt_mehrfachauswahl_ausgeschrieben(ws):
    ws.melden(spur=["frisch", "keine"], schnee=["griffig", "eisig"])
    m = next(x for x in liste(ws, token(ws))["meldungen"] if x["sorte"] == "langlauf")
    assert (m["spur"], m["schnee"]) == ("frisch gespurt + nicht gespurt", "griffig + eisig")


@pytest.mark.req("M11", ak=2)
def test_m11_liste_zeigt_beide_arten_ohne_anschluss_und_adresse(ws):
    ws.melden(text="", von="127.0.0.2", technik="skating")
    ws.melden(text="Mit Text", von="127.0.0.3")
    hinweis(ws)
    d = liste(ws, token(ws))
    assert d["offen"] == 3 and d["gesamt"] == 3
    h = next(m for m in d["meldungen"] if m["sorte"] == "hinweis")
    assert h["was"] == "Loipe ist in Wirklichkeit geschlossen" and h["text"] == "Schranke zu" and h["kontakt"] is True
    assert h["name"] == "Suttenrunde (Tegernsee)"
    l = next(m for m in d["meldungen"] if m["sorte"] == "langlauf" and not m["text"])
    assert (l["spur"], l["schnee"], l["technik"], l["sichtbar"]) == ("frisch gespurt", "griffig", "Skating", True)
    roh = json.dumps(d) + (ws.wurzel / "abo" / "daten" / "hinweise_besucher.php").read_text()
    assert "gast@example.org" not in roh and "anschluss" not in roh
    assert "gast@example.org" in ws.mail_liste()[-1]  # die Mail an den Betreiber bleibt wie bisher (N9)


# ---------- Entscheiden und zuruecknehmen ----------

@pytest.mark.req("M11", ak=[3, 4])
@pytest.mark.req("M8", ak=3)
def test_m11_loeschen_wirkt_sofort_und_laesst_sich_zuruecknehmen(ws):
    mid = ws.melden().json()["meldung"]["id"]
    t = token(ws)
    r = tu(ws, t, "loeschen", mid)
    assert r.status_code == 200 and r.json()["meldung"]["geloescht"] is True
    assert ws.liste().json()["meldungen"] == [] and liste(ws, t)["offen"] == 0
    assert tu(ws, t, "loeschen", mid).status_code == 200  # doppelt geschickt schadet nicht
    r = tu(ws, t, "zurueck", mid).json()["meldung"]
    assert r["geloescht"] is False and r["geprueft"] is False
    assert [m["id"] for m in ws.liste().json()["meldungen"]] == [mid] and liste(ws, t)["offen"] == 1
    assert [e["typ"] for e in ws.export()] == ["langlauf_meldung", "langlauf_meldung_entfernt", "langlauf_meldung_zurueck"]
    assert tu(ws, t, "zurueck", mid).status_code == 410  # nichts mehr zurueckzunehmen


@pytest.mark.req("M11", ak=[3, 4])
@pytest.mark.req("M6", ak=3)
def test_m11_beanstandete_kommt_wieder_und_behalten_zeigt_sie(ws):
    mid = ws.melden().json()["meldung"]["id"]
    t = token(ws)
    assert tu(ws, t, "behalten", mid).json()["meldung"]["geprueft"] is True and liste(ws, t)["offen"] == 0
    ws.beanstanden(mid, von="127.0.0.2", grund="werbung")
    ws.beanstanden(mid, von="127.0.0.3", grund="person")
    d = liste(ws, t)
    assert d["offen"] == 1 and d["meldungen"][0]["sichtbar"] is False
    assert d["meldungen"][0]["gruende"] == ["Werbung oder Spam", "Nennt eine Person oder persönliche Daten"]
    # Die Karte war noch ohne Beanstandung geladen: "behalten" gilt nicht, der Betreiber soll sie erst sehen
    assert tu(ws, t, "behalten", mid, gesehen=1).status_code == 409 and ws.liste().json()["meldungen"] == []
    assert tu(ws, t, "behalten", mid, gesehen=2).status_code == 200
    assert len(ws.liste().json()["meldungen"]) == 1 and liste(ws, t)["meldungen"][0]["gruende"] == []
    vorher = tu(ws, t, "zurueck", mid).json()["meldung"]
    assert vorher["sichtbar"] is False and len(vorher["gruende"]) == 2
    assert ws.liste().json()["meldungen"] == []


@pytest.mark.req("M11", ak=3)
@pytest.mark.req("M9", ak=2)
def test_m11_behalten_gibt_wartenden_text_frei(tmp_path):
    with webspace_starten(tmp_path, vorab=True, passwort=PASSWORT) as ws:
        mid = ws.melden().json()["meldung"]["id"]
        t = token(ws)
        assert liste(ws, t)["meldungen"][0]["text_wartet"] is True and ws.liste().json()["meldungen"][0]["text"] == ""
        tu(ws, t, "behalten", mid)
        assert ws.liste().json()["meldungen"][0]["text"] == "Klassisch top"
        tu(ws, t, "zurueck", mid)
        assert ws.liste().json()["meldungen"][0]["text"] == ""


@pytest.mark.req("M11", ak=4)
@pytest.mark.req("M7", ak=1)
def test_m11_geloeschtes_ist_nach_einem_tag_endgueltig_weg(ws):
    """Der regelmaessige Abgleich des NAS raeumt auf, auch wenn niemand die Uebersicht oeffnet."""
    mid = ws.melden().json()["meldung"]["id"]
    hinweis(ws)
    t = token(ws)
    hid = next(m["id"] for m in liste(ws, t)["meldungen"] if m["sorte"] == "hinweis")
    tu(ws, t, "loeschen", mid)
    tu(ws, t, "loeschen", hid, "hinweis")
    ordner = ws.wurzel / "abo" / "daten"
    for name in ("langlauf_meldungen.php", "hinweise_besucher.php"):
        kopf, zeile = (ordner / name).read_text(encoding="utf-8").splitlines()
        m = json.loads(zeile)
        m["weg"] -= 86401
        (ordner / name).write_text(f"{kopf}\n{json.dumps(m)}\n", encoding="utf-8")
    ws.export()
    for name in ("langlauf_meldungen.php", "hinweise_besucher.php"):
        assert (ordner / name).read_text(encoding="utf-8") == "<?php exit; ?>\n", name
    assert tu(ws, t, "zurueck", mid).status_code == 410


@pytest.mark.req("M11", ak=4)
@pytest.mark.req("M7", ak=1)
@pytest.mark.parametrize("aktiv", [True, False])
def test_m11_texte_bleiben_nach_dem_abschalten_nicht_liegen(tmp_path, aktiv):
    """Uebersicht oder Meldungen wieder ausgeschaltet: der Abgleich loescht Abgelaufenes trotzdem."""
    with webspace_starten(tmp_path, aktiv=aktiv) as ws:
        ordner, jetzt = ws.wurzel / "abo" / "daten", int(time.time())
        ordner.mkdir(exist_ok=True)
        (ws.wurzel / "abo" / "_pruefen.php").unlink(missing_ok=True)
        for name, tage in (("langlauf_meldungen", 14), ("hinweise_besucher", 30)):
            zeilen = [{"id": "alt", "t": jetzt - tage * 86400 - 5}, {"id": "weg", "t": jetzt - 90000, "weg": jetzt - 86405},
                      {"id": "neu", "t": jetzt - 90000}]
            (ordner / f"{name}.php").write_text("<?php exit; ?>\n" + "".join(json.dumps(z) + "\n" for z in zeilen))
        ws.export()
        for name in ("langlauf_meldungen", "hinweise_besucher"):
            zeilen = (ordner / f"{name}.php").read_text().splitlines()[1:]
            assert [json.loads(z)["id"] for z in zeilen] == ["neu"], name


@pytest.mark.req("M11", ak=4)
def test_m11_loeschlink_und_beanstanden_treffen_geloeschte_nicht(ws):
    mid = ws.melden().json()["meldung"]["id"]
    t = token(ws)
    tu(ws, t, "loeschen", mid)
    assert ws.beanstanden(mid, von="127.0.0.2").json()["titel"] == "Schon weg"
    assert tu(ws, t, "zurueck", mid).status_code == 200


@pytest.mark.req("M11", ak=3)
@pytest.mark.parametrize("daten", [{"aktion": "sprengen"}, {"sorte": "abo"}, {"id": "../x"}, {"id": "0" * 17}])
def test_m11_unbekannte_anfragen_abgelehnt(ws, daten):
    basis = {"aktion": "loeschen", "sorte": "langlauf", "id": "0" * 16, "token": token(ws)}
    assert post(ws, **{**basis, **daten}).status_code == 400
    assert post(ws, **basis).status_code == 410


@pytest.mark.req("M11", ak=5)
def test_m11_push_fuehrt_zur_uebersicht(ws):
    ws.melden()
    aktionen = ws.ntfy[0]["kopf"]["Actions"]
    assert f"view, Alle ansehen, {ws.url}/abo/pruefen.php, clear=true" in aktionen and aktionen.count("view, ") == 2


# ---------- Im Browser ----------

def foto(page, name):
    ordner = os.environ.get("LOIPEN_SCREENSHOTS")
    if ordner:
        Path(ordner).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(ordner) / f"{name}.png"))


def fuelle(ws):
    """Neueste zuletzt; die beanstandete kommt im Stapel zuerst."""
    ws.melden(ziel="l:1", text="", schnee="pulvrig", technik="klassisch", von="127.0.0.2")
    ws.melden(ziel="l:9", text="Oben Neuschnee, Abfahrt nach der Brücke eisig", spur="aelter", schnee="eisig", von="127.0.0.3")
    hinweis(ws)
    ws.melden(ziel="l:2", text="Die vom Skiverleih waren mal wieder unfreundlich <b>fett</b>", schnee="sulzig", von="127.0.0.4")
    for i, m in enumerate(daten := ws.daten()):
        m["t"] -= (3 - i) * 5400
        ws.daten_schreiben(daten)
    datei = ws.wurzel / "abo" / "daten" / "hinweise_besucher.php"
    kopf, zeile = datei.read_text(encoding="utf-8").splitlines()
    datei.write_text(f"{kopf}\n{json.dumps({**json.loads(zeile), 't': int(time.time()) - 13500})}\n", encoding="utf-8")
    ws.beanstanden(daten[2]["id"], von="127.0.0.5", grund="person")
    shutil.copy(STATIC / "app.css", ws.wurzel / "app.css")


def anmelden(page, ws):
    page.goto(f"{ws.url}/abo/pruefen.php")
    page.fill("input[name=passwort]", PASSWORT)
    page.click("text=Anmelden")
    page.wait_for_selector("#karte")


def ziehe(page, dx, dy=0):
    b = page.locator("#karte").bounding_box()
    x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + dx / 2, y + dy / 2, steps=4)
    page.mouse.move(x + dx, y + dy, steps=4)


def warte(bedingung, dauer=5.0):
    """Statt page.wait_for_function: das braucht eval, und die Seite verbietet es (Content-Security-Policy)."""
    ende = time.time() + dauer
    while not bedingung():
        assert time.time() < ende, "Zeit abgelaufen"
        time.sleep(0.03)


def karte_ist(page, text):
    page.locator("#karte", has_text=text).wait_for()


@pytest.mark.req("M11", ak=[2, 3, 4, 6])
def test_m11_durchgehen_am_handy_mit_wischen_und_zurueck(browser, ws):
    fuelle(ws)
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    page.goto(f"{ws.url}/abo/pruefen.php")
    page.wait_for_selector(".anmelden")
    foto(page, "handy-anmelden")
    page.fill("input[name=passwort]", "stimmt nicht")
    page.click("button[type=submit]")
    page.locator(".fehlertext", has_text="stimmt nicht").wait_for()
    anmelden(page, ws)
    karte_ist(page, "Einmal beanstandet")  # beanstandete zuerst
    assert "<b>fett</b>" in page.inner_text("#karte .worte") and page.locator("#karte .worte b").count() == 0
    assert page.inner_text("#anzahl") == "4 noch durchzusehen, 4 insgesamt"
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    hoehen = page.eval_on_selector_all(".pruefen .btn:not([hidden])", "els => els.map(e => e.getBoundingClientRect().height)")
    assert min(hoehen) >= 44
    foto(page, "handy-uebersicht")
    page.set_viewport_size({"width": 360, "height": 780})
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    page.set_viewport_size({"width": 390, "height": 844})
    # zu kurz gezogen: die Karte federt zurueck
    ziehe(page, 40)
    page.mouse.up()
    page.wait_for_timeout(300)
    karte_ist(page, "Einmal beanstandet")
    # nach links: loeschen
    ziehe(page, -130)
    assert page.locator(".stempel.loeschen").evaluate("e => getComputedStyle(e).opacity") == "1"
    foto(page, "handy-wischen-loeschen")
    page.mouse.up()
    karte_ist(page, "Oben Neuschnee")
    # nach rechts: behalten
    ziehe(page, 130)
    foto(page, "handy-wischen-behalten")
    page.mouse.up()
    karte_ist(page, "Loipe ist in Wirklichkeit geschlossen")
    page.wait_for_timeout(300)
    zustand = {m["ziel"]: (bool(m.get("weg")), bool(m.get("geprueft"))) for m in ws.daten()}
    assert zustand["l:2"] == (True, False) and zustand["l:9"] == (False, True)
    # zwei Schritte zurueck
    page.click(".tasten .zurueck")
    karte_ist(page, "Oben Neuschnee")
    page.click(".tasten .zurueck")
    karte_ist(page, "Einmal beanstandet")
    assert page.locator(".tasten .zurueck").is_disabled()
    page.wait_for_timeout(300)
    assert not any(m.get("weg") or m.get("geprueft") for m in ws.daten())
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M11", ak=[2, 3, 4, 6])
def test_m11_am_rechner_mit_tasten_knoepfen_und_liste(browser, ws):
    fuelle(ws)
    ctx, page = neue_seite(browser, 1280, 900)
    anmelden(page, ws)
    foto(page, "desktop-uebersicht")
    assert "NaN" not in page.inner_text("body")  # Zeitangaben der Meldungen (zwei Funktionen hiessen zeit)
    page.keyboard.press("ArrowLeft")
    karte_ist(page, "Oben Neuschnee")
    page.keyboard.press("ArrowRight")
    karte_ist(page, "Wirklichkeit geschlossen")
    page.keyboard.press("z")
    karte_ist(page, "Oben Neuschnee")
    page.click(".tasten .behalten")
    karte_ist(page, "Wirklichkeit geschlossen")
    page.click(".tasten .loeschen")
    karte_ist(page, "Ohne Text")
    page.click(".tasten .behalten")
    page.wait_for_selector(".fertig")
    foto(page, "desktop-fertig")
    page.click("[data-filter=geloescht]")
    assert page.locator(".zeilen li").count() == 2
    page.locator(".zeilen li", has_text="Suttenrunde").filter(has_text="unfreundlich").get_by_role("button").click()
    warte(lambda: page.locator(".zeilen li").count() == 1)
    page.wait_for_timeout(300)
    # Neu geladen: angemeldet geblieben, der Stand kommt vom Webspace
    page.reload()
    page.wait_for_selector(".fertig")
    assert page.inner_text("#anzahl") == "4 insgesamt"
    assert {m["ziel"] for m in ws.daten() if not m.get("weg")} == {"l:1", "l:2", "l:9"}
    page.click("#abmelden")
    page.wait_for_selector(".anmelden")
    page.reload()
    page.wait_for_selector(".anmelden")
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M11", ak=[3, 4])
def test_m11_verspaetete_liste_holt_geloeschte_nicht_zurueck(browser, ws):
    """Die Seite laedt nach einer Pause neu, das Netz ist langsam, und inzwischen wird schon gewischt."""
    ws.melden(text="erste")
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    anmelden(page, ws)
    alt = []

    def halte(route):
        if not alt and "liste" in (route.request.post_data or ""):
            alt.append((route, route.fetch()))
        else:
            route.continue_()

    page.route("**/pruefen.php", halte)
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(300)
    page.keyboard.press("ArrowLeft")
    page.wait_for_selector(".fertig")
    assert len(alt) == 1
    alt[0][0].fulfill(response=alt[0][1])  # erst jetzt kommt der alte Stand an
    page.wait_for_timeout(800)  # nicht warte(): halte() laeuft nur, waehrend Playwright wartet
    assert ws.daten()[0].get("weg")
    assert page.locator("#karte").count() == 0 and page.inner_text("#anzahl") == "1 insgesamt"
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M11", ak=3)
def test_m11_inzwischen_beanstandet_wird_noch_einmal_vorgelegt(browser, ws):
    mid = ws.melden(text="erste").json()["meldung"]["id"]
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    anmelden(page, ws)
    ws.beanstanden(mid, von="127.0.0.2", grund="person")
    ws.beanstanden(mid, von="127.0.0.3", grund="person")
    page.keyboard.press("ArrowRight")
    karte_ist(page, "2-mal beanstandet")
    assert "inzwischen beanstandet" in page.inner_text(".fehlertext") and ws.liste().json()["meldungen"] == []
    page.keyboard.press("ArrowRight")
    page.wait_for_selector(".fertig")
    warte(lambda: len(ws.liste().json()["meldungen"]) == 1)
    ctx.close()
