"""P92 bis P94: Betreiberseiten mit einem Zustand je Loipennetz (öffentlich mit Quellenhinweis), P82 Böhmerwald.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit Ausschnitten der Seiten vom 24.12.2026 unter tests/fixtures/<quelle>/2026-12-24.
Fuer Zustaende, die am 24.12. nicht vorkamen, ersetzt der Test Woerter im Schnappschuss. Mock: keiner.
"""

import re
from copy import deepcopy
from datetime import datetime
from functools import lru_cache

import pytest
from parsel import Selector

from loipen.ablauf import wende_beleg_pflicht_an
from loipen.adapters import ADAPTERS
from loipen.adapters.netzseiten import NETZSEITEN, NetzseitenAdapter, lese_finsterwald, lese_infosnow_grimmialp
from loipen.dubletten import Eintrag, finde_dubletten
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher
from tests.test_plausibel import BERLIN

OFFEN, ENG, ZU, FRAGLICH = Status.OFFEN, Status.EINGESCHRAENKT, Status.GESCHLOSSEN, Status.UNBEKANNT
JETZT = datetime(2026, 12, 24, 20, tzinfo=BERLIN)
QUELLEN = {"trentino-bollettino": 5, "malosco": 1, "ahrntal": 1, "bedretto": 1, "campra": 1, "vallee-de-joux": 3, "gonten": 1, "le-cret": 1,
           "finsterwald": 1, "evolene": 1, "grimmialp": 1, "taesch": 1, "lech": 1, "gnadenalm": 3}


def seite(key: str, datei: str) -> str:
    return (FIXTURES / key / "2026-12-24" / f"{datei}.html").read_text(encoding="utf-8")


def tag(t: int, stunde: int = 0, minute: int = 0) -> datetime:
    return datetime(2026, 12, t, stunde, minute, tzinfo=BERLIN)


# Netz -> (Zustand, offene km, Stand) laut Seite am 24.12.2026
ERWARTET = {
    "osm-passo-coe": (ENG, 9.0, tag(22)), "osm-lavarone-millegrobbe": (ENG, 5.0, tag(24)), "osm-viote-monte-bondone": (ENG, 11.0, tag(24)),
    "osm-passo-san-pellegrino": (OFFEN, 18.0, tag(24)), "osm-val-di-fiemme": (ENG, 4.0, None), "osm-regole-di-malosco": (ENG, 5.5, None),
    "osm-rein-in-taufers": (OFFEN, None, tag(23, 9, 41)), "osm-bedretto": (OFFEN, None, tag(22)), "osm-campra": (OFFEN, 18.0, None),
    "osm-le-brassus": (ENG, 17.0, tag(24, 8, 30)), "osm-le-lieu-le-pont": (ZU, 0.0, tag(24, 8, 30)), "osm-vaulion": (ZU, 0.0, tag(24, 8, 30)),
    "osm-gonten": (ZU, None, tag(24, 12, 15)), "osm-le-cret": (ZU, None, tag(21)), "osm-finsterwald-entlebuch": (ZU, 0.0, tag(12)),
    "osm-evolene": (ENG, 3.7, tag(24, 11, 39)), "osm-grimmialp": (ZU, 0.0, None), "osm-taesch-randa": (ZU, None, None),
    "osm-lech-zug": (OFFEN, 27.7, tag(24, 17)),
}


@lru_cache
def _quellen() -> dict:
    return {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}


def quelle(key: str) -> dict:
    return deepcopy(_quellen()[key])


def lauf(key: str, alt: str | None = None, neu: str = "", jetzt: datetime = JETZT, anzahl: int = -1):
    """Lauf mit dem Schnappschuss, in dem `alt` durch `neu` ersetzt ist."""
    q = quelle(key)
    seiten = SEITEN_QUELLEN.get(key)
    fetcher = FixtureFetcher(key, q["base_url"], seiten=seiten)
    pfad = q["config"]["seiten"][0]
    if alt is not None:
        html = fetcher.get(q["base_url"].rstrip("/") + pfad)
        assert alt in html, (key, alt)
        fetcher = FixtureFetcher(key, q["base_url"], seiten=seiten, ersetze={pfad.strip("/"): html.replace(alt, neu, anzahl)})
    return NetzseitenAdapter(NETZSEITEN[q["adapter"]].leser, uhr=lambda: jetzt.timestamp()).run(q["base_url"], q["config"], fetcher)


