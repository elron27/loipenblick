"""B24: Die Seite laeuft mit ihrer echten Content-Security-Policy, und die haelt fremde Skripte auf."""

import pytest

from tests.test_website_ui import basis, browser  # noqa: F401

pytestmark = pytest.mark.req("B24")
WEGE = ["#/", "#/karte", "#/loipen", "#/statistik", "#/meine", "#/abdeckung", "hinweise.html", "datenschutz.html", "gebiete/", "entstehung/", "ohne-status/", "entdecken/"]  # entdecken zuletzt: dort steht der Link zur Themenseite


@pytest.fixture
def seite(browser, basis):  # noqa: F811
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="de-DE", bypass_csp=False)
    page = ctx.new_page()
    page.verstoesse = []
    page.on("console", lambda m: page.verstoesse.append(m.text) if "Content Security Policy" in m.text else None)
    yield page
    ctx.close()


def test_b24_kein_verstoss_auf_den_seiten_der_app(seite, basis):  # noqa: F811
    for weg in WEGE:
        antwort = seite.goto(f"{basis}/{weg}")
        assert antwort is None or antwort.ok, weg
        seite.wait_for_selector("#view h1, #view h2")
        seite.wait_for_load_state("networkidle")
    thema = seite.locator('#view a[href*="themen/"]').first.get_attribute("href")  # Themenseite mit Bild und Balken
    seite.goto(f"{basis}/{thema.lstrip('./')}")
    seite.wait_for_selector("#view h1")
    seite.wait_for_load_state("networkidle")
    seite.goto(f"{basis}/#/loipen")
    seite.locator('#view a[href*="loipe/"], #view a[href^="./"]').first.wait_for()
    links = seite.eval_on_selector_all("#view a[href]", "l => l.map(a => a.href)")
    loipe = next(x for x in links if x.startswith(str(basis)) and "loipen" not in x)
    seite.goto(loipe)
    seite.wait_for_selector("#view h1")
    seite.wait_for_load_state("networkidle")
    assert seite.verstoesse == []


def test_b24_eingeschleustes_skript_laeuft_nicht(seite, basis):  # noqa: F811
    seite.goto(f"{basis}/#/")
    seite.wait_for_selector("#view > *")
    seite.evaluate("""() => {
        document.getElementById('view').insertAdjacentHTML('beforeend', '<img src="data:," onerror="window.boese = 1">');
        const s = document.createElement('script'); s.textContent = 'window.boese = 2'; document.head.appendChild(s);
    }""")
    seite.wait_for_timeout(300)
    assert seite.evaluate("window.boese === undefined") and seite.verstoesse
