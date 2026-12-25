"""Versteckte Mitmach-Seite (E-47, D28 AK 1 und 3): offene Felder, Passwortschutz, Eingaben mit Quelle, Handschicht, Nachpruefung.

PHP-Tests laufen mit dem eingebauten Webserver von PHP (uebersprungen ohne PHP, der GitHub-Runner hat PHP).
Nichts davon ruft das Netz auf; Seitenabrufe der Nachpruefung sind eingespielte Texte.
"""

import json
import shutil
import socket
import subprocess
import time
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
import yaml

from loipen import generator
from loipen.generator import mithilfe as vorlage
from loipen.generator import zaehler
from loipen.konfig import parkplaetze_ueberlagern
from loipen.loipenfelder import ergaenze, lade
from loipen.mithilfe import (HAND_DATEI, ziele, bericht, fundstellen, offene_gebiete, pruefe_eintrag, quellen_der_handschicht,
                             uebernehmen, vergleiche)
from loipen.pflichtfelder import unbekannte
from loipen.upload import freigegeben
from tests.helpers import lade_alle_fixtures

ohne_php = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")
JETZT = datetime(2026, 12, 10, 8, 0, tzinfo=ZoneInfo("Europe/Berlin"))
PASSWORT = "langes-test-passwort"
URL = "https://www.beispiel-tal.example/langlaufen"


def loipe(i, name, **kw):
    return {"id": i, "name": name, "laenge_km": None, "schwierigkeit": "unbekannt", "technik": "unbekannt",
            "nachtloipe": None, "rundkurs": None, "status": "geschlossen", "status_klassisch": None,
            "status_skating": None, "gespurt_km": None, "parken": [], "quelle": {"url": URL + f"/{i}"}, **kw}


def regionen():
    ohne_gebuehr = [{"name": "Parkplatz Mitte", "lat": 47.0, "lon": 11.0, "gebuehr_eur_tag": None, "gebuehr_text": None}]
    voll = dict(laenge_km=4.0, schwierigkeit="leicht", technik="beides", nachtloipe=False, rundkurs=True,
                parken=[{"name": "P", "lat": 47.0, "lon": 11.0, "gebuehr_eur_tag": 0.0, "gebuehr_text": "kostenlos"}])
    return {"tal": {"region": {"slug": "tal", "name": "Tal", "land": "DE", "bundesland": "Bayern"}, "gebiete": [
        {"slug": "klein", "name": "Kleinort", "tourist_url": URL, "loipen": [loipe(1, "Runde A", parken=ohne_gebuehr)]},
        {"slug": "gross", "name": "Grossort", "tourist_url": URL, "loipen": [
            loipe(2, "Runde B", parken=ohne_gebuehr), loipe(3, "Runde C"), loipe(4, "Fertig", **voll)]},
        {"slug": "fertig", "name": "Fertigort", "tourist_url": URL, "loipen": [loipe(5, "Alles da", **voll)]},
    ]}}


SCHLUESSEL = {1: ("quelle-a", "a-runde"), 2: ("quelle-a", "b"), 3: ("quelle-a", "c"), 4: ("quelle-a", "d"), 5: ("quelle-a", "e")}


# ---------- Liste der offenen Felder ----------

@pytest.mark.req("D28", ak=1)
def test_offene_felder_je_gebiet_meistbesuchte_zuerst():
    karten = offene_gebiete(regionen(), SCHLUESSEL)
    assert [k["slug"] for k in karten] == ["gross", "klein"]  # "fertig" hat nichts offen, mehr offene Loipen zuerst
    # mit Rangliste gewinnt die Reihenfolge der meistbesuchten
    assert [k["slug"] for k in offene_gebiete(regionen(), SCHLUESSEL, ["klein"])] == ["klein", "gross"]
    gross = karten[0]
    assert gross["parkplaetze"] == ["Parkplatz Mitte"] and gross["ohne_parkplatz"] == 1
    assert [l["id"] for l in gross["loipen"]] == [2, 3]
    assert set(gross["loipen"][0]["fehlt"]) == {"laenge_km", "schwierigkeit", "technik", "nachtloipe", "rundkurs"}
    assert gross["loipen"][0]["qk"] == "quelle-a" and gross["loipen"][0]["sk"] == "b"
    assert "gespurt" not in json.dumps(karten)  # Tageswerte der Quelle werden nie abgefragt


