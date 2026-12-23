"""P64 Wintersport-Arena Sauerland, P65 LLG Hohtann-Belchen und D19 AK 13 (zweite Quelle liefert den fehlenden Zustand).

Fixture-Regressionstests (CLAUDE.md Regel 10) mit Schnappschuessen vom 23.12.2026:
tests/fixtures/wintersport-arena-sauerland/2026-12-23/loipengebiete.html (16 Gebiete, 117 Loipen, alle geschlossen, 0 km gespurt) und
tests/fixtures/hohtann-belchen/2026-12-23/startseite.html (6 Loipen, zuletzt gespurt im Winter 2025/26, Bericht vom 21.12.2026).
Offene Loipen sind im Schnappschuss nicht vorgekommen, diese Faelle sind nachgestellt. Mock: keiner.
"""

from collections import Counter
from datetime import datetime, timedelta

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.hohtann import BERLIN, HohtannAdapter
from loipen.dubletten import Eintrag, finde_dubletten, gleich
from loipen.ereignisse import Ereignis
from loipen.generator.daten import baue
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status
from loipen.worker.__main__ import ohne_verborgene_quellen
from tests.helpers import FIXTURES, SEITEN_QUELLEN, FixtureFetcher
from tests.test_plausibel import JETZT, Welt, loipen_nach_name

ARENA, HOHTANN, PORTAL = "wintersport-arena-sauerland", "hohtann-belchen", "loipenportal-mittelgebirge"
ARENA_PFAD = "nordisch/loipengebiete-und-schneehoehen"
ABRUF = datetime(2026, 12, 23, 10, 0, tzinfo=BERLIN)


def quelle(key: str) -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == key)


def lauf(key: str, ersetze: dict | None = None, adapter=None):
    q = quelle(key)
    fetcher = FixtureFetcher(key, q["base_url"], seiten=SEITEN_QUELLEN[key], ersetze=ersetze)
    return (adapter or ADAPTERS[q["adapter"]]).run(q["base_url"], q["config"], fetcher)


def html(key: str, datei: str) -> str:
    return (FIXTURES / key / "2026-12-23" / datei).read_text(encoding="utf-8")


# ---------- P64 Wintersport-Arena Sauerland ----------

