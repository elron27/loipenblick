"""P95 bis P99: Allgaeu vollstaendig, Vereins- und Gemeindeseiten mit Loipenbericht und Stammdaten ohne Bericht (öffentlich mit Quellenhinweis).

Fixture-Regressionstest (CLAUDE.md Regel 10) mit Ausschnitten der Seiten vom 25.12.2026 unter tests/fixtures/<quelle>/2026-12-25.
Am 25.12. war keine Loipe im Allgaeu gespurt; fuer andere Zustaende ersetzt der Test ein Wort oder Bild im Schnappschuss.
"""

from copy import deepcopy
from datetime import UTC, date, datetime
from functools import lru_cache
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from loipen.ablauf import wende_beleg_pflicht_an
from loipen.adapters import ADAPTERS
from loipen.adapters.allgaeu_gemeinden import ALLGAEU_SEITEN, _seitenzustand
from loipen.adapters.gemeindeseiten import Bericht, GemeindeseitenAdapter, Zeile
from loipen.details import gepflegte_stammdaten
from loipen.dubletten import Eintrag, finde_dubletten
from loipen.gleiche import lade as lade_gleiche
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from loipen.plausibel import geschlossen_vom_vorwinter
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher

BERLIN = ZoneInfo("Europe/Berlin")
OFFEN, ENG, ZU, FRAGLICH = Status.OFFEN, Status.EINGESCHRAENKT, Status.GESCHLOSSEN, Status.UNBEKANNT
BERICHTE = {"kaufbeuren": 16, "stoettwang": 3, "oberguenzburg": 5, "eggenthal": 5, "nesselwang": 3, "wildpoldsried": 5,
            "dietmannsried": 7, "oy-mittelberg": 4, "immenstadt-stadt": 10, "westallgaeu": 23,
            "wintersportbericht-oberallgaeu": 36}
STAMMDATEN = {"ostallgaeu": 29, "lechbruck-gemeinde": 1, "goerisried": 2, "wald-allgaeu": 1, "aitrang": 3, "buchenberg": 4, "haldenwang": 3,
              "altusried": 4, "weitnau": 2, "missen-wilhams": 6, "alpsee-gruenten": 5, "bad-hindelang": 3, "ottobeuren": 6,
              "heimenkirch": 1}


@lru_cache
def _quellen() -> dict:
    return {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}


@lru_cache
def _gebiete() -> dict:
    return {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}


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


@pytest.mark.req("P95", ak=4)
@pytest.mark.req("P96", ak=4)
@pytest.mark.req("P97", ak=3)
@pytest.mark.req("P99", ak=4)
def test_p95_bis_p97_alle_quellen_oeffentlich_mit_quellenhinweis_und_belegpflicht_und_eigenem_gebiet():
    assert set(ALLGAEU_SEITEN) == {quelle(k)["adapter"] for k in BERICHTE}
    for key, anzahl in BERICHTE.items():
        q, e = quelle(key), lauf(key)
        assert q["nutzung"]["erlaubnis"] == "ausstehend" and q["config"]["offen_beleg"] == "pflicht", key
        assert e.vollstaendig and e.warnungen == [] and len(e.loipen) == anzahl, (key, e.warnungen, len(e.loipen))
        assert all(d.gebiet_slug in _gebiete() and not d.unbekannte_begriffe for d in e.loipen), key
        assert set(q.get("schliesst", [])) <= {d.gebiet_slug for d in e.loipen}, key


@pytest.mark.req("P95", ak=4)
@pytest.mark.req("P96", ak=4)
@pytest.mark.req("P97", ak=3)
@pytest.mark.req("P99", ak=4)
@pytest.mark.parametrize("key", BERICHTE)
def test_p95_bis_p97_umgebaute_seite_gibt_warnung_und_unvollstaendigen_lauf(key):
    leer = "<html><body><h1>Neue Seite</h1></body></html>"
    e = lauf(key, {pfad(key, i): leer for i in range(len(quelle(key)["config"]["seiten"]))})
    assert e.loipen == [] and e.warnungen and not e.vollstaendig


