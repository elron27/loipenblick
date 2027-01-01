"""Abgelehnte Quellen und ausgeblendete Gebiete (B30, E-30).

Anlass: Achensee Tourismus hat am 20.11.2026 schriftlich widersprochen ("Wir stimmen dem automatisierten Abruf
und der Uebernahme unserer Loipendaten jedoch nicht zu"). Die Quelle wird nie abgerufen und nirgends gezeigt,
auch nicht in der Testversion. Dieselben Loipen kommen ueber tirol.at; bis 23.11.2026 waren die Gebiete von
Achensee Tourismus deshalb ganz ausgeblendet. Seit der Freigabe der Tirol Werbung (23.11.2026) zeigt die Seite sie
ueber tirol.at wieder (Stefans Entscheidung, E-37); der Block ausgeblendet in config/gebiete.yaml ist leer.
Am 25.11.2026 hat Achensee Tourismus die Darstellung endgueltig abgelehnt. Seitdem zeigt nur die Testversion
(LOIPEN_OEFFENTLICH=false) die Gebiete, mit sichtbarem Hinweis; die oeffentliche Seite lieess sie weg (B30 AK 5, E-43).
Seit 17.12.2026 (E-48) zeigt auch die oeffentliche Seite sie ueber tirol.at (Stefans Entscheidung); nur_test ist leer."""

import json
from datetime import timedelta

import pytest
import yaml
from sqlalchemy import select

from loipen import generator
from loipen.ereignisse import Ereignis
from loipen.generator.abo import ziele
from loipen.generator.daten import baue
from loipen.konfig import (CONFIG_DIR, ERLAUBNIS, abgelehnte_quellen, abgleichen, ausgeblendet, lade_und_abgleichen,
                           lade_yaml, nur_test_quellen, pruefe)
from loipen.models import Gebiet, Loipe, Quelle
from loipen.worker.__main__ import ohne_ausgeblendete
from tests.helpers import lade_alle_fixtures
from tests.test_plausibel import JETZT, Welt, loipen_nach_name

SOURCES = lade_yaml(CONFIG_DIR / "sources.yaml")
GEBIETE = lade_yaml(CONFIG_DIR / "gebiete.yaml")
ACHENSEE_GEBIETE = {"achensee", "steinberg-rofan"}


# ---------- AK 1: nie abrufen ----------

@pytest.mark.req("B30", ak=1)
def test_b30_abgelehnte_quelle_ist_immer_aus(session):
    """Auch ein vergessenes enabled: true schaltet eine abgelehnte Quelle nicht ein."""
    q = next(dict(q) for q in SOURCES["quellen"] if q["key"] == "achensee")
    q["enabled"] = True
    abgleichen(session, {"quellen": [q]}, GEBIETE)
    quelle = session.scalar(select(Quelle).where(Quelle.key == "achensee"))
    assert quelle.enabled is False and quelle.config["erlaubnis"] == "abgelehnt"


@pytest.mark.req("B30", ak=1)
def test_b30_worker_ruft_achensee_nicht_ab(session):
    lade_und_abgleichen(session)
    aktiv = {q.key for q in session.scalars(select(Quelle).where(Quelle.enabled))}
    assert "achensee" not in aktiv and "tirol" in aktiv
    assert abgelehnte_quellen(SOURCES) == ["achensee", "lenggries", "alb-sphaere"]
    assert "achensee" not in nur_test_quellen(SOURCES)


@pytest.mark.req("B30", ak=1)
def test_b30_sphaere_alb_abgelehnt_und_ohne_abruf(session):
    """Sphaere-Online (Felix Fuchs) hat am 10.12.2026 abgelehnt: Quelle aus, nirgends sichtbar, kein Link auf sie."""
    q = next(q for q in SOURCES["quellen"] if q["key"] == "alb-sphaere")
    assert q["nutzung"]["erlaubnis"] == "abgelehnt" and q["enabled"] is False
    assert "alb-sphaere" not in nur_test_quellen(SOURCES)
    lade_und_abgleichen(session)
    assert "alb-sphaere" not in {x.key for x in session.scalars(select(Quelle).where(Quelle.enabled))}
    assert not [g["slug"] for g in GEBIETE["gebiete"] if "biosphaere-alb.com" in (g.get("tourist_url") or "")]


@pytest.mark.req("B30", ak=1)
def test_b30_lenggries_ohne_abruf_die_loipen_kommen_vom_toelzer_land(session):
    quellen = {q["key"]: q for q in SOURCES["quellen"]}
    assert quellen["lenggries"]["nutzung"]["erlaubnis"] == "abgelehnt" and quellen["lenggries"]["enabled"] is False
    seiten = [s for s in quellen["toelzerland"]["config"]["seiten"] if s["gebiet"] == "lenggries"]
    assert len(seiten) == 8
    lade_und_abgleichen(session)
    assert "lenggries" not in {x.key for x in session.scalars(select(Quelle).where(Quelle.enabled))}
    assert "lenggries" not in lade_yaml(CONFIG_DIR / "stammdaten" / "betreiber-lage.yaml")["quellen"]


