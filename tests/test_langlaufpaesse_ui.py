"""D29: Der Langlaufpass steht bei Loipengebuehr auf der Gebiets- und Loipenseite (App und statische Seite).

Die Seite wird mit einer Konfigurationskopie erzeugt, in der das Fixture-Gebiet Kreuth einen Pass bekommt;
die echte config/langlaufpaesse.yaml ist nicht beteiligt. Bildschirmfotos nur mit LOIPEN_SCREENSHOTS.
"""

import shutil
import socket
import subprocess
import time

import pytest
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen import generator
from loipen.konfig import CONFIG_DIR
from loipen.models import Gebiet, Loipe, Quelle
from tests.helpers import lade_alle_fixtures
from tests.test_abo_ui import JETZT, browser, foto, neue_seite  # noqa: F401

playwright = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")

PASS = {"id": "schweizer-langlaufpass", "name": "Schweizer Langlaufpass",
        "gilt": "Saisonpass von Loipen Schweiz, gilt bei den angeschlossenen Loipenorganisationen in der ganzen Schweiz",
        "preis": "CHF 160 pro Saison", "url": "https://www.langlauf.ch/de/langlaufpass", "geprueft_am": "2026-12-24",
        "gebiete": ["kreuth"]}


@pytest.fixture(scope="module")
def seite(engine, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("pass-ui")
    konfig = tmp / "config"
    shutil.copytree(CONFIG_DIR, konfig)
    (konfig / "langlaufpaesse.yaml").write_text(yaml.safe_dump({"paesse": [PASS]}, allow_unicode=True), encoding="utf-8")
    site = tmp / "site"
    with engine.connect() as conn:
        trans = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        lade_alle_fixtures(s, JETZT, mit_wetter=False)
        loipe = s.scalar(select(Loipe).join(Gebiet).join(Quelle, Quelle.id == Loipe.quelle_id)
                         .where(Gebiet.slug == "kreuth", Quelle.key == "tegernsee").order_by(Loipe.id))
        loipe_id = loipe.id
        generator.erzeuge(s, site, JETZT, config_dir=konfig,
                          rechtliches={"name": "Erika Muster", "anschrift": "Weg 1|83700 Ort", "email": "kontakt@example.org"})
        s.close()
        trans.rollback()
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        port = so.getsockname()[1]
    proc = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", str(site)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    yield {"url": f"http://127.0.0.1:{port}", "loipe": loipe_id, "site": site}
    proc.terminate()
    proc.wait(5)


@pytest.mark.req("D29", ak=[2])
@pytest.mark.parametrize("handy", [False, True])
def test_pass_steht_in_der_app_auf_gebiets_und_loipenseite(browser, seite, handy):
    ctx, page = neue_seite(browser, *((390, 800) if handy else (1280, 900)), handy=handy)
    name = "handy" if handy else "desk"
    page.goto(f"{seite['url']}/#/gebiet/kreuth")
    page.wait_for_selector("#gebuehr")
    assert "Langlaufpass: Schweizer Langlaufpass" in page.locator("#gebuehr").inner_text()
    page.locator("#gebuehr .gtog").click()
    pane = page.locator("#gpane")
    assert "CHF 160 pro Saison" in pane.inner_text()
    assert pane.locator("a[href='https://www.langlauf.ch/de/langlaufpass']").count() == 1
    assert "geprüft am 24.12.2026" in pane.inner_text()
    pane.scroll_into_view_if_needed()
    foto(page, f"gebiet-{name}")
    page.goto(f"{seite['url']}/#/loipe/{seite['loipe']}")
    page.wait_for_selector("#gebuehr")
    assert "Langlaufpass: Schweizer Langlaufpass" in page.locator("#gebuehr").inner_text()
    page.locator("#gebuehr .gtog").click()
    page.locator("#gpane").scroll_into_view_if_needed()
    foto(page, f"loipe-{name}")
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("D29", ak=[2])
def test_pass_steht_auf_den_statischen_seiten(seite):
    html = "\n".join(p.read_text(encoding="utf-8") for p in (seite["site"]).rglob("index.html")
                     if "kreuth" in str(p) or "loipe" in str(p))
    assert "Schweizer Langlaufpass" in html and "https://www.langlauf.ch/de/langlaufpass" in html