@pytest.mark.req("P95", ak=1)
def test_p95_kaufbeuren_bild_je_technik_stand_und_saubere_namen():
    e = lauf("kaufbeuren")
    n = nach_key(e)
    assert {d.status for d in e.loipen} == {ZU}
    assert {d.quelle_aktualisiert_at for d in e.loipen} == {datetime(2026, 2, 21, 16, 0, tzinfo=BERLIN)}
    d = n["aschthal-kf6"]
    assert (d.name, d.laenge_km, d.nachtloipe, d.technik) == ("Aschthal (Kf6)", 3.0, True, Technik.BEIDES)
    assert n["uebungsrunde-wenglinger-steige"].laenge_km == 1.0 and n["hirschzell-mooshuette-kf8"].laenge_km == 9.5
    assert "auerbergloipe" not in n  # nur zum Rennen gespurt
    # erstes Bild der ersten Loipe ist die klassische Spur: g = gut, o = bedingt moeglich
    assert geaendert("kaufbeuren", "/r.png", "/g.png", 2).loipen[0].status == OFFEN
    assert geaendert("kaufbeuren", "/r.png", "/o.png", 2).loipen[0].status == ENG
    fremd = geaendert("kaufbeuren", "/r.png", "/lila.png", 2).loipen[0]
    assert fremd.status == FRAGLICH and fremd.unbekannte_begriffe
    assert "Kein Stand" in geaendert("kaufbeuren", "Letzte Aktualisierung", "Update").warnungen[0]


@pytest.mark.req("P95", ak=1)
def test_p95_stoettwang_kennt_nur_das_bild_gesperrt():
    e = lauf("stoettwang")
    assert [(d.name, d.laenge_km, d.status) for d in e.loipen] == [
        ("Loipe Linden", 2.0, ZU), ("Loipe Hack", 10.0, ZU), ("Loipe Stöttwang", 6.0, ZU)]
    neu = geaendert("stoettwang", "Loipe-gesperrt.png", "Loipe-frei.png", 2).loipen[0]
    assert neu.status == FRAGLICH and neu.unbekannte_begriffe


@pytest.mark.req("P95", ak=2)
def test_p95_oberguenzburg_legende_techniken_und_stand():
    e = lauf("oberguenzburg")
    n = nach_key(e)
    assert {d.status for d in e.loipen} == {ZU} and e.loipen[0].quelle_aktualisiert_at == datetime(2026, 1, 19, 18, 0, tzinfo=BERLIN)
    assert n["uebungsrunde"].technik == Technik.SKATING and n["basisrunde"].technik == Technik.BEIDES and n["flutlichtrunde"].nachtloipe
    assert geaendert("oberguenzburg", "_Erase.png", "_Apply.png", 99).loipen[0].status == OFFEN
    assert geaendert("oberguenzburg", "_Erase.png", "_Warning.png", 99).loipen[0].status == ENG  # nicht gespurt, aber befahrbar
    hand = gepflegte_stammdaten(CONFIG_DIR / "stammdaten")
    assert [hand["oberguenzburg", d.source_key][0][1]["laenge_km"] for d in e.loipen] == [1.5, 0.6, 2.0, 4.0, 3.0]


@pytest.mark.req("P95", ak=3)
def test_p95_eggenthal_zwei_runden_nebeneinander():
    n = nach_key(lauf("eggenthal"))
    assert {k: (d.laenge_km, d.technik, d.schwierigkeit, d.status) for k, d in n.items()} == {
        "romatsrieder-runde-eg1": (7.0, Technik.BEIDES, Schwierigkeit.LEICHT, ZU),
        "bloecktacher-haid-runde-eg2": (8.0, Technik.KLASSISCH, Schwierigkeit.MITTEL, ZU),
        "pfaffenbichl-runde-eg3": (4.0, Technik.KLASSISCH, Schwierigkeit.MITTEL, ZU),
        "roehrwang-runde-eg4": (9.0, Technik.KLASSISCH, Schwierigkeit.MITTEL, ZU),
        "holzstetter-runde-eg5": (4.0, Technik.KLASSISCH, Schwierigkeit.LEICHT, ZU)}
    assert all(d.quelle_aktualisiert_at.date() == date(2025, 1, 5) and d.source_url.startswith("https://sv-eggenthal.de/") for d in n.values())
    offen = geaendert("eggenthal", "nicht befahrbar", "befahrbar").loipen
    assert [d.status for d in offen].count(OFFEN) == 1