# ---------- Pruefung der Eintraege ----------

def eintrag(**kw):
    return {"id": "x1", "art": "loipe", "gebiet": "gross", "feld": "schwierigkeit", "wert": "mittel", "quelle": URL,
            "quelle_url": URL, "geprueft_am": "2026-12-10", "quelle_key": "quelle-a", "source_key": "b",
            "loipe_id": 2, "loipe_name": "Runde B", **kw}


@pytest.mark.req("D28", ak=3)
def test_eintrag_braucht_quelle_wert_und_datum():
    assert pruefe_eintrag(eintrag()) == []
    assert "Quelle fehlt" in pruefe_eintrag(eintrag(quelle=" "))
    assert any("nicht erlaubt" in f for f in pruefe_eintrag(eintrag(wert="sehr schwer")))
    assert pruefe_eintrag(eintrag(feld="laenge_km", wert=4.5)) == []
    assert pruefe_eintrag(eintrag(feld="laenge_km", wert=450))
    assert pruefe_eintrag(eintrag(feld="rundkurs", wert=True)) == []
    assert pruefe_eintrag(eintrag(feld="gespurt", wert="ja"))  # Tageswerte sind keine Handangabe
    assert pruefe_eintrag(eintrag(geprueft_am=""))
    # "Quelle nennt nichts" ist nur mit Link belegbar, ein Telefonat reicht dafuer nicht
    assert pruefe_eintrag(eintrag(wert="keine_angabe", quelle="Telefonat", quelle_url=None))
    assert pruefe_eintrag(eintrag(wert="keine_angabe")) == []
    park = {"art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": "Telefonat Tourist-Info",
            "quelle_url": None, "geprueft_am": "2026-12-10", "wert": {"name": "P1", "gebuehr_text": "kostenlos", "gebuehr_eur_tag": 0}}
    assert pruefe_eintrag(park) == []
    assert pruefe_eintrag({**park, "wert": {"name": "P1"}})


# ---------- Handschicht ----------

@pytest.mark.req("D28", ak=3)
def test_export_wird_handschicht_mit_beleg_je_feld(tmp_path):
    ziel = tmp_path / "loipenfelder" / HAND_DATEI
    ziel.parent.mkdir()
    eintraege = [
        eintrag(),
        eintrag(id="x2", feld="technik", wert="skating", quelle="Telefonat Tourist-Info", quelle_url=None),
        eintrag(id="x3", art="gebiet", feld="nachtloipe", wert=False, loipe_id=None),
        eintrag(id="x4", feld="rundkurs", wert="keine_angabe"),
        {"id": "x5", "art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": URL, "quelle_url": URL,
         "geprueft_am": "2026-12-10", "wert": {"name": "Parkplatz Mitte", "gebuehr_text": "Tagesticket 8 €", "gebuehr_eur_tag": 8.0}},
        eintrag(id="x6", wert="extrem"),  # ungueltig
    ]
    erg = uebernehmen(eintraege, ziel)
    assert erg["uebernommen"] == 5 and erg["abgelehnt"][0]["id"] == "x6"
    d = yaml.safe_load(ziel.read_text(encoding="utf-8"))
    b = d["quellen"]["quelle-a"]["b"]
    assert b["schwierigkeit"] == "mittel" and b["technik"] == "skating" and b["keine_angabe"] == ["rundkurs"]
    assert b["belege"]["schwierigkeit"] == {"geprueft_am": "2026-12-10", "url": URL}
    assert b["belege"]["technik"] == {"geprueft_am": "2026-12-10", "hinweis": "Telefonat Tourist-Info"}  # Freitext ohne Link
    assert d["gebiete"]["gross"]["nachtloipe"] is False
    assert d["parkplaetze"]["gross"][0]["gebuehr_eur_tag"] == 8.0 and d["parkplaetze"]["gross"][0]["url"] == URL
    # zweiter Durchlauf: derselbe Stand, spaetere Angabe gewinnt, "nichts" hebt den Wert auf
    uebernehmen([eintrag(id="x7", wert="schwer", erfasst="2026-12-11"), eintrag(id="x8", feld="technik", wert="keine_angabe", erfasst="2026-12-11")], ziel)
    b = yaml.safe_load(ziel.read_text(encoding="utf-8"))["quellen"]["quelle-a"]["b"]
    assert b["schwierigkeit"] == "schwer" and "technik" not in b and set(b["keine_angabe"]) == {"rundkurs", "technik"}


