"""PHP-Teil der Langlaeufer-Meldungen auf dem Webspace (E-46): M2, M3, M4, M5, M6, M7, M9.

Startet die Skripte mit dem eingebauten PHP-Server wie test_abo_php.py. Der ntfy-Push geht an einen
kleinen Server im Test, Mails ueber sendmail_path in eine Datei. Verschiedene Anschluesse kommen von
verschiedenen Loopback-Adressen (127.0.0.2, 127.0.0.3). Ohne PHP werden die Tests uebersprungen.
"""

import hashlib
import json
import shutil
import socket
import subprocess
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from loipen.generator.abo import PHP, php_array

pytestmark = pytest.mark.skipif(shutil.which("php") is None, reason="PHP nicht installiert")

SCHLUESSEL = "test-schluessel-123"
ZIELE = {"l:1": "Ringseeloipe (Tegernsee)", "l:2": "Suttenrunde (Tegernsee)", "l:9": "Klammloipe (Kreuth)",
         "g:tegernsee": "Alle Loipen im Gebiet Tegernsee", "g:kreuth": "Alle Loipen im Gebiet Kreuth"}
MELDEZIELE = {"l:1": "tegernsee", "l:2": "tegernsee", "l:9": "kreuth", "g:tegernsee": "tegernsee", "g:kreuth": "kreuth"}
JSON = {"Accept": "application/json"}
GUT = {"ziel": "l:1", "wann": "jetzt", "spur": "frisch", "schnee": "griffig", "text": "Klassisch top", "dauer": "5000",
       "regeln": "1"}
PASSWORT = "nur-fuer-den-test-1"


def _freier_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class NtfyAttrappe(BaseHTTPRequestHandler):
    nachrichten: list[dict] = []
    status = 200

    def do_POST(self):  # noqa: N802
        laenge = int(self.headers.get("Content-Length", 0))
        NtfyAttrappe.nachrichten.append({"kopf": dict(self.headers), "text": self.rfile.read(laenge).decode()})
        self.send_response(NtfyAttrappe.status)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


class Webspace:
    def __init__(self, wurzel: Path, port: int, ntfy: list[dict]):
        self.wurzel, self.port, self.ntfy = wurzel, port, ntfy
        self.url = f"http://127.0.0.1:{port}"
        self.mails = wurzel.parent / "mails.txt"
        self.clients = {}

    def client(self, von="127.0.0.1") -> httpx.Client:
        if von not in self.clients:
            self.clients[von] = httpx.Client(base_url=self.url, timeout=10,
                                             transport=httpx.HTTPTransport(local_address=von))
        return self.clients[von]

    def melden(self, von="127.0.0.1", **daten):
        data = {**GUT, **daten}
        for k in [k for k, v in data.items() if isinstance(v, list)]:  # Mehrfachauswahl wie im Formular: spur[]=a&spur[]=b
            data[k + "[]"] = data.pop(k)
        return self.client(von).post("/abo/meldung.php", data=data, headers=JSON)

    def liste(self, ziel="l:1", von="127.0.0.1"):
        return self.client(von).get("/abo/meldungen.php", params={"ziel": ziel})

    def beanstanden(self, mid, von="127.0.0.1", grund="werbung"):
        return self.client(von).post("/abo/beanstanden.php", data={"id": mid, "grund": grund}, headers=JSON)

    def export(self):
        return self.client().post("/abo/export.php", data={"schluessel": SCHLUESSEL}).json()["eintraege"]

    def daten(self) -> list[dict]:
        datei = self.wurzel / "abo" / "daten" / "langlauf_meldungen.php"
        return [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()[1:] if z]

    def daten_schreiben(self, liste: list[dict]) -> None:
        datei = self.wurzel / "abo" / "daten" / "langlauf_meldungen.php"
        datei.write_text("<?php exit; ?>\n" + "".join(json.dumps(m) + "\n" for m in liste), encoding="utf-8")

    def mail_liste(self) -> list[str]:
        if not self.mails.exists():
            return []
        return [m for m in self.mails.read_text(encoding="utf-8").split("----ENDE----\n") if m.strip()]


