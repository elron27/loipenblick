"""P58: Tölzer Land (Jachental-Loipe), P70: Schweiz-Zweitweg Engadin/Davos/Goms.

Schnappschuesse vom 19.12.2026:
- tests/fixtures/toelzerland/2026-12-19/a-jachental-loipe.html (toelzer-land.de, Status im Seitenkopf: Geschlossen)
- tests/fixtures/myswitzerland-zweitweg/2026-12-19/{engadin-st-moritz-65,davos-69,klosters-121,goms-272}.html
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters.toelzerland import ToelzerlandAdapter, parse_seite
from loipen.dubletten import Eintrag, finde_dubletten
from loipen.models import Status
from tests.helpers import FIXTURES, FixtureFetcher
from tests.test_schweiz import gebiete, lauf, quelle, regionen

JACHENTAL = FIXTURES / "toelzerland/2026-12-19/a-jachental-loipe.html"


@pytest.mark.req("P58", ak=1)
def test_p58_seite_status_laenge_schwierigkeit():
    daten = parse_seite(JACHENTAL.read_text(encoding="utf-8"))
    assert daten == {"titel": "Jachental - Loipe", "status_klasse": "closed", "status_text": "Geschlossen",
                     "schwierigkeit": "leicht", "laenge": 27.3}
    r, fetcher = lauf("toelzerland")
    # nur die konfigurierten Seiten; die vier weiteren Orte prueft test_sueddeutschland.py (P102)
    assert fetcher.abgerufen == ["https://www.toelzer-land.de" + s["pfad"] for s in quelle("toelzerland")["config"]["seiten"]]
    d = r.loipen[0]
    assert (d.status, d.laenge_km, d.gebiet_slug) == (Status.GESCHLOSSEN, 27.3, "jachenau")
    assert d.verlauf is None and d.quelle_aktualisiert_at is None  # Verlauf nicht uebernommen, Seite nennt kein Datum
    assert d.status_rohtext == "Geschlossen"


@pytest.mark.req("P58", ak=2)
def test_p58_ersetzt_die_handloipe_der_gemeinde():
    hand, _ = lauf("jachenau")
    web, _ = lauf("toelzerland")
    eintraege = []
    for q, r in (("jachenau", hand), ("toelzerland", web)):
        for i, d in enumerate(r.loipen):
            eintraege.append(Eintrag(id=len(eintraege) + 1, name=d.name, quelle=q, rang=quelle(q)["rang"], gebiet=d.gebiet_slug,
                                     gebiet_name="Jachenau", lat=d.lat, lon=d.lon, region="isarwinkel"))
    assert quelle("toelzerland")["rang"] < quelle("jachenau")["rang"]
    web_id = next(e.id for e in eintraege if e.quelle == "toelzerland")
    hand_id = next(e.id for e in eintraege if e.quelle == "jachenau")
    assert finde_dubletten(eintraege) == {hand_id: web_id}


@pytest.mark.req("P58", ak=3)
def test_p58_warnung_bei_fehlender_oder_umgebauter_seite():
    q = quelle("toelzerland")
    fehlt = ToelzerlandAdapter().run(q["base_url"], q["config"], FixtureFetcher("toelzerland", q["base_url"], stand="1999-01-01"))
    assert fehlt.loipen == [] and fehlt.warnungen and not fehlt.vollstaendig
    kaputt = ToelzerlandAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "toelzerland", q["base_url"], ersetze={"a-jachental-loipe": "<html><body>Umbau</body></html>"}))
    assert kaputt.loipen == [] and "Seitenaufbau" in kaputt.warnungen[0] and not kaputt.vollstaendig
    seite = JACHENTAL.read_text(encoding="utf-8").replace("tourData__status--closed", "tourData__status--pausiert")
    neu = ToelzerlandAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "toelzerland", q["base_url"], ersetze={"a-jachental-loipe": seite}))
    assert neu.loipen[0].status == Status.UNBEKANNT and neu.loipen[0].unbekannte_begriffe == [("status", "Geschlossen")]


@pytest.mark.req("P58", ak=4)
def test_p58_oeffentlich_und_offen_nur_mit_beleg():
    q = quelle("toelzerland")
    assert q["nutzung"]["erlaubnis"] in ("ausstehend", "liegt_vor")  # Stefan 25.12.2026: oeffentlich zeigen
    assert q["config"]["offen_beleg"] == "pflicht"
    assert "jachenau" in gebiete() and regionen()  # Gebiet der Quelle existiert


# ---------- P70 ----------

@pytest.mark.req("P70", ak=1)
def test_p70_vier_ortsseiten_als_eigene_quelle():
    q = quelle("myswitzerland-zweitweg")
    assert (q["rang"], q["nutzung"]["erlaubnis"], q["adapter"]) == (5, "ausstehend", "myswitzerland")
    assert q["rang"] > quelle("engadin")["rang"]  # tourinfra fuehrt
    r, fetcher = lauf("myswitzerland-zweitweg")
    assert not r.warnungen and len(fetcher.abgerufen) == 4
    assert {d.gebiet_slug for d in r.loipen} == {"st-moritz", "davos", "klosters", "obergoms"}
    assert len(r.loipen) == 171
    assert not [u for d in r.loipen for u in d.unbekannte_begriffe]  # "fahrbar-gut" ist bekannt (normalisierung.py)
    assert len({(d.gebiet_slug, d.source_key) for d in r.loipen}) == len(r.loipen)
    bekannt = gebiete()  # einmal lesen, nicht je Loipe
    assert all(d.gebiet_slug in bekannt for d in r.loipen)


@pytest.mark.req("P70", ak=2)
def test_p70_jede_loipe_hat_einen_tourinfra_eintrag():
    zweit, _ = lauf("myswitzerland-zweitweg")
    gb, rg = gebiete(), regionen()
    eintraege = []

    def aufnehmen(key, ergebnis):
        for d in ergebnis.loipen:
            g = gb[d.gebiet_slug]
            eintraege.append(Eintrag(id=len(eintraege) + 1, name=d.name, quelle=key, rang=quelle(key)["rang"], gebiet=d.gebiet_slug,
                                     gebiet_name=g["name"], lat=d.lat, lon=d.lon, region=g["region"],
                                     laenge_km=d.laenge_km))
    for key in ("engadin", "davos-klosters", "goms"):
        aufnehmen(key, lauf(key)[0])
    anzahl_tourinfra = len(eintraege)
    aufnehmen("myswitzerland-zweitweg", zweit)
    verdeckt = finde_dubletten(eintraege)
    zweit_ids = {e.id for e in eintraege[anzahl_tourinfra:]}
    ohne = [e.name for e in eintraege[anzahl_tourinfra:] if e.id not in verdeckt]
    assert all(verdeckt[i] <= anzahl_tourinfra for i in zweit_ids if i in verdeckt)  # nur tourinfra fuehrt
    # Schnappschuss der tourinfra-Daten ist vom 13.11., die neue Loipe "Saisonstart Loipe" gab es damals noch nicht
    assert set(ohne) <= {"Saisonstart Loipe"}, ohne
    assert rg  # Regionen laden


@pytest.mark.req("P70", ak=3)
def test_p70_stand_laut_quelle():
    r, _ = lauf("myswitzerland-zweitweg")
    zeit = ZoneInfo("Europe/Zurich")
    staende = {d.gebiet_slug: d.quelle_aktualisiert_at for d in r.loipen}
    assert staende == {"st-moritz": datetime(2026, 12, 19, 20, 15, tzinfo=zeit), "davos": datetime(2026, 12, 19, 20, 2, tzinfo=zeit),
                       "klosters": datetime(2026, 12, 19, 20, 2, tzinfo=zeit), "obergoms": datetime(2026, 12, 19, 13, 55, tzinfo=zeit)}
