"""P53: Münsingen und Umgebung (muensingen.com, toubiz-Tourenportal), Schnappschuss vom 10.12.2026."""

import pytest

from loipen.adapters.muensingen import MuensingenAdapter, parse_detail
from loipen.models import Schwierigkeit, Status, Technik
from loipen.konfig import CONFIG_DIR, lade_yaml
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher
from tests.test_nordschwarzwald import lauf, quelle


@pytest.mark.req("P53", ak=1)
def test_p53_22_loipen_mit_status_aus_liste_und_detailseiten():
    r = lauf("muensingen", MuensingenAdapter())
    assert len(r.loipen) == 22 and not r.warnungen and r.vollstaendig
    assert len({d.source_key for d in r.loipen}) == 22
    assert {d.gebiet_slug for d in r.loipen} == {"muensingen", "hohenstein", "gomadingen", "st-johann-alb"}
    zahl = {s: sum(1 for d in r.loipen if d.status == s) for s in Status}
    assert zahl == {Status.OFFEN: 12, Status.GESCHLOSSEN: 9, Status.EINGESCHRAENKT: 0, Status.UNBEKANNT: 1}
    heutal = next(d for d in r.loipen if d.name == "Münsingen: Heutal-Loipe")
    assert heutal.status == Status.OFFEN and heutal.laenge_km == 7.9 and heutal.status_rohtext == "open"
    assert heutal.lat == pytest.approx(48.4037, abs=1e-3) and heutal.stammdaten["hoechster_punkt_m"] == 744
    assert heutal.source_url.startswith("https://www.muensingen.com/tour/muensingen-heutal-loipe-")
    taele = next(d for d in r.loipen if d.name == "St. Johann: Im Täle")
    assert taele.status == Status.GESCHLOSSEN and taele.laenge_km == 3.0 and taele.gebiet_slug == "st-johann-alb"
    assert taele.schwierigkeit == Schwierigkeit.MITTEL
    assert next(d for d in r.loipen if "Apfelstetter" in d.name).status == Status.UNBEKANNT
    assert not any(d.unbekannte_begriffe for d in r.loipen)


@pytest.mark.req("P53", ak=2)
def test_p53_fehlende_seite_und_fehlende_detailseite_machen_den_lauf_unvollstaendig():
    q = quelle("muensingen")
    ohne_seite = {k: v for k, v in SEITEN_QUELLEN["muensingen"].items() if not k.endswith("page=2")}
    r = MuensingenAdapter().run(q["base_url"], q["config"], FixtureFetcher("muensingen", q["base_url"], seiten=ohne_seite))
    assert not r.vollstaendig and any("Seite 2" in w for w in r.warnungen) and len(r.loipen) == 15
    ohne_detail = {k: v for k, v in SEITEN_QUELLEN["muensingen"].items() if "heutal" not in k}
    r = MuensingenAdapter().run(q["base_url"], q["config"], FixtureFetcher("muensingen", q["base_url"], seiten=ohne_detail))
    assert not r.vollstaendig and any("Heutal" in w for w in r.warnungen)
    assert next(d for d in r.loipen if "Heutal" in d.name).status == Status.UNBEKANNT


@pytest.mark.req("P53", ak=2)
def test_p53_status_ohne_eindeutiges_feld_bleibt_unbekannt():
    q = quelle("muensingen")
    seiten = dict(SEITEN_QUELLEN["muensingen"])
    heutal = next(k for k in seiten if "heutal" in k)
    f = FixtureFetcher("muensingen", q["base_url"], seiten=seiten,
                       ersetze={heutal: "<html><h1>x</h1>kein Status</html>"})
    r = MuensingenAdapter().run(q["base_url"], q["config"], f)
    assert any("Status bei Münsingen: Heutal-Loipe" in w for w in r.warnungen)
    assert parse_detail('"status":"warn","a":"x"')["status"] == "warn"
    assert parse_detail("")  == {}


@pytest.mark.req("P53", ak=3)
def test_p53_quelle_nur_test_gebiete_und_host():
    assert quelle("muensingen")["nutzung"]["erlaubnis"] in ("nur_test", "ausstehend")
    ort = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    for slug in ("hohenstein", "gomadingen"):
        assert ort[slug]["region"] == "schwaebische-alb" and ort[slug]["lat"] and ort[slug]["hoehe_m"]
    assert "www.muensingen.com" in lade_yaml(CONFIG_DIR / "cloud-umgebung.yaml")["hosts"]


# --- 11.12.2026: Muensingen zeigte "offen" ohne Beleg (toubiz-Status ohne Zeitstempel, Stand der Quelle 07.01.2025) ---
from datetime import datetime, timezone