@pytest.mark.req("P95", ak=3)
def test_p95_nesselwang_status_je_runde():
    e = lauf("nesselwang")
    assert [(d.name, d.status) for d in e.loipen] == [("Kappeler-Runde (N1)", ZU), ("Grüntensee-Runde (N2)", ZU), ("Thaler-Runde (N3)", ZU)]
    assert geaendert("nesselwang", ">geschlossen<", ">geöffnet<").loipen[0].status == OFFEN


@pytest.mark.req("P96", ak=1)
def test_p96_wildpoldsried_datum_der_spur_ist_der_stand():
    e = lauf("wildpoldsried")
    n = nach_key(e)
    d = n["moosloipe"]
    assert (d.status, d.quelle_aktualisiert_at.date(), d.laenge_km, d.schwierigkeit) == (OFFEN, date(2026, 1, 11), 10.0, Schwierigkeit.LEICHT)
    leer = n["kempter-wald-zubringerloipe-nord"]  # leere Zellen sagen nichts; "mittel bis schwer" ist keine Stufe
    assert (leer.status, leer.quelle_aktualisiert_at, leer.schwierigkeit) == (FRAGLICH, None, Schwierigkeit.UNBEKANNT)
    assert (n["flutlicht-loipe"].technik, n["flutlicht-loipe"].nachtloipe) == (Technik.SKATING, True)
    # die Spur vom 11.01.2026 belegt am 25.12.2026 nichts mehr
    for d in e.loipen:
        wende_beleg_pflicht_an(d, datetime(2026, 12, 25, 12, tzinfo=BERLIN))
    assert {d.status for d in e.loipen} == {OFFEN, FRAGLICH} and all(d.hinweis for d in e.loipen if d.status == OFFEN)


@pytest.mark.req("P96", ak=2)
def test_p96_dietmannsried_kreuz_laenge_und_koordinaten():
    e = lauf("dietmannsried")
    d = nach_key(e)["loipe-3"]
    assert (d.name, d.status, d.laenge_km, d.schwierigkeit, d.technik) == ("Reicholzried – Heusteig", ZU, 4.5, Schwierigkeit.MITTEL, Technik.BEIDES)
    assert (d.lat, d.lon) == (47.821268, 10.257650) and all(x.lat and x.quelle_aktualisiert_at is None for x in e.loipen)


def _dietmannsried(kl: str, sk: str, zu: str):
    from parsel import Selector

    from loipen.adapters.allgaeu_gemeinden import lese_dietmannsried
    zeile = "".join(f"<td>{t}</td>" for t in ("1", "Moos", kl, sk, zu, ""))
    return lese_dietmannsried(Selector(f"<table><tr><th>nicht gespurt</th></tr><tr>{zeile}</tr></table>"), "").zeilen[0]


@pytest.mark.req("P96", ak=2)
def test_p96_dietmannsried_spur_je_technik_und_widerspruch():
    z = _dietmannsried("X", "", "")
    assert (z.klassisch, z.skating) == ("gespurt", "-")
    assert _dietmannsried("X", "", "X").zustand == "-"  # beides angekreuzt bleibt unbekannt
    assert _dietmannsried("", "", "").zustand == "-" and _dietmannsried("", "", "X").zustand == "nicht gespurt"


