"""Toiletten an Parkplaetzen aus OpenStreetMap (U47 Anreise, E-29): nur belegte Angaben, bis 500 m."""

from pathlib import Path

import yaml

from loipen import toiletten

ROOT = Path(__file__).resolve().parent.parent
WC = [
    {"osm": "node/1", "lat": 47.6200, "lon": 11.7000, "gebuehr": False, "rollstuhl": "yes"},
    {"osm": "node/2", "lat": 47.6230, "lon": 11.7000, "nur_gaeste": True},
]


def test_naechste_toilette_mit_entfernung_und_angaben():
    t = toiletten.naechste(47.6203, 11.7000, WC)  # ca. 33 m
    assert t["entfernung_m"] == 30
    assert t["gebuehr"] is False and t["rollstuhl"] == "yes"
    assert t["osm"] == "https://www.openstreetmap.org/node/1"


def test_zu_weit_oder_ohne_lage_ist_keine_toilette():
    assert toiletten.naechste(47.6400, 11.7000, WC) is None  # > 500 m
    assert toiletten.naechste(None, None, WC) is None
    assert toiletten.naechste(47.62, 11.70, []) is None


def test_gebuehr_wird_nicht_geschaetzt():
    t = toiletten.naechste(47.6231, 11.7000, WC)
    assert t["nur_gaeste"] is True and "gebuehr" not in t


def test_datei_im_repo_hat_vermerk_und_nur_oeffentliche_toiletten():
    inhalt = yaml.safe_load((ROOT / "config" / "osm-toiletten.yaml").read_text(encoding="utf-8"))
    assert "OpenStreetMap" in inhalt["quelle"] and "ODbL" in inhalt["quelle"]
    assert len(inhalt["toiletten"]) > 900
    assert all(t["osm"].split("/")[0] in ("node", "way", "relation") and "lat" in t and "lon" in t for t in inhalt["toiletten"])
    assert len(toiletten.lade(ROOT / "config")) == len(inhalt["toiletten"])


def test_seitendaten_nennen_toilette_am_parkplatz_nur_wenn_belegt(session):
    """Ende zu Ende mit der echten Konfiguration: jeder gezeigte Parkplatz mit Toilette nennt Entfernung <= 500 m."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from sqlalchemy import select

    from loipen.ablauf import rufe_quelle_ab
    from loipen.generator.daten import baue
    from loipen.konfig import CONFIG_DIR, lade_und_abgleichen
    from loipen.models import Quelle
    from tests.test_loipendetails import fetcher

    lade_und_abgleichen(session)
    for key in ("tannheimer", "chiemgau"):
        q = session.scalar(select(Quelle).where(Quelle.key == key))
        if q:
            rufe_quelle_ab(session, q, fetcher(key))
    daten = baue(session, datetime(2026, 12, 24, 12, tzinfo=ZoneInfo("Europe/Berlin")), CONFIG_DIR)
    parken = [p for r in daten["regionen"].values() for g in r["gebiete"] for l in g["loipen"] for p in l.get("parken") or []]
    mit = [p["toilette"] for p in parken if p.get("toilette")]
    assert parken and mit, "mindestens ein Parkplatz mit Toilette erwartet"
    assert all(10 <= t["entfernung_m"] <= toiletten.TOILETTE_NAH_M for t in mit)
    assert all(t["osm"].startswith("https://www.openstreetmap.org/") for t in mit)
