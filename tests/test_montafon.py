"""P62: Montafon ueber den Oeffnungsstatus von montafon.at (Adapter montafon), nur Testversion.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit dem Schnappschuss vom 17.12.2026:
tests/fixtures/montafon/2026-12-17/langlaufen.html, 37 Loipen, 9 geoeffnet, 28 geschlossen. Kein Stand. Mock: keiner.
"""

import pytest

from loipen.adapters import ADAPTERS
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher

KEY = "montafon"
PFAD = "de/weitere-erlebnisse/langlaufen"


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == KEY)


def lauf(ersetze: dict | None = None):
    q = quelle()
    fetcher = FixtureFetcher(KEY, q["base_url"], seiten=SEITEN_QUELLEN[KEY], ersetze=ersetze)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher)


@pytest.mark.req("P62", ak=1)
def test_p62_loipen_mit_status_technik_und_gebiet():
    e = lauf()
    assert e.vollstaendig and e.warnungen == []
    assert len(e.loipen) == 37 and len({d.source_key for d in e.loipen}) == 37
    assert sum(d.status == Status.OFFEN for d in e.loipen) == 9
    assert sum(d.status == Status.GESCHLOSSEN for d in e.loipen) == 28
    nach = {d.name: d for d in e.loipen}
    lifinar = nach["Nr. 10: Große Lifinar Runde (klassisch & skating)"]
    assert (lifinar.status, lifinar.technik, lifinar.gebiet_slug) == (Status.OFFEN, Technik.BEIDES, "montafon-gaschurn")
    assert nach["Nr. 9: Dorfrunde Partenen (klassisch)"].technik == Technik.KLASSISCH  # "Nr. 9" ohne Doppelpunkt
    assert nach["Nr. 1: Loipe Bielerhöhe-Galtür"].gebiet_slug == "montafon-silvretta"
    assert nach["Nr. 25: Dorfloipe Silbertal (klassisch)"].gebiet_slug == "montafon-silbertal"
    assert nach["Verbindungsloipe Tschagguns-Vandans"].gebiet_slug == "montafon-tschagguns"
    assert nach["Nr. 41: Große St. Anton Runde (klassisch & skating)"].gebiet_slug == "montafon-vandans"
    assert all(d.quelle_aktualisiert_at is None for d in e.loipen)
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert {d.gebiet_slug for d in e.loipen} == set(quelle()["schliesst"])
    assert all(gebiete[d.gebiet_slug]["region"] == "montafon" for d in e.loipen)


@pytest.mark.req("P62", ak=1)
def test_p62_unbekannter_status_und_fehlende_regel():
    html = (FIXTURES / KEY / "2026-12-17" / "langlaufen.html").read_text(encoding="utf-8")
    html = html.replace("item--status item--status--closed", "item--status item--status--prepared", 1)
    html = html.replace("Nr. 40: Dorfrunde Vandans", "Nr. 40: Dorfrunde Bludenz", 1)
    e = lauf(ersetze={PFAD: html})
    erste = e.loipen[0]
    assert erste.status == Status.UNBEKANNT and erste.unbekannte_begriffe == [("status", "item--status item--status--prepared")]
    bludenz = next(d for d in e.loipen if "Bludenz" in d.name)
    assert bludenz.gebiet_slug == "montafon-schruns" and e.warnungen == ["Loipe ohne Gebietsregel: Nr. 40: Dorfrunde Bludenz (klassisch)"]


@pytest.mark.req("P62", ak=2)
def test_p62_leere_seite_ist_warnung():
    e = lauf(ersetze={PFAD: "<html><body><summary>Öffnungsstatus</summary></body></html>"})
    assert e.loipen == [] and not e.vollstaendig and len(e.warnungen) == 1


