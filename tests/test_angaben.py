"""Angaben von Besuchern zu Datenluecken, "Weißt du das?" (M14, E-51).

PHP laeuft wie in test_meldungen_php.py auf dem eingebauten PHP-Server, die Oberflaeche im echten Browser.
Mit LOIPEN_SCREENSHOTS=<ordner> entstehen Bildschirmfotos.
"""

import json
import shutil
import time
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from loipen import angaben
from loipen.generator import themen
from loipen.generator.abo import php_array
from loipen.mailabo import uebernimm
from loipen.models import BesucherAngabe
from tests.test_abo_ui import browser, neue_seite  # noqa: F401  (Fixture und Helfer)
from tests.test_meldungen_php import JSON, PASSWORT, webspace_starten
from tests.test_meldungen_ui import foto, webspace  # noqa: F401
from tests.test_meldungen_uebersicht import liste, token, tu

ORT = "47.63210,11.70120"
LUECKEN = {"l:1|rundkurs|": "€|", "l:1|laenge_km|": "€|", f"l:1|parkgebuehr|{ORT}": "€|Parkplatz Süd",
           "l:9|loipengebuehr|": "CHF|"}
mit_php = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")


@pytest.fixture
def ws(tmp_path):
    with webspace_starten(tmp_path, passwort=PASSWORT, stunden=168) as w:
        (w.wurzel / "abo" / "luecken.php").write_text(php_array(LUECKEN))
        yield w


def antworte(ws, von="127.0.0.1", **kw):
    daten = {"ziel": "l:1", "feld": "rundkurs", "ort": "", "wert": "ja", "dauer": "5000", **kw}
    return ws.client(von).post("/abo/angabe.php", data=daten, headers=JSON)


def karten(ws, t):
    return [m for m in liste(ws, t)["meldungen"] if m["sorte"] == "angabe"]


def zeile(**kw):
    return SimpleNamespace(**{"ziel": "l:1", "gebiet": "kreuth", "feld": "rundkurs", "ort": "", "wert": "ja",
                              "bestaetigt_at": datetime(2026, 12, 24, 9, tzinfo=timezone.utc), **kw})


# ---------- Webspace ----------

@mit_php
@pytest.mark.req("M14", ak=[2, 3])
def test_m14_antwort_wartet_auf_den_betreiber(ws):
    assert antworte(ws).json()["ok"] is True
    assert ws.export() == [] and ws.mail_liste() == []  # nichts geht ans NAS, keine Mail
    t = token(ws)
    m = karten(ws, t)[0]
    assert (m["was"], m["name"], m["geprueft"]) == ("Rundkurs: ja", "Ringseeloipe (Tegernsee)", False)
    assert tu(ws, t, "behalten", m["id"], sorte="angabe").json()["meldung"]["geprueft"] is True
    e = ws.export()[0]
    assert {k: e[k] for k in ("typ", "id", "ziel", "gebiet", "feld", "ort", "wert")} == {
        "typ": "angabe_bestaetigt", "id": m["id"], "ziel": "l:1", "gebiet": "tegernsee", "feld": "rundkurs", "ort": "", "wert": "ja"}
    tu(ws, t, "zurueck", m["id"], sorte="angabe")
    tu(ws, t, "loeschen", m["id"], sorte="angabe")  # nie bestaetigt: das NAS erfaehrt nichts davon
    assert [x["typ"] for x in ws.export()] == ["angabe_bestaetigt", "angabe_zurueck"]


@mit_php
@pytest.mark.req("M14", ak=2)
@pytest.mark.parametrize("daten,was", [
    ({"feld": "parkgebuehr", "ort": ORT, "wert": "kostet", "betrag": "3,5"}, "Parkgebühr: 3,50 € pro Tag"),
    ({"feld": "parkgebuehr", "ort": ORT, "wert": "kostet"}, "Parkgebühr: kostet etwas, Betrag unbekannt"),
    ({"feld": "parkgebuehr", "ort": ORT, "wert": "kostenlos", "betrag": "7"}, "Parkgebühr: kostenlos"),
    ({"ziel": "l:9", "feld": "loipengebuehr", "wert": "kostet", "betrag": "12"}, "Loipengebühr im ganzen Gebiet: 12 CHF pro Tag"),
    ({"feld": "laenge_km", "wert": "", "betrag": "7,5"}, "Länge: 7,5 km"),
    ({"feld": "laenge_km", "wert": "", "betrag": "10"}, "Länge: 10 km"),
])
def test_m14_werte(ws, daten, was):
    assert antworte(ws, **daten).status_code == 200
    m = karten(ws, token(ws))[0]
    assert m["was"] == was and m["ort"] == ("Parkplatz Süd" if "ort" in daten else "")