from loipen.ablauf import wende_beleg_pflicht_an
from loipen.adapters.base import LoipenDaten


@pytest.mark.req("P53", ak=4)
def test_p53_stand_der_quelle_wird_gelesen_und_nicht_als_aktuell_gewertet():
    r = lauf("muensingen", MuensingenAdapter())
    heutal = next(d for d in r.loipen if "Heutal" in d.name)
    assert heutal.status == Status.OFFEN  # Rohwert der Quelle bleibt im Adapter
    assert heutal.quelle_aktualisiert_at == datetime(2025, 1, 7, 12, tzinfo=timezone.utc)
    assert heutal.schneehoehe_cm is None  # 0 cm von vor knapp zwei Jahren wird nicht uebernommen


@pytest.mark.req("P53", ak=4)
def test_p53_offen_ohne_beleg_wird_unbekannt_mit_beleg_bleibt_offen():
    assert quelle("muensingen")["config"]["offen_beleg"] == "pflicht"
    jetzt = datetime(2026, 12, 11, 9, tzinfo=timezone.utc)
    alt = LoipenDaten("a", "A", "u", "g", status=Status.OFFEN, quelle_aktualisiert_at=datetime(2025, 1, 7, tzinfo=timezone.utc))
    assert wende_beleg_pflicht_an(alt, jetzt) and alt.status == Status.UNBEKANNT and "belegt es aber nicht" in alt.hinweis
    ohne = LoipenDaten("b", "B", "u", "g", status=Status.OFFEN)
    assert wende_beleg_pflicht_an(ohne, jetzt) and ohne.status == Status.UNBEKANNT
    frisch = LoipenDaten("c", "C", "u", "g", status=Status.OFFEN, quelle_aktualisiert_at=datetime(2026, 12, 10, tzinfo=timezone.utc))
    assert not wende_beleg_pflicht_an(frisch, jetzt) and frisch.status == Status.OFFEN
    schnee = LoipenDaten("d", "D", "u", "g", status=Status.OFFEN, schneehoehe_cm=12)
    assert not wende_beleg_pflicht_an(schnee, jetzt)
    zu = LoipenDaten("e", "E", "u", "g", status=Status.GESCHLOSSEN)
    assert not wende_beleg_pflicht_an(zu, jetzt) and zu.status == Status.GESCHLOSSEN


@pytest.mark.req("P53", ak=None)
def test_p53_gpx_der_detailseiten_liefert_den_streckenverlauf():
    """Schnappschuss der 21 GPX-Dateien vom 15.12.2026 (echt, kein Mock): 21 von 22 Loipen haben eine Strecke."""
    r = lauf("muensingen", MuensingenAdapter())
    mit = [d for d in r.loipen if d.verlauf]
    assert len(mit) == 21 and len(r.loipen) == 22
    assert all(len(d.verlauf) >= 2 and 48.0 < d.verlauf[0][0] < 48.8 and 9.0 < d.verlauf[0][1] < 9.8 for d in mit)


@pytest.mark.req("P53", ak=6)
def test_p53_technik_aus_den_beiden_listen():
    r = lauf("muensingen", MuensingenAdapter())
    beides = {d.name for d in r.loipen if d.technik == Technik.BEIDES}
    assert beides == {"Gomadingen: Pfaffental-Loipe", "Gomadingen: Sternberg-Loipe", "Münsingen: Apfelstetter Loipe", "Münsingen: Bremelauer-Loipe",
                      "Münsingen: Heutal-Loipe", "Münsingen: Katzenloch-Loipe"}
    assert [d.name for d in r.loipen if d.technik == Technik.SKATING] == ["Münsingen: Ziegelhäuser-Loipe"]
    assert sum(1 for d in r.loipen if d.technik == Technik.KLASSISCH) == 15


@pytest.mark.req("P53", ak=1)
def test_p53_gpx_von_robots_gesperrtem_host_ist_nur_eine_warnung():
    """Live-Pruefung 24.12.2026: robots.txt von mein.toubiz.de verbietet die GPX-Datei; das darf die Quelle nicht kippen."""
    from loipen.fetcher import RobotsVerbot

    q = quelle("muensingen")

    class F(FixtureFetcher):
        def get_bytes(self, url):
            raise RobotsVerbot(f"robots.txt verbietet {url}")

    r = MuensingenAdapter().run(q["base_url"], q["config"], F("muensingen", q["base_url"], seiten=SEITEN_QUELLEN["muensingen"]))
    assert len(r.loipen) >= 15
    assert any(w.startswith("GPX ") and "robots.txt" in w for w in r.warnungen)
