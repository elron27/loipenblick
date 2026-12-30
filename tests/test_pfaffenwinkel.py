"""P56: Pfaffenwinkel (pfaffen-winkel.de), Schnappschuss vom 13.12.2026 (tests/fixtures/pfaffenwinkel/2026-12-13/)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters.pfaffenwinkel import PfaffenwinkelAdapter, parse_gemeinden, parse_gespurt, parse_touren
from loipen.models import Schwierigkeit, Status
from tests.helpers import FIXTURES, FixtureFetcher
from tests.test_nordschwarzwald import lauf, quelle

DIR = FIXTURES / "pfaffenwinkel" / "2026-12-13"
UEBERSICHT = "winter/langlaufen"


def lies(name: str) -> str:
    return (DIR / name).read_text(encoding="utf-8")


@pytest.mark.req("P56", ak=1)
def test_p56_touren_der_gemeindeseiten():
    assert len(parse_gemeinden(lies("langlaufen.html"))) == 12
    peiting = parse_touren(lies("loipen-peiting.html"))
    assert [(t["name"], t["laenge"], t["schwierigkeit"]) for t in peiting] == [
        ("Langlaufloipe Bergwiesen Peiting", 12.0, Schwierigkeit.SCHWER), ("Langlaufloipe Frankenau Peiting", 6.4, Schwierigkeit.MITTEL),
        ("Langlaufloipe Haslach Peiting", 3.3, Schwierigkeit.LEICHT), ("Langlaufloipe Ramsauer Wiesen Peiting", 3.6, Schwierigkeit.LEICHT)]
    r = lauf("pfaffenwinkel", PfaffenwinkelAdapter())
    assert not r.warnungen and r.vollstaendig and len(r.loipen) > 15
    assert {d.gebiet_slug for d in r.loipen} == {"ingenried", "penzberg", "bernbeuren", "hohenfurch", "hohenpeissenberg", "steingaden",
                                                   "altenstadt", "wildsteig", "boebing", "peiting", "rottenbuch"}  # ohne Bad Bayersoien
    assert len({d.source_key for d in r.loipen}) == len(r.loipen)


@pytest.mark.req("P56", ak=2)
def test_p56_gespurt_satz_mit_stand():
    assert parse_gespurt(lies("langlaufen.html")) == {"keine": ["Rottenbuch"], "gespurt": None, "stand": "28.11.2025"}
    r = lauf("pfaffenwinkel", PfaffenwinkelAdapter())
    assert {d.status for d in r.loipen} == {Status.UNBEKANNT}
    rotten = [d for d in r.loipen if d.gebiet_slug == "rottenbuch"]
    assert rotten and all(d.quelle_aktualisiert_at == datetime(2025, 11, 28, tzinfo=ZoneInfo("Europe/Berlin")) for d in rotten)
    assert all(d.quelle_aktualisiert_at is None for d in r.loipen if d.gebiet_slug != "rottenbuch")
    q = quelle("pfaffenwinkel")
    neu = lies("langlaufen.html").replace("Aktuell sind keine Loipen gespurt in: Rottenbuch (Stand: 28.11.2025)",
                                           "Aktuell gespurt in: Peiting und Wildsteig (Stand: 14.12.2026)")
    r2 = PfaffenwinkelAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "pfaffenwinkel", q["base_url"], seiten=__import__("tests.helpers", fromlist=["SEITEN_QUELLEN"]).SEITEN_QUELLEN["pfaffenwinkel"],
        ersetze={UEBERSICHT: neu}))
    offen = {d.gebiet_slug for d in r2.loipen if d.status == Status.OFFEN}
    assert offen == {"peiting", "wildsteig"}


@pytest.mark.req("P56", ak=3)
def test_p56_fehlende_seiten_sind_unvollstaendig():
    q = quelle("pfaffenwinkel")
    from tests.helpers import SEITEN_QUELLEN
    seiten = {k: v for k, v in SEITEN_QUELLEN["pfaffenwinkel"].items() if not k.endswith("loipen-peiting")}
    r = PfaffenwinkelAdapter().run(q["base_url"], q["config"], FixtureFetcher("pfaffenwinkel", q["base_url"], seiten=seiten))
    assert not r.vollstaendig and len(r.warnungen) == 1 and "loipen-peiting" in r.warnungen[0]
    leer = PfaffenwinkelAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "pfaffenwinkel", q["base_url"], seiten=SEITEN_QUELLEN["pfaffenwinkel"], ersetze={UEBERSICHT: "<html></html>"}))
    assert leer.loipen == [] and not leer.vollstaendig and leer.warnungen


@pytest.mark.req("P56", ak=4)
def test_p56_nur_test_und_offen_nur_mit_beleg():
    q = quelle("pfaffenwinkel")
    assert q["config"]["offen_beleg"] == "pflicht" and q["nutzung"]["erlaubnis"] == "ausstehend"
