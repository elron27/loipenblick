"""Betreiber-Bereich (E-50): Besucherzahlen (M12) und Push an die Geraete des Betreibers (M13).

Der Push-Dienst ist ein kleiner Server im Test. Er bekommt die echten verschluesselten Nachrichten des PHP-Teils; der Test
prueft den Ausweis (VAPID, RFC 8292) und entschluesselt sie wie ein Browser (RFC 8291). Im Browser liefert eine Attrappe das
Abo, weil Chromium im Test keinen Push-Dienst erreicht; die Nachricht selbst geht ueber das Entwicklerwerkzeug an den echten
Service Worker.
"""

import base64
import json
import os
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from loipen.generator import STATIC
from loipen.generator import zaehler as zaehler_vorlage
from tests.test_abo_ui import browser, neue_seite  # noqa: F401  (Fixture und Helfer)
from tests.test_meldungen_php import PASSWORT, webspace_starten
from tests.test_meldungen_uebersicht import foto as _foto
from tests.test_meldungen_uebersicht import hinweis, post, token, warte

pytestmark = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")

GEBIETE = {"gebiete": {"tegernsee": "Tegernsee"}, "loipen": {"1": ["Ringseeloipe", "tegernsee"]}}


def foto(page, name):
    if os.environ.get("LOIPEN_SCREENSHOTS"):
        page.wait_for_timeout(1200)  # Einblenden abwarten
    _foto(page, name)


def b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class Geraet:
    """Was ein Browser beim Einschalten erzeugt: Adresse beim Push-Dienst, Schluesselpaar und Geheimnis."""

    def __init__(self, url: str):
        self.url, self.auth = url, b"0123456789abcdef"
        self.privat = ec.generate_private_key(ec.SECP256R1())
        self.punkt = self.privat.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)

    @property
    def daten(self) -> dict:
        return {"url": self.url, "p": b64(self.punkt), "a": b64(self.auth)}

    def lies(self, inhalt: bytes) -> dict:
        salz, laenge, ihr = inhalt[:16], inhalt[20], inhalt[21:86]
        assert laenge == 65
        gemeinsam = self.privat.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ihr))
        hkdf = lambda n, salz, info, k: HKDF(hashes.SHA256(), n, salz, info).derive(k)  # noqa: E731
        ikm = hkdf(32, self.auth, b"WebPush: info\0" + self.punkt + ihr, gemeinsam)
        roh = AESGCM(hkdf(16, salz, b"Content-Encoding: aes128gcm\0", ikm)).decrypt(
            hkdf(12, salz, b"Content-Encoding: nonce\0", ikm), inhalt[86:], None)
        assert roh.endswith(b"\x02")
        return json.loads(roh[:-1])


