"""GPX-Liste (Artifact) -> Handschicht -> Streckenverlauf auf der Seite (D28, Stefans GPX-Hilfe).

Alles ohne Netz: Links werden ueber eine eingespielte lade_url geholt, ausser einem PHP-Test der Aktion `ziele`.
"""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
import yaml
from sqlalchemy import select

from loipen.generator.daten import baue
from loipen.loipenfelder import hand_verlauf, lade
from loipen.mithilfe import HAND_DATEI, gpx_liste_zu_eintraege, uebernehmen
from loipen.models import Loipe
from tests.helpers import lade_alle_fixtures
from tests.test_mithilfe import PASSWORT, anmelden, api, ohne_php, webspace

JETZT = datetime(2026, 12, 15, 8, 0, tzinfo=ZoneInfo("Europe/Berlin"))
GPX = ('<?xml version="1.0"?><gpx version="1.1"><trk><trkseg><trkpt lat="47.10" lon="11.10"/>'
       '<trkpt lat="47.11" lon="11.12"/><trkpt lat="47.12" lon="11.15"/></trkseg></trk></gpx>')
ZIELE = {"7": ["quelle-a", "sieben", "Runde Sieben", "gross", "tal"], "8": ["quelle-a", "acht", "Runde Acht", "gross", "tal"]}


def doc(lid=7, name="Runde Sieben", **kw):
    return {"loipe_id": lid, "name": name, "quelle": "Betreiber-Aushang", "am": "2026-12-15", **kw}


@pytest.mark.req("D28", ak=3)
def test_datei_und_link_werden_eintraege_mit_beleg(tmp_path):
    docs = [doc(gpx_text=GPX, gpx_name="r7.gpx", gpx_url="https://example.org/r7.gpx"), doc(8, "Runde Acht", gpx_url="https://example.org/r8.gpx")]
    eintraege, meldungen = gpx_liste_zu_eintraege(docs, ZIELE)
    assert meldungen == [] and [e["feld"] for e in eintraege] == ["gpx_datei", "gpx_url"]
    erg = uebernehmen(eintraege, tmp_path / "loipenfelder" / HAND_DATEI)
    assert erg == {"uebernommen": 2, "abgelehnt": []}
    hand = yaml.safe_load((tmp_path / "loipenfelder" / HAND_DATEI).read_text())["quellen"]["quelle-a"]
    assert hand["sieben"]["gpx_datei"] == "gpx/quelle-a-sieben.gpx"
    assert hand["sieben"]["belege"]["gpx_datei"] == {"geprueft_am": "2026-12-15", "url": "https://example.org/r7.gpx", "hinweis": "Betreiber-Aushang"}
    assert hand["acht"]["gpx_url"] == "https://example.org/r8.gpx"
    punkte, herkunft = hand_verlauf(lade(tmp_path)[("quelle-a", "sieben")], tmp_path)
    assert punkte[0] == [47.1, 11.1] and len(punkte) == 3 and "Betreiber-Aushang" in herkunft and "2026-12-15" in herkunft
    assert hand_verlauf(lade(tmp_path)[("quelle-a", "acht")], tmp_path) is None  # nur ein Link: keine Strecke


@pytest.mark.req("D28", ak=3)
def test_ungueltiges_wird_gemeldet_und_nicht_uebernommen():
    eintraege, meldungen = gpx_liste_zu_eintraege([
        doc(9, "Gibt es nicht", gpx_url="https://example.org/x.gpx"),
        doc(7, "Anders benannt", gpx_url="https://example.org/x.gpx"),
        doc(gpx_text="<html>kein gpx</html>"),
        doc(gpx_text='<gpx><trkpt lat="1.0" lon="2.0"/></gpx>'),
        doc(8, "Runde Acht", gpx_text=GPX, quelle="ab"),
    ], ZIELE)
    assert eintraege == []
    assert len(meldungen) == 5 and "nicht mehr auf der Seite" in meldungen[0] and "heisst jetzt" in meldungen[1]


@pytest.mark.req("D28", ak=3)
def test_link_wird_mit_laden_zur_datei_sonst_vermerk(tmp_path):
    geladen = {"https://example.org/ok.gpx": GPX}
    docs = [doc(gpx_url="https://example.org/ok.gpx"), doc(8, "Runde Acht", gpx_url="https://example.org/seite.html")]
    eintraege, meldungen = gpx_liste_zu_eintraege(docs, ZIELE, lade_url=geladen.get)
    assert [e["feld"] for e in eintraege] == ["gpx_datei", "gpx_url"]
    assert eintraege[0]["quelle_url"] == "https://example.org/ok.gpx"
    assert len(meldungen) == 1 and "keine GPX-Datei" in meldungen[0]


@pytest.mark.req("D28", ak=3)
def test_seite_zeigt_hand_gpx_als_strecke_mit_quelle(session, tmp_path):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    # nur Loipen ohne jeden Streckenverlauf, auch nicht von einer verdeckten Dublette (P40 AK 1); feste Reihenfolge,
    # sonst haengt die Auswahl von der Datenbank ab (CI 19.12.2026: Dublette von tirol.at lieferte die Strecke)
    sichtbar = {l["id"] for r in baue(session, JETZT, tmp_path)["regionen"].values() for g in r["gebiete"] for l in g["loipen"]
                if not l.get("strecke_von")}
    ohne = next(l for l in session.scalars(select(Loipe).order_by(Loipe.id)) if l.active and not l.verlauf
               and l.id in sichtbar and l.quelle.key != "chiemgau")
    ziele = {str(ohne.id): [ohne.quelle.key, str(ohne.source_key), ohne.name, "x", "y"]}
    eintraege, meldungen = gpx_liste_zu_eintraege([doc(ohne.id, ohne.name, gpx_text=GPX, gpx_name="a.gpx")], ziele)
    assert meldungen == []
    uebernehmen(eintraege, tmp_path / "loipenfelder" / HAND_DATEI)
    treffer = [l for r in baue(session, JETZT, tmp_path)["regionen"].values() for g in r["gebiete"] for l in g["loipen"] if l["id"] == ohne.id]
    l = treffer[0]
    assert l["strecke_von"].startswith("Hand-Eintrag (Quelle: Betreiber-Aushang")


@ohne_php
@pytest.mark.req("D28", ak=3)
def test_aktion_ziele_nur_mit_anmeldung(tmp_path):
    with webspace(tmp_path) as (_, http):
        assert api(http, "ziele")[0] == 401
        code, j = api(http, "ziele", token=anmelden(http))
        assert code == 200 and "loipen" in j and j["loipen"]["2"][:2] == ["quelle-a", "b"]
