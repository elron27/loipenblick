"""Schneetest (D28 AK 13): Loipen ohne Meldung trotz Schnee."""

import csv
import io
import json
import subprocess
import sys

import pytest

from loipen import plausibel, schneetest
from loipen.konfig import CONFIG_DIR

TAG = "2027-01-03"


def _l(name, **k):
    return {"name": name, "status": "geschlossen", "laenge_km": 3.0, "quelle": {"name": "Q", "url": "https://example.org"}, **k}


def _seite(tmp_path, *gebiete):
    (tmp_path / "daten").mkdir(exist_ok=True)
    (tmp_path / "daten" / "r.json").write_text(json.dumps({"gebiete": [
        {"slug": s, "name": s, "schnee": schnee, "loipen": ls} for s, schnee, ls in gebiete]}), encoding="utf-8")
    (tmp_path / "daten.json").write_text(json.dumps({"erzeugt": f"{TAG}T08:00+01:00", "regionen": [
        {"slug": "r", "name": "R", "datei": "daten/r.json"}]}), encoding="utf-8")
    return tmp_path


def _schnee(cm, messtag=TAG):
    return {"schneehoehe_cm": cm, "messtag": messtag, "station_name": "Station"}


def _zeilen(text):
    return {r["loipe"]: r for r in csv.DictReader(io.StringIO(text))}


@pytest.mark.req("D28", ak=13)
def test_schneetest_nennt_nur_loipen_ohne_meldung_bei_schnee(tmp_path):
    seite = _seite(
        tmp_path,
        ("schnee", _schnee(10.0), [
            _l("gemeldet"), _l("offen", status="offen"), _l("nichts", status="unbekannt"), _l("warm", ohne_meldung=["Heute +11 °C"]),
            _l("netz", status="unbekannt", ohne_status=True), _l("alt", status="unbekannt", quelle_stand="2026-03-01T00:00+01:00"),
            _l("fraglich", status="unbekannt", unplausibel=["alt"], quelle_stand="2026-12-20T00:00+01:00")]),
        ("wenig", _schnee(9.0), [_l("a", status="unbekannt")]),
        ("alte-messung", _schnee(40.0, "2026-12-30"), [_l("b", status="unbekannt")]),
        ("ohne-messung", None, [_l("c", status="unbekannt")]))
    zeilen, mit_schnee = schneetest.messe(seite, TAG)
    assert mit_schnee == 7
    assert {z["loipe"]: z["grund"] for z in zeilen} == {
        "nichts": "Quelle meldet nichts", "warm": "Quelle meldet nichts", "netz": "keine Quelle mit Zustand",
        "alt": "Meldung zu alt oder ohne Datum", "fraglich": "Offen-Meldung fraglich"}
    assert "5 von 7 Loipen" in schneetest.bericht(zeilen, mit_schnee)


@pytest.mark.req("D28", ak=13)
def test_schneetest_zaehlt_tage_und_behaelt_loipen_mit_neuer_meldung(tmp_path):
    zeilen, _ = schneetest.messe(_seite(tmp_path, ("g", _schnee(20.0), [_l("a", status="unbekannt"), _l("b", status="unbekannt")])), TAG)
    text = schneetest.fortschreiben("", zeilen, TAG)
    assert schneetest.fortschreiben(text, zeilen, TAG) == text  # zweiter Lauf am selben Tag
    d = _zeilen(schneetest.fortschreiben(text, [z for z in zeilen if z["loipe"] == "a"], "2027-01-04"))
    assert (d["a"]["tage"], d["a"]["zuerst"], d["a"]["zuletzt"], d["a"]["heute"]) == ("2", TAG, "2027-01-04", "ja")
    assert (d["b"]["tage"], d["b"]["zuletzt"], d["b"]["heute"]) == ("1", TAG, "nein")


@pytest.mark.req("D28", ak=13)
def test_schneetest_skript_schreibt_die_datei_und_braucht_keine_datenbank(tmp_path):
    """Der Workflow installiert nur pyyaml: der Import darf SQLAlchemy nicht nachziehen."""
    seite = _seite(tmp_path, ("g", _schnee(20.0), [_l("a", status="unbekannt")]))
    skript = CONFIG_DIR.parent / "scripts" / "datenqualitaet.py"
    code = ("import sys, runpy; sys.modules['sqlalchemy'] = None; "
            f"sys.argv = ['x', '--seite', {str(seite)!r}, '--ausgabe', {str(tmp_path / 'aus')!r}]; "
            f"runpy.run_path({str(skript)!r}, run_name='__main__')")
    subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, timeout=60)
    assert set(_zeilen((tmp_path / "aus" / "schneetest.csv").read_text(encoding="utf-8"))) == {"a"}
    assert "## Schneetest" in (tmp_path / "aus" / "bericht.md").read_text(encoding="utf-8")


def test_schneetest_grenzen_wie_auf_der_seite():
    assert (schneetest.SCHNEE_AB_CM, schneetest.MESSUNG_MAX_TAGE) == (plausibel.SCHNEE_GEGEN_ZU_CM, plausibel.MESSUNG_MAX_TAGE)