@pytest.mark.req("D28", ak=3)
def test_handschicht_fuellt_luecken_und_nennt_quelle_je_feld(tmp_path):
    verz = tmp_path / "loipenfelder"
    verz.mkdir()
    uebernehmen([eintrag(), eintrag(id="x2", feld="technik", wert="skating", quelle="Telefonat Tourist-Info", quelle_url=None),
                 eintrag(id="x3", feld="rundkurs", wert="keine_angabe")], verz / HAND_DATEI)
    hand = lade(tmp_path)
    d = loipe(2, "Runde B")
    ergaenze(d, "quelle-a", "b", None, hand, "gross")
    assert d["schwierigkeit"] == "mittel" and d["technik"] == "skating"
    assert d["felder_von"]["schwierigkeit"] == {"art": "hand", "url": URL, "geprueft_am": "2026-12-10"}
    assert d["felder_von"]["technik"]["hinweis"] == "Telefonat Tourist-Info" and "url" not in d["felder_von"]["technik"]
    assert d["keine_angabe"]["rundkurs"] == {"url": URL, "geprueft_am": "2026-12-10"}
    assert "rundkurs" not in unbekannte({**d, "parken": []})
    # was die Quelle selbst liefert, gilt weiter
    d2 = loipe(2, "Runde B", schwierigkeit="leicht")
    ergaenze(d2, "quelle-a", "b", None, hand, "gross")
    assert d2["schwierigkeit"] == "leicht" and "schwierigkeit" not in d2["felder_von"]


@pytest.mark.req("D28", ak=3)
def test_parkplatz_gebuehr_ueberlagert_gebiete_yaml_ohne_sie_zu_aendern(tmp_path):
    verz = tmp_path / "loipenfelder"
    verz.mkdir()
    uebernehmen([
        {"id": "p1", "art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": URL, "quelle_url": URL, "geprueft_am": "2026-12-10",
         "wert": {"name": "Parkplatz Mitte", "gebuehr_text": "Tagesticket 8 €", "gebuehr_eur_tag": 8.0}},
        {"id": "p2", "art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": "Ortstermin", "quelle_url": None, "geprueft_am": "2026-12-10",
         "wert": {"name": "Parkplatz Neu", "lat": 47.01, "lon": 11.02, "gebuehr_text": "kostenlos", "gebuehr_eur_tag": 0}},
        {"id": "p3", "art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": URL, "quelle_url": URL, "geprueft_am": "2026-12-10",
         "wert": {"name": "Ohne Koordinate", "gebuehr_text": "5 €"}},
    ], verz / HAND_DATEI)
    gebiete = {"gebiete": [{"slug": "gross", "parkplaetze_ohne_koordinate": [{"name": "Parkplatz Mitte", "gebuehr_text": "unbekannt"}]}]}
    parkplaetze_ueberlagern(gebiete, tmp_path)
    g = gebiete["gebiete"][0]
    assert [p["name"] for p in g["parkplaetze"]] == ["Parkplatz Neu"]
    neu = g["parkplaetze"][0]
    assert neu["lat"] == 47.01 and neu["gebuehr_eur_tag"] == 0.0 and neu["koordinate_geschaetzt"] is False
    ohne = {p["name"]: p for p in g["parkplaetze_ohne_koordinate"]}
    assert ohne["Parkplatz Mitte"]["gebuehr_text"] == "Tagesticket 8 €" and ohne["Parkplatz Mitte"]["url"] == URL
    assert ohne["Ohne Koordinate"]["gebuehr_text"] == "5 €"
    # ein Parkplatz mit Name, aber ohne Koordinate, lehrt die Loipe die Gebuehr ueber lade() (ergaenze: parken nach Namen)
    hand = lade(tmp_path)
    assert ("parkplaetze", "Parkplatz Mitte") not in hand  # gebiete.yaml fehlt in tmp_path: nichts zu ueberlagern


