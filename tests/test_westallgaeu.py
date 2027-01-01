"""P71: Scheidegg, Hittisau und Sulzberg (nur Testversion).

Fixture-Regressionstest (CLAUDE.md Regel 10) mit den Schnappschuessen vom 24.12.2026:
tests/fixtures/scheidegg/2026-12-24/schneebericht.html (3 Loipen, alle "kein Schnee", Stand 24.12.2026 09:00) und
tests/fixtures/bregenzerwald-loipenbericht/2026-12-24/loipenbericht.html (Hittisau 0 km gespurt, Sulzberg "Keine Meldung").
Mock: keiner.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters import ADAPTERS
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status, Technik
from tests.helpers import FixtureFetcher


def quelle(key: str) -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == key)


def lauf(key: str, ersetze: dict | None = None):
    q = quelle(key)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], FixtureFetcher(key, q["base_url"], ersetze=ersetze))


def seite(key: str, name: str) -> str:
    return (FixtureFetcher(key, quelle(key)["base_url"])._lies(quelle(key)["base_url"] + "/" + name)).decode("utf-8")

WALD = {"hittisau", "sulzberg-vorarlberg", "au-schoppernau", "boedele", "bezau", "hochhaederich", "sibratsgfaell", "bizau"}


@pytest.mark.req("P71", ak=1)
def test_p71_scheidegg_liest_drei_loipen_mit_zustand_technik_und_stand():
    e = lauf("scheidegg")
    assert e.vollstaendig and e.warnungen == []
    assert [d.name for d in e.loipen] == ["Oberstein-Loipe", "Hochberg-Loipe", "Hagspiel-Loipe"]
    assert all(d.status == Status.GESCHLOSSEN and d.status_rohtext == "kein Schnee" for d in e.loipen)
    assert all(d.technik == Technik.BEIDES and d.gebiet_slug == "scheidegg" for d in e.loipen)
    stand = datetime(2026, 12, 24, 9, 0, tzinfo=ZoneInfo("Europe/Berlin"))
    assert all(d.quelle_aktualisiert_at == stand for d in e.loipen)
    assert e.loipen[0].hinweis is None and "Parkplatz Waldwelt Skywalk allgäu" in e.loipen[0].rohtext  # Hinweis bleibt frei fuer OFFEN_OHNE_BELEG


@pytest.mark.req("P71", ak=1)
def test_p71_scheidegg_unbekannter_zustand_wird_gemeldet_und_ohne_tabelle_gewarnt():
    html = seite("scheidegg", "schneebericht").replace("<td>kein Schnee</td><td>Parkplatz Waldwelt", "<td>Wunderpiste</td><td>Parkplatz Waldwelt", 1)
    e = lauf("scheidegg", ersetze={"schneebericht": html})
    assert e.loipen[0].status == Status.UNBEKANNT and ("status", "Wunderpiste") in e.loipen[0].unbekannte_begriffe
    gut = seite("scheidegg", "schneebericht").replace("<td>kein Schnee</td><td>Parkplatz Waldwelt", "<td>gut</td><td>Parkplatz Waldwelt", 1)
    assert lauf("scheidegg", ersetze={"schneebericht": gut}).loipen[0].status == Status.OFFEN  # Wort aus normalisierung.ZUSTAND
    leer = lauf("scheidegg", ersetze={"schneebericht": "<html><body>nichts</body></html>"})
    assert leer.loipen == [] and leer.warnungen


@pytest.mark.req("P71", ak=2)
def test_p71_bregenzerwald_bericht_liefert_je_ort_einen_eintrag():
    e = lauf("bregenzerwald-loipenbericht")
    assert e.vollstaendig and e.warnungen == []
    nach = {d.gebiet_slug: d for d in e.loipen}
    assert set(nach) == WALD | {"warth"}
    warth, au = nach["warth"], nach["au-schoppernau"]
    assert (warth.status, warth.gespurt_klassisch_km, warth.gespurt_skating_km, warth.gespurt_gesamt_km) == (Status.OFFEN, 5.8, 11.5, 11.5)
    assert (au.status, au.gespurt_gesamt_km, au.technik) == (Status.OFFEN, 2.0, Technik.BEIDES)
    assert {o for o, d in nach.items() if d.status == Status.UNBEKANNT} == {"sulzberg-vorarlberg", "boedele", "bezau"}
    hittisau, sulzberg = nach["hittisau"], nach["sulzberg-vorarlberg"]
    assert (hittisau.status, hittisau.gespurt_klassisch_km, hittisau.gespurt_skating_km) == (Status.GESCHLOSSEN, 0.0, 0.0)
    assert (sulzberg.status, sulzberg.gespurt_klassisch_km) == (Status.UNBEKANNT, None)
    assert hittisau.quelle_aktualisiert_at is None  # der Bericht nennt keinen Stand im HTML


@pytest.mark.req("P71", ak=2)
def test_p71_gespurte_kilometer_sind_offen_und_fehlender_ort_gibt_warnung():
    html = seite("bregenzerwald-loipenbericht", "berichte/loipenbericht/")
    i = html.index('blog-overview__title">Hittisau')
    j = html.index("<span>0 km</span>", i)
    neu = html[:j] + "<span>5.8 km</span>" + html[j + len("<span>0 km</span>"):]
    d = next(x for x in lauf("bregenzerwald-loipenbericht", ersetze={"berichte/loipenbericht": neu}).loipen if x.gebiet_slug == "hittisau")
    assert d.status == Status.OFFEN and d.gespurt_klassisch_km == 5.8
    q = quelle("bregenzerwald-loipenbericht")
    q["config"]["berichtsorte"] = {"Gibtesnicht": {"gebiet": "hittisau", "name": "X"}}
    e = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], FixtureFetcher("bregenzerwald-loipenbericht", q["base_url"]))
    assert e.loipen == [] and len(e.warnungen) == 2


@pytest.mark.req("P71", ak=3)
def test_p71_quellen_sind_nur_test_gebiete_stehen_in_der_region():
    # Scheidegg hat am 30.12.2026 zugestimmt
    for key, gebiete, erlaubnis in (("scheidegg", {"scheidegg"}, "liegt_vor"), ("bregenzerwald-loipenbericht", WALD, "ausstehend")):
        q = quelle(key)
        assert q["nutzung"]["erlaubnis"] == erlaubnis and set(q["schliesst"]) == gebiete
    assert quelle("bregenzerwald-loipenbericht")["config"]["offen_beleg"] == "pflicht"
    regionen = {g["slug"]: g["region"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert {regionen[o] for o in WALD} == {"bregenzerwald"}
    assert (regionen["scheidegg"], regionen["hittisau"], regionen["sulzberg-vorarlberg"]) == ("westallgaeu", "bregenzerwald", "bregenzerwald")


@pytest.mark.req("P71", ak=2)
def test_p71_bregenzerwald_technik_gesamtkilometer_und_fehlende_felder():
    html = seite("bregenzerwald-loipenbericht", "berichte/loipenbericht/")
    i = html.index('blog-overview__title">Hittisau')
    j0 = html.index("<span>0 km</span>", i)
    j1 = html.index("<span>0 km</span>", j0 + 10)
    nur_skating = html[:j0] + "<span>Keine Meldung</span>" + html[j0 + 17:j1] + "<span>3 km</span>" + html[j1 + 17:]
    d = next(x for x in lauf("bregenzerwald-loipenbericht", ersetze={"berichte/loipenbericht": nur_skating}).loipen if x.gebiet_slug == "hittisau")
    assert (d.status, d.technik, d.gespurt_gesamt_km, d.status_skating, d.status_klassisch) == (Status.OFFEN, Technik.SKATING, 3.0, Status.OFFEN, None)
    nur_null = html[:j0] + "<span>Keine Meldung</span>" + html[j0 + 17:]
    d = next(x for x in lauf("bregenzerwald-loipenbericht", ersetze={"berichte/loipenbericht": nur_null}).loipen if x.gebiet_slug == "hittisau")
    assert d.status == Status.UNBEKANNT  # eine Technik ohne Meldung wird nicht als geschlossen geraten
    umbenannt = html.replace("Loipen gespurt:", "Gespurte Loipen:")
    e = lauf("bregenzerwald-loipenbericht", ersetze={"berichte/loipenbericht": umbenannt})
    assert e.loipen == [] and len(e.warnungen) >= 3  # zwei Orte mit fehlendem Feld und kein Ort uebrig


# ---------- P72: Oberreute (Raum Lindau) ----------

@pytest.mark.req("P72", ak=1)
def test_p72_oberreute_liest_fuenf_loipen_mit_laenge_technik_status_und_stand():
    e = lauf("oberreute")
    assert e.vollstaendig and e.warnungen == []
    assert [(d.name, d.laenge_km) for d in e.loipen] == [
        ("Familien-Loipe", 2.3), ("Sonnen-Loipe", 5.8), ("Höhen-Loipe", 4.5), ("Kremlerbad-Loipe", 4.1),
        ("Verbindungsloipe Oberreute-Sulzberg", 5.8)]
    assert all(d.status == Status.GESCHLOSSEN and d.technik == Technik.BEIDES and d.gebiet_slug == "oberreute" for d in e.loipen)
    assert all(d.quelle_aktualisiert_at == datetime(2026, 2, 23, 10, 30, tzinfo=ZoneInfo("Europe/Berlin")) for d in e.loipen)  # Stand des Vorwinters
    html = seite("oberreute", "langlauf").replace("nicht&nbsp;gespurt", "bestens gespurt", 1)
    e = lauf("oberreute", ersetze={"langlauf": html})
    assert e.loipen[1].status == Status.UNBEKANNT and ("status", "bestens gespurt") in e.loipen[1].unbekannte_begriffe
    for variante in ('<strong>Status: </strong><span class="text-highlight">gespurt</span>', "<strong>Status: gespurt</strong>",
                     "<strong>Status</strong>: <strong>gespurt</strong>"):
        h = seite("oberreute", "langlauf").replace("<strong>Status</strong>: nicht gespurt", variante, 1)
        e = lauf("oberreute", ersetze={"langlauf": h})
        assert e.loipen[0].status_rohtext == "gespurt" and e.loipen[0].status != Status.GESCHLOSSEN, variante  # Markup-Varianten
    ohne = seite("oberreute", "langlauf").replace("<strong>Status</strong>: nicht gespurt", "", 1)
    assert lauf("oberreute", ersetze={"langlauf": ohne}).warnungen  # fehlender Status wird gemeldet
    leer = lauf("oberreute", ersetze={"langlauf": "<html><body>nichts</body></html>"})
    assert leer.loipen == [] and leer.warnungen


@pytest.mark.req("P72", ak=2)
def test_p72_quelle_nur_test_und_gebiet_in_der_region():
    q = quelle("oberreute")
    assert q["nutzung"]["erlaubnis"] == "ausstehend" and q["config"]["offen_beleg"] == "pflicht" and q["schliesst"] == ["oberreute"]
    regionen = {g["slug"]: g["region"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert regionen["oberreute"] == "westallgaeu"
