"""Oberaudorf und Kiefersfelden (30.11.2026): Handloipen ohne Zustandsquelle.

Mock: es gibt nichts abzurufen, die Daten stammen aus config/sources.yaml (Handrecherche, Quelle je Loipe).
"""

import pytest
from sqlalchemy import select

from loipen.adapters import ADAPTERS
from loipen.konfig import CONFIG_DIR, abgleichen, lade_yaml, pruefe
from loipen.models import Status


def quellen():
    return {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}


class KeinAbruf:
    def get(self, url):
        raise AssertionError("Handloipen rufen nichts ab")

    get_bytes = get


@pytest.mark.req("P1", ak=1)
def test_oberaudorf_loipen_aus_der_konfiguration():
    q = quellen()["oberaudorf"]
    erg = ADAPTERS["handloipen"].run(q["base_url"], q["config"], KeinAbruf())
    assert [d.name for d in erg.loipen][:2] == ["Dorfloipe Oberaudorf", "Dorfloipe Niederaudorf"]
    assert len(erg.loipen) == 6
    assert round(sum(d.laenge_km for d in erg.loipen), 1) == 10.5
    assert {d.gebiet_slug for d in erg.loipen} == {"oberaudorf"}
    assert all(d.status == Status.UNBEKANNT for d in erg.loipen)
    assert erg.vollstaendig and not erg.warnungen


@pytest.mark.req("P1", ak=1)
def test_kiefersfelden_loipen_mit_hinweis_geschlossen():
    q = quellen()["kiefersfelden-tourismus"]
    erg = ADAPTERS["handloipen"].run(q["base_url"], q["config"], KeinAbruf())
    namen = {d.name: d for d in erg.loipen}
    muehlau = namen["Loipe Mühlau / Dörfl (Hochtal Mühlau)"]
    assert muehlau.laenge_km == 8.2 and muehlau.gebiet_slug == "kiefersfelden"
    assert "geschlossen bis zur Saison 2026/27" in muehlau.hinweis
    assert "Café Dörfl" in muehlau.startpunkt
    assert "geschlossen bis zur Saison 2026/27" in namen["Loipe Laiming (Bippenwald)"].hinweis


@pytest.mark.req("P1", ak=1)
def test_konfiguration_ist_widerspruchsfrei_und_nur_test(session):
    s, g = lade_yaml(CONFIG_DIR / "sources.yaml"), lade_yaml(CONFIG_DIR / "gebiete.yaml")
    assert pruefe(s, g) == []
    for key in ("oberaudorf", "kiefersfelden-tourismus"):
        assert quellen()[key]["nutzung"]["erlaubnis"] in ("nur_test", "ausstehend")
    slugs = {x["slug"] for x in g["gebiete"]}
    assert {"oberaudorf", "kiefersfelden"} <= slugs
    abgleichen(session, s, g)
