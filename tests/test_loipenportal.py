"""Loipenportal (P48): Schliersee und Allgaeu-Orte ohne eigene Quelle.

Schnappschuesse vom 02.12.2026 (Workflow Schnappschuss): Schliersee, Immenstadt, Sonthofen, Blaichach und
Oberstaufen stehen auf "Status unbekannt", Tegernsee, Bayrischzell, Fischbachau und Oberstdorf auf
"geschlossen" bzw. (eine Loipe) "geoeffnet". Mock: keine. Ein offener Status mit Schneehoehe ist in den
Seiten nicht vorhanden und wird nur mit einer abgeleiteten Seite getestet (ersetze).
"""

import pytest

from parsel import Selector

from loipen.adapters.loipenportal import LoipenportalAdapter, _schwierigkeit
from loipen.adapters.normalisierung import nennt_beleuchtung
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, FixtureFetcher, SEITEN_QUELLEN


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == "loipenportal")


def lauf(ersetze=None):
    q = quelle()
    return LoipenportalAdapter().run(q["base_url"], q["config"],
                                     FixtureFetcher("loipenportal", q["base_url"], seiten=SEITEN_QUELLEN["loipenportal"],
                                                    ersetze=ersetze))


@pytest.mark.req("P48", ak=1)
def test_p48_nur_luecken_orte_und_alle_zugeordnet():
    e = lauf()
    assert e.vollstaendig and not e.warnungen
    nach = {}
    for d in e.loipen:
        nach.setdefault(d.gebiet_slug, []).append(d)
    assert set(nach) == {"schliersee", "immenstadt", "sonthofen", "blaichach", "oberstaufen",
                         "hochschwarzwald", "ferienland-schwarzwald", "suedschwarzwald",
                         "waldkirch-kandel", "zeller-bergland-froehnd"}  # Schwarzwald: 12.12.2026, Kandel/Froehnd 25.12.2026
    assert (len(nach["schliersee"]), len(nach["immenstadt"]), len(nach["sonthofen"]),
            len(nach["blaichach"]), len(nach["oberstaufen"])) == (6, 18, 17, 4, 13)
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert set(nach) <= gebiete


@pytest.mark.req("P48", ak=2)
def test_p48_status_unbekannt_bleibt_unbekannt_und_nie_offen():
    e = lauf(ersetze={"schwarzwald": "<html></html>"})  # Schwarzwald hat eigenen Test (ak 6)
    assert {d.status for d in e.loipen} == {Status.UNBEKANNT}
    assert all(d.quelle_aktualisiert_at is None for d in e.loipen)
    assert not any(d.unbekannte_begriffe for d in e.loipen)


@pytest.mark.req("P48", ak=3)
def test_p48_geschlossen_mit_stand_schneehoehe_und_spurlaenge():
    """Echte Bloecke (Fischbachau, Tegernsee) mit abweichender gebiet_map: Stand, Schneehoehe, Laenge, Technik."""
    q = quelle()
    config = {**q["config"], "gebiet_map": {"Fischbachau": "fischbachau", "Tegernsee / Rottach-Egern": "rottach-egern"}}
    e = LoipenportalAdapter().run(q["base_url"], config, FixtureFetcher(
        "loipenportal", q["base_url"], seiten=SEITEN_QUELLEN["loipenportal"]))
    assert {d.status for d in e.loipen} == {Status.GESCHLOSSEN}
    mit_schnee = [d for d in e.loipen if d.schneehoehe_cm is not None]
    assert mit_schnee and all(d.gebiet_slug == "fischbachau" and 0 < d.schneehoehe_cm < 30 for d in mit_schnee)
    assert all(d.quelle_aktualisiert_at is not None for d in e.loipen)
    ellmau = next(d for d in e.loipen if d.name == "Ellmaurunde")
    assert ellmau.laenge_km == 5.1 and ellmau.technik == Technik.BEIDES
    # Stand wechselt mit jedem neuen Schnappschuss (07.12. -> 08.12., Lauf vom 09.12.): nur der Zeitraum zaehlt
    assert "2026-12-07" <= ellmau.quelle_aktualisiert_at.date().isoformat() <= "2026-12-31"


