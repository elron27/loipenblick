"""OSM-Langlaufpisten (piste:type=nordic) mit Tags und Verlauf holen (D28).

    python scripts/osm_pisten.py --auftraege scripts/osm-pisten.txt --ausgabe tests/fixtures/osm-pisten

Auftragsdatei: je Zeile ``name sued west nord ost``. Je Auftrag entsteht <name>.json mit allen Wegen und Relationen
piste:type=nordic: id, Name, die Tags piste:difficulty, piste:grooming, piste:name, lit, ref, access und die Geometrie
(auf 5 Nachkommastellen gerundet). Daraus liest die Seite spaeter Schwierigkeit, Technik, Flutlicht, Laenge und
Rundkurs. Laeuft auf dem GitHub-Runner (Workflow osm-pisten.yml); die Cloud-Umgebung erreicht Overpass nicht.
"""

import argparse
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loipen.config import get_settings  # noqa: E402
from loipen.fetcher import HoeflicherFetcher  # noqa: E402
from loipen.osm import OVERPASS_URLS  # noqa: E402

TAGS = ("name", "name:de", "alt_name", "piste:name", "piste:difficulty", "piste:grooming", "piste:type", "lit", "ref",
        "access", "fee", "operator", "description", "website")


def abfrage(sued, west, nord, ost) -> str:
    bbox = f"{sued},{west},{nord},{ost}"
    return (f'[out:json][timeout:90];way["piste:type"="nordic"]({bbox});'
            "out tags geom qt;")


def verdichte(daten: dict) -> list[dict]:
    aus = []
    for e in daten.get("elements", []):
        tags = {k: v for k, v in (e.get("tags") or {}).items() if k in TAGS}
        if e["type"] == "way":
            linien = [[[round(p["lat"], 5), round(p["lon"], 5)] for p in e.get("geometry", [])]]
        else:
            linien = [[[round(p["lat"], 5), round(p["lon"], 5)] for p in m.get("geometry", [])]
                      for m in e.get("members", []) if m.get("type") == "way" and m.get("geometry")]
        aus.append({"id": f"{e['type']}/{e['id']}", "tags": tags, "linien": [l for l in linien if len(l) >= 2]})
    return aus


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auftraege", type=Path, required=True)
    ap.add_argument("--ausgabe", type=Path, required=True)
    args = ap.parse_args()
    s = get_settings()
    fetcher = HoeflicherFetcher(s.user_agent, s.request_delay_s, timeout_s=240)
    args.ausgabe.mkdir(parents=True, exist_ok=True)
    fehler = 0
    for zeile in args.auftraege.read_text(encoding="utf-8").splitlines():
        if not zeile.strip() or zeile.startswith("#"):
            continue
        name, *bbox = zeile.split()
        q = abfrage(*[float(x) for x in bbox])
        for vorlage in OVERPASS_URLS:
            try:
                roh = fetcher.get(vorlage.format(abfrage=quote(q)))
                try:
                    antwort = json.loads(roh)
                except ValueError:
                    import re
                    meldung = " ".join(re.findall(r"<p>(.*?)</p>|<strong[^>]*>(.*?)</strong>", roh, re.S)[0] if re.findall(r"<p>(.*?)</p>|<strong[^>]*>(.*?)</strong>", roh, re.S) else [roh[-300:]])
                    raise RuntimeError(f"keine JSON-Antwort: {meldung[:300]}") from None
                break
            except Exception as e:  # naechsten Spiegel versuchen
                print(f"{name}: {vorlage.split('/api/')[0]}: {e}", file=sys.stderr)
                time.sleep(5)
        else:
            fehler += 1
            continue
        pisten = verdichte(antwort)
        (args.ausgabe / f"{name}.json").write_text(json.dumps(pisten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        mit = {k: sum(1 for p in pisten if p["tags"].get(k)) for k in ("name", "piste:difficulty", "piste:grooming", "lit")}
        print(f"{name}: {len(pisten)} Pisten, mit Tags {mit}")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
