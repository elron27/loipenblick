"""Altenberg (Osterzgebirge): Stammdaten von Hand, Zustand unbekannt, nur Testversion (Stefan 25.12.2026)."""

import pytest

from loipen.adapters import ADAPTERS
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status, Technik


def _quelle() -> dict:
    return {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}["altenberg-portal"]


@pytest.mark.req("P98", ak=1)
@pytest.mark.req("P98", ak=2)
def test_altenberg_23_strecken_ohne_abruf_und_ohne_zustand():
    q = _quelle()
    e = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], None)  # kein Abruf
    assert len(e.loipen) == 23 and len({d.source_key for d in e.loipen}) == 23
    assert {d.status for d in e.loipen} == {Status.UNBEKANNT}
    assert {d.gebiet_slug for d in e.loipen} == {"altenberg"}
    assert all(d.source_url.startswith("https://www.wintersport-im-erzgebirge.de/") and "Zustand" in d.hinweis for d in e.loipen)
    assert all(d.technik == Technik.KLASSISCH for d in e.loipen)
    assert round(sum(d.laenge_km or 0 for d in e.loipen)) == 106


@pytest.mark.req("P98", ak=2)
def test_altenberg_nur_testversion_und_gebiet_vorhanden():
    q = _quelle()
    assert q["nutzung"]["erlaubnis"] == "ausstehend" and q["config"]["offen_beleg"] == "pflicht" and q["rang"] == 4
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert gebiete["altenberg"]["region"] == "erzgebirge"
