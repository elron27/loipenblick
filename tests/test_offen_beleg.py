"""Schutz gegen "gruen ohne Beleg" (Muensingen, 11.12.2026): Jede Quelle muss erklaeren, wie sie "offen" belegt."""

import pytest

from loipen.konfig import CONFIG_DIR, lade_yaml

ERLAUBT = {"pflicht", "quelle_belegt"}
# Quellen vor dem 11.12.2026: noch nicht geprueft. Die Liste darf nur kleiner werden; neue Quellen gehoeren nicht hinein.
ALTBESTAND = set(open(__file__.replace("test_offen_beleg.py", "offen_beleg_altbestand.txt")).read().split())


def _quellen():
    return lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]


@pytest.mark.req("P53", ak=5)
def test_jede_quelle_erklaert_offen_beleg_oder_steht_im_altbestand():
    fehlt = [q["key"] for q in _quellen() if (q.get("config") or {}).get("offen_beleg") not in ERLAUBT and q["key"] not in ALTBESTAND]
    assert not fehlt, (
        f"Quellen ohne config.offen_beleg: {fehlt}. Neue Quellen: 'pflicht' (offen nur mit Stand <= 7 Tage, gespurten km oder "
        "Schneehoehe) oder 'quelle_belegt' (Quelle nennt Stand/Messwert je Loipe, durch Fixture-Test belegt) eintragen. AGENT.md Abschnitt 9."
    )


@pytest.mark.req("P53", ak=5)
def test_altbestand_enthaelt_nur_vorhandene_quellen_ohne_erklaerung():
    q = {x["key"]: x for x in _quellen()}
    assert not [k for k in ALTBESTAND if k not in q], "Altbestand nennt Quellen, die es nicht mehr gibt"
    assert not [k for k in ALTBESTAND if (q[k].get("config") or {}).get("offen_beleg") in ERLAUBT], "bereits erklaert: aus der Liste streichen"


@pytest.mark.req("P53", ak=5)
@pytest.mark.parametrize("key", ["salzburger-sportwelt", "hochkoenig", "saalachtal", "lungau", "zell-am-see-kaprun"])
def test_gepflegte_listen_mit_offen_und_zu_gemischt_gelten_als_belegt(key):
    """26.12.2026: Betreiber melden offen UND zu je Loipe (z. B. Obertauern Weltcuploipe "Geöffnet"); AGENT.md 9.2."""
    q = next(x for x in _quellen() if x["key"] == key)
    assert q["config"]["offen_beleg"] == "quelle_belegt"
