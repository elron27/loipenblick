"""Karte der Loipen auf der Gebietsseite (B17 AK 16)."""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen import generator
from loipen.generator import gebietskarte
from tests.helpers import lade_alle_fixtures

JETZT = datetime(2026, 12, 10, 8, 0, tzinfo=ZoneInfo("Europe/Berlin"))
KACHELN = {"url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png", "attribution": "© OpenStreetMap-Mitwirkende", "fremd": True}
G = {"name": "Testtal", "parkplaetze": [{"name": "P1", "lat": 47.001, "lon": 12.001}],
     "loipen": [{"id": 1, "status": "offen"}, {"id": 2, "status": "unbekannt"}, {"id": 3, "status": "geschlossen"}]}
STRECKEN = {"1": [[47.0, 12.0], [47.01, 12.02]],
            "2": [[[47.0, 12.0], [47.0, 12.03]], [[47.005, 12.0], [47.005, 12.01]]]}


@pytest.mark.req("B17", ak=[16])
def test_karte_strecken_nummern_parkplatz_und_kacheln():
    k = gebietskarte.baue(G, STRECKEN, KACHELN, {1: 1, 2: 2, 3: 3}, "#/gebiet/testtal")
    assert k["svg"].count("<path") == 7  # 3 Linien je Rand + Strich, dazu der Massstab
    assert k["svg"].count(">1</text>") == 1 and k["svg"].count(">2</text>") == 1  # eine Nummer je Loipe
    assert ">3</text>" not in k["svg"]  # Loipe 3 hat keinen Verlauf
    assert k["parken"] and ">P</text>" in k["svg"]
    assert [x[0] for x in k["legende"]] == ["offen", "unbekannt"]
    assert "stroke-dasharray" in k["svg"]  # unbekannt gestrichelt
    bilder = re.findall(r'src="(https://tile\.openstreetmap\.org/(\d+)/(\d+)/(\d+)\.png)"', k["bilder"])
    assert 1 <= len(bilder) <= gebietskarte.MAX_KACHELN
    assert 'loading="lazy"' in k["bilder"]
    assert k["attribution"] == "© OpenStreetMap-Mitwirkende"


@pytest.mark.req("B17", ak=[16])
def test_karte_ohne_fremdserver_und_ohne_verlauf():
    k = gebietskarte.baue(G, STRECKEN, {**KACHELN, "fremd": False}, {1: 1, 2: 2}, "#/gebiet/testtal")
    assert k["bilder"] == "" and not k["mit_kacheln"] and k["attribution"] is None and k["svg"]
    assert gebietskarte.baue(G, {}, KACHELN, {}, "#") is None
    assert gebietskarte.baue({"name": "x", "loipen": [{"id": 1, "status": "offen"}]}, {"1": [[47, 12]]}, KACHELN, {}, "#") is None


@pytest.mark.req("B17", ak=[16])
def test_karte_kleine_runde_bleibt_ueber_zwei_kilometer_breit():
    kurz = {"1": [[47.0, 12.0], [47.0005, 12.0005]]}
    k = gebietskarte.baue(G, kurz, KACHELN, {1: 1}, "#")
    assert k["bilder"].count("<img") <= gebietskarte.MAX_KACHELN
    assert "2 km" in k["svg"] or "1 km" in k["svg"] or "0,5 km" in k["svg"]


@pytest.mark.req("B17", ak=[16])
def test_karte_nummern_und_parkplaetze_liegen_nicht_uebereinander():
    viele = {"name": "Viel", "parkplaetze": [{"name": f"P{i}", "lat": 47.0 + i * 1e-5, "lon": 12.0} for i in range(5)],
             "loipen": [{"id": i, "status": "offen"} for i in range(1, 41)]}
    st = {str(i): [[47.0 + i * 1e-4, 12.0], [47.0 + i * 1e-4, 12.02]] for i in range(1, 41)}  # 40 dicht liegende Loipen
    k = gebietskarte.baue(viele, st, KACHELN, {i: i for i in range(1, 41)}, "#")
    punkte = [(float(a), float(b)) for a, b in re.findall(r'<circle cx="(\d+)" cy="(\d+)" r="14"', k["svg"])]
    punkte += [(float(a) + 13, float(b) + 13) for a, b in re.findall(r'<rect x="(-?\d+)" y="(-?\d+)" width="26"', k["svg"])]
    assert punkte and k["svg"].count(">P</text>") == 1
    for i, (x, y) in enumerate(punkte):
        assert all(((x - a) ** 2 + (y - b) ** 2) ** .5 >= gebietskarte.ABSTAND - 1 for a, b in punkte[i + 1:])


@pytest.fixture
def seite(session, tmp_path):
    lade_alle_fixtures(session, JETZT)
    def bau(kacheln=None):
        ziel = tmp_path / ("a" if kacheln is None else "b")
        generator.erzeuge(session, ziel, JETZT, oeffentlich=True, basis_url="https://loipen-blick.de", kacheln=kacheln)
        return (ziel / "bayrischzell" / "index.html").read_text(encoding="utf-8")
    return bau


@pytest.mark.req("B17", ak=[16])
def test_gebietsseite_hat_karte_ohne_javascript_und_nummern_in_der_liste(seite):
    h = seite()
    assert '<figure class="gkarte">' in h and "<script src" not in h
    srcs = re.findall(r'<img src="([^"]+)"', h)
    assert srcs and all(re.match(r"https://tile\.openstreetmap\.org/\d+/\d+/\d+\.png$", x) for x in srcs)
    assert re.search(r'<span class="n"><span class="z">1</span>', h)
    assert re.search(r"img-src 'self' data: https://tile\.openstreetmap\.org[;\s]", h)  # CSP erlaubt die Kacheln
    assert "Größer in der Live-Ansicht" in h


@pytest.mark.req("B17", ak=[16])
def test_gebietsseite_ohne_fremdkacheln_laedt_nichts_von_fremden_servern(seite):
    h = seite({"url": KACHELN["url"], "attribution": "x", "fremd": False})
    assert '<figure class="gkarte">' in h and not re.search(r"<img src=\"https?://", h)
