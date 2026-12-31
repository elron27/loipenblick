"""P106: Schneebericht Reit im Winkl (reitimwinkl.de), Schnappschuss vom 31.12.2026."""

from datetime import datetime
from pathlib import Path

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.reitimwinkl import ReitImWinklAdapter
from loipen.models import Status, Technik
from tests.test_nordschwarzwald import lauf, quelle


def _seite() -> str:
    return (Path(__file__).parent / "fixtures/reitimwinkl/2026-12-31/schneebericht.html").read_text(encoding="utf-8")


@pytest.mark.req("P106", ak=1)
def test_p106_21_loipen_mit_zustand_aus_symbol_und_stand_der_seite():
    r = lauf("reitimwinkl", ReitImWinklAdapter())
    assert isinstance(ADAPTERS["reitimwinkl"], ReitImWinklAdapter)
    assert len(r.loipen) == 21 and not r.warnungen and r.vollstaendig  # nur die Gruppe Loipen, keine Wanderwege
    assert not [d for d in r.loipen if d.unbekannte_begriffe]
    zahl = {s: sum(1 for d in r.loipen if d.status == s) for s in Status}
    assert zahl[Status.OFFEN] == 6 and zahl[Status.EINGESCHRAENKT] == 7 and zahl[Status.GESCHLOSSEN] == 8
    nach = {d.name: d for d in r.loipen}
    sonne = nach["Nr. 2 Sonnen-Loipe klassisch + Skating"]
    assert sonne.status == Status.EINGESCHRAENKT and sonne.status_rohtext == "Bedingt nutzbar"
    assert sonne.laenge_km == 3.8 and sonne.technik == Technik.BEIDES
    assert sonne.source_url == "https://www.reitimwinkl.de/sonnen-loipe" and sonne.gebiet_slug == "reit-im-winkl"
    assert nach["Nr. 7 Grenzland-Loipe klassisch + Skating"].status == Status.OFFEN
    assert nach["Nr. 1 Wellness-Loipe klassisch"].status == Status.GESCHLOSSEN
    assert nach["Nr. 10a Flutlicht-Loipe klassisch + Skating"].nachtloipe is True
    assert {d.quelle_aktualisiert_at.replace(tzinfo=None) for d in r.loipen} == {datetime(2026, 12, 31)}
    assert not [n for n in nach if "Winterwandern" in n or "Premiumweg" in n]


@pytest.mark.req("P106", ak=1)
def test_p106_ohne_stand_oder_mit_zu_wenig_loipen_warnt_die_quelle():
    r = lauf("reitimwinkl", ReitImWinklAdapter(), ersetze={"schneebericht": _seite().replace("Letzte Aktualisierung", "Stand")})
    assert any("Stand" in w for w in r.warnungen)
    assert all(d.quelle_aktualisiert_at is None for d in r.loipen)
    r = lauf("reitimwinkl", ReitImWinklAdapter(), ersetze={"schneebericht": _seite().replace("snowInfo__group__title", "x__title")})
    assert r.loipen == [] and not r.vollstaendig


@pytest.mark.req("P106", ak=2)
def test_p106_quelle_fuehrt_vor_chiemgau_web_und_ist_ausstehend():
    q, cw = quelle("reitimwinkl"), quelle("chiemgau-web")
    assert q["rang"] < cw["rang"] and q["config"]["default_gebiet"] == "reit-im-winkl"
    assert q["nutzung"]["erlaubnis"] == "liegt_vor" and q["nutzung"]["beleg"].endswith("chiemgau-2026-12-08.md") and q["nutzung"]["robots"] == "erlaubt"


@pytest.mark.req("P106", ak=2)
def test_p106_gesamtlauf_gleiche_loipen_nur_einmal_mit_stand_der_seite(session):
    """Mit allen Beispielseiten: die Loipen von reitimwinkl.de fallen mit chiemgau-web zusammen, führen und tragen Stand und Lage."""
    from loipen.generator.daten import baue
    from loipen.konfig import CONFIG_DIR
    from tests.helpers import lade_alle_fixtures
    from tests.test_plausibel import JETZT

    lade_alle_fixtures(session, JETZT)
    daten = baue(session, JETZT, CONFIG_DIR, oeffentlich=True)
    reit = [l for r in daten["regionen"].values() for g in r["gebiete"] if g["slug"] == "reit-im-winkl" for l in g["loipen"]]
    namen = [l["name"] for l in reit]
    assert len(namen) == len(set(namen))
    grenzland = next(l for l in reit if "Grenzland" in l["name"])
    assert grenzland["quelle"]["name"] == "Tourist-Info Reit im Winkl (Schneebericht)"
    assert grenzland["quelle"]["url"] == "https://www.reitimwinkl.de/grenzland-loipe" and grenzland["status"] == "offen"
    assert grenzland["quelle_stand"]
    assert any(a["quelle"].startswith("Chiemgau Tourismus") for a in grenzland["auch_bei"])
    assert grenzland["lat"] is not None
