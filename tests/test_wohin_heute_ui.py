"""Alter und Herkunft des Zustands (U58) und "Wohin heute?" mit Umschalter und Vergleich (U59), 24.12.2026."""

import re

import pytest

from tests.test_gui_durchgang import oeffne  # noqa: F401  (Fixture)
from tests.test_website_ui import JETZT, basis, browser  # noqa: F401  (Fixtures)

# Hilfen im Browser: Zeitpunkt vor n Tagen um 7:12 Uhr, Loipe und Ort mit Vorgaben
JS = """
  const vor = (n, h = 7, m = 12) => { const d = new Date(); d.setDate(d.getDate() - n); d.setHours(h, m, 0, 0);
    const z = x => String(x).padStart(2, '0'); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}T${z(h)}:${z(m)}:00`; };
  const loipe = x => Object.assign({quelle: {name: 'Tourismusverband Testtal (Loipenbericht)'}, abgerufen: vor(0, 0, 5), quelle_stand: null}, x);
  const o = {lat: 47.5, lon: 12};
  let nr = 0;
  const ort = (slug, km, loipen, schnee) => { const g = {slug, name: slug, lat: 47.5 + km / 111.2, lon: 12, schnee: schnee || null};
    g.loipen = loipen.map(l => loipe(Object.assign({id: ++nr, name: slug + nr, status: 'offen', laenge_km: 8, gebiet: g}, l))); return g; };
  const wahl = (...orte) => LB.empfehlung(o, orte.flatMap(g => g.loipen)).drei.map(l => l.gebiet.slug);
"""


def js(seite, ausdruck):
    return seite.evaluate("() => {" + JS + "return " + ausdruck + ";}")


@pytest.mark.req("U58", ak=[1, 2, 3])
def test_meldung_nennt_die_zeit_der_quelle_nicht_die_des_abrufs(oeffne):  # noqa: F811
    p = oeffne("#/")
    m = "__LB_meldung(loipe({%s}))"
    assert js(p, m % "quelle_stand: vor(0)") == {"art": "frisch", "kurz": "heute 7:12 Uhr", "text": "heute 7:12 Uhr gemeldet", "von": "TVB Testtal"}
    assert js(p, m % "quelle_stand: vor(1, 18, 0)")["kurz"] == "gestern 18 Uhr"
    assert js(p, m % "quelle_stand: vor(1, 0, 0)")["kurz"] == "gestern"  # Mitternacht: die Quelle nennt nur den Tag
    alt = js(p, m % "quelle_stand: vor(5)")  # eben erst abgerufen, trotzdem alt
    assert (alt["art"], alt["kurz"], alt["text"]) == ("alt", "vor 5 Tagen", "seit 5 Tagen nichts Neues")
    ohne = js(p, m % "")
    assert ohne["art"] == "ohne" and re.fullmatch(r"nennt keine Uhrzeit, geprüft heute 0:05 Uhr", ohne["text"])
    assert js(p, m % "abgerufen: vor(3)")["text"] == "seit 3 Tagen nicht erreichbar"
    assert js(p, m % "ohne_zustand: true")["art"] == "keine"
    assert js(p, m % "ohne_meldung: ['x']")["art"] == "keine"
    assert js(p, m % "zustand_von: 'Zweitquelle', quelle_stand: vor(0)")["von"] == "Zweitquelle"


@pytest.mark.req("U58", ak=[2, 4])
def test_alte_meldung_faellt_in_liste_tabelle_und_loipenseite_auf(oeffne):  # noqa: F811
    p = oeffne("#/")
    idx = p.evaluate("""() => { const l = LB.S.loipen.find(l => l.status === 'offen' && !l.sonder && !l.unplausibel);
      l.quelle_stand = new Date(Date.now() - 6 * 864e5).toISOString(); l.ohne_datum = false; l.name = 'Altmeldung'; return l.id; }""")
    p.evaluate("location.hash = '#/loipen?v=tabelle&text=Altmeldung'")
    p.wait_for_selector("table.ltab .mt.m-alt")
    assert p.locator("table.ltab .mt.m-alt").inner_text() == "vor 6 Tagen"
    p.set_viewport_size({"width": 390, "height": 844})
    p.evaluate("location.hash = '#/loipen?text=Altmeldung&x=1'")
    p.wait_for_selector(".lp .schild.m-alt")
    assert p.locator(".lp .schild i").inner_text() == "vor 6 Tagen"
    farbe = "e => getComputedStyle(e).backgroundColor"
    assert p.locator(".lp .schild i").evaluate(farbe) == p.evaluate(
        "() => { const e = document.createElement('i'); e.style.background = 'var(--mid-bg)'; document.body.append(e); const f = getComputedStyle(e).backgroundColor; e.remove(); return f; }")
    p.evaluate(f"location.hash = '#/loipe/{idx}'")
    p.wait_for_selector("#stand-zeile")
    assert "seit 6 Tagen nichts Neues" in p.locator("#stand-zeile").inner_text()


