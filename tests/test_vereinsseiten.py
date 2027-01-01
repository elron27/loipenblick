"""P107, P108, P110: Vereins- und Gemeindeseiten ausserhalb des Allgaeus mit Loipenbericht.

Fixture-Regressionstest (CLAUDE.md Regel 10) mit Ausschnitten der Seiten vom 31.12.2026 unter tests/fixtures/<quelle>/2026-12-31. An diesem
Tag waren nur Urnerboden, Thalkirch (Safiental) und Gruenbach (Stand 17.12.) offen; fuer andere Zustaende ersetzt der Test ein Wort im
Schnappschuss.
"""

from copy import deepcopy
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters import vereinsseiten as verein
from loipen.adapters.gemeindeseiten import deute_zustand
from loipen.dubletten import Eintrag, finde_dubletten
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, FixtureFetcher

BERLIN = ZoneInfo("Europe/Berlin")
OFFEN, ENG, ZU, FRAGLICH = Status.OFFEN, Status.EINGESCHRAENKT, Status.GESCHLOSSEN, Status.UNBEKANNT
SCHWEIZ = {"gibswil": 5, "heiden": 4, "urnerboden": 1, "vaettis": 2, "menzingen": 1, "alpthal": 1, "sigriswil-ski": 2, "rossberg": 1, "safiental": 1,
           "saentisloipe": 1, "speicher": 1, "schauenberg": 3, "rickenbach-lu": 3, "roemerswil": 1, "wiliberg": 1, "wasen": 1,
           "vorderpraettigau": 1, "schwedentritt": 5}
OESTERREICH = {"gutenbrunn": 10, "falkert": 2, "zoebern": 4}
DEUTSCHLAND = {"baierbrunn": 1, "hohenfurch-skiclub": 2, "peiting-markt": 5, "osterzgebirge": 22, "gruenbach-vogtland": 1}
BERICHTE = SCHWEIZ | OESTERREICH | DEUTSCHLAND
KEIN_STAND = {"menzingen", "sigriswil-ski", "rossberg", "safiental", "saentisloipe", "roemerswil", "wiliberg", "wasen", "zoebern", "hohenfurch-skiclub"}


@lru_cache
def _quellen() -> dict:
    return {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}


@pytest.fixture(autouse=True)
def am_31_dezember(monkeypatch):
    monkeypatch.setattr(verein, "_heute", lambda: datetime(2026, 12, 31, 12, tzinfo=BERLIN))


def lauf(key: str, *tausch: tuple[str, str], anzahl: int = -1):
    """Lauf mit dem Schnappschuss; je Paar (alt, neu) sind die ersten `anzahl` Stellen ersetzt."""
    q = deepcopy(_quellen()[key])
    pfad = q["config"]["seiten"][0].strip("/")
    html = FixtureFetcher(key, q["base_url"]).get(f"{q['base_url']}/{pfad}")
    for alt, neu in tausch:
        assert alt in html, (key, alt)
        html = html.replace(alt, neu, anzahl)
    return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], FixtureFetcher(key, q["base_url"], ersetze={pfad: html}))


def je_name(e) -> dict:
    return {d.name: d for d in e.loipen}


def zustaende(e) -> set:
    return {d.status for d in e.loipen}


