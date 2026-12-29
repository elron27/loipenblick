"""Martell (27.12.2026): Zustand der Loipen vom Biathlonzentrum Martell, ergaenzend zum Open Data Hub.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit dem Schnappschuss der Loipenseite vom 27.12.2026 unter
tests/fixtures/biathlon-martell/2026-12-27 (gekuerzt). Mock: keiner; der Hub kommt aus dem Schnappschuss vom 13.11.2026.
"""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from loipen import generator
from loipen.ablauf import rufe_quelle_ab, wende_beleg_pflicht_an
from loipen.adapters import ADAPTERS
from loipen.adapters.gemeindeseiten import _laenge
from loipen.dubletten import Eintrag, finde_dubletten
from loipen.konfig import abgleichen
from loipen.models import Quelle, Status, Technik
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher
from tests.test_suedtirol import ODH_PFAD, gebiete, gebiete_yaml, odh, quelle, sources

BERLIN = ZoneInfo("Europe/Berlin")
SEITE = "de/winter/loipen"
BIATHLON = ["Martell - Loipe Biathlonzentrum 1,5 Kilometer", "Martell - Loipe Biathlonzentrum 2 Kilometer",
            "Martell - Loipe Biathlonzentrum 3 Kilometer", "Martell - Loipe Biathlonzentrum 4 Kilometer"]
SCHMELZ = ["Martell - Loipe St. Maria in der Schmelz 1 Kilometer", "Martell - Loipe St. Maria in der Schmelz 2 Kilometer",
           "Martell - Loipe St. Maria in der Schmelz 3 Kilometer"]
VERBINDUNG = "Verbindungsstück Hotel Waldheim – Biathlonzentrum"


def lauf(ersetze: str | None = None):
    q = quelle("biathlon-martell")
    fetcher = FixtureFetcher("biathlon-martell", q["base_url"], seiten=SEITEN_QUELLEN["biathlon-martell"],
                             ersetze={SEITE: ersetze} if ersetze else None)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher), fetcher


def seite() -> str:
    return FixtureFetcher("biathlon-martell", "https://www.biathlon-martell.com", seiten=SEITEN_QUELLEN["biathlon-martell"]).get(
        "https://www.biathlon-martell.com/" + SEITE)


@pytest.mark.req("P105", ak=1)
def test_martell_acht_loipen_mit_namen_des_open_data_hub():
    e, fetcher = lauf()
    assert len(fetcher.abgerufen) == 1 and e.warnungen == [] and e.vollstaendig
    nach_name = {d.name: d for d in e.loipen}
    assert set(nach_name) == {*BIATHLON, *SCHMELZ, VERBINDUNG}
    assert {d.gebiet_slug for d in e.loipen} == {"martell"} and len({d.source_key for d in e.loipen}) == 8
    assert all(nach_name[n].status == Status.OFFEN and nach_name[n].technik == Technik.BEIDES for n in (*BIATHLON, *SCHMELZ))
    assert all("Länge 1,5-4 km" in nach_name[n].rohtext for n in BIATHLON) and all("Länge 1-3 km" in nach_name[n].rohtext for n in SCHMELZ)
    assert all("Öffnungszeit 08:00-17:00 Uhr" in d.rohtext for d in e.loipen)
    assert all(d.laenge_km is None and d.quelle_aktualisiert_at is None for d in e.loipen)  # Spannen und kein Stand: nichts geraten
    # die Namen sind die des Open Data Hub, sonst fielen beide Eintraege nicht zusammen
    hub = {d.name for d in odh().loipen if d.gebiet_slug == "martell"}
    assert set(BIATHLON + SCHMELZ) <= hub


@pytest.mark.req("P105", ak=1)
def test_martell_ohne_stand_zaehlt_offen_nicht_ohne_beleg():
    e, _ = lauf()
    jetzt = datetime(2026, 12, 27, 9, tzinfo=BERLIN)
    biathlon = next(d for d in e.loipen if d.name == BIATHLON[1])
    assert wende_beleg_pflicht_an(biathlon, jetzt) and biathlon.status == Status.OFFEN and biathlon.hinweis  # 27.12.2026: offen mit Hinweis
    assert "geöffnet" in biathlon.status_rohtext  # der Wortlaut der Seite bleibt


@pytest.mark.req("P105", ak=2)
def test_martell_schneemangel_hinweis_macht_teilweise_geoeffnet():
    e, _ = lauf()
    verbindung = next(d for d in e.loipen if d.name == VERBINDUNG)
    assert verbindung.status == Status.EINGESCHRAENKT and "nicht befahrbar" in verbindung.rohtext
    ohne = seite().replace("Ein kleines Stück von ca 100m ist zur Zeit aufgrund von Schneemangel derzeit nicht befahrbar, hier müssen "
                           "die Ski getragen werden.<br />", "")
    assert ohne != seite()
    e, _ = lauf(ohne)
    assert next(d for d in e.loipen if d.name == VERBINDUNG).status == Status.OFFEN


