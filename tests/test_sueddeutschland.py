"""P100 bis P102: Vereins-, Gemeinde- und Kreisseiten in Bayern und Baden-Wuerttemberg mit Loipenbericht.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit Ausschnitten der Seiten vom 25.12.2026 unter tests/fixtures/<quelle>/2026-12-25.
Am 25.12. war nur eine Runde an der Silberhuette eingeschraenkt befahrbar; fuer andere Zustaende ersetzt der Test ein Wort im
Schnappschuss.
"""

from copy import deepcopy
from datetime import date, datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import pytest
from parsel import Selector

from loipen.ablauf import wende_beleg_pflicht_an
from loipen.adapters import ADAPTERS
from loipen.adapters import sueddeutschland as sued
from loipen.adapters.gemeindeseiten import deute_zustand
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher

BERLIN = ZoneInfo("Europe/Berlin")
OFFEN, ENG, ZU, FRAGLICH = Status.OFFEN, Status.EINGESCHRAENKT, Status.GESCHLOSSEN, Status.UNBEKANNT
BERICHTE = {"silberhuette": 10, "letzau": 4, "steinwald": 8, "kaltenbronn": 15, "nusplingen": 11, "tieringen": 1, "bitz": 1,
            "gerstetten": 5, "landkreis-esslingen": 4, "grainau": 2, "farchant": 11}


@lru_cache
def _quellen() -> dict:
    return {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}


@lru_cache
def _gebiete() -> dict:
    return {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}


def lauf(key: str, ersetze: dict | None = None):
    q = deepcopy(_quellen()[key])
    f = FixtureFetcher(key, q["base_url"], ersetze=ersetze, seiten=SEITEN_QUELLEN.get(key))
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], f)


def geaendert(key: str, *tausch: tuple[str, str], anzahl: int = 1):
    """Lauf mit einem Schnappschuss, in dem je Paar (alt, neu) die ersten `anzahl` Stellen ersetzt sind."""
    q = _quellen()[key]
    pfad = q["config"]["seiten"][0].strip("/")
    html = FixtureFetcher(key, q["base_url"]).get(f"{q['base_url']}/{pfad}")
    for alt, neu in tausch:
        assert alt in html, (key, alt)
        html = html.replace(alt, neu, anzahl)
    return lauf(key, {pfad: html})


def nach_key(e) -> dict:
    return {d.source_key: d for d in e.loipen}


@pytest.fixture
def am_25_dezember(monkeypatch):
    monkeypatch.setattr(sued, "_heute", lambda: datetime(2026, 12, 25, 12, tzinfo=BERLIN))


@pytest.mark.req("P100", ak=4)
@pytest.mark.req("P101", ak=5)
@pytest.mark.req("P102", ak=4)
def test_p100_bis_p102_alle_quellen_oeffentlich_mit_belegpflicht_und_eigenem_gebiet():
    assert set(sued.SUEDDEUTSCHLAND_SEITEN) == {_quellen()[k]["adapter"] for k in BERICHTE}
    for key, anzahl in BERICHTE.items():
        q, e = _quellen()[key], lauf(key)
        assert q["nutzung"]["erlaubnis"] in ("ausstehend", "liegt_vor") and q["config"]["offen_beleg"] == "pflicht", key
        assert e.vollstaendig and e.warnungen == [] and len(e.loipen) == anzahl, (key, e.warnungen, len(e.loipen))
        assert not any(d.unbekannte_begriffe for d in e.loipen), key
        assert {d.gebiet_slug for d in e.loipen} == set(q["schliesst"]) and set(q["schliesst"]) <= set(_gebiete()), key


@pytest.mark.req("P100", ak=4)
@pytest.mark.req("P101", ak=5)
@pytest.mark.req("P102", ak=4)
@pytest.mark.parametrize("key", BERICHTE)
def test_p100_bis_p102_umgebaute_seite_gibt_warnung_und_unvollstaendigen_lauf(key):
    pfad = _quellen()[key]["config"]["seiten"][0].strip("/")
    e = lauf(key, {pfad: "<html><body><h1>Neue Seite</h1><h2>Loipen</h2></body></html>"})
    assert e.loipen == [] and e.warnungen and not e.vollstaendig


@pytest.mark.req("P100", ak=1)
def test_p100_silberhuette_runde_je_technik_mit_eigenem_stand():
    n = nach_key(lauf("silberhuette"))
    d = n["silberhuette-2-km"]
    assert (d.status, d.status_klassisch, d.status_skating, d.technik, d.laenge_km) == (ENG, ENG, ENG, Technik.BEIDES, 2.0)
    assert d.quelle_aktualisiert_at == datetime(2026, 12, 24, 8, 16, tzinfo=BERLIN) and "1000m befahrbar" in d.rohtext
    assert {x.status for k, x in n.items() if k != "silberhuette-2-km"} == {ZU}
    assert (n["silberhuette-3-km"].technik, n["silberhuette-12-km"].technik) == (Technik.SKATING, Technik.KLASSISCH)
    assert n["silberhuette-2-km-nachtloipe"].nachtloipe and n["silberhuette-10-km-goldbach"].laenge_km == 10.0


