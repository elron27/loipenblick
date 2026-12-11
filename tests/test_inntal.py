"""Oberaudorf (Schneebericht-Tabelle) und Kiefersfelden (Freitext) mit Schnappschuessen vom 11.12.2026 (nur Test).

Beide Seiten weisen automatische Abrufe mit HTTP 420 ab; Stefan hat sie im Browser gespeichert
(tests/fixtures/oberaudorf|kiefersfelden-tourismus/2026-12-11/). Am 11.12. stand in der Tabelle ueberall "-";
Kiefersfelden nennt "geschlossen bis zur Saison 2026/27" mit Stand 12.03.2026.
"""
from datetime import datetime

import pytest

from loipen.adapters import ADAPTERS, inntal
from loipen.adapters.normalisierung import BERLIN
from loipen.models import Status
from tests.helpers import FixtureFetcher
from tests.test_lokale_quellen import quelle

STAND = "2026-12-11"


def lauf(key, abruf=True):
    q = quelle(key)
    cfg = {**q["config"], "abruf": abruf}
    return ADAPTERS["inntal"].run(q["base_url"], cfg, FixtureFetcher(key, q["base_url"], stand=STAND))


@pytest.mark.req("P1", ak=1)
def test_oberaudorf_tabelle_alle_loipen_noch_ohne_meldung():
    r = lauf("oberaudorf")
    assert r.warnungen == [] and len(r.loipen) == 6
    assert {d.status for d in r.loipen} == {Status.UNBEKANNT}  # Tabelle zeigt am 11.12. nur "–"
    assert all(d.source_url.endswith("/tipps/schneebericht/") for d in r.loipen)
    assert all(d.gespurt_gesamt_km is None and not d.unbekannte_begriffe for d in r.loipen)


@pytest.mark.req("P1", ak=1)
def test_oberaudorf_tabellenzeilen_werden_zugeordnet():
    from parsel import Selector
    zeilen = inntal.tabelle(Selector(FixtureFetcher("oberaudorf", "https://x", stand=STAND).get("https://x/tipps/schneebericht/")))
    assert list(zeilen) == ["Dorfloipe Oberaudorf", "Dorfloipe Niederaudorf", "Thalloipe Oberaudorf",
                            "Sportplatzloipe Oberaudorf", "Loipen am Tatzelwurm", "Loipe Mühlau Kiefersfelden",
                            "Loipe Laiming Kiefersfelden"]
    # mit Werten: Zustand und gespurte km werden uebernommen, beide Tatzelwurm-Loipen teilen die Zeile
    html = ("<table><tr><th>LOIPE</th><th>gespurt</th><th>Zustand</th></tr>"
            "<tr><th>Loipen am Tatzelwurm</th><td>1 km</td><td>geschlossen</td></tr></table>")

    class F:
        def get(self, url):
            return html
    q = quelle("oberaudorf")
    r = ADAPTERS["inntal"].run(q["base_url"], {**q["config"], "abruf": True}, F())
    tat = [d for d in r.loipen if d.source_key.startswith("tatzelwurm")]
    assert len(tat) == 2 and {d.status for d in tat} == {Status.GESCHLOSSEN} and {d.gespurt_gesamt_km for d in tat} == {1.0}


@pytest.mark.req("P1", ak=1)
def test_kiefersfelden_alter_text_bleibt_hinweis_ohne_status(monkeypatch):
    monkeypatch.setattr(inntal, "jetzt", lambda: datetime(2026, 12, 11, 9, 0, tzinfo=BERLIN))
    r = lauf("kiefersfelden-tourismus")
    assert r.warnungen == [] and len(r.loipen) == 2
    for d in r.loipen:
        assert d.status == Status.UNBEKANNT  # Stand 12.03. ist im Dezember zu alt
        assert "geschlossen bis zur Saison 2026/27" in d.hinweis and "Stand 12.03.2026" in d.hinweis
        assert d.quelle_aktualisiert_at == datetime(2026, 3, 12, tzinfo=BERLIN)


@pytest.mark.req("P1", ak=1)
def test_kiefersfelden_frischer_text_gibt_status(monkeypatch):
    monkeypatch.setattr(inntal, "jetzt", lambda: datetime(2026, 3, 20, 9, 0, tzinfo=BERLIN))
    r = lauf("kiefersfelden-tourismus")
    assert {d.status for d in r.loipen} == {Status.GESCHLOSSEN}


@pytest.mark.req("P1", ak=1)
def test_ohne_abruf_oder_bei_sperre_bleiben_die_handdaten():
    q = quelle("oberaudorf")
    assert q["config"]["abruf"] is False
    ohne = lauf("oberaudorf", abruf=False)
    assert len(ohne.loipen) == 6 and ohne.warnungen == []

    class Gesperrt:
        def get(self, url):
            raise RuntimeError("HTTP 420")
    r = ADAPTERS["inntal"].run(q["base_url"], {**q["config"], "abruf": True}, Gesperrt())
    assert len(r.loipen) == 6 and "HTTP 420" in r.warnungen[0] and r.vollstaendig
