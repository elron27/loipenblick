"""P109: Allgaeu, zweiter Durchgang. Loipenberichte von Vereinen und einem Skilift (öffentlich mit Quellenhinweis).

Fixture-Regressionstest (CLAUDE.md Regel 10) mit Ausschnitten der Seiten vom 31.12.2026 unter tests/fixtures/<quelle>/2026-12-31.
An dem Tag war nirgends gespurt; fuer andere Zustaende ersetzt der Test ein Wort oder eine Farbe im Schnappschuss.
"""

from datetime import UTC, date, datetime

import pytest

from loipen.ablauf import wende_beleg_pflicht_an
from loipen.adapters.allgaeu_vereine import _UNKLAR, ALLGAEU_VEREINE, _zustand_aller_loipen
from loipen.adapters.gemeindeseiten import deute_zustand
from loipen.details import gepflegte_stammdaten
from loipen.konfig import CONFIG_DIR
from loipen.models import Status, Technik
from loipen.plausibel import geschlossen_vom_vorwinter
from tests.test_allgaeu_gemeinden import BERLIN, _gebiete, geaendert, lauf, nach_key, pfad, quelle

OFFEN, ENG, ZU, FRAGLICH = Status.OFFEN, Status.EINGESCHRAENKT, Status.GESCHLOSSEN, Status.UNBEKANNT
BERICHTE = {"thalhofen": 5, "bidingen": 1, "unteregg": 2, "berger-hoehe": 4, "vogt": 6}


@pytest.mark.req("P109", ak=5)
def test_p109_alle_quellen_oeffentlich_mit_belegpflicht_und_eigenem_gebiet():
    assert set(ALLGAEU_VEREINE) == {quelle(k)["adapter"] for k in BERICHTE}
    for key, anzahl in BERICHTE.items():
        q, e = quelle(key), lauf(key)
        assert q["nutzung"]["erlaubnis"] == "ausstehend" and q["config"]["offen_beleg"] == "pflicht" and q["rang"] == 4, key
        assert e.vollstaendig and e.warnungen == [] and len(e.loipen) == anzahl, (key, e.warnungen, len(e.loipen))
        assert all(d.gebiet_slug in _gebiete() and d.status == ZU and d.quelle_aktualisiert_at and not d.unbekannte_begriffe for d in e.loipen), key
        assert set(q["schliesst"]) == {d.gebiet_slug for d in e.loipen}, key


@pytest.mark.req("P109", ak=5)
@pytest.mark.parametrize("key", BERICHTE)
def test_p109_umgebaute_seite_gibt_warnung_und_unvollstaendigen_lauf(key):
    e = lauf(key, {pfad(key): "<html><body><h1>Neue Seite</h1></body></html>"})
    assert e.loipen == [] and e.warnungen and not e.vollstaendig


@pytest.mark.req("P109", ak=1)
def test_p109_thalhofen_farbe_je_technik_laut_legende_der_seite():
    e = lauf("thalhofen")
    assert {d.name: d.laenge_km for d in e.loipen} == {"Sportplatz FC Thalhofen": 0.7, "Osterried Runde": 2.5, "Sailers Stadel": 2.5,
                                                      "Beggels Wäldle": 1.2, "Schorn Runde": 5.0}
    assert {d.technik for d in e.loipen} == {Technik.BEIDES}
    assert e.loipen[0].quelle_aktualisiert_at == datetime(2026, 2, 21, 8, 30, tzinfo=BERLIN)
    zelle = '0,7 km; 0 hm</td>\n<td style="background-color: {}'
    rot = zelle.format("#f70000")
    gut = geaendert("thalhofen", rot, zelle.format("#14ff00")).loipen[0]
    assert (gut.status, gut.status_klassisch, gut.status_skating) == (OFFEN, OFFEN, ZU)
    assert geaendert("thalhofen", rot, zelle.format("#fbff00")).loipen[0].status_klassisch == ENG
    fremd = geaendert("thalhofen", rot, zelle.format("#0000ff")).loipen[0]
    assert fremd.status_klassisch == FRAGLICH and fremd.unbekannte_begriffe
    assert geaendert("thalhofen", "<p><strong>21.02.2026", "<p>Saison 01.12.2026</p><p><strong>21.02.2026").loipen[0].quelle_aktualisiert_at.month == 2
    # tauscht der Verein die Farben, gilt seine Legende
    neu = geaendert("thalhofen", "background-color: #14ff00", "background-color: #f70000")
    assert neu.loipen[0].status == OFFEN


