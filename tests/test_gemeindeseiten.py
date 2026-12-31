"""P86 bis P90: Gemeinde- und Vereinsseiten mit Loipenbericht.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit den Schnappschuessen vom 24.12.2026 unter tests/fixtures/<quelle>/2026-12-24.
Fuer Zustaende, die am 24.12. nirgends vorkamen, ersetzt der Test ein Wort im Schnappschuss. Mock: keiner.
"""

from copy import deepcopy
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import pytest

from loipen.ablauf import wende_beleg_pflicht_an
from loipen.adapters import ADAPTERS
from loipen.adapters.gemeindeseiten import GEMEINDESEITEN, _abstand_m, deute_zustand
from loipen.dubletten import Eintrag, finde_dubletten
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher

BERLIN = ZoneInfo("Europe/Berlin")
OFFEN, ENG, ZU, FRAGLICH = Status.OFFEN, Status.EINGESCHRAENKT, Status.GESCHLOSSEN, Status.UNBEKANNT
QUELLEN = {"oberharz": 27, "loipenpark-rhoen": 23, "hoher-meissner": 4, "johanngeorgenstadt": 9, "muldenhammer": 5, "seiffen": 4,
           "schoeneck": 2, "marienberg": 6, "koenigsfeld": 6, "lossburg": 5, "heuberg": 15, "argenbuehl": 9, "traunstein": 4,
           "saalachtal": 14, "lungau": 14, "zell-am-see-kaprun": 9, "gais": 8}


@lru_cache
def _quellen() -> dict:
    return {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] in QUELLEN}


def quelle(key: str) -> dict:
    return deepcopy(_quellen()[key])


def fetcher(key: str, ersetze: dict | None = None) -> FixtureFetcher:
    return FixtureFetcher(key, quelle(key)["base_url"], ersetze=ersetze, seiten=SEITEN_QUELLEN.get(key))


def lauf(key: str, ersetze: dict | None = None):
    q = quelle(key)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], fetcher(key, ersetze))


def pfad(key: str, nr: int = 0) -> str:
    seite = quelle(key)["config"]["seiten"][nr]
    return (seite if isinstance(seite, str) else seite["pfad"]).strip("/")


def geaendert(key: str, alt: str, neu: str, anzahl: int = 1, nr: int = 0):
    """Lauf mit einem Schnappschuss, in dem `alt` durch `neu` ersetzt ist."""
    html = fetcher(key).get(quelle(key)["base_url"] + "/" + pfad(key, nr))
    assert alt in html, (key, alt)
    return lauf(key, {pfad(key, nr): html.replace(alt, neu, anzahl)})


def nach_key(e) -> dict:
    return {d.source_key: d for d in e.loipen}


AUSNAHME_BELEG = {"saalachtal", "lungau", "zell-am-see-kaprun"}


