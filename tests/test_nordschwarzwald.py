"""Nordschwarzwald (P49): Loipenfoerderverein Freudenstadt und Loipenportal Nordschwarzwald.

Schnappschuesse vom 2.12.2026 (Workflow Schnappschuss, Runde 33), vor Saisonbeginn: der Verein meldet alles
geschlossen, das Portal 14 Loipen geschlossen und 46 ohne Meldung. Mock: keine; ein "offen" kommt in den Seiten
nicht vor und wird nur mit einer abgeleiteten Seite getestet (ersetze).
"""

import pytest

from loipen.adapters.nordschwarzwald import FreudenstadtLoipenAdapter, LoipenportalNordschwarzwaldAdapter
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FixtureFetcher, SEITEN_QUELLEN

NEU = ("kniebis-freudenstadt", "obertal-buhlbach", "bad-peterstal-griesbach", "baiersbronn-seebach",
       "forbach-herrenwies", "unterstmatt")


def quelle(key: str) -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == key)


def lauf(key: str, adapter, ersetze=None):
    q = quelle(key)
    return adapter.run(q["base_url"], q["config"],
                       FixtureFetcher(key, q["base_url"], seiten=SEITEN_QUELLEN[key], ersetze=ersetze))


@pytest.mark.req("P49", ak=1)
def test_p46_freudenstadt_alle_zeilen_mit_stand():
    r = lauf("freudenstadt-loipen", FreudenstadtLoipenAdapter())
    assert len(r.loipen) == 12 and not r.warnungen and not [d for d in r.loipen if d.unbekannte_begriffe]
    assert {d.status for d in r.loipen} == {Status.GESCHLOSSEN}
    assert {d.gebiet_slug for d in r.loipen} == {"kniebis-freudenstadt"}
    assert sum(d.laenge_km for d in r.loipen) == pytest.approx(73.6, abs=0.05)
    kniebis = next(d for d in r.loipen if d.name == "Kniebis-Spur")
    assert kniebis.laenge_km == 7.6 and kniebis.technik == Technik.BEIDES
    assert kniebis.source_url == "https://www.freudenstadt-loipen.de/loipen/Kniebis-Spur"
    assert next(d for d in r.loipen if d.name == "Rundspur Musbach").technik == Technik.KLASSISCH
    assert all(d.quelle_aktualisiert_at.date().isoformat() == "2026-11-29" for d in r.loipen)
    assert all(d.schneehoehe_cm == 0 for d in r.loipen)


@pytest.mark.req("P49", ak=1)
def test_p46_freudenstadt_offen_wird_gelesen():
    html = FixtureFetcher("freudenstadt-loipen", "https://www.freudenstadt-loipen.de",
                          seiten=SEITEN_QUELLEN["freudenstadt-loipen"]).get("https://www.freudenstadt-loipen.de/")
    r = lauf("freudenstadt-loipen", FreudenstadtLoipenAdapter(),
             ersetze={"": html.replace('alt="geschlossen"', 'alt="gespurt"', 1)})
    assert r.loipen[0].status == Status.OFFEN
    assert [d.status for d in r.loipen[1:]] == [Status.GESCHLOSSEN] * 11


@pytest.mark.req("P49", ak=2)
def test_p46_loipenportal_loipen_ohne_verbindungsstuecke():
    r = lauf("loipenportal-nordschwarzwald", LoipenportalNordschwarzwaldAdapter())
    assert len(r.loipen) == 39 and not r.warnungen and not [d for d in r.loipen if d.unbekannte_begriffe]
    assert not [d for d in r.loipen if d.name.startswith("Verbindung")]
    assert {d.gebiet_slug for d in r.loipen} == set(NEU)
    geschlossen = [d for d in r.loipen if d.status == Status.GESCHLOSSEN]
    assert len(geschlossen) == 6 and {d.gebiet_slug for d in geschlossen} == {"bad-peterstal-griesbach"}
    assert all(d.quelle_aktualisiert_at.isoformat().startswith("2026-12-01T11:45") for d in geschlossen)
    assert {d.status for d in r.loipen} == {Status.GESCHLOSSEN, Status.UNBEKANNT}
    ohne_meldung = [d for d in r.loipen if d.status == Status.UNBEKANNT]
    assert all(d.quelle_aktualisiert_at is None for d in ohne_meldung)