@pytest.mark.req("P96", ak=3)
def test_p96_oy_mittelberg_und_immenstadt_lesen_das_html_ohne_schnittstelle():
    n = nach_key(lauf("oy-mittelberg"))
    assert {k: d.status for k, d in n.items()} == {"loipe-holz": ZU, "loipe": ZU, "dorfloipe-petersthal": FRAGLICH, "alpenblickloipe-in-moosbach-s2": ZU}
    assert (n["loipe-holz"].lat, n["loipe-holz"].lon) == (47.63452, 10.38387)
    f = fetcher("immenstadt-stadt")
    q = quelle("immenstadt-stadt")
    e = ADAPTERS["eo_detail"].run(q["base_url"], q["config"], f)
    assert all(u.startswith("https://www.stadt-immenstadt.de/wintersportbericht/detail/") for u in f.abgerufen)
    n = nach_key(e)
    d = n["buehler-loipe"]  # Uhrzeiten im Datenfeld, aber der Text sagt "Kein Flutlichtbetrieb!"
    assert (d.name, d.status, d.laenge_km, d.schwierigkeit, d.nachtloipe) == ("Bühler Loipe", ZU, 2.0, Schwierigkeit.LEICHT, False)
    assert n["hinterhaselbachloipe"].schwierigkeit == Schwierigkeit.SCHWER


@pytest.mark.req("P96", ak=3)
def test_p96_offen_mit_datum_der_spur():
    e = geaendert("immenstadt-stadt", '"state": "closed"', '"state": "open"')
    assert e.loipen[0].status == OFFEN and e.loipen[0].quelle_aktualisiert_at is None
    e = geaendert("immenstadt-stadt", '"lastDateGroomed": null', '"lastDateGroomed": "2026-12-24T07:00:00.000Z"')
    assert e.loipen[0].quelle_aktualisiert_at is None or e.loipen[0].quelle_aktualisiert_at.date() == date(2026, 12, 24)


@pytest.mark.req("P97", ak=1)
@pytest.mark.req("P97", ak=2)
def test_p97_westallgaeu_vier_orte_mit_eigenem_satz():
    e = lauf("westallgaeu")
    n = nach_key(e)
    je_ort = {g: [d for d in e.loipen if d.gebiet_slug == g] for g in quelle("westallgaeu")["schliesst"]}
    assert {g: (len(l), {d.status for d in l}) for g, l in je_ort.items()} == {
        "lindenberg": (9, {ZU}), "weiler-simmerberg": (6, {ZU}), "gruenenbach": (5, {ZU}), "stiefenhofen": (3, {FRAGLICH})}
    assert je_ort["lindenberg"][0].quelle_aktualisiert_at.date() == date(2026, 2, 1)
    assert not any("wanderweg" in d.name.lower() for d in e.loipen)
    d = n["weiler-simmerberg-ellhofer-moos-loipe"]
    assert (d.name, d.laenge_km, d.technik) == ("Ellhofer-Moos-Loipe", 5.6, Technik.SKATING)


@pytest.mark.req("P97", ak=2)
@pytest.mark.parametrize("satz, erwartet", [
    ("Keine Loipen gespurt.", "nicht gespurt"), ("Alle Loipen aktuell nicht befahrbar.", "nicht gespurt"), ("Alle Loipen gespurt", "gespurt"),
    ("Alle Loipen sind aktuell geschlossen.", "nicht gespurt"), ("Die Loipen sind schön.", None)])
def test_p97_satz_ueber_alle_loipen(satz, erwartet):
    assert _seitenzustand(satz) == erwartet


@pytest.mark.req("P97", ak=2)
def test_p97_satz_mit_ausnahme_bleibt_unbekannt_und_wird_gemeldet():
    e = geaendert("westallgaeu", "Alle Loipen aktuell nicht befahrbar.", "Alle Loipen gespurt außer der Waldsee-Loipe.")
    linden = [d for d in e.loipen if d.gebiet_slug == "lindenberg"]
    assert {d.status for d in linden} == {FRAGLICH} and linden[0].unbekannte_begriffe
    offen = geaendert("westallgaeu", "Alle Loipen aktuell nicht befahrbar.", "Alle Loipen gespurt.")
    assert {d.status for d in offen.loipen if d.gebiet_slug == "lindenberg"} == {OFFEN}


