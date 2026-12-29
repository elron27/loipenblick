"""P54: Kaunertal (kaunertal.com, Pimcore), Schnappschuss vom 11.12.2026 (tests/fixtures/kaunertal/2026-12-11/)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.ablauf import wende_beleg_pflicht_an
from loipen.adapters.kaunertal import KaunertalAdapter, parse_detail, parse_liste
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher
from tests.test_nordschwarzwald import lauf, quelle

DIR = FIXTURES / "kaunertal" / "2026-12-11"
JETZT = datetime(2026, 12, 11, 12, 0, tzinfo=ZoneInfo("Europe/Berlin"))


def nach_name() -> dict:
    return {d.name: d for d in lauf("kaunertal", KaunertalAdapter()).loipen}


@pytest.mark.req("P54", ak=1)
def test_p54_liste_ohne_wiederholungen_und_betriebe():
    liste = parse_liste((DIR / "loipen.html").read_text(encoding="utf-8"))
    assert len(liste) == 9 and len({e["id"] for e in liste}) == 9  # der Slider wiederholt, Hotels/Verleih fehlen
    kaunertal = next(e for e in liste if e["id"] == "18055")
    assert (kaunertal["schwierigkeit"], kaunertal["aufstieg"], kaunertal["laenge"]) == ("Mittel", 123, 8.3)
    assert (kaunertal["start"], kaunertal["ende"]) == ("Feichten", "Feichten")


@pytest.mark.req("P54", ak=1)
def test_p54_stammdaten_und_status_aus_den_detailseiten():
    r = lauf("kaunertal", KaunertalAdapter())
    assert len(r.loipen) == 9 and not r.warnungen and r.vollstaendig
    assert {d.gebiet_slug for d in r.loipen} == {"kaunertal"}
    l = nach_name()
    runde = l["Loipe Kaunertal-Runde"]
    assert (runde.laenge_km, runde.schwierigkeit, runde.technik, runde.rundkurs) == (8.3, Schwierigkeit.MITTEL, Technik.BEIDES, True)
    assert runde.stammdaten == {"hoehenmeter": 123, "hoechster_punkt_m": 1296}
    assert runde.lat is None and runde.lon is None  # Lage kommt von tirol.at (Dublettenregel, siehe Adapter)
    assert runde.status == Status.GESCHLOSSEN and runde.status_rohtext == "Geschlossen"
    assert runde.source_url.endswith("/Loipe-Kaunertal-Runde-Kaunertal_t-18055") and runde.source_key == "t-18055"
    assert l["Loipe Grasse-Runde"].technik == Technik.KLASSISCH
    assert l["Loipe Hölle-Runde"].schwierigkeit == Schwierigkeit.MITTEL  # Liste "Mittel", Detail "mittelschwer bis schwierig"
    assert not any(d.unbekannte_begriffe for d in r.loipen)
    zahl = {s: sum(1 for d in r.loipen if d.status == s) for s in Status}
    assert zahl == {Status.OFFEN: 2, Status.GESCHLOSSEN: 7, Status.EINGESCHRAENKT: 0, Status.UNBEKANNT: 0}
    assert {n for n, d in l.items() if d.status == Status.OFFEN} == {"Loipe Kaser-Runde", "Loipe Anger-Runde"}


@pytest.mark.req("P54", ak=2)
def test_p54_fehlende_detailseite_und_leere_liste_sind_unvollstaendig():
    q = quelle("kaunertal")
    seiten = {k: v for k, v in SEITEN_QUELLEN["kaunertal"].items() if not k.endswith("t-18056")}
    r = KaunertalAdapter().run(q["base_url"], q["config"], FixtureFetcher("kaunertal", q["base_url"], seiten=seiten))
    assert len(r.loipen) == 9 and len(r.warnungen) == 1 and "t-18056" in r.warnungen[0] and not r.vollstaendig
    assert next(d for d in r.loipen if d.source_key == "t-18056").status == Status.UNBEKANNT
    leer = KaunertalAdapter().run(q["base_url"], q["config"],
                                   FixtureFetcher("kaunertal", q["base_url"], ersetze={"de/Ihr-Kaunertal/im-Winter/Langlaufen": "<html></html>"}))
    assert leer.loipen == [] and not leer.vollstaendig and leer.warnungen


@pytest.mark.req("P54", ak=3)
def test_p54_offen_ohne_eigenen_stand_bleibt_offen_mit_hinweis():
    q = quelle("kaunertal")
    assert q["config"]["offen_beleg"] == "pflicht" and q["nutzung"]["erlaubnis"] == "ausstehend"
    kaser = nach_name()["Loipe Kaser-Runde"]
    assert kaser.status == Status.OFFEN and kaser.quelle_aktualisiert_at is None
    assert wende_beleg_pflicht_an(kaser, JETZT)
    assert kaser.status == Status.OFFEN and "keine Zeitangabe" in kaser.hinweis  # Stefan 27.12.2026
    assert parse_detail((DIR / "details" / "18032.html").read_text(encoding="utf-8"))["status_wort"] == "Geöffnet"


@pytest.mark.req("P54", ak=1)
def test_p54_dubletten_mit_tirol_at_ohne_falsche_zuordnung():
    from loipen.dubletten import Eintrag, finde_dubletten

    tirol = [("Barrierefreieloipe Feld-Runde | Kaunertal", 47.04), ("Kaunertal-Runde", 47.03), ("Loipe Anger-Runde | Kaunertal", 47.03),
             ("Loipe Grasse | Kaunertal", 47.03), ("Loipe Hölle-Runde | Kaunertal", 47.04), ("Loipe Kaser-Runde | Kaunertal", 47.03),
             ("Loipe Loch-Runde | Kaunertal", 47.05), ("Loipe Moos-Runde | Kaunertal", 47.03), ("Loipe Winkel-Runde | Kaunertal", 47.03)]
    eintraege = [Eintrag(i, n, "tirol", 3, "kaunertal", "Kaunertal", b, 10.75, "oberland-arlberg") for i, (n, b) in enumerate(tirol, 1)]
    eigene = nach_name()
    eintraege += [Eintrag(100 + i, n, "kaunertal", 4, "kaunertal", "Kaunertal", None, None, "oberland-arlberg") for i, n in enumerate(eigene)]
    verdeckt = finde_dubletten(eintraege)
    namen = {e.id: e.name for e in eintraege}
    # jede Loipe von kaunertal.com gehoert zu genau der gleichnamigen von tirol.at (Kaser nicht zu Grasse)
    zuordnung = {namen[v].removeprefix("Loipe "): namen[f] for v, f in verdeckt.items() if v >= 100}
    assert len(zuordnung) == 9
    for kaun, tir in zuordnung.items():
        assert kaun.split("-")[0] in tir, (kaun, tir)
