"""Kann das NAS melden (B38): einmalige Testmeldung und Ja/Nein je Weg in betrieb.json."""

import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from loipen import betriebsbericht as bb
from loipen import betriebsstatus, meldewege
from loipen.worker import __main__ as worker


def einstellungen(tmp_path, **mehr):
    werte = dict(backup_dir=str(tmp_path), ntfy_url="https://ntfy.sh/geheim-thema", smtp_host="mx.example",
                 smtp_port=465, smtp_benutzer="abo@example.org", smtp_passwort="streng-geheim", smtp_starttls=False,
                 waechter_mail=None, impressum_email="stefan@example.org", abo_absender="abo@example.org",
                 heartbeat_url=None, oeffentliche_url=None, abo_schluessel=None, seitenname="Loipenblick",
                 push_praefix=None, push_server=None, push_token=None, push_max_tag=150, timezone="Europe/Berlin")
    return SimpleNamespace(**{**werte, **mehr})


@pytest.mark.req("B38", ak=1)
def test_b38_testmeldung_einmal_je_einrichtung(tmp_path):
    push, mails = [], []
    s = einstellungen(tmp_path)

    def los(s):
        return meldewege.testmeldung(s, lambda t, x: push.append(t), mails.append)

    assert los(s) == {"push": True, "mail": True}
    assert mails[0]["To"] == "stefan@example.org" and len(push) == 1
    assert los(s) == {}  # Neustart oder Image-Update: nichts
    assert los(einstellungen(tmp_path, waechter_mail="neu@example.org")) == {"mail": True}
    assert mails[-1]["To"] == "neu@example.org"
    assert los(einstellungen(tmp_path, waechter_mail="neu@example.org", smtp_passwort="anders")) == {"mail": True}
    stand = (tmp_path / meldewege.TEST_DATEI).read_text()
    assert "geheim" not in stand and "example" not in stand


@pytest.mark.req("B38", ak=1)
def test_b38_fehlschlag_wird_wiederholt_und_gemeldet(tmp_path):
    s = einstellungen(tmp_path, ntfy_url=None)

    def kaputt(msg):
        raise ConnectionRefusedError("nein")

    assert meldewege.testmeldung(s, None, kaputt) == {"mail": False}
    assert meldewege.kanaele(s)["test_mail"] is False
    assert meldewege.testmeldung(s, None, lambda m: None) == {"mail": True}
    assert meldewege.kanaele(s)["test_mail"] is True


@pytest.mark.req("B38", ak=1)
def test_b38_ohne_werte_keine_testmeldung(tmp_path):
    s = einstellungen(tmp_path, ntfy_url=None, smtp_host=None)
    assert meldewege.testmeldung(s, None, None) == {}
    assert not (tmp_path / meldewege.TEST_DATEI).exists()
    assert worker.smtp_einzeln(s) is None


@pytest.mark.req("B38", ak=2)
def test_b38_betrieb_json_nennt_nur_ja_oder_nein(tmp_path):
    s = einstellungen(tmp_path / "s")
    meldewege.merke_abo(s.backup_dir, False)
    t = datetime(2026, 12, 24, tzinfo=timezone.utc)
    betriebsstatus.schreibe(tmp_path / "site", s.backup_dir, t, t, 0, meldewege=meldewege.kanaele(s),
                            abo_vorher=meldewege.abo_vorher(s.backup_dir))
    roh = (tmp_path / "site" / "betrieb.json").read_text()
    d = json.loads(roh)
    assert d["meldewege"] == {"push": True, "mail": True, "heartbeat": False, "abo": False, "push_besucher": False}
    assert d["abo_vorher"]["ok"] is False
    assert "geheim" not in roh and "example" not in roh


@pytest.mark.req("B38", ak=3)
def test_b38_bericht_wird_gelb():
    haupt = {"erzeugt": "2026-12-24T07:30+01:00", "quellen": []}
    jetzt = datetime(2026, 12, 24, 8, 0)

    def texte(wege, abo=None):
        b = bb.pruefe(haupt, jetzt, betrieb={"meldewege": wege, "abo_vorher": abo})
        return " | ".join(x.text for x in b.befunde if x.stufe == "gelb")

    assert texte({"push": True, "mail": True, "abo": True}, {"ok": True}) == ""
    assert "keine Störung melden" in texte({"push": False, "mail": False})
    assert "Testmeldung per Mail" in texte({"push": True, "mail": True, "test_mail": False})
    assert "keinen Mailversand" in texte({"push": True, "mail": False, "abo": True})
    assert "Abgleich oder Versand" in texte({"mail": True, "abo": True}, {"ok": False, "zeit": "x"})


@pytest.mark.req("B38", ak=2)
def test_b38_melde_merkt_den_abo_lauf(tmp_path, monkeypatch):
    s = einstellungen(tmp_path, oeffentliche_url="https://loipen.example", abo_schluessel="a" * 64,
                      config_dir=str(tmp_path))
    monkeypatch.setattr(worker, "lade_abos", lambda cfg: [])
    monkeypatch.setattr(worker, "pruefe_abos", lambda abos, g: [])
    monkeypatch.setattr(worker, "lade_yaml", lambda p: {})
    monkeypatch.setattr(worker, "lauf_abo", lambda *a: (None, 0))  # Abgleich gescheitert
    worker._melde(s, None, [], [])
    assert meldewege.abo_vorher(tmp_path)["ok"] is False
    monkeypatch.setattr(worker, "lauf_abo", lambda *a: (SimpleNamespace(versand_fehler=False), 0))
    worker._melde(s, None, [], [])
    assert meldewege.abo_vorher(tmp_path)["ok"] is True