@pytest.mark.req("P98", ak=1)
@pytest.mark.req("P98", ak=2)
def test_p98_stammdaten_ohne_abruf_und_ohne_zustand():
    for key, anzahl in STAMMDATEN.items():
        q = quelle(key)
        e = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], None)  # kein Abruf
        assert q["nutzung"]["erlaubnis"] == "ausstehend" and q["config"]["offen_beleg"] == "pflicht", key
        assert len(e.loipen) == anzahl and {d.status for d in e.loipen} == {FRAGLICH}, (key, len(e.loipen))
        assert all(d.gebiet_slug in _gebiete() and d.source_url.startswith("http") and "Zustand" in d.hinweis for d in e.loipen), key
        assert len({d.source_key for d in e.loipen}) == anzahl, key


@pytest.mark.req("P98", ak=3)
def test_p98_allgaeu_hat_alle_vier_regionen_und_wetterstationen():
    alle = [d for k in (*BERICHTE, *STAMMDATEN) for d in lauf(k).loipen]
    assert len(alle) == 187  # Unteregg gehoert seit P109 zu test_allgaeu_vereine.py
    neu = {d.gebiet_slug for d in alle}
    assert {_gebiete()[g]["region"] for g in neu} == {"ostallgaeu", "oberallgaeu", "unterallgaeu", "westallgaeu"}
    assert all(_gebiete()[g]["wetterstation"]["id"] for g in neu)


@pytest.mark.req("P98", ak=4)
@pytest.mark.req("P99", ak=3)
def test_p95_bis_p98_keine_loipe_verdeckt_eine_andere():
    paare = [(k, d) for k in (*BERICHTE, *STAMMDATEN) for d in lauf(k).loipen]
    eintraege = [Eintrag(i, d.name, k, quelle(k)["rang"], d.gebiet_slug, _gebiete()[d.gebiet_slug]["name"], d.lat, d.lon,
                         _gebiete()[d.gebiet_slug]["region"], d.laenge_km, d.technik.value) for i, (k, d) in enumerate(paare)]
    portal = Eintrag(9999, "Hinterhaselbachloipe", "loipenportal", 4, "immenstadt", "Immenstadt", 47.60289, 10.2, "oberallgaeu", 7.34, "")
    gleich = finde_dubletten([*eintraege, portal])
    assert not finde_dubletten([Eintrag(1, "Dorfloipe Missen", "a", 4, "missen-wilhams", "Missen-Wilhams", None, None, "oberallgaeu"),
                                Eintrag(2, "Dorfloipe Balderschwang", "b", 3, "balderschwang", "Balderschwang", 47.46, 10.09, "oberallgaeu")])
    # P99 AK 3: der Wintersportbericht meldet auch Loipen, die der eigene Betreiber ohne Zustand nennt
    namen = {i: d.name for i, (_, d) in enumerate(paare)} | {9999: "Portal"}
    assert {(namen[b], namen[a]) for a, b in gleich.items()} == {
        ("Hinterhaselbachloipe", "Portal"),
        ("Dorfloipe Missen", "Dorfloipe Missen"), ("Stixner Loipe", "Stixner-Loipe"), ("Trettenbachloipe", "Trettenbach-Loipe"),
        ("Tuffenmoosrunde", "Tuffenmoosrunde"), ("Thaler-Höhe Loipe", "Thaler-Höhe-Loipe"),
        ("Hochmoorrunde Oberjoch", "Hochmoorrunde Oberjoch"), ("Emmereiser Moos Loipe", "Emmereiser Moosloipe"),
        ("Moosloipe", "Moosloipe Burgberg"), ("Öschloipe", "Eschloipe")}
    # Rang 4 ueberall: sonst stuft P22 AK 3 die uebrigen Loipen im gemeinsamen Gebiet zurueck
    assert {quelle(k)["rang"] for k in (*BERICHTE, *STAMMDATEN)} == {quelle("loipenportal")["rang"]} == {4}