# ---------- Nachpruefung der Quellen ----------

SEITE_ALT = "<html><nav>Menue Heute 10.12.</nav><p>Parkplatz Mitte: Tagesticket 8 € (8-18 Uhr)</p><p>Loipe leicht, 4,5 km</p></html>"
SEITE_NEU = "<html><nav>Menue Heute 17.12.</nav><p>Parkplatz Mitte: Tagesticket 10 € (8-18 Uhr)</p><p>Loipe leicht, 4,5 km</p></html>"


@pytest.mark.req("D28", ak=3)
def test_nachpruefung_meldet_geaenderte_fundstellen_nicht_das_menue():
    tag = date(2026, 12, 10)
    erst = vergleiche(URL, None, 200, SEITE_ALT, tag)
    assert erst["befund"] == [] and len(erst["stand"]["zeilen"]) == 2  # Menue und Datum zaehlen nicht
    gleich = vergleiche(URL, erst["stand"], 200, SEITE_ALT.replace("10.12.", "17.12."), date(2026, 12, 17))
    assert gleich["befund"] == []
    neu = vergleiche(URL, erst["stand"], 200, SEITE_NEU, date(2026, 12, 17))
    assert "geändert" in neu["befund"][0]
    assert any(z.startswith("-") and "8 €" in z for z in neu["diff"]) and any(z.startswith("+") and "10 €" in z for z in neu["diff"])
    weg = vergleiche(URL, erst["stand"], 200, "<html>Seite im Umbau</html>", date(2026, 12, 17))
    assert "nennt keine der erwarteten Angaben" in weg["befund"][0]
    tot = vergleiche(URL, erst["stand"], 404, None, date(2026, 12, 17))
    assert "nicht erreichbar (404)" in tot["befund"][0] and tot["stand"]["hash"] == erst["stand"]["hash"]
    assert fundstellen(SEITE_ALT)[0].startswith("Parkplatz Mitte")


@pytest.mark.req("D28", ak=3)
def test_quellen_der_handschicht_und_bericht(tmp_path):
    ziel = tmp_path / HAND_DATEI
    uebernehmen([eintrag(), eintrag(id="x2", feld="technik", wert="skating", quelle="Telefonat", quelle_url=None)], ziel)
    quellen = quellen_der_handschicht(yaml.safe_load(ziel.read_text(encoding="utf-8")))
    assert list(quellen) == [URL]  # Telefonat hat keinen Link, wird nicht abgerufen
    assert quellen[URL][0]["feld"] == "schwierigkeit" and quellen[URL][0]["wert"] == "mittel"
    text = bericht([{"url": URL, "eintraege": quellen[URL], "befund": ["Seite geändert"], "diff": ["-8 €", "+10 €"]}], date(2026, 12, 17))
    assert URL in text and "schwierigkeit = mittel" in text and "```diff" in text
    assert "Kein Befund" in bericht([{"url": URL, "eintraege": [], "befund": [], "diff": []}], date(2026, 12, 17))


# ---------- Erzeugung und Upload ----------

def test_upload_nimmt_skripte_aber_nie_daten():
    for rel in ("mithilfe/api.php", "mithilfe/_kern.php", "mithilfe/index.php", "mithilfe/offen.php",
                "mithilfe/einstellungen.php", "mithilfe/mithilfe.js", "mithilfe/mithilfe.css"):
        assert freigegeben(rel), rel
    for rel in ("mithilfe/daten/eintraege.php", "mithilfe/daten/geheimnis.php", "mithilfe/daten/.sperre"):
        assert not freigegeben(rel), rel