@pytest.mark.req("P109", ak=2)
def test_p109_bidingen_liest_die_loipe_und_nicht_den_lift():
    d = lauf("bidingen").loipen[0]
    assert (d.name, d.status, d.technik, d.quelle_aktualisiert_at.date()) == ("Loipe Bidingen", ZU, Technik.BEIDES, date(2026, 2, 21))
    alt = "⛔️ nicht befahrbar"
    for text, status in (("✅ befahrbar", OFFEN), ("✅ frisch gespurt!", OFFEN), ("in Betrieb", OFFEN), ("nicht in Betrieb", ZU),
                         ("eingeschränkt befahrbar", ENG), ("ab Freitag gespurt", FRAGLICH), ("", FRAGLICH)):
        assert geaendert("bidingen", alt, text).loipen[0].status == status, text
    for text in ("gespurt<br>ab Samstag", "gespurt</p><p>Update 08.01.: Die Loipe ist wieder gesperrt."):
        d = geaendert("bidingen", alt, text).loipen[0]
        assert d.status == FRAGLICH and d.unbekannte_begriffe, text
    assert geaendert("bidingen", "nicht </strong>in Betrieb", "</strong>in Betrieb").loipen[0].status == ZU  # nur der Lift laeuft


@pytest.mark.req("P109", ak=3)
def test_p109_warmisried_legende_und_alter_stand():
    e = lauf("unteregg")
    n = nach_key(e)
    # der Schluessel der frueheren Handliste bleibt, damit Merklisten und Links gueltig bleiben
    assert {k: d.name for k, d in n.items()} == {"loipe-warmisried": "Loipe Warmisried", "windrad-runde": "Windradrunde Warmisried"}
    assert e.loipen[0].quelle_aktualisiert_at.date() == date(2024, 1, 17)
    assert geschlossen_vom_vorwinter("geschlossen", e.loipen[0].quelle_aktualisiert_at, datetime(2026, 12, 31, 12, tzinfo=UTC), 0)
    for zeichen, status in (("+", ENG), ("++", OFFEN), ("+++", OFFEN), ("O", ZU), ("?", FRAGLICH), ("", FRAGLICH)):
        d = geaendert("unteregg", 'data-align="center">0<', f'data-align="center">{zeichen}<').loipen[0]
        assert (d.status_skating, d.status_klassisch) == (status, ZU), zeichen


@pytest.mark.req("P109", ak=4)
def test_p109_wangen_satz_gilt_fuer_alle_runden():
    e = lauf("berger-hoehe")
    assert e.loipen[0].quelle_aktualisiert_at == datetime(2026, 1, 7, 12, 23, tzinfo=BERLIN)
    n = nach_key(e)
    assert n["flutlichtloipe-niederwangen"].nachtloipe and n["flutlichtloipe-niederwangen"].technik == Technik.SKATING
    hand = gepflegte_stammdaten(CONFIG_DIR / "stammdaten")
    assert [hand["berger-hoehe", k][0][1]["laenge_km"] for k in n] == [8.0, 3.8, 3.0, 1.7]
    satz = "Um die Loipe zu spuren liegt noch zu wenig Schnee"
    offen = geaendert("berger-hoehe", satz, "Alle Loipen sind frisch gespurt.").loipen
    assert {d.status for d in offen} == {OFFEN}
    wende_beleg_pflicht_an(offen[0], datetime(2026, 1, 8, 12, tzinfo=BERLIN))
    assert offen[0].status == OFFEN and not offen[0].hinweis
    teil = geaendert("berger-hoehe", satz, "Die Flutlichtloipe ist gespurt.").loipen
    assert {d.status for d in teil} == {FRAGLICH} and teil[0].unbekannte_begriffe


