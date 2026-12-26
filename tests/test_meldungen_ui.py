"""Meldungen von Langlaeufern im echten Browser, gegen die echten PHP-Skripte (E-46): M1, M3, M4, M6.

Entwurf B (Zeitleiste), eingeklappt, wie Stefan ihn am 05.12.2026 gewaehlt hat. Die Seite wird mit
eingeschalteten Meldungen erzeugt und vom eingebauten PHP-Server ausgeliefert. Ohne PHP oder Chromium
werden die Tests uebersprungen. Mit LOIPEN_SCREENSHOTS=<ordner> entstehen Bildschirmfotos.
"""

import json
import os
import secrets
import shutil
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen import generator
from loipen.generator import abo as abo_vorlage
from loipen.generator import zaehler as zaehler_vorlage
from loipen.mailabo import AboKonfig
from loipen.models import Gebiet, Loipe, Quelle
from tests.helpers import lade_alle_fixtures
from tests.test_abo_ui import browser, neue_seite  # noqa: F401  (Fixture und Helfer)
from tests.test_abo_ui import foto as _foto
from tests.test_meldungen_php import PASSWORT


def foto(page, name, element=None):
    if os.environ.get("LOIPEN_SCREENSHOTS"):
        page.wait_for_timeout(1200)  # Einblenden der Seite abwarten
    _foto(page, name, element)

playwright = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")

JETZT = datetime(2026, 11, 9, 12, 0, tzinfo=ZoneInfo("Europe/Berlin"))


