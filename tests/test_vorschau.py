"""Live-Seite mit vermindertem Datensatz (B35, Stefan 10.12.2026): nur Quellen mit belegter Zustimmung,
sonst wie die oeffentliche Seite; Suchmaschinen vorerst gesperrt."""

import json
from datetime import timedelta

import pytest
from sqlalchemy import select

from loipen import generator
from loipen.generator.daten import baue
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Quelle
from loipen.worker import __main__ as worker
from tests.helpers import lade_alle_fixtures
from tests.test_livegang import JETZT as JETZT_FIXTURES, RECHT
from tests.test_plausibel import JETZT, Welt, loipen_nach_name


def _welt(session):
    """Ein Gebiet mit vier Quellen in allen Erlaubnis-Stufen, ein zweites nur mit einer ausstehenden Quelle."""
    w = Welt(session)
    g = w.gebiet("mayrhofen", schnee_cm=None, messtag=None)
    leer = w.gebiet("leergebiet", schnee_cm=None, messtag=None)
    g.nachbarn.append(leer)
    w.loipe(g, "Freigegeben", "tirol", 3, stand=JETZT - timedelta(hours=2), km=3.0)
    w.loipe(g, "Ausstehend", "ausstehend", 4, stand=JETZT - timedelta(hours=2), km=2.0, lat=47.05)
    w.loipe(g, "Nur Test", "nurtest", 4, stand=JETZT - timedelta(hours=2), km=2.0, lat=47.02)
    w.loipe(leer, "Anderswo", "ausstehend", 4, stand=JETZT - timedelta(hours=2), km=2.0, lat=47.2)
    for key, erlaubnis in (("tirol", "liegt_vor"), ("ausstehend", "ausstehend"), ("nurtest", "nur_test")):
        w.quellen[key].config = {**w.quellen[key].config, "erlaubnis": erlaubnis}
    session.flush()
    return w


@pytest.mark.req("B35", ak=2)
def test_b35_vorschau_zeigt_nur_quellen_mit_zustimmung(session):
    _welt(session)
    vorschau = baue(session, JETZT, CONFIG_DIR, vorschau=True)
    assert set(loipen_nach_name(vorschau)) == {"Freigegeben"}
    assert {q["key"] for q in vorschau["index"]["quellen"]} == {"tirol"}
    assert vorschau["index"]["vorschau"] is True and vorschau["index"]["testversion"] is False
    assert vorschau["index"]["nur_test"] == []
    # Gebiet ohne freigegebene Loipe fehlt, und der Nachbar-Link auf es ebenso
    gebiete = [g for r in vorschau["regionen"].values() for g in r["gebiete"]]
    assert [g["slug"] for g in gebiete] == ["mayrhofen"] and gebiete[0]["nachbarn"] == []
    # Gegenprobe: die oeffentliche Seite zeigt ausstehende Quellen (Frist-Regel), die Testseite alles
    assert set(loipen_nach_name(baue(session, JETZT, CONFIG_DIR, oeffentlich=True))) == {
        "Freigegeben", "Ausstehend", "Anderswo"}
    assert set(loipen_nach_name(baue(session, JETZT, CONFIG_DIR))) == {
        "Freigegeben", "Ausstehend", "Nur Test", "Anderswo"}


@pytest.mark.req("B35", ak=2)
def test_b35_vorschau_ohne_regionen_ohne_freigabe(session):
    w = _welt(session)
    w.quellen["tirol"].config = {**w.quellen["tirol"].config, "erlaubnis": "ausstehend"}
    session.flush()
    vorschau = baue(session, JETZT, CONFIG_DIR, vorschau=True)
    assert vorschau["regionen"] == {} and vorschau["index"]["regionen"] == []


@pytest.fixture
def vorschau_site(session, tmp_path):
    lade_alle_fixtures(session, JETZT_FIXTURES)
    rechtliches = {**RECHT, "spenden_url": "https://paypal.me/beispiel"}
    generator.erzeuge(session, tmp_path, JETZT_FIXTURES, rechtliches=rechtliches, vorschau=True,
                      basis_url="https://loipen-blick.de", push={"server": "https://ntfy.sh", "praefix": "x"},
                      abo_dateien={"abo/meldung.php": b"<?php"}, zaehler_dateien={"zaehler/z.php": b"<?php"},
                      mithilfe={"passwort": "ein-langes-passwort", "datenordner": ""})
    return tmp_path


def _loipen(site):
    index = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    return index, [l for r in index["regionen"]
                   for g in json.loads((site / r["datei"]).read_text(encoding="utf-8"))["gebiete"]
                   for l in g["loipen"]]


