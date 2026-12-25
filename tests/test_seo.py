"""Auffindbarkeit (B17, E-44): eigene Seiten je Gebiet und Loipe, Sitemap, robots.txt, IndexNow."""

from markupsafe import escape as e
import json
import os
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from loipen import generator
from loipen.generator import seiten
from loipen.upload import (
    OrdnerZiel, geaenderte_seiten, lade_hoch, melde_indexnow, veroeffentliche,
)
from tests.helpers import lade_alle_fixtures

BERLIN = ZoneInfo("Europe/Berlin")
JETZT = datetime(2026, 12, 10, 8, 0, tzinfo=BERLIN)
BASIS = "https://loipen-blick.de"
RECHT = {"name": "Erika Muster", "anschrift": "Musterweg 1|83700 Rottach-Egern", "email": "kontakt@example.org",
         "hoster": "Beispiel Hosting GmbH"}


@pytest.fixture
def live(session, tmp_path):
    lade_alle_fixtures(session, JETZT)
    ziel = tmp_path / "live"
    generator.erzeuge(session, ziel, JETZT, rechtliches=RECHT, oeffentlich=True, basis_url=BASIS)
    if os.environ.get("LOIPEN_SEO_AUSGABE"):  # zum Ansehen: Seite in einen festen Ordner kopieren
        shutil.copytree(ziel, os.environ["LOIPEN_SEO_AUSGABE"], dirs_exist_ok=True)
    return session, ziel


def daten(site: Path) -> list[dict]:
    idx = json.loads((site / "daten.json").read_text(encoding="utf-8"))
    return [json.loads((site / r["datei"]).read_text(encoding="utf-8")) for r in idx["regionen"]]


def html(site: Path, pfad: str) -> str:
    return (site / pfad / "index.html").read_text(encoding="utf-8")


def test_slug_und_reservierte_namen():
    assert seiten.slug("Loipe Kreuth – Wildbad Kreuth") == "loipe-kreuth-wildbad-kreuth"
    assert seiten.slug("Gößweinstein Höhenloipe") == "goessweinstein-hoehenloipe"
    assert seiten.slug("Rundkurs (3,5 km)") == "rundkurs-3-5-km"
    assert seiten.gebiet_pfad("statistik") == "statistik-loipen"  # kein Zusammenstoss mit Ordnern der App
    assert seiten.gebiet_pfad("tegernsee") == "tegernsee"