@pytest.mark.req("P97", ak=2)
@pytest.mark.parametrize("satz, zeile, erwartet", [
    ("Alle Loipen gespurt.", "klassisch und skating, nicht gespurt", ZU),  # ohne Laenge gilt trotzdem die eigene Angabe
    ("Alle Loipen gespurt.", "klassisch und skating, 3,0 km</p><p>Der Parkplatz am Waldsee ist gesperrt.", OFFEN),
    ("Keine Loipen gespurt.", "klassisch und skating, 3,0 km</p><p>Der Kiosk ist geöffnet.", ZU),
    ("Alle Loipen gespurt.", "klassisch und skating, 3,0 km</p><p>Die Loipe ist gesperrt.", ZU),
    ("Keine Loipen gespurt.", "klassisch und skating, 3,0 km, gespurt", OFFEN),
    ("Alle Loipen gespurt.", "klassisch, 3 km</p><p>Wegen Holzarbeiten gesperrt.", FRAGLICH),
    ("Alle Loipen gespurt.", "klassisch, 3 km</p><p>Zurzeit nicht befahrbar.", FRAGLICH),
    ("Alle Loipen gespurt.", "3 km, klassisch, gesperrt", ZU),
    ("Alle Loipen gespurt.</p><p>Ausnahme: See-Loipe gesperrt.", "klassisch, 3 km", FRAGLICH),
    ("<strong>Die See-Loipe ist gesperrt.</strong></p><p>Alle Loipen gespurt.", "klassisch, 3 km", FRAGLICH),
    ("", "klassisch und skating, klassisch gespurt", FRAGLICH),
    ("", "klassisch und skating, 3,0 km, skating nicht gespurt", FRAGLICH),
    ("", "klassisch gespurt, skating nicht gespurt", FRAGLICH),
    ("Keine Loipen gespurt.", "klassisch und skating, 3,0 km</p><p><strong>Achtung: Die Wald-Loipe ist frisch gespurt!</strong>", FRAGLICH)])
def test_p97_eigene_angabe_geht_vor_und_nebensaetze_zaehlen_nicht(satz, zeile, erwartet):
    kopf = f"<h1>Loipen in Lindenberg</h1><p>{satz}</p><p>Stand: 24.12.26</p>"
    e = lauf("westallgaeu", {pfad("westallgaeu"): f"{kopf}<p><strong>See-Loipe (Karte):</strong></p><p>{zeile}</p>"})
    d = [d for d in e.loipen if d.gebiet_slug == "lindenberg"]
    assert [(x.name, x.status) for x in d] == [("See-Loipe", erwartet)]
    assert d[0].quelle_aktualisiert_at.date() == date(2026, 12, 24)  # zweistelliges Jahr


@pytest.mark.req("P96", ak=1)
def test_p96_wildpoldsried_alte_spur_leiht_sich_keinen_stand():
    zeile = "<tr><td>Moosloipe</td><td>10,0</td><td></td><td>leicht</td><td>05.12.2026</td><td>24.12.26</td></tr>"
    d = lauf("wildpoldsried", {pfad("wildpoldsried"): f"<table><tr><th>gespurt am</th></tr>{zeile}</table>"}).loipen[0]
    assert (d.status_klassisch, d.status_skating, d.quelle_aktualisiert_at.date()) == (FRAGLICH, OFFEN, date(2026, 12, 24))
    assert d.stand_ist_spurung  # ein neuer Tag meldet "frisch gespurt"


@pytest.mark.req("P95", ak=2)
def test_p95_stand_ohne_uhrzeit_und_mit_kurzem_jahr():
    e = geaendert("oberguenzburg", "19.01.2026", "19.01.26 ohne Uhrzeit")
    assert e.loipen[0].quelle_aktualisiert_at.date() == date(2026, 1, 19) and e.warnungen == []
    assert geaendert("kaufbeuren", "21.02.2026", "21.02.26").loipen[0].quelle_aktualisiert_at == datetime(2026, 2, 21, 16, 0, tzinfo=BERLIN)


