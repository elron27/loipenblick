"""P55: Ebersberger Land (Moder-Plan 13.12.2026): Waldsportpark Ebersberg (Parser), TSV Oberpframmern und Zellerreit (von Hand).

Schnappschuss tests/fixtures/waldsportpark-ebersberg/2026-12-13/ (Seite stand noch auf "nicht gespurt (Stand: 18.01.24)").
Oberpframmern und Zellerreit nennen keinen Zustand und werden nur aus der Konfiguration gelesen (Handloipen).
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters.handloipen import HandloipenAdapter
from loipen.adapters.waldsportpark import WaldsportparkAdapter, parse_seite
from loipen.models import Status, Technik
from tests.helpers import FIXTURES, FixtureFetcher
from tests.test_nordschwarzwald import lauf, quelle

DIR = FIXTURES / "waldsportpark-ebersberg" / "2026-12-13"


@pytest.mark.req("P55", ak=1)
def test_p55_waldsportpark_zwei_loipen_mit_stand():
    liste = parse_seite((DIR / "skilanglauf.html").read_text(encoding="utf-8"))
    assert [(e["name"], e["laenge"], e["zustand"], e["stand"]) for e in liste] == [
        ("Loipe Ludwigshöhe", 4.5, "nicht gespurt", "18.01.24"), ("Loipe Egglburg", 9.5, "nicht gespurt", "18.01.24")]
    r = lauf("waldsportpark-ebersberg", WaldsportparkAdapter())
    assert len(r.loipen) == 2 and not r.warnungen and r.vollstaendig and not any(d.unbekannte_begriffe for d in r.loipen)
    lud = next(d for d in r.loipen if d.name == "Loipe Ludwigshöhe")
    assert lud.gebiet_slug == "ebersberg" and lud.source_key == "loipe-ludwigshoehe"
    assert lud.startpunkt == "Parkplatz Ebersberger Alm, Waldmuseum" and (lud.lat, lud.lon) == (48.0887, 11.9617)
    assert lud.quelle_aktualisiert_at == datetime(2024, 1, 18, tzinfo=ZoneInfo("Europe/Berlin"))
    assert {d.status for d in r.loipen} == {Status.UNBEKANNT}  # "nicht gespurt" ist kein Beleg fuer offen oder geschlossen


@pytest.mark.req("P55", ak=1)
def test_p55_gespurt_ist_offen_mit_stand():
    q = quelle("waldsportpark-ebersberg")
    seite = (DIR / "skilanglauf.html").read_text(encoding="utf-8").replace(
        "nicht gespurt (Stand: 18.01.24)", "gespurt (Stand: 14.12.2026)", 1)
    r = WaldsportparkAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "waldsportpark-ebersberg", q["base_url"], ersetze={"index.php/sportangebot/skilanglauf": seite}))
    erste = r.loipen[0]
    assert erste.status == Status.OFFEN and erste.quelle_aktualisiert_at.date().isoformat() == "2026-12-14"
    assert r.loipen[1].status == Status.UNBEKANNT


@pytest.mark.req("P55", ak=2)
def test_p55_fehlende_oder_leere_seite_ist_unvollstaendig():
    q = quelle("waldsportpark-ebersberg")
    leer = WaldsportparkAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "waldsportpark-ebersberg", q["base_url"], ersetze={"index.php/sportangebot/skilanglauf": "<html></html>"}))
    assert leer.loipen == [] and not leer.vollstaendig and leer.warnungen
    fehlt = WaldsportparkAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "waldsportpark-ebersberg", q["base_url"], seiten={}))
    assert fehlt.loipen == [] and not fehlt.vollstaendig and fehlt.warnungen


@pytest.mark.req("P55", ak=3)
def test_p55_alter_stand_zeigt_nie_offen():
    q = quelle("waldsportpark-ebersberg")
    assert q["config"]["offen_beleg"] == "pflicht" and q["nutzung"]["erlaubnis"] == "ausstehend"


@pytest.mark.req("P55", ak=4)
def test_p55_handloipen_oberpframmern_und_zellerreit():
    for key, anzahl, gebiet in (("tsv-oberpframmern", 2, "osm-niederpframmern"), ("chiemsee-alpenland-zellerreit", 1, "zellerreit")):
        q = quelle(key)
        r = HandloipenAdapter().run(q["base_url"], q["config"], None)
        assert len(r.loipen) == anzahl and {d.gebiet_slug for d in r.loipen} == {gebiet}
        assert {d.status for d in r.loipen} == {Status.UNBEKANNT} and q["nutzung"]["erlaubnis"] == "ausstehend"
    q = quelle("tsv-oberpframmern")
    tal, esterndorf = HandloipenAdapter().run(q["base_url"], q["config"], None).loipen
    assert (tal.laenge_km, esterndorf.laenge_km, tal.technik) == (3.0, 6.0, Technik.BEIDES)
    zeller = HandloipenAdapter().run(*[quelle("chiemsee-alpenland-zellerreit")[k] for k in ("base_url", "config")], None).loipen[0]
    assert zeller.laenge_km == 15.28 and "Tennisheim" in zeller.startpunkt


@pytest.mark.req("P55", ak=4)
def test_p55_handloipen_stehen_im_schnappschuss_der_betreiberseite():
    tsv = (FIXTURES / "tsv-oberpframmern" / "2026-12-13" / "seite.html").read_text(encoding="utf-8")
    assert "Sportloipe Tal mit 3 km" in tsv and "Loipe Esterndorf mit 6 km" in tsv and "16:30" in tsv
    zeller = (FIXTURES / "chiemsee-alpenland-zellerreit" / "2026-12-13" / "seite.html").read_text(encoding="utf-8")
    assert "15,28 km" in zeller and "beim WSV erfragen" in zeller and "Tennisheim" in zeller