@mit_php
@pytest.mark.req("M14", ak=[2, 5])
def test_m14_nur_feste_antworten_auf_offene_fragen(ws):
    for falsch in ({"wert": "<b>ja</b>"}, {"feld": "schwierigkeit", "wert": "leicht"}, {"ziel": "l:2"}, {"ort": ORT},
                   {"feld": "laenge_km", "betrag": "-3"}, {"feld": "laenge_km", "betrag": "999"}, {"feld": "laenge_km"},
                   {"feld": "parkgebuehr", "ort": ORT, "wert": "kostet", "betrag": "viel"}, {"feld": "parkgebuehr", "ort": "0,0"}):
        assert antworte(ws, **falsch).status_code == 400, falsch
    assert antworte(ws, webseite="x").json()["ok"] and antworte(ws, dauer="20").json()["ok"]  # Bots: Danke, sonst nichts
    assert ws.client().get("/abo/angabe.php").status_code == 405
    assert karten(ws, token(ws)) == []


@mit_php
@pytest.mark.req("M14", ak=[3, 5])
def test_m14_gleiche_antworten_sind_eine_karte_und_viele_werden_gebremst(ws):
    for i in range(15):
        assert antworte(ws, wert="ja" if i else "nein").status_code == 200
    assert antworte(ws).status_code == 429
    assert sorted((m["was"], m["mal"]) for m in karten(ws, token(ws))) == [("Rundkurs: ja", 14), ("Rundkurs: nein", 1)]
    datei = ws.wurzel / "abo" / "daten" / "angaben_besucher.php"
    alt = [json.loads(z) for z in datei.read_text().splitlines()[1:]]
    assert not any("127.0.0" in json.dumps(a) for a in alt)
    datei.write_text("<?php exit; ?>\n" + "".join(json.dumps({**a, "t": time.time() - 31 * 86400}) + "\n" for a in alt))
    ws.export()
    assert len(datei.read_text().splitlines()) == 1  # nach 30 Tagen weg, auch ohne dass jemand die Seite oeffnet


@mit_php
@pytest.mark.req("M14", ak=1)
def test_m14_ohne_betreiber_bereich_aus(tmp_path):
    with webspace_starten(tmp_path) as ws:
        assert antworte(ws).status_code == 404


# ---------- NAS ----------

@pytest.mark.req("M14", ak=4)
def test_m14_nas_uebernimmt_bestaetigte_und_nimmt_zurueck(session):
    gut = {"typ": "angabe_bestaetigt", "id": "a" * 16, "ziel": "l:1", "gebiet": "kreuth", "feld": "parkgebuehr", "ort": ORT,
           "wert": "5.00", "zeit": "2026-12-24T09:00:00+00:00"}
    schlecht = [{**gut, "id": "b" * 16, **x} for x in ({"wert": "5 Euro"}, {"wert": "500.00"}, {"feld": "name"}, {"ort": ""},
                                                       {"feld": "rundkurs"}, {"ort": None}, {"wert": 5}, {"id": "../x"})]
    uebernimm(session, [gut, gut, *schlecht])
    assert [(a.id, a.wert) for a in session.scalars(select(BesucherAngabe))] == [("a" * 16, "5.00")]
    uebernimm(session, [{"typ": "angabe_zurueck", "id": "a" * 16}, {"typ": "angabe_zurueck", "id": "c" * 16}])
    assert session.scalars(select(BesucherAngabe)).all() == []


@pytest.mark.req("M14", ak=4)
def test_m14_fuellt_nur_luecken_und_sagt_woher():
    d = {"id": 1, "rundkurs": None, "schwierigkeit": "mittel", "laenge_km": None, "parken": [
        {"name": "Süd", "lat": 47.6322, "lon": 11.7013, "gebuehr_text": "kostenpflichtig laut OpenStreetMap"},
        {"name": "Nord", "lat": 47.7, "lon": 11.7}, {"name": "Amt", "lat": 47.6321, "lon": 11.7012, "gebuehr_text": "3 €"}]}
    zeilen = [zeile(wert="nein"), zeile(), zeile(feld="schwierigkeit", wert="schwer"), zeile(ziel="l:2", feld="laenge_km", wert="9.00"),
              zeile(feld="parkgebuehr", ort=ORT, wert="5.00"), zeile(feld="loipengebuehr", wert="4.50")]
    angaben.fuelle(d, zeilen, "CH")
    assert d["rundkurs"] is True and d["kern_von"]["rundkurs"]["herkunft"] == "besucher"  # die juengste gilt
    assert d["schwierigkeit"] == "mittel" and d["laenge_km"] is None
    assert [p.get("gebuehr_text") for p in d["parken"]] == ["5 CHF pro Tag (Angabe eines Besuchers)", None, "3 €"]
    osm = {"id": 1, "parken": [{"name": "Süd", "lat": 47.6321, "lon": 11.7012, "gebuehr_text": "kostenpflichtig laut OpenStreetMap"}]}
    angaben.fuelle(osm, [zeile(feld="parkgebuehr", ort=ORT, wert="kostenlos")], "DE")  # widerspricht der Quelle
    assert osm["parken"][0]["gebuehr_text"] == "kostenpflichtig laut OpenStreetMap"
    leer = {"eur": None, "text": None, "url": None}
    g = angaben.loipengebuehr(leer, zeilen, "AT")
    assert (g["eur"], g["wort"], g["kurz"]) == (4.5, "ja", "4,50 € pro Tag") and "Besucher" in g["text"]
    assert angaben.loipengebuehr(leer, zeilen, "CH")["eur"] is None  # Franken nie als Euro
    assert angaben.loipengebuehr({**leer, "text": "Tageskarte 5 €"}, zeilen, "AT")["text"] == "Tageskarte 5 €"