@pytest.mark.req("P62", ak=3)
def test_p62_nur_test_offen_beleg_und_kontaktliste():
    q = quelle()
    assert q["nutzung"]["erlaubnis"] == "liegt_vor" and q["config"]["offen_beleg"] == "quelle_belegt"  # Ausnahme 23.12.2026
    assert "web2print_pdf" in (FIXTURES / KEY / "2026-12-17" / "robots.txt").read_text(encoding="utf-8")
    assert "P62" in (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")


@pytest.mark.req("P62", ak=1)
def test_p62_listenseiten_ergaenzen_laenge_schwierigkeit_rundkurs_und_detaillink():
    """Die Loipenkarten (9 je Seite, Seitenlinks ?page=2..5) liefern Laenge, Schwierigkeit, Rundtour und Detailseite."""
    f = FixtureFetcher(KEY, quelle()["base_url"], seiten=SEITEN_QUELLEN[KEY])
    e = ADAPTERS[quelle()["adapter"]].run(quelle()["base_url"], quelle()["config"], f)
    assert e.warnungen == [] and len(e.loipen) == 37
    assert [u.rsplit("page=", 1)[-1] for u in f.abgerufen if "page=" in u] == ["2", "3", "4", "5"]
    nach = {d.name: d for d in e.loipen}
    assert all(d.laenge_km is not None and d.schwierigkeit != Schwierigkeit.UNBEKANNT for d in e.loipen
               if not d.name.startswith("Verbindungsloipe Silvretta"))
    k = nach["Nr. 1: Loipe Bielerhöhe-Galtür"]
    assert (k.laenge_km, k.schwierigkeit, k.rundkurs) == (7.89, Schwierigkeit.MITTEL, None)
    assert k.source_url == "https://www.montafon.at/de/nr-1-loipe-bielerhoehe-galtuer-1_vc27173"
    assert nach["Nr. 26: Panoramaloipe Kristberg (klassisch)"].laenge_km == 11.0
    assert nach["Nr. 40: Dorfrunde Vandans (klassisch)"].rundkurs is True
    verbindung = nach["Verbindungsloipe Silvretta-Höhenloipe - Madlenerhaus-Loipe"]
    assert verbindung.laenge_km == 1.5 and verbindung.schwierigkeit == Schwierigkeit.MITTEL


@pytest.mark.req("P62", ak=1)
def test_p62_fehlende_listenseite_ist_nur_eine_warnung():
    f = FixtureFetcher(KEY, quelle()["base_url"], seiten={k: v for k, v in SEITEN_QUELLEN[KEY].items() if "page=3" not in k})
    e = ADAPTERS[quelle()["adapter"]].run(quelle()["base_url"], quelle()["config"], f)
    assert e.vollstaendig and len(e.loipen) == 37 and len(e.warnungen) == 1 and "Listenseite 3" in e.warnungen[0]
    assert next(d for d in e.loipen if d.name.startswith("Nr. 25")).laenge_km is None


@pytest.mark.req("P62", ak=4)
def test_p62_detailseiten_liefern_parkplatz_licht_und_strecke():
    """Schnappschuss vom 22.12.2026: Rifabecken Runde (beleuchtet), Grosse Trantrauas Runde (nennt nur die Nachbarloipe), Gantschier."""
    from scripts.montafon_details import KEIN_LICHT, eintrag
    from loipen.montafon_text import lies_detail
    ordner = FIXTURES / "montafon" / "2026-12-22"
    rifa, tran, gant = (lies_detail((ordner / f"{n}.html").read_text(encoding="utf-8")) for n in (27174, 27164, 27204))
    assert rifa["name"].startswith("Nr. 12") and rifa["gpx"] == "/de/gpx/27174"
    assert (rifa["nachtloipe"], rifa["parken_kostenlos"]) == (True, True)
    assert tran["nachtloipe"] is None and tran["parken_kostenlos"] is None and "Feuerwehrhauses Gaschurn" in tran["parken"]
    assert gant["parken_kostenlos"] is True and "Kirche Gantschier" in gant["parken"]
    gpx = (ordner / "27174.gpx").read_text(encoding="utf-8")
    e = eintrag(rifa, gpx, "https://www.montafon.at/x", "2026-12-22")
    assert e["nachtloipe"] is True and "hinweise" not in e and len(e["verlauf"]) > 50
    assert (e["lat"], e["lon"]) == pytest.approx((46.974, 10.042), abs=1e-3)
    e = eintrag(tran, gpx, "https://www.montafon.at/y", "2026-12-22")
    assert e["nachtloipe"] is False and e["hinweise"]["nachtloipe"] == KEIN_LICHT