@pytest.mark.req("P64", ak=1)
def test_p64_alle_loipen_mit_zustand_laenge_und_gebiet():
    e = lauf(ARENA)
    assert e.vollstaendig and e.warnungen == []
    assert len(e.loipen) == 117 == len({d.source_key for d in e.loipen})
    assert {d.status for d in e.loipen} == {Status.GESCHLOSSEN}
    assert all(d.gespurt_gesamt_km == 0 and d.laenge_km and d.quelle_aktualisiert_at is None for d in e.loipen)
    assert Counter(d.gebiet_slug for d in e.loipen)["sl-giller"] == 3
    gebiete = {g["slug"]: g["region"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert {gebiete[d.gebiet_slug] for d in e.loipen} == {"sauerland"}
    b3 = next(d for d in e.loipen if d.source_key == "bremberg-loipe-3-rot")
    assert (b3.name, b3.laenge_km) == ("Brembergloipe 3", 4.8)
    assert b3.source_url == "https://www.wintersport-arena.de/nordisch/tour-detailseite/bremberg-loipe-3-rot"


@pytest.mark.req("P64", ak=1)
@pytest.mark.parametrize("klasse, wort, erwartet", [("open", "Geöffnet", Status.OFFEN), ("", "Teilweise geöffnet", Status.EINGESCHRAENKT),
                                                    ("wartung", "In Wartung", Status.UNBEKANNT)])
def test_p64_andere_zustaende(klasse, wort, erwartet):
    seite = html(ARENA, "loipengebiete.html")
    i = seite.index("loipe-status closed")
    j = seite.index("Geschlossen", i)
    neu = seite[:i] + f"loipe-status {klasse}" + seite[i + len("loipe-status closed"):j] + wort + seite[j + len("Geschlossen"):]
    d = lauf(ARENA, {ARENA_PFAD: neu}).loipen[0]
    assert d.status == erwartet and bool(d.unbekannte_begriffe) == (erwartet == Status.UNBEKANNT)


@pytest.mark.req("P64", ak=2)
def test_p64_trifft_die_loipen_des_loipenportals():
    """106 Loipen stehen auch im Loipenportal und erscheinen nur einmal, 11 nur hier. Jede trifft die mit ihrem Namen."""
    eintraege = []
    gebiet = {g["slug"]: g["name"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    for rang, key in ((4, PORTAL), (5, ARENA)):
        for d in lauf(key).loipen:
            if d.gebiet_slug.startswith("sl-"):
                eintraege.append(Eintrag(len(eintraege), d.name, key, rang, d.gebiet_slug, gebiet[d.gebiet_slug],
                                         d.lat, d.lon, "sauerland", d.laenge_km))
    nach = {e.id: e for e in eintraege}
    paare = [(nach[v], nach[f]) for v, f in finde_dubletten(eintraege).items() if nach[v].quelle != nach[f].quelle]
    assert len(paare) == 106 == len({f.id for _, f in paare})
    assert [(v.name, f.name) for v, f in paare if v.name != f.name] == []
    # Zwei gleich genannte Ziegenhellenloipen (7,0 und 8,7 km): die Laenge entscheidet
    assert [v.name for v, f in paare if abs(v.laenge_km - f.laenge_km) > 0.2] == []


@pytest.mark.req("P64", ak=2)
def test_p64_zubringer_ist_nicht_die_loipe():
    a = Eintrag(1, "Zubringer Alter Hagen", "x", 4, "g", "Willingen", None, None)
    b = Eintrag(2, "Willingen Loipe Alter Hagen (5)", "y", 5, "g", "Willingen", None, None)
    assert not gleich(a, b)
    c = Eintrag(3, "Verbindungsloipe Lennetal - Knochen", "x", 4, "g", "", None, None)
    d = Eintrag(4, "Lennetal Knochen Loipe", "y", 5, "g", "", None, None)
    assert not gleich(c, d)


@pytest.mark.req("P64", ak=3)
def test_p64_leere_seite_ist_warnung_und_quelle_nur_test():
    e = lauf(ARENA, {ARENA_PFAD: "<html></html>"})
    assert e.loipen == [] and not e.vollstaendig and len(e.warnungen) == 1
    unbekanntes = html(ARENA, "loipengebiete.html").replace("Altastenberg", "Neuland", 1)
    assert lauf(ARENA, {ARENA_PFAD: unbekanntes}).warnungen == ["Loipengebiet ohne Zuordnung: Neuland"]
    q = quelle(ARENA)
    assert q["nutzung"]["erlaubnis"] == "nur_test" and q["config"]["offen_beleg"] == "pflicht"
    assert "P64" in (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")


# ---------- P65 Hohtann-Belchen ----------

def hohtann(gespurt: str | None = None, bericht: str | None = None, jetzt: datetime = ABRUF):
    seite = html(HOHTANN, "startseite.html")
    if gespurt:
        seite = seite.replace("04.04.2026 05:00", gespurt, 1)
    if bericht:
        assert "21.12.2026 12:28" in seite
        seite = seite.replace("21.12.2026 12:28", bericht)
    return lauf(HOHTANN, {"": seite}, HohtannAdapter(uhr=lambda: jetzt.timestamp()))


@pytest.mark.req("P65", ak=1)
def test_p65_diesen_winter_noch_nicht_gespurt_ist_geschlossen():
    e = hohtann()
    assert e.vollstaendig and {d.name: d.laenge_km for d in e.loipen} == {
        "Kostloipe": 7.5, "Försterspur": 5.6, "Drescherspur": 1.4, "Fernski-Wanderweg": 6.6, "Tonispur": 4.5, "Panoramaspur": 11.8}
    assert {d.status for d in e.loipen} == {Status.GESCHLOSSEN}
    assert {d.quelle_aktualisiert_at for d in e.loipen} == {datetime(2026, 12, 21, 12, 28, tzinfo=BERLIN)}


@pytest.mark.req("P65", ak=1)
@pytest.mark.parametrize("gespurt, bericht, erwartet", [
    ("22.12.2026 07:00", None, Status.OFFEN),
    ("22.12.2026", None, Status.UNBEKANNT),  # Datum ohne Uhrzeit ist nicht lesbar
    ("05.12.2026 07:00", None, Status.UNBEKANNT),  # diesen Winter schon gespurt, aber nicht frisch: die Seite sagt es nicht
    (None, "04.04.2026 08:00", Status.UNBEKANNT)])  # Bericht aus dem letzten Winter
def test_p65_spurdatum_entscheidet(gespurt, bericht, erwartet):
    d = hohtann(gespurt, bericht).loipen[0]
    assert d.status == erwartet
    if erwartet == Status.OFFEN:
        assert d.quelle_aktualisiert_at == datetime(2026, 12, 22, 7, 0, tzinfo=BERLIN)


@pytest.mark.req("P65", ak=2)
def test_p65_leere_seite_und_nur_test():
    e = lauf(HOHTANN, {"": "<html></html>"})
    assert e.loipen == [] and not e.vollstaendig and len(e.warnungen) == 1
    assert quelle(HOHTANN)["nutzung"]["erlaubnis"] == "nur_test"
    assert "P65" in (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")


# ---------- D19 AK 13: zweite Quelle liefert den Zustand ----------

def zwei(session, portal: str, arena: str, schnee: float = 30.0, km: float | None = None, stand=None):
    w = Welt(session)
    g = w.gebiet("gebiet", schnee_cm=schnee)
    w.loipe(g, "Sonnenloipe", "portal", 4, status=portal)
    l = w.loipe(g, "Sonnenloipe", "arena", 5, status=arena, km=km, stand=stand)
    return w, g, l


def zeige(session, name="Sonnenloipe"):
    return loipen_nach_name(baue(session, JETZT, CONFIG_DIR))[name]


@pytest.mark.req("D19", ak=13)
@pytest.mark.parametrize("arena", ["offen", "geschlossen"])
def test_d19_zweite_quelle_fuellt_fehlenden_zustand(session, arena):
    zwei(session, "unbekannt", arena, km=3.6 if arena == "offen" else 0)
    l = zeige(session)
    assert l["status"] == arena and l["zustand_von"] == "Quelle arena" and l["quelle"]["name"] == "Quelle portal"
    assert l["gespurt_km"] == (3.6 if arena == "offen" else 0) and not l.get("ohne_meldung")


@pytest.mark.req("D19", ak=13)
def test_d19_eigener_zustand_der_fuehrenden_quelle_geht_vor(session):
    zwei(session, "offen", "geschlossen", km=0)
    l = zeige(session)
    assert l["status"] == "offen" and l["zustand_von"] is None


@pytest.mark.req("D19", ak=13)
def test_d19_veraltete_zweite_quelle_springt_nicht_ein(session):
    zwei(session, "unbekannt", "offen", km=3.6, stand=JETZT - timedelta(days=9))
    l = zeige(session)
    assert l["status"] == "unbekannt" and l["zustand_von"] is None


@pytest.mark.req("D19", ak=13)
def test_d19_einspringende_quelle_bestaetigt_sich_nicht_selbst(session):
    """Offen ohne Beleg bei 0 cm bleibt fraglich, auch wenn die Meldung aus der zweiten Quelle kommt."""
    _, _, arena = zwei(session, "unbekannt", "offen", schnee=0.0)
    daten = baue(session, JETZT, CONFIG_DIR)
    l = loipen_nach_name(daten)["Sonnenloipe"]
    assert daten["unplausibel"] == sorted([l["id"], arena.id])  # beide Ereignisse werden nicht gemeldet (AK 5)
    assert l["status"] == "unbekannt" and l["unplausibel"] and l["status_laut_quelle"] == "offen"


@pytest.mark.req("D19", ak=13)
def test_d19_vorrang_der_hauptseite_gilt_nicht_fuer_die_einspringende_quelle(session):
    w = Welt(session)
    g = w.gebiet("gebiet", schnee_cm=0.0)
    w.loipe(g, "Sonnenloipe", "portal", 4, status="unbekannt", hauptseite=["gebiet"])
    w.loipe(g, "Sonnenloipe", "arena", 5, status="offen")
    assert zeige(session)["unplausibel"]


@pytest.mark.req("B27", ak=4)
@pytest.mark.parametrize("erlaubnis, bleibt", [("nur_test", False), ("abgelehnt", False), ("liegt_vor", True)])
def test_b27_nur_test_quelle_loest_keine_meldung_aus(session, erlaubnis, bleibt):
    w, _, arena = zwei(session, "unbekannt", "offen", km=3.6)
    w.quellen["arena"].config = {**w.quellen["arena"].config, "erlaubnis": erlaubnis}
    e = Ereignis("oeffnet", "Sonnenloipe", "gebiet", "Gebiet", "test-region", "offen", loipe_id=arena.id)
    assert bool(ohne_verborgene_quellen(session, [e])) == bleibt


@pytest.mark.req("P64", ak=4)
@pytest.mark.parametrize("eigener, erwartet", [(True, "offen"), (False, "unbekannt")])
def test_p64_loipe_nur_beim_verbund_bleibt_offen(session, eigener, erwartet):
    w, g, _ = zwei(session, "geschlossen", "geschlossen", km=0)
    w.loipe(g, "Paradies", "arena", 5, status="offen", km=8.4, lat=47.2)
    w.quellen["arena"].config = {**w.quellen["arena"].config, "eigener_bericht": eigener}
    assert zeige(session, "Paradies")["status"] == erwartet
