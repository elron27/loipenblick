"""D28 AK 12: fehlende Lage und fehlender Streckenverlauf bei vorhandenen Loipen fuellen (keine neuen Loipen)."""

import gzip
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml
from sqlalchemy import select

from loipen import generator, osmstrecke
from loipen.details import lade_stammdaten
from loipen.lage_seite import start_von_seite
from loipen.models import Gebiet, Loipe, Quelle, Region
from scripts.lage_luecken import passt, suchname, wahl

FIX = Path(__file__).parent / "fixtures" / "lage-seiten"
JETZT = datetime(2026, 12, 24, 12, 0, tzinfo=ZoneInfo("Europe/Berlin"))


def seite(name: str) -> str:
    return gzip.decompress((FIX / f"{name}.html.gz").read_bytes()).decode("utf-8")


@pytest.mark.req("D28", ak=12)
@pytest.mark.parametrize("name, erwartet", [
    ("lenggries-fall-vorderriss", (47.57182, 11.53267)),     # JSON-LD geo
    ("kitzbuehel-loipe-itter", (47.46966, 12.14424)),         # data-lat/data-lng am Kartenelement
    ("oberstdorf-faistenoy-birgsau", (47.4064, 10.27683)),    # JSON-LD geo vor weiteren Punkten im Text
])
def test_start_von_betreiberseite(name, erwartet):
    assert start_von_seite(seite(name)) == erwartet


@pytest.mark.req("D28", ak=12)
def test_mehrere_orte_auf_einer_seite_sind_kein_beleg():
    html = '<script type="application/ld+json">{"geo":{"latitude":47.1,"longitude":11.1}}</script>' \
           '<script type="application/ld+json">{"geo":{"latitude":47.2,"longitude":11.3}}</script>'
    assert start_von_seite(html) is None
    gleich = html.replace("47.2", "47.1001").replace("11.3", "11.1001")
    assert start_von_seite(gleich) == (47.1, 11.1)
    assert start_von_seite("<p>keine Koordinate</p>") is None


@pytest.mark.req("D28", ak=12)
def test_suchname_und_zuordnung_nur_bei_passendem_namen_ort_und_laenge():
    assert suchname("Kleine Runde Hundham (3,5 km) [kl] Skating") == "Kleine Runde Hundham"
    z = {"name": "Kleine Runde Hundham", "gebiet_name": "Fischbachau", "gebiet_lat": 47.72, "gebiet_lon": 11.95,
         "laenge_km": 3.5}
    nah = {"id": "relation/1", "namen": ["Kleine Runde Hundham"], "linien": [[[47.72, 11.95], [47.73, 11.96]]], "laenge_km": 3.6}
    weit = {**nah, "id": "relation/2", "linien": [[[46.0, 8.0], [46.01, 8.01]]]}
    lang = {**nah, "id": "relation/3", "laenge_km": 12.0}
    andere = {**nah, "id": "relation/4", "namen": ["Grosse Runde Elbach"]}
    assert passt(z, nah) == 1.0
    assert passt({**z, "name": "Kleine Runde Hundham 2"}, {**nah, "namen": ["Kleine Runde Hundham 1"]}) is None  # Nummern
    assert passt({**z, "name": "34 Kleine Runde Hundham"}, nah) == 1.0  # Nummerierung der Quelle ist kein Widerspruch
    assert passt(z, weit) is None and passt(z, lang) is None and passt(z, andere) is None
    mit_start = {**z, "lat": 47.80, "lon": 11.95}  # bekannter Start 9 km von der Route: nicht zuordnen
    assert passt(mit_start, nah) is None
    assert passt({**z, "lat": 47.721, "lon": 11.951}, nah) == 1.0
    assert wahl(z, [weit, lang, andere, nah])["id"] == "relation/1"
    assert wahl(z, [weit, lang, andere]) is None


def _gebiet(session):
    region = Region(slug="testtal", name="Testtal", land="DE", bundesland="Bayern")
    session.add(region)
    session.flush()
    g = Gebiet(slug="testdorf", name="Testdorf", region_id=region.id, tourist_url="https://example.org", lat=47.5, lon=11.5)
    q = Quelle(key="portal", name="Testportal", base_url="https://example.org", adapter="x", enabled=True, config={"rang": 1})
    session.add_all([g, q])
    session.flush()
    for key in ("a", "b"):
        session.add(Loipe(quelle_id=q.id, gebiet_id=g.id, source_key=key, name="Loipe " + key, source_url="https://example.org/" + key))
    session.flush()
    session.expire_all()


def _loipen(pfad: Path) -> dict:
    index = json.loads((pfad / "daten.json").read_text(encoding="utf-8"))
    r = next(r for r in index["regionen"] if r["slug"] == "testtal")
    daten = json.loads((pfad / r["datei"]).read_text(encoding="utf-8"))
    strecken = json.loads((pfad / r["strecken"]).read_text(encoding="utf-8")) if r.get("strecken") else {}
    return {l["name"]: (l, strecken.get(str(l["id"]))) for g in daten["gebiete"] for l in g["loipen"]}