@pytest.fixture
def dienst():
    """Push-Dienst-Attrappe: antwortet je Pfad mit dem eingestellten Status und merkt sich die Anfragen."""
    d = SimpleNamespace(anfragen=[], status={})

    class Attrappe(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            d.anfragen.append(SimpleNamespace(pfad=self.path, kopf=dict(self.headers),
                                              inhalt=self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(d.status.get(self.path, 201))
            self.end_headers()

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Attrappe)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    d.url = f"http://127.0.0.1:{server.server_port}"
    yield d
    server.shutdown()


@pytest.fixture
def ws(tmp_path):
    with webspace_starten(tmp_path, passwort=PASSWORT, stunden=168) as w:
        yield w


def zaehler_dazu(ws):
    """Ordner zaehler/ neben abo/, wie ihn das NAS hochlaedt, mit zwei Tagen Daten."""
    ordner = ws.wurzel / "zaehler"
    shutil.copytree(zaehler_vorlage.PHP, ordner)
    (ordner / "einstellungen.php").write_text(zaehler_vorlage.php_json(zaehler_vorlage.einstellungen(PASSWORT, "x", True)))
    (ordner / "ziele.php").write_text(zaehler_vorlage.php_json(GEBIETE))
    (ordner / "daten").mkdir()
    heute = time.strftime("%Y-%m-%d", time.localtime())
    tag = {"aufrufe": 1200, "besucher": 40, "einstiege": 30, "seiten": {"heute": 700, "loipe": 500}, "gebiete": {"tegernsee": 500},
           "loipen": {"1": 480, "77": 20}, "herkunft": {"Google": 20, "direkt": 10}, "geraete": {"handy": 25, "app": 5},
           "dauer": {"seiten": {"heute": [18000, 600], "loipe": [42000, 400]}, "gebiete": {"tegernsee": [42000, 400]}, "loipen": {"1": [42000, 400]}}}
    for monat, tage in {heute[:7]: {heute: tag}, "2026-01": {"2026-01-05": {**tag, "besucher": 7}, "2026-01-06": tag}}.items():
        (ordner / "daten" / f"monat-{monat}.php").write_text("<?php exit; ?>\n" + json.dumps(tage))
    return heute


# ---------- M12: Besucher ----------

@pytest.mark.req("M12", ak=[1, 2])
def test_m12_besucherzahlen_mit_derselben_anmeldung(ws, monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Berlin")
    time.tzset()
    t = token(ws)
    assert post(ws, aktion="besucher", token=t).status_code == 404  # kein Zaehler auf dieser Seite
    assert post(ws, aktion="kurz", token=t).json() == {"ok": True, "offen": 0, "besucher": None}
    heute = zaehler_dazu(ws)
    ws.melden()
    assert post(ws, aktion="besucher", token="falsch").status_code == 401 and post(ws, aktion="kurz").status_code == 401
    assert post(ws, aktion="kurz", token=t).json() == {"ok": True, "offen": 1, "besucher": 40}
    d = post(ws, aktion="besucher", token=t).json()
    assert d["monat"] == heute[:7] and d["heute"] == [40, 1200] and d["tage"] == [[heute, 40, 1200]]
    assert d["listen"]["loipen"] == [["Ringseeloipe (Tegernsee)", 480, 105], ["Loipe nicht mehr im Bestand", 20, None]]
    assert d["listen"]["seiten"] == [["Heute", 700, 30], ["Loipenseiten", 500, 105]] and d["dauer"] == 60 and d["listen"]["geraete"][0] == ["Handy", 25]
    alt = post(ws, aktion="besucher", token=t, monat="2026-01").json()
    assert alt["besucher"] == 47 and alt["heute"] == [40, 1200] and len(alt["tage"]) == 2
    assert post(ws, aktion="besucher", token=t, monat="../x").json()["monat"] == heute[:7]


@pytest.mark.req("M12", ak=[6])
def test_m12_zeitraum_heute_gestern_7_tage(ws, monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Berlin")
    time.tzset()
    t = token(ws)
    heute = zaehler_dazu(ws)
    ws.melden()
    d = post(ws, aktion="besucher", token=t, zeitraum="heute").json()
    assert d["zeitraum"] == "heute" and d["tage"] == [[heute, 40, 1200]] and d["listen"]["herkunft"][0] == ["Google", 20]
    g = post(ws, aktion="besucher", token=t, zeitraum="gestern").json()
    assert g["zeitraum"] == "gestern" and g["tage"] == [] and g["listen"]["herkunft"] == [] and g["heute"] == [40, 1200]
    w = post(ws, aktion="besucher", token=t, zeitraum="7tage").json()
    assert w["zeitraum"] == "7tage" and w["besucher"] == 40
    assert post(ws, aktion="besucher", token=t, zeitraum="x").json()["zeitraum"] == "monat"
    assert len(post(ws, aktion="besucher", token=t, alle="1").json()["listen"]["loipen"]) == 2


@pytest.mark.req("M12", ak=[8])
def test_m12_gesamt_seit_zaehlbeginn_mit_verlauf(ws, monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Berlin")
    time.tzset()
    t = token(ws)
    heute = zaehler_dazu(ws)
    d = post(ws, aktion="besucher", token=t, zeitraum="gesamt").json()
    assert d["zeitraum"] == "gesamt" and d["besucher"] == 40 + 7 + 40 and d["aufrufe"] == 3600
    assert d["seit"] == "2026-01-05" and d["herkunft_ab"] == "2026-01-05" and d["dauer_ab"] != ""
    assert d["verlauf"] == [["2026-01", 47, 2400, 2], [heute[:7], 40, 1200, 1]] and len(d["tage"]) == 3
    assert d["listen"]["herkunft"][0][0] == "Google"


# ---------- M13: Push ----------

@pytest.mark.req("M13", ak=[1, 2, 3])
def test_m13_neue_meldung_kommt_verschluesselt_auf_das_geraet(ws, dienst):
    g = Geraet(dienst.url + "/geraet-1")
    t = token(ws)
    stand = post(ws, aktion="push", token=t, url=g.url).json()
    assert stand["an"] is False and stand["geraete"] == 0 and stand["ntfy"] is True
    ws.melden(text="vorher")
    assert dienst.anfragen == []  # ohne Einschalten kein Push
    r = post(ws, aktion="push_an", token=t, **g.daten).json()
    assert r["an"] is True and r["geraete"] == 1 and r["schluessel"] == stand["schluessel"]
    mid = ws.melden(text="Oben Neuschnee", von="127.0.0.2").json()["meldung"]["id"]
    a = dienst.anfragen[-1]
    assert b"Neuschnee" not in a.inhalt and a.kopf["Content-Encoding"] == "aes128gcm" and int(a.kopf["TTL"]) > 0
    n = g.lies(a.inhalt)
    assert "Ringseeloipe (Tegernsee)" in n["text"] and "Oben Neuschnee" in n["text"]
    assert n["seite"] == "abo/pruefen.php#meldungen" and n["marke"] == mid
    # Ausweis: vom Schluessel signiert, den der Browser beim Einschalten bekam
    ausweis = dict(x.strip().split("=", 1) for x in a.kopf["Authorization"].removeprefix("vapid ").split(","))
    assert ausweis["k"] == r["schluessel"]
    kopf, last, sig = ausweis["t"].split(".")
    sig = unb64(sig)
    assert len(sig) == 64
    ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), unb64(ausweis["k"])).verify(
        encode_dss_signature(int.from_bytes(sig[:32]), int.from_bytes(sig[32:])), f"{kopf}.{last}".encode(), ec.ECDSA(hashes.SHA256()))
    last = json.loads(unb64(last))
    assert last["aud"] == dienst.url and last["sub"] == ws.url and 0 < last["exp"] - time.time() <= 86400
    # Beanstandung und Hinweis "Angabe falsch?" kommen auch, die Kontaktadresse nie
    ws.beanstanden(mid, von="127.0.0.3")
    assert "beanstandet" in g.lies(dienst.anfragen[-1].inhalt)["titel"]
    hinweis(ws)
    n = g.lies(dienst.anfragen[-1].inhalt)
    assert "Schranke zu" in n["text"] and "gast@example.org" not in json.dumps(n) and len(dienst.anfragen) == 3


@pytest.mark.req("M13", ak=1)
def test_m13_ausweis_ist_immer_gueltig(ws, dienst):
    """r und s haben mal 31, 32 oder 33 Bytes im DER; viele Signaturen treffen alle Faelle."""
    g = Geraet(dienst.url + "/g")
    t = token(ws)
    k = unb64(post(ws, aktion="push_an", token=t, **g.daten).json()["schluessel"])
    for _ in range(60):
        assert post(ws, aktion="push_test", token=t, url=g.url).status_code == 200
    for a in dienst.anfragen:
        kopf, last, sig = a.kopf["Authorization"].split("t=")[1].split(",")[0].split(".")
        sig = unb64(sig)
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), k).verify(
            encode_dss_signature(int.from_bytes(sig[:32]), int.from_bytes(sig[32:])), f"{kopf}.{last}".encode(), ec.ECDSA(hashes.SHA256()))
        assert g.lies(a.inhalt)["titel"] == "Loipenblick: Test"


@pytest.mark.req("M13", ak=[2, 4])
def test_m13_abschalten_je_geraet_und_ueber_ntfy(ws, dienst):
    a, b = Geraet(dienst.url + "/a"), Geraet(dienst.url + "/b")
    t = token(ws)
    for g in (a, b):
        post(ws, aktion="push_an", token=t, **g.daten)
    assert post(ws, aktion="push_an", token=t, **a.daten).json()["geraete"] == 2  # noch einmal gemeldet: kein doppelter Eintrag
    r = post(ws, aktion="push_aus", token=t, url=a.url).json()
    assert r["an"] is False and r["geraete"] == 1
    ws.melden()
    assert [x.pfad for x in dienst.anfragen] == ["/b"] and len(ws.ntfy) == 1
    # ntfy aus: der Push bleibt weg, und auch das NAS holt ihn nicht nach
    assert post(ws, aktion="push_ntfy", token=t, an="0").json()["ntfy"] is False
    post(ws, aktion="push_aus", token=t, url=b.url)
    mid = ws.melden(von="127.0.0.2").json()["meldung"]["id"]
    ws.beanstanden(mid, von="127.0.0.3")
    hinweis(ws)
    assert len(ws.ntfy) == 1 and len(dienst.anfragen) == 1
    e = ws.export()
    assert not any("loeschlink" in x for x in e) and [x["push"] for x in e if x["typ"] == "meldung"] == [False]
    assert len(ws.mail_liste()) == 2  # die Mails kommen weiter
    assert post(ws, aktion="push_ntfy", token=t, an="1").json()["ntfy"] is True
    ws.melden(von="127.0.0.4")
    assert len(ws.ntfy) == 2


@pytest.mark.req("M13", ak=3)
def test_m13_verschwundene_geraete_fallen_heraus_und_fehler_halten_nichts_auf(ws, dienst):
    g, weg, kaputt = (Geraet(dienst.url + p) for p in ("/gut", "/weg", "/kaputt"))
    dienst.status = {"/weg": 410, "/kaputt": 500}
    t = token(ws)
    for x in (weg, kaputt, g):
        post(ws, aktion="push_an", token=t, **x.daten)
    assert ws.melden().status_code == 200
    assert sorted(x.pfad for x in dienst.anfragen) == ["/gut", "/kaputt", "/weg"]
    assert post(ws, aktion="push", token=t, url=weg.url).json() | {"schluessel": ""} == {
        "ok": True, "schluessel": "", "geraete": 2, "an": False, "ntfy": True}
    assert post(ws, aktion="push_test", token=t, url=kaputt.url).status_code == 502
    # ntfy aus und kein Geraet erreicht: das NAS meldet die Meldung mit dem Loeschlink nach
    post(ws, aktion="push_ntfy", token=t, an="0")
    post(ws, aktion="push_aus", token=t, url=g.url)
    ws.melden(von="127.0.0.2")
    assert "loeschlink" in ws.export()[-1] and len(ws.ntfy) == 1
    # das letzte Geraet gibt es nicht mehr (App geloescht): ntfy kommt wieder
    dienst.status["/kaputt"] = 410
    ws.melden(von="127.0.0.3")
    assert len(ws.ntfy) == 2 and post(ws, aktion="push", token=t).json()["ntfy"] is True


@pytest.mark.req("M13", ak=[1, 5])
def test_m13_nur_angemeldet_und_nur_bekannte_push_dienste(ws, dienst):
    g = Geraet(dienst.url + "/g")
    for aktion in ("push", "push_an", "push_aus", "push_test", "push_ntfy"):
        assert post(ws, aktion=aktion, **g.daten).status_code == 401
    t = token(ws)
    for falsch in ({"url": "http://example.org/x"}, {"url": "https://example.org/x"}, {"url": "https://fcm.googleapis.com.example.org/x"},
                   {"url": "https://example.org/https://fcm.googleapis.com/x"}, {"url": "https://x@example.org/fcm.googleapis.com/"},
                   {"url": "https://fcm.googleapis.com/x\r\nHost: y"}, {"p": b64(b"\x04" + b"1" * 64)}, {"p": ""}, {"a": b64(b"kurz")}):
        assert post(ws, aktion="push_an", token=t, **{**g.daten, **falsch}).status_code == 400, falsch
    for gut in ("https://fcm.googleapis.com/fcm/send/abc", "https://web.push.apple.com/abc", "https://updates.push.services.mozilla.com/wpush/v2/a",
                "https://wns2-par02p.notify.windows.com/w/?token=a"):
        assert post(ws, aktion="push_an", token=t, **{**g.daten, "url": gut}).status_code == 200, gut
    post(ws, aktion="push_ntfy", token=t, an="0")
    ordner = ws.wurzel / "abo" / "daten"
    for name in ("push_schluessel.php", "push_geraete.php", "push_ntfy.php"):
        assert (ordner / name).read_text().startswith("<?php exit; ?>")
    # neues Passwort: kein Geraet bekommt mehr etwas, dafuer kommt ntfy wieder
    datei = ws.wurzel / "abo" / "einstellungen.php"
    datei.write_text(datei.read_text().replace("'pruefen_pbkdf2' => '", "'pruefen_pbkdf2' => 'f"))
    warte(lambda: post(ws, aktion="push", token=t).status_code == 401)
    ws.melden()
    assert len(ws.ntfy) == 1 and (ordner / "push_geraete.php").read_text() == "<?php exit; ?>\n"


# ---------- Im Browser ----------

ABO_ATTRAPPE = """
(() => {
  const daten = %s;
  const neu = () => ({endpoint: daten.url, options: {applicationServerKey: JSON.parse(sessionStorage.getItem('abo'))}, unsubscribe: async () => { sessionStorage.removeItem('abo'); return true; },
                      toJSON: () => ({endpoint: daten.url, keys: {p256dh: daten.p, auth: daten.a}})});
  Object.defineProperty(Notification, 'permission', {get: () => 'granted'});  // chrome-headless-shell sagt immer denied
  PushManager.prototype.getSubscription = async () => sessionStorage.getItem('abo') ? neu() : null;
  PushManager.prototype.subscribe = async (o) => {
    if (!o.userVisibleOnly || o.applicationServerKey.length !== 65) throw new Error('falsch');
    sessionStorage.setItem('abo', JSON.stringify([...o.applicationServerKey])); return neu();
  };
})();
"""


# Der Browser ohne Fenster in der CI (chrome-headless-shell) erlaubt nie Mitteilungen. Deshalb schreibt der Service Worker im Test mit,
# was er anzeigen will, und zeigt es zusaetzlich an, wo der Browser das kann.
MITSCHREIBEN = """
const zeigen = self.registration.showNotification.bind(self.registration);
self.registration.showNotification = async (titel, o) => {
  for (const c of await self.clients.matchAll({includeUncontrolled: true})) c.postMessage({gezeigt: [titel, o.body, o.data.seite]});
  await zeigen(titel, o).catch(() => null);
};
"""


def app_dazu(ws):
    """Service Worker und Gestaltung der App, ohne die Liste der vorab geladenen Dateien (die gibt es hier nicht)."""
    sw = (STATIC / "sw.js").read_text(encoding="utf-8").replace("addAll(SCHALE)", "addAll([])")
    (ws.wurzel / "sw.js").write_text(MITSCHREIBEN + sw, encoding="utf-8")
    shutil.copy(STATIC / "app.css", ws.wurzel / "app.css")
    (ws.wurzel / "icon-192.png").write_bytes(b"")


def anmelden(page, ws, ort=""):
    page.goto(f"{ws.url}/abo/pruefen.php{ort}")
    page.fill("input[name=passwort]", PASSWORT)
    page.click("text=Anmelden")
    page.wait_for_selector("#bereiche:not([hidden])")


@pytest.mark.req("M13", ak=[1, 2, 3, 6])
def test_m13_im_browser_einschalten_empfangen_und_abmelden(browser, ws, dienst):
    app_dazu(ws)
    g = Geraet(dienst.url + "/handy")
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    ctx.grant_permissions(["notifications"], origin=ws.url)
    page.add_init_script(ABO_ATTRAPPE % json.dumps(g.daten))
    anmelden(page, ws, "#push")
    schalter = page.locator("#push-hier")
    schalter.wait_for()
    assert schalter.get_attribute("aria-checked") == "false" and page.locator("#push-test").count() == 0
    foto(page, "handy-push-aus")
    schalter.click()
    page.locator("#push-hier[aria-checked=true]").wait_for()
    foto(page, "handy-push-an")
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    page.click("#push-test")
    warte(lambda: page.wait_for_timeout(50) or dienst.anfragen)
    nachricht = json.dumps(g.lies(dienst.anfragen[0].inhalt))
    # genau diese Nachricht an den echten Service Worker
    cdp = ctx.new_cdp_session(page)
    da = []
    cdp.on("ServiceWorker.workerRegistrationUpdated", lambda e: da.extend(e["registrations"]))
    cdp.send("ServiceWorker.enable")
    warte(lambda: page.wait_for_timeout(50) or da)
    page.evaluate("window.gezeigt = []; navigator.serviceWorker.addEventListener('message', e => e.data.gezeigt && gezeigt.push(e.data.gezeigt))")
    ws.melden(text="ganz neu")
    page.click("#bereiche a[href='#meldungen']")
    cdp.send("ServiceWorker.deliverPushMessage", {"origin": ws.url, "registrationId": da[0]["registrationId"], "data": nachricht})
    page.locator("#karte", has_text="ganz neu").wait_for()  # der offene Bereich laedt gleich neu
    warte(lambda: page.wait_for_timeout(50) or page.evaluate("gezeigt.length"))
    assert page.evaluate("gezeigt") == [["Loipenblick: Test", "So kommen neue Meldungen an.", "abo/pruefen.php#meldungen"]]
    # nach dem Neuladen bleibt der Schalter an, Abmelden beendet den Push auf diesem Geraet
    page.reload()
    page.click("#bereiche a[href='#push']")
    page.locator("#push-hier[aria-checked=true]").wait_for()
    # Webspace hat einen neuen Schluessel (Datenordner neu): die Seite richtet das Abo beim naechsten Start neu ein
    alt = page.evaluate("sessionStorage.getItem('abo')")
    (ws.wurzel / "abo" / "daten" / "push_schluessel.php").unlink()
    page.reload()
    warte(lambda: page.evaluate("sessionStorage.getItem('abo')") not in (alt, None))
    page.locator("#push-hier[aria-checked=true]").wait_for()
    page.click("#abmelden")
    page.wait_for_selector(".anmelden")
    vorher = len(dienst.anfragen)
    ws.melden(von="127.0.0.2")
    assert len(dienst.anfragen) == vorher and page.evaluate("localStorage.getItem('loipenblick-push')") is None
    assert page.fehler == []
    ctx.close()


@pytest.mark.req("M13", ak=6)
def test_m13_gesperrte_mitteilungen_werden_erklaert(browser, ws):
    app_dazu(ws)
    ctx, page = neue_seite(browser, 390, 844, handy=True)
    page.add_init_script("Notification.requestPermission = async () => 'denied'")
    anmelden(page, ws, "#push")
    page.click("#push-hier")
    page.locator(".fehlertext", has_text="gesperrt").wait_for()
    assert page.get_attribute("#push-hier", "aria-checked") == "false"
    page.click("#push-ntfy")
    page.locator("#push-ntfy[aria-checked=false]").wait_for()
    assert page.locator("#push-stumm").is_visible()
    ctx.close()


@pytest.mark.req("M12", ak=[2, 3, 7, 8])
def test_m12_besucher_im_browser(browser, ws):
    app_dazu(ws)
    zaehler_dazu(ws)
    for breite, hoehe, handy in ((390, 844, True), (1280, 900, False)):
        ctx, page = neue_seite(browser, breite, hoehe, handy=handy)
        anmelden(page, ws)
        assert page.evaluate("localStorage.getItem('loipen_nicht_zaehlen')") == "1"
        page.click("#bereiche a[href='#besucher']")
        page.wait_for_selector("#summen")
        assert page.inner_text("#heute .stat >> nth=0").split() == ["40", "Besucher", "heute"] and "1.200" in page.inner_text("#heute")
        foto(page, "handy-besucher" if handy else "desktop-besucher")
        assert page.evaluate("document.documentElement.scrollWidth") <= breite
        assert "1:00 min" in page.inner_text("#summen")
        zeile = page.locator(".listen tr", has_text="Ringseeloipe")
        assert zeile.locator("td").all_inner_texts()[1:] == ["480", "1:45 min"]
        assert page.get_attribute("#zr-heute", "aria-pressed") == "true" and page.locator("#monat").count() == 0  # Standard: heute
        page.click("#zr-gestern")
        page.wait_for_selector("#zr-gestern[aria-pressed=true]")
        assert "Noch nichts gezählt" in page.inner_text(".listen") and "gestern" in page.inner_text(".listen")
        assert "false" not in page.inner_text("main")
        page.click("#zr-gesamt")
        page.wait_for_selector("#verlauf")
        assert "false" not in page.inner_text("main") and "05.01.2026" in page.inner_text("#tage")
        assert "87" in page.inner_text("#summen") and "Gezählt seit 05.01.2026" in page.inner_text("#seit")
        page.click("#zr-monat")
        page.select_option("#monat", "2026-01")
        page.locator("#tage tbody tr >> nth=1").wait_for()
        assert "47" in page.inner_text("#summen") and "05.01." in page.inner_text("#tage")
        with page.expect_download() as dl:
            page.click("#export")
        csv = open(dl.value.path(), encoding="utf-8-sig").read()
        assert "Herkunft;Google;40" in csv and "Loipe;Ringseeloipe (Tegernsee);960;105" in csv and dl.value.suggested_filename.startswith("besucher-")
        page.click("#mitzaehlen")
        assert page.evaluate("localStorage.getItem('loipen_nicht_zaehlen')") is None
        page.keyboard.press("ArrowLeft")  # Tasten zum Loeschen gelten nur bei den Meldungen
        hoehen = page.eval_on_selector_all(".pruefen button:not([hidden]), .bereiche a, select", "l => l.map(e => e.getBoundingClientRect().height)")
        assert min(hoehen) >= 44
        assert page.fehler == []
        ctx.close()
