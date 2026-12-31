"""Testumgebung ohne NAS (docs/testumgebung.md): Umleitung im Fetcher und Attrappe.

Der grosse Ende-zu-Ende-Test im Docker-Stack steht in tests/stack/. Hier laeuft dasselbe ohne Docker:
echter HoeflicherFetcher mit Umleitung -> Attrappe auf localhost -> Adapter, Wetter, Datenbank.
"""

import http.server
import threading
import urllib.error
import urllib.request

import httpx
import pytest
from sqlalchemy import func, select

from loipen.ablauf import rufe_quelle_ab
from loipen.fetcher import HoeflicherFetcher
from loipen.konfig import CONFIG_DIR, lade_und_abgleichen
from loipen.models import Loipe, Quelle, Wetter
from loipen.wetter import aktualisiere_wetter
from tests.stack import attrappe


def test_umleitung_schreibt_jede_url_auf_den_testserver_um():
    gesehen = []

    def handler(request):
        gesehen.append(str(request.url))
        return httpx.Response(200, text="User-agent: *\nAllow: /\n" if request.url.path == "/robots.txt" else "ok")

    f = HoeflicherFetcher("UA", 0, transport=httpx.MockTransport(handler), umleitung="http://attrappe:8080/")
    assert f.get("https://www.tegernsee.com/langlaufen/1") == "ok"
    f.get_bytes("https://module.tourinfra.com/chiemgau/inc/ajax.php?ajaxtype=getLoipenmanager")
    assert gesehen == [
        "http://attrappe:8080/robots.txt",
        "http://attrappe:8080/www.tegernsee.com/langlaufen/1",
        "http://attrappe:8080/module.tourinfra.com/chiemgau/inc/ajax.php?ajaxtype=getLoipenmanager",
    ]


def test_ohne_umleitung_bleibt_die_url_unveraendert():
    assert HoeflicherFetcher("UA", 0).ziel("https://www.aschau.de/x?y=1") == "https://www.aschau.de/x?y=1"


@pytest.fixture(scope="module")
def server():
    attrappe.Attrappe.quellen = attrappe.lade_quellen(CONFIG_DIR)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), attrappe.Attrappe)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