@pytest.mark.req("D28", ak=1)
def test_nur_testseite_und_nur_mit_passwort(session, tmp_path):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    konfig = {"passwort": PASSWORT}
    generator.erzeuge(session, tmp_path / "test", JETZT, mithilfe=konfig)
    t = tmp_path / "test" / "mithilfe"
    for name in ("api.php", "_kern.php", "index.php", "mithilfe.js", "mithilfe.css", "einstellungen.php", "offen.php"):
        assert (t / name).exists(), name
    assert PASSWORT not in (t / "einstellungen.php").read_text() and "passwort_pbkdf2" in (t / "einstellungen.php").read_text()
    assert "RewriteRule ^mithilfe/daten/ - [F]" in (tmp_path / "test" / ".htaccess").read_text()
    assert "Disallow: /" in (tmp_path / "test" / "robots.txt").read_text()
    # offen.php nennt Gebiete mit offenen Feldern und ist reiner Code, kein lesbarer Inhalt fuer den Webserver
    assert (t / "offen.php").read_text().startswith("<?php")
    # Passwort zu kurz, fehlend oder oeffentliche Seite: kein Ordner, ein alter Ordner verschwindet
    for kw, pfad in (({"passwort": "kurz"}, "a"), ({"passwort": None}, "b")):
        generator.erzeuge(session, tmp_path / pfad, JETZT, mithilfe=kw)
        assert not (tmp_path / pfad / "mithilfe").exists()
    generator.erzeuge(session, tmp_path / "oeff", JETZT, oeffentlich=True, mithilfe=konfig)
    assert not (tmp_path / "oeff" / "mithilfe").exists()
    generator.erzeuge(session, tmp_path / "test", JETZT)
    assert not (t).exists()


def test_passwort_pruefung():
    assert not vorlage.passwort_ok(None) and not vorlage.passwort_ok("zu-kurz") and vorlage.passwort_ok(PASSWORT)
    assert zaehler.einstellungen(PASSWORT, "mithilfe:x", False)["passwort_pbkdf2"]


# ---------- PHP auf dem Webspace ----------

@contextmanager
def webspace(tmp_path: Path):
    site = tmp_path / "site"
    ordner = site / "mithilfe"
    shutil.copytree(vorlage.PHP, ordner)
    (ordner / "einstellungen.php").write_bytes(
        zaehler.php_json(zaehler.einstellungen(PASSWORT, "mithilfe:test", False)).encode())
    karten = offene_gebiete(regionen(), SCHLUESSEL)
    (ordner / "offen.php").write_bytes(zaehler.php_json({"stand": "2026-12-10T08:00", "gebiete": karten}).encode())
    (ordner / "ziele.php").write_bytes(zaehler.php_json(ziele(regionen(), SCHLUESSEL)).encode())
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", str(site)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        yield ordner, httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=15)
    finally:
        proc.terminate()
        proc.wait(5)


def api(http, aktion, **daten):
    r = http.post("/mithilfe/api.php", json={"aktion": aktion, **daten})
    return r.status_code, r.json()


def anmelden(http):
    code, j = api(http, "anmelden", passwort=PASSWORT)
    assert code == 200
    return j["token"]


@ohne_php
@pytest.mark.req("D28", ak=3)
def test_ohne_passwort_oder_token_kommt_nichts_heraus(tmp_path):
    with webspace(tmp_path) as (_, http):
        assert http.get("/mithilfe/api.php").status_code == 405
        for aktion in ("liste", "gebiet", "export", "speichern", "loeschen"):
            assert api(http, aktion)[0] == 401, aktion
        assert api(http, "liste", token="123456789012.abc")[0] == 401
        code, j = api(http, "anmelden", passwort="falsch")
        assert code == 403 and "token" not in j
        # Seite selbst: noindex, keine Daten
        r = http.get("/mithilfe/index.php")
        assert "noindex" in r.headers.get("x-robots-tag", "") and "Runde B" not in r.text
        # die Datendateien und offen.php liefern nichts aus
        assert http.get("/mithilfe/offen.php").text.strip() == ""
        assert http.get("/mithilfe/einstellungen.php").text.strip() == ""


