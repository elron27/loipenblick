"""P85: Loipennetze im Alpenraum aus OpenStreetMap (scripts/osm_netze_alpen.py). Echte Daten vom 24.12.2026, kein Abruf."""

import importlib.util
import json

import pytest

from loipen import osmstrecke
from loipen.adapters.handloipen import HandloipenAdapter
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Status
from loipen.osm import km

ROOT = CONFIG_DIR.parent
KEY = "osm-lage-alpen"
# Netze, an denen inzwischen eine Testquelle den Zustand meldet: Netz -> (Gebiet, Quelle). Wird die Quelle oeffentlich,
# schlaegt der Test an: Netz aus docs/inventur/alpen.json streichen.
BIS_FREIGABE = {"osm-gais": ("gais", "gais"), "osm-obertauern": ("obertauern", "lungau"),
                "osm-schoenfeld": ("schoenfeld-thomatal", "lungau"), "osm-weisspriach": ("mariapfarr", "lungau"),
                "osm-zell-am-see-kaprun": ("zell-am-see-kaprun", "zell-am-see-kaprun")}


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == KEY)


def netze() -> list[dict]:
    return json.loads((ROOT / "docs" / "inventur" / "alpen.json").read_text(encoding="utf-8"))["netze"]


def loipen():
    q = quelle()
    return HandloipenAdapter().run(q["base_url"], q["config"], None).loipen


def _abstand(p, linien) -> float:
    return min(km(p, tuple(x)) for linie in linien for x in linie)


@pytest.mark.req("P85", ak=1)
def test_p85_jedes_netz_hat_gebiet_loipe_und_strecke():
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    strecken = {k: e for (q, k), e in osmstrecke.lade(CONFIG_DIR).items() if q == KEY}
    alle = loipen()
    assert len(alle) == 91 and {d.source_key for d in alle} == set(strecken) == {n["slug"] for n in netze()}
    for d in alle:
        g, linien = gebiete[d.gebiet_slug], strecken[d.source_key]["linien"]
        assert 2.5 <= d.laenge_km < 60 and 400 < g["hoehe_m"] < 2200, d.name
        assert _abstand((d.lat, d.lon), linien) < 0.1 and _abstand((g["lat"], g["lon"]), linien) < 0.5, d.name
        assert d.rundkurs is not False  # "kein Rundkurs" laesst sich aus einzelnen Wegen nicht belegen


@pytest.mark.req("P85", ak=2)
def test_p85_zustand_immer_unbekannt_mit_herkunft():
    assert {d.status for d in loipen()} == {Status.UNBEKANNT}
    assert all("OpenStreetMap" in d.hinweis and "openstreetmap.org" in d.source_url for d in loipen())


@pytest.mark.req("P85", ak=3)
def test_p85_oeffentlich_mit_lizenzhinweis_und_kein_netz_an_einer_bekannten_loipe():
    q = quelle()
    assert q["nutzung"]["erlaubnis"] == "ausstehend" and "ODbL" in q["nutzung"]["hinweis"]
    eigene = {n["slug"] for n in netze()}
    strecken = osmstrecke.lade(CONFIG_DIR)
    punkte = [(g["lat"], g["lon"], g["slug"]) for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]
              if g.get("lat") and g["slug"] not in eigene]
    for slug in eigene:
        linien = strecken[KEY, slug]["linien"]
        nah = [p[2] for p in punkte if abs(p[0] - linien[0][0][0]) < 0.5 and _abstand(p[:2], linien) < 1.0]
        assert nah == [BIS_FREIGABE[slug][0]] if slug in BIS_FREIGABE else not nah, (slug, nah)
    erlaubnis = {x["key"]: x.get("nutzung", {}).get("erlaubnis") for x in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}
    assert {erlaubnis[k] for _, k in BIS_FREIGABE.values()} == {"nur_test"}


@pytest.mark.req("P85", ak=1)
def test_p85_konfiguration_entspricht_der_inventur():
    spec = importlib.util.spec_from_file_location("osm_netze_alpen", ROOT / "scripts" / "osm_netze_alpen.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    for datei, zeile in (("gebiete.yaml", modul.gebiet), ("sources.yaml", modul.loipe)):
        text = (CONFIG_DIR / datei).read_text(encoding="utf-8")
        assert text.count(modul.BEGINN) == 1 and all(zeile(n) in text for n in netze()), datei
        block = text[text.index(modul.BEGINN):text.index(modul.ENDE) + len(modul.ENDE) + 1]
        inhalt = block.removeprefix(modul.BEGINN + "\n").removesuffix(modul.ENDE + "\n")
        assert modul.einsetzen(text, inhalt, "# OSM-GEBIETE-BEGINN\n" if datei == "gebiete.yaml" else "# OSM-LAGE-BEGINN\n") == text