@pytest.mark.req("P49", ak=2)
def test_p46_loipenportal_felder():
    r = lauf("loipenportal-nordschwarzwald", LoipenportalNordschwarzwaldAdapter())
    nach_name = {d.name: d for d in r.loipen}
    f1 = nach_name["Freiersbergloipe 1"]
    assert f1.laenge_km == 3.0 and f1.technik == Technik.KLASSISCH and f1.schwierigkeit == Schwierigkeit.LEICHT
    assert f1.source_key == "loipenportal-11542"
    assert nach_name["Tanzplatzloipe"].technik == Technik.SKATING
    assert nach_name["Hundsrückenrundloipe"].laenge_km == 16.0
    assert nach_name["Hundsrückenrundloipe"].gebiet_slug == "unterstmatt"
    assert nach_name["Skifernwanderweg Freudenstadt - Herrenwies"].laenge_km == 49.3
    assert len({d.source_key for d in r.loipen}) == 39


@pytest.mark.req("P49", ak=2)
def test_p46_loipenportal_unbekannter_ort_warnt():
    q = quelle("loipenportal-nordschwarzwald")
    karte = {k: v for k, v in q["config"]["gebiet_map"].items() if k != "Forbach"}
    r = LoipenportalNordschwarzwaldAdapter().run(
        q["base_url"], {**q["config"], "gebiet_map": karte},
        FixtureFetcher("loipenportal-nordschwarzwald", q["base_url"], seiten=SEITEN_QUELLEN["loipenportal-nordschwarzwald"]))
    assert any("Forbach" in w for w in r.warnungen)


@pytest.mark.req("P49", ak=3)
def test_p46_quellen_nur_test_mit_rang_und_gebiete_mit_lage():
    verein, portal = quelle("freudenstadt-loipen"), quelle("loipenportal-nordschwarzwald")
    for q in (verein, portal):
        assert q["nutzung"]["erlaubnis"] in ("nur_test", "ausstehend", "liegt_vor")
    assert verein["rang"] < portal["rang"]
    gebiete = lade_yaml(CONFIG_DIR / "gebiete.yaml")
    regionen = {r["slug"]: r for r in gebiete["regionen"]}
    assert regionen["nordschwarzwald"]["land"] == "DE" and regionen["nordschwarzwald"]["bundesland"] == "Baden-Württemberg"
    orte = {g["slug"]: g for g in gebiete["gebiete"]}
    for slug in NEU:
        assert orte[slug]["region"] == "nordschwarzwald" and orte[slug]["lat"] and orte[slug]["lon"] and orte[slug]["hoehe_m"]
    umgebung = lade_yaml(CONFIG_DIR / "cloud-umgebung.yaml")["hosts"]
    assert "www.freudenstadt-loipen.de" in umgebung and "www.loipenportal.de" in umgebung


# --- Schwaebische Alb (P50) ---

from loipen.adapters.alb import SphaereAlbAdapter  # noqa: E402

ALB = ("westerheim", "st-johann-alb", "roemerstein", "muensingen", "mehrstetten", "lenningen-schopfloch", "laichingen",
       "heroldstatt", "grabenstetten", "blaubeuren-seissen", "wiesensteig")


