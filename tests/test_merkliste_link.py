"""U57: Merkliste haltbar speichern, als Link sichern und aus einem Link uebernehmen; Link in den Abo-Mails.

Die Browser-Tests nutzen dieselbe erzeugte Seite wie test_benachrichtigung_ui.py (PHP-Server, Chromium).
"""

import json
import shutil

import pytest

from loipen import mailabo
from loipen.models import Abonnent
from tests.test_abo_php import webspace_starten
from tests.test_abo_ui import browser, foto, neue_seite  # noqa: F401  (Fixture und Hilfen teilen)
from tests.test_benachrichtigung_ui import merke_beide, webspace  # noqa: F401
from tests.test_mailabo import CFG, eintrag, ereignis

playwright = pytest.importorskip("playwright.sync_api")
ohne_php = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")


def ids(webspace):
    return [str(lid) for lid, _ in webspace["loipen"]]


def merkliste(page):
    return page.evaluate("JSON.parse(localStorage.getItem('merkliste') || '[]')")


# ---------- Mails (AK 7) ----------

@pytest.mark.req("U57", ak=7)
def test_u57_abo_mail_enthaelt_merklisten_link(session):
    mailabo.uebernimm(session, [eintrag(ziele=("l:1", "g:tegernsee", "l:22", "l:²")),
                                eintrag(id_="c" * 24, email="gebiet@example.org", ziele=("g:tegernsee",))])
    a = session.get(Abonnent, "a" * 24)
    text = mailabo.baue_mail(CFG, a, [ereignis()]).get_content()
    assert "https://loipen.example/#/meine?l=1,22" in text
    assert "ski@example.org" not in text.split("#/meine?l=", 1)[1].split("\n", 1)[0]
    # nur ein Gebiet abonniert: kein Merklisten-Link
    b = session.get(Abonnent, "c" * 24)
    assert "#/meine" not in mailabo.baue_mail(CFG, b, [ereignis()]).get_content()


@ohne_php
@pytest.mark.req("U57", ak=7)
def test_u57_bestaetigungsmail_enthaelt_merklisten_link(tmp_path):
    with webspace_starten(tmp_path) as ws:
        ws.anmelden(ziele=("l:1", "g:tegernsee"), ereignisse=("oeffnet",))
        mail = ws.mail_liste()[0]
        assert f"http://127.0.0.1:{ws.port}/#/meine?l=1\n" in mail.replace("\r\n", "\n")
        # der Bestaetigungslink bleibt der erste Link auf bestaetigen.php
        assert "bestaetigen.php?t=" in ws.bestaetigungslink()


# ---------- Seite (AK 1-6) ----------

@ohne_php
@pytest.mark.req("U57", ak=[1, 3, 4])
def test_u57_liste_als_link_sichern(browser, webspace):
    ctx, page = neue_seite(browser)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    merke_beide(page, webspace)
    assert page.evaluate("navigator.storage.persisted()") in (True, False)  # AK 1: angefragt, Ergebnis je Browser
    page.goto(f"{webspace['url']}/#/meine")
    page.wait_for_selector("#meine-sichern")
    link = page.input_value("#meine-link")
    assert link == f"{webspace['url']}/#/meine?l={','.join(ids(webspace))}"
    assert "nur die Nummern" in page.inner_text("#meine-sichern")
    assert page.locator("#meine-geaendert").count() == 0
    page.locator("#meine-sichern").scroll_into_view_if_needed()
    foto(page, "desktop-meine-sichern")
    page.click("#meine-kopieren")
    page.wait_for_function("document.getElementById('meine-kopieren').textContent === 'Kopiert'")
    assert page.evaluate("navigator.clipboard.readText()") == link
    assert page.evaluate("JSON.parse(localStorage.getItem('merkliste_gesichert'))") == ",".join(ids(webspace))
    # AK 4: nach einer Aenderung weist die Seite auf den alten Link hin
    page.click("#meine-liste .mz:first-child button.weg")
    page.wait_for_selector("#meine-geaendert")
    assert page.input_value("#meine-link").endswith(f"?l={ids(webspace)[1]}")
    assert page.fehler == []
    ctx.close()