@pytest.mark.req("U58", ak=5)
def test_sortierung_stand_nach_meldung_der_quelle(oeffne):  # noqa: F811
    p = oeffne("#/loipen?v=tabelle&sort=stand&demo=1", vorher=lambda s: s.clock.set_fixed_time(JETZT))
    p.wait_for_selector("table.ltab tbody tr")
    werte = p.locator("table.ltab .mt").all_inner_texts()
    ohne = [t in ("ohne Uhrzeit", "keine Meldung") for t in werte]
    assert not ohne[0] and ohne == sorted(ohne), werte[:20]


@pytest.mark.req("U34", ak=2)
@pytest.mark.req("U59", ak=1)
def test_wahl_nach_anfahrt_laenge_und_neuschnee(oeffne):  # noqa: F811
    p = oeffne("#/")
    # eine 1-km-Uebungsrunde nebenan verliert gegen eine lange Loipe etwas weiter weg
    assert js(p, "wahl(ort('kurz', 11, [{laenge_km: 1}]), ort('lang', 17, [{laenge_km: 9}]), ort('fern', 60, [{}]))")[0] == "lang"
    # Neuschnee spart Anfahrt, aber hoechstens 15 km
    assert js(p, "wahl(ort('nah', 20, [{}]), ort('neu', 30, [{}], {neuschnee_48h_cm: 12, schneehoehe_cm: 40}))")[0] == "neu"
    assert js(p, "wahl(ort('nah', 20, [{}]), ort('neu', 40, [{}], {neuschnee_48h_cm: 60, schneehoehe_cm: 90}))")[0] == "nah"
    # je Ort nur eine Loipe, hoechstens drei Orte
    assert js(p, "wahl(ort('a', 5, [{}, {}, {}]), ort('b', 9, [{}]), ort('c', 12, [{}]), ort('d', 15, [{}]))") == ["a", "b", "c"]


@pytest.mark.req("U59", ak=2)
def test_alte_und_schwach_belegte_meldungen_stehen_hinten(oeffne):  # noqa: F811
    p = oeffne("#/")
    assert js(p, "wahl(ort('alt', 10, [{quelle_stand: vor(12)}]), ort('neu', 30, [{quelle_stand: vor(0)}]))") == ["neu", "alt"]
    # ohne Uhrzeit und fast kein Schnee an der Station: nur, wenn es sonst keine drei Orte gibt
    duenn = "ort('duenn', 5, [{}], {schneehoehe_cm: 1})"
    assert js(p, f"wahl({duenn}, ort('b', 9, [{{}}]), ort('c', 12, [{{}}]), ort('d', 15, [{{}}]))") == ["b", "c", "d"]
    assert "duenn" in js(p, f"wahl({duenn}, ort('b', 9, [{{}}]))")


@pytest.mark.req("U34", ak=2)
def test_eingeschraenkte_vorn_nur_wenn_im_umkreis_nichts_offen_ist(oeffne):  # noqa: F811
    p = oeffne("#/")
    e = "ort('eng', 2, [{status: 'eingeschraenkt'}])"
    assert js(p, f"wahl({e}, ort('offen', 45, [{{}}]))") == ["offen", "eng"]
    assert js(p, f"wahl({e}, ort('fern', 90, [{{}}]))")[0] == "eng"


@pytest.mark.req("U59", ak=[3, 4])
@pytest.mark.parametrize("handy", [False, True])
def test_umschalter_wechselt_ort_und_vergleich_steht_unter_dem_wetter(oeffne, handy):  # noqa: F811
    p = oeffne("#/?demo=1", handy=handy)
    knoepfe = p.locator(".wohin button")
    assert knoepfe.count() == 3
    assert knoepfe.locator("em").all_inner_texts()[0] in ("Bester Ort heute", "Nächster offener Ort")
    assert knoepfe.first.get_attribute("aria-pressed") == "true"
    orte = knoepfe.locator("b").all_inner_texts()
    assert p.locator(".vgl thead th").all_inner_texts() == orte
    for i, name in enumerate(orte):
        knoepfe.nth(i).click()
        assert p.locator(".sky h1").inner_text() == name  # Himmel, Tal und Angaben wechseln gemeinsam
        assert p.locator(".wohin [aria-pressed=true]").count() == 1
        slug = p.locator(".wohin [aria-pressed=true]").get_attribute("data-ort")
        assert p.locator("#ortpanel").get_attribute("data-ort") == slug
        assert p.locator(".sky a[aria-pressed=true]").get_attribute("data-ort") == slug
        assert p.evaluate("document.activeElement.closest('.wohin') !== null")  # Fokus bleibt im Umschalter
    assert min(k.bounding_box()["height"] for k in knoepfe.all()) >= 44
    lage = {s: p.locator(s).first.bounding_box()["y"] for s in (".sky", ".wohin", "#ortpanel", ".wx", ".vgl", ".cards")}
    assert list(lage) == sorted(lage, key=lage.get), lage
    assert p.locator(".vgl tbody th").all_inner_texts() == ["Entfernung", "Neuschnee in 48 Std.", "Schneehöhe", "Längste offene Loipe", "Gemeldet"]
    assert p.evaluate("document.documentElement.scrollWidth === innerWidth")


@pytest.mark.req("U59", ak=[3, 4])
def test_ohne_ort_kein_umschalter_und_kein_vergleich(oeffne):  # noqa: F811
    p = oeffne("#/", ort=False)
    assert p.locator(".wohin").count() == 0 and p.locator(".vgl").count() == 0