@pytest.mark.req("B30", ak=1)
def test_b30_erlaubnis_kennt_abgelehnt():
    assert ERLAUBNIS == ("liegt_vor", "ausstehend", "nur_test", "abgelehnt")
    q = {"key": "x", "adapter": "tirolat", "name": "X", "base_url": "https://x.example",
         "nutzung": {"robots": "erlaubt", "robots_geprueft": "2026-11-20", "nutzungsbedingungen_geprueft": None,
                     "erlaubnis": "abgelehnt"}, "config": {"default_gebiet": GEBIETE["gebiete"][0]["slug"]}}
    assert not any("nutzung.erlaubnis" in f for f in pruefe({"quellen": [q]}, GEBIETE))


# ---------- AK 2: nirgends zeigen, auch mit alten Daten in der Datenbank ----------

def _welt_mit_alten_daten(session):
    w = Welt(session)
    g = w.gebiet("pertisau-test", schnee_cm=None, messtag=None)
    w.loipe(g, "Gerntal", "tirol", 3, stand=JETZT - timedelta(hours=2), km=3.0)
    w.loipe(g, "P4 - Loipe Pletzach-Gern", "abgelehnt-test", 2, stand=JETZT - timedelta(hours=2), km=2.0, lat=47.5)
    # Datenbank vom NAS: Quelle noch eingeschaltet, Erlaubnis inzwischen abgelehnt
    w.quellen["abgelehnt-test"].config = {**w.quellen["abgelehnt-test"].config, "erlaubnis": "abgelehnt"}
    session.flush()


@pytest.mark.req("B30", ak=2)
@pytest.mark.parametrize("oeffentlich", [False, True])
def test_b30_abgelehnte_quelle_fehlt_in_beiden_versionen(session, oeffentlich):
    _welt_mit_alten_daten(session)
    daten = baue(session, JETZT, CONFIG_DIR, oeffentlich=oeffentlich)
    assert set(loipen_nach_name(daten)) == {"Gerntal"}
    assert "abgelehnt-test" not in {q["key"] for q in daten["index"]["quellen"]}
    assert "abgelehnt-test" not in daten["index"]["nur_test"]
    gerntal = loipen_nach_name(daten)["Gerntal"]
    assert all(a["quelle"] != "Quelle abgelehnt-test" for a in gerntal["auch_bei"])


# ---------- AK 3: Gebiete und Loipen ausblenden, gleich von welcher Quelle ----------

@pytest.mark.req("B31", ak=4)
@pytest.mark.req("B30", ak=5)
def test_b30_achensee_in_keiner_version_verborgen():
    """Seit E-48 ist weder ausgeblendet noch nur_test belegt: Achensee kommt in beiden Versionen ueber tirol.at."""
    assert GEBIETE["ausgeblendet"] == {"gebiete": {}, "loipen": []}
    assert GEBIETE["nur_test"] == {"gebiete": {}, "loipen": []}
    for oeffentlich in (False, True):
        gebiete, loipen = ausgeblendet(GEBIETE, oeffentlich=oeffentlich)
        assert gebiete == {} and loipen == set()
    assert pruefe(SOURCES, GEBIETE) == []


@pytest.mark.req("B30", ak=5)
def test_b30_nur_test_braucht_bekanntes_gebiet_und_grund():
    kaputt = {**GEBIETE, "nur_test": {"gebiete": {"gibt-es-nicht": "x", "achensee": ""},
                                      "loipen": [{"gebiet": "achensee", "name": "A"}]}}
    fehler = pruefe(SOURCES, kaputt)
    assert "nur_test: unbekanntes Gebiet gibt-es-nicht" in fehler
    assert "nur_test: Gebiet achensee ohne Grund" in fehler
    assert any(f.startswith("nur_test: Loipe A") for f in fehler)


