"""Live-Pruefung: echte Quellen und echte Wetterdienste abrufen, Ergebnis pruefen, Antworten aufzeichnen.

Laeuft im Workflow "Live-Pruefung" (.github/workflows/live.yml) auf einem GitHub-Runner, der anders als
die Cloud-Umgebung ins Netz darf, oder lokal:

    LOIPEN_DATABASE_URL=postgresql+psycopg://loipen:loipen@localhost:5432/loipen_live \
        python scripts/live_pruefung.py --ausgabe .live

Ablauf wie ein Worker-Lauf (hoeflicher Abruf mit robots.txt und Abstand, P7), aber mit Bericht:
- je Quelle Anzahl Loipen, Fehler, Warnungen, unbekannte Begriffe
- Wetter: DWD-Messwerte und Bright-Sky-Vorhersage werden mit den echten Antworten geparst
- jede Antwort landet unter <ausgabe>/aufnahme/ (Fixture-Schnappschuss, CLAUDE.md Regel 10),
  DWD-ZIPs zusaetzlich unter <ausgabe>/aufnahme/wetter/dwd/ (Format der Attrappe im Teststack)
- die erzeugte Seite unter <ausgabe>/site/ (zum Anschauen ohne NAS)
- Bericht als Markdown nach <ausgabe>/bericht.md und, im Workflow, in die Job-Zusammenfassung

Exit-Code 1, wenn eine Quelle ausfaellt oder 0 Loipen liefert oder das Wetter nicht geparst werden kann.
Die Datenbank sollte eine eigene, leere sein (Migrationen vorher: alembic upgrade head).
"""

import argparse
import hashlib
import json
import logging
import os
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from loipen import generator, osm  # noqa: E402
from loipen.datenluecken import als_markdown as als_luecken, lies_seite as lies_luecken
from loipen.bestandsaufnahme import als_markdown, lies_seite  # noqa: E402
from loipen.ablauf import rufe_quelle_ab  # noqa: E402
from loipen.config import get_settings  # noqa: E402
from loipen.db import session_scope  # noqa: E402
from loipen.fetcher import HoeflicherFetcher  # noqa: E402
from loipen.konfig import lade_und_abgleichen  # noqa: E402
from loipen.models import Quelle  # noqa: E402
from loipen.wetter import aktualisiere_wetter  # noqa: E402