@pytest.mark.req("B17", ak=[1, 2, 6, 8])
def test_b17_seite_je_gebiet_und_loipe_mit_inhalt_im_html(live):
    _, site = live
    regionen = daten(site)
    gebiete = [g for r in regionen for g in r["gebiete"] if g["loipen"]]
    g_pfad, l_pfad = seiten.adressen({r["region"]["slug"]: r for r in regionen})
    assert len(set(l_pfad.values())) == len(l_pfad)  # AK 2: jede Adresse einmal
    titel = set()
    for g in gebiete:
        h = html(site, g_pfad[g["slug"]])
        assert f"<h1>Loipen in {e(g['name'])}</h1>" in h
        t = re.search(r"<title>([^<]+)</title>", h).group(1)
        assert t not in titel, t  # AK 1: eigener Titel
        titel.add(t)
        assert 'name="description"' in h
        assert f'href="{BASIS}/{g_pfad[g["slug"]]}"' in h  # AK 6: Canonical
        assert '"@type":"BreadcrumbList"' in h
        for l in g["loipen"]:
            assert f'href="{l_pfad[l["id"]]}"' in h  # interne Links Gebiet -> Loipe
        # AK 8: jede Quelle mit Link
        for q in {l["quelle"]["name"] for l in g["loipen"]}:
            assert e(q) in h
        assert "<script src" not in h  # AK 1: ohne JavaScript lesbar
    # eine Loipe im Detail: Status, Laenge und Quelle stehen im ausgelieferten HTML
    l = next(l for g in gebiete for l in g["loipen"] if l.get("laenge_km") and l["quelle"].get("url"))
    h = html(site, l_pfad[l["id"]])
    assert e(l["name"]) in h
    assert seiten.WORT[l["status"]] in h
    assert seiten._zahl(l["laenge_km"]) + " km" in h
    assert e(l["quelle"]["url"]) in h
    assert f'href="./#/loipe/{l["id"]}"' in h  # in die App mit Karte und Benachrichtigung
    # Uebersicht verlinkt alle Gebiete, Start- und Textseiten verlinken die Uebersicht
    ueb = html(site, "gebiete/")
    assert all(f'href="{g_pfad[g["slug"]]}"' in ueb for g in gebiete)
    assert 'href="gebiete/"' in (site / "index.html").read_text(encoding="utf-8")
    assert 'href="gebiete/"' in (site / "impressum.html").read_text(encoding="utf-8")
    # AK 11: Themenseiten sind im Lauf dabei, von der Uebersicht verlinkt und in der Sitemap
    nacht = html(site, "themen/nachtloipen/")
    assert re.search(r"<h1>Nachtloipen[^<]*</h1>", nacht) and "<script src" not in nacht
    assert 'href="themen/nachtloipen/"' in ueb
    assert f"{BASIS}/themen/nachtloipen/" in (site / "sitemap.xml").read_text(encoding="utf-8")
    # AK 14: vier Schalter, "Entdecken" fuehrt zu Themen, Statistik, Gebieten und Quellen
    entdecken = html(site, "entdecken/")
    for ziel in ("themen/nachtloipen/", "./#/statistik", "gebiete/", "./#/abdeckung"):
        assert f'href="{ziel}"' in entdecken
    start = (site / "index.html").read_text(encoding="utf-8")
    for seite in (start, entdecken, nacht):
        leiste = re.search(r'<nav class="tabs".*?</nav>', seite, re.S).group(0)
        assert re.findall(r">(\w+)</a>", leiste) == ["Heute", "Karte", "Loipen", "Entdecken"]
    assert f'<link rel="canonical" href="{BASIS}/">' in start and '"@type":"WebSite"' in start


@pytest.mark.req("B17", ak=[2, 3, 7, 9])
def test_b17_adressen_bleiben_gleich_und_nur_aenderungen_gehen_hoch(live, tmp_path):
    session, site = live
    karte1 = (site / "sitemap.xml").read_text(encoding="utf-8")
    ziel = OrdnerZiel(tmp_path / "server")
    lade_hoch(site, ziel)
    # zweiter Lauf am naechsten Tag mit denselben Daten: gleiche Adressen, gleiches lastmod, nichts Neues. Nur die
    # Themenseiten und Entdecken duerfen sich aendern: Dort steht, an wie vielen Orten heute Flutlicht brennt.
    generator.erzeuge(session, site, JETZT + timedelta(days=1), rechtliches=RECHT, oeffentlich=True, basis_url=BASIS)
    karte2 = (site / "sitemap.xml").read_text(encoding="utf-8")
    weg = lambda k: re.sub(r"<url><loc>https://loipen-blick.de/(entdecken/|themen/[a-z-]+/)?</loc><lastmod>[^<]+</lastmod></url>", "", k)  # noqa: E731
    assert weg(karte1) == weg(karte2)  # AK 3: lastmod nur bei echter Aenderung
    erg = lade_hoch(site, ziel)
    assert not [r for r in erg.hochgeladen if r.endswith("/index.html") and not r.startswith(("entdecken/", "themen/"))]  # AK 9
    # AK 7: Seite einer entfallenen Loipe verschwindet auf dem Server, .htaccess leitet auf das Gebiet weiter
    stand = json.loads((site / seiten.STAND_DATEI).read_text(encoding="utf-8"))
    loipe = next(p for p in stand if p.count("/") == 2)
    alt = tmp_path / "server" / loipe / "index.html"
    assert alt.exists()
    (site / loipe / "index.html").unlink()
    erg = lade_hoch(site, ziel)
    assert loipe + "index.html" in erg.geloescht and not alt.exists()
    ht = (site / ".htaccess").read_text(encoding="utf-8")
    assert "RewriteRule ^([a-z0-9-]+)/([a-z0-9-]+)/?$ /$1/ [R=301,L]" in ht


