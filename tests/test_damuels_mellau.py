"""P63: Damuels-Mellau ueber den Intermaps-Schneebericht (Adapter intermaps_srm), nur Testversion.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit dem Schnappschuss vom 17.12.2026:
tests/fixtures/damuels-mellau/2026-12-17/snowreport.html, 7 Loipen (4 Damuels offen, 3 Mellau geschlossen),
Stand 17.12.2026 17:00. Mock: keiner.
"""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters import ADAPTERS
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status, Technik
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher

KEY = "damuels-mellau"
PFAD = "reports/damuels/snowreport_damuels.aspx?lang=de"


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == KEY)


def lauf(ersetze: dict | None = None):
    q = quelle()
    fetcher = FixtureFetcher(KEY, q["base_url"], seiten=SEITEN_QUELLEN[KEY], ersetze=ersetze)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher)


def html() -> str:
    return (FIXTURES / KEY / "2026-12-17" / "snowreport.html").read_text(encoding="utf-8")


@pytest.mark.req("P63", ak=1)
def test_p63_loipen_status_laenge_gebiet_und_stand():
    e = lauf()
    assert e.vollstaendig and e.warnungen == []
    assert len(e.loipen) == 7 and len({d.source_key for d in e.loipen}) == 7
    nach = {d.name: d for d in e.loipen}
    tanna = nach["Loipe Tanna, klassisch und skating"]
    assert (tanna.status, tanna.technik, tanna.laenge_km, tanna.gebiet_slug) == (Status.OFFEN, Technik.BEIDES, 1.4, "damuels")
    assert nach["Höhenloipe Stofel skating"].technik == Technik.SKATING
    assert nach["Höhenloipe Unterdamüls"].technik == Technik.UNBEKANNT
    mellau = [d for d in e.loipen if d.gebiet_slug == "mellau"]
    assert len(mellau) == 3 and all(d.status == Status.GESCHLOSSEN for d in mellau)
    assert "Langlaufloipen Mellau" not in nach  # Gruppenzeile ist keine Loipe
    stand = datetime(2026, 12, 17, 17, 0, tzinfo=ZoneInfo("Europe/Berlin"))
    assert all(d.quelle_aktualisiert_at == stand for d in e.loipen)
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert {d.gebiet_slug for d in e.loipen} == set(quelle()["schliesst"])
    assert all(gebiete[d.gebiet_slug]["region"] == "bregenzerwald" for d in e.loipen)


def _symbol(seite: str, name: str, code: str) -> str:
    """Setzt das Status-Symbol des Eintrags mit genau diesem Namen."""
    muster = re.compile(r'images/icons/\d+\.png(" />\s*<img [^>]*/>\s*<div>' + re.escape(name) + r"\s*</div>)")
    neu, n = muster.subn(rf"images/icons/{code}.png\1", seite, count=1)
    assert n == 1
    return neu


@pytest.mark.req("P63", ak=1)
def test_p63_vorbereitung_unbekanntes_symbol_und_gruppe_ohne_gebiet():
    seite = _symbol(html(), "Höhenloipe Stofel", "126")
    seite = _symbol(seite, "Loipe Dorf, klassisch und skating", "777")
    seite = seite.replace("<div>Langlaufloipen Mellau</div>", "<div>Langlaufloipen Bezau</div>", 1)
    e = lauf(ersetze={PFAD: seite})
    nach = {d.name: d for d in e.loipen}
    stofel = nach["Höhenloipe Stofel"]
    assert (stofel.status, stofel.status_rohtext) == (Status.GESCHLOSSEN, "in Vorbereitung")
    dorf = nach["Loipe Dorf, klassisch und skating"]
    assert dorf.status == Status.UNBEKANNT and dorf.unbekannte_begriffe == [("status", "Symbol 777")]
    assert dorf.gebiet_slug == "damuels" and e.warnungen == ["Loipengruppe ohne Gebiet: Langlaufloipen Bezau"]


@pytest.mark.req("P63", ak=2)
def test_p63_seite_ohne_langlauf_ist_warnung():
    e = lauf(ersetze={PFAD: "<html><body><h3>Rodelbahnen</h3></body></html>"})
    assert e.loipen == [] and not e.vollstaendig and len(e.warnungen) == 1


@pytest.mark.req("P63", ak=3)
def test_p63_nur_test_p17_ausnahme_und_kontaktliste():
    q = quelle()
    assert q["nutzung"]["erlaubnis"] == "liegt_vor" and q["nutzung"]["p17_ausnahme"]  # Zustimmung 19.12.2026
    assert (CONFIG_DIR.parent / q["nutzung"]["beleg"]).is_file()
    assert q["config"]["offen_beleg"] == "pflicht"
    assert "Allow: /" in (FIXTURES / KEY / "2026-12-17" / "robots-damuels.txt").read_text(encoding="utf-8")
    assert "P63" in (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")
