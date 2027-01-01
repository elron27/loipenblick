"""Oberland (P45): Ammergauer Alpen, Alpenwelt Karwendel, Zwei-Seen-Land.

Schnappschuesse vom 30.11.2026 (Workflow Schnappschuss, Runde 29-31), vor Saisonbeginn: alles geschlossen.
Mock: keine. Die Seiten sind echte Abrufe; ein offener Status ist darin nicht vorhanden und wird deshalb
nur mit einer abgeleiteten Seite getestet (ersetze).
"""

import pytest

from loipen.adapters.oberland import AlpenweltKarwendelAdapter, ZweiSeenLandAdapter
from loipen.adapters.tourinfra import TourinfraAdapter
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher

NEU = ("ammergauer-alpen", "alpenwelt-karwendel", "zwei-seen-land")


def quelle(key: str) -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == key)


def lauf(key: str, adapter, ersetze=None):
    q = quelle(key)
    return adapter.run(q["base_url"], q["config"],
                       FixtureFetcher(key, q["base_url"], seiten=SEITEN_QUELLEN[key], ersetze=ersetze))


@pytest.mark.req("P45", ak=1)
def test_p45_ammergauer_alpen_alle_orte_zugeordnet():
    r = lauf("ammergauer-alpen", TourinfraAdapter())
    assert len(r.loipen) == 27
    assert not [w for w in r.warnungen if "gebiet_map" in w]
    assert {d.gebiet_slug for d in r.loipen} == {"oberammergau-ettal", "unterammergau-saulgrub", "bad-kohlgrub"}
    assert {d.status for d in r.loipen} <= {Status.GESCHLOSSEN, Status.UNBEKANNT}
    assert sum(1 for d in r.loipen if d.verlauf) >= 25
    assert sum(d.laenge_km or 0 for d in r.loipen) == pytest.approx(106, abs=2)


@pytest.mark.req("P45", ak=2)
def test_p45_alpenwelt_karwendel_loipenbericht():
    r = lauf("alpenwelt-karwendel", AlpenweltKarwendelAdapter())
    assert len(r.loipen) == 15 and not r.warnungen
    assert {d.gebiet_slug for d in r.loipen} == {"mittenwald", "kruen-klais", "wallgau"}
    assert {d.status for d in r.loipen} == {Status.GESCHLOSSEN}
    assert {d.technik for d in r.loipen} == {Technik.BEIDES}
    assert all(d.quelle_aktualisiert_at and d.quelle_aktualisiert_at.date().isoformat() == "2026-11-17" for d in r.loipen)
    kanada = next(d for d in r.loipen if d.name.startswith("Kanadaloipe"))
    assert kanada.laenge_km == 13.2 and kanada.gebiet_slug == "wallgau"
    assert next(d for d in r.loipen if "Riedboden" in d.name).gebiet_slug == "mittenwald"
    assert next(d for d in r.loipen if "Klais" in d.name).gebiet_slug == "kruen-klais"
    assert next(d for d in r.loipen if "Nachtloipe" in d.name).nachtloipe is True
    # keine Pisten, keine Eisplaetze
    assert not [d for d in r.loipen if "piste" in d.name.lower() or "eis" in d.name.lower().split()]


@pytest.mark.req("P45", ak=2)
def test_p45_alpenwelt_offen_wird_gelesen():
    q = quelle("alpenwelt-karwendel")
    html = FixtureFetcher("alpenwelt-karwendel", q["base_url"], seiten=SEITEN_QUELLEN["alpenwelt-karwendel"]) \
        .get(q["base_url"] + "/loipen-pistenbericht-bayern")
    offen = html.replace('itemStatus--closed">\nGeschlossen', 'itemStatus--open">\nGeöffnet', 1)
    assert offen != html
    r = lauf("alpenwelt-karwendel", AlpenweltKarwendelAdapter(), ersetze={"loipen-pistenbericht-bayern": offen})
    assert [d.status for d in r.loipen].count(Status.OFFEN) == 1
    assert not [t for d in r.loipen for t in d.unbekannte_begriffe]


@pytest.mark.req("P45", ak=3)
def test_p45_zwei_seen_land_kochel_und_walchensee():
    r = lauf("zwei-seen-land", ZweiSeenLandAdapter())
    assert {d.name for d in r.loipen} == {"Loipe Kochel a. See", "Loipe Walchensee"}
    assert {d.gebiet_slug for d in r.loipen} == {"kochel-walchensee"}
    assert {d.status for d in r.loipen} == {Status.GESCHLOSSEN}
    kochel = next(d for d in r.loipen if "Kochel" in d.name)
    assert kochel.laenge_km == 5.23 and kochel.technik == Technik.BEIDES and kochel.schwierigkeit == Schwierigkeit.LEICHT
    assert r.vollstaendig and not r.warnungen


@pytest.mark.req("P45", ak=3)
def test_p45_zwei_seen_land_fehlende_seite_laesst_die_andere_stehen():
    q = quelle("zwei-seen-land")
    config = {**q["config"], "seiten": q["config"]["seiten"] + ["a-gibt-es-nicht"]}
    r = ZweiSeenLandAdapter().run(q["base_url"], config, FixtureFetcher("zwei-seen-land", q["base_url"], seiten=SEITEN_QUELLEN["zwei-seen-land"]))
    assert len(r.loipen) == 2 and not r.vollstaendig
    assert any("a-gibt-es-nicht" in w for w in r.warnungen)