@pytest.mark.req("P110", ak=4)
@pytest.mark.req("P107", ak=3)
@pytest.mark.req("P108", ak=4)
def test_p106_bis_p108_alle_quellen_oeffentlich_mit_belegpflicht_und_eigenem_gebiet():
    gebiete = {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    assert set(verein.VEREINSSEITEN) == {_quellen()[k]["adapter"] for k in BERICHTE}
    for key, anzahl in BERICHTE.items():
        q, e = _quellen()[key], lauf(key)
        assert q["nutzung"]["erlaubnis"] == "ausstehend" and q["config"]["offen_beleg"] == "pflicht", key
        assert q["config"]["eigener_bericht"], key  # P22 AK 3: der Betreiber wird nicht zurueckgestuft, wenn ein Portal im Gebiet fuehrt
        assert e.vollstaendig and e.warnungen == [] and len(e.loipen) == anzahl, (key, e.warnungen, len(e.loipen))
        assert not any(d.unbekannte_begriffe for d in e.loipen), key
        assert {d.gebiet_slug for d in e.loipen} == set(q["schliesst"]) <= gebiete, key
        assert FRAGLICH not in zustaende(e), key  # nur Loipen, fuer die der Betreiber einen Zustand nennt (Stefan 25.12.2026)
        assert key in KEIN_STAND or any(d.quelle_aktualisiert_at for d in e.loipen), key


@pytest.mark.req("P110", ak=4)
@pytest.mark.req("P107", ak=3)
@pytest.mark.req("P108", ak=4)
@pytest.mark.parametrize("key", sorted(BERICHTE))
def test_p106_bis_p108_umgebaute_seite_gibt_warnung_statt_leerem_erfolg(key):
    q = _quellen()[key]
    pfad = q["config"]["seiten"][0].strip("/")
    leer = FixtureFetcher(key, q["base_url"], ersetze={pfad: "<html><title>Neu</title><body><p>Neue Seite</p></body></html>"})
    e = ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], leer)
    assert e.loipen == [] and not e.vollstaendig and "Seitenaufbau" in e.warnungen[0]


@pytest.mark.req("P110", ak=2)
@pytest.mark.req("P108", ak=1)
def test_netze_heissen_wie_in_den_stammdaten_damit_sie_zusammenfallen():
    """D15: gleicher Name im selben Gebiet. Sonst stuende das graue Netz weiter neben dem Zustand des Betreibers."""
    stamm = {(lo.get("gebiet"), lo["name"]) for q in _quellen().values() if q["adapter"] == "handloipen"
             for lo in q["config"]["loipen"]}
    for key in ("heiden", "urnerboden", "vaettis", "menzingen", "rossberg", "safiental", "baierbrunn", "osterzgebirge"):
        assert {(d.gebiet_slug, d.name) for d in lauf(key).loipen} & stamm, key
    assert {(d.gebiet_slug, d.name) for d in lauf("osterzgebirge").loipen} <= stamm


@pytest.mark.req("P110", ak=4)
@pytest.mark.req("P107", ak=3)
@pytest.mark.parametrize("key, alt, neu", [
    ("schauenberg", "Waldloipe (7 km)", "Waldloipe (ca. 7 km)"), ("gibswil", "Panoramaloipe (0 km)", "Panoramaloipe (12 km offen)"),
    ("schwedentritt", "<b>4 km", "<b>4km"), ("vaettis", "Nachtloipe:", "Nachtloipe")])
def test_eine_umgeschriebene_zeile_verschwindet_nicht_still(key, alt, neu):
    e = lauf(key, (alt, neu))
    assert len(e.loipen) == BERICHTE[key] - 1 and not e.vollstaendig and "Nur" in e.warnungen[-1]


@pytest.mark.parametrize("satz", ["Ob am Wochenende gespurt wird, ist offen.", "Wann wieder gespurt wird, ist derzeit offen", "Die Loipe ist offen? Nein"])
def test_ist_offen_im_sinn_von_unentschieden_ist_kein_offen(satz):
    assert deute_zustand(satz)[0] == FRAGLICH


# --- P110: Schweiz -----------------------------------------------------------------------------------------------------------


@pytest.mark.req("P110", ak=1)
def test_gibswil_fuenf_loipen_kilometer_sind_die_offenen():
    d = je_name(lauf("gibswil", ('title="Geschlossen"></i> Panoramaloipe (0 km)', 'title="Offen"></i> Panoramaloipe (12.5 km)')))
    assert d["Panoramaloipe"].status == OFFEN and d["Bachtelloipe"].status == ZU
    assert d["Panoramaloipe"].laenge_km is None and "12.5 km offen" in d["Panoramaloipe"].rohtext
    assert d["Panoramaloipe"].quelle_aktualisiert_at == datetime(2026, 12, 30, 8, 30, tzinfo=BERLIN)