def eine(key: str, *args, **kw):
    return lauf(key, *args, **kw).loipen[0]


@pytest.mark.req("P92", ak=3)
@pytest.mark.req("P93", ak=3)
@pytest.mark.req("P94", ak=3)
def test_p92_bis_p94_oeffentlich_mit_quellenhinweis_und_belegpflicht_und_demselben_namen_wie_das_osm_netz():
    osm = {l["gebiet"]: l["name"] for l in quelle("osm-lage-alpen")["config"]["loipen"]}
    assert {quelle(k)["adapter"] for k in QUELLEN} == set(NETZSEITEN) <= set(ADAPTERS)
    for key, anzahl in QUELLEN.items():
        q, e = quelle(key), lauf(key)
        assert q["nutzung"]["erlaubnis"] in ("ausstehend", "liegt_vor") and q["config"]["offen_beleg"] == "pflicht", key
        assert e.vollstaendig and e.warnungen == [] and len(e.loipen) == anzahl, (key, e.warnungen)
        assert q["rang"] < quelle("osm-lage-alpen")["rang"]
        for d in e.loipen:
            assert key == "gnadenalm" or d.name == osm[d.gebiet_slug], d.name


@pytest.mark.req("P92", ak=1)
@pytest.mark.req("P93", ak=1)
@pytest.mark.req("P94", ak=1)
def test_p92_bis_p94_zustand_offene_kilometer_und_stand_je_netz():
    gelesen = {d.gebiet_slug: (d.status, d.gespurt_gesamt_km, d.quelle_aktualisiert_at)
               for k in QUELLEN if k != "gnadenalm" for d in lauf(k).loipen}
    assert gelesen == ERWARTET


@pytest.mark.req("P92", ak=2)
@pytest.mark.parametrize("key", QUELLEN)
def test_p92_bis_p94_umgebaute_seite_gibt_warnung_und_keine_loipe(key):
    q = quelle(key)
    fetcher = FixtureFetcher(key, q["base_url"], ersetze={q["config"]["seiten"][0].strip("/"): "<html><body><h1>Neue Seite</h1></body></html>"})
    e = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher)
    assert e.loipen == [] and e.warnungen and not e.vollstaendig


@pytest.mark.req("P92", ak=3)
def test_p92_offen_ohne_stand_und_kilometer_bleibt_offen_mit_hinweis():
    ohne = eine("malosco", "Accessibili 5,5 km", "Accessibili")
    assert ohne.status == OFFEN and wende_beleg_pflicht_an(ohne, JETZT) and ohne.status == OFFEN and ohne.hinweis
    mit = eine("malosco")
    assert not wende_beleg_pflicht_an(mit, JETZT) and mit.status == ENG
    bedretto = eine("bedretto")
    assert wende_beleg_pflicht_an(bedretto, datetime(2027, 1, 2, tzinfo=BERLIN))  # "PISTA APERTA" vom 22.12. gilt am 2.1. nicht mehr
    taesch = eine("taesch", "Geschlossen", "Geöffnet")
    assert taesch.status == OFFEN and wende_beleg_pflicht_an(taesch, JETZT)


@pytest.mark.req("P92", ak=2)
def test_p92_bedretto_momentaneamente_chiusa_ist_geschlossen():
    """Live-Pruefung 25.12.2026: "PISTA MOMENTANEAMENTE CHIUSA" ergab keinen Befund und damit 0 Loipen."""
    q = quelle("bedretto")
    fetcher = FixtureFetcher("bedretto", q["base_url"], seiten={"": "2026-12-25/startseite.html"})
    r = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher)
    [d] = r.loipen
    assert (d.status, d.quelle_aktualisiert_at) == (ZU, tag(25))


