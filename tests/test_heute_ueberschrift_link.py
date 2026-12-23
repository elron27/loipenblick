"""Startseite: die Ueberschrift fuehrt zum Ort, jede genannte Loipe direkt zur Loipe (U42 AK 1)."""

import pytest

from tests.test_website_ui import basis, browser, seite  # noqa: F401  (Fixtures)


@pytest.mark.req("U42", ak=1)
def test_ueberschrift_fuehrt_zum_ort_und_die_loipe_zur_loipe(seite):
    seite.open("#/?ort=Kufstein&demo=1")  # ohne gewaehlten Ort fragt die Startseite zuerst nach dem Ort
    loipe = seite.locator("#reco-link").get_attribute("data-h")
    assert loipe.startswith("#/loipe/")
    link = seite.locator("h1 a")
    assert link.count() == 1
    ziel = seite.locator("#ortpanel a.btn.prim").get_attribute("data-h")
    assert link.get_attribute("data-h") == ziel
    box = link.bounding_box()
    assert box["height"] >= 44  # Tippflaeche
    link.focus()
    assert seite.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none"
    link.click()
    seite.wait_for_function("z => location.hash === z", arg=ziel)
    seite.go_back()
    seite.locator("#reco-link").click()
    seite.wait_for_function("z => location.hash === z", arg=loipe)


@pytest.mark.req("U42", ak=1)
def test_rohkuerzel_und_lange_ortsnamen_in_der_kopfzeile(seite):
    seite.open("#/")
    seite.evaluate("localStorage.setItem('ort', JSON.stringify({name: 'Mein Standort · bei Flintsbach am Inn (Loipennetz aus OpenStreetMap)', lat: 47.7, lon: 12.1, art: 'ort'}))")
    seite.reload(); seite.wait_for_selector("#view > *")
    assert "(" not in seite.locator("#ort").inner_text() and "(" not in seite.locator(".eyebrow").inner_text()
    assert "Mein Standort" not in seite.locator(".eyebrow").inner_text()
    # Suchfeld bleibt neben dem Standortknopf erhalten und wird nicht von ihm ueberdeckt
    q, o = seite.locator("#q").bounding_box(), seite.locator("#ort").bounding_box()
    assert q["width"] >= 140 and q["x"] + q["width"] <= o["x"] + 1