@pytest.mark.req("P110", ak=1)
def test_heiden_klassisch_und_skating_je_runde():
    e = lauf("heiden", ("skating 3.35 km<br><span><strong>geschlossen", "skating 3.35 km<br><span><strong>offen"), anzahl=1)
    d = je_name(e)
    bissau = d["Loipennetz Heiden"]
    assert (bissau.status, bissau.status_klassisch, bissau.status_skating, bissau.laenge_km) == (OFFEN, ZU, OFFEN, 3.35)
    assert d["Nachtloipe Bissau"].nachtloipe and d["Nachtloipe Bissau"].status == ZU and d["Nachtloipe Bissau"].laenge_km == 1.6
    assert d["Panoramaloipe Langenegg – Bensol"].laenge_km == 8.5 and d["Panoramaloipe Langenegg – Bensol (kleine Runde)"].status == ZU
    komma = je_name(lauf("heiden", ("3.35 km", "3,35 km")))
    assert set(komma) == set(d) and komma["Loipennetz Heiden"].status_skating == ZU
    assert bissau.quelle_aktualisiert_at == datetime(2026, 12, 31, 7, 0, tzinfo=BERLIN)


@pytest.mark.req("P110", ak=2)
def test_urnerboden_ist_nur_offen_wenn_alle_abschnitte_gut_sind():
    assert zustaende(lauf("urnerboden")) == {ENG}
    assert zustaende(lauf("urnerboden", ("fahrbar schlecht", "Gut"))) == {OFFEN}
    assert zustaende(lauf("urnerboden", ("fahrbar schlecht", "geschlossen"))) == {ENG}
    assert zustaende(lauf("urnerboden", ("fahrbar schlecht", "vereist"))) == {FRAGLICH}
    assert zustaende(lauf("urnerboden", ("fahrbar schlecht", "offen"))) == {OFFEN}


@pytest.mark.req("P110", ak=3)
def test_saetze_und_woerter_ohne_eigene_zahl():
    assert zustaende(lauf("alpthal", ("ist geschlossen", "ist wieder geöffnet"))) == {OFFEN}
    assert zustaende(lauf("alpthal", ("ist geschlossen", "ist offen"))) == zustaende(lauf("alpthal", ("ist geschlossen", "ist wieder offen"))) == {OFFEN}
    assert zustaende(lauf("alpthal", ("ist geschlossen", "ist nicht offen"))) == {FRAGLICH}
    assert zustaende(lauf("alpthal", ("ist geschlossen", "ist ab Samstag geöffnet"))) == {FRAGLICH}
    assert zustaende(lauf("rossberg", ("geschlossen", "geöffnet"))) == {OFFEN}
    assert zustaende(lauf("wasen", ("Loipe geschlossen", "Loipe ist gespurt"))) == {OFFEN}
    assert zustaende(lauf("safiental", ("geöffnet", "geschlossen"))) == {ZU}
    assert zustaende(lauf("vorderpraettigau", ("Loipenzustand: Geschlossen", "Loipenzustand: Offen"))) == {OFFEN}
    d = je_name(lauf("sigriswil-ski"))
    assert set(d) == {"Loipe Justistal", "Loipe Schwanden"}  # Skilifte und Winterwanderweg zaehlen nicht


@pytest.mark.req("P110", ak=3)
def test_wiliberg_das_datum_daneben_ist_kein_stand():
    assert lauf("wiliberg").loipen[0].quelle_aktualisiert_at is None


@pytest.mark.req("P110", ak=3)
def test_saentisloipe_letzte_praeparation_zaehlt_nur_bei_offener_loipe():
    zu = lauf("saentisloipe").loipen[0]
    assert zu.status == ZU and zu.quelle_aktualisiert_at is None and "26.11.2026" in zu.rohtext
    auf = lauf("saentisloipe", ("> geschlossen <", "> offen <"), anzahl=1).loipen[0]
    assert (auf.status, auf.status_skating, auf.status_klassisch) == (OFFEN, OFFEN, ZU)
    assert auf.stand_ist_spurung and auf.quelle_aktualisiert_at == datetime(2026, 11, 26, 20, 0, tzinfo=BERLIN)


