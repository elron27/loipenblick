"""P104 Nordic-Center Notschrei (Loipenbericht), Fixture-Regressionstest nach CLAUDE.md Regel 10.

Schnappschuss vom 25.12.2026 (tests/fixtures/notschrei/2026-12-25/startseite.html): Bericht vom 23.12.2026 08:00, drei Spuren
(Stuebenwasenspur, Schauinslandspur, Haldenspur) und die Nordic-Arena, alle mit Symbol "Nein". Ein anderes Symbol kam nicht vor,
dieser Fall ist nachgestellt. Mock: keiner.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.notschrei import NotschreiAdapter
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher

KEY = "notschrei"
BERLIN = ZoneInfo("Europe/Berlin")
ABRUF = datetime(2026, 12, 25, 10, 0, tzinfo=BERLIN)


def quelle(key: str) -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == key)


def lauf(ersetze: dict | None = None):
    q = quelle(KEY)
    fetcher = FixtureFetcher(KEY, q["base_url"], seiten=SEITEN_QUELLEN[KEY], ersetze=ersetze)
    return NotschreiAdapter(uhr=lambda: ABRUF.timestamp()).run(q["base_url"], q["config"], fetcher)


def seite() -> str:
    from tests.helpers import FIXTURES
    return (FIXTURES / KEY / "2026-12-25" / "startseite.html").read_text(encoding="utf-8")


@pytest.mark.req("P104", ak=1)
def test_p104_nein_mit_aktuellem_bericht_ist_geschlossen_haldenspur_wird_aufgeteilt():
    e = lauf()
    namen = {d.name: d for d in e.loipen}
    assert set(namen) == {"Stübenwasenspur", "Schauinslandspur", "Haldenspur kurz", "Haldenspur mittel", "Haldenspur lang"}
    assert all(d.status == Status.GESCHLOSSEN and not d.unbekannte_begriffe for d in e.loipen)
    assert all(d.quelle_aktualisiert_at.strftime("%d.%m.%Y %H:%M") == "23.12.2026 08:00" for d in e.loipen)
    assert all(d.gebiet_slug == "hochschwarzwald" for d in e.loipen)
    assert ADAPTERS["notschrei"] is not None


@pytest.mark.req("P104", ak=1)
def test_p104_anderes_symbol_oder_alter_bericht_wird_nie_offen():
    fremd = seite().replace("loipenstatus/Nein.png", "loipenstatus/Ja.png", 1)
    e = lauf({"": fremd})
    erste = next(d for d in e.loipen if d.name == "Stübenwasenspur")
    assert erste.status == Status.UNBEKANNT and ("status", "Ja") in erste.unbekannte_begriffe
    assert not any(d.status == Status.OFFEN for d in e.loipen)
    alt = lauf({"": seite().replace("23.12.2026 - 08:00", "04.04.2026 - 08:00")})
    assert all(d.status == Status.UNBEKANNT for d in alt.loipen)


@pytest.mark.req("P104", ak=2)
def test_p104_seitenaufbau_geaendert_gibt_warnung_und_quelle_ist_nur_test():
    e = lauf({"": "<html></html>"})
    assert not e.loipen and e.warnungen and e.vollstaendig is False
    q = quelle(KEY)
    assert q["nutzung"]["erlaubnis"] == "liegt_vor" and q["rang"] > quelle("loipenportal")["rang"] and q["nutzung"]["robots"] == "erlaubt"
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert q["config"]["default_gebiet"] in gebiete


@pytest.mark.req("P104", ak=2)
def test_p104_fehlendes_oder_ungueltiges_oder_zukuenftiges_datum_ist_unvollstaendig_und_unbekannt():
    for datum in ("Letzte Aktualisierung:", "31.02.2026 - 08:00"):
        html = seite().replace("23.12.2026 - 08:00", "31.02.2026 - 08:00") if datum[0].isdigit() else seite().replace("Letzte Aktualisierung", "Stand")
        e = lauf({"": html})
        assert e.vollstaendig is False and e.warnungen
        assert all(d.status == Status.UNBEKANNT for d in e.loipen)
    zukunft = lauf({"": seite().replace("23.12.2026 - 08:00", "23.12.2027 - 08:00")})
    assert zukunft.vollstaendig is False and all(d.status == Status.UNBEKANNT for d in zukunft.loipen)


@pytest.mark.req("P104", ak=1)
def test_p104_text_gehoert_zur_eigenen_spur_und_fremdes_symbol_zaehlt_je_spur_einmal():
    html = seite().replace("loipenstatus/Nein.png", "loipenstatus/Ja.png?v=2", 3)
    e = lauf({"": html})
    assert [d.unbekannte_begriffe for d in e.loipen if d.name.startswith("Haldenspur")].count([("status", "Ja")]) == 1
    erste = next(d for d in e.loipen if d.name == "Stübenwasenspur")
    zweite = next(d for d in e.loipen if d.name == "Schauinslandspur")
    assert erste.status_rohtext.startswith("Ja: Sobald") and zweite.status_rohtext.startswith("Ja: Sobald")
    ohne_text = seite().replace('<span class="loipenzustandtext">', '<span class="egal">', 1)
    e2 = lauf({"": ohne_text})
    assert next(d for d in e2.loipen if d.name == "Stübenwasenspur").status_rohtext == "Nein:"