@pytest.mark.req("P92", ak=2)
def test_p92_widerspruch_auf_der_seite_bleibt_unbekannt():
    zu = {d.gebiet_slug: d for d in lauf("trentino-bollettino", "Aperta", "Chiusa").loipen}
    assert {d.status for d in zu.values()} == {ZU} and {d.gespurt_gesamt_km for d in zu.values()} == {None}
    fremd = lauf("trentino-bollettino", "Aperta", "In preparazione").loipen
    assert {d.status for d in fremd} == {FRAGLICH}
    assert eine("le-cret", "Pistes fermées", "Pistes ouvertes").status == FRAGLICH  # offen mit 0 km
    offen = eine("le-cret", "Pistes fermées<br><br>\n<b>Piste en classique: </b>\n0 km", "Pistes ouvertes<br><br>\n<b>Piste en classique: </b>\n5 km")
    assert (offen.status, offen.gespurt_gesamt_km) == (ENG, 5.0)  # von 18 km
    assert eine("finsterwald", "<p>geschlossen</p>", "<p>offen</p>", anzahl=1).status == FRAGLICH


@pytest.mark.req("P92", ak=4)
def test_p92_campra_schliesst_nur_am_genannten_tag():
    assert eine("campra", jetzt=tag(25, 9)).status == ZU
    assert eine("campra", jetzt=tag(26, 9)).status == OFFEN
    assert eine("campra", "Aperti 18 km di piste di sci di fondo", "Piste chiuse", jetzt=tag(26, 9)).status == ZU
    assert eine("campra", "Aperti 18 km", "Aperti 3 km").status == ENG


@pytest.mark.req("P92", ak=4)
@pytest.mark.parametrize("satz, zu, auf", [
    ("Il 25 e 26 dicembre le piste sono chiuse", (25, 26), (24, 27)),
    ("Il 25 dicembre e il 27 dicembre le piste sono chiuse", (25, 27), (26, 28)),
    ("Dal 24 al 26 dicembre le piste sono chiuse", (24, 25, 26), (23, 27)),
    ("Le piste sono chiuse dal 24 dicembre al 26 dicembre", (24, 26), (10, 23, 27)),
    ("Dal 30 dicembre al 2 gennaio le piste sono chiuse", (30, 31), (29,)),
    ("Le piste rimangono chiuse il 28 dicembre", (28,), (27,))])
def test_p92_campra_mehrere_schliesstage(satz, zu, auf):
    alt = "Venerdì 25 dicembre le piste sono chiuse"
    assert [eine("campra", alt, satz, jetzt=tag(t, 9)).status for t in zu] == [ZU] * len(zu)
    assert [eine("campra", alt, satz, jetzt=tag(t, 9)).status for t in auf] == [OFFEN] * len(auf)


@pytest.mark.req("P92", ak=2)
@pytest.mark.parametrize("satz", [
    "Domani le piste sono chiuse", "Le piste sono chiuse fino al 26 dicembre", "Le piste sono chiuse dal 20 dicembre",
    "Piste chiuse per mancanza di neve dal 20 dicembre", "Le piste di fondo sono chiuse", "Le piste sono momentaneamente chiuse",
    "Oggi sono chiuse tutte le piste"])
def test_p92_campra_schliessung_ohne_sicheren_tag_ist_widerspruch(satz):
    assert eine("campra", "Venerdì 25 dicembre le piste sono chiuse", satz).status == FRAGLICH


