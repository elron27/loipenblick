"""Seite /entstehung/ (B17 AK 15): welche Gebiete nach und nach dazukamen."""

import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from loipen import generator
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.generator.entstehung import BREITE, HOEHE, baue_entstehung, punkt
from scripts.gebiete_seit import erste_tage, slugs
from tests.helpers import lade_alle_fixtures

JETZT = datetime(2026, 11, 9, 8, 0, tzinfo=ZoneInfo("Europe/Berlin"))
GEBIETE = "regionen:\n  - slug: nord\ngebiete:\n{}\nquellen:\n  - slug: keins\n"


def _stand(*namen: str) -> str:
    return GEBIETE.format("\n".join(f"  - slug: {n}\n    name: X" for n in namen))


def _gebiet(slug: str, loipen: int = 1, **mehr) -> dict:
    return {"slug": slug, "name": slug.title(), "lat": 47.7, "lon": 11.8, "loipen": [{}] * loipen, **mehr}


def _daten(**regionen: list[dict]) -> dict:
    return {"regionen": {n: {"region": {"name": n.title(), "land": "DE", "bundesland": "Bayern"}, "gebiete": g}
                         for n, g in regionen.items()}}


def _baue(daten: dict, seit: dict, etappen: list | None = None) -> dict | None:
    return baue_entstehung(daten, seit, etappen or [], {s: f"{s}/" for s in seit})


@pytest.mark.req("B17", ak=15)
def test_erster_tag_aus_der_historie():
    assert slugs(_stand("a", "b")) == ["a", "b"]  # weder Regionen noch andere Abschnitte
    seit = erste_tage([("2026-11-09T10:00:00+01:00", _stand("a", "weg", "osm-boehmerwald-schoeneben")),
                       ("2026-11-12T23:30:00+00:00", _stand("a", "b", "osm-boehmerwald-schoeneben")),
                       ("2026-11-20T10:00:00+01:00", _stand("a", "b", "boehmerwald-schoeneben"))])
    assert seit == {"a": "2026-11-09", "b": "2026-11-13",  # Tag in Deutschland
                    "boehmerwald-schoeneben": "2026-11-09"}  # nur umbenannt


@pytest.mark.req("B17", ak=15)
def test_nur_oeffentliche_gebiete_mit_loipen():
    seit = {"a": "2026-11-09", "b": "2026-11-12", "test": "2026-11-12", "leer": "2026-11-12", "ohne-ort": "2026-11-12"}
    e = _baue(_daten(nord=[_gebiet("a"), _gebiet("b"), _gebiet("test", nur_test=True), _gebiet("leer", 0),
                           _gebiet("ohne-ort") | {"lat": None}, _gebiet("ohne-tag")]), seit)
    assert [z[0] for z in e["json"]["G"]] == ["A", "B"]
    assert (e["anfang"], e["anzahl"], e["tage"]) == (1, 2, 3)


@pytest.mark.req("B17", ak=15)
def test_ohne_verlauf_keine_seite():
    assert _baue(_daten(nord=[_gebiet("a")]), {}) is None
    assert _baue(_daten(nord=[_gebiet("a"), _gebiet("b")]), {"a": "2026-11-09", "b": "2026-11-09"}) is None


@pytest.mark.req("B17", ak=15)
def test_etappen_von_hand_und_danach_je_woche():
    seit = {"a": "2026-11-09", "b": "2026-12-28", "c": "2026-12-30", "d": "2027-01-05"}
    e = _baue(_daten(nord=[_gebiet("a"), _gebiet("b")], sued=[_gebiet("c"), _gebiet("d")]), seit,
              [{"von": "2026-11-09", "bis": "2026-11-09", "titel": "Anfang"}, {"von": "2026-11-20", "bis": "2026-11-20", "titel": "Leer"}])
    assert [s[2] for s in e["json"]["S"]] == ["Anfang", "Nord und Sued", "Sued"]
    assert [z[5] for z in e["json"]["G"]] == [0, 1, 1, 2]


@pytest.mark.req("B17", ak=15)
def test_konfiguration_passt_zu_karte_und_gebieten():
    seit = lade_yaml(CONFIG_DIR / "gebiete-seit.yaml")
    tage = [str(t) for t in seit.values()]
    assert min(tage) == "2026-11-09"
    vorher = ""
    for e in lade_yaml(CONFIG_DIR / "entstehung.yaml")["etappen"]:
        assert vorher < str(e["von"]) <= str(e["bis"])  # aufsteigend, ohne Ueberschneidung
        vorher = str(e["bis"])
    karte = (generator.STATIC / "entstehung" / "karte-hell.svg").read_text(encoding="utf-8")
    assert f'viewBox="0 0 {BREITE} {HOEHE}"' in karte  # Karte und Punkte haben denselben Ausschnitt
    x, y = punkt(47.71, 11.76)  # Tegernsee
    assert 520 < x < 535 and 600 < y < 625


@pytest.mark.req("B17", ak=15)
def test_seite_im_generator(session, tmp_path):
    lade_alle_fixtures(session, JETZT)
    site = tmp_path / "site"
    generator.erzeuge(session, site, JETZT, oeffentlich=True, basis_url="https://loipen-blick.de")
    h = (site / "entstehung" / "index.html").read_text(encoding="utf-8")
    daten = json.loads(re.search(r'id="ent-daten">(.*?)</script>', h, re.S).group(1))
    regionen = [json.loads((site / r["datei"]).read_text(encoding="utf-8"))
                for r in json.loads((site / "daten.json").read_text(encoding="utf-8"))["regionen"]]
    sichtbar = {g["name"] for r in regionen for g in r["gebiete"] if g["loipen"] and not g.get("nur_test")}
    assert daten["G"] and {z[0] for z in daten["G"]} <= sichtbar
    assert all((site / z[7] / "index.html").is_file() for z in daten["G"])  # jeder Link fuehrt irgendwohin
    assert "https://loipen-blick.de/entstehung/" in (site / "sitemap.xml").read_text(encoding="utf-8")
    for seite in ("index.html", "entdecken/index.html", "impressum.html"):
        assert 'href="entstehung/"' in (site / seite).read_text(encoding="utf-8")

    leer = tmp_path / "leer"
    leer.mkdir()
    generator.erzeuge(session, site, JETZT, oeffentlich=True, basis_url="https://loipen-blick.de", config_dir=leer)
    assert not (site / "entstehung" / "index.html").exists()
    for seite in ("index.html", "impressum.html"):
        assert "entstehung/" not in (site / seite).read_text(encoding="utf-8")