@pytest.mark.req("P110", ak=1)
def test_schauenberg_stand_ohne_jahr_und_rickenbach_je_stufe():
    d = je_name(lauf("schauenberg"))
    assert d["Waldloipe Schauenberg"].quelle_aktualisiert_at == datetime(2026, 11, 19, tzinfo=BERLIN) and d["Nachtloipe Schauenberg"].nachtloipe
    assert d["Skatingloipe mit Ebni"].technik == Technik.SKATING and d["Waldloipe Schauenberg"].laenge_km == 7.0
    spaet = je_name(lauf("schauenberg", ("19. November", "2. März")))
    assert spaet["Waldloipe Schauenberg"].quelle_aktualisiert_at == datetime(2026, 3, 2, tzinfo=BERLIN)
    alt = je_name(lauf("schauenberg", ("19. November", "29. Dezember 2025")))
    assert alt["Waldloipe Schauenberg"].quelle_aktualisiert_at == datetime(2025, 12, 29, tzinfo=BERLIN)
    r = je_name(lauf("rickenbach-lu", ("Skating mittel: Die Loipe ist geschlossen</span>", "Skating mittel: Die Loipe ist geöffnet</span>")))
    assert (r["Loipe Rickenbach mittel"].status_skating, r["Loipe Rickenbach mittel"].status_klassisch) == (OFFEN, ZU)
    assert r["Loipe Rickenbach schwer"].laenge_km == 8.7 and r["Loipe Rickenbach leicht"].schwierigkeit == Schwierigkeit.LEICHT


@pytest.mark.req("P110", ak=1)
def test_speicher_und_schwedentritt_je_technik():
    e = lauf("speicher", ("GESCHLOSSEN", "GEÖFFNET"), anzahl=1).loipen[0]
    assert (e.status_skating, e.status_klassisch, e.laenge_km) == (OFFEN, ZU, 3.0)
    d = je_name(lauf("schwedentritt", ("<td>Skating</td><td>geschlossen", "<td>Skating</td><td>offen"), anzahl=2))
    assert d["Schwedentritt, mittlere Runde 12 km"].status_skating == OFFEN and d["Schwedentritt, mittlere Runde 12 km"].status_klassisch == ZU
    assert d["Schwedentritt, Halbmarathon-Runde 21,1 km"].laenge_km == 21.1 and d["Schwedentritt, Halbmarathon-Runde 21,1 km"].status == ZU
    komma = je_name(lauf("schwedentritt", ("21.1 km", "21,1 km")))
    assert set(komma) == set(d) and komma["Schwedentritt, lange Runde 15 km"].status_klassisch == ZU
    kaputt = je_name(lauf("schwedentritt", ("21.1 km</b></td> <td>Klassisch</td><td>geschlossen", "Halb</b></td> <td>Klassisch</td><td>offen")))
    assert len(kaputt) == 4 and kaputt["Schwedentritt, lange Runde 15 km"].status == ZU
    assert d["Schwedentritt, Runde Gross 5 km"].quelle_aktualisiert_at == datetime(2026, 12, 31, tzinfo=BERLIN)


@pytest.mark.req("P110", ak=1)
def test_schwedentritt_jede_runde_bleibt_neben_schweiz_tourismus_stehen():
    """D15: Laengen zaehlen beim Namensvergleich nicht; ohne eigenes Wort verschwaenden die Runden hinter der einen Loipe des Portals."""
    eintraege = [Eintrag(1, "Schwedentritt Einsiedeln", "myswitzerland", 3, "einsiedeln", "Einsiedeln", None, None)]
    eintraege += [Eintrag(i, d.name, "schwedentritt", 4, "einsiedeln", "Einsiedeln", None, None, laenge_km=d.laenge_km)
                  for i, d in enumerate(lauf("schwedentritt").loipen, 2)]
    assert len(eintraege) == 6 and finde_dubletten(eintraege) == {}