@pytest.mark.req("B17", ak=[3, 4, 5])
def test_b17_sitemap_robots_und_duenne_seiten(live):
    _, site = live
    regionen = daten(site)
    g_pfad, l_pfad = seiten.adressen({r["region"]["slug"]: r for r in regionen})
    karte = (site / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", karte)
    assert f"{BASIS}/" in locs and f"{BASIS}/gebiete/" in locs
    mit = {g["slug"] for r in regionen for g in r["gebiete"] if g["loipen"]}
    assert all(f"{BASIS}/{p}" in locs for g, p in g_pfad.items() if g in mit)  # AK 3: alle Gebiete
    loipen = [l for r in regionen for g in r["gebiete"] for l in g["loipen"]]
    duenn = [l for l in loipen if not seiten.indexierbar(l)]
    voll = [l for l in loipen if seiten.indexierbar(l)]
    assert duenn and voll  # in den Fixtures gibt es beides
    for l in voll:
        assert f"{BASIS}/{l_pfad[l['id']]}" in locs
    for l in duenn:  # AK 4: noindex, nicht in der Sitemap, aber erreichbar
        assert f"{BASIS}/{l_pfad[l['id']]}" not in locs
        h = html(site, l_pfad[l["id"]])
        assert '<meta name="robots" content="noindex, follow">' in h and 'rel="canonical"' not in h
    robots = (site / "robots.txt").read_text(encoding="utf-8")
    assert f"Sitemap: {BASIS}/sitemap.xml" in robots
    blocks = robots.split("\n\n")
    training = next(b for b in blocks if "User-agent: GPTBot" in b)
    assert "Disallow: /" in training and "User-agent: ClaudeBot" in training and "Google-Extended" in training
    alle = next(b for b in blocks if "User-agent: *" in b)
    assert "Allow: /" in alle  # AK 5: Such-Bots (auch OAI-SearchBot, PerplexityBot) duerfen
    assert "OAI-SearchBot" not in training and "PerplexityBot" not in training


@pytest.mark.req("B17", ak=[8])
def test_b17_testversion_ohne_index_und_ohne_gesperrte_quellen(session, tmp_path):
    lade_alle_fixtures(session, JETZT)
    test, live = tmp_path / "test", tmp_path / "live"
    generator.erzeuge(session, test, JETZT, rechtliches=RECHT, oeffentlich=False, basis_url="https://test.loipen-blick.de")
    generator.erzeuge(session, live, JETZT, rechtliches=RECHT, oeffentlich=True, basis_url=BASIS)
    assert (test / "robots.txt").read_text() == "User-agent: *\nDisallow: /\n"
    seite = next(p for p in test.glob("*/index.html") if p.parent.name != "gebiete")
    assert '<meta name="robots" content="noindex, nofollow">' in seite.read_text(encoding="utf-8")
    assert not list(test.glob("*.txt")) or {p.name for p in test.glob("*.txt")} == {"robots.txt"}  # kein IndexNow
    # nur_test-Gebiete (seit E-47 keine mehr) gibt es auf der oeffentlichen Seite nicht, auch nicht in der Sitemap
    test_gebiete = {g["slug"] for r in daten(test) for g in r["gebiete"] if g.get("nur_test")}
    live_gebiete = {g["slug"] for r in daten(live) for g in r["gebiete"]}
    karte = (live / "sitemap.xml").read_text(encoding="utf-8")
    for s in test_gebiete:
        assert s not in live_gebiete
        assert not (live / seiten.gebiet_pfad(s) / "index.html").exists()
        assert f"/{seiten.gebiet_pfad(s)}/" not in karte


@pytest.mark.req("B17", ak=[10])
def test_b17_indexnow_meldet_nur_geaenderte_indexierte_seiten(live, tmp_path):
    _, site = live
    schluessel = seiten.indexnow_schluessel(BASIS)
    assert (site / f"{schluessel}.txt").read_text() == schluessel

    class E:
        upload_url = f"file://{tmp_path / 'server'}"
        upload_passwort = upload_schluessel = upload_known_hosts = heartbeat_url = None
        upload_wartezeiten_s = "0"
        oeffentliche_url = BASIS
        oeffentlich = True

    gesendet = []
    veroeffentliche(E, site, pruefe=lambda *a: None, indexnow=lambda url, d: gesendet.append((url, d)))
    assert len(gesendet) == 1
    url, d = gesendet[0]
    assert url == "https://api.indexnow.org/indexnow" and d["host"] == "loipen-blick.de" and d["key"] == schluessel
    assert d["keyLocation"] == f"{BASIS}/{schluessel}.txt"
    locs = set(re.findall(r"<loc>([^<]+)</loc>", (site / "sitemap.xml").read_text(encoding="utf-8")))
    assert set(d["urlList"]) <= locs and f"{BASIS}/gebiete/" in d["urlList"]
    # zweiter Upload ohne Aenderung: keine Meldung; ein Fehler bei IndexNow stoert den Upload nicht
    gesendet.clear()
    veroeffentliche(E, site, pruefe=lambda *a: None, indexnow=lambda url, d: gesendet.append(d))
    assert gesendet == []

    def kaputt(url, d):
        raise RuntimeError("offline")
    melde_indexnow(BASIS, [], kaputt)  # leere Liste: gar kein Aufruf
    (site / "gebiete" / "index.html").write_text("<p>neu</p>", encoding="utf-8")
    veroeffentliche(E, site, pruefe=lambda *a: None, indexnow=kaputt)  # wirft nicht


@pytest.mark.req("B17", ak=[9])
def test_b17_langsamer_upload_warnt(live, tmp_path, monkeypatch):
    _, site = live
    zeiten = iter([0.0, 400.0])

    class E:
        upload_url = f"file://{tmp_path / 'server'}"
        upload_passwort = upload_schluessel = upload_known_hosts = heartbeat_url = None
        upload_wartezeiten_s = "0"
        oeffentliche_url = None
        oeffentlich = False

    # direkt am Logger mitschreiben: andere Tests stellen die Log-Weitergabe um, caplog sieht dann nichts
    warnungen = []
    monkeypatch.setattr("loipen.upload.log.warning", lambda msg, *a: warnungen.append(msg % a))
    veroeffentliche(E, site, pruefe=lambda *a: None, uhr=lambda: next(zeiten))
    assert any("länger als 300 s" in w for w in warnungen)
    assert geaenderte_seiten(site, type("Erg", (), {"hochgeladen": []})(), BASIS) == []


@pytest.mark.req("B34", ak=7)
def test_b34_loipenseite_mit_osm_parkplatz_ohne_gebuehr(session, tmp_path, monkeypatch):
    """NAS-Absturz 27.11.2026: OSM-Parkplaetze haben kein Feld gebuehr_eur_tag, loipe.html.j2 brach ab
    (UndefinedError) und beendete den ganzen Worker bei jedem Start."""
    from loipen.generator import daten as daten_mod
    lade_alle_fixtures(session, JETZT)
    osm_platz = {"name": "Parkplatz Wanderweg", "lat": 47.7, "lon": 11.9, "gebuehr_text": None,
                 "entfernung_m": 120, "geschaetzt": False, "quelle": "osm", "url": "https://www.openstreetmap.org/node/1"}
    monkeypatch.setattr(daten_mod, "_parken", lambda *a, **k: [dict(osm_platz)])
    generator.erzeuge(session, tmp_path, JETZT, rechtliches=RECHT, oeffentlich=True, basis_url=BASIS)
    regionen = daten(tmp_path)
    _, l_pfad = seiten.adressen({r["region"]["slug"]: r for r in regionen})
    seite = html(tmp_path, next(iter(l_pfad.values())))
    assert "Parkplatz Wanderweg" in seite and "120 m vom Loipenstart" in seite


@pytest.mark.req("B34", ak=7)
def test_b34_kaputte_einzelseite_stoppt_den_lauf_nicht(live, monkeypatch, caplog):
    session, site = live
    regionen = daten(site)
    _, l_pfad = seiten.adressen({r["region"]["slug"]: r for r in regionen})
    pfad = next(iter(l_pfad.values()))
    vorher = html(site, pfad)
    echt = seiten.baue_seiten

    def mit_fehler(*args):
        liste = echt(*args)
        for s in liste:
            if s["pfad"] == pfad:
                s["werte"] = {}  # Vorlage bricht ab
        return liste
    monkeypatch.setattr(seiten, "baue_seiten", mit_fehler)
    generator.erzeuge(session, site, JETZT + timedelta(hours=1), rechtliches=RECHT, oeffentlich=True, basis_url=BASIS)
    assert html(site, pfad) == vorher  # alte Fassung bleibt stehen
    assert (site / "daten.json").exists() and "Einzelseiten nicht erzeugt" in caplog.text


@pytest.mark.req("B17", ak=[2])
def test_b17_app_daten_tragen_echte_adressen_fuer_links(live):
    """Die App verlinkt Loipen und Gebiete auf ihre echten Adressen (Hash-Route bleibt als data-h)."""
    _, site = live
    regionen = daten(site)
    g_pfad, l_pfad = seiten.adressen({r["region"]["slug"]: r for r in regionen})
    n = 0
    for r in regionen:
        for g in r["gebiete"]:
            assert g["pfad"] == g_pfad[g["slug"]]
            for l in g["loipen"]:
                assert l["pfad"] == l_pfad[l["id"]]
                n += 1
    assert n > 0
    js = (site / "app.js").read_text(encoding="utf-8")
    assert "data-h=" in js


@pytest.mark.req("B17", ak=[1, 5])
def test_b17_regionsseite_montafon_mit_untergebieten_und_allen_loipen(live):
    """Regionsseite /region/montafon/: 37 Loipen in 7 Gebieten (Fixture 17.12.2026), Gebietsseiten unveraendert."""
    _, site = live
    seite = html(site, "region/montafon")
    assert "37 Loipen in 7 Gebieten" in seite and "<h1>Langlaufen in Montafon</h1>" in seite.replace("\n", "")
    assert seite.count('class="st ') == 7 + 37  # 7 Untergebiete, 37 Loipen
    for g in ("montafon-vandans", "montafon-gaschurn", "montafon-silvretta"):
        assert (site / seiten.gebiet_pfad(g) / "index.html").is_file()
    assert f'href="{seiten.gebiet_pfad("montafon-vandans")}/"' in seite or "Vandans und St. Anton" in seite
    assert "region/montafon/" in (site / "sitemap.xml").read_text(encoding="utf-8")
    assert 'href="region/montafon/"' in html(site, "gebiete")
    assert "./#/loipen?region=montafon" in seite  # Live-Ansicht: App-Liste mit Regionsfilter
    assert not (site / "region" / "index.html").exists()


@pytest.mark.req("B17", ak=1)
def test_loipengebuehr_steht_auf_jeder_statischen_loipenseite(live):
    """Die Kachel war leer: Ein zweiter Eintrag "gebuehr" ueberschrieb die aufbereitete Angabe (GUI-Durchgang 22.12.2026)."""
    _, site = live
    regionen = daten(site)
    _, l_pfad = seiten.adressen({r["region"]["slug"]: r for r in regionen})
    for r in regionen:
        for g in r["gebiete"]:
            if g["loipen"]:
                wort = re.search(r"<small>Loipengebühr</small><b>([^<]*)</b>", html(site, l_pfad[g["loipen"][0]["id"]])).group(1)
                eur = (g.get("loipengebuehr") or {}).get("eur")
                assert wort == ("unbekannt" if eur is None else "nein" if eur == 0 else "ja"), g["name"]
