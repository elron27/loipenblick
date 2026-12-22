"""P60: Thueringer Wald und Sauerland ueber das Loipenportal (gleicher Adapter wie P48), nur Testversion.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit den Schnappschuessen vom 17.12.2026:
tests/fixtures/loipenportal-mittelgebirge/2026-12-17/ (Regionsseiten thueringerwald und sauerland plus Streckenskripte).
Thueringer Wald: 133 Loipen, 90 geschlossen, 1 offen (DKB-Skisport-HALLE Oberhof), Stand 16./17.12.2026.
Sauerland: 116 Loipen, 12 geschlossen, Rest ohne Status. Mock: keiner.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.loipenportal_strecke import lies_skript
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher

KEY = "loipenportal-mittelgebirge"


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == KEY)


def lauf(ersetze: dict | None = None):
    q = quelle()
    fetcher = FixtureFetcher(KEY, q["base_url"], seiten=SEITEN_QUELLEN[KEY], ersetze=ersetze)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher)


@pytest.mark.req("P60", ak=1)
def test_p60_alle_orte_zugeordnet_und_gebiete_vorhanden():
    e = lauf()
    assert e.vollstaendig and e.warnungen == []
    assert len(e.loipen) == 249
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    nach = {}
    for d in e.loipen:
        nach.setdefault(d.gebiet_slug, []).append(d)
    assert set(nach) <= set(gebiete)
    assert sum(len(v) for k, v in nach.items() if gebiete[k]["region"] == "thueringer-wald") == 133
    assert sum(len(v) for k, v in nach.items() if gebiete[k]["region"] == "sauerland") == 116
    assert len(nach["tw-oberhof-schneekopf"]) == 21 and len(nach["sl-winterberg"]) == 14
    # Jeder Ort der Seite steht in gebiet_map, kein Ort wird stillschweigend verworfen
    assert len(set(quelle()["config"]["gebiet_map"].values())) == 28


@pytest.mark.req("P60", ak=2)
def test_p60_status_stand_und_strecke():
    e = lauf()
    nach_status = {}
    for d in e.loipen:
        nach_status.setdefault(d.status, []).append(d)
    assert {s: len(v) for s, v in nach_status.items()} == {Status.UNBEKANNT: 146, Status.GESCHLOSSEN: 102, Status.OFFEN: 1}
    offen = nach_status[Status.OFFEN][0]
    assert offen.name == "DKB-Skisport-HALLE Oberhof" and offen.gebiet_slug == "tw-oberhof-schneekopf"
    assert offen.technik == Technik.BEIDES and offen.laenge_km == 1.24
    assert offen.quelle_aktualisiert_at == datetime(2026, 12, 17, 8, 42, tzinfo=ZoneInfo("Europe/Berlin"))
    # Unbekannt bleibt unbekannt und hat keinen Stand
    assert all(d.quelle_aktualisiert_at is None for d in nach_status[Status.UNBEKANNT])
    # Streckenverlauf fuer alle Loipen, auch noerdlich von 51 Grad (Sauerland, bis 17.12.2026 herausgefiltert)
    assert all(d.verlauf for d in e.loipen)
    assert any(la > 51.2 for d in e.loipen if d.gebiet_slug == "sl-brilon" for la, _ in d.verlauf)


@pytest.mark.req("P60", ak=2)
def test_p60_kaputte_linie_ausserhalb_deutschlands_faellt_weg():
    js = (FIXTURES / KEY / "2026-12-17" / "sau-loipen_data.js").read_text(encoding="utf-8")
    assert len(lies_skript(js)) == 116
    # "_ibE_seK" = Punkt bei 1.0 / 2.0 Grad (Golf von Biskaya): faellt weg
    assert lies_skript('{zid:"1",sid:"9",points:"_ibE_seK_ibE_seK"}') == {}


@pytest.mark.req("P60", ak=3)
def test_p60_nur_test_und_kontaktliste():
    nutzung = quelle()["nutzung"]
    assert nutzung["erlaubnis"] == "liegt_vor" and nutzung["robots"] == "erlaubt"
    assert (FIXTURES / KEY / "2026-12-17" / "robots.txt").read_text(encoding="utf-8").find("404 Not Found") > 0
    kontakt = (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")
    assert "P60" in kontakt


@pytest.mark.req("P60", ak=2)
def test_p60_schwierigkeit_und_beleuchtete_loipen():
    e = lauf()
    zahl = {s: sum(1 for d in e.loipen if d.schwierigkeit == s) for s in Schwierigkeit}
    assert zahl == {Schwierigkeit.LEICHT: 77, Schwierigkeit.MITTEL: 111, Schwierigkeit.SCHWER: 29, Schwierigkeit.UNBEKANNT: 32}
    assert not any(d.unbekannte_begriffe for d in e.loipen)
    assert {d.name for d in e.loipen if d.nachtloipe} == {
        "Loipengarten alte Ruhl Schanzenanlage", "Loipengarten Masserberg", "Nachtloipe und Technikparcour am Sportplatz"}