# --- P107: Oesterreich -------------------------------------------------------------------------------------------------------


@pytest.mark.req("P107", ak=1)
def test_gutenbrunn_bild_ja_oder_nein_ohne_rodelbahn_und_wanderwege():
    e = lauf("gutenbrunn", ('nein.png"> <p class="loipe">Drei-Seen', 'ja.png"> <p class="loipe">Drei-Seen'),
             ('nein.png"> <p class="loipe">Höllberg', 'halb.png"> <p class="loipe">Höllberg'))
    d = je_name(e)
    assert d["Drei-Seen-Loipe"].status == OFFEN and d["Drei-Seen-Loipe"].laenge_km == 11.0 and d["Zwettlsteinloipe"].status == ZU
    assert d["Höllberg-Loipe"].status == FRAGLICH and d["Skating-Bahn"].technik == Technik.SKATING
    assert not any("Rodel" in n or "wander" in n.lower() for n in d) and "Verbindungsloipe Bärnkopf" in d
    assert d["Drei-Seen-Loipe"].quelle_aktualisiert_at == datetime(2026, 12, 30, 11, 0, tzinfo=BERLIN)


@pytest.mark.req("P107", ak=2)
def test_falkert_eigene_angabe_der_seeloipe_geht_vor():
    d = je_name(lauf("falkert", ("- aktuell nicht gespurt -", "- aktuell gespurt -")))
    assert d["Panorama-Höhenloipe"].status == OFFEN and d["Panorama-Höhenloipe"].laenge_km == 6.0
    assert d["Falkertsee-Loipe"].status == ZU and d["Falkertsee-Loipe"].laenge_km == 0.5
    auf = ("- aktuell nicht gespurt -", "- aktuell gespurt -")
    for text, erwartet in (("nicht freigegeben", ZU), ("nicht freigegeben (Stand: 30.12.2026)", ZU), ("freigegeben", OFFEN),
                           ("freigegeben, sobald das Eis trägt", FRAGLICH), ("Eis wird geprüft", FRAGLICH)):
        d = je_name(lauf("falkert", auf, ("nicht freigegeben (Stand 30.12.2026)", text)))
        assert (d["Falkertsee-Loipe"].status, d["Panorama-Höhenloipe"].status) == (erwartet, OFFEN), text
    frei = je_name(lauf("falkert", ("<p>nicht freigegeben (", "<p>freigegeben (")))
    assert frei["Falkertsee-Loipe"].status == OFFEN and frei["Panorama-Höhenloipe"].status == ZU


@pytest.mark.req("P107", ak=2)
def test_zoebern_ohne_den_zusatz_bleibt_der_zustand_unbekannt():
    d = je_name(lauf("zoebern", ("- 1,6 km DERZEIT NICHT <strong>IN BETRIEB</strong>", "- 1,6 km")))
    assert d["Loipe Zöbern"].status == FRAGLICH and d["Loipe Zöbern"].laenge_km == 1.6 and d["Loipe Zöbern"].nachtloipe
    ohne = je_name(lauf("zoebern", ("Klassische Loipe Schlag - DERZEIT\xa0<strong>NICHT IN BETRIEB</strong>:", "Klassische Loipe Schlag:")))
    assert len(ohne) == 4 and ohne["Klassische Loipe Schlag"].status == FRAGLICH
    assert d["Grenzlandrunde"].status == ZU and d["Grenzlandrunde"].schwierigkeit == Schwierigkeit.MITTEL


# --- P108: Bayern und Sachsen ------------------------------------------------------------------------------------------------