@pytest.mark.req("P48", ak=3)
def test_p48_offener_status_aus_abgeleiteter_seite():
    q = quelle()
    html = FixtureFetcher("loipenportal", q["base_url"], seiten=SEITEN_QUELLEN["loipenportal"]).get(
        q["base_url"] + "/tegernsee-schliersee")
    ort = html.index("Schliersee</h5>")
    block = html.rfind('data-status="0"', 0, ort)
    abgeleitet = html[:block] + html[block:].replace('data-status="0"', 'data-status="1"', 1)
    e = lauf(ersetze={"tegernsee-schliersee": abgeleitet})
    offen = [d for d in e.loipen if d.status == Status.OFFEN]
    assert len(offen) == 1 and offen[0].gebiet_slug == "schliersee"


@pytest.mark.req("P48", ak=4)
def test_p48_quelle_nur_test_und_niedrigster_rang():
    q = quelle()
    assert q["nutzung"]["erlaubnis"] in ("nur_test", "ausstehend", "liegt_vor") and q["rang"] == 4
    assert q["nutzung"]["robots"] == "erlaubt"


@pytest.mark.req("P48", ak=5)
def test_p48_seitenaufbau_geaendert_gibt_warnung():
    e = lauf(ersetze={"tegernsee-schliersee": "<html></html>", "allgaeu": "<html></html>",
                       "schwarzwald": "<html></html>"})
    assert not e.loipen and len(e.warnungen) == 3


@pytest.mark.req("P48", ak=6)
def test_p48_suedschwarzwald_ohne_erfundenen_zustand():
    """Seite /schwarzwald (Schnappschuss 12.12.2026, 194 Loipen, 184 davon in drei Gebieten zugeordnet).

    Mock: keine. Nur 'geschlossen' mit Stand und 'unbekannt'; kein Block meldet 'offen', also darf auch keine Loipe
    offen werden (Schutzregel gegen den Muensingen-Fehler: offen nur mit belegtem, aktuellem Stand).
    """
    e = lauf()
    sw = [d for d in e.loipen if d.gebiet_slug in ("hochschwarzwald", "ferienland-schwarzwald", "suedschwarzwald")]
    assert (len(sw), len({d.source_key for d in sw})) == (184, 184)
    assert {d.status for d in sw} == {Status.UNBEKANNT, Status.GESCHLOSSEN}
    assert all(d.quelle_aktualisiert_at is not None for d in sw if d.status == Status.GESCHLOSSEN)
    assert all(d.quelle_aktualisiert_at is None for d in sw if d.status == Status.UNBEKANNT)
    assert not any(d.unbekannte_begriffe for d in sw)
    notschrei = next(d for d in sw if d.name == "1,7 km Trainingsstrecke")
    assert notschrei.gebiet_slug == "hochschwarzwald" and notschrei.laenge_km == 1.73
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert {"ferienland-schwarzwald", "suedschwarzwald"} <= gebiete


@pytest.mark.req("P48", ak=7)
def test_p48_kandel_und_froehnd_haben_eigene_gebiete():
    """Schnappschuss 12.12.2026: Waldkirch-Kandel (2 Loipen) und Zeller Bergland-Froehnd (2) kamen vorher nicht vor."""
    e = lauf()
    neu = {d.name: d.gebiet_slug for d in e.loipen if d.gebiet_slug in ("waldkirch-kandel", "zeller-bergland-froehnd")}
    assert len(neu) == 4
    assert set(neu.values()) == {"waldkirch-kandel", "zeller-bergland-froehnd"}
    assert not any(d.status == Status.OFFEN for d in e.loipen if d.gebiet_slug in neu.values())
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert {"waldkirch-kandel", "zeller-bergland-froehnd"} <= gebiete


def _km(verlauf) -> float:
    import math
    return sum(math.hypot((a[0] - b[0]) * 111.2, (a[1] - b[1]) * 111.2 * math.cos(math.radians(a[0])))
               for a, b in zip(verlauf, verlauf[1:]))