@pytest.mark.req("M14", ak=4)
def test_m14_themenseiten_zaehlen_keine_besucher():
    besucher = {"id": 1, "name": "A", "nachtloipe": True, "felder_von": {"nachtloipe": {"art": "besucher"}}}
    assert not themen._beleuchtet(besucher) and themen._beleuchtet({**besucher, "felder_von": {}})
    g = {"slug": "x", "name": "X", "loipen": [], "loipengebuehr": angaben.loipengebuehr({}, [zeile(feld="loipengebuehr", wert="kostenlos")], "DE")}
    assert g["loipengebuehr"]["eur"] == 0 and g["loipengebuehr"]["art"] == "besucher"


@pytest.mark.req("M14", ak=1)
def test_m14_fragt_nur_nach_luecken():
    def loipe(i, **kw):
        return {"id": i, "schwierigkeit": "leicht", "technik": "beides", "rundkurs": True, "nachtloipe": False, "laenge_km": 3.0, **kw}
    voll, luecke = loipe(1), loipe(2, rundkurs=None, parken=[{"name": "P1", "lat": 47.6321, "lon": 11.7012}])
    netz, fremd = loipe(3, rundkurs=None, loipennetz=True), loipe(4, rundkurs=None)
    regionen = {"r": {"region": {"land": "DE"}, "gebiete": [
        {"loipengebuehr": {"eur": 0, "text": None}, "loipen": [voll, luecke, netz, fremd]}]}}
    assert angaben.fragen(regionen, {"l:1": "", "l:2": "", "l:3": ""}) == {
        "l:2|rundkurs|": "€|", f"l:2|parkgebuehr|{ORT}": "€|P1"}
    assert luecke["fragen"] == ["rundkurs"] and luecke["parken"][0]["frage"] == ORT
    assert not [l for l in (voll, netz, fremd) if "fragen" in l]


# ---------- Oberflaeche ----------

def loipe_mit_luecken(webspace):
    index = json.loads((webspace["site"] / "daten.json").read_text())
    alle = [l for r in index["regionen"] for g in json.loads((webspace["site"] / r["datei"]).read_text())["gebiete"] for l in g["loipen"]]
    return max((l for l in alle if any(p.get("frage") for p in l.get("parken") or [])), key=lambda l: len(l.get("fragen") or []))


@mit_php
@pytest.mark.req("M14", ak=[1, 6])
@pytest.mark.parametrize("breite", [360, 390, 1280])
def test_m14_vom_link_bis_zur_karte_des_betreibers(browser, webspace, breite):
    l = loipe_mit_luecken(webspace)
    for f in (webspace["site"] / "abo" / "daten").glob("*.php"):
        f.unlink()
    ctx, page = neue_seite(browser, breite, 844 if breite < 500 else 900, handy=breite < 500)
    page.goto(f"{webspace['url']}/#/loipe/{l['id']}")
    page.wait_for_selector("[data-wissen]")
    assert page.locator("#wissen").count() == 0  # nichts geht von selbst auf
    foto(page, f"wissen-{breite}-zu")
    link = page.locator(".kv [data-wissen]").first
    link.click()
    kasten = page.locator("#wissen")
    assert kasten.locator("form").count() == 1 and link.get_attribute("aria-expanded") == "true"
    foto(page, f"wissen-{breite}-offen")
    link.click()
    assert page.locator("#wissen").count() == 0
    page.locator("[data-wissen=parkgebuehr]").first.click()
    if kasten.locator("label", has_text="kostet etwas").count():  # sonst fehlt nur der Betrag, OSM nennt "kostenpflichtig"
        assert not kasten.locator("input[name=betrag]").is_visible()
        kasten.locator("label", has_text="kostet etwas").click()
    kasten.locator("input[name=betrag]").fill("4,50")
    foto(page, f"wissen-{breite}-parken")
    assert page.evaluate("document.documentElement.scrollWidth") <= breite
    page.wait_for_timeout(1100)
    kasten.locator("button[type=submit]").click()
    page.wait_for_selector("#wissen .antwort.gut")
    foto(page, f"wissen-{breite}-danke")
    page.goto(f"{webspace['url']}/abo/pruefen.php")
    page.fill("input[name=passwort]", PASSWORT)
    page.click("button[type=submit]")
    page.locator("#karte", has_text="Parkgebühr: 4,50 € pro Tag").wait_for()
    foto(page, f"wissen-{breite}-betreiber")
    assert page.evaluate("document.documentElement.scrollWidth") <= breite
    assert page.fehler == []
    ctx.close()