@pytest.mark.req("P100", ak=1)
def test_p100_silberhuette_offen_je_technik_und_aelterer_stand():
    e = geaendert("silberhuette", (">Eingeschränkt<", ">Geöffnet<"), ("24.12.2026 08:16", "25.12.2026 07:00"))
    d = nach_key(e)["silberhuette-2-km"]
    assert (d.status_klassisch, d.status_skating, d.status) == (OFFEN, ENG, OFFEN)
    assert d.quelle_aktualisiert_at == datetime(2026, 12, 24, 8, 16, tzinfo=BERLIN)


@pytest.mark.req("P100", ak=2)
def test_p100_letzau_bildunterschrift_und_stand():
    e = lauf("letzau")
    assert [(d.name, d.laenge_km, d.status) for d in e.loipen] == [
        ("Nachtloipe Sportplatzrunde", 2.0, ZU), ("Matzlesriether Panorama Loipe", 3.7, ZU), ("Letzau", 3.0, ZU), ("Waldrunde", 5.9, ZU)]
    assert e.loipen[0].nachtloipe and e.loipen[0].quelle_aktualisiert_at == datetime(2026, 12, 10, 9, 42, tzinfo=BERLIN)
    offen = geaendert("letzau", ("ist noch nicht präpariert", "ist frisch präpariert")).loipen
    assert [d.status for d in offen] == [OFFEN, ZU, ZU, ZU]


@pytest.mark.req("P100", ak=3)
def test_p100_steinwald_datum_in_der_zukunft_ist_kein_stand(am_25_dezember):
    e = lauf("steinwald")
    n = nach_key(e)
    assert {d.status for d in e.loipen} == {ZU} and {d.quelle_aktualisiert_at for d in e.loipen} == {None}
    d = n["saubadloipe-zubringerloipe-a"]
    assert (d.name, d.laenge_km) == ("Saubadloipe (Zubringerloipe A)", 4.5) and "Start Erbendorf" in d.rohtext and "1.1.27" in d.rohtext
    assert n["uebungsloipe-friedenfels"].laenge_km == 0.7
    neu = geaendert("steinwald", ("1.1.27 geschlossen", "24.12.26 gespurt")).loipen[0]
    assert (neu.status, neu.quelle_aktualisiert_at.date()) == (OFFEN, date(2026, 12, 24))


@pytest.mark.req("P101", ak=1)
def test_p101_kaltenbronn_orte_technik_und_tag_der_spur():
    e = lauf("kaltenbronn")
    n = nach_key(e)
    assert {d.status for d in e.loipen} == {ZU}
    assert {k: d.gebiet_slug for k, d in n.items() if d.gebiet_slug != "kaltenbronn"} == {
        "sommerberg": "bad-wildbad-sommerberg", "dobel-wiesenloipe": "dobel", "enzkloesterle-sonnenloipe": "enzkloesterle",
        "besenfeld-richt-igelsberg-bis-bundesstrasse": "besenfeld"}
    d = n["gruene-runde"]
    assert (d.name, d.laenge_km, d.technik, d.schwierigkeit) == ("Hohlohrundloipe: Grüne Runde", 6.4, Technik.BEIDES, Schwierigkeit.LEICHT)
    assert n["gruenhuettenloipe"].technik == Technik.KLASSISCH  # "(1)" bei Skating ist eine Fussnote
    neu = geaendert("kaltenbronn", ('<td class="column-3"></td><td class="column-4">geschlossen</td>',
                                    '<td class="column-3">24.12.2026</td><td class="column-4">gespurt</td>')).loipen[0]
    assert (neu.status, neu.quelle_aktualisiert_at.date(), neu.stand_ist_spurung) == (OFFEN, date(2026, 12, 24), True)


@pytest.mark.req("P101", ak=2)
def test_p101_nusplingen_streckenteile_ohne_stand():
    e = lauf("nusplingen")
    n = nach_key(e)
    assert {d.status for d in e.loipen} == {ZU} and {d.quelle_aktualisiert_at for d in e.loipen} == {None}
    assert (n["schnaitkapf"].technik, n["gnadenweiler"].technik) == (Technik.KLASSISCH, Technik.BEIDES)
    assert all(")" not in d.name or "(" in d.name for d in e.loipen)  # die Quelle vergisst eine Klammer
    offen = geaendert("nusplingen", (">nicht gespurt<", ">gespurt<")).loipen[0]
    assert offen.status == OFFEN
    wende_beleg_pflicht_an(offen, datetime(2026, 12, 25, 12, tzinfo=BERLIN))
    assert offen.status == OFFEN and offen.hinweis  # ohne Stand kein Beleg: offen mit Hinweis (27.12.2026)


