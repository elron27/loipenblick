"""P61: Kurort Oberwiesenthal (Erzgebirge) ueber die Statusliste der Ortsseite (Adapter feratel_liste), nur Testversion.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit dem Schnappschuss vom 17.12.2026:
tests/fixtures/oberwiesenthal/2026-12-17/langlauf.html, 12 Eintraege (8 Langlaufloipen, 4 Skiwanderwege),
7 geoeffnet, 5 geschlossen. Die Seite nennt keinen Stand. Mock: keiner.
"""

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.feratel_liste import zerlege
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher

KEY = "oberwiesenthal"


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == KEY)


def lauf(ersetze: dict | None = None):
    q = quelle()
    fetcher = FixtureFetcher(KEY, q["base_url"], seiten=SEITEN_QUELLEN[KEY], ersetze=ersetze)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher)


@pytest.mark.req("P61", ak=1)
def test_p61_loipen_mit_status_laenge_und_schwierigkeit():
    e = lauf()
    assert e.vollstaendig and e.warnungen == []
    assert len(e.loipen) == 12 and len({d.source_key for d in e.loipen}) == 12
    assert sum(d.status == Status.OFFEN for d in e.loipen) == 7
    assert sum(d.status == Status.GESCHLOSSEN for d in e.loipen) == 5
    nach = {d.name: d for d in e.loipen}
    l2 = nach["L2 Aussichtsloipe"]
    assert (l2.status, l2.laenge_km, l2.schwierigkeit) == (Status.OFFEN, 6.8, Schwierigkeit.MITTEL)
    assert nach["L1 Kreuzbrückfelsenloipe"].status == Status.GESCHLOSSEN
    assert "Skiwanderweg" in nach["S2 Tellerhäuser Skiwanderweg"].rohtext
    assert all(d.hinweis is None for d in e.loipen)  # frei fuer den Beleg-Hinweis (offen_beleg pflicht)
    assert nach["L6 Zubringer zur Skiarena"].laenge_km == 2.3  # "2,3km" ohne Leerzeichen
    assert all(d.gebiet_slug == "oberwiesenthal" and d.quelle_aktualisiert_at is None for d in e.loipen)
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert gebiete["oberwiesenthal"]["region"] == "erzgebirge"


@pytest.mark.req("P61", ak=1)
def test_p61_zerlegen_und_unbekannter_status():
    assert zerlege("S4 Skimagistrale zum Deutschen Gehau 6,0 km") == ("S4 Skimagistrale zum Deutschen Gehau", 6.0,
                                                                       Schwierigkeit.UNBEKANNT)
    assert zerlege("L5 Eliteloipen 5,0 km schwer") == ("L5 Eliteloipen", 5.0, Schwierigkeit.SCHWER)
    html = (FIXTURES / KEY / "2026-12-17" / "langlauf.html").read_text(encoding="utf-8")
    html = html.replace('fer_anz status open"> geöffnet', 'fer_anz status inprep"> in Vorbereitung', 1)
    e = lauf(ersetze={"langlauf": html})
    d = e.loipen[1]
    assert d.status == Status.UNBEKANNT and d.unbekannte_begriffe == [("status", "fer_anz status inprep")]


@pytest.mark.req("P61", ak=2)
def test_p61_leere_liste_ist_warnung():
    e = lauf(ersetze={"langlauf": "<html><body><h2>Status der Loipen</h2></body></html>"})
    assert e.loipen == [] and not e.vollstaendig and len(e.warnungen) == 1


@pytest.mark.req("P61", ak=3)
def test_p61_nur_test_und_kontaktliste():
    nutzung = quelle()["nutzung"]
    assert nutzung["erlaubnis"] == "liegt_vor" and nutzung["robots"] == "erlaubt"
    assert "Disallow:\n" in (FIXTURES / KEY / "2026-12-17" / "robots.txt").read_text(encoding="utf-8")
    assert "P61" in (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")


@pytest.mark.req("P61", ak=1)
def test_p61_liste_wird_gepflegt():
    """Beleg fuer offen_beleg quelle_belegt: zwischen 17.12. und 23.12.2026 wechselten zwei der zwoelf Loipen."""
    vorher = {d.name: d.status for d in lauf().loipen}
    nachher = {d.name: d.status for d in lauf(
        {next(iter(SEITEN_QUELLEN[KEY])): (FIXTURES / KEY / "2026-12-23/langlauf.html").read_text(encoding="utf-8")}).loipen}
    assert vorher.keys() == nachher.keys()
    assert {n: nachher[n] for n in vorher if vorher[n] != nachher[n]} == {
        "L2 Aussichtsloipe": Status.GESCHLOSSEN, "S2 Tellerhäuser Skiwanderweg": Status.OFFEN}
    assert quelle()["config"]["offen_beleg"] == "quelle_belegt"
