"""Erreichbarkeit der Hosts aus docs/cloud-hosts.md pruefen (nur lesend, je Host ein Abruf).

    python scripts/host_erreichbarkeit.py --bloecke A B C [--stichprobe 16] [--ausgabe bericht.md]

Je Eintrag wird die Hauptseite (bei *.domain zuerst www.) per GET abgerufen. Ergebnis je Host:
HTTP-Status oder Fehler. Ein 403 mit "agent proxy" bedeutet: Cloud-Freigabe fehlt (nicht die Quelle).
Hoeflicher User-Agent, 20 s Zeitlimit, 1 s Abstand, keine Last. Struktur-Pruefung der Quellseiten
macht scripts/live_pruefung.py (Workflow "Live-Prüfung").
"""
import argparse
import random
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

UA = "Loipenblick-Erreichbarkeitstest/1.0 (+https://github.com/elron27/loipenblick)"
SONDER = {
    "overpass-api.de": "https://overpass-api.de/api/status",
    "dataset.api.hub.geosphere.at": "https://dataset.api.hub.geosphere.at/v1/",
    "opendata.dwd.de": "https://opendata.dwd.de/weather/",
}


def lies_hosts(pfad, bloecke):
    text = Path(pfad).read_text(encoding="utf-8")
    hosts = []
    for b, body in re.findall(r"^## ([A-D])\..*?```\n(.*?)```", text, re.S | re.M):
        if b in bloecke:
            hosts += [(b, z.strip()) for z in body.splitlines() if z.strip()]
    return hosts


def urls(host):
    if host in SONDER:
        return [SONDER[host]]
    d = host[2:] if host.startswith("*.") else host
    return [f"https://www.{d}/", f"https://{d}/"] if host.startswith("*.") else [f"https://{d}/"]


def pruefe(host):
    letzte = ""
    for u in urls(host):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                return u, str(r.status), ""
        except urllib.error.HTTPError as e:
            ursache = "Freigabe fehlt (Proxy)" if "proxy" in str(e.reason).lower() else ""
            letzte = (u, str(e.code), ursache)
            if e.code in (401, 403, 404, 405, 429, 503):
                return letzte
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            ursache = "Freigabe fehlt (Proxy 403)" if "403" in msg and "tunnel" in msg.lower() else msg[:80]
            letzte = (u, "Fehler", ursache)
    return letzte


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", default=str(Path(__file__).resolve().parent.parent / "docs" / "cloud-hosts.md"))
    ap.add_argument("--bloecke", nargs="+", default=["A", "B", "C"])
    ap.add_argument("--stichprobe", type=int, default=0, help="je Block so viele zufaellige Hosts (0 = alle)")
    ap.add_argument("--ausgabe", default="")
    a = ap.parse_args()
    hosts = lies_hosts(a.liste, a.bloecke)
    if a.stichprobe:
        auswahl = []
        for b in a.bloecke:
            h = [x for x in hosts if x[0] == b]
            auswahl += random.sample(h, min(a.stichprobe, len(h)))
        hosts = auswahl
    zeilen = ["| Block | Host | Status | Hinweis |", "|---|---|---|---|"]
    for b, h in hosts:
        u, s, w = pruefe(h)
        zeilen.append(f"| {b} | `{h}` | {s} | {w} |")
        time.sleep(1)
    text = "\n".join(zeilen)
    print(text)
    if a.ausgabe:
        Path(a.ausgabe).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