@pytest.mark.req("B35", ak=[2, 3])
def test_b35_echte_fixtures_nur_freigegebene_quellen_mit_link(session, vorschau_site):
    erlaubt = {q.name: q.base_url for q in session.scalars(select(Quelle))
               if (q.config or {}).get("erlaubnis") == "liegt_vor"}
    sources = {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}
    assert {k for k, q in sources.items() if (q.get("nutzung") or {}).get("erlaubnis") == "liegt_vor"} == {
        "tirol", "seefeld", "kaiserwinkl", "opendatahub"}, "neue Freigabe: Doku docs/vorschau.md ergaenzen"
    index, loipen = _loipen(vorschau_site)
    assert loipen, "die Vorschau ist leer"
    assert {l["quelle"]["name"] for l in loipen} <= set(erlaubt)
    assert "Chiemgau" not in json.dumps(index, ensure_ascii=False)
    # B31: jede Loipe nennt ihre Quelle mit Link auf deren Seite
    for l in loipen:
        assert l["quelle"]["url"].startswith(("https://", "http://")), l["name"]
    hinweise = (vorschau_site / "hinweise.html").read_text(encoding="utf-8")
    assert 'id="vorschau"' in hinweise and "nur Gebiete" in hinweise
    for name, url in erlaubt.items():
        assert name in hinweise and f'href="{url}"' in hinweise
    nicht_erlaubt = [q.name for q in session.scalars(select(Quelle))
                     if (q.config or {}).get("erlaubnis") != "liegt_vor"]
    assert nicht_erlaubt and not any(f"<b>{n}</b>" in hinweise for n in nicht_erlaubt)


@pytest.mark.req("B35", ak=[3, 4])
def test_b35_wie_live_ohne_band_und_fuer_suchmaschinen_gesperrt(vorschau_site):
    start = (vorschau_site / "index.html").read_text(encoding="utf-8")
    assert 'id="vorschauband"' not in start and 'id="testband"' not in start
    assert '<meta name="robots" content="noindex, nofollow">' in start and 'rel="canonical"' not in start
    for seite in ("impressum.html", "hinweise.html", "datenschutz.html"):
        html = (vorschau_site / seite).read_text(encoding="utf-8")
        assert 'class="testband"' not in html and 'content="noindex, nofollow"' in html
    assert (vorschau_site / "robots.txt").read_text(encoding="utf-8") == "User-agent: *\nDisallow: /\n"
    assert 'X-Robots-Tag "noindex, nofollow"' in (vorschau_site / ".htaccess").read_text(encoding="utf-8")
    assert not (vorschau_site / "sitemap.xml").exists()
    assert not list(vorschau_site.glob("[0-9a-f]" * 32 + ".txt")), "kein IndexNow-Schluessel"


@pytest.mark.req("B35", ak=3)
def test_b35_band_auf_wunsch(session, tmp_path):
    lade_alle_fixtures(session, JETZT_FIXTURES)
    generator.erzeuge(session, tmp_path, JETZT_FIXTURES, rechtliches=RECHT, vorschau=True, vorschau_band=True)
    for seite in ("index.html", "impressum.html"):
        html = (tmp_path / seite).read_text(encoding="utf-8")
        assert 'id="vorschauband"' in html and "Vorschau, nicht immer aktuell" in html
    assert 'id="vorschauband"' in next(tmp_path.glob("*/index.html")).read_text(encoding="utf-8")


