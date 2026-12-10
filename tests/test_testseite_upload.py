"""B36: Testseite mit eigenem Upload-Ziel, unabhaengig von LOIPEN_OEFFENTLICH (Stefan 10.12.2026)."""

from pathlib import Path

import pytest

from loipen.worker import __main__ as worker
from tests.helpers import lade_alle_fixtures
from loipen.config import Settings
from tests.test_livegang import JETZT, RECHT


def _settings(tmp_path, oeffentlich):
    s = Settings(_env_file=None)
    s.upload_wartezeiten_s = "0"
    s.backup_dir = str(tmp_path)
    s.site_dir = str(tmp_path / "site")
    s.test_site_dir = str(tmp_path / "site-test")
    s.impressum_name, s.impressum_anschrift = RECHT["name"], RECHT["anschrift"]
    s.impressum_email, s.hoster = RECHT["email"], RECHT["hoster"]
    s.oeffentlich = oeffentlich
    s.test_upload_url = "ftps://loipentest@example.org/test.loipen-blick.de"
    s.test_upload_passwort = "geheim"
    s.test_url = "https://test.loipen-blick.de"
    s.upload_url = "ftps://haupt@example.org/loipen-blick.de"
    s.oeffentliche_url = "https://loipen-blick.de"
    return s


@pytest.mark.req("B36", ak=1)
def test_b36_testseite_bleibt_testmodus_wenn_hauptseite_oeffentlich(session, tmp_path):
    lade_alle_fixtures(session, JETZT)
    s = _settings(tmp_path, oeffentlich=True)
    assert worker.test_aktiv(s)
    worker.baue_testseite(session, s)
    test = Path(s.test_site_dir)
    start = (test / "index.html").read_text(encoding="utf-8")
    assert 'id="testband"' in start and 'content="noindex, nofollow"' in start
    assert (test / "robots.txt").read_text(encoding="utf-8") == "User-agent: *\nDisallow: /\n"
    assert not (test / "sitemap.xml").exists()
    assert worker.test_ordner(s) == s.test_site_dir


@pytest.mark.req("B36", ak=2)
def test_b36_ohne_ziel_kein_zweiter_bau_und_kein_upload(session, tmp_path):
    s = _settings(tmp_path, oeffentlich=True)
    s.test_upload_url = None
    assert not worker.test_aktiv(s) and worker.hochladen_test(s) is None
    # Hauptseite selbst im Testmodus: kein zweiter Bau, hochgeladen wird deren Ordner
    s = _settings(tmp_path, oeffentlich=False)
    worker.baue_testseite(session, s)
    assert not Path(s.test_site_dir).exists() and worker.test_ordner(s) == s.site_dir


@pytest.mark.req("B36", ak=3)
def test_b36_upload_geht_an_eigenes_ziel_ohne_heartbeat_und_indexnow(tmp_path, monkeypatch):
    s = _settings(tmp_path, oeffentlich=True)
    s.heartbeat_url = "https://hc-ping.com/x"
    gesehen = []
    monkeypatch.setattr(worker, "veroeffentliche", lambda e, ordner, **k: gesehen.append((e, ordner)))
    worker.hochladen_test(s)
    (e, ordner), = gesehen
    assert e.upload_url == s.test_upload_url and e.upload_passwort == "geheim"
    assert e.oeffentliche_url == "https://test.loipen-blick.de" and e.heartbeat_url is None
    assert e.oeffentlich is False and ordner == s.test_site_dir
    assert (tmp_path / "upload-status-test.json").exists()


@pytest.mark.req("B36", ak=3)
def test_b36_fehler_trifft_nur_die_testseite_und_ohne_impressum_kein_upload(tmp_path, monkeypatch):
    s = _settings(tmp_path, oeffentlich=True)
    s.impressum_name = None
    gerufen = []
    monkeypatch.setattr(worker, "veroeffentliche", lambda *a, **k: gerufen.append(1))
    titel, text = worker.hochladen_test(s)
    assert gerufen == [] and "Impressum unvollständig" in text and "Testseite" in titel
    env = (Path(__file__).resolve().parent.parent / ".env.example").read_text(encoding="utf-8")
    for name in ("LOIPEN_TEST_UPLOAD_URL=\n", "LOIPEN_TEST_UPLOAD_PASSWORT=\n", "LOIPEN_TEST_URL=\n"):
        assert name in env