@pytest.mark.req("P50", ak=1)
def test_p47_alb_zustand_je_ort_aus_dem_bericht():
    r = lauf("alb-sphaere", SphaereAlbAdapter())
    assert len(r.loipen) == 42 and not r.warnungen and r.vollstaendig
    assert not [d for d in r.loipen if d.unbekannte_begriffe]
    nach = {}
    for d in r.loipen:
        nach.setdefault(d.gebiet_slug, []).append(d)
    assert set(nach) == set(ALB)
    for slug in set(ALB) - {"lenningen-schopfloch", "wiesensteig"}:
        assert {d.status for d in nach[slug]} == {Status.GESCHLOSSEN}, slug
        assert {d.schneehoehe_cm for d in nach[slug]} == {0}
        assert {d.quelle_aktualisiert_at.date().isoformat() for d in nach[slug]} == {"2026-11-28"}
    # Lenningen-Schopfloch und Wiesensteig melden keinen Zustand ("k. A." bzw. nur ein Link)
    assert {d.status for d in nach["lenningen-schopfloch"] + nach["wiesensteig"]} == {Status.UNBEKANNT}
    assert all(d.quelle_aktualisiert_at is None for d in nach["wiesensteig"])
    assert next(d for d in r.loipen if d.name == "Flutlicht-Loipe").nachtloipe is True


@pytest.mark.req("P50", ak=1)
def test_p47_alb_ja_wird_offen_und_fehlende_zeile_warnt():
    q = quelle("alb-sphaere")
    f = FixtureFetcher("alb-sphaere", q["base_url"], seiten=SEITEN_QUELLEN["alb-sphaere"])
    html = f.get(q["base_url"] + "/wordpress/?p=914")
    # abgeleitete Seite: Spur von Westerheim auf "ja"
    zeile = html.index("Westerheim")
    nein = html.index(">nein<", zeile)
    r = SphaereAlbAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "alb-sphaere", q["base_url"], seiten=SEITEN_QUELLEN["alb-sphaere"],
        ersetze={"wordpress/?p=914": html[:nein] + ">ja<" + html[nein + 6:]}))
    assert {d.status for d in r.loipen if d.gebiet_slug == "westerheim"} == {Status.OFFEN}
    ohne = html.replace("Grabenstetten", "Gaebenstetten")
    r = SphaereAlbAdapter().run(q["base_url"], q["config"], FixtureFetcher(
        "alb-sphaere", q["base_url"], seiten=SEITEN_QUELLEN["alb-sphaere"], ersetze={"wordpress/?p=914": ohne}))
    assert any("Grabenstetten" in w for w in r.warnungen) and not r.vollstaendig


@pytest.mark.req("P50", ak=2)
def test_p47_alb_gebiete_und_abgelehnt():
    # Sphaere hat am 10.12.2026 abgelehnt (B30): die Quelle ist aus, die Gebiete bleiben fuer andere Quellen stehen
    assert quelle("alb-sphaere")["nutzung"]["erlaubnis"] == "abgelehnt" and quelle("alb-sphaere")["enabled"] is False
    gebiete = lade_yaml(CONFIG_DIR / "gebiete.yaml")
    assert {r["slug"]: r for r in gebiete["regionen"]}["schwaebische-alb"]["bundesland"] == "Baden-Württemberg"
    orte = {g["slug"]: g for g in gebiete["gebiete"]}
    for slug in ALB:
        assert orte[slug]["region"] == "schwaebische-alb" and orte[slug]["lat"] and orte[slug]["hoehe_m"]
    assert "www.biosphaere-alb.com" in lade_yaml(CONFIG_DIR / "cloud-umgebung.yaml")["hosts"]


# --- Hochschwarzwald (P51) ---

from loipen.adapters.hochschwarzwald import HochschwarzwaldListeAdapter  # noqa: E402


@pytest.mark.req("P51", ak=1)
def test_p48_hochschwarzwald_140_loipen_aus_12_seiten():
    r = lauf("hochschwarzwald", HochschwarzwaldListeAdapter())
    assert len(r.loipen) == 140 and not r.warnungen and r.vollstaendig
    assert len({d.source_key for d in r.loipen}) == 140
    assert {d.gebiet_slug for d in r.loipen} == {"hochschwarzwald"}
    assert {d.status for d in r.loipen} == {Status.UNBEKANNT}
    assert sum(d.laenge_km for d in r.loipen) == pytest.approx(905, abs=5)
    assert {d.schwierigkeit for d in r.loipen} == {Schwierigkeit.LEICHT, Schwierigkeit.MITTEL, Schwierigkeit.SCHWER}
    adler = next(d for d in r.loipen if d.name == "Adlerwald-Loipe")
    assert adler.laenge_km == 3.1 and adler.schwierigkeit == Schwierigkeit.MITTEL
    assert adler.source_url == "https://www.hochschwarzwald.de/touren/adlerwald-loipe-fcd873ff30"
    assert next(d for d in r.loipen if d.name == "Gipfelrundloipe").laenge_km == 8.0