@ohne_php
@pytest.mark.req("D28", ak=1)
def test_eingeben_ersetzen_exportieren_loeschen(tmp_path):
    with webspace(tmp_path) as (ordner, http):
        token = anmelden(http)
        code, j = api(http, "liste", token=token)
        assert code == 200 and [g["slug"] for g in j["gebiete"]] == ["gross", "klein"] and j["eintraege"] == 0
        assert j["gebiete"][0]["loipen"] == 2 and j["gebiete"][0]["parkplaetze"] == 1
        code, j = api(http, "gebiet", token=token, slug="gross")
        assert code == 200 and j["karte"]["loipen"][0]["name"] == "Runde B" and j["eintraege"] == []
        assert api(http, "gebiet", token=token, slug="gibtsnicht")[0] == 404
        ein = {"art": "loipe", "gebiet": "gross", "loipe_id": 2, "feld": "schwierigkeit", "wert": "mittel", "quelle": URL}
        code, j = api(http, "speichern", token=token, eintraege=[
            ein, {**ein, "feld": "technik", "wert": "skating", "quelle": "Telefonat Tourist-Info"},
            {"art": "gebiet", "gebiet": "gross", "feld": "nachtloipe", "wert": False, "quelle": URL},
            {"art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": URL,
             "wert": {"name": "Parkplatz Mitte", "gebuehr_text": "kostenlos", "gebuehr_eur_tag": 0}}])
        assert code == 200 and j["gespeichert"] == 4
        # Datei auf dem Webspace beginnt mit der Sperre, ist also nie als JSON auslieferbar
        assert (ordner / "daten" / "eintraege.php").read_text().startswith("<?php exit; ?>")
        # dieselbe Angabe ersetzt die alte, statt sie zu verdoppeln
        api(http, "speichern", token=token, eintraege=[{**ein, "wert": "schwer"}])
        code, ex = api(http, "export", token=token)
        assert code == 200 and len(ex["eintraege"]) == 4
        schwer = next(e for e in ex["eintraege"] if e["feld"] == "schwierigkeit")
        assert schwer["wert"] == "schwer" and schwer["quelle_key"] == "quelle-a" and schwer["source_key"] == "b"
        assert schwer["quelle_url"] == URL and schwer["geprueft_am"] and schwer["loipe_name"] == "Runde B"
        tel = next(e for e in ex["eintraege"] if e["feld"] == "technik")
        assert tel["quelle_url"] is None and tel["quelle"] == "Telefonat Tourist-Info"
        # der Export laesst sich ohne Aenderung in die Handschicht uebernehmen
        erg = uebernehmen(ex["eintraege"], tmp_path / HAND_DATEI)
        assert erg["uebernommen"] == 4 and erg["abgelehnt"] == []
        # loeschen
        assert api(http, "loeschen", token=token, id=schwer["id"]) == (200, {"geloescht": 1})
        assert len(api(http, "export", token=token)[1]["eintraege"]) == 3


@ohne_php
@pytest.mark.req("D28", ak=3)
def test_php_lehnt_unvollstaendige_eingaben_ab_und_speichert_dann_nichts(tmp_path):
    with webspace(tmp_path) as (ordner, http):
        token = anmelden(http)
        gut = {"art": "loipe", "gebiet": "gross", "loipe_id": 2, "feld": "schwierigkeit", "wert": "mittel", "quelle": URL}
        for schlecht, stichwort in (
                ({**gut, "quelle": ""}, "Quelle"),
                ({**gut, "wert": "extrem"}, "nicht erlaubt"),
                ({**gut, "wert": "keine_angabe", "quelle": "Telefonat"}, "Link"),
                ({**gut, "feld": "laenge_km", "wert": 900}, "Länge"),
                ({**gut, "loipe_id": 99}, "unbekannt"),
                ({**gut, "gebiet": "klein"}, "unbekannt"),     # Loipe 2 gehoert nicht zu "klein"
                ({**gut, "gebiet": "gibtsnicht"}, "unbekannt"),
                ({**gut, "feld": "gpx_url", "wert": "ftp://x"}, "https"),
                ({**gut, "feld": "notiz", "wert": "ab"}, "Notiz"),
                ({"art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": URL, "wert": {"name": "X"}}, "Gebühr"),
                ({"art": "parkplatz", "gebiet": "gross", "feld": "parkplatz", "quelle": URL,
                  "wert": {"name": "X", "gebuehr_text": "kostenlos", "lat": 10, "lon": 10}}, "Koordinate"),
                ({**gut, "art": "gebiet", "feld": "laenge_km", "wert": 3}, "Länge")):
            code, j = api(http, "speichern", token=token, eintraege=[gut, schlecht])
            assert code in (422,) and stichwort in " ".join(j["fehler"]), (stichwort, j)
        assert api(http, "export", token=token)[1]["eintraege"] == []  # alles oder nichts


