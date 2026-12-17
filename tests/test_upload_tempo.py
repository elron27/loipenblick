"""Tempo des stuendlichen Laufs (Stefan 17.12.2026): ein Lauf dauerte ueber eine Stunde, der naechste Start
wurde uebersprungen. Parallel hochladen, Abrufzeit gerundet im Hash, Vorhersage nur fuer faellige Gebiete."""

import json
import threading
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from loipen.generator.daten import ABRUF_RASTER_H, _abruf_iso
from loipen.konfig import lade_und_abgleichen
from loipen.models import Gebiet, Wetter
from loipen.upload import OrdnerZiel, lade_hoch
from loipen.wetter import (
    VORHERSAGE_FRISCH_H, VORHERSAGE_MAX_JE_LAUF, WetterLauf, aktualisiere_wetter,
)
from tests.test_wetter import JETZT, WetterFetcher
from tests.wetterformat import dwd_zip

BERLIN = ZoneInfo("Europe/Berlin")


def _seite(ordner, n=40):
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "daten").mkdir()
    (ordner / "daten" / "r.aaaaaaaaaaaa.json").write_text("{}")
    (ordner / "daten.json").write_text(json.dumps(
        {"erzeugt": "x", "regionen": [{"slug": "r", "datei": "daten/r.aaaaaaaaaaaa.json"}]}))
    (ordner / "index.html").write_text("<html>")
    (ordner / "sw.js").write_text("//")
    for i in range(n):
        (ordner / f"g{i}").mkdir()
        (ordner / f"g{i}" / "index.html").write_text(f"<html>{i}")


class Aufzeichnung(OrdnerZiel):
    """Merkt sich Reihenfolge und Verbindungen; klon() gibt eine eigene 'Verbindung' zurueck."""

    def __init__(self, ordner, log=None, verbindungen=None):
        super().__init__(ordner)
        self.log = [] if log is None else log
        self.verbindungen = [self] if verbindungen is None else verbindungen
        self.lock = threading.Lock()

    def benenne(self, von, nach):
        super().benenne(von, nach)
        with self.lock:
            self.log.append(nach)

    def klon(self):
        z = Aufzeichnung(self.ordner, self.log, self.verbindungen)
        self.verbindungen.append(z)
        return z


@pytest.mark.req("B21")
def test_paralleler_upload_laedt_alles_und_der_einstieg_kommt_zuletzt(tmp_path):
    _seite(tmp_path / "site")
    ziel = Aufzeichnung(tmp_path / "ziel")
    erg = lade_hoch(tmp_path / "site", ziel, parallel=4)
    assert len(ziel.verbindungen) == 4  # das Ziel selbst und drei weitere, nie mehr als eingestellt
    for rel in [p.relative_to(tmp_path / "site").as_posix() for p in (tmp_path / "site").rglob("*") if p.is_file()]:
        assert (tmp_path / "ziel" / rel).read_bytes() == (tmp_path / "site" / rel).read_bytes()
    assert ziel.log[-4:-1] == ["daten.json", "sw.js", "index.html"]  # alle Seiten sind vorher durch; zuletzt der Stand
    assert len(erg.hochgeladen) == len(set(erg.hochgeladen)) == 40 + 4
    # zweiter Lauf: nichts mehr zu tun
    assert lade_hoch(tmp_path / "site", ziel, parallel=4).hochgeladen == []


@pytest.mark.req("B21")
def test_fehler_in_einer_verbindung_bricht_den_upload_ab_ohne_einstieg(tmp_path):
    _seite(tmp_path / "site")

    class Kaputt(Aufzeichnung):
        def klon(self):
            z = Kaputt(self.ordner, self.log, self.verbindungen)
            self.verbindungen.append(z)
            return z

        def schreibe(self, rel, inhalt):
            if rel.endswith("g7/.tmp-index.html"):
                raise ConnectionError("abgerissen")
            super().schreibe(rel, inhalt)

    ziel = Kaputt(tmp_path / "ziel")
    with pytest.raises(ConnectionError):
        lade_hoch(tmp_path / "site", ziel, parallel=4)
    assert "index.html" not in ziel.log and "daten.json" not in ziel.log  # der alte Stand bleibt sichtbar


