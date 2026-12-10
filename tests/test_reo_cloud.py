"""P52: Regionalentwicklung Oberland (REO-Cloud, Landkreis Miesbach).

Schnappschuss vom 09.12.2026 (tests/fixtures/regionalentwicklung-oberland/2026-12-09/graphql-langlaufen.json):
echte Antwort der Schnittstelle auf genau die Abfrage des Adapters, vor Saisonbeginn (74 geschlossen, 1 offen).
Mock: keine; die Fehlerfaelle (Fehlermeldung der Schnittstelle, unbekannte Gemeinde) nutzen abgeleitete Antworten.
"""

import json

import pytest

from loipen.adapters.reo_cloud import ReoCloudAdapter, anfrage
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FIXTURES, FixtureFetcher

KEY = "regionalentwicklung-oberland"
DATEI = FIXTURES / KEY / "2026-12-09" / "graphql-langlaufen.json"


def quelle() -> dict:
    return next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == KEY)


def lauf(config=None, fetcher=None):
    q = quelle()
    return ReoCloudAdapter().run(q["base_url"], config or q["config"], fetcher or FixtureFetcher(KEY, q["base_url"]))


@pytest.mark.req("P52", ak=1)
def test_p52_alle_75_loipen_mit_status_laenge_gemeinde():
    r = lauf()
    assert len(r.loipen) == 75 and not r.warnungen and r.vollstaendig
    assert len({d.source_key for d in r.loipen}) == 75
    assert [d.status for d in r.loipen].count(Status.OFFEN) == 1
    assert [d.status for d in r.loipen].count(Status.GESCHLOSSEN) == 74
    offen = next(d for d in r.loipen if d.status == Status.OFFEN)
    assert offen.name == "Großhartpenninger Sportplatzrunde" and offen.gebiet_slug == "holzkirchen"
    assert offen.laenge_km == 8.22 and offen.nachtloipe is True and offen.technik == Technik.BEIDES
    assert offen.schwierigkeit == Schwierigkeit.MITTEL
    assert not [t for d in r.loipen for t in d.unbekannte_begriffe]
    skating = next(d for d in r.loipen if d.name.startswith("Skatingloipe Klamm - Bayerwald 2,6"))
    assert skating.technik == Technik.SKATING and skating.gebiet_slug == "kreuth"


@pytest.mark.req("P52", ak=1)
def test_p52_abfrage_ist_nur_lesend_und_filtert_langlaufen():
    q = anfrage("47802")["query"]
    assert q.startswith("{getActivityListing(") and "mutation" not in q.lower()
    assert "47802" in q and "after:0" in q
    f = FixtureFetcher(KEY, quelle()["base_url"])
    lauf(fetcher=f)
    assert len(f.abgerufen) == 1 and "POST" in f.abgerufen[0]


@pytest.mark.req("P52", ak=2)
def test_p52_gebiete_je_gemeinde_neue_gebiete_vorhanden():
    r = lauf()
    gebiete = {d.gebiet_slug for d in r.loipen}
    assert gebiete == {"bad-wiessee", "gmund", "kreuth", "rottach-egern", "bayrischzell", "fischbachau", "schliersee",
                       "holzkirchen", "otterfing", "valley", "waakirchen", "warngau", "weyarn"}
    bekannt = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    for slug in gebiete:
        assert slug in bekannt, slug
    for slug in ("holzkirchen", "otterfing", "valley", "waakirchen", "warngau", "weyarn"):
        g = bekannt[slug]
        assert g["lat"] and g["lon"] and g["hoehe_m"] and g["region"]
    assert sum(1 for d in r.loipen if d.gebiet_slug == "holzkirchen") == 10
    assert sum(1 for d in r.loipen if d.gebiet_slug == "bayrischzell") == 10


@pytest.mark.req("P52", ak=1)
def test_p52_fehler_der_schnittstelle_gibt_warnung_und_unvollstaendig():
    q = quelle()

    class Fehler(FixtureFetcher):
        def post_json(self, url, body):
            return json.dumps({"errors": [{"message": "Internal server error"}]})

    r = lauf(fetcher=Fehler(KEY, q["base_url"]))
    assert not r.loipen and not r.vollstaendig and any("Fehler" in w for w in r.warnungen)


@pytest.mark.req("P52", ak=2)
def test_p52_unbekannte_gemeinde_gibt_warnung_und_default():
    q = quelle()
    config = {**q["config"], "gebiet_map": {k: v for k, v in q["config"]["gebiet_map"].items() if k != "Valley"}}
    r = lauf(config)
    assert any("Valley" in w for w in r.warnungen)
    assert len(r.loipen) == 75


@pytest.mark.req("P52", ak=3)
def test_p52_quelle_nur_test_und_hosts_in_der_umgebung():
    q = quelle()
    assert q["nutzung"]["erlaubnis"] in ("nur_test", "ausstehend") and q["rang"] == 3
    hosts = set(lade_yaml(CONFIG_DIR / "cloud-umgebung.yaml")["hosts"])
    assert {"www.regionalentwicklung-oberland.de", "datahub.tourismus-kompetenz.de"} <= hosts
    assert DATEI.exists()