@pytest.mark.req("B30", ak=5)
def test_b30_nur_test_gebiet_fehlt_nur_oeffentlich(session, tmp_path):
    w = Welt(session)
    test = w.gebiet("test-gebiet", schnee_cm=None, messtag=None)
    bleibt = w.gebiet("bleibt", schnee_cm=None, messtag=None)
    bleibt.nachbarn = [test]
    w.loipe(test, "Seeloipe", "tirol", 3, stand=JETZT)
    w.loipe(bleibt, "Dorfloipe", "tirol", 3, stand=JETZT)
    w.loipe(bleibt, "Einzelne Loipe", "tirol", 3, stand=JETZT, lat=47.2)
    session.flush()
    (tmp_path / "gebiete.yaml").write_text(yaml.safe_dump({"nur_test": {
        "gebiete": {"test-gebiet": "Grund G"},
        "loipen": [{"gebiet": "bleibt", "name": "Einzelne Loipe", "grund": "Grund L"}]}}), encoding="utf-8")
    test_daten = baue(session, JETZT, tmp_path, oeffentlich=False)
    loipen = loipen_nach_name(test_daten)
    assert set(loipen) == {"Seeloipe", "Dorfloipe", "Einzelne Loipe"}
    assert (loipen["Seeloipe"]["nur_test"], loipen["Einzelne Loipe"]["nur_test"], loipen["Dorfloipe"]["nur_test"]) \
        == ("Grund G", "Grund L", None)
    g = {x["slug"]: x for r in test_daten["regionen"].values() for x in r["gebiete"]}
    assert g["test-gebiet"]["nur_test"] == "Grund G" and g["bleibt"]["nur_test"] is None
    assert g["bleibt"]["nachbarn"] == ["test-gebiet"]
    assert test_daten["index"]["testversion"] is True

    oeff = baue(session, JETZT, tmp_path, oeffentlich=True)
    assert set(loipen_nach_name(oeff)) == {"Dorfloipe"}
    g = [x for r in oeff["regionen"].values() for x in r["gebiete"]]
    assert [x["slug"] for x in g] == ["bleibt"] and g[0]["nachbarn"] == [] and g[0]["nur_test"] is None
    assert loipen_nach_name(oeff)["Dorfloipe"]["nur_test"] is None
    assert oeff["index"]["testversion"] is False


@pytest.mark.req("B30", ak=3)
def test_b30_ausblenden_braucht_bekanntes_gebiet_und_grund():
    kaputt = {**GEBIETE, "ausgeblendet": {"gebiete": {"gibt-es-nicht": "x", "achensee": ""},
                                          "loipen": [{"gebiet": "achensee", "name": "A"}]}}
    fehler = pruefe(SOURCES, kaputt)
    assert any("unbekanntes Gebiet gibt-es-nicht" in f for f in fehler)
    assert any("achensee ohne Grund" in f for f in fehler)
    assert any("Loipe A" in f for f in fehler)


@pytest.mark.req("B30", ak=3)
def test_b30_ausgeblendetes_gebiet_fehlt_mit_allen_quellen(session, tmp_path):
    w = Welt(session)
    weg = w.gebiet("weg", schnee_cm=None, messtag=None)
    bleibt = w.gebiet("bleibt", schnee_cm=None, messtag=None)
    bleibt.nachbarn = [weg]
    w.loipe(weg, "Seeloipe", "tirol", 3, stand=JETZT)
    w.loipe(bleibt, "Dorfloipe", "tirol", 3, stand=JETZT)
    w.loipe(bleibt, "Einzelne Loipe", "tirol", 3, stand=JETZT, lat=47.2)
    session.flush()
    (tmp_path / "gebiete.yaml").write_text(yaml.safe_dump({"ausgeblendet": {
        "gebiete": {"weg": "Test"}, "loipen": [{"gebiet": "bleibt", "name": "Einzelne Loipe", "grund": "Test"}]}}),
        encoding="utf-8")
    for oeffentlich in (False, True):
        daten = baue(session, JETZT, tmp_path, oeffentlich=oeffentlich)
        assert set(loipen_nach_name(daten)) == {"Dorfloipe"}
        g = [g for r in daten["regionen"].values() for g in r["gebiete"]]
        assert [x["slug"] for x in g] == ["bleibt"]
        assert g[0]["nachbarn"] == []


@pytest.fixture(scope="module")
def seiten(engine, tmp_path_factory):
    """Testversion und oeffentliche Seite aus denselben Daten."""
    from sqlalchemy.orm import Session

    test = tmp_path_factory.mktemp("site_abgelehnt_test")
    oeff = tmp_path_factory.mktemp("site_abgelehnt_oeffentlich")
    with engine.connect() as conn:
        trans = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        lade_alle_fixtures(s, JETZT)
        generator.erzeuge(s, test, JETZT)
        generator.erzeuge(s, oeff, JETZT, oeffentlich=True)
        abo_ziele = ziele(s)
        s.close()
        trans.rollback()
    return test, oeff, abo_ziele


@pytest.fixture(scope="module")
def site(seiten):
    return seiten[0], seiten[2]


def _alle_gebiete(ziel) -> list[dict]:
    index = json.loads((ziel / "daten.json").read_text(encoding="utf-8"))
    return [g for r in index["regionen"]
            for g in json.loads((ziel / r["datei"]).read_text(encoding="utf-8"))["gebiete"]]