@pytest.mark.req("P95", ak=3)
def test_p95_eggenthal_leere_zelle_verschiebt_die_nachbarrunde_nicht():
    n = nach_key(geaendert("eggenthal", "nicht befahrbar", ""))
    assert n["romatsrieder-runde-eg1"].status == FRAGLICH and n["bloecktacher-haid-runde-eg2"].status == ZU


@pytest.mark.req("P96", ak=2)
def test_p96_dietmannsried_strich_ist_kein_kreuz():
    assert _dietmannsried("-", "–", "X").zustand == "nicht gespurt"
    z = _dietmannsried("x", "-", "")
    assert (z.klassisch, z.skating) == ("gespurt", "-")
    assert _dietmannsried("ab Freitag", "", "").zustand == "ab Freitag"


@pytest.mark.req("P98", ak=4)
def test_p98_name_nur_aus_ortsnamen_bleibt_eine_dublette():
    a = Eintrag(1, "Leutasch - Seefeld", "a", 1, "leutasch", "Leutasch", None, None, "seefeld")
    b = Eintrag(2, "Leutasch - Seefeld", "b", 4, "seefeld", "Seefeld", None, None, "seefeld")
    assert finde_dubletten([a, b]) == {2: 1}


@pytest.mark.req("P99", ak=1)
def test_p99_wintersportbericht_meldet_sieben_orte_ohne_schnittstelle():
    key = "wintersportbericht-oberallgaeu"
    f, q = fetcher(key), quelle(key)
    e = ADAPTERS["eo_detail"].run(q["base_url"], q["config"], f)
    assert all(u.startswith("https://www.oy-mittelberg.de/natur-vitalitaet/winter/schneehoehen-wintersportbericht/detail/") for u in f.abgerufen)
    je_ort = {}
    for d in e.loipen:
        je_ort[d.gebiet_slug] = je_ort.get(d.gebiet_slug, 0) + 1
    assert je_ort == {"missen-wilhams": 5, "bad-hindelang": 6, "rettenberg": 5, "burgberg": 4, "oberstaufen": 7,
                      "blaichach": 3, "sonthofen": 6}
    n = nach_key(e)
    assert {d.status for d in e.loipen} == {ZU}
    # die Beschreibung enthaelt Anfuehrungszeichen, die das JSON beim Lesen zerbrechen koennten
    d = n["blaichach-loipe-gunzesried"]
    assert (d.name, d.laenge_km) == ("Loipe Gunzesried", 3.7)
    assert "&quot;" in fetcher(key).get(q["base_url"] + "/" + pfad(key, 20))
    assert n["rettenberg-emmereiser-moos-loipe"].name == "Emmereiser Moos Loipe" and n["burgberg-moosloipe"].name == "Moosloipe"


@pytest.mark.req("P99", ak=2)
def test_p99_stand_ist_die_letzte_aenderung_oder_die_neuere_spur():
    key = "wintersportbericht-oberallgaeu"
    n = nach_key(lauf(key))
    jetzt = datetime(2026, 12, 25, 12, tzinfo=UTC)
    d = n["missen-wilhams-dorfloipe"]
    assert d.quelle_aktualisiert_at.date() == date(2026, 12, 24) and not d.stand_ist_spurung
    # Oberstaufen hat seit dem Fruehjahr nichts geaendert: das ist keine Meldung ueber heute (D19 AK 14)
    assert geschlossen_vom_vorwinter("geschlossen", n["oberstaufen-wm-loipe"].quelle_aktualisiert_at, jetzt, 0)
    assert not geschlossen_vom_vorwinter("geschlossen", d.quelle_aktualisiert_at, jetzt, 0)
    alt = '"lastDateGroomed": "2026-02-19T23:00:00.000Z"'
    assert not geaendert(key, alt, '"lastDateGroomed": "2026-12-20T07:00:00.000Z"').loipen[0].stand_ist_spurung
    neu = geaendert(key, alt, '"lastDateGroomed": "2026-12-25T07:00:00.000Z"').loipen[0]
    assert neu.stand_ist_spurung and neu.quelle_aktualisiert_at.date() == date(2026, 12, 25)
    # "offen" zaehlt nur mit frischer Spur; dass der Ort den Eintrag am 24.12. geaendert hat, reicht nicht
    offen = geaendert(key, '"state": "closed"', '"state": "open"').loipen[0]
    assert offen.status == OFFEN
    wende_beleg_pflicht_an(offen, jetzt)
    assert offen.status == OFFEN and offen.hinweis