@pytest.mark.req("P93", ak=2)
def test_p93_einzelne_loipen_ergeben_offen_eingeschraenkt_oder_geschlossen():
    assert eine("gonten", "geschlossen", "geöffnet").status == OFFEN
    assert eine("gonten", ">geschlossen<", ">geöffnet<", anzahl=1).status == ENG
    assert eine("gonten", ">geschlossen<", ">bald<", anzahl=1).status == FRAGLICH
    assert eine("gonten").status_rohtext and len(NETZSEITEN["netz_gonten"].leser(Selector(seite("gonten", "startseite")), JETZT)["Gonten"].roh.split("; ")) == 10
    assert eine("evolene", "Fermé", "Ouvert").status == OFFEN and eine("evolene", "Ouvert", "Fermé").status == ZU
    d = eine("grimmialp", "ausser Betrieb", "in Betrieb")
    assert (d.status, d.gespurt_gesamt_km) == (OFFEN, 21.5)  # Klassisch und Skating auf derselben Strecke einmal gezaehlt
    html = seite("grimmialp", "bericht")
    nur_skating = re.sub(r'alt="ausser Betrieb"((?:(?!ausser Betrieb" title).)*?loipe Skating)', r'alt="in Betrieb"\1', html, flags=re.S)
    d = lese_infosnow_grimmialp(Selector(nur_skating), JETZT)["Diemtigtal"]
    assert (d.status, d.offen_km) == (ENG, 21.5)
    d = eine("vallee-de-joux", "(0/32 km open)", "(32/32 km open)")  # Grandes Roches gehoert zu Le Brassus
    assert (d.status, d.gespurt_gesamt_km) == (ENG, 49.0)
    d = eine("vallee-de-joux", "(0/6 km open)", "(6/6 km open)")  # Alpinski in Le Brassus und L’Orient zaehlt nicht
    assert (d.status, d.gespurt_gesamt_km) == (ENG, 17.0)
    d = eine("vallee-de-joux", "(0/24 km open)", "(24/24 km open)")
    assert (d.status, d.gespurt_gesamt_km) == (ENG, 41.0)


@pytest.mark.req("P93", ak=1)
def test_p93_taesch_liest_die_seitendaten_auch_ohne_sichtbaren_zustand():
    """Am 24. und 25.12.2026 zeigte der sichtbare Text den Zustand mal, mal nur einen Platzhalter."""
    assert "animate-pulse" in seite("taesch", "langlaufloipe") and eine("taesch").status == ZU
    assert lauf("taesch", "__NUXT_DATA__\">[", "__NUXT_DATA__\">[[").loipen == []


@pytest.mark.req("P93", ak=2)
def test_p93_finsterwald_nur_klassisch_gespurt():
    html = seite("finsterwald", "startseite")
    for km in ("9", "2.5", "6.7"):
        assert f"0/{km}km" in html
        html = html.replace(f"0/{km}km", f"{km}/{km}km", 1)
    html = re.sub(r"(klassisch.*?)geschlossen", r"\1offen", html, flags=re.S)
    d = lese_finsterwald(Selector(html), JETZT)["Finsterwald"]
    assert (d.status, d.offen_km, d.alle_km) == (ENG, 18.2, 18.2)


@pytest.mark.req("P94", ak=2)
def test_p94_gnadenalm_betreiber_fuehrt_vor_der_sportwelt():
    assert quelle("gnadenalm")["rang"] < quelle("salzburger-sportwelt")["rang"]


@pytest.mark.req("P94", ak=1)
def test_p94_lech_teilweise_und_ganz_geschlossen():
    d = eine("lech", "27,7 / 27,7", "9,5 / 27,7")
    assert (d.status, d.gespurt_gesamt_km) == (ENG, 9.5)
    assert eine("lech", "27,7 / 27,7", "0 / 27,7").status == ZU


@pytest.mark.req("P94", ak=2)
def test_p94_gnadenalm_einzelne_loipe_nur_wenn_alle_offen_oder_alle_zu():
    alle = lauf("gnadenalm").loipen
    assert [(d.name, d.status, d.gespurt_gesamt_km) for d in alle] == [
        ("Gnadenalm Loipe blau (27)", OFFEN, 3.5), ("Gnadenalm Loipe rot (28)", OFFEN, 5.5), ("Gnadenalm Loipe schwarz (29)", OFFEN, 7.2)]
    assert not any(wende_beleg_pflicht_an(d, JETZT) for d in alle)
    ohne_blau = lauf("gnadenalm", "20 km", "16,5 km").loipen
    assert {d.status for d in ohne_blau} == {FRAGLICH}
    teil = lauf("gnadenalm", "20 km", "8 km").loipen  # welche der drei offen ist, sagt die Seite nicht
    assert {(d.status, d.gespurt_gesamt_km) for d in teil} == {(FRAGLICH, None)}
    assert {d.status for d in lauf("gnadenalm", "geöffnet", "geschlossen", anzahl=1).loipen} == {ZU}