class Aufzeichner:
    """Leitet an den echten Fetcher weiter und speichert jede Antwort."""

    def __init__(self, fetcher: HoeflicherFetcher, ziel: Path):
        self.fetcher, self.ziel = fetcher, ziel
        self.anzahl = 0

    def _datei(self, url: str) -> Path:
        t = urlsplit(url)
        # flach, wie die Fixtures: /langlaufen/1 -> langlaufen_1 (sonst kollidiert es mit /langlaufen)
        name = t.path.strip("/").replace("/", "_") or "index"
        if t.query:
            name += "__" + re.sub(r"[^A-Za-z0-9._-]+", "_", t.query)
        if len(name) > 150:  # Dateisysteme erlauben 255 Bytes (GeoSphere-Abfragen mit langer Stationsliste)
            name = name[:120] + "__" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
        return self.ziel / t.netloc / name

    def _speichere(self, url: str, inhalt: bytes) -> None:
        datei = self._datei(url)
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_bytes(inhalt)
        self.anzahl += 1
        name = urlsplit(url).path.rsplit("/", 1)[-1]
        if name.startswith("tageswerte_RR_") and name.endswith(".zip"):
            dwd = self.ziel / "wetter" / "dwd" / name
            dwd.parent.mkdir(parents=True, exist_ok=True)
            dwd.write_bytes(inhalt)

    def get(self, url: str) -> str:
        text = self.fetcher.get(url)
        self._speichere(url, text.encode("utf-8"))
        return text

    def get_bytes(self, url: str) -> bytes:
        inhalt = self.fetcher.get_bytes(url)
        self._speichere(url, inhalt)
        return inhalt

    def post_json(self, url: str, body: dict) -> str:
        """JSON-Abfrage (REO-Cloud, P52): die Antwort liegt unter der Adresse, plus Kurzzeichen der Abfrage."""
        text = self.fetcher.post_json(url, body)
        kurz = hashlib.sha1(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()[:10]
        self._speichere(f"{url}?post={kurz}", text.encode("utf-8"))
        return text


class Sammler(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.meldungen: list[str] = []

    def emit(self, record):
        self.meldungen.append(record.getMessage())


FOLGEWARNUNGEN = ("Nur 0 Loipen gefunden", "Nur ein Teil der Seiten lesbar")


def ist_sperre(fehler: str | None, gefunden: int | None = None, warnungen: list[str] | None = None) -> bool:
    """HTTP 403 der Quelle gegen den Runner ist nur eine Warnung (09.12.2026), kein Fehler der Pruefung.

    Auch 0 Loipen, wenn jede Seite mit HTTP 403 scheiterte (Hochschwarzwald seit 09.12.2026: der Adapter meldet keinen
    Fehler, nur Warnungen "Seite n nicht gelesen: ... HTTP 403"; auf dem NAS liefert dieselbe Quelle 140 Loipen).
    """
    if fehler:
        return fehler.rstrip().endswith("HTTP 403")
    # Folgewarnungen von Adapter und Ablauf sind keine eigene Ursache (24.12.2026)
    ursachen = [w for w in warnungen or [] if not w.startswith(FOLGEWARNUNGEN)]
    return gefunden == 0 and bool(ursachen) and all("HTTP 403" in w for w in ursachen)


from loipen import betriebsbericht  # noqa: E402

BEKANNTE_STOERUNGEN = betriebsbericht.BEKANNTE_STOERUNGEN


lade_bekannte = betriebsbericht.lade_bekannte  # liegt dort, damit der Betriebsbericht ohne Datenbank-Pakete laeuft


def bekannte_stoerung(quelle: str, text: str, bekannte: list[dict], heute: date) -> tuple[dict | None, bool]:
    """Sucht den passenden Eintrag. Rueckgabe (Eintrag, abgelaufen). Ein abgelaufener Eintrag zaehlt wieder als Problem,
    damit keine Stoerung fuer immer still bleibt."""
    for e in bekannte:
        if e.get("quelle") == quelle and str(e.get("muster", "")) in text:
            bis = e.get("bis")
            bis = bis if isinstance(bis, date) else date.fromisoformat(str(bis))
            return e, heute > bis
    return None, False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ausgabe", type=Path, default=Path(".live"))
    ap.add_argument("--quelle", action="append", help="nur diese Quelle(n), Standard: alle")
    ap.add_argument("--ohne-wetter", action="store_true")
    ap.add_argument("--ohne-osm", action="store_true", help="keine OpenStreetMap-Abfragen (P40, P39)")
    ap.add_argument("--osm-direkt", action="store_true",
                    help="OpenStreetMap auch bei LOIPEN_UMLEITUNG echt abfragen (Workflow OSM-Abgleich: Quellen aus der Attrappe)")
    ap.add_argument("--erlaube-umleitung", action="store_true", help="nur um das Skript gegen die Attrappe zu testen")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    sammler = Sammler()
    logging.getLogger("loipen").addHandler(sammler)

    settings = get_settings()
    if settings.umleitung and not args.erlaube_umleitung:
        print("LOIPEN_UMLEITUNG ist gesetzt, die Live-Pruefung braucht die echten Quellen.", file=sys.stderr)
        return 2
    ausgabe = args.ausgabe
    aufnahme = ausgabe / "aufnahme"
    fetcher = Aufzeichner(HoeflicherFetcher(settings.user_agent, settings.request_delay_s, umleitung=settings.umleitung), aufnahme)

    zeilen = [f"# Live-Prüfung {date.today():%d.%m.%Y}", "",
              "| Quelle | Loipen | Status | Fehler / Warnungen |", "| --- | ---: | --- | --- |"]
    probleme: list[str] = []
    warnungen403: list[str] = []
    bekannt: list[str] = []
    bekannte = lade_bekannte()
    with session_scope() as session:
        lade_und_abgleichen(session, Path(settings.config_dir))
        quellen = session.scalars(select(Quelle).where(Quelle.enabled).order_by(Quelle.key)).all()
        for q in quellen:
            if args.quelle and q.key not in args.quelle:
                continue
            lauf = rufe_quelle_ab(session, q, fetcher)
            text = lauf.fehler or "; ".join(lauf.warnungen)[:300] or ""
            zeilen.append(f"| {q.key} | {lauf.gefunden} | {lauf.status} | {text} |")
            if ist_sperre(lauf.fehler, lauf.gefunden, lauf.warnungen):
                # Quelle sperrt den Runner (z. B. kleinwalsertal.com, 09.12.2026): nur Warnung, Lauf bleibt gruen
                warnungen403.append(f"Quelle {q.key}: HTTP 403 (Quelle sperrt den Abruf von diesem Runner)")
            elif lauf.fehler or lauf.gefunden == 0:
                meldung = f"Quelle {q.key}: {lauf.fehler or '0 Loipen'}"
                eintrag, abgelaufen = bekannte_stoerung(q.key, meldung, bekannte, date.today())
                if eintrag and not abgelaufen:
                    bekannt.append(f"{meldung} (bekannt bis {eintrag['bis']}: {eintrag.get('grund', '')})")
                elif eintrag:
                    probleme.append(f"{meldung} (Eintrag in config/bekannte-stoerungen.yaml seit {eintrag['bis']} "
                                    "abgelaufen: Stoerung klaeren oder Eintrag verlaengern)")
                else:
                    probleme.append(meldung)
        if not args.ohne_wetter:
            wetter = aktualisiere_wetter(session, fetcher)
            zeilen += ["", f"**Wetter:** {wetter.messungen} DWD-Messwerte, {wetter.vorhersagen} Vorhersagewerte (Bright Sky)."]
            zeilen += [f"- {w}" for w in wetter.warnungen]
            if wetter.messungen == 0:
                probleme.append("Wetter: keine DWD-Messwerte geparst")
            if wetter.vorhersagen == 0:
                probleme.append("Wetter: keine Vorhersage geparst")
        if not args.ohne_osm:
            # P40/P39: alle Regionen, eigener Fetcher mit langem Zeitlimit; Fehler sind nur Warnungen
            osm_fetcher = HoeflicherFetcher(settings.user_agent, settings.request_delay_s, timeout_s=180,
                                            umleitung=None if args.osm_direkt else settings.umleitung)
            o = osm.aktualisiere(session, osm_fetcher, hoechstens=1000, auch_mit_strecke=args.osm_direkt)
            # verdichtete Daten je Region als Fixture (tests/fixtures/osm/, CLAUDE.md Regel 10)
            for slug, inhalt in osm.lade(session).items():
                datei = ausgabe / "osm" / f"{slug}.json"
                datei.parent.mkdir(parents=True, exist_ok=True)
                datei.write_text(json.dumps(inhalt, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            zeilen += ["", f"**OpenStreetMap:** {len(o.abgerufen)} Regionen abgerufen, {len(o.fehler)} Fehler."]
            zeilen += [f"- {f}" for f in o.fehler[:20]]
            if args.osm_direkt:
                v = osm.vergleiche(session)
                zeilen += ["", f"**Treffergüte gegen eigene Strecken (tourinfra):** {v.geprueft} Loipen geprüft, "
                           f"{v.zugeordnet} zugeordnet, davon {v.richtig} deckungsgleich (mittlerer Abstand unter 300 m)."]
                zeilen += [f"- daneben: {f}" for f in v.falsch[:40]]
        generator.erzeuge(session, ausgabe / "site", config_dir=settings.config_dir, stale_days=settings.stale_days)

    unbekannt = sorted({m for m in sammler.meldungen if m.startswith("Unbekannter Quelltext")})
    if unbekannt:
        zeilen += ["", "**Unbekannte Begriffe** (Normalisierung ergänzen):"] + [f"- {m}" for m in unbekannt[:50]]
    # D20: Bestandsaufnahme Strecken und Parkinfos aus der eben erzeugten Seite, als eigene Datei
    (ausgabe / "bestandsaufnahme.md").parent.mkdir(parents=True, exist_ok=True)
    bestand = lies_seite(ausgabe / "site")
    (ausgabe / "bestandsaufnahme.md").write_text(als_markdown(bestand, hinweis="Live-Prüfung mit echten Quellen."),
                                                 encoding="utf-8")
    # D27: Datenluecken je Feld und Region aus derselben Seite, auch ins Log (Artefakt-Download geht aus der Cloud nicht)
    luecken = als_luecken(lies_luecken(ausgabe / "site"), hinweis="Live-Prüfung mit echten Quellen.")
    (ausgabe / "datenluecken.md").write_text(luecken, encoding="utf-8")
    print(luecken)
    g = bestand.gesamt
    zeilen += ["", f"**Bestandsaufnahme (D20):** {g.strecke} von {g.loipen} Loipen mit Streckenverlauf "
               f"({g.strecke_osm} aus OpenStreetMap), {g.parken} mit Parkplatz ({g.parken_osm} aus OpenStreetMap); "
               "Tabelle in bestandsaufnahme.md."]
    zeilen += ["", f"{fetcher.anzahl} Antworten aufgezeichnet (Artefakt `live-aufnahme`), Seite im Artefakt `live-seite`."]
    if warnungen403 or bekannt:
        zeilen += ["", "**Warnungen (kein Fehler):**"] + [f"- {w}" for w in warnungen403 + bekannt]
    zeilen += ["", "**Ergebnis:** " + ("alles in Ordnung" if not probleme else "Probleme:")] + [f"- {p}" for p in probleme]

    bericht = "\n".join(zeilen) + "\n"
    ausgabe.mkdir(parents=True, exist_ok=True)
    (ausgabe / "bericht.md").write_text(bericht, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(bericht)
    print(bericht)
    return 1 if probleme else 0


if __name__ == "__main__":
    sys.exit(main())
