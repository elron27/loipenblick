"""P59: Berchtesgadener Land ueber den Intermaps-Wintersportbericht (Layout basic_report), nur Testversion.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit dem Schnappschuss vom 17.12.2026:
tests/fixtures/berchtesgaden-schneebericht/2026-12-17/Berchtesgaden.html, 27 Loipen in 6 Loipengebieten, eine offen
(Stadionrunde klein am Aschauerweiher), Stand "letzte Aktualisierung: 17.12.2026 09:04".
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters import ADAPTERS
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher

PFAD = "Berchtesgaden/Berchtesgaden.aspx?lang=de"


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == "berchtesgaden-schneebericht")


def lauf(ersetze: dict | None = None):
    q = quelle()
    fetcher = FixtureFetcher("berchtesgaden-schneebericht", q["base_url"],
                             seiten=SEITEN_QUELLEN["berchtesgaden-schneebericht"], ersetze=ersetze)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher), fetcher


@pytest.mark.req("P59", ak=1)
def test_p59_loipen_mit_status_km_schwierigkeit_und_stand():
    erg, fetcher = lauf()
    assert fetcher.abgerufen == ["https://sdds4.intermaps.com/" + PFAD]
    assert erg.warnungen == []
    assert len(erg.loipen) == 27
    nach_name = {(d.loipengebiet, d.name): d for d in erg.loipen}
    offen = nach_name[("Langlaufzentrum Aschauerweiher", "Stadionrunde klein")]
    assert offen.status == Status.OFFEN and offen.laenge_km == 0.7 and offen.gespurt_gesamt_km == 0.7
    assert offen.gebiet_slug == "bischofswiesen" and offen.schwierigkeit == Schwierigkeit.LEICHT
    assert [d.name for d in erg.loipen if d.status == Status.OFFEN] == ["Stadionrunde klein"]
    seerunde = nach_name[("Höhenloipen Taubensee", "Seerunde")]
    assert seerunde.gebiet_slug == "ramsau" and seerunde.technik == Technik.SKATING
    assert seerunde.schwierigkeit == Schwierigkeit.MITTEL and seerunde.laenge_km == 2.0
    assert nach_name[("Loipen Scharitzkehl", "Kehlsteinrunde")].schwierigkeit == Schwierigkeit.SCHWER
    assert {d.gebiet_slug for d in erg.loipen} == {"berchtesgaden", "bischofswiesen", "marktschellenberg", "ramsau",
                                                    "schoenau-am-koenigssee"}
    stand = datetime(2026, 12, 17, 9, 4, tzinfo=ZoneInfo("Europe/Berlin"))
    assert all(d.quelle_aktualisiert_at == stand for d in erg.loipen)
    assert "Zustand gut" in offen.rohtext
    assert len({d.source_key for d in erg.loipen}) == 27


@pytest.mark.req("P59", ak=1)
def test_p59_in_vorbereitung_und_unbekanntes_symbol():
    seite = FixtureFetcher("berchtesgaden-schneebericht", "https://sdds4.intermaps.com",
                           seiten=SEITEN_QUELLEN["berchtesgaden-schneebericht"]).get("https://sdds4.intermaps.com/" + PFAD)
    kopf, _, langlauf = seite.partition("<h1>LANGLAUFEN</h1>")
    teile = langlauf.split('<img class="icon" src="./Icons/closed.png">', 2)
    seite = kopf + "<h1>LANGLAUFEN</h1>" + teile[0] + '<img class="icon" src="./Icons/inprep.png">' + teile[1] + \
        '<img class="icon" src="./Icons/rainbow.png">' + teile[2]
    erg, _ = lauf(ersetze={PFAD: seite})
    erste, zweite = erg.loipen[0], erg.loipen[1]
    assert erste.status == Status.GESCHLOSSEN and erste.status_rohtext == "in Vorbereitung"
    assert zweite.status == Status.UNBEKANNT and zweite.unbekannte_begriffe


@pytest.mark.req("P59", ak=2)
def test_p59_unbekanntes_loipengebiet_und_leerer_bericht_warnen():
    seite = FixtureFetcher("berchtesgaden-schneebericht", "https://sdds4.intermaps.com",
                           seiten=SEITEN_QUELLEN["berchtesgaden-schneebericht"]).get("https://sdds4.intermaps.com/" + PFAD)
    erg, _ = lauf(ersetze={PFAD: seite.replace("Loipen Scharitzkehl", "Loipen Neuland")})
    assert any("Neuland" in w for w in erg.warnungen)
    assert {d.gebiet_slug for d in erg.loipen if d.loipengebiet == "Loipen Neuland"} == {"berchtesgaden"}
    leer, _ = lauf(ersetze={PFAD: "<html></html>"})
    assert not leer.loipen and len(leer.warnungen) == 2


@pytest.mark.req("P59", ak=3)
def test_p59_nur_test_mit_p17_ausnahme_und_kontakt():
    q = quelle()
    assert q["nutzung"]["erlaubnis"] == "liegt_vor" and q["nutzung"]["p17_ausnahme"]  # Zustimmung 19.12.2026
    assert (CONFIG_DIR.parent / q["nutzung"]["beleg"]).is_file()
    kontakt = (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")
    assert "Bergerlebnis Berchtesgaden (berchtesgaden.de/schneebericht)" in kontakt