@ohne_php
@pytest.mark.req("D28", ak=3)
def test_zu_viele_falsche_passwoerter_sperren_die_anmeldung(tmp_path):
    with webspace(tmp_path) as (_, http):
        rest = 3600 - time.time() % 3600  # gezaehlt wird je volle Stunde (_kern.php): nicht ueber den Stundenwechsel messen
        if rest < 20:
            time.sleep(rest + 1)
        codes = [api(http, "anmelden", passwort="falsch")[0] for _ in range(6)]
        assert codes[:5] == [403] * 5 and codes[5] == 429
        assert api(http, "anmelden", passwort=PASSWORT)[0] == 429  # auch das richtige Passwort, bis die Stunde um ist


@ohne_php
@pytest.mark.req("D28", ak=3)
def test_entwicklermodus_gpx_notiz_und_beliebige_loipe(tmp_path):
    with webspace(tmp_path) as (ordner, http):
        token = anmelden(http)
        # auch eine Loipe, bei der nichts offen ist, nimmt Angaben an
        gpx = {"art": "loipe", "gebiet": "fertig", "loipe_id": 5, "feld": "gpx_url", "wert": "https://example.org/a.gpx", "quelle": URL}
        notiz = {"art": "loipe", "gebiet": "fertig", "loipe_id": 5, "feld": "notiz", "wert": "Parkplatz am Ortsende, 5 Euro laut Aushang", "quelle": "Aushang vor Ort"}
        code, j = api(http, "speichern", token=token, eintraege=[gpx, notiz])
        assert code == 200 and j["gespeichert"] == 2
        code, j = api(http, "loipe", token=token, id=5)
        assert code == 200 and j["loipe"]["name"] == "Alles da" and len(j["eintraege"]) == 2
        assert api(http, "loipe", token=token, id=99)[0] == 404
        assert api(http, "loipe", token="falsch", id=5)[0] == 401
        ex = api(http, "export", token=token)[1]["eintraege"]
        erg = uebernehmen(ex, tmp_path / HAND_DATEI)
        assert erg["uebernommen"] == 2 and erg["abgelehnt"] == []
        text = (tmp_path / HAND_DATEI).read_text()
        assert "gpx_url" in text and "https://example.org/a.gpx" in text and "notizen" in text and "Aushang vor Ort" in text


@pytest.mark.req("D28", ak=3)
def test_ziele_und_flag_nur_auf_der_testseite(session, tmp_path):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    generator.erzeuge(session, tmp_path / "test", JETZT, mithilfe={"passwort": PASSWORT})
    assert (tmp_path / "test" / "mithilfe" / "ziele.php").read_text().startswith("<?php")
    assert (tmp_path / "test" / "mithilfe" / "loipe.js").exists()
    assert json.loads((tmp_path / "test" / "daten.json").read_text())["mithilfe"] is True
    generator.erzeuge(session, tmp_path / "oeff", JETZT, oeffentlich=True, mithilfe={"passwort": PASSWORT})
    assert "mithilfe" not in json.loads((tmp_path / "oeff" / "daten.json").read_text())


@pytest.mark.req("D28", ak=7)
def test_fenster_auf_der_loipenseite_nur_mit_anmeldung_bei_mithilfe(session, tmp_path):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    generator.erzeuge(session, tmp_path / "test", JETZT, mithilfe={"passwort": PASSWORT})
    app = (tmp_path / "test" / "app.js").read_text()
    kopf = app[app.index("function mithilfeLoipe"):app.index("function miniKarteZeichnen")]
    assert 'getItem("mithilfe_token")' in kopf and "!tok" in kopf  # ohne Token wird nichts geladen
    js = (tmp_path / "test" / "mithilfe" / "loipe.js").read_text()
    assert "type: 'password'" not in js  # kein Anmeldeformular auf der Loipenseite
    generator.erzeuge(session, tmp_path / "oeff", JETZT, oeffentlich=True, mithilfe={"passwort": PASSWORT})
    assert not (tmp_path / "oeff" / "mithilfe").exists()