@pytest.mark.req("B30", ak=2)
@pytest.mark.req("B31", ak=4)
@pytest.mark.req("B30", ak=5)
@pytest.mark.parametrize("version", [0, 1])
def test_b30_achensee_in_beiden_versionen_nur_ueber_tirol_at(seiten, version):
    ziel = seiten[version]
    index = json.loads((ziel / "daten.json").read_text(encoding="utf-8"))
    assert "achensee" not in {q["key"] for q in index["quellen"]}
    alle = _alle_gebiete(ziel)
    achensee = [g for g in alle if g["slug"] in ACHENSEE_GEBIETE]
    assert {g["slug"] for g in achensee} == ACHENSEE_GEBIETE
    loipen = [l for g in achensee for l in g["loipen"]]
    # Quellenangabe tirol.at je Loipe (B31)
    assert loipen and all(l["quelle"]["name"] == "Tirol Werbung (tirol.at)" for l in loipen)
    assert "W1 - Loipe Buchbergl" in {l["name"] for g in alle for l in g["loipen"]}
    # Daten von achensee.com fehlen, die Seite nennt den Verband nirgends als Quelle
    text = json.dumps(alle, ensure_ascii=False)
    assert "achensee.com" not in text
    assert all(g["nur_test"] is None and all(l["nur_test"] is None for l in g["loipen"]) for g in alle)
    assert index["testversion"] is (version == 0)


@pytest.mark.req("B30", ak=5)
def test_b30_testversion_traegt_hinweis_nur_test(seiten):
    test, oeff, _ = seiten
    for datei in ("index.html", "impressum.html", "hinweise.html"):
        assert "nur Test, nicht öffentlich" in (test / datei).read_text(encoding="utf-8"), datei
        assert 'id="testband"' not in (oeff / datei).read_text(encoding="utf-8"), datei
    js = (test / "app.js").read_text(encoding="utf-8")
    assert 'id="nur-test"' in js and "Nur in der Testversion, nicht öffentlich." in js


@pytest.mark.req("B30", ak=5)
def test_b30_abo_und_push_mit_achensee_ueber_tirol_at(site):
    """Seit E-48 sind Achensee-Gebiete auch Abo-Ziele; Meldungen gehen nicht mehr verloren."""
    _, abo_ziele = site
    assert "g:achensee" in abo_ziele and "g:steinberg-rofan" in abo_ziele and "g:hinterriss" in abo_ziele
    assert any(v.startswith("W1 - Loipe Buchbergl") for v in abo_ziele.values())
    e = [Ereignis("oeffnet", "Dorfloipe Pertisau", "achensee", "Achensee", "achensee-karwendel", "offen"),
         Ereignis("oeffnet", "W1 - Loipe Buchbergl", "alpbachtal", "Alpbachtal", "alpbachtal", "offen"),
         Ereignis("oeffnet", "Loipe Hinterriss", "hinterriss", "Hinterriß", "achensee-karwendel", "offen")]
    assert [x.loipe for x in ohne_ausgeblendete(e, CONFIG_DIR)] == [x.loipe for x in e]


# ---------- AK 4: Kontaktliste und Checkliste ----------

@pytest.mark.req("B30", ak=4)
def test_b30_kontaktliste_und_checkliste_nennen_die_absage():
    docs = CONFIG_DIR.parent / "docs"
    kontakt = (docs / "kontaktliste.md").read_text(encoding="utf-8")
    checkliste = (docs / "livegang-checkliste-stefan.md").read_text(encoding="utf-8")
    assert "abgelehnt am 20.11.2026" in kontakt
    assert "abgelehnt" in checkliste and "Achensee" in checkliste
    assert "abgelehnt am 10.12.2026" in kontakt and "Sphäre" in kontakt


@pytest.mark.req("B30", ak=5)
def test_loipen_aus_nur_test_quellen_stehen_nicht_in_den_abo_zielen(session):
    """22.12.2026: ziele.php liess nur abgelehnte Quellen weg; Loipen aus nur_test-Quellen waren abonnierbar."""
    lade_und_abgleichen(session)
    gebiet = session.scalar(select(Gebiet).where(Gebiet.slug == "kreuth"))
    quellen = {k: session.scalar(select(Quelle).where(Quelle.key == k)) for k in ("tegernsee", "bayrischzell")}
    for k, erlaubnis in (("tegernsee", "liegt_vor"), ("bayrischzell", "nur_test")):
        quellen[k].config = {**(quellen[k].config or {}), "erlaubnis": erlaubnis}
        session.add(Loipe(quelle=quellen[k], gebiet=gebiet, source_key="t", name=f"Runde {k}", source_url="https://x"))
    session.flush()
    namen = " ".join(ziele(session).values())
    assert "Runde tegernsee" in namen and "Runde bayrischzell" not in namen
