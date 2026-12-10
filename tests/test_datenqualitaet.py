"""Messung echter Werte (D28 AK 5) und Handschicht je Gebiet (D28 AK 6), Plan Datenluecken 10.12.2026."""

import csv
import io
import json
from pathlib import Path

import pytest

from loipen import datenqualitaet as dq
from loipen import loipenfelder

BELEG = {"url": "https://example.org/loipen", "geprueft_am": "2026-12-10"}


def _loipe(**k):
    l = {"id": 1, "name": "L", "status": "offen", "laenge_km": 5.0, "gespurt_km": 5.0, "status_klassisch": "offen",
         "status_skating": "offen", "schwierigkeit": "mittel", "technik": "beides", "rundkurs": True, "nachtloipe": False,
         "parken": [{"name": "P", "lat": 47.0, "lon": 11.0, "gebuehr_text": "kostenlos"}],
         "quelle": {"name": "Quelle A", "url": "https://example.org/a"}}
    l.update(k)
    return l


def _seite(tmp_path: Path, gebiete: dict) -> Path:
    (tmp_path / "daten").mkdir()
    daten = {"region": "r", "gebiete": [{"slug": s, "name": s.title(), "loipen": ls} for s, ls in gebiete.items()]}
    (tmp_path / "daten" / "r.json").write_text(json.dumps(daten), encoding="utf-8")
    index = {"erzeugt": "2026-12-10T08:00+01:00",
             "regionen": [{"slug": "r", "name": "Region R", "datei": "daten/r.json"}]}
    (tmp_path / "daten.json").write_text(json.dumps(index), encoding="utf-8")
    return tmp_path


@pytest.mark.req("D28", ak=[5])
def test_zustaende_echt_keine_angabe_offen_und_nicht_verlangt():
    assert set(dq.zustaende(_loipe()).values()) == {"echt"}
    l = _loipe(schwierigkeit="unbekannt", rundkurs=None, nachtloipe=None, laenge_km=None,
               keine_angabe={"schwierigkeit": BELEG, "nachtloipe": BELEG, "laenge_km": {"url": "https://x"}})
    z = dq.zustaende(l)
    assert z["schwierigkeit"] == z["flutlicht"] == "keine_angabe"
    assert z["laenge"] == "offen"   # ohne Pruefdatum kein Beleg
    assert z["rundkurs"] == "offen"
    # Netz-Zeile: Schwierigkeit und Rundkurs nicht verlangt; ohne Status keine Tageswerte verlangt
    z = dq.zustaende(_loipe(loipennetz=True, schwierigkeit=None, rundkurs=None, status="unbekannt", status_skating=None))
    assert z["schwierigkeit"] is None and z["rundkurs"] is None and z["skating"] is None
    # Parkplatz ohne Gebuehr: Parkplatz echt, Gebuehr offen
    z = dq.zustaende(_loipe(parken=[{"name": "P", "lat": 1, "lon": 2}]))
    assert (z["parkplatz"], z["parkgebuehr"]) == ("echt", "offen")