@pytest.mark.req("P51", ak=4)
def test_p51_hochschwarzwald_meldet_keinen_zustand_statt_unbekannt():
    from loipen.adapters.stammdaten import KEIN_ZUSTAND
    r = lauf("hochschwarzwald", HochschwarzwaldListeAdapter())
    assert {d.rohtext for d in r.loipen} == {KEIN_ZUSTAND} and {d.status_rohtext for d in r.loipen} == {KEIN_ZUSTAND}


@pytest.mark.req("P51", ak=2)
def test_p48_fehlende_seite_macht_den_lauf_unvollstaendig():
    q = quelle("hochschwarzwald")
    seiten = {k: v for k, v in SEITEN_QUELLEN["hochschwarzwald"].items() if not k.endswith("page=7")}
    r = HochschwarzwaldListeAdapter().run(q["base_url"], q["config"], FixtureFetcher("hochschwarzwald", q["base_url"], seiten=seiten))
    assert not r.vollstaendig and any("Seite 7" in w for w in r.warnungen)
    assert 100 < len(r.loipen) < 140


@pytest.mark.req("P51", ak=3)
def test_p48_quelle_nur_test_und_gebiet_mit_lage():
    assert quelle("hochschwarzwald")["nutzung"]["erlaubnis"] in ("nur_test", "ausstehend", "liegt_vor")  # liegt_vor seit 11.12.2026 (Beleg docs/erlaubnisse/)
    gebiete = lade_yaml(CONFIG_DIR / "gebiete.yaml")
    assert {r["slug"]: r for r in gebiete["regionen"]}["hochschwarzwald"]["bundesland"] == "Baden-Württemberg"
    ort = {g["slug"]: g for g in gebiete["gebiete"]}["hochschwarzwald"]
    assert ort["region"] == "hochschwarzwald" and ort["lat"] and ort["hoehe_m"]
    assert "www.hochschwarzwald.de" in lade_yaml(CONFIG_DIR / "cloud-umgebung.yaml")["hosts"]


@pytest.mark.req("P48", ak=7)
def test_p48_nordschwarzwald_strecken_aus_dem_streckenskript():
    """Schnappschuss des Skripts /data/nsw/loipen_data.js vom 15.12.2026, echt (kein Mock)."""
    e = lauf("loipenportal-nordschwarzwald", LoipenportalNordschwarzwaldAdapter())
    assert not e.warnungen
    mit = [d for d in e.loipen if d.verlauf]
    assert len(mit) == len(e.loipen) and len(mit) >= 39  # 60 Eintraege, Verbindungsstuecke ausgelassen


@pytest.mark.req("P49", ak=2)
def test_p49_loipenportal_offene_loipe_aus_echtem_schnappschuss():
    """23.12.2026: Die Familien-Loipe (Obertal-Buhlbach) steht als erste auf "Loipe geöffnet" und hat zwei Technik-Symbole."""
    q = quelle("loipenportal-nordschwarzwald")
    seiten = {**SEITEN_QUELLEN[q["key"]], "nordschwarzwald": "2026-12-23/nordschwarzwald.html"}
    r = LoipenportalNordschwarzwaldAdapter().run(q["base_url"], q["config"], FixtureFetcher(q["key"], q["base_url"], seiten=seiten))
    assert not [d.unbekannte_begriffe for d in r.loipen if d.unbekannte_begriffe]
    offen = [d for d in r.loipen if d.status == Status.OFFEN]
    assert [d.name for d in offen] == ["Familien-Loipe"]
    assert offen[0].technik == Technik.BEIDES and offen[0].schwierigkeit == Schwierigkeit.LEICHT
    assert offen[0].quelle_aktualisiert_at.isoformat().startswith("2026-12-23T12:21")