@pytest.mark.req("P108", ak=1)
def test_baierbrunn_hohenfurch_peiting_ein_satz_fuer_das_netz():
    auf = lauf("baierbrunn", ("is-closed", "is-open"), ("Keine Loipe", "Loipe gespurt")).loipen[0]
    assert auf.quelle_aktualisiert_at == datetime(2026, 12, 9, tzinfo=BERLIN) and auf.status != ZU
    assert zustaende(lauf("hohenfurch-skiclub", ("zur Zeit leider nicht gespurt", "zur Zeit gespurt"))) == {OFFEN}
    assert zustaende(lauf("hohenfurch-skiclub", ("zur Zeit leider nicht gespurt", "zur Zeit offen"))) == {OFFEN}
    assert zustaende(lauf("peiting-markt", ("keine Loipen", "alle Loipen"))) == {OFFEN}
    assert zustaende(lauf("peiting-markt", ("keine Loipen", "die Loipen in Haslach"))) == {FRAGLICH}


@pytest.mark.req("P108", ak=2)
def test_osterzgebirge_gilt_nur_wenn_in_keinem_ort_gespurt_ist():
    e = lauf("osterzgebirge")
    assert zustaende(e) == {ZU} and {d.quelle_aktualisiert_at.day for d in e.loipen} == {28}
    assert not any("Biathlonpark" in d.name for d in e.loipen)
    gespurt = lauf("osterzgebirge", ("</span> nicht gespurt", "</span> gespurt"), anzahl=1)
    assert zustaende(gespurt) == {FRAGLICH} and "Zinnwald: gespurt" not in (gespurt.loipen[0].status_rohtext or "")
    assert zustaende(lauf("osterzgebirge", (">Rehefeld<", ">Anderswo<"))) == {FRAGLICH}


@pytest.mark.req("P108", ak=3)
def test_gruenbach_ist_hoechstens_eingeschraenkt():
    d = lauf("gruenbach-vogtland").loipen[0]
    assert d.status == ENG and "Engelsraum bis Schönecker Straße und teilweise 3 km Runde gespurt" in d.rohtext
    assert d.quelle_aktualisiert_at == datetime(2026, 12, 17, tzinfo=BERLIN)
    assert zustaende(lauf("gruenbach-vogtland", ("gewalzt und gespurt", "nicht gespurt"))) == {ENG}  # die 3 km Runde ist noch gespurt
    assert zustaende(lauf("gruenbach-vogtland", ("gewalzt und gespurt", "nicht gespurt"), ("Runde gespurt", "Runde nicht gespurt"))) == {FRAGLICH}
    for text in ("nichts gespurt", "wird ab Samstag gespurt", "kann erst nach Neuschnee gespurt werden"):
        assert zustaende(lauf("gruenbach-vogtland", ("gewalzt und gespurt", text), ("Runde gespurt", "Runde"))) == {FRAGLICH}, text
    assert zustaende(lauf("gruenbach-vogtland", ("gut</strong>", "offen</strong>"), ("gewalzt und gespurt", "nicht gespurt"),
                          ("Runde gespurt", "Runde nicht gespurt"))) == {FRAGLICH}
    assert zustaende(lauf("gruenbach-vogtland", ("gut</strong>", "geschlossen</strong>"))) == {ZU}


@pytest.mark.req("P110", ak=2)
def test_p110_alpthal_zum_langlaufen_reicht_es_noch_nicht():
    """Schnappschuss 01.01.2027: kein Satz "Unsere Loipe ist ...", nur "Zum Langlaufen reicht es noch nicht."."""
    q = _quellen()["alpthal"]
    html = (FIXTURES / "alpthal" / "2027-01-01" / "index.html").read_text(encoding="utf-8")

    def lies(text: str):
        ersetze = {q["config"]["seiten"][0].strip("/"): text}
        return ADAPTERS[q["adapter"]].run(q["base_url"], q["config"], FixtureFetcher("alpthal", q["base_url"], ersetze=ersetze))
    d, = lies(html).loipen
    assert d.status == ZU and d.quelle_aktualisiert_at.date().isoformat() == "2027-01-01"
    assert not [x for x in lies(html.replace("reicht es noch nicht", "reicht es")).loipen if x.status == OFFEN]