@pytest.mark.req("D28", ak=12)
def test_osm_strecke_mit_namen_gibt_start_und_name(session, tmp_path):
    _gebiet(session)
    konf = tmp_path / "config"
    (konf / "stammdaten").mkdir(parents=True)
    (konf / "stammdaten" / osmstrecke.DATEI).write_text(json.dumps({"strecken": {"portal": {"a": {
        "linien": [[[47.6, 11.6], [47.61, 11.61]]], "osm": ["relation/5"], "laenge_km": 1.4, "name": "Rund um den See",
        "geprueft_am": "2026-12-24"}}}}), encoding="utf-8")
    generator.erzeuge(session, tmp_path / "site", JETZT, config_dir=konf)
    a, strecke = _loipen(tmp_path / "site")["Loipe a"]
    assert (a["lat"], a["lon"]) == (47.6, 11.6) and a["lage_von"] == "OpenStreetMap"
    assert a["strecke_osm"]["name"] == "Rund um den See" and strecke
    b, _ = _loipen(tmp_path / "site")["Loipe b"]
    assert b["lat"] is None


@pytest.mark.req("D28", ak=12)
def test_loipe_it_lage_nur_auf_der_testseite(session, tmp_path):
    _gebiet(session)
    konf = tmp_path / "config"
    (konf / "lage-loipe-it").mkdir(parents=True)
    (konf / "stammdaten").mkdir()
    (konf / "lage-loipe-it" / "lage.yaml").write_text(yaml.safe_dump({"quellen": {"portal": {"a": {
        "lat": 47.55, "lon": 11.55, "url": "https://loipe.it/de/trails/1", "geprueft_am": "2026-12-24"}}}}), encoding="utf-8")
    lade_stammdaten(session, konf / "stammdaten")  # der Loader darf die Lage nicht in die Datenbank schreiben
    session.expire_all()
    assert session.scalars(select(Loipe).where(Loipe.lat.is_not(None))).first() is None
    generator.erzeuge(session, tmp_path / "test", JETZT, config_dir=konf)
    generator.erzeuge(session, tmp_path / "oeffentlich", JETZT, config_dir=konf, oeffentlich=True)
    test, _ = _loipen(tmp_path / "test")["Loipe a"]
    assert (test["lat"], test["lon"]) == (47.55, 11.55) and test["lage_von"] == "loipe.it (nur Test)"
    oeff, _ = _loipen(tmp_path / "oeffentlich")["Loipe a"]
    assert oeff["lat"] is None and oeff.get("lage_von") is None
    assert "loipe.it" not in json.dumps(oeff)


@pytest.mark.req("D28", ak=12)
def test_bereinige_laesst_eine_route_nur_der_besten_loipe(tmp_path, monkeypatch):
    import scripts.lage_luecken as ll

    def zeile(key, name, laenge):
        return {"quelle_key": "q", "source_key": key, "name": name, "gebiet_name": "Ort", "gebiet_lat": 47.0, "gebiet_lon": 11.0,
                "lat": None, "lon": None, "laenge_km": laenge, "hat_strecke": False}

    zeilen = [zeile("a", "Ort Schleife Arzbach", 15.0), zeile("b", "Ort Schleife", 9.3),
              zeile("c", "Ort Hochmoorloipe Classic", 5.0), zeile("d", "Ort Hochmoorloipe Skating", 5.0)]
    luecken = tmp_path / "l.json"
    luecken.write_text(json.dumps(zeilen), encoding="utf-8")
    linien = [[[47.0, 11.0], [47.01, 11.01]]]
    ziel = tmp_path / "config" / "stammdaten" / osmstrecke.DATEI
    ziel.parent.mkdir(parents=True)
    eintrag = lambda name, km, osm_id: {"linien": linien, "osm": [osm_id], "laenge_km": km, "name": name, "geprueft_am": "x"}  # noqa: E731
    ziel.write_text(json.dumps({"strecken": {"q": {
        "a": eintrag("Ort Schleife Arzbach", 14.6, "relation/1"), "b": eintrag("Ort Schleife Arzbach", 14.6, "relation/1"),
        "c": eintrag("Ort Hochmoorloipe", 5.2, "relation/2"), "d": eintrag("Ort Hochmoorloipe", 5.2, "relation/2")}}}), encoding="utf-8")
    monkeypatch.setattr(ll, "ROOT", tmp_path)
    class Args:  # noqa: E301
        pass
    Args.luecken = str(luecken)
    ll.bereinige_schritt(Args)
    rest = json.loads(ziel.read_text(encoding="utf-8"))["strecken"]["q"]
    assert set(rest) == {"a", "c", "d"}  # b: Route gehoert zu "Arzbach"; Classic/Skating derselben Loipe teilen sich eine Route


@pytest.mark.req("D28", ak=12)
def test_koordinate_aus_loipe_it_seite():
    from loipen.lage_loipe_it import koordinate_aus_seite

    assert koordinate_aus_seite(seite("loipe-it-trail-8799")) == (50.49710, 11.23076)
    assert koordinate_aus_seite("<p>nichts</p>") is None