@pytest.mark.req("P86", ak=4)
@pytest.mark.req("P87", ak=4)
@pytest.mark.req("P88", ak=5)
@pytest.mark.req("P89", ak=4)
@pytest.mark.req("P90", ak=2)
def test_p86_bis_p90_alle_quellen_oeffentlich_mit_belegpflicht_und_eigenem_gebiet():
    regionen = {g["slug"]: g["region"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert set(GEMEINDESEITEN) == {quelle(k)["adapter"] for k in QUELLEN}
    for key, anzahl in QUELLEN.items():
        q, e = quelle(key), lauf(key)
        # saalachtal, lungau, zell-am-see-kaprun: gepflegte Listen mit offen und zu gemischt (26.12.2026, AGENT.md 9.2)
        erwartet = {"quelle_belegt"} if key in AUSNAHME_BELEG else {"pflicht"}
        assert q["nutzung"]["erlaubnis"] in ("ausstehend", "liegt_vor") and q["config"]["offen_beleg"] in erwartet, key
        assert e.vollstaendig and e.warnungen == [] and len(e.loipen) == anzahl, (key, e.warnungen, len(e.loipen))
        assert all(d.gebiet_slug in regionen and d.hinweis is None and not d.unbekannte_begriffe for d in e.loipen), key
        assert set(q["schliesst"]) <= {d.gebiet_slug for d in e.loipen}, key
    assert {regionen[g] for k in ("oberharz", "loipenpark-rhoen", "hoher-meissner") for g in quelle(k)["schliesst"]} == {
        "harz", "hessische-rhoen", "osm-rhoen", "nordhessen"}
    assert regionen["gais"] == "ostschweiz"


@pytest.mark.req("P86", ak=4)
@pytest.mark.parametrize("key", [k for k in QUELLEN if k not in ("loipenpark-rhoen", "zell-am-see-kaprun")])
def test_p86_bis_p90_umgebaute_seite_gibt_warnung_und_unvollstaendigen_lauf(key):
    e = lauf(key, {pfad(key): "<html><body><h1>Neue Seite</h1></body></html>"})
    assert e.loipen == [] and e.warnungen and not e.vollstaendig


@pytest.mark.req("P87", ak=2)
@pytest.mark.parametrize("text, erwartet, bekannt", [
    ("nicht gespurt", ZU, True), ("nicht mehr befahrbar", ZU, True), ("nicht gewalzt", ZU, True), ("gewalzt", OFFEN, True),
    ("gespurt am 19.12.", OFFEN, True), ("teilweise gespurt", ENG, True), ("-", FRAGLICH, True), ("", FRAGLICH, True),
    ("Der Loipenbetrieb ist leider noch nicht möglich.", ZU, True), ("Die Loipe ist frisch gespurt.", OFFEN, True),
    ("Die Loipe ist gespurt, stellenweise wenig Schnee.", ENG, True),
    ("Klassisch gespurt, Skating nicht gespurt", FRAGLICH, False), ("gespurt am 19.12., nicht befahrbar", FRAGLICH, False),
    ("Die Loipe ist gespurt, sobald genug Schnee liegt.", FRAGLICH, False), ("Wird morgen gespurt", FRAGLICH, False),
    ("Die Loipe ist kaum befahrbar", FRAGLICH, False), ("Die Loipe ist nirgends gespurt", FRAGLICH, False),
    ("Die Loipe ist morgen geöffnet", FRAGLICH, False), ("Der Loipenbetrieb ist möglich.", OFFEN, True),
    ("Der Loipenbetrieb ist eingeschränkt möglich.", ENG, True), ("Die Loipen sind wieder sehr gut gespurt.", OFFEN, True),
    ("Der Loipenbetrieb ist möglich ab Freitag", FRAGLICH, False), ("Die Loipe ist möglich, sowie Schnee fällt", FRAGLICH, False),
    ("Die Loipe ist gespurt, die Nutzung wird aber nicht empfohlen", FRAGLICH, False), ("Die Loipe ist befahrbar ab Parkplatz", OFFEN, True),
    ("gespurt am 19.12., inzwischen abgetaut", FRAGLICH, False), ("gespurt am 19.12. kein Schnee mehr", FRAGLICH, False),
    ("gespurt am 19.12., mit Kunstschnee beschneit", OFFEN, True), ("gespurt am 19.12. beleuchtet bis 20:00 Uhr", OFFEN, True),
    ("Wunderpiste", FRAGLICH, False)])
def test_p87_satzmuster_widerspruch_und_bedingung_bleiben_unbekannt(text, erwartet, bekannt):
    assert deute_zustand(text) == (erwartet, bekannt)


@pytest.mark.req("P86", ak=1)
def test_p86_oberharz_orte_laenge_und_zustand():
    n = nach_key(lauf("oberharz"))
    d = n["tischlertalloipe-altenau"]
    assert (d.status, d.laenge_km, d.schwierigkeit, d.gebiet_slug) == (ZU, 10.58, Schwierigkeit.SCHWER, "oberharz-altenau")
    assert len({x.gebiet_slug for x in n.values()}) == 6
    assert n["abkuerzung-hasenbergloipe-wildemann"].laenge_km is None  # Quelle: 0.01km
    assert n["kurparkloipe-beleuchtet-buntenbock"].nachtloipe and n["kurparkloipe-buntenbock"].nachtloipe is None
    assert geaendert("oberharz", ">gesperrt<", ">gespurt<").loipen[0].status == OFFEN


@pytest.mark.req("P86", ak=2)
def test_p86_loipenpark_rhoen_ampelbilder_stand_und_keine_winterwanderwege():
    e = lauf("loipenpark-rhoen")
    n = nach_key(e)
    assert not any("Winterwander" in d.name or "Rotes Haus" in d.name for d in e.loipen)
    d = n["alte-reichsstrasse"]
    assert (d.status_klassisch, d.status_skating, d.technik, d.laenge_km) == (ZU, ZU, Technik.BEIDES, 8.8)
    assert d.quelle_aktualisiert_at == datetime(2026, 2, 22, tzinfo=BERLIN)
    assert n["loipenzentrum"].laenge_km is None and "2-15 km" in n["loipenzentrum"].rohtext
    assert (n["rhoenwaldloipe-hildersde"].technik, n["taufsteinloipe-im-vogelsberg"].gebiet_slug) == (Technik.KLASSISCH, "vogelsberg")
    # derselbe Name auf zwei Seiten bleibt getrennt
    assert {n[f"rhoen-{g}-anschluss-guckas"].laenge_km for g in ("kreuzberg", "schwarze-berge")} == {3.1, 1.4}
    gut = geaendert("loipenpark-rhoen", "schlecht.png", "gut.png").loipen[0]
    assert (gut.status, gut.status_klassisch, gut.status_skating) == (OFFEN, OFFEN, ZU)
    assert geaendert("loipenpark-rhoen", "schlecht.png", "mittel.png").loipen[0].status == ENG
    fremd = geaendert("loipenpark-rhoen", "schlecht.png", "tauwetter.png").loipen[0]
    assert fremd.status == FRAGLICH and fremd.unbekannte_begriffe == [("status", "tauwetter")]


@pytest.mark.req("P86", ak=3)
def test_p86_hoher_meissner_strich_ist_keine_aussage():
    e = lauf("hoher-meissner")
    assert {d.status for d in e.loipen} == {FRAGLICH} and [d.laenge_km for d in e.loipen] == [9.0, 1.5, 5.0, 5.0]
    assert e.loipen[0].quelle_aktualisiert_at == datetime(2026, 12, 14, tzinfo=BERLIN)


@pytest.mark.req("P87", ak=1)
def test_p87_johanngeorgenstadt_gespurt_mit_stand():
    n = nach_key(lauf("johanngeorgenstadt"))
    kamm, magistrale, familie = (n[k] for k in ("kammloipe-johann-stadt-weitersglashuette", "skimagistrale-bis-grenzuebergang", "familienloipe"))
    assert (kamm.status, kamm.status_rohtext, kamm.laenge_km) == (OFFEN, "gespurt am 19.12.", None)
    assert kamm.name == "Kammloipe Johanngeorgenstadt - Weitersglashütte"
    assert kamm.quelle_aktualisiert_at == datetime(2026, 12, 23, 13, 30, tzinfo=BERLIN)
    assert (magistrale.laenge_km, familie.status, familie.laenge_km) == (2.5, ZU, 4.5)
    assert n["rollerbahn-am-loipenhaus"].nachtloipe and n["wettkampfloipe-am-nachwuchszentrum-sven-hannawald"].kunstschnee
    assert "loipenhaus" not in n
    assert n["wettkampfloipe-am-nachwuchszentrum-sven-hannawald"].stammdaten == {"merkmale": ["kunstschnee"]}
    alt = nach_key(geaendert("johanngeorgenstadt", "gespurt am 19.12.", "gespurt am 05.12.", anzahl=-1))["kammloipe-johann-stadt-weitersglashuette"]
    assert alt.quelle_aktualisiert_at == datetime(2026, 12, 5, tzinfo=BERLIN)  # der Tag der Spur, nicht der Bericht vom 23.12.
    assert wende_beleg_pflicht_an(alt, datetime(2026, 12, 24, tzinfo=BERLIN)) and alt.status == OFFEN and alt.hinweis
    jetzt = datetime(2026, 12, 24, 12, tzinfo=BERLIN)
    assert not wende_beleg_pflicht_an(kamm, jetzt) and kamm.status == OFFEN  # Stand vom Vortag belegt "gespurt"


@pytest.mark.req("P87", ak=2)
@pytest.mark.req("P87", ak=4)
def test_p87_muldenhammer_freitext_und_schneehoehe_nur_im_rohtext():
    e = lauf("muldenhammer")
    assert {d.status for d in e.loipen} == {ZU} and e.loipen[0].quelle_aktualisiert_at == datetime(2026, 12, 18, tzinfo=BERLIN)
    assert "Schneehöhe 5 cm" in e.loipen[0].rohtext and e.loipen[0].schneehoehe_cm is None
    offen = geaendert("muldenhammer", "Der Loipenbetrieb ist leider noch nicht möglich.", "Die Loipe ist gespurt.").loipen[1]
    assert offen.status == OFFEN
    satz = "Der Loipenbetrieb ist leider aufgrund des warmen Regenwetters nicht mehr möglich."
    e = geaendert("muldenhammer", satz, "Die Loipen sind frisch gespurt.", anzahl=-1)
    assert len(e.loipen) == 5 and nach_key(e)["ortsteil-schneckenstein"].status == OFFEN
    assert wende_beleg_pflicht_an(offen, datetime(2026, 12, 30, tzinfo=BERLIN)) and offen.status == OFFEN  # Bericht 12 Tage alt, Hinweis statt "unbekannt"


@pytest.mark.req("P87", ak=3)
def test_p87_seiffen_schoeneck_marienberg():
    for key, namen, stand in (
            ("seiffen", {"Ortsloipe Seiffen", "Schwartenbergloipe", "Sportweltloipe", "Loipe Richtung Kliny"}, datetime(2026, 12, 16, 8, tzinfo=BERLIN)),
            ("schoeneck", {"Kammloipe Schöneck", "Ortsloipen Schöneck"}, datetime(2026, 12, 16, 9, tzinfo=BERLIN)),
            ("marienberg", {f"Loipen {o}" for o in ("Satzung", "Rübenau", "Reitzenhain", "Kühnhaide", "Pobershau", "Gelobtland")},
             datetime(2026, 2, 23, tzinfo=BERLIN))):
        e = lauf(key)
        assert {d.name for d in e.loipen} == namen and {d.status for d in e.loipen} == {ZU}
        assert {d.quelle_aktualisiert_at for d in e.loipen} == {stand}
    assert geaendert("seiffen", ": nicht gespurt", ": gespurt").loipen[0].status == OFFEN
    ohne = geaendert("marienberg", "Stand:", "Angaben")
    assert len(ohne.loipen) == 6 and ohne.warnungen  # Zustand bleibt lesbar, der fehlende Stand wird gemeldet


@pytest.mark.req("P88", ak=1)
def test_p88_koenigsfeld_technik_schwierigkeit_und_aeltester_stand():
    n = nach_key(lauf("koenigsfeld"))
    k, s = n["enzianwiese-klassisch"], n["enzianwiese-skating"]
    assert (k.technik, k.schwierigkeit, k.laenge_km, s.technik, s.laenge_km) == (Technik.KLASSISCH, Schwierigkeit.MITTEL, 13.0, Technik.SKATING, 5.0)
    assert {d.gebiet_slug for d in n.values()} == {"ferienland-schwarzwald"} and {d.status for d in n.values()} == {ZU}
    aelter = geaendert("koenigsfeld", "Stand: 22.12.2026", "Stand: 02.12.2026")
    assert aelter.loipen[-1].quelle_aktualisiert_at == datetime(2026, 12, 2, tzinfo=BERLIN)


@pytest.mark.req("P88", ak=2)
def test_p88_lossburg_und_traunstein():
    n = nach_key(lauf("lossburg"))
    d = n["lossburg-langlaufspur-2-steinwaldspur"]
    assert (d.status, d.technik, d.schwierigkeit, d.laenge_km) == (ZU, Technik.BEIDES, Schwierigkeit.MITTEL, 6.3)
    assert n["lossburg-langlaufspur-24-hoefe"].technik == Technik.KLASSISCH and d.quelle_aktualisiert_at is None
    t = nach_key(lauf("traunstein"))
    assert {k: v.technik for k, v in t.items()} == {"tobias-angerer-loipe": Technik.BEIDES, "loipe-kammer-rettenbach": Technik.KLASSISCH,
                                                   "loipe-wolkersdorf": Technik.BEIDES, "loipe-haslach": Technik.SKATING}
    assert {v.quelle_aktualisiert_at for v in t.values()} == {datetime(2026, 2, 20, tzinfo=BERLIN)}


@pytest.mark.req("P88", ak=3)
def test_p88_heuberg_je_technik_mit_schneehoehe_ohne_stand():
    n = nach_key(lauf("heuberg"))
    d = n["birental"]
    assert (d.status_klassisch, d.status_skating, d.laenge_km, d.schneehoehe_cm, d.quelle_aktualisiert_at) == (ZU, ZU, 4.8, 0, None)
    assert n["bubsheimer-loipe"].technik == Technik.KLASSISCH and n["steighof-flutlichtloipe"].nachtloipe
    assert [d.name for d in n.values() if d.nachtloipe is False] == ["Mahlstetter Loipe"]
    gespurt = geaendert("heuberg", "Skating nicht gewalzt", "Skating gewalzt").loipen[0]
    assert (gespurt.status, gespurt.status_klassisch, gespurt.status_skating) == (OFFEN, ZU, OFFEN)


@pytest.mark.req("P88", ak=4)
def test_p88_argenbuehl_farbige_punkte():
    assert {d.status for d in lauf("argenbuehl").loipen} == {ZU}
    for farbe, status in (("grüne", OFFEN), ("gelbe", ENG)):
        d = geaendert("argenbuehl", 'alt="rote markierung"', f'alt="{farbe} markierung"').loipen[0]
        assert (d.status, d.status_skating, d.status_klassisch) == (status, status, ZU)
    fremd = geaendert("argenbuehl", 'alt="rote markierung"', 'alt="lila markierung"').loipen[0]
    assert ("status", "lila markierung") in fremd.unbekannte_begriffe


@pytest.mark.req("P89", ak=1)
@pytest.mark.req("P89", ak=4)
def test_p89_saalachtal_liest_alle_seiten_und_offen_braucht_beleg():
    f = fetcher("saalachtal")
    q = quelle("saalachtal")
    e = ADAPTERS["saalachtal"].run(q["base_url"], q["config"], f)
    assert [u.rsplit("=", 1)[1] for u in f.abgerufen] == ["1", "2", "3", "4", "5"]  # die leere fuenfte Seite beendet die Liste
    n = nach_key(e)
    assert not any("Nordic Plus" in d.name for d in e.loipen)
    d = n["loipe-wildalm"]
    assert (d.status, d.laenge_km, d.schwierigkeit, d.gebiet_slug, d.lat) == (OFFEN, 13.2, Schwierigkeit.MITTEL, "heutal-unken", 47.6607)
    assert d.source_url == "https://www.lofer.com/de/tour/loipe-wildalm~207" and all(x.lat for x in e.loipen)
    assert wende_beleg_pflicht_an(d, datetime(2026, 12, 24, tzinfo=BERLIN)) and d.status == OFFEN and d.hinweis


@pytest.mark.req("P89", ak=2)
def test_p89_lungau_folgeseite_und_ohne_gnadenalm():
    e = lauf("lungau")
    n = nach_key(e)
    assert not any("Gnadenalm" in d.name for d in e.loipen) and all(d.lat for d in e.loipen)
    d = n["beschneit-taurachloipe-st-andrae-neu-2026"]
    assert (d.name, d.status, d.kunstschnee, d.technik, d.laenge_km) == ("Taurachloipe", ENG, True, Technik.BEIDES, 6.0)
    assert (n["loipe-zederhaus"].gebiet_slug, n["hoehenloipe-preber-122286256"].gebiet_slug) == ("zederhaus", "prebersee")
    assert n["murtalloipe-121805498"].laenge_km == 38.0


@pytest.mark.req("P89", ak=2)
def test_p89_lungau_streckenverlauf_aus_kml():
    """27.12.2026: Weltcuploipe Obertauern hatte nur den Startpunkt; die Seite bietet je Loipe eine KML (echter Schnappschuss)."""
    e = lauf("lungau")
    n = nach_key(e)
    d = n["obertauern-weltcuploipe"]
    assert len(d.verlauf) > 100 and d.verlauf[0] == (47.25017, 13.54158) and (d.lat, d.lon) == d.verlauf[0]
    assert all(x.verlauf for x in e.loipen) and not any("Streckenverlauf" in w for w in e.warnungen)
    # Review 27.12.2026: der Startpunkt (Point) am Dateiende ist kein Streckenpunkt, Teilstuecke mit Luecke werden nicht verbunden
    hammer = n["hammer-twenger-lantschfeldloipe"].verlauf
    assert sum(_abstand_m(a, b) for a, b in zip(hammer, hammer[1:], strict=False)) / 1000 < 11  # nicht 19 km mit Schlussgerade
    murtal = n["murtalloipe-121805498"].verlauf
    assert max(_abstand_m(a, b) for a, b in zip(murtal, murtal[1:], strict=False)) < 500  # keine Spruenge ueber Luecken
    fehlt = lauf("lungau", {"gs/kml/de/obertauern-weltcuploipe.kml": "<kml/>"})
    assert nach_key(fehlt)["obertauern-weltcuploipe"].verlauf is None  # ohne Linie bleibt es beim Startpunkt der Liste


@pytest.mark.req("P89", ak=3)
def test_p89_zell_am_see_kaprun_verlauf_und_fehlende_seite():
    n = nach_key(lauf("zell-am-see-kaprun"))
    d = n["schlossloipe"]
    assert (d.name, d.status, d.schwierigkeit, d.technik, d.laenge_km) == ("Schlossloipe", ZU, Schwierigkeit.MITTEL, Technik.BEIDES, 4.6)
    assert (d.lat, d.lon) == d.verlauf[0] == (47.27496, 12.75952) and n["nachtloipe"].nachtloipe
    q = quelle("zell-am-see-kaprun")
    q["config"]["seiten"] = ["/de/tour/gibt-es-nicht~1", *q["config"]["seiten"]]
    e = ADAPTERS["zellamsee"].run(q["base_url"], q["config"], fetcher("zell-am-see-kaprun"))
    assert len(e.loipen) == 9 and not e.vollstaendig and len(e.warnungen) == 1
    assert all(x.zustand_gelesen for x in e.loipen)  # B28: "unbekannt" ersetzt den alten Zustand auch im Teillauf


@pytest.mark.req("P90", ak=1)
def test_p90_gais_symbole_je_technik():
    n = nach_key(lauf("gais"))
    d = n["nachtloipe"]
    assert (d.status, d.technik, d.laenge_km, d.nachtloipe) == (ZU, Technik.BEIDES, 2.3, True)
    assert n["rietli-hackbuehl"].laenge_km is None and "retour 4 km" in n["rietli-hackbuehl"].rohtext
    for symbol, status in (("icon-offen", OFFEN), ("icon-kritisch", ENG)):
        x = geaendert("gais", "icon-geschlossen", symbol).loipen[0]
        assert (x.status, x.status_klassisch, x.status_skating) == (status, status, ZU)


@pytest.mark.req("P87", ak=3)
@pytest.mark.req("P88", ak=1)
@pytest.mark.req("P89", ak=2)
def test_p87_bis_p89_neue_quellen_verdecken_keine_fremden_loipen():
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    paare = [(k, d) for k in QUELLEN for d in lauf(k).loipen]
    eintraege = [Eintrag(i, d.name, k, quelle(k)["rang"], d.gebiet_slug, gebiete[d.gebiet_slug]["name"], d.lat, d.lon,
                         gebiete[d.gebiet_slug]["region"], d.laenge_km, d.technik.value) for i, (k, d) in enumerate(paare)]
    steiermark = Eintrag(9999, "Höhenloipe Prebersee", "steiermark", 3, "prebersee", gebiete["prebersee"]["name"], 47.1875, 13.8600, "lungau", 10.0, "")
    gleich = finde_dubletten([*eintraege, steiermark])
    assert set(gleich) == {9999} and paare[gleich[9999]][1].name == "Höhenloipe Prebersee"
    rang = {q["key"]: q.get("rang") for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}
    assert rang["koenigsfeld"] == rang["loipenportal"] == 4  # sonst stuft P22 AK 3 die uebrigen Loipen im Ferienland zurueck


@pytest.mark.req("P89", ak=2)
def test_p89_lungau_kml_netzfehler_kostet_nur_den_verlauf():
    import httpx

    class Zeitueberschreitung(FixtureFetcher):
        def get(self, url):
            if url.endswith(".kml"):
                raise httpx.ReadTimeout("zu langsam")
            return super().get(url)

    q = quelle("lungau")
    e = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], Zeitueberschreitung("lungau", q["base_url"], seiten=SEITEN_QUELLEN.get("lungau")))
    assert len(e.loipen) == 14 and all(d.verlauf is None for d in e.loipen) and len(e.warnungen) == 14
