"""D28: Pflichtfelder der Hochschwarzwald-Loipen aus den Detailseiten (Schnappschuss vom 09.12.2026, gekuerzt)."""

from pathlib import Path

import pytest
import yaml

from loipen.adapters.hochschwarzwald import parse_detail

ROOT = Path(__file__).resolve().parent.parent
GEKUERZT = ROOT / "tests/fixtures/hochschwarzwald/2026-12-09/detail-gekuerzt"


def lies(name):
    return parse_detail((GEKUERZT / f"{name}.html").read_text(encoding="utf-8"))


@pytest.mark.req("D28", ak=[3])
def test_d28_rundtour_mit_skating_und_klassisch_und_parkplatz():
    d = lies("rundtour-beides-parkplatz")
    assert (d["rundkurs"], d["technik"], d["nachtloipe"]) == (True, "beides", False)
    assert (d["lat"], d["lon"]) == (47.89977, 8.11036)
    assert d["parkplaetze"] == [{"name": "Wanderparkplatz - Bahnhof Hinterzarten", "ort": "Hinterzarten", "entfernung_m": 647}]


@pytest.mark.req("D28", ak=[3])
def test_d28_streckentour_ist_kein_rundkurs_und_nur_klassisch():
    d = lies("streckentour-klassisch")
    assert (d["rundkurs"], d["technik"]) == (False, "klassisch")


@pytest.mark.req("D28", ak=[3])
def test_d28_flutlicht_nur_wenn_die_seite_es_nennt():
    assert lies("flutlicht")["nachtloipe"] is True
    assert lies("skating")["nachtloipe"] is False and lies("skating")["technik"] == "skating"


@pytest.mark.req("D28", ak=[3])
def test_d28_ohne_technikfeld_bleibt_technik_offen():
    assert "technik" not in lies("ohne-technik")


@pytest.mark.req("D28", ak=[3])
def test_d28_stammdaten_datei_deckt_alle_140_loipen():
    inhalt = yaml.safe_load((ROOT / "config/stammdaten/hochschwarzwald.yaml").read_text(encoding="utf-8"))
    loipen = inhalt["quellen"]["hochschwarzwald"]
    assert len(loipen) == 140
    assert all(w["lat"] and w["lon"] and w["rundkurs"] is not None and w["nachtloipe"] is not None for w in loipen.values())