@pytest.mark.req("B21")
def test_ohne_klon_oder_mit_parallel_1_laeuft_alles_nacheinander(tmp_path):
    _seite(tmp_path / "site", n=3)
    z = OrdnerZiel(tmp_path / "ziel")  # mit klon() zwar moeglich, aber parallel=1
    assert len(lade_hoch(tmp_path / "site", z, parallel=1).hochgeladen) == 3 + 4

    class OhneKlon:
        def __init__(self, z):
            self._z = z

        def __getattr__(self, name):
            if name == "klon":
                raise AttributeError(name)
            return getattr(self._z, name)

    z2 = OrdnerZiel(tmp_path / "ziel2")
    assert len(lade_hoch(tmp_path / "site", OhneKlon(z2), parallel=4).hochgeladen) == 3 + 4


@pytest.mark.req("B21")
def test_abrufzeit_im_hash_aendert_sich_nur_alle_drei_stunden():
    t = datetime(2026, 12, 16, 12, 5, tzinfo=BERLIN)
    assert ABRUF_RASTER_H == 3
    assert _abruf_iso(t) == _abruf_iso(t + timedelta(minutes=54)) == "2026-12-16T12:00+01:00"
    assert _abruf_iso(t + timedelta(hours=3)) != _abruf_iso(t)
    assert _abruf_iso(t) <= t.isoformat()  # nie frischer als wirklich
    assert _abruf_iso(None) is None


def _abfrage_urls(f):
    return [u for u in f.urls if "brightsky" in u]


@pytest.mark.req("D13")
def test_vorhersage_nur_fuer_faellige_gebiete_aelteste_zuerst_mit_obergrenze(session):
    from loipen.wetter import gebiet_position
    lade_und_abgleichen(session)
    f = WetterFetcher(dwd_zip([]), json.dumps({"weather": []}))
    gebiete = [g for g in session.scalars(select(Gebiet)).all() if gebiet_position(g)]
    assert len(gebiete) > VORHERSAGE_MAX_JE_LAUF + 2

    def abgefragt(fetcher, g):
        pos = gebiet_position(g)
        return any(f"lat={pos[0]}&lon={pos[1]}&" in u for u in _abfrage_urls(fetcher))

    # Lauf 1: nichts bekannt -> genau die Obergrenze, Gebiete ohne Position verbrauchen keinen Platz
    aktualisiere_wetter(session, f, JETZT)
    assert len(_abfrage_urls(f)) == VORHERSAGE_MAX_JE_LAUF

    # ein frisches und ein altes Gebiet; alle anderen bekommen eine ganz alte Zeile
    frisch, alt, *rest = gebiete
    for g in rest:
        session.add(Wetter(gebiet_id=g.id, datum=JETZT.date(), art="vorhersage", quelle="t",
                           abgerufen_at=JETZT - timedelta(hours=40)))
    for g, stunden in ((frisch, 1), (alt, VORHERSAGE_FRISCH_H + 5)):
        session.add(Wetter(gebiet_id=g.id, datum=JETZT.date(), art="vorhersage", quelle="t",
                           abgerufen_at=JETZT - timedelta(hours=stunden)))
    session.flush()
    f2 = WetterFetcher(dwd_zip([]), json.dumps({"weather": []}))
    aktualisiere_wetter(session, f2, JETZT)
    assert len(_abfrage_urls(f2)) == VORHERSAGE_MAX_JE_LAUF
    assert not abgefragt(f2, frisch)  # vor 1 h geholt
    assert not abgefragt(f2, alt)  # vor 8 h, aber die ganz alten (40 h) sind vorher dran


@pytest.mark.req("D13")
def test_vorhersage_alle_gebiete_kommen_nach_mehreren_laeufen_dran(session):
    lade_und_abgleichen(session)
    gebiete = [g for g in session.scalars(select(Gebiet)).all()]
    mit_pos = {g.id for g in gebiete if g.lat is not None or g.loipen or g.parkplaetze}
    gesehen = set()
    from loipen.wetter import gebiet_position
    for lauf in range(len(gebiete) // VORHERSAGE_MAX_JE_LAUF + 2):
        jetzt = JETZT + timedelta(minutes=lauf)
        f = WetterFetcher(dwd_zip([]), json.dumps({"weather": []}))
        # jeder abgerufene Gebiet bekommt eine Zeile, wie es eine echte Antwort taete
        aktualisiere_wetter(session, f, jetzt)
        for g in gebiete:
            pos = gebiet_position(g)
            if pos and any(f"lat={pos[0]}&lon={pos[1]}&" in u for u in _abfrage_urls(f)):
                gesehen.add(g.id)
                session.add(Wetter(gebiet_id=g.id, datum=jetzt.date(), art="vorhersage", quelle="t", abgerufen_at=jetzt))
        session.flush()
    erwartet = {g.id for g in gebiete if gebiet_position(g)}
    assert gesehen == erwartet