@pytest.mark.req("P92", ak=3)
@pytest.mark.req("P94", ak=3)
def test_p92_bis_p94_betreiber_fuehrt_und_verdeckt_nur_sein_netz():
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    neu = [(k, d) for k in QUELLEN for d in lauf(k).loipen]
    osm = [l for l in quelle("osm-lage-alpen")["config"]["loipen"]]

    def eintrag(i, name, key, slug, lat=None, lon=None):
        return Eintrag(i, name, key, quelle(key)["rang"], slug, gebiete[slug]["name"], lat, lon, gebiete[slug]["region"])
    eintraege = [eintrag(i, d.name, k, d.gebiet_slug) for i, (k, d) in enumerate(neu)]
    eintraege += [eintrag(1000 + i, l["name"], "osm-lage-alpen", l["gebiet"], l["lat"], l["lon"]) for i, l in enumerate(osm)]
    verdeckt = finde_dubletten(eintraege)
    assert len(verdeckt) == len(ERWARTET)
    assert all(osm[v - 1000]["gebiet"] == neu[f][1].gebiet_slug for v, f in verdeckt.items())


@pytest.mark.req("P82", ak=3)
def test_p82_boehmerwald_loipen_einzeln_statt_osm_netz():
    from tests.test_alpenluecken import ooe

    n = {d.name: d for d in ooe().loipen if d.gebiet_slug == "boehmerwald-schoeneben"}
    assert len(n) == 12 and {d.status for d in n.values()} == {OFFEN, ZU}
    assert sorted(k for k, d in n.items() if d.status == OFFEN) == ["Christian-Hoffmann-Loipe", "Glöckelberg-Loipe", "Jägerhütte-Loipe",
                                                                   "Moldaublick-Loipe", "Wilderersteig-Loipe"]
    assert "osm-boehmerwald-schoeneben" not in {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}


# Schnappschuss 01.01.2027: Zustand je Pistenfarbe, daneben eine Sperre fuer ein Rennen am 3. Januar bis 13 Uhr
def campra_januar(alt: str = "", neu: str = "", jetzt: datetime = datetime(2027, 1, 1, 9, tzinfo=BERLIN)):
    q = quelle("campra")
    html = (FIXTURES / "campra" / "2027-01-01" / "startseite.html").read_text(encoding="utf-8")
    assert alt in html
    fetcher = FixtureFetcher("campra", q["base_url"], ersetze={q["config"]["seiten"][0].strip("/"): html.replace(alt, neu) if alt else html})
    return NetzseitenAdapter(NETZSEITEN[q["adapter"]].leser, uhr=lambda: jetzt.timestamp()).run(q["base_url"], q["config"], fetcher).loipen[0].status


@pytest.mark.req("P92", ak=1)
def test_p92_campra_zustand_je_pistenfarbe():
    zu = "Le piste rossa e nera sono chiuse fino a nuovo avviso."
    assert campra_januar() == ENG
    assert campra_januar("Aperta la pista blu. " + zu, "Aperte le piste blu, rossa e nera.") == OFFEN
    assert campra_januar("Aperta la pista blu", "Aperta la pista rossa") == FRAGLICH  # Farbe offen und geschlossen
    assert campra_januar(zu, "Le piste sono momentaneamente chiuse.") == FRAGLICH


@pytest.mark.req("P92", ak=4)
def test_p92_campra_sperre_bis_zur_genannten_stunde():
    assert campra_januar(jetzt=datetime(2027, 1, 2, 15, tzinfo=BERLIN)) == ENG
    assert campra_januar(jetzt=datetime(2027, 1, 3, 9, tzinfo=BERLIN)) == ZU
    assert campra_januar(jetzt=datetime(2027, 1, 3, 13, tzinfo=BERLIN)) == ENG
