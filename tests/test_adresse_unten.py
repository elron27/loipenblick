"""Der Link "Eigene Adresse dieser Loipe" (nur fuer Suchmaschinen/Teilen) steht unauffaellig unten, nicht neben dem Namen."""

import shutil

import pytest

from tests.test_abo_ui import browser, foto, neue_seite, webspace  # noqa: F401

playwright = pytest.importorskip("playwright.sync_api")
ohne_php = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")


@ohne_php
@pytest.mark.req("B17")
@pytest.mark.parametrize("handy,dunkel", [(False, False), (False, True), (True, False), (True, True)])
def test_adresse_link_steht_unten(browser, webspace, handy, dunkel):
    ctx, page = neue_seite(browser, *((390, 800) if handy else (1280, 900)), handy=handy)
    ctx.close()
    ctx = browser.new_context(viewport={"width": 390 if handy else 1280, "height": 800 if handy else 900},
                              color_scheme="dark" if dunkel else "light", is_mobile=handy, has_touch=handy)
    page = ctx.new_page()
    page.goto(f"{webspace['url']}/#/loipe/{webspace['loipe']}")
    page.wait_for_selector("#teilen-adresse")
    link = page.locator("#teilen-adresse")
    assert link.get_attribute("href")
    assert link.inner_text() == "Eigene Adresse dieser Loipe"
    y_link = link.bounding_box()["y"]
    assert y_link > page.locator("h1").bounding_box()["y"] + 200
    # nicht mehr im Absatz mit dem Zustand direkt unter dem Namen
    assert page.locator("h1 + p #teilen-adresse, .titel + p #teilen-adresse").count() == 0
    name = f"{'handy' if handy else 'desk'}-{'dunkel' if dunkel else 'hell'}"
    foto(page, f"nachher-kopf-{name}")
    link.scroll_into_view_if_needed()
    foto(page, f"nachher-unten-{name}")
    ctx.close()