@pytest.mark.req("P45", ak=4)
def test_p45_quellen_nur_test_gebiete_und_hosts_vollstaendig():
    g = lade_yaml(CONFIG_DIR / "gebiete.yaml")
    regionen = {r["slug"]: r for r in g["regionen"]}
    gebiete = {x["slug"]: x for x in g["gebiete"]}
    hosts = set(lade_yaml(CONFIG_DIR / "cloud-umgebung.yaml")["hosts"])
    for key in NEU:
        q = quelle(key)
        assert q["nutzung"]["erlaubnis"] in ("nur_test", "ausstehend") and q["rang"] == 2
        slugs = set(q["config"].get("gebiet_map", {}).values()) | {q["config"]["default_gebiet"]}
        assert slugs <= set(gebiete), key
        host = q["base_url"].split("/")[2]
        assert host in hosts or host == "module.tourinfra.com"
    neu = [x for x in g["gebiete"] if x["region"] in ("alpenwelt-karwendel", "ammergauer-alpen", "zwei-seen-land")]
    assert len(neu) == 7
    for x in neu:
        assert 47.3 < x["lat"] < 47.8 and 10.9 < x["lon"] < 11.5
        assert regionen[x["region"]]["land"] == "DE" and regionen[x["region"]]["bundesland"] == "Bayern"


# Lenggries/Jachenau (11.12.2026). Schnappschuss tests/fixtures/lenggries/2026-12-11 (echter Abruf, Loipen noch zu).
@pytest.mark.req("P45", ak=5)
def test_lenggries_schneebericht_liste_und_gesamtstatus():
    from loipen.adapters.oberland import LenggriesAdapter
    r = lauf("lenggries", LenggriesAdapter())
    assert not r.warnungen
    namen = {d.name for d in r.loipen}
    assert len(r.loipen) == 8, namen  # klassisch + Skating derselben Strecke sind eine Loipe
    assert {d.gebiet_slug for d in r.loipen} == {"lenggries"}
    assert {d.status for d in r.loipen} == {Status.GESCHLOSSEN}
    assert all(d.quelle_aktualisiert_at and d.quelle_aktualisiert_at.date().isoformat() == "2026-12-11" for d in r.loipen)
    nacht = next(d for d in r.loipen if "Gilgenhöfe" in d.name)
    assert nacht.technik == Technik.BEIDES and nacht.nachtloipe is True and nacht.laenge_km == 2.13
    assert next(d for d in r.loipen if d.name == "Lenggries - Schlegldorf").laenge_km == 9.31
    assert not [d for d in r.loipen if "rodel" in d.name.lower()]


@pytest.mark.req("P45", ak=5)
def test_lenggries_ohne_gesamtsatz_bleibt_unbekannt_nie_offen():
    from loipen.adapters.oberland import LenggriesAdapter
    pfad = "aktiv/winter/schneebericht"
    html = FixtureFetcher("lenggries", quelle("lenggries")["base_url"], seiten=SEITEN_QUELLEN["lenggries"]).get(
        "https://www.lenggries.de/" + pfad)
    assert "Die Loipen sind aktuell noch nicht geöffnet" in html
    r = lauf("lenggries", LenggriesAdapter(), ersetze={pfad: html.replace("Die Loipen sind aktuell noch nicht geöffnet", "Die Loipen sind offen")})
    assert r.loipen and {d.status for d in r.loipen} == {Status.UNBEKANNT}
    assert any("Gesamtstatus" in w for w in r.warnungen)


@pytest.mark.req("P45", ak=6)
def test_jachenau_handloipe_ohne_zustand():
    from loipen.adapters.handloipen import HandloipenAdapter
    q = quelle("jachenau")
    r = HandloipenAdapter().run(q["base_url"], q["config"], None)
    assert [d.name for d in r.loipen] == ["Jachental-Loipe (Jachenau)"]
    assert r.loipen[0].gebiet_slug == "jachenau" and r.loipen[0].status == Status.UNBEKANNT
    assert quelle("lenggries")["nutzung"]["erlaubnis"] == "abgelehnt"  # nur Verlinken, Loipen ueber toelzerland
    assert quelle("jachenau")["nutzung"]["erlaubnis"] == "ausstehend"  # Backlog (Stefan 12.12.)


@pytest.mark.req("P45", ak=None)
def test_zwei_seen_land_gpx_der_tourenseiten_liefert_den_verlauf():
    """Zwei GPX-Dateien vom 15.12.2026 (echt, kein Mock): beide Loipen haben eine Strecke bei Kochel/Walchensee."""
    e = lauf("zwei-seen-land", ZweiSeenLandAdapter())
    assert len(e.loipen) == 2 and all(d.verlauf and len(d.verlauf) >= 10 for d in e.loipen)
    assert all(47.5 < d.verlauf[0][0] < 47.7 and 11.2 < d.verlauf[0][1] < 11.4 for d in e.loipen)


@pytest.mark.req("P45", ak=5)
def test_lenggries_neuer_wortlaut_im_januar():
    """Schnappschuss 01.01.2027: "Die Langlaufloipen sind nicht geöffnet." ohne Stand."""
    from loipen.adapters.oberland import LenggriesAdapter
    html = (FIXTURES / "lenggries" / "2027-01-01" / "schneebericht.html").read_text(encoding="utf-8")
    r = lauf("lenggries", LenggriesAdapter(), ersetze={"aktiv/winter/schneebericht": html})
    assert r.warnungen == [] and len(r.loipen) == 8
    assert {(d.status, d.quelle_aktualisiert_at) for d in r.loipen} == {(Status.GESCHLOSSEN, None)}
