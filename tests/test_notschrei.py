"""P104 Nordic-Center Notschrei (Loipenbericht), Fixture-Regressionstest nach CLAUDE.md Regel 10.

Schnappschuss vom 25.12.2026 (tests/fixtures/notschrei/2026-12-25/startseite.html): Bericht vom 23.12.2026 08:00, drei Spuren
(Stuebenwasenspur, Schauinslandspur, Haldenspur) und die Nordic-Arena, alle mit Symbol "Nein". Ein anderes Symbol kam nicht vor,
dieser Fall ist nachgestellt. Mock: keiner.
"""

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.notschrei import NotschreiAdapter
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher
from tests.test_wintersport_hohtann import ABRUF, quelle

KEY = "notschrei"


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
    assert q["nutzung"]["erlaubnis"] == "nur_test" and q["nutzung"]["robots"] == "erlaubt"
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert q["config"]["default_gebiet"] in gebiete