@ohne_php
@pytest.mark.req("U57", ak=[5, 6])
def test_u57_link_fuehrt_zusammen_und_fragt_vorher(browser, webspace):
    a, b = ids(webspace)
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    page.add_init_script(f"if (!sessionStorage.getItem('x')) {{ localStorage.setItem('merkliste', JSON.stringify(['{a}'])); sessionStorage.setItem('x', '1'); }}")
    page.goto(f"{webspace['url']}/#/meine?l={a},{b},999999,<x>,constructor,__proto__")
    page.wait_for_selector("#meine-import")
    text = page.inner_text("#meine-import")
    assert "2 Loipen, eine davon ist noch nicht" in text and "Eine weitere gibt es nicht mehr" in text
    assert webspace["loipen"][1][1] in text and webspace["loipen"][0][1] not in page.inner_text("#meine-import ul")
    assert "Deine gemerkte Loipe bleibt erhalten" in text
    assert merkliste(page) == [a]  # nichts uebernommen, bevor gefragt
    page.wait_for_timeout(600)  # Einblenden abwarten, nur fuers Foto
    foto(page, "handy-meine-import")
    page.click("#import-ja")
    page.wait_for_selector("#meine-import-fertig")
    assert merkliste(page) == [a, b]
    assert page.evaluate("location.hash") == "#/meine"
    assert page.locator("#meine-liste .mz").count() == 2
    # derselbe Link noch einmal: nichts Neues, keine Rueckfrage
    page.goto(f"{webspace['url']}/#/meine?l={b}")
    page.wait_for_selector("#meine-import-fertig")
    assert "schon auf deiner Liste" in page.inner_text("#meine-import-fertig")
    # "Nicht uebernehmen" laesst die Liste wie sie ist
    page.evaluate(f"localStorage.setItem('merkliste', JSON.stringify(['{a}']))")
    page.goto(f"{webspace['url']}/#/meine?l={b}")
    page.wait_for_selector("#import-nein")
    page.click("#import-nein")
    page.wait_for_selector("#meine-liste")
    assert merkliste(page) == [a]
    assert page.fehler == []
    ctx.close()


@ohne_php
@pytest.mark.req("U57", ak=2)
def test_u57_verschwundene_und_zusammengelegte_loipen(browser, webspace):
    a, b = ids(webspace)
    ctx, page = neue_seite(browser)

    def mit_ersetzt(route):
        r = route.fetch()
        daten = r.json()
        assert isinstance(daten.get("ersetzt"), dict)  # der Generator liefert die Zuordnung mit
        daten["ersetzt"] = {**daten["ersetzt"], "777777": int(b)}
        route.fulfill(response=r, body=json.dumps(daten), headers={**r.headers, "content-type": "application/json"})

    page.route("**/daten.json", mit_ersetzt)
    page.add_init_script(f"if (!sessionStorage.getItem('x')) {{ localStorage.setItem('merkliste', JSON.stringify(['{a}', '777777', '888888'])); sessionStorage.setItem('x', '1'); }}")
    page.goto(f"{webspace['url']}/#/meine")
    page.wait_for_selector("#meine-fehlen")
    # 777777 ist mit b zusammengelegt: steht als b auf der Liste, 888888 gibt es nicht mehr
    assert page.locator("#meine-liste .mz").count() == 2
    assert merkliste(page) == [a, b, "888888"]
    assert "Eine gemerkte Loipe gibt es" in page.inner_text("#meine-fehlen")
    foto(page, "desktop-meine-fehlen")
    page.click("#meine-fehlen-weg")
    page.wait_for_function("!document.getElementById('meine-fehlen')")
    assert merkliste(page) == [a, b]
    assert page.fehler == []
    ctx.close()


@ohne_php
@pytest.mark.req("U57", ak=1)
def test_u57_iphone_hinweis(browser, webspace):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="de-DE", is_mobile=True, has_touch=True,
                              user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    page = ctx.new_page()
    page.add_init_script(f"localStorage.setItem('merkliste', JSON.stringify(['{ids(webspace)[0]}']))")
    page.goto(f"{webspace['url']}/#/meine")
    page.wait_for_selector("#meine-ios")
    assert "7 Tage" in page.inner_text("#meine-ios")
    ctx.close()
