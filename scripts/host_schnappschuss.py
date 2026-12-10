"""Hoefliche Schnappschuesse ganzer Hosts holen (Ersatz, wenn die Cloud-Umgebung eine Seite nicht erreicht).

    python scripts/host_schnappschuss.py [--liste scripts/host_schnappschuss.txt] [--ausgabe schnappschuesse/JJJJ-MM-TT]
                                         [--max-seiten 15] [--pause 5] [--nur HOST ...]

Liste: je Zeile `host [pfad-oder-url ...]`, `#` beginnt einen Kommentar. Ohne weitere Angaben wird die Startseite
geholt und daraus bis zu --max-seiten Links desselben Hosts, deren Adresse oder Text nach Loipe/Langlauf/Schnee/Winter
aussieht. Mit Pfaden oder vollen URLs werden genau diese Adressen geholt (und keine Links verfolgt).

Regeln (CLAUDE.md 14/20): Nur Hosts der Liste (= Quellen mit `erlaubnis: nur_test`), nur lesen. robots.txt wird je Host
geholt, beachtet (inkl. Crawl-delay) und mitgespeichert; ein Verbot oder 401/403 bei robots.txt heisst: nichts abrufen.
Mindestens --pause Sekunden zwischen zwei Anfragen an denselben Host, nie parallel. Eingebettete Browser-Schluessel
werden vor dem Speichern entfernt. Nur Standardbibliothek; laeuft auf dem GitHub-Runner und auf Stefans PC.

Ergebnis: <ausgabe>/<host>/<pfad>.html|json, <ausgabe>/<host>/robots.txt und <ausgabe>/manifest.json (Status je Adresse).
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from schnappschuss import schluessel_ersetzen  # noqa: E402

UA = os.environ.get("LOIPEN_USER_AGENT") or "LoipenBot/0.1 (+https://github.com/elron27/loipenblick)"
MAX_BYTES = 5_000_000
THEMA = re.compile(r"loipe|langlauf|nordic|cross-?country|skating|schnee|winter|ski", re.I)
KEIN_HTML = re.compile(r"\.(jpe?g|png|gif|webp|svg|pdf|zip|mp4|css|js|ico|woff2?)(\?|$)", re.I)


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None


def themen_links(html: str, basis: str, host: str, limit: int) -> list[str]:
    p = _Links()
    p.feed(html)
    gefunden: list[str] = []
    for href, text in p.links:
        url = urldefrag(urljoin(basis, href))[0]
        t = urlsplit(url)
        if t.scheme not in ("http", "https") or t.netloc != host or KEIN_HTML.search(url):
            continue
        if THEMA.search(t.path) or THEMA.search(text):
            if url not in gefunden and url.rstrip("/") != basis.rstrip("/"):
                gefunden.append(url)
    return gefunden[:limit]


def holen(url: str) -> tuple[int, bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "de"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.read(MAX_BYTES), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return e.code, e.read(MAX_BYTES) or b"", e.headers.get("Content-Type", "")
    except (urllib.error.URLError, OSError) as e:
        return 0, f"FEHLER {e}".encode(), ""


def dateiname(url: str, ctype: str) -> str:
    t = urlsplit(url)
    pfad = re.sub(r"[^A-Za-z0-9._-]+", "_", t.path.strip("/")) or "index"
    if t.query:
        pfad += "_" + re.sub(r"[^A-Za-z0-9._-]+", "_", t.query)[:60]
    pfad = pfad[:120]
    ende = ".json" if "json" in ctype else (".txt" if "text/plain" in ctype else ".html")
    return pfad if pfad.endswith(ende) else pfad + ende


def liste_lesen(pfad: Path) -> list[tuple[str, list[str]]]:
    eintraege = []
    for roh in pfad.read_text(encoding="utf-8").splitlines():
        roh = roh.split("#", 1)[0].strip()
        if roh:
            teile = roh.split()
            eintraege.append((teile[0].lower().removeprefix("https://").removeprefix("http://").rstrip("/"), teile[1:]))
    return eintraege


class Host:
    def __init__(self, name: str, pause: float, ausgabe: Path, protokoll: list):
        self.name, self.pause, self.dir, self.protokoll = name, pause, ausgabe / name, protokoll
        self.letzter = -1e9
        self.robots = urllib.robotparser.RobotFileParser()
        self.erreichbar = False

    def warten(self):
        rest = self.pause - (time.monotonic() - self.letzter)
        if rest > 0:
            time.sleep(rest)
        self.letzter = time.monotonic()

    def log(self, status, url, datei=""):
        self.protokoll.append({"url": url, "status": status, "datei": datei})
        print(f"{status:>14} {url}", flush=True)

    def robots_holen(self) -> bool:
        self.warten()
        status, inhalt, _ = holen(f"https://{self.name}/robots.txt")
        if status == 0:
            self.log("NICHT_ERREICHBAR", f"https://{self.name}/robots.txt", inhalt.decode(errors="replace")[:200])
            return False
        if status in (401, 403):
            self.log(f"ROBOTS_{status}_VERBOT", f"https://{self.name}/robots.txt")
            return False
        if status >= 400:
            self.robots.allow_all = True
        else:
            self.robots.parse(inhalt.decode("utf-8", "replace").splitlines())
            self.dir.mkdir(parents=True, exist_ok=True)
            (self.dir / "robots.txt").write_bytes(inhalt)
        delay = self.robots.crawl_delay(UA)
        if delay:
            self.pause = max(self.pause, float(delay))
        self.log(status, f"https://{self.name}/robots.txt")
        self.erreichbar = True
        return True

    def abrufen(self, url: str) -> tuple[int, str]:
        if not self.robots.can_fetch(UA, url):
            self.log("ROBOTS_VERBOT", url)
            return -1, ""
        self.warten()
        status, inhalt, ctype = holen(url)
        if status == 0:
            self.log("FEHLER", url, inhalt.decode(errors="replace")[:200])
            return 0, ""
        datei = dateiname(url, ctype)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / datei).write_bytes(schluessel_ersetzen(inhalt))
        self.log(status, url, f"{self.name}/{datei}")
        return status, inhalt.decode("utf-8", "replace")


def host_holen(name: str, ziele: list[str], args, ausgabe: Path, protokoll: list):
    h = Host(name, args.pause, ausgabe, protokoll)
    if not h.robots_holen():
        return
    if ziele:
        for z in ziele:
            h.abrufen(z if z.startswith("http") else f"https://{name}/{z.lstrip('/')}")
        return
    start = f"https://{name}/"
    status, html = h.abrufen(start)
    if status == 200:
        for url in themen_links(html, start, name, args.max_seiten):
            h.abrufen(url)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--liste", default=str(ROOT / "scripts" / "host_schnappschuss.txt"))
    ap.add_argument("--ausgabe", default=str(ROOT / "schnappschuesse" / datetime.now(timezone.utc).strftime("%Y-%m-%d")))
    ap.add_argument("--max-seiten", type=int, default=15)
    ap.add_argument("--pause", type=float, default=5.0)
    ap.add_argument("--nur", nargs="*", default=[], help="nur diese Hosts der Liste")
    args = ap.parse_args(argv)
    ausgabe = Path(args.ausgabe)
    ausgabe.mkdir(parents=True, exist_ok=True)
    manifest = {"stand": datetime.now(timezone.utc).isoformat(timespec="seconds"), "user_agent": UA, "hosts": {}}
    for name, ziele in liste_lesen(Path(args.liste)):
        if args.nur and name not in args.nur:
            continue
        protokoll: list = []
        manifest["hosts"][name] = protokoll
        try:
            host_holen(name, ziele, args, ausgabe, protokoll)
        except Exception as e:  # ein kaputter Host darf den Lauf nicht beenden
            protokoll.append({"url": name, "status": "ABSTURZ", "datei": str(e)[:200]})
        (ausgabe / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