@pytest.mark.req("P105", ak=1)
def test_martell_geschlossen_und_umbau_der_seite():
    zu = seite().replace("- geöffnet -", "- geschlossen -")
    e, _ = lauf(zu)
    assert all(d.status == Status.GESCHLOSSEN for d in e.loipen if d.name != VERBINDUNG)
    leer, _ = lauf("<html><body><p>Wartung</p></body></html>")
    assert leer.loipen == [] and leer.vollstaendig is False and "Seitenaufbau" in leer.warnungen[0]


@pytest.mark.req("P105", ak=1)
def test_martell_hub_und_biathlonseite_sind_dieselben_loipen():
    g = gebiete()["martell"]
    e, _ = lauf()
    hub = [d for d in odh().loipen if d.gebiet_slug == "martell"]
    eintraege = [Eintrag(i, d.name, k, quelle(k)["rang"], "martell", g["name"], d.lat, d.lon, g["region"], d.laenge_km, d.technik.value)
                 for i, (k, d) in enumerate([("opendatahub", d) for d in hub] + [("biathlon-martell", d) for d in e.loipen])]
    verdeckt = finde_dubletten(eintraege)
    namen = {x.id: x.name for x in eintraege}
    # jede der sieben Hub-Loipen der Biathlonseite faellt mit ihrem Gegenstueck zusammen; Verbindungsstueck und Sulden bleiben allein
    paare = [(namen[a], namen[b]) for a, b in verdeckt.items()]
    assert len(paare) == 7 and all(a == b for a, b in paare) and {a for a, _ in paare} == set(BIATHLON + SCHMELZ)


@pytest.mark.req("P105", ak=3)
def test_martell_nur_test_und_gleicher_rang_wie_hub():
    q = quelle("biathlon-martell")
    assert q["nutzung"]["erlaubnis"] == "ausstehend" and q["nutzung"]["robots"] == "erlaubt"
    assert q["config"]["offen_beleg"] == "pflicht" and q["schliesst"] == ["martell"]
    # Rang wie der Hub: sonst stuft P22 AK 3 Hub-Loipen ausserhalb der Biathlonseite (Hoehenloipe Sulden) zurueck
    assert q["rang"] == quelle("opendatahub")["rang"]


@pytest.mark.req("P105", ak=1)
def test_martell_laengenspannen_bleiben_leer():
    assert (_laenge("1,5-4 km"), _laenge("1-3 km"), _laenge("2 km")) == (None, None, 2.0)


@pytest.mark.req("P105", ak=2)
def test_martell_geschlossene_loipe_mit_hinweis_bleibt_geschlossen():
    zu = seite().replace("- geöffnet -", "- geschlossen -")
    e, _ = lauf(zu)
    assert next(d for d in e.loipen if d.name == VERBINDUNG).status == Status.GESCHLOSSEN


@pytest.mark.req("P105", ak=2)
def test_martell_oeffnungszeit_nur_aus_dem_loipenblock_und_tippfehler_im_namen():
    mit = seite().replace('<h3 class="meldung">', '<h4>Kurs 18:00-19:30 Uhr</h4><h3 class="meldung">')
    e, _ = lauf(mit)
    assert all("Öffnungszeit 08:00-17:00 Uhr" in d.rohtext for d in e.loipen)
    e, _ = lauf(seite().replace("Verbingunsstück", "Verbindungstück"))
    assert VERBINDUNG in {d.name for d in e.loipen}


@pytest.fixture
def martell_site(session, tmp_path) -> Path:
    s = sources()
    s["quellen"] = [q for q in s["quellen"] if q["key"] in ("opendatahub", "biathlon-martell")]
    abgleichen(session, s, gebiete_yaml())
    seiten = {"opendatahub": {ODH_PFAD: "2026-12-23/loipen.json"}, "biathlon-martell": SEITEN_QUELLEN["biathlon-martell"]}
    jetzt = datetime(2026, 12, 27, 9, tzinfo=BERLIN)
    for q in session.scalars(select(Quelle)):
        rufe_quelle_ab(session, q, FixtureFetcher(q.key, q.base_url, seiten=seiten[q.key]), jetzt)
    generator.erzeuge(session, tmp_path, jetzt)
    return tmp_path


@pytest.mark.req("P105", ak=3)
def test_martell_gesamtlauf_hub_fuehrt_und_hub_loipen_bleiben_ungestuft(martell_site):
    index = json.loads((martell_site / "daten.json").read_text(encoding="utf-8"))
    region = next(r for r in index["regionen"] if r["slug"] == "vinschgau-meran")
    gebiet = next(g for g in json.loads((martell_site / region["datei"]).read_text(encoding="utf-8"))["gebiete"] if g["slug"] == "martell")
    nach = {l["name"]: l for l in gebiet["loipen"]}
    for name in (*BIATHLON, *SCHMELZ):
        # der Hub fuehrt (gleicher Rang, aelterer Eintrag); die Biathlonseite steht daneben
        assert nach[name]["quelle"]["name"].startswith("Open Data Hub"), name
        assert [a["quelle"] for a in nach[name]["auch_bei"]] == ["Biathlonzentrum Martell (Loipen)"], name
    assert not any(l["nicht_im_bericht"] for l in gebiet["loipen"])  # auch die Hoehenloipe Sulden bleibt, wie sie ist
    assert "Höhenloipe Sulden" in " ".join(nach)
    assert VERBINDUNG in nach