@pytest.mark.req("D28", ak=[5])
def test_messung_bericht_arbeitsliste_und_verlauf(tmp_path):
    seite = _seite(tmp_path, {
        "gross": [_loipe(schwierigkeit=None, rundkurs=None, keine_angabe={"rundkurs": BELEG}),
                  _loipe(parken=[], quelle={"name": "Quelle B"})],
        "klein": [_loipe(nachtloipe=None)],
        "fertig": [_loipe()],
    })
    m = dq.messe(seite)
    assert m["loipen"] == 4
    # fehlend = keine_angabe + offen: gross 2 + 2 (Parkplatz, Gebuehr), klein 1
    assert dq.fehlend(m["felder"]) == 5
    assert m["felder"]["rundkurs"] == {"echt": 3, "keine_angabe": 1, "offen": 0}
    assert dq.anteil(m["felder"], "rundkurs") == 0.75
    assert dq.bis_schwelle(m["felder"], "parkplatz") == 1   # 95 % von 4 = 3,8 -> 4 echte, 3 vorhanden
    assert dq.bis_schwelle(m["felder"], "rundkurs") == 0     # 70 % erreicht
    assert m["je_quelle"]["Quelle B"]["loipen"] == 1

    liste = list(csv.DictReader(io.StringIO(dq.arbeitsliste_csv(m))))
    assert [z["gebiet"] for z in liste] == ["gross", "klein"]   # "fertig" ohne Luecke fehlt
    assert liste[0]["fehlend"] == "4" and liste[0]["davon_keine_angabe"] == "1" and liste[-1]["anteil_kumuliert"] == "100.0"

    text = dq.bericht(m, "2026-12-10", {"fehlend": "9"})
    assert "Fehlende echte Werte: 5** (Vortag 9)" in text
    assert "| Rundkurs | 3 | 1 | 0 | 75 % | 70 % | erreicht |" in text

    v = dq.verlauf_fortschreiben("", dq.verlauf_zeile(m, "2026-12-09"))
    v = dq.verlauf_fortschreiben(v, dq.verlauf_zeile(m, "2026-12-10"))
    v = dq.verlauf_fortschreiben(v, dq.verlauf_zeile(m, "2026-12-10"))   # gleicher Tag ersetzt
    zeilen = list(csv.DictReader(io.StringIO(v)))
    assert [z["datum"] for z in zeilen] == ["2026-12-09", "2026-12-10"]
    assert zeilen[-1]["fehlend"] == "5" and zeilen[-1]["echt_rundkurs"] == "75.0"


@pytest.mark.req("D28", ak=[6])
def test_handschicht_je_gebiet(tmp_path):
    verz = tmp_path / "loipenfelder" / "gebiete"
    verz.mkdir(parents=True)
    (verz / "bergdorf.yaml").write_text(
        "gebiet: {technik: beides, url: 'https://example.org/g', geprueft_am: '2026-12-10'}\n"
        "quellen:\n  q:\n    k1: {schwierigkeit: leicht, url: 'https://example.org/k1', geprueft_am: '2026-12-10'}\n",
        encoding="utf-8")
    (tmp_path / "loipenfelder" / "alt.yaml").write_text(
        "quellen:\n  q:\n    k2: {rundkurs: true, url: 'https://example.org/k2', geprueft_am: '2026-12-10'}\n", encoding="utf-8")
    hand = loipenfelder.lade(tmp_path)
    assert hand[("gebiete", "bergdorf")]["technik"] == "beides"
    d = {"technik": "unbekannt", "schwierigkeit": "unbekannt", "rundkurs": None}
    loipenfelder.ergaenze(d, "q", "k1", None, hand, gebiet_slug="bergdorf")
    assert (d["technik"], d["schwierigkeit"]) == ("beides", "leicht")
    assert ("q", "k2") in hand   # Datei je Region gilt weiter


@pytest.mark.req("D28", ak=[6])
def test_gebietsdatei_parkplaetze_als_liste(tmp_path):
    from loipen.konfig import parkplaetze_ueberlagern

    verz = tmp_path / "loipenfelder" / "gebiete"
    verz.mkdir(parents=True)
    (verz / "bergdorf.yaml").write_text(
        "parkplaetze:\n  - {name: Talparkplatz, gebuehr_text: kostenlos, url: 'https://example.org/p', geprueft_am: '2026-12-10'}\n",
        encoding="utf-8")
    gebiete = {"gebiete": [{"slug": "bergdorf", "parkplaetze": [{"name": "Talparkplatz", "lat": 47.0, "lon": 11.0}]}]}
    parkplaetze_ueberlagern(gebiete, tmp_path)
    assert gebiete["gebiete"][0]["parkplaetze"][0]["gebuehr_text"] == "kostenlos"


def test_alte_regionsdateien_sind_aufgeteilt():
    """Seit 10.12.2026 je Gebiet; neue Handangaben gehoeren nach config/loipenfelder/gebiete/."""
    verz = Path(__file__).resolve().parent.parent / "config" / "loipenfelder"
    assert sorted(p.name for p in verz.glob("*.yaml")) in ([], ["mithilfe-stefan.yaml"])
    assert len(list((verz / "gebiete").glob("*.yaml"))) >= 40