@contextmanager
def webspace_starten(tmp_path: Path, aktiv=True, vorab=False, stunden=72, ntfy_status=200, passwort=""):
    wurzel = tmp_path / "site"
    shutil.copytree(PHP, wurzel / "abo")
    port = _freier_port()
    NtfyAttrappe.nachrichten = []
    NtfyAttrappe.status = ntfy_status
    ntfy = HTTPServer(("127.0.0.1", 0), NtfyAttrappe)
    threading.Thread(target=ntfy.serve_forever, daemon=True).start()
    einst = {"seitenname": "Loipenblick", "seite_url": f"http://127.0.0.1:{port}", "absender": "abo@loipen.example",
             "schluessel_sha256": hashlib.sha256(SCHLUESSEL.encode()).hexdigest(),
             "datenschutz": "datenschutz.html", "meldungen_an": "kontakt@loipen.example", "datenordner": "",
             "meldungen_aktiv": "1" if aktiv else "0", "meldungen_vorab": "1" if vorab else "0",
             "meldungen_stunden": str(stunden), "meldungen_ntfy": f"http://127.0.0.1:{ntfy.server_port}/stefan-geheim",
             "meldungen_ntfy_token": ""}
    if passwort:
        salz = "ab" * 16
        einst |= {"pruefen_salz": salz, "pruefen_runden": "1000",
                  "pruefen_pbkdf2": hashlib.pbkdf2_hmac("sha256", passwort.encode(), salz.encode(), 1000).hex()}
    (wurzel / "abo" / "einstellungen.php").write_text(php_array(einst))
    (wurzel / "abo" / "ziele.php").write_text(php_array(ZIELE))
    (wurzel / "abo" / "meldeziele.php").write_text(php_array(MELDEZIELE))
    sendmail = tmp_path / "sendmail.sh"
    sendmail.write_text(f"#!/bin/sh\ncat >> '{tmp_path}/mails.txt'\necho '----ENDE----' >> '{tmp_path}/mails.txt'\n")
    sendmail.chmod(0o755)
    proc = subprocess.Popen(["php", "-d", f"sendmail_path={sendmail}", "-S", f"0.0.0.0:{port}", "-t", str(wurzel)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        yield Webspace(wurzel, port, NtfyAttrappe.nachrichten)
    finally:
        proc.terminate()
        proc.wait(5)
        ntfy.shutdown()


@pytest.fixture
def ws(tmp_path):
    with webspace_starten(tmp_path) as w:
        yield w


def _link(nachricht: dict, knopf: str) -> str:
    for teil in nachricht["kopf"]["Actions"].split(";"):
        art, name, url, *_ = [x.strip() for x in teil.split(",")]
        if name == knopf:
            return url
    raise AssertionError(f"Knopf {knopf} fehlt")


# ---------- M2: pruefen und speichern ----------

@pytest.mark.req("M2", ak=[1, 5])
@pytest.mark.req("M3", ak=1)
def test_m2_gueltige_meldung_wird_gespeichert_und_sofort_geliefert(ws):
    r = ws.melden()
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["ok"] and d["meldung"]["spur"] == "frisch" and d["meldung"]["text"] == "Klassisch top"
    gespeichert = ws.daten()
    assert len(gespeichert) == 1
    m = gespeichert[0]
    assert {m["ziel"], m["gebiet"], m["wann"], m["spur"], m["schnee"]} == {"l:1", "tegernsee", "jetzt", "frisch", "griffig"}
    assert len(m["id"]) == 16 and "a" not in m and "127.0.0.1" not in json.dumps(m)
    liste = ws.liste().json()["meldungen"]
    assert [x["id"] for x in liste] == [m["id"]]


@pytest.mark.req("M1", ak=7)
@pytest.mark.req("M2", ak=1)
def test_m1_mehrfachauswahl_wird_in_fester_reihenfolge_gespeichert(ws):
    r = ws.melden(spur=["keine", "frisch"], schnee=["eisig", "griffig", "eisig"])  # doppelt zaehlt einmal
    assert r.status_code == 200, r.text
    assert (r.json()["meldung"]["spur"], r.json()["meldung"]["schnee"]) == ("frisch,keine", "griffig,eisig")
    assert (ws.daten()[0]["spur"], ws.daten()[0]["schnee"]) == ("frisch,keine", "griffig,eisig")
    eintrag = ws.export()[0]
    assert (eintrag["spur"], eintrag["schnee"]) == ("frisch,keine", "griffig,eisig")
    assert ws.liste().json()["meldungen"][0]["schnee"] == "griffig,eisig"
    # Push: Klartext mit " + " dazwischen, "gespurt, älter" enthaelt selbst ein Komma
    assert "frisch gespurt + nicht gespurt, griffig + eisig" in ws.ntfy[-1]["text"]


@pytest.mark.req("M1", ak=7)
@pytest.mark.parametrize("feld,wert", [("spur", []), ("schnee", []), ("spur", ["frisch", "super"]),
                                       ("schnee", ["griffig", "toll"]), ("spur", ["frisch", ""])])
def test_m1_mehrfachauswahl_leer_oder_mit_unbekanntem_abgelehnt(ws, feld, wert):
    r = ws.melden(**{feld: wert}) if wert else ws.client().post(
        "/abo/meldung.php", data={**{k: v for k, v in GUT.items() if k != feld}}, headers=JSON)
    assert r.status_code == 400
    assert not (ws.wurzel / "abo" / "daten" / "langlauf_meldungen.php").exists()


@pytest.mark.req("M1", ak=7)
def test_m1_aeltere_einzelwerte_bleiben_gueltig(ws):
    r = ws.melden(spur="aelter", schnee="steine")  # ein Wert als Text wie vor der Mehrfachauswahl
    assert r.status_code == 200 and r.json()["meldung"]["spur"] == "aelter"


@pytest.mark.req("M2", ak=1)
@pytest.mark.parametrize("feld,wert", [("ziel", "l:999"), ("ziel", "x:1"), ("wann", "morgen"),
                                       ("spur", "super"), ("schnee", "toll")])
def test_m2_unbekannte_werte_abgelehnt(ws, feld, wert):
    r = ws.melden(**{feld: wert})
    assert r.status_code == 400
    assert not (ws.wurzel / "abo" / "daten" / "langlauf_meldungen.php").exists()


@pytest.mark.req("M2", ak=2)
@pytest.mark.parametrize("daten", [{"webseite": "http://spam"}, {"dauer": "800"}, {"dauer": ""}])
def test_m2_bots_bekommen_danke_aber_nichts_wird_gespeichert(ws, daten):
    r = ws.melden(**daten)
    assert r.status_code == 200 and r.json()["titel"] == "Danke für deine Meldung"
    assert not (ws.wurzel / "abo" / "daten" / "langlauf_meldungen.php").exists()
    assert ws.ntfy == []


@pytest.mark.req("M2", ak=3)
@pytest.mark.req("M7", ak=2)
def test_m2_stundensperre_je_anschluss_nur_als_hash(ws):
    for _ in range(3):
        assert ws.melden(von="127.0.0.2").status_code == 200
    assert ws.melden(von="127.0.0.2").status_code == 429
    assert ws.melden(von="127.0.0.3").status_code == 200  # anderer Anschluss
    limits = (ws.wurzel / "abo" / "daten" / "limits.php").read_text()
    assert "127.0.0" not in limits
    # Tagesschluessel: der Hash eines Anschlusses ist morgen ein anderer
    ws.beanstanden(ws.daten()[0]["id"], von="127.0.0.2")
    heute = ws.daten()[0]["b"][0]["a"]
    morgen = subprocess.run(["php", "-r", f"require '{ws.wurzel}/abo/_meldungen.php'; $_SERVER['REMOTE_ADDR']='127.0.0.2';"
                             " echo substr(abo_hmac('anschluss', gmdate('Y-m-d', time()+86400) . '|127.0.0.2'), 0, 24);"],
                            capture_output=True, text=True, check=True).stdout
    assert heute != morgen and len(morgen) == 24


@pytest.mark.req("M2", ak=4)
@pytest.mark.parametrize("text,grund", [
    ("Infos auf www.beispiel.de", "Links"), ("siehe https://x.example/abc", "Links"),
    ("Mehr bei loipen-shop.com", "Links"),
    ("Schreib mir: ski@example.org", "Mailadressen"), ("ski (at) example.org", "Mailadressen"),
    ("Ruf an 0171 1234567", "Telefonnummern"), ("+49 8022 123456", "Telefonnummern"),
    ("Der Fahrer ist ein Vollidiot", "Wort"), ("Billig Viagra hier", "Wort"),
])
def test_m2_links_adressen_nummern_und_sperrwoerter_abgelehnt(ws, text, grund):
    r = ws.melden(text=text)
    assert r.status_code == 400 and grund in r.json()["text"]
    assert not (ws.wurzel / "abo" / "daten" / "langlauf_meldungen.php").exists()


@pytest.mark.req("M2", ak=4)
@pytest.mark.parametrize("text", ["Am 05.12.2026 um 9:20 frisch gespurt", "Spur 15-20 cm tief, Sexten-Abzweig weich",
                                  "km 3 bis 5 eisig", "Parkplatz P2 voll"])
def test_m2_normale_texte_kommen_durch(ws, text):
    assert ws.melden(text=text).status_code == 200


@pytest.mark.req("M1", ak=2)
def test_m1_text_hoechstens_200_zeichen(ws):
    assert ws.melden(text="a" * 200).status_code == 200
    assert ws.melden(text="a" * 201).status_code == 400


# ---------- M3: Anzeige ----------

@pytest.mark.req("M3", ak=[2, 3])
def test_m3_liste_fuer_loipe_und_gebiet_ohne_interna(ws):
    ws.melden(ziel="l:1", text="Loipe eins")
    ws.melden(ziel="g:tegernsee", text="Ganzes Gebiet", von="127.0.0.2")
    ws.melden(ziel="l:2", text="Loipe zwei", von="127.0.0.3")
    ws.melden(ziel="l:9", text="Anderes Gebiet", von="127.0.0.4")
    l1 = ws.liste("l:1")
    assert l1.headers["Cache-Control"] == "public, max-age=60"
    texte = [m["text"] for m in l1.json()["meldungen"]]
    assert texte == ["Ganzes Gebiet", "Loipe eins"]  # neueste zuerst, Gebietsmeldung gehoert dazu
    gebiet = ws.liste("g:tegernsee").json()["meldungen"]
    assert {m["text"] for m in gebiet} == {"Loipe eins", "Ganzes Gebiet", "Loipe zwei"}
    assert {m["name"] for m in gebiet} >= {"Ringseeloipe (Tegernsee)"}
    for m in gebiet:
        assert set(m) == {"id", "ziel", "zeit", "wann", "spur", "schnee", "technik", "text", "text_offen", "name"}
    assert ws.liste("l:999").status_code == 400


@pytest.mark.req("M3", ak=3)
def test_m3_text_kommt_als_text_zurueck(ws):
    ws.melden(text="<b>fett</b> & <script>")
    r = ws.liste()
    assert r.headers["Content-Type"].startswith("application/json")
    assert r.json()["meldungen"][0]["text"] == "<b>fett</b> & <script>"  # app.js setzt ihn mit textContent ein


# ---------- M4 ----------

@pytest.mark.req("M4", ak=1)
def test_m4_warteschlange_ohne_text_und_ohne_status(ws):
    ws.melden(text="Geheimer Freitext")
    eintraege = ws.export()
    assert len(eintraege) == 1
    e = eintraege[0]
    assert e["typ"] == "langlauf_meldung" and e["mit_text"] is True
    assert "Geheimer" not in json.dumps(e) and "status" not in e
    assert "a" not in e and "loeschlink" not in e  # Push ging durch, kein Link noetig


# ---------- M5: Push mit Loeschlink ----------

@pytest.mark.req("M5", ak=[1, 2, 3, 5])
def test_m5_push_mit_loeschlink_entfernt_sofort(ws):
    mid = ws.melden(text="Klassisch top").json()["meldung"]["id"]
    assert len(ws.ntfy) == 1
    n = ws.ntfy[0]
    assert "Ringseeloipe (Tegernsee)" in n["text"] and "Klassisch top" in n["text"]
    link = _link(n, "Entfernen")
    q = {k: v[0] for k, v in parse_qs(urlparse(link).query).items()}
    # Aufruf zeigt nur einen Knopf
    seite = ws.client().get(link)
    assert seite.status_code == 200 and "Meldung entfernen</button>" in seite.text
    assert len(ws.liste().json()["meldungen"]) == 1
    # veraenderter Link wird abgelehnt
    falsch = ws.client().post("/abo/moderation.php", data={**q, "id": "0" * 16})
    assert falsch.status_code == 403
    falsch = ws.client().post("/abo/moderation.php", data={**q, "a": "freigeben"})
    assert falsch.status_code == 403
    # Bestaetigen loescht
    r = ws.client().post("/abo/moderation.php", data=q)
    assert r.status_code == 200 and "Meldung entfernt" in r.text
    assert ws.liste().json()["meldungen"] == [] and ws.daten() == []
    assert any(e["typ"] == "langlauf_meldung_entfernt" and e["id"] == mid for e in ws.export())


@pytest.mark.req("M5", ak=4)
def test_m5_ohne_push_meldet_das_nas_mit_link(tmp_path):
    with webspace_starten(tmp_path, ntfy_status=500) as ws:
        ws.melden()
        e = ws.export()[0]
        assert e["loeschlink"].startswith(ws.url + "/abo/moderation.php?a=loeschen")
        assert e["name"] == "Ringseeloipe (Tegernsee)"


# ---------- M6: beanstanden ----------

@pytest.mark.req("M6", ak=[2, 3])
def test_m6_zwei_beanstandungen_blenden_aus_bis_freigabe(ws):
    mid = ws.melden().json()["meldung"]["id"]
    ws.ntfy.clear()
    assert ws.beanstanden(mid, von="127.0.0.2").status_code == 200
    assert ws.beanstanden(mid, von="127.0.0.2").status_code == 200  # derselbe Anschluss zaehlt einmal
    assert len(ws.liste().json()["meldungen"]) == 1
    assert ws.beanstanden(mid, von="127.0.0.3", grund="person").status_code == 200
    assert ws.liste().json()["meldungen"] == []
    # Push und Mail an Stefan mit Links
    assert len(ws.ntfy) == 3 and "ausgeblendet" in ws.ntfy[-1]["text"]
    mails = ws.mail_liste()
    assert mails and "To: kontakt@loipen.example" in mails[-1] and "Behalten" in mails[-1]
    behalten = _link(ws.ntfy[-1], "Behalten")
    q = {k: v[0] for k, v in parse_qs(urlparse(behalten).query).items()}
    assert ws.client().post("/abo/moderation.php", data=q).status_code == 200
    assert len(ws.liste().json()["meldungen"]) == 1


@pytest.mark.req("M6", ak=4)
def test_m6_hoechstens_fuenf_beanstandungen_je_stunde(ws):
    mid = ws.melden().json()["meldung"]["id"]
    for _ in range(5):
        assert ws.beanstanden(mid, von="127.0.0.5").status_code == 200
    assert ws.beanstanden(mid, von="127.0.0.5").status_code == 429


@pytest.mark.req("M6", ak=1)
def test_m6_unbekannter_grund_abgelehnt(ws):
    mid = ws.melden().json()["meldung"]["id"]
    assert ws.beanstanden(mid, grund="egal").status_code == 400


# ---------- M7: Ablauf ----------

@pytest.mark.req("M7", ak=[1, 2])
def test_m7_abgelaufene_meldungen_und_alte_hashes_werden_geloescht(tmp_path):
    with webspace_starten(tmp_path, stunden=2) as ws:
        ws.melden(text="alt")
        ws.melden(text="neu", von="127.0.0.2")
        daten = ws.daten()
        daten[0]["t"] -= 3 * 3600  # aelter als 2 Stunden
        daten[1]["b"] = [{"a": "x" * 24, "t": int(time.time()) - 2 * 86400}]
        ws.daten_schreiben(daten)
        assert [m["text"] for m in ws.liste().json()["meldungen"]] == ["neu"]
        rest = ws.daten()
        assert [m["text"] for m in rest] == ["neu"] and rest[0]["b"] == []


# ---------- M9: Schalter ----------

@pytest.mark.req("M9", ak=1)
def test_m9_ausgeschaltet_nimmt_nichts_an(tmp_path):
    with webspace_starten(tmp_path, aktiv=False) as ws:
        assert ws.melden().status_code == 404
        assert ws.liste().status_code == 404


@pytest.mark.req("M9", ak=2)
def test_m9_vorab_freigabe(tmp_path):
    """Auswahlfelder sofort sichtbar, Freitext erst nach Freigabe per Link (Mail und Push)."""
    with webspace_starten(tmp_path, vorab=True) as ws:
        r = ws.melden(technik="skating")
        assert r.status_code == 200 and "geprüft" in r.json()["text"]
        assert r.json()["meldung"]["text"] == "" and r.json()["meldung"]["text_offen"] is True
        m = ws.liste().json()["meldungen"]
        assert len(m) == 1 and m[0]["text"] == "" and m[0]["technik"] == "skating" and m[0]["schnee"] == "griffig"
        frei = _link(ws.ntfy[0], "Text freigeben")
        q = {k: v[0] for k, v in parse_qs(urlparse(frei).query).items()}
        assert ws.client().post("/abo/moderation.php", data=q).status_code == 200
        m = ws.liste().json()["meldungen"]
        assert len(m) == 1 and m[0]["text"] == "Klassisch top" and m[0]["text_offen"] is False


@pytest.mark.req("M9", ak=2)
def test_m9_ohne_vorab_freigabe_text_sofort_ohne_mail(ws):
    r = ws.melden().json()
    assert r["text"] == "Sie ist jetzt für alle sichtbar." and r["meldung"]["text"] == "Klassisch top"
    d = ws.liste(von="127.0.0.2").json()
    assert d["vorab"] is False and d["meldungen"][0]["text"] == "Klassisch top"
    assert ws.mail_liste() == [] and "Ist schon sichtbar" in ws.ntfy[0]["text"]


@pytest.mark.req("M9", ak=2)
def test_m9_text_von_vor_dem_umschalten_wartet_weiter(ws):
    """Texte, die unter der Vorab-Freigabe geschrieben wurden, erscheinen nicht von selbst."""
    ws.melden(text="alt")
    daten = ws.daten()
    daten[0]["frei"] = False
    ws.daten_schreiben(daten)
    m = ws.liste().json()["meldungen"][0]
    assert m["text"] == "" and m["text_offen"] is True


@pytest.mark.req("M9", ak=2)
def test_m9_notbremse_blendet_auch_schon_sichtbare_texte_aus(ws):
    """Beim Einschalten warten alle Texte, die der Betreiber nicht selbst freigegeben hat."""
    ws.melden(text="ungeprüft")
    ws.melden(text="freigegeben", von="127.0.0.2")
    daten = ws.daten()
    assert daten[0]["frei"] == "auto"
    daten[1]["frei"] = True
    ws.daten_schreiben(daten)
    datei = ws.wurzel / "abo" / "einstellungen.php"
    alt = datei.read_text()
    neu = alt.replace("'meldungen_vorab' => '0'", "'meldungen_vorab' => '1'")
    assert neu != alt
    datei.write_text(neu)
    ende = time.time() + 5  # PHP sieht geaenderte Dateien erst nach 2 s (opcache)
    while not (d := ws.liste().json())["vorab"] and time.time() < ende:
        time.sleep(0.1)
    assert {m["text"] for m in d["meldungen"]} == {"", "freigegeben"}


@pytest.mark.req("M2", ak=6)
@pytest.mark.parametrize("wert", ["", "0", "on"])
def test_m2_ohne_haekchen_bei_den_regeln_abgelehnt(ws, wert):
    r = ws.melden(regeln=wert)
    assert r.status_code == 400 and "Regeln" in r.json()["titel"]
    assert not (ws.wurzel / "abo" / "daten" / "langlauf_meldungen.php").exists()


def test_technik_nur_bekannte_werte(ws):
    assert ws.melden(technik="rollski").status_code == 400
    assert ws.melden(technik="").status_code == 200


def test_m9_freitext_mail_mit_beiden_links(tmp_path):
    with webspace_starten(tmp_path, vorab=True) as ws:
        ws.melden()
        mail = ws.mail_liste()[-1]
        assert "To: kontakt@loipen.example" in mail and "Klassisch top" in mail
        assert "moderation.php?a=freigeben" in mail.replace("=\n", "") or "a=freigeben" in mail
        assert "a=loeschen" in mail


@pytest.mark.req("M2", ak=3)
def test_ipv6_zaehlt_je_netz_nicht_je_adresse():
    """Ein IPv6-Anschluss hat praktisch unbegrenzt viele Adressen; Grenzen und Beanstandungen gelten je /64."""
    skript = ("require $argv[1]; foreach (array_slice($argv, 2) as $ip) { $_SERVER['REMOTE_ADDR'] = $ip; echo abo_adresse(), \"\\n\"; }")
    aus = subprocess.run(["php", "-r", skript, "--", str(PHP / "_meldungen.php"), "2001:db8:1:2::1", "2001:db8:1:2:ffff::9",
                          "2001:db8:1:3::1", "203.0.113.7", "::ffff:203.0.113.7"], capture_output=True, text=True, check=True).stdout.split()
    assert aus == ["2001:db8:1:2::/64", "2001:db8:1:2::/64", "2001:db8:1:3::/64", "203.0.113.7", "::ffff:203.0.113.7"]


@pytest.mark.req("M6", ak=3)
def test_m6_ausgeblendet_bleibt_ausgeblendet_auch_nach_einem_tag(ws):
    """22.12.2026: die Anschluss-Hashes werden nach 24 h geloescht, danach war die Meldung wieder zu sehen."""
    mid = ws.melden().json()["meldung"]["id"]
    ws.beanstanden(mid, von="127.0.0.2")
    ws.beanstanden(mid, von="127.0.0.3")
    alt = ws.daten()
    for m in alt:
        m["t"] -= 90000
        for b in m["b"]:
            b["t"] -= 90000
    ws.daten_schreiben(alt)
    assert ws.liste().json()["meldungen"] == []
    behalten = _link(ws.ntfy[-1], "Behalten")
    q = {k: v[0] for k, v in parse_qs(urlparse(behalten).query).items()}
    assert ws.client().post("/abo/moderation.php", data=q).status_code == 200
    assert len(ws.liste().json()["meldungen"]) == 1