@pytest.mark.req("B35", ak=4)
def test_b35_suchmaschinen_erst_auf_stefans_wort(session, tmp_path):
    lade_alle_fixtures(session, JETZT_FIXTURES)
    generator.erzeuge(session, tmp_path, JETZT_FIXTURES, rechtliches=RECHT, vorschau=True, oeffentlich=True,
                      basis_url="https://loipen-blick.de")
    assert "Allow: /" in (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert (tmp_path / "sitemap.xml").exists()
    start = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "noindex" not in start and 'rel="canonical" href="https://loipen-blick.de/"' in start
    index, loipen = _loipen(tmp_path)
    assert {q["key"] for q in index["quellen"]} <= {"tirol", "seefeld", "kaiserwinkl", "opendatahub"}


@pytest.mark.req("B35", ak=6)
def test_b35_wie_live_mit_zaehler_push_spende_ohne_abo_und_mithilfe(vorschau_site):
    index, _ = _loipen(vorschau_site)
    assert index["abo"] is False and index["meldungen"] is False
    assert index["zaehler"] is True and index["push"] and index["spenden"]["anbieter"] == "PayPal"
    assert (vorschau_site / "zaehler").exists()
    for ordner in ("abo", "mithilfe"):
        assert not (vorschau_site / ordner).exists(), ordner


class Einstellungen:
    upload_url = None
    upload_passwort = None
    upload_schluessel = None
    upload_known_hosts = None
    oeffentliche_url = "https://test.loipen-blick.de"
    upload_wartezeiten_s = "0"
    heartbeat_url = "https://hc-ping.example/geheim"
    oeffentlich = False
    impressum_name, impressum_anschrift, impressum_email = "Erika Muster", "Musterweg 1", "a@example.org"
    hoster = "Webhoster GmbH, Hoststr. 1"
    datenschutz_datei = None
    log_tage = 7
    spenden_url = None
    vorschau = False
    vorschau_upload_url = "ftps://vorschau@host.example/html"
    vorschau_upload_passwort = "pw"
    vorschau_url = "https://loipen-blick.de"
    vorschau_suchmaschinen = False
    vorschau_hinweis = False
    zaehler_passwort = None
    zaehler_datenordner = ""
    push_praefix = None
    push_server = "https://ntfy.sh"
    push_token = None
    push_max_tag = 150
    timezone = "Europe/Berlin"


@pytest.mark.req("B35", ak=5)
def test_b35_upload_nur_mit_impressum_datenschutz_und_https(tmp_path, monkeypatch):
    s = Einstellungen()
    s.backup_dir = str(tmp_path)
    s.vorschau_site_dir = str(tmp_path / "site-vorschau")
    aufrufe = []
    monkeypatch.setattr(worker, "veroeffentliche", lambda ziel, ordner, **k: aufrufe.append((ziel, ordner)))
    assert worker.hochladen_vorschau(s) is None and len(aufrufe) == 1
    ziel, ordner = aufrufe[0]
    assert ordner == s.vorschau_site_dir
    assert ziel.upload_url == "ftps://vorschau@host.example/html" and ziel.upload_passwort == "pw"
    assert ziel.oeffentliche_url == "https://loipen-blick.de" and ziel.oeffentlich is False
    assert ziel.heartbeat_url is None and ziel.upload_wartezeiten_s == "0"
    s.vorschau_suchmaschinen = True
    assert worker._Vorschauziel(s).oeffentlich is True
    s.vorschau_suchmaschinen = False

    for feld, wert, text in (("vorschau_url", "http://loipen-blick.de", "https-Adresse"),
                             ("hoster", None, "Datenschutz"), ("impressum_anschrift", None, "Impressum Anschrift")):
        t = Einstellungen()
        t.backup_dir, t.vorschau_site_dir = str(tmp_path / feld), s.vorschau_site_dir
        setattr(t, feld, wert)
        titel, meldung = worker.hochladen_vorschau(t)
        assert titel == "Loipenblick: Upload der Vorschau fehlgeschlagen" and text in meldung
    assert len(aufrufe) == 1, "ohne Impressum, Datenschutz oder HTTPS kein Upload"
    s.vorschau_upload_url = None
    assert worker.hochladen_vorschau(s) is None and len(aufrufe) == 1


@pytest.mark.req("B35", ak=1)
def test_b35_worker_baut_vorschau_zusaetzlich_und_fehler_stoppt_nichts(session, tmp_path, monkeypatch):
    s = Einstellungen()
    s.config_dir, s.stale_days, s.version = str(CONFIG_DIR), 7, "test"
    s.vorschau_site_dir = str(tmp_path / "v")
    assert worker.vorschau_aktiv(s)
    s.vorschau_upload_url = None
    assert not worker.vorschau_aktiv(s)
    s.vorschau = True
    assert worker.vorschau_aktiv(s)
    lade_alle_fixtures(session, JETZT_FIXTURES)
    worker.baue_vorschau(session, s)
    assert (tmp_path / "v" / "daten.json").exists()
    assert json.loads((tmp_path / "v" / "daten.json").read_text(encoding="utf-8"))["vorschau"] is True

    def kaputt(*a, **k):
        raise RuntimeError("Vorlage kaputt")
    monkeypatch.setattr(worker.generator, "erzeuge", kaputt)
    worker.baue_vorschau(session, s)  # loggt nur
    env = (CONFIG_DIR.parent / ".env.example").read_text(encoding="utf-8")
    for name in ("LOIPEN_VORSCHAU=false", "LOIPEN_VORSCHAU_UPLOAD_URL=\n", "LOIPEN_VORSCHAU_UPLOAD_PASSWORT=\n",
                 "LOIPEN_VORSCHAU_URL=\n"):
        assert name in env