@pytest.mark.req("P99", ak=3)
def test_p99_von_hand_zugeordnete_paare_stehen_so_in_den_quellen():
    key = "wintersportbericht-oberallgaeu"
    regeln = [r for r in lade_gleiche(CONFIG_DIR)["gleich"] if key in r]
    namen = {(d.gebiet_slug, d.name) for d in lauf(key).loipen}
    assert len(regeln) == 3 and all((r["gebiet"], r[key]) in namen for r in regeln)
    for r in regeln:
        andere = next(k for k in r if k not in ("gebiet", "beleg", key))
        assert andere == "loipenportal" or r[andere] in {d.name for d in lauf(andere).loipen}


@pytest.mark.req("P99", ak=5)
def test_p99_ein_eintrag_fuer_zwei_loipen():
    n = nach_key(lauf("wintersportbericht-oberallgaeu"))
    for name in ("Große Loipe Hinang", "Kleine Loipe Hinang", "Große Loipe Winkel", "Kleine Loipe Winkel"):
        d = next(d for d in n.values() if d.name == name)
        assert (d.gebiet_slug, d.status, d.laenge_km) == ("sonthofen", ZU, None)  # 1,6 und 3,4 km gelten fuer beide zusammen
        assert d.quelle_aktualisiert_at.date() == date(2026, 3, 23)
    assert not any("und große" in d.name for d in n.values())


@pytest.mark.req("P99", ak=5)
def test_p99_umbenannter_eintrag_zum_aufteilen_gibt_warnung():
    lies = GemeindeseitenAdapter(lambda s, url: Bericht([Zeile("Loipen Hinang", "geschlossen")]))
    config = {"seiten": ["/a"], "default_gebiet": "sonthofen", "aufteilen": {"Kleine und große Loipe Hinang": ["Große Loipe Hinang", "Kleine Loipe Hinang"]}}
    assert any("Kleine und große Loipe Hinang" in w for w in lies.run("https://x.invalid", config, SimpleNamespace(get=lambda url: "<html></html>")).warnungen)


@pytest.mark.req("P99", ak=3)
def test_p99_kurze_nachtrunde_ist_nicht_die_grosse_loipe():
    def paar(name: str, km: float | None) -> dict:
        return finde_dubletten([Eintrag(1, "Emmereiser Moos Loipe", "a", 4, "rettenberg", "Rettenberg", 47.5903, 10.3243, "oberallgaeu", 9.0),
                                Eintrag(2, name, "b", 4, "rettenberg", "Rettenberg", 47.5905, 10.3246, "oberallgaeu", km)])
    # "Nachtloipe" heisst in vielen Orten eine
    assert not finde_dubletten([Eintrag(1, "Nachtloipe Bad Hindelang", "a", 4, "bad-hindelang", "Bad Hindelang", None, None, "oberallgaeu", 1.0),
                                Eintrag(2, "Nachtloipe", "b", 4, "burgberg", "Burgberg", 47.538, 10.279, "oberallgaeu", 1.5)])
    assert paar("Nachtloipe Emmereiser Moos", 2.0) == {}
    assert paar("Nachtloipe Emmereiser Moos", 8.0) == paar("Nachtloipe Emmereiser Moos", None) == paar("Emmereiser Moosloipe", 2.0) == {2: 1}