def _get(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def test_attrappe_kennt_alle_quellen_und_simuliert_ausfall(server):
    assert _get(f"{server}/www.tegernsee.com/langlaufen")[0] == 200
    assert _get(f"{server}/www.aschau.de/schneebericht-sachrang")[0] == 200
    assert _get(f"{server}/module.tourinfra.com/chiemgau/inc/ajax.php?ajaxtype=getLoipenmanager")[0] == 200
    assert _get(f"{server}/www.unbekannt.de/x")[0] == 404
    _get(f"{server}/_steuerung?ausfall=sachrang&offen=1")
    try:
        assert _get(f"{server}/www.aschau.de/schneebericht-sachrang")[0] == 503
        seite = _get(f"{server}/www.tegernsee.com/a-ringseeloipe-42-km-skating-u-klassisch")[1]
        assert attrappe.OFFEN in seite and attrappe.GESCHLOSSEN not in seite
    finally:
        _get(f"{server}/_steuerung")


def test_worker_ablauf_gegen_die_attrappe(session, server):
    """Wie ein Worker-Lauf im Teststack: alle Quellen und das Wetter ueber HTTP aus der Attrappe."""
    lade_und_abgleichen(session)
    f = HoeflicherFetcher("LoipenBot-Test", 0, umleitung=server)
    for q in session.scalars(select(Quelle).where(Quelle.enabled).order_by(Quelle.key)).all():  # B30: ohne achensee
        lauf = rufe_quelle_ab(session, q, f)
        assert lauf.fehler is None and lauf.gefunden > 0, q.key
    wetter = aktualisiere_wetter(session, f)
    assert wetter.messungen > 0 and wetter.vorhersagen > 0
    # + tirol, kitzbueheler-alpen, langlaufdorf, berchtesgaden, tannheimer, seefeld, kufsteinerland, kaiserwinkl,
    #   (achensee ist abgelehnt, B30) dolomiti-nordicski, opendatahub, engadin, davos-klosters, goms, gastein, ramsau, seefeld-tourinfra, myswitzerland
    #   + 12 hinter "7 + 6 + 10": P99 Burgberg, Rettenberg, Sonthofen (25.12.)
    assert session.scalar(select(func.count()).select_from(Loipe)) == 253 + 75 + 26 + 9 + 7 + 4 + 701 + 71 + 5 + 6 + 21 + 49 + 21 + 23 + 118 + 190 \
        + 27 + 15 + 2 + 8 + 1 \
        + 75 \
        + 246 \
        + 108 + 36 + 39 + 15 + 42 + 42 + 340 + 15 + 6 + 89 \
        + 7 + 6 + 10 + 12 \
        + 6 + 14 + 11 + 11 + 10 + 20 \
        + 40 + 7 + 7 \
        + 59 + 21 \
        + 14 + 3 + 10 + 19 + 3 + 12 + 26 + 6 + 2  + 7 + 40 + 6 + 26 \
        + 12 + 39 + 140 + 2 + 49 + 22 + 9 + 5 + 22 + 79 + 27 + 249 + 12 + 37 + 7 + 1 + 171 + 117 + 6 + 57 + 268 + 83 + 3 + 9 + 5 + 164 + 22 + 176 + 76 + 23 + 5 + 8 + 82 + 17 + 21  # P106 Reit im Winkl 21; P109 Allgäu 18, dafür die Handloipe Unteregg weniger (31.12.); P107, P108, P110 Schweiz, Österreich, Bayern und Sachsen 82 (31.12.); P104 Notschrei; Altenberg 23 (25.12.); Martell 8 (27.12.);  P100-P102 Bayern und Baden-Württemberg 72 plus 4 im Tölzer Land, dafür zwei OSM-Netze weniger (25.12.); P95-P99 Allgäu 176 (25.12.); sieben OSM-Netze weniger (25.12.); P92-P94 Netzseiten 22, P82 Böhmerwald 12, ein OSM-Netz weniger (25.12.); P86-P90 Gemeindeseiten 164 (24.12.); P72 Oberreute 5; P71 Scheidegg 3, Bregenzerwald-Loipenbericht 9 (24.12.); P85 OSM-Netze Alpen; P29 neun Orte und P80-P84 (40+11+2+7+4+22+158+4+6+2) 24.12.; P64 Wintersport-Arena Sauerland, P65 Hohtann-Belchen 23.12.; P58 Toelzer Land, P70 Schweiz-Zweitweg 19.12.; P63 Damuels-Mellau, P62 Montafon, P61 Oberwiesenthal, P60 Loipenportal Thueringer Wald/Sauerland, P59 Berchtesgaden 17.12.; P57 chiemgau-web 17.12.; P56 Pfaffenwinkel 13.12.; P55 Ebersberger Land (2+2+1) 13.12.; P54 Kaunertal 11.12.; P53 Muensingen 10.12.; Frankenwald 10.12.; Passauer Land 09.12.; P46 Fraenkische Schweiz, P47 OSM-Lage; Handloipen Oberaudorf/Kiefersfelden; P31: Oetztal bis Paznaun; P32: Innsbruck, Hall-Wattens, Silberregion Karwendel; P33: Osttirol, Zugspitz Arena; P38: Allgaeu; P49-P51: Nordschwarzwald (Verein, Portal), Hochschwarzwald (Schwäbische Alb: Sphäre abgelehnt, B30)
    assert session.scalar(select(func.count()).select_from(Wetter)) == wetter.messungen + wetter.vorhersagen


def test_live_aufzeichnung_kuerzt_zu_lange_dateinamen(tmp_path):
    """02.12.2026: GeoSphere-Abfragen mit langer Stationsliste brachen die Aufzeichnung ab (Errno 36)."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import live_pruefung

    a = live_pruefung.Aufzeichner(None, tmp_path)
    url = "https://dataset.api.hub.geosphere.at/v1/station/historical/klima-v2-1d?station_ids=" + ",".join(
        str(i) for i in range(10000, 10200))
    datei = a._datei(url)
    assert len(datei.name) < 200 and datei.name.startswith("v1_station_historical_klima-v2-1d__")
    assert datei == a._datei(url) and datei != a._datei(url + ",1")
    a._speichere(url, b"x")
    assert datei.read_bytes() == b"x"


def test_live_pruefung_403_der_quelle_ist_nur_warnung():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import live_pruefung
    assert live_pruefung.ist_sperre("HttpFehler: https://www.kleinwalsertal.com/x: HTTP 403")
    assert not live_pruefung.ist_sperre("HttpFehler: https://example.org/x: HTTP 500")
    assert not live_pruefung.ist_sperre(None)


def test_live_pruefung_0_loipen_nur_wegen_403_ist_warnung():
    """Hochschwarzwald 09.-12.12.2026: alle Seiten HTTP 403 vom Runner, keine Fehlermeldung, aber 0 Loipen."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import live_pruefung
    w = ["Seite 1 nicht gelesen: https://www.hochschwarzwald.de/a: HTTP 403",
         "Seite 2 nicht gelesen: https://www.hochschwarzwald.de/b: HTTP 403"]
    assert live_pruefung.ist_sperre(None, 0, w)
    assert not live_pruefung.ist_sperre(None, 5, w)
    assert not live_pruefung.ist_sperre(None, 0, w + ["Seite 3 nicht gelesen: HTTP 500"])
    assert not live_pruefung.ist_sperre(None, 0, [])
    # 24.12.2026: der Adapter haengt bei 0 Loipen noch "Nur 0 Loipen gefunden" an, das darf die Sperre nicht verdecken
    assert live_pruefung.ist_sperre(None, 0, w + ["Nur 0 Loipen gefunden, Seitenaufbau geaendert?"])
    assert not live_pruefung.ist_sperre(None, 0, ["Nur 0 Loipen gefunden, Seitenaufbau geaendert?"])


def test_live_pruefung_gesperrter_hochschwarzwald_bleibt_warnung_im_echten_abruf(session):
    """Probelauf 24.12.2026: ablauf.py haengt an die 403-Warnungen noch eigene Folgewarnungen an."""
    import sys
    from pathlib import Path

    from sqlalchemy import select

    from loipen.ablauf import rufe_quelle_ab
    from loipen.fetcher import HttpFehler
    from loipen.konfig import lade_und_abgleichen
    from loipen.models import Quelle

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import live_pruefung

    class Gesperrt:
        def get(self, url):
            raise HttpFehler(url, 403)

    lade_und_abgleichen(session)
    q = session.scalars(select(Quelle).where(Quelle.key == "hochschwarzwald")).one()
    lauf = rufe_quelle_ab(session, q, Gesperrt())
    assert lauf.gefunden == 0
    assert live_pruefung.ist_sperre(lauf.fehler, lauf.gefunden, lauf.warnungen), lauf.warnungen


def test_live_pruefung_bekannte_stoerung_mit_ablauf():
    """Prueferplan 13.12.2026 Schritt 1: bekannte Stoerung = Warnung, nach Ablaufdatum wieder Problem."""
    import sys
    from datetime import date
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import live_pruefung
    bekannte = [{"quelle": "chiemgau", "muster": "HTTP 410", "grund": "x", "bis": date(2027, 1, 15)}]
    e, ab = live_pruefung.bekannte_stoerung("chiemgau", "Quelle chiemgau: HttpFehler: ...: HTTP 410", bekannte,
                                            date(2026, 12, 13))
    assert e and not ab
    e, ab = live_pruefung.bekannte_stoerung("chiemgau", "Quelle chiemgau: HTTP 410", bekannte, date(2027, 1, 16))
    assert e and ab
    assert live_pruefung.bekannte_stoerung("tegernsee", "HTTP 410", bekannte, date(2026, 12, 13)) == (None, False)
    assert live_pruefung.bekannte_stoerung("chiemgau", "0 Loipen", bekannte, date(2026, 12, 13)) == (None, False)


def test_bekannte_stoerungen_datei_gueltig():
    """Jeder Eintrag in config/bekannte-stoerungen.yaml hat Quelle aus sources.yaml, Muster, Grund und Ablaufdatum."""
    import sys
    from datetime import date
    from pathlib import Path

    import yaml

    wurzel = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(wurzel / "scripts"))
    import live_pruefung
    quellen = {q["key"] for q in yaml.safe_load((wurzel / "config" / "sources.yaml").read_text(encoding="utf-8"))["quellen"]}
    for e in live_pruefung.lade_bekannte():
        assert e["quelle"] in quellen, e
        assert e.get("muster") and e.get("grund"), e
        assert isinstance(e["bis"], date), e