@pytest.mark.req("P109", ak=4)
def test_p109_vogt_datum_und_nur_der_aktuelle_bericht():
    e = lauf("vogt")
    assert {d.quelle_aktualisiert_at.date() for d in e.loipen} == {date(2026, 12, 29)}
    assert [d.name for d in e.loipen if d.nachtloipe] == ["Loipe Damoos (Flutlichtstadion)"]
    satz = "Aktuell müssen wir zum Skilanglauf noch weitere Anfahrtswege in Kauf nehmen"
    # "sobald wir gespurt haben" allein sagt nichts ueber heute
    assert {d.status for d in geaendert("vogt", satz, "Bis bald").loipen} == {FRAGLICH}
    # ein aelterer Bericht darunter zaehlt nicht mit
    neu = geaendert("vogt", "Liebe Langlauffreunde,", "Alle Loipen sind gespurt.</p><p>28.12.2026</p><p>").loipen
    assert {d.status for d in neu} == {OFFEN}
    # auch mit Wochentag vor dem Datum; ein Satz, der mit einem Datum anfaengt, gehoert zum aktuellen Bericht
    alt = geaendert("vogt", satz, "Tauwetter</p><p>Sonntag, 28.12.2026</p><p>Alle Loipen sind gespurt").loipen
    assert {d.status for d in alt} == {FRAGLICH}
    rennen = geaendert("vogt", "Liebe Langlauffreunde,", "Alle Loipen sind gespurt.</p><p>06.01.2027 ist die Flutlichtloipe gesperrt.</p><p>28.12.2026</p><p>")
    assert {d.status for d in rennen.loipen} == {FRAGLICH}
    # ohne den Absatz mit den Dauerhinweisen ist unklar, was zum Bericht gehoert
    assert {d.status for d in geaendert("vogt", "Flutlicht täglich", "Beleuchtet").loipen} == {FRAGLICH}


@pytest.mark.req("P109", ak=4)
@pytest.mark.parametrize("satz, erwartet", [
    ("Alle Loipen sind frisch gespurt.", OFFEN), ("Loipe gespurt!", OFFEN), ("Loipen: gut befahrbar", OFFEN),
    ("Die Loipen um Vogt und Waldburg sind gespurt.", OFFEN), ("Die Loipen sind bedingt befahrbar.", ENG),
    ("Die Loipen sind nicht mehr gespurt.", ZU), ("Der Skilift ist geöffnet. Die Loipe ist geschlossen.", ZU),
    ("Für die Loipen haben wir noch kein Schnee.", ZU),
    ("Die Loipen sind ab Freitag gespurt.", FRAGLICH), ("In Oberstdorf sind die Loipen gespurt.", FRAGLICH),
    ("Die Loipen in Oberstdorf sind gespurt.", FRAGLICH), ("Die Loipe Damoos ist gespurt.", FRAGLICH),
    ("Alle Loipen sind gespurt. Die Flutlichtloipe ist gesperrt.", FRAGLICH), ("Der Skilift ist geöffnet.", FRAGLICH),
    ("Die Loipen sind gespurt, aber stark vereist.", FRAGLICH), ("Heute wurde frisch gespurt.", FRAGLICH),
    ("Alle Loipen sind gespurt. Alle Loipen sind gesperrt.", FRAGLICH),
    ("Für die Nieratzer Loipe ist zu wenig Schnee, sonst ist gespurt.", FRAGLICH),
    # Funde des zweiten Blicks: Einschraenkung, Zeitangabe oder Ruecknahme in einem eigenen Satz
    ("Liebe Freunde, Alle Loipen sind gespurt. Viel Spaß!", FRAGLICH), ("Alle Loipen sind gespurt. Viel Spaß!", OFFEN),
    ("Alle Loipen sind gespurt. Ausgenommen die Flutlichtloipe.", FRAGLICH), ("Die Loipen sind gespurt! Außer im Ried.", FRAGLICH),
    ("Die Loipen sind gespurt. Die Nieratzer Runde fällt aus.", FRAGLICH), ("Alle Loipen sind gespurt. Nur klassisch.", FRAGLICH),
    ("Alle Loipen sind gespurt. Leider hat der Regen alles zerstört.", FRAGLICH), ("Die Loipe ist gespurt. Heute leider keine Spur.", FRAGLICH),
    ("Ab morgen gilt: Loipen gespurt.", FRAGLICH), ("Loipen gespurt. Ab Freitag!", FRAGLICH), ("Loipen gespurt. (Stand letzte Woche)", FRAGLICH),
    ("Für die Nieratzer Loipe ist noch zu wenig Schnee.", FRAGLICH), ("Die Loipe Blauensee: zu wenig Schnee.", FRAGLICH),
    ("Für Alpinfahrer heißt es weitere Anfahrtswege in Kauf nehmen.", FRAGLICH), ("Die Loipen sind ab Freitag geschlossen.", FRAGLICH)])
def test_p109_freie_saetze_nur_wenn_sie_fuer_alle_loipen_gelten(satz, erwartet):
    text = _zustand_aller_loipen([satz])
    assert deute_zustand(text)[0] == erwartet, text
    assert erwartet != FRAGLICH or text == _UNKLAR  # wird im Lauf gemeldet