@pytest.mark.req("P101", ak=2)
def test_p101_tieringen_leere_felder_bleiben_unbekannt():
    d = lauf("tieringen").loipen[0]
    assert (d.name, d.status, d.technik) == ("Hörnleloipe", FRAGLICH, Technik.BEIDES)
    assert d.quelle_aktualisiert_at == datetime(2026, 12, 20, 19, 54, tzinfo=BERLIN) and "Schneehöhe 0 cm" in d.rohtext
    q = _quellen()["tieringen"]
    html = FixtureFetcher("tieringen", q["base_url"]).get(q["base_url"] + "/hoernleloipe.html")
    teile = html.split("</span>")
    kl = next(i for i, t in enumerate(teile) if "klassische-Loipe" in t)
    teile[kl + 2] = " gespurt " + teile[kl + 2]  # hinter "Zustand klassische-Loipe:"
    d = lauf("tieringen", {"hoernleloipe.html": "</span>".join(teile)}).loipen[0]
    assert (d.status_klassisch, d.status_skating, d.status) == (OFFEN, FRAGLICH, OFFEN)


@pytest.mark.req("P101", ak=2)
def test_p101_bitz_beide_techniken_mit_stand():
    d = lauf("bitz").loipen[0]
    assert (d.name, d.status_klassisch, d.status_skating) == ("Bitzer Loipe", ZU, ZU)
    assert d.quelle_aktualisiert_at == datetime(2026, 12, 20, 8, 18, tzinfo=BERLIN)


@pytest.mark.req("P101", ak=3)
def test_p101_esslingen_gespurt_und_zustand():
    n = nach_key(lauf("landkreis-esslingen"))
    assert {k: d.status for k, d in n.items()} == {"pfulb-loipe": FRAGLICH, "skating-loipe-pfulb": ZU, "asch-loipe": ZU, "berghau-loipe": ZU}
    assert {d.quelle_aktualisiert_at.date() for d in n.values()} == {date(2026, 2, 16)}
    assert (n["pfulb-loipe"].technik, n["skating-loipe-pfulb"].technik) == (Technik.KLASSISCH, Technik.SKATING)


@pytest.mark.req("P101", ak=3)
@pytest.mark.parametrize(("zustand", "gespurt", "status"), [
    ("", "ja", OFFEN), ("gut", "ja", OFFEN), ("gesperrt", "ja", ZU), ("", "", FRAGLICH), ("", "nein", ZU), ("", "Samstag früh", FRAGLICH),
    ("kein Schnee", "ja", FRAGLICH), ("nicht empfehlenswert", "ja", FRAGLICH)])
def test_p101_esslingen_verneinender_zustand_geht_vor(zustand, gespurt, status):
    html = (f"<h3>Asch-Loipe (klassisch)</h3><table><tr><td>Zustand:</td><td>{zustand}</td></tr><tr><td>Gespurt:</td><td>{gespurt}</td></tr>"
            "<tr><td>Stand:</td><td>24.12.2026</td></tr></table>")
    assert lauf("landkreis-esslingen", {"start/tourismus/wintersport.html": html}).loipen[0].status == status


@pytest.mark.req("P101", ak=3)
def test_p101_esslingen_sperre_im_hinweis_ist_nicht_offen():
    html = ("<h3>Asch-Loipe (klassisch)</h3><table><tr><td>Zustand:</td><td></td></tr><tr><td>Gespurt:</td><td>ja</td></tr>"
            "<tr><td>Hinweise:</td><td>Loipe wegen Baumbruch gesperrt</td></tr><tr><td>Stand:</td><td>24.12.2026</td></tr></table>")
    assert lauf("landkreis-esslingen", {"start/tourismus/wintersport.html": html}).loipen[0].status == FRAGLICH


@pytest.mark.req("P101", ak=2)
@pytest.mark.parametrize(("angabe", "status"), [
    ("gespurt", OFFEN), ("nicht gespurt", ZU), ("geöffnet ab Freitag", FRAGLICH), ("offen ab morgen", FRAGLICH),
    ("gespurt, aber nicht empfohlen", FRAGLICH), ("präpariert wird erst bei mehr Schnee", FRAGLICH), ("", FRAGLICH)])
def test_p101_bitz_liest_die_ganze_angabe(angabe, status):
    text = f"<p>aktueller Stand: (24.12.2026, 08:18 Uhr)</p><p>LOIPEN klassisch:</p><p>geschlossen</p><p>LOIPE Skating</p><p>{angabe}</p><p>Besuchen Sie uns</p>"
    assert sued.lese_bitz(Selector(text), "").zeilen and deute_zustand(sued.lese_bitz(Selector(text), "").zeilen[0].skating)[0] == status