GPX = "<?xml version='1.0'?><gpx version='1.1'><trk><trkseg><trkpt lat='47.1' lon='11.1'/><trkpt lat='47.2' lon='11.2'/></trkseg></trk></gpx>"


@ohne_php
@pytest.mark.req("D28", ak=8)
def test_gpx_datei_hochladen_export_und_handschicht(tmp_path):
    import base64
    daten = base64.b64encode(GPX.encode()).decode()
    with webspace(tmp_path) as (ordner, http):
        token = anmelden(http)
        e = {"art": "loipe", "gebiet": "fertig", "loipe_id": 5, "feld": "gpx_datei", "wert": {"name": "../runde 1.gpx", "daten": daten},
             "quelle": "GPX-Datei hochgeladen: runde 1.gpx"}
        code, j = api(http, "speichern", token=token, eintraege=[e])
        assert code == 200 and j["gespeichert"] == 1
        # Fremde Datei wird abgelehnt, nichts gespeichert
        schlecht = dict(e, wert={"name": "x.gpx", "daten": base64.b64encode(b"<html>kein gpx</html>").decode()})
        assert api(http, "speichern", token=token, eintraege=[schlecht])[0] == 422
        # Listen liefern den Inhalt nicht mit, der Export schon
        liste = api(http, "loipe", token=token, id=5)[1]["eintraege"]
        assert len(liste) == 1 and "daten" not in liste[0]["wert"] and liste[0]["wert"]["bytes"] == len(GPX)
        ex = api(http, "export", token=token)[1]["eintraege"]
        assert ex[0]["wert"]["daten"] == daten
        # Der Inhalt liegt in einer eigenen, gesperrten Datei; ersetzen und loeschen raeumt sie auf
        ablage = ordner / "daten"
        einzeln = list(ablage.glob("gpx-*.php"))
        assert len(einzeln) == 1 and einzeln[0].read_text().startswith("<?php exit; ?>")
        assert daten not in (ablage / "eintraege.php").read_text()
        api(http, "speichern", token=token, eintraege=[e])
        neu = api(http, "loipe", token=token, id=5)[1]["eintraege"][0]
        assert [p.name for p in ablage.glob("gpx-*.php")] == [f"gpx-{neu['id']}.php"]
        assert api(http, "loeschen", token=token, id=neu["id"])[0] == 200 and not list(ablage.glob("gpx-*.php"))
        # Eintraege von vor der Umstellung tragen den Inhalt noch selbst
        alt = {neu["id"]: {**neu, "wert": {**neu["wert"], "daten": daten}}}
        (ablage / "eintraege.php").write_text("<?php exit; ?>\n" + json.dumps(alt))
        assert api(http, "export", token=token)[1]["eintraege"][0]["wert"]["daten"] == daten
        assert "daten" not in api(http, "loipe", token=token, id=5)[1]["eintraege"][0]["wert"]
        # Unlesbare Sammeldatei: Fehler melden, nie mit leerem Stand ueberschreiben
        (ablage / "eintraege.php").write_text("<?php exit; ?>\n{kaputt")
        assert api(http, "speichern", token=token, eintraege=[e])[0] == 500
        assert (ablage / "eintraege.php").read_text().endswith("{kaputt") and not list(ablage.glob("gpx-*.php"))
        erg = uebernehmen(ex, tmp_path / HAND_DATEI)
        assert erg["uebernommen"] == 1 and erg["abgelehnt"] == []
        datei = tmp_path / "gpx" / "quelle-a-e.gpx"
        assert datei.read_text() == GPX
        assert "gpx/quelle-a-e.gpx" in (tmp_path / HAND_DATEI).read_text()