@pytest.mark.req("P48", ak=7)
def test_p48_strecken_aus_dem_streckenskript():
    """Fixture-Schnappschuss der Skripte vom 15.12.2026 (echt, kein Mock). Jede Loipe der Seiten hat eine Strecke,
    und ihre Laenge liegt bei der Mehrheit nahe an der Laenge, die die Quelle selbst nennt."""
    e = lauf()
    assert e.vollstaendig and not e.warnungen
    assert all(d.verlauf and len(d.verlauf) >= 2 for d in e.loipen)
    mit_laenge = [d for d in e.loipen if d.laenge_km and d.laenge_km >= 1]
    passend = [d for d in mit_laenge if 0.6 <= _km(d.verlauf) / d.laenge_km <= 1.6]
    assert len(passend) >= 0.85 * len(mit_laenge)
    assert all(47.0 < la < 49.0 and 7.0 < lo < 12.5 for d in e.loipen for la, lo in d.verlauf)


@pytest.mark.req("P48", ak=7)
def test_p48_fehlendes_streckenskript_gibt_warnung_loipen_bleiben():
    html = (FIXTURES / "loipenportal" / "2026-12-12" / "schwarzwald.html").read_text(encoding="utf-8")
    e = lauf(ersetze={"schwarzwald": html.replace("loipen_data.js", "anders.js")})
    sw = [d for d in e.loipen if d.gebiet_slug == "hochschwarzwald"]
    assert sw and all(d.verlauf is None for d in sw)
    assert any("Streckenskript" in w for w in e.warnungen)


@pytest.mark.req("P48", ak=8)
def test_p48_schwierigkeit_aus_dem_technik_symbol_und_licht_aus_dem_infotext():
    """Echte Schnappschuesse, kein Mock. Verbindungen und Fernloipen haben im Portal keine Schwierigkeit."""
    e = lauf()
    zahl = {s: sum(1 for d in e.loipen if d.schwierigkeit == s) for s in Schwierigkeit}
    assert zahl == {Schwierigkeit.LEICHT: 69, Schwierigkeit.MITTEL: 74, Schwierigkeit.SCHWER: 66, Schwierigkeit.UNBEKANNT: 37}
    kalzhofen = next(d for d in e.loipen if d.name == "Kalzhofer-Loipe")
    assert kalzhofen.nachtloipe is True  # "Während der Abendstunden täglich beleuchtet"
    assert all(d.nachtloipe is not False for d in e.loipen)  # Schweigen ist kein "nein"


@pytest.mark.req("P48", ak=8)
def test_p48_widerspruch_und_fremdes_wort_bleiben_unbekannt():
    def block(*klassen):
        return Selector("<div class='track'>" + "".join(f"<div class='icon_technik {k}'></div>" for k in klassen) + "</div>")
    assert _schwierigkeit(block("mittel_klassisch", "mittel_skating")) == (Schwierigkeit.MITTEL, None)
    assert _schwierigkeit(block("mittel_klassisch", "schwierig_skating")) == (Schwierigkeit.UNBEKANNT, None)
    assert _schwierigkeit(block("verbindung_klassisch")) == (Schwierigkeit.UNBEKANNT, None)
    assert _schwierigkeit(block("extrem_klassisch")) == (Schwierigkeit.UNBEKANNT, "extrem")


@pytest.mark.parametrize("text,licht", [
    ("Die Loipe ist von 17 Uhr bis 21 Uhr beleuchtet.", True),
    ("Mit Flutlicht von 18:00-21:00 Uhr", True),
    ("Flutlicht Dienstag und Donnerstag 18-20 Uhr.", True),
    ("Die beleuchtete Rodelbahn finden Sie in der Nähe.", False),
    ("Im leicht hügeligen Bereich der Flutlicht-Loipe zurück.", False),
    ("Die Loipe ist nicht beleuchtet.", False),
    ("Die Rodelbahn ist beleuchtet. Die Loipe beginnt daneben.", False),
    (None, False),
])
@pytest.mark.req("P48", ak=8)
def test_p48_beleuchtung_nur_bei_klarer_aussage(text, licht):
    assert nennt_beleuchtung(text) is licht