@pytest.mark.req("P101", ak=1)
@pytest.mark.parametrize(("spur", "status", "tag"), [("01.12.", OFFEN, date(2026, 12, 1)), ("30.12.", OFFEN, date(2025, 12, 30)), ("neulich", FRAGLICH, None)])
def test_p101_kaltenbronn_spurtag_ohne_jahr(am_25_dezember, spur, status, tag):
    d = geaendert("kaltenbronn", ('<td class="column-3"></td><td class="column-4">geschlossen</td>',
                                  f'<td class="column-3">{spur}</td><td class="column-4">gespurt</td>')).loipen[0]
    assert (d.status, d.quelle_aktualisiert_at and d.quelle_aktualisiert_at.date()) == (status, tag)


@pytest.mark.req("P101", ak=2)
def test_p101_tieringen_datum_im_satz_ist_kein_stand():
    text = '<div id="hoernleloipe">Update: Sonntag, 20.12., 19:54 h, kein Schnee bis 4.1.27 Zustand klassische-Loipe: gespurt Wetter: kalt</div>'
    assert sued.lese_tieringen(Selector(text), "").stand is None


@pytest.mark.req("P101", ak=4)
def test_p101_gerstetten_zustand_nach_technik_der_loipe():
    e = lauf("gerstetten")
    assert [(d.name, d.laenge_km, d.technik, d.status) for d in e.loipen] == [
        ("7,5 km Loipe Greuth", 7.5, Technik.KLASSISCH, ZU), ("13 km Loipe Greuth", 13.0, Technik.KLASSISCH, ZU),
        ("17 km Loipe Greuth", 17.0, Technik.KLASSISCH, ZU), ("Loipe Hungerbrunnen", 5.0, Technik.KLASSISCH, ZU),
        ("Skating-Loipe Greuth", None, Technik.SKATING, ZU)]
    # die erste Zeile "nicht präpariert" ist Skating
    offen = geaendert("gerstetten", (">nicht präpariert<", ">präpariert<")).loipen
    assert [d.status for d in offen] == [ZU, ZU, ZU, ZU, OFFEN]


@pytest.mark.req("P102", ak=1)
def test_p102_toelzer_land_vier_weitere_orte():
    e = lauf("toelzerland")
    assert e.vollstaendig and e.warnungen == []
    assert [(d.gebiet_slug, d.laenge_km, d.status) for d in e.loipen[1:5]] == [
        ("bad-toelz-ellbach", 4.3, ZU), ("gaissach", 14.7, ZU), ("geretsried", 8.9, ZU), ("bad-heilbrunn", 11.4, ZU)]


@pytest.mark.req("P102", ak=2)
def test_p102_grainau_und_loisachtal_ein_satz_fuer_alle():
    g, f = lauf("grainau").loipen, lauf("farchant").loipen
    assert {(d.status, d.quelle_aktualisiert_at.date()) for d in g} == {(ZU, date(2026, 12, 10))} and g[1].nachtloipe
    assert {(d.status, d.quelle_aktualisiert_at.date()) for d in f} == {(ZU, date(2026, 12, 11))}
    d = f[3]
    assert (d.name, d.laenge_km, d.technik, d.lat, d.lon) == ("Farchant Ost Orange (Kuhfluchtrunde)", 1.4, Technik.SKATING, 47.53439, 11.12304)
    assert d.source_url == "https://www.zugspitzland.de/tour/loipe-farchant-ost-orange-kuhfluchtrunde"
    assert {d.status for d in geaendert("farchant", ("sind nicht gespurt", "sind frisch gespurt")).loipen} == {OFFEN}
    for satz, status in (("Loipen geöffnet!", OFFEN), ("Loipen teilweise geöffnet", ENG), ("Alle Loipen sind derzeit noch nicht gespurt.", ZU)):
        assert {d.status for d in geaendert("grainau", ("Loipen geschlossen!", satz)).loipen} == {status}, satz


@pytest.mark.req("P102", ak=3)
@pytest.mark.parametrize("satz", ["Alle Loipen gespurt, außer Oberau", "Die Loipen in Oberau sind gespurt", "Loipen bis auf Weiteres nur teilweise gespurt",
                                  "Infos zu den Loipen folgen", "Loipen nicht geschlossen", "Loipen gespurt ab Freitag"])
def test_p102_ausnahme_im_satz_bleibt_unbekannt(satz):
    e = geaendert("farchant", ("Die Loipen im Loisachtal sind nicht gespurt!", satz))
    assert {d.status for d in e.loipen} == {FRAGLICH} and all(d.unbekannte_begriffe for d in e.loipen)