@pytest.fixture(scope="module")
def webspace(engine, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("meldungen-ui")
    site = tmp / "site"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    cfg = AboKonfig(seite_url=url, schluessel="k", absender="abo@loipen.example")
    with engine.connect() as conn:
        trans = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        lade_alle_fixtures(s, JETZT, mit_wetter=False)
        loipen = list(s.scalars(select(Loipe).join(Gebiet).join(Quelle, Quelle.id == Loipe.quelle_id).where(Gebiet.slug == "kreuth", Quelle.key == "tegernsee").order_by(Loipe.id)))
        ids = {"loipe": loipen[0].id, "name": loipen[0].name, "loipe2": loipen[1].id, "name2": loipen[1].name}
        generator.erzeuge(s, site, JETZT, rechtliches={"name": "Erika Muster", "anschrift": "Weg 1|83700 Ort",
                                                      "email": "kontakt@example.org"},
                          abo_dateien=abo_vorlage.dateien(s, cfg, meldungen_an="kontakt@example.org",
                                                          meldungen=abo_vorlage.MeldungenKonfig(aktiv=True, vorab=False, passwort=PASSWORT)),
                          zaehler_dateien=zaehler_vorlage.dateien(s, PASSWORT, oeffentlich=True, seite=url))
        s.close()
        trans.rollback()
    sendmail = tmp / "sendmail.sh"
    sendmail.write_text(f"#!/bin/sh\ncat >> '{tmp}/mails.txt'\n")
    sendmail.chmod(0o755)
    proc = subprocess.Popen(["php", "-d", f"sendmail_path={sendmail}", "-S", f"127.0.0.1:{port}", "-t", str(site)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    yield {"url": url, "site": site, **ids}
    proc.terminate()
    proc.wait(5)


def meldungen_setzen(site: Path, liste: list[dict]) -> None:
    """Schreibt die Meldungen direkt in die Datei des Webspace (spart die Stundensperre je Anschluss)."""
    daten = site / "abo" / "daten"
    daten.mkdir(exist_ok=True)
    zeilen = []
    for m in liste:
        voll = {"id": secrets.token_hex(8), "gebiet": "kreuth", "t": int(time.time()), "wann": "jetzt",
                "spur": "frisch", "schnee": "griffig", "text": "", "a": "x" * 24, "b": [], "frei": True, **m}
        zeilen.append(json.dumps(voll, ensure_ascii=False))
    (daten / "langlauf_meldungen.php").write_text("<?php exit; ?>\n" + "\n".join(zeilen) + "\n", encoding="utf-8")
    for f in daten.glob("limits.php"):
        f.unlink()


def oeffnen(page, url):
    page.goto(url)
    page.wait_for_selector("#lm-melden")


@pytest.mark.req("M3", ak=5)
@pytest.mark.req("M9", ak=1)
def test_m3_ohne_meldung_nur_der_knopf(browser, webspace):
    meldungen_setzen(webspace["site"], [])
    ctx, page = neue_seite(browser)
    oeffnen(page, f"{webspace['url']}/#/loipe/{webspace['loipe']}")
    assert page.locator("#lm-liste").count() == 0
    assert page.inner_text("#lm-melden summary") == "Ich war heute da: Zustand melden"
    assert page.locator("#lm-melden").get_attribute("open") is None  # eingeklappt
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M1", ak=[1, 2, 3, 4, 7])
@pytest.mark.req("M3", ak=[1, 3])
@pytest.mark.req("M4", ak=1)
def test_m1_melden_am_handy_und_sofort_sichtbar(browser, webspace):
    meldungen_setzen(webspace["site"], [])
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    oeffnen(page, f"{webspace['url']}/#/loipe/{webspace['loipe']}")
    status_vorher = page.inner_text(".st")
    page.click("#lm-melden summary")
    form = page.locator("#lm-melden form")
    # M1 AK 1: drei Pflichtauswahlen mit festen Knoepfen
    assert form.locator("input[name=wann]").count() == 3
    assert form.locator("input[name='spur[]']").count() == 3
    assert form.locator("input[name='schnee[]']").count() == 6
    # M1 AK 3: weder Name noch Mail noch Foto, Verweis auf Regeln und Datenschutz
    assert form.locator("input[type=email], input[type=file], input[name=name]").count() == 0
    assert form.locator("a[href='hinweise.html#regeln-meldungen']").count() == 1  # beim Haekchen
    assert form.locator("a[href='datenschutz.html#langlaeufer-meldungen']").count() == 1
    # M1 AK 4: kein seitliches Scrollen, Knoepfe mindestens 44 px hoch
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    for sel in ("#lm-melden .lm-seg span", "#lm-melden .lm-kach label", "#lm-melden .lm-regeln label", "#lm-melden button[type=submit]"):
        hoehen = page.eval_on_selector_all(sel, "els => els.map(e => e.getBoundingClientRect().height)")
        assert hoehen and min(hoehen) >= 44, (sel, hoehen)
    page.click("#lm-melden .lm-seg label:has(input[value=jetzt])")
    page.click("#lm-melden .lm-seg label:has(input[value=frisch])")
    page.click("#lm-melden .lm-kach label:has(input[value=griffig])")
    # M1 AK 7: Mehrfachauswahl, hier zwei Schneearten und zwei Spuren
    page.click("#lm-melden .lm-kach label:has(input[value=eisig])")
    page.click("#lm-melden .lm-seg label:has(input[value=keine])")
    assert form.locator("input[name='spur[]']:checked").count() == 2
    assert form.locator("input[name='schnee[]']:checked").count() == 2
    # M1 AK 6: ohne Haekchen geht das Formular nicht hinaus
    assert "Ich halte die Regeln ein." in form.locator(".lm-regeln").inner_text()
    page.click("#lm-melden button[type=submit]")
    assert page.inner_text("#lm-melden .antwort") == "" and form.evaluate("f => f.checkValidity()") is False
    page.check("#lm-melden input[name=regeln]")
    assert form.evaluate("f => f.checkValidity()") is True
    assert "erst, nachdem wir ihn geprüft" not in form.inner_text()
    # M1 AK 2: Zaehler
    page.fill("#lm-melden textarea", "Klassisch top <b>fett</b>")
    assert page.inner_text("#lm-melden .zaehl") == f"{200 - 25} Zeichen übrig"
    assert page.get_attribute("#lm-melden textarea", "maxlength") == "200"
    page.locator("#lm-melden").scroll_into_view_if_needed()
    foto(page, "handy-meldung-formular", page.locator("#lm-melden"))
    page.eval_on_selector("#lm-melden form", "f => f.dataset.start = String(Date.now() - 5000)")  # Zeitsperre 3 s
    page.click("#lm-melden button[type=submit]")
    page.wait_for_selector("#lm-melden .antwort.gut")
    # M3 AK 1: ohne Neuladen sichtbar; AK 3: Text als Text, nicht als HTML
    page.wait_for_selector("#lm-liste[open]")
    tx = page.locator("#lm-liste .lm-tx").first
    assert tx.inner_text() == "Klassisch top <b>fett</b>"
    assert tx.locator("b").count() == 0
    assert "vor 0 Min." in page.inner_text("#lm-liste .lm-uhr")
    # M1 AK 7: jede Auswahl steht als eigenes Schild in der Meldung, auch in der Zeile der eingeklappten Liste
    tags = page.locator("#lm-liste li .lm-tag").all_inner_texts()
    assert [t.strip() for t in tags[:4]] == ["frisch gespurt", "nicht gespurt", "griffig", "eisig"]
    assert "frisch gespurt + nicht gespurt, griffig + eisig" in page.inner_text("#lm-liste .lm-kurz")
    # M4 AK 1: der Status bleibt der der Quelle
    assert page.inner_text(".st") == status_vorher
    page.locator("#lm-liste").scroll_into_view_if_needed()
    foto(page, "handy-meldung-gesendet", page.locator("#lm"))
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M3", ak=[2, 3, 4])
@pytest.mark.req("M4", ak=[2, 3, 4])
def test_m3_andere_besucher_sehen_die_meldungen_eingeklappt(browser, webspace):
    jetzt = int(time.time())
    meldungen_setzen(webspace["site"], [
        {"ziel": "g:kreuth", "t": jetzt - 3 * 3600, "spur": "aelter", "schnee": "eisig", "wann": "heute",
         "text": "Abfahrt nach der Brücke hart"},
        {"ziel": f"l:{webspace['loipe']}", "t": jetzt - 40 * 60, "text": "Klassisch top, Skating weich"},
        {"ziel": f"l:{webspace['loipe2']}", "t": jetzt - 600, "text": "andere Loipe"},
    ])
    ctx, page = neue_seite(browser)
    anfragen = []
    page.on("request", lambda r: anfragen.append(r.url))
    oeffnen(page, f"{webspace['url']}/#/loipe/{webspace['loipe']}")
    page.wait_for_selector("#lm-liste")
    # eingeklappt: nur die Zeile mit Anzahl und letzter Meldung
    assert page.locator("#lm-liste").get_attribute("open") is None
    kurz = page.inner_text("#lm-liste summary")
    assert "Von Langläufern gemeldet, nicht geprüft" in kurz
    assert "2 Meldungen · zuletzt" in kurz and "frisch gespurt, griffig" in kurz
    assert page.locator("#lm-liste .lm-zeit").is_visible() is False
    page.evaluate("window.scrollTo(0, document.getElementById('lm').getBoundingClientRect().top + scrollY - 260)")
    foto(page, "desktop-loipe-mit-meldungen")
    foto(page, "desktop-meldungen-zu", page.locator("#lm"))
    page.click("#lm-liste summary")
    eintraege = page.locator("#lm-liste li")
    assert eintraege.count() == 2  # Loipe und ganzes Gebiet, nicht die andere Loipe
    assert "vor 40 Min." in eintraege.nth(0).inner_text()
    zweite = eintraege.nth(1).inner_text()
    assert "zum ganzen Gebiet" in zweite and "eisig" in zweite and "war heute früher dort" in zweite
    page.locator("#lm-liste").scroll_into_view_if_needed()
    foto(page, "desktop-meldungen-offen", page.locator("#lm"))
    # M3 AK 2 und M4 AK 4: vom eigenen Webspace
    m = [u for u in anfragen if "meldungen.php" in u]
    assert m and all(u.startswith(webspace["url"] + "/abo/meldungen.php?ziel=l%3A") for u in m)
    # M4 AK 2 und 3: keine Sterne, Punkte, Durchschnitte, kein Konto, keine Fotos
    text = page.inner_text("#lm")
    for wort in ("Stern", "Punkte", "Durchschnitt", "Bewertung", "Anmelden", "Foto"):
        assert wort not in text, wort
    assert page.locator("#lm input[type=file], #lm input[type=password]").count() == 0
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M3", ak=[2, 4])
def test_m3_gebietsseite_zeigt_alle_meldungen_mit_loipe(browser, webspace):
    jetzt = int(time.time())
    meldungen_setzen(webspace["site"], [
        {"ziel": f"l:{webspace['loipe']}", "t": jetzt - 3600},
        {"ziel": f"l:{webspace['loipe2']}", "t": jetzt - 600, "spur": "keine", "schnee": "steine"},
    ])
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    oeffnen(page, f"{webspace['url']}/#/gebiet/kreuth")
    page.wait_for_selector("#lm-liste")
    assert "2 Meldungen · zuletzt" in page.inner_text("#lm-liste summary")
    page.locator("#lm").scroll_into_view_if_needed()
    page.evaluate("window.scrollTo(0, document.getElementById('lm').getBoundingClientRect().top + scrollY - 300)")
    foto(page, "handy-gebiet-mit-meldungen")
    foto(page, "handy-meldungen-gebiet-zu", page.locator("#lm"))
    page.click("#lm-liste summary")
    text = page.inner_text("#lm-liste")
    assert webspace["name"] in text and webspace["name2"] in text and "Steine/Erde" in text
    foto(page, "handy-meldungen-gebiet-offen", page.locator("#lm"))
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M6", ak=1)
def test_m6_beanstanden_unter_jeder_meldung(browser, webspace):
    meldungen_setzen(webspace["site"], [{"ziel": f"l:{webspace['loipe']}", "text": "Ruf den Hans an"}])
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    oeffnen(page, f"{webspace['url']}/#/loipe/{webspace['loipe']}")
    page.click("#lm-liste summary")
    page.click("#lm-liste .lm-bean summary")
    bean = page.locator("#lm-liste .lm-bean form")
    assert bean.locator("input[name=grund]").count() == 5
    assert bean.locator("textarea").get_attribute("maxlength") == "200"
    page.check("#lm-liste .lm-bean input[value=person]")
    page.fill("#lm-liste .lm-bean textarea", "Nennt einen Namen")
    page.locator("#lm-liste .lm-bean").scroll_into_view_if_needed()
    foto(page, "handy-meldung-beanstanden", page.locator("#lm-liste"))
    page.click("#lm-liste .lm-bean button[type=submit]")
    page.wait_for_selector("#lm-liste .lm-bean .antwort.gut")
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M3", ak=6)
def test_m3_ohne_webspace_bleibt_die_seite_benutzbar(browser, webspace):
    ctx, page = neue_seite(browser)
    page.route("**/abo/meldungen.php*", lambda route: route.abort())
    page.goto(f"{webspace['url']}/#/loipe/{webspace['loipe']}")
    page.wait_for_selector("h1")
    page.wait_for_timeout(500)
    assert page.locator("#lm").inner_html() == ""
    assert page.locator("#abo").count() == 1  # Rest der Seite steht
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M12", ak=[4, 5])
def test_m12_weg_aus_der_app_zum_betreiber_bereich(browser, webspace):
    meldungen_setzen(webspace["site"], [{"ziel": f"l:{webspace['loipe']}"}, {"ziel": f"l:{webspace['loipe']}", "geprueft": 1}])
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    anfragen = []
    page.on("request", lambda r: anfragen.append(r.url) if "pruefen.php" in r.url else None)
    page.goto(webspace["url"] + "/#/")
    link = page.locator("#betreiber a")
    link.wait_for()
    assert page.locator("#betreiber-zeile").is_hidden() and anfragen == []  # Besucher loesen nichts aus
    link.click()
    page.fill("input[name=passwort]", PASSWORT)
    page.click("button[type=submit]")
    page.wait_for_selector("#karte")
    page.click("a.logo")
    zeile = page.locator("#betreiber-zeile", has_text="1 neue Meldung, heute 0 Besucher")
    zeile.wait_for()
    assert zeile.bounding_box()["height"] >= 44 and page.evaluate("document.documentElement.scrollWidth") <= 390
    foto(page, "handy-app-betreiber")
    page.evaluate("navigator.serviceWorker.ready.then(() => 1)")
    zeile.click()  # auch mit laufendem Service Worker kommt die Seite aus dem Netz
    page.wait_for_selector("#karte")
    page.click("#abmelden")
    page.wait_for_selector(".anmelden")
    page.click("a.logo")
    page.locator("#betreiber a").wait_for()
    assert page.locator("#betreiber-zeile").is_hidden()
    ctx.close()


@pytest.mark.req("M1", ak=7)
def test_m1_mehrfachauswahl_pflicht_mindestens_eine(browser, webspace):
    meldungen_setzen(webspace["site"], [])
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    oeffnen(page, f"{webspace['url']}/#/loipe/{webspace['loipe']}")
    page.click("#lm-melden summary")
    form = page.locator("#lm-melden form")
    page.click("#lm-melden .lm-seg label:has(input[value=jetzt])")
    page.check("#lm-melden input[name=regeln]")
    assert form.evaluate("f => f.checkValidity()") is False  # weder Spur noch Schnee gewaehlt
    page.click("#lm-melden .lm-seg label:has(input[value=frisch])")
    assert form.evaluate("f => f.checkValidity()") is False  # Schnee fehlt noch
    page.click("#lm-melden .lm-kach label:has(input[value=pulvrig])")
    assert form.evaluate("f => f.checkValidity()") is True
    page.click("#lm-melden .lm-kach label:has(input[value=pulvrig])")  # wieder abwaehlen: wieder Pflicht
    assert form.evaluate("f => f.checkValidity()") is False
    assert page.locator("#lm-melden legend small").all_inner_texts() == ["(mehrere möglich)", "(mehrere möglich)"]
    assert page.fehler == []
    ctx.close()
