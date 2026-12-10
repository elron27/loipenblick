"""Host-Schnappschuss-Skript: robots.txt, Themenlinks, Schluessel-Entfernung (lokaler Testserver, kein Netz)."""
import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "scripts" / "host_schnappschuss.py"
spec = importlib.util.spec_from_file_location("host_schnappschuss", SKRIPT)
hs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hs)

SCHLUESSEL = "key=" + "-".join(["ABCD1234"] * 3)  # zur Laufzeit gebaut, sonst schlaegt der Secret-Scan an
SEITEN = {
    "/robots.txt": "User-agent: *\nDisallow: /privat\n",
    "/": '<a href="/winter/langlaufen">Langlauf</a><a href="/privat/loipe">Loipe</a>'
         '<a href="/kontakt">Kontakt</a><a href="https://fremd.example/loipe">x</a><a href="/bild.jpg">Winter</a>',
    "/winter/langlaufen": f"<p>Loipe offen {SCHLUESSEL}</p>",
}


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = SEITEN.get(self.path)
        self.send_response(200 if body is not None else 404)
        self.end_headers()
        self.wfile.write((body or "").encode())

    def log_message(self, *a):
        pass


def test_themenlinks_nur_gleicher_host_und_thema():
    html = SEITEN["/"]
    links = hs.themen_links(html, "http://h/", "h", 10)
    assert links == ["http://h/winter/langlaufen", "http://h/privat/loipe"]


def test_lauf_beachtet_robots_und_entfernt_schluessel(tmp_path, monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    host = f"127.0.0.1:{srv.server_port}"
    import urllib.request as ur

    def holen(url):
        r = ur.urlopen(ur.Request(url.replace("https://", "http://")))
        return r.status, r.read(), r.headers.get("Content-Type", "")
    monkeypatch.setattr(hs, "holen", holen)
    liste = tmp_path / "liste.txt"
    liste.write_text(f"{host}\n")
    aus = tmp_path / "aus"
    hs.main(["--liste", str(liste), "--ausgabe", str(aus), "--pause", "0"])
    srv.shutdown()
    m = json.loads((aus / "manifest.json").read_text())
    st = {e["url"].split(host)[1]: e["status"] for e in m["hosts"][host]}
    assert st["/privat/loipe"] == "ROBOTS_VERBOT"
    assert st["/winter/langlaufen"] == 200
    text = (aus / host / "winter_langlaufen.html").read_text()
    assert "ENTFERNT" in text and "ABCD1234" not in text
    assert (aus / host / "robots.txt").exists()
