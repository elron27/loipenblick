"""Statische Website (E-10, B7).

Der Generator schreibt nach settings.site_dir: die App (HTML, JS, CSS, PWA-Dateien) aus
loipen/generator/static und die Daten als JSON (Index, je Region eine Datei, je Region die
Strecken). Genau dieser Ordner wird im Heimnetz vom Container "vorschau" ausgeliefert und
spaeter unveraendert auf einen Webspace hochgeladen (B12).
"""

import base64
import re
import hashlib
import json
import logging
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen import angaben
from loipen.generator import abo as abo_mod
from loipen.generator import mithilfe as mithilfe_mod
from loipen.generator import seiten as seiten_mod
from loipen.generator.themen import verborgene_bilder
from loipen.generator.daten import baue, sichtbar
from loipen.generator.icons import png_icon
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Quelle
from loipen.statistik import baue_statistik, beispiel_statistik

STATIC = Path(__file__).parent / "static"
VORLAGEN = Path(__file__).parent / "vorlagen"
OSM_KACHELN = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
OSM_ATTRIBUTION = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap-Mitwirkende</a>'
HASH_LAENGE = 12
log = logging.getLogger(__name__)
HINWEIS = "Alle Angaben ohne Gewähr. Quelle und Stand stehen bei jedem Wert."


def _dauer(stunden: int | None) -> str:
    """Speicherdauer der Meldungen als "14 Tagen" statt "336 Stunden" (steht hinter "nach")."""
    h = stunden or 168
    if h % 24:
        return f"{h} Stunden"
    return "einem Tag" if h == 24 else f"{h // 24} Tagen"


# B30 AK 5: Kopfzeile der Testversion (LOIPEN_OEFFENTLICH=false)
ENTSTEHUNG_LINK = '<a href="entstehung/">Wie ich entstanden bin</a> '
TESTBAND = ('<p class="testband" id="testband" role="note"><b>Testversion, nur Test, nicht öffentlich.</b> Hier stehen auch Gebiete, die die öffentliche Seite nicht zeigt.</p>')


def _schreibe(ziel: Path, inhalt: str | bytes) -> None:
    """Schreibt atomar, damit nginx nie eine halbe Datei ausliefert."""
    ziel.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=ziel.parent, prefix=".tmp-")
    with os.fdopen(fd, "wb") as f:
        f.write(inhalt.encode("utf-8") if isinstance(inhalt, str) else inhalt)
    os.chmod(tmp, 0o644)
    os.replace(tmp, ziel)


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def hash_name(ordner: str, slug: str, inhalt: str) -> str:
    """B21: Dateiname mit Inhalts-Hash. Gleiche Daten ergeben den gleichen Namen."""
    h = hashlib.sha256(inhalt.encode("utf-8")).hexdigest()[:HASH_LAENGE]
    return f"{ordner}/{slug}.{h}.json"


def _host(url: str | None) -> str:
    from urllib.parse import urlparse
    return urlparse(url).hostname or "" if url else ""


def app_version() -> str:
    """U41: Version der App aus dem Inhalt ihrer Dateien. Sie aendert sich nur, wenn sich App, Vorlagen
    oder Symbole aendern, nicht bei jedem Datenstand. So laedt das Handy die App nicht stuendlich neu."""
    h = hashlib.sha256()
    for ordner in (STATIC, VORLAGEN, Path(__file__).with_name("icons.py")):
        for datei in sorted(ordner.rglob("*")) if ordner.is_dir() else [ordner]:
            if datei.is_file():
                h.update(datei.relative_to(STATIC.parent).as_posix().encode())
                h.update(datei.read_bytes())
    return h.hexdigest()[:HASH_LAENGE]


def csp(kacheln: dict) -> str:
    """B24: Regeln fuer den Browser, was die Seite laden darf. Sie stehen im Kopf jeder HTML-Datei, weil mancher Webspace
    HTML ohne die Kopfzeilen der .htaccess ausliefert. Das kleine Skript in index.html ist ueber seinen Hash erlaubt."""
    skripte = [teil.split(b"</script>")[0] for teil in (STATIC / "index.html").read_bytes().split(b"<script>")[1:]]
    hashes = "".join(f" 'sha256-{base64.b64encode(hashlib.sha256(s).digest()).decode()}'" for s in skripte)
    bilder = f" https://{_host(kacheln['url'])}" if kacheln.get("fremd", True) else ""
    return (f"default-src 'self'; img-src 'self' data:{bilder}; style-src 'self' 'unsafe-inline'; script-src 'self'{hashes}; "
            "connect-src 'self' https://photon.komoot.io; base-uri 'self'; form-action 'self'")


def rechtliches_fehlt(r: dict) -> list[str]:
    """B6 AK 3: Was im Impressum noch fehlt. Leer heisst: vollstaendig."""
    return [feld for feld, wert in (("Name", r.get("name")), ("Anschrift", r.get("anschrift")),
                                    ("E-Mail", r.get("email"))) if not wert]


SPENDEN_ANBIETER = (("paypal.me", "PayPal"), ("paypal.com", "PayPal"), ("buymeacoffee.com", "Buy Me a Coffee"),
                    ("ko-fi.com", "Ko-fi"), ("liberapay.com", "Liberapay"))


def spenden(url: str | None) -> dict | None:
    """U46/E-28: Spendenlink aus LOIPEN_SPENDEN_URL. Nur https-Adressen, sonst nichts (mit Warnung im Log)."""
    url = (url or "").strip()
    if not url:
        return None
    teile = urlparse(url)
    if teile.scheme != "https" or not teile.hostname or any(z in url for z in "\"<>'` \t\r\n"):
        log.warning("LOIPEN_SPENDEN_URL ist keine gueltige https-Adresse, kein Spendenlink: %r", url)
        return None
    host = teile.hostname.lower().removeprefix("www.")
    anbieter = next((name for domain, name in SPENDEN_ANBIETER if host == domain or host.endswith("." + domain)), host)
    return {"url": url, "anbieter": anbieter}


def erzeuge(
    session: Session,
    site_dir: str | Path,
    jetzt: datetime | None = None,
    config_dir: str | Path | None = None,
    stale_days: int = 7,
    rechtliches: dict | None = None,
    oeffentlich: bool = False,
    kacheln: dict | None = None,
    abo_dateien: dict[str, bytes] | None = None,
    version: str | None = None,
    unplausibel: set[int] | None = None,
    push: dict | None = None,
    zaehler_dateien: dict[str, bytes] | None = None,
    basis_url: str | None = None,
    mithilfe: dict | None = None,
) -> list[Path]:
    """Schreibt die Seite. rechtliches: name, anschrift (Zeilen mit "|" getrennt), email, hoster,
    log_tage, datenschutz_html, spenden_url. kacheln: url, attribution, fremd (B23).
    abo_dateien: Ordner abo/ fuer E-Mail-Abo und Meldungen (E-18), siehe generator/abo.py.
    unplausibel: wird mit den Loipen gefuellt, deren Offen-Meldung unplausibel ist (D19 AK 5).
    push: server und praefix der oeffentlichen ntfy-Themen (N10), sonst kein Push-Hinweis auf der Seite.
    zaehler_dateien: Ordner zaehler/ fuer den Besucherzaehler (B13, E-42), siehe generator/zaehler.py.
    basis_url: oeffentliche Adresse (LOIPEN_OEFFENTLICHE_URL) fuer Canonical, Sitemap und IndexNow (B17).
    mithilfe: passwort und datenordner der versteckten Mitmach-Seite (E-47), nur auf der Testseite, siehe generator/mithilfe.py."""
    site = Path(site_dir)
    jetzt = jetzt or datetime.now(ZoneInfo("Europe/Berlin"))
    daten = baue(session, jetzt, Path(config_dir) if config_dir else CONFIG_DIR, stale_days, oeffentlich=oeffentlich)
    if unplausibel is not None:
        unplausibel.update(daten["unplausibel"])
    stand = app_version()
    basis = basis_url.rstrip("/") if basis_url else None
    r = dict(rechtliches or {})
    kacheln = kacheln or {"url": OSM_KACHELN, "attribution": OSM_ATTRIBUTION, "fremd": True}

    regeln = csp(kacheln)

    geschrieben: list[Path] = []

    def schreibe(rel: str, inhalt: str | bytes) -> None:
        _schreibe(site / rel, inhalt)
        geschrieben.append(site / rel)

    # B17: echte Adressen auch in den App-Daten, damit die App auf /<gebiet>/<loipe>/ statt auf "#/loipe/<id>" verlinkt
    g_pfad, l_pfad = seiten_mod.adressen(daten["regionen"])
    for reg in daten["regionen"].values():
        for g in reg["gebiete"]:
            g["pfad"] = g_pfad.get(g["slug"])
            for l in g["loipen"]:
                l["pfad"] = l_pfad.get(l["id"])

    if abo_dateien and "abo/angabe.php" in abo_dateien:  # M14: "Weißt du das?", nur wo der Betreiber bestaetigen kann
        abo_dateien = {**abo_dateien, "abo/luecken.php": abo_mod.php_array(
            angaben.fragen(daten["regionen"], abo_mod.ziele(session, Path(config_dir) if config_dir else CONFIG_DIR))).encode()}

    # B21: zuerst die Daten mit Inhalts-Hash, der Index (daten.json) verweist erst danach auf sie
    index = daten["index"]
    for eintrag in index["regionen"]:
        slug = eintrag["slug"]
        for feld, ordner, inhalt in (("datei", "daten", _json(daten["regionen"][slug])),
                                     ("strecken", "strecken", _json(daten["strecken"][slug]))):
            eintrag[feld] = hash_name(ordner, slug, inhalt)
            schreibe(eintrag[feld], inhalt)
    index["kacheln"] = kacheln
    spende = spenden(r.get("spenden_url"))
    if spende:  # U46 AK 1: ohne Adresse kein Eintrag, die App zeigt dann nichts
        index["spenden"] = spende
    index["abo"] = bool(abo_dateien)  # N5: Formulare nur, wenn der Webspace sie annimmt
    meldungen = bool(abo_dateien) and "abo/meldung.php" in abo_dateien
    index["meldungen"] = meldungen  # M9 AK 1: Knopf "Ich war heute da" nur mit den Skripten
    meldungen_stunden, meldungen_vorab = 168, False
    meldungen_uebersicht = meldungen and "abo/pruefen.php" in abo_dateien  # M11
    index["betreiber"] = meldungen_uebersicht  # M12: Link zur Anmeldung im Fuss der App
    if meldungen:
        m = re.search(rb"'meldungen_stunden' => '(\d+)'", abo_dateien.get("abo/einstellungen.php", b""))
        meldungen_stunden = int(m.group(1)) if m else 168
        meldungen_vorab = b"'meldungen_vorab' => '1'" in abo_dateien.get("abo/einstellungen.php", b"")
    index["push"] = push or None  # N10: ntfy-Themen je Loipe und Gebiet
    index["zaehler"] = bool(zaehler_dateien)  # B13: die App meldet Aufrufe nur, wenn der Webspace sie zaehlt
    if version:  # B4: Stand des Images in der Fusszeile, damit ein Update am NAS pruefbar ist
        index["image"] = version[:7] if len(version) == 40 else version

    # U19, U37-U39: Saisonstatistik und erfundener Beispielwinter, ebenfalls mit Inhalts-Hash
    index["statistik"] = {}
    for feld, inhalt in (("datei", _json(baue_statistik(session, daten, jetzt))),
                         ("beispiel", _json(beispiel_statistik(session, daten, jetzt)))):
        index["statistik"][feld] = hash_name("statistik", "statistik" if feld == "datei" else "beispiel", inhalt)
        schreibe(index["statistik"][feld], inhalt)

    konfig = Path(config_dir) if config_dir else CONFIG_DIR
    texte, schneetage, landschaften, seit, entstehung = (lade_yaml(konfig / n) if (konfig / n).is_file() else {}
                                                         for n in ("gebietstexte.yaml", "schneetage.yaml", "landschaften.yaml",
                                                                   "gebiete-seit.yaml", "entstehung.yaml"))
    verborgen = verborgene_bilder(daten, landschaften)
    heute = jetzt.astimezone(ZoneInfo("Europe/Berlin")).date()
    alle_seiten = seiten_mod.baue_seiten(daten, basis, texte, schneetage, landschaften, heute,
                                         (seit, entstehung.get("etappen") or []))
    mit_entstehung = any(x["pfad"] == "entstehung/" for x in alle_seiten)
    for quelle in sorted(STATIC.rglob("*")):
        if quelle.is_file():
            rel = quelle.relative_to(STATIC).as_posix()
            if rel in verborgen:
                (site / rel).unlink(missing_ok=True)
                continue
            inhalt = quelle.read_bytes()
            if rel in ("index.html", "sw.js"):
                inhalt = inhalt.replace(b"__STAND__", stand.encode())  # neue App-Version -> Cache erneuern
                if rel == "index.html":
                    inhalt = inhalt.replace(b"__CSP__", regeln.encode(), 1)
                if rel == "index.html" and not mit_entstehung:  # B17 AK 15: kein Link auf eine Seite, die es nicht gibt
                    inhalt = inhalt.replace(ENTSTEHUNG_LINK.encode(), b"")
                if rel == "index.html" and not oeffentlich:
                    inhalt = inhalt.replace(b"<title>", b'<meta name="robots" content="noindex, nofollow">\n<title>', 1)
                    # B30 AK 5: sichtbarer Hinweis, dass dies die Testversion ist
                    inhalt = inhalt.replace(b'<header class="top">', TESTBAND.encode() + b'\n<header class="top">', 1)
                if rel == "index.html" and basis:  # B17 AK 6: Startseite mit Canonical und WebSite-Angabe
                    kopf = (f'<link rel="canonical" href="{basis}/">\n<script type="application/ld+json">'
                            + seiten_mod._jsonld({"@context": "https://schema.org", "@type": "WebSite",
                                                  "name": "Loipenblick", "url": basis + "/", "inLanguage": "de"})
                            + "</script>\n</head>")
                    inhalt = inhalt.replace(b"</head>", kopf.encode(), 1)
            schreibe(rel, inhalt)
    schreibe("icon-192.png", png_icon(192))
    schreibe("icon-512.png", png_icon(512))
    schreibe("icon-maskable-512.png", png_icon(512, rand=0.14))  # U40: Android schneidet rund zu
    schreibe("icon-180.png", png_icon(180))  # U40: iPhone (apple-touch-icon)

    # B6, B16, B25, B24: Textseiten, Server-Konfiguration, robots.txt
    env = Environment(loader=FileSystemLoader(VORLAGEN), autoescape=select_autoescape(["j2"]),
                      trim_blocks=True, lstrip_blocks=True)
    env.globals["csp"] = Markup(regeln)
    env.globals["entstehung_link"] = Markup(ENTSTEHUNG_LINK) if mit_entstehung else ""
    env.globals["dauer"] = _dauer
    env.globals["stand"] = stand  # auch in Makros: eine neue App-Version holt neue Bilder
    anschrift = [z.strip() for z in (r.get("anschrift") or "").split("|") if z.strip()]
    quellen = [{"name": q.name, "url": q.base_url, "host": _host(q.base_url)}
               for q in session.scalars(select(Quelle).where(Quelle.enabled).order_by(Quelle.name))
               if sichtbar(q, oeffentlich)]
    werte = {"name": r.get("name"), "anschrift": anschrift, "email": r.get("email"), "hoster": r.get("hoster"),
             "log_tage": r.get("log_tage") or 7, "statistik_logs": bool(r.get("statistik_logs")),
             "kacheln_fremd": kacheln.get("fremd", True), "quellen": quellen,
             "fehlt": rechtliches_fehlt(r), "abo": bool(abo_dateien), "meldungen": meldungen, "meldungen_stunden": meldungen_stunden,
             "meldungen_vorab": meldungen_vorab, "meldungen_uebersicht": meldungen_uebersicht, "spenden": spende,
             "push": push or None, "zaehler": bool(zaehler_dateien),
             "eigener_text": Markup(r["datenschutz_html"]) if r.get("datenschutz_html") else None}
    for name, titel, base in (("impressum", "Impressum", None), ("datenschutz", "Datenschutz", None),
                              ("hinweise", "Hinweise und Betreiber", None), ("404", "Nicht gefunden", "/")):
        inhalt = Markup(env.get_template(f"{name}.html.j2").render(**werte))
        schreibe(f"{name}.html", env.get_template("seite.html.j2").render(
            titel=titel, inhalt=inhalt, stand=stand, oeffentlich=oeffentlich, base=base, spenden=spende,
            testband=Markup(TESTBAND)))
    schreibe(".htaccess", env.get_template("htaccess.j2").render(oeffentlich=oeffentlich))
    if abo_dateien:
        for rel, inhalt in abo_dateien.items():
            schreibe(rel, inhalt)
    elif (site / "abo").is_dir():
        shutil.rmtree(site / "abo")  # Abo abgeschaltet: keine verwaisten Skripte in der Vorschau
    if zaehler_dateien:
        for rel, inhalt in zaehler_dateien.items():
            schreibe(rel, inhalt)
    elif (site / "zaehler").is_dir():
        shutil.rmtree(site / "zaehler")
    mithilfe_dateien = mithilfe_mod.dateien(
        session, daten["regionen"], (mithilfe or {}).get("passwort"), oeffentlich, seite=basis or "",
        datenordner=(mithilfe or {}).get("datenordner", ""), config_dir=Path(config_dir) if config_dir else CONFIG_DIR,
        jetzt=jetzt) if mithilfe else {}
    if mithilfe_dateien:
        for rel, inhalt in mithilfe_dateien.items():
            schreibe(rel, inhalt)
        index["mithilfe"] = True  # Entwicklermodus: die Loipenseite laedt mithilfe/loipe.js, wenn der Browser angemeldet ist
    elif (site / "mithilfe").is_dir():
        shutil.rmtree(site / "mithilfe")  # E-47: nie auf der oeffentlichen Seite, nie ohne Passwort
    # B17: eigene Seiten je Gebiet und Loipe, Sitemap, robots.txt, IndexNow-Schluessel
    alter_stand = {}
    if (site / seiten_mod.STAND_DATEI).exists():
        try:
            alter_stand = json.loads((site / seiten_mod.STAND_DATEI).read_text(encoding="utf-8"))
        except ValueError:
            alter_stand = {}
    inhalte: dict[str, str] = {}
    indexiert: list[str] = []
    fehlerhafte = 0
    for s in alle_seiten:
        try:
            krumen = [("Loipenblick", "./#/"), ("Alle Gebiete", "gebiete/")]
            if s["vorlage"] == "gebiet.html.j2":
                krumen.append((s["werte"]["g"]["name"], s["pfad"]))
            elif s["vorlage"] == "region.html.j2":
                krumen.append((s["werte"]["region"]["name"], s["pfad"]))
            elif s["vorlage"] == "thema.html.j2":
                krumen = [krumen[0], ("Entdecken", "entdecken/"), (s["werte"]["t"]["name"], s["pfad"])]
            elif s["vorlage"] in ("entstehung.html.j2", "ohne-status.html.j2"):
                krumen = [krumen[0], ("Entdecken", "entdecken/"), (s["h1"], s["pfad"])]
            elif s["vorlage"] == "entdecken.html.j2":
                krumen = [krumen[0], (s["h1"], s["pfad"])]
            elif s["vorlage"] == "loipe.html.j2":
                krumen += [(s["werte"]["g"]["name"], s["werte"]["gpfad"]), (s["h1"], s["pfad"])]
            else:
                krumen = krumen[:1] + [("Alle Gebiete", s["pfad"])]
            krumen_html = Markup(env.get_template("_krumen.html.j2").render(krumen=krumen))
            inhalt = Markup(env.get_template(s["vorlage"]).render(krumen_html=krumen_html, **s["werte"]))
        except Exception:  # B34: eine kaputte Einzelseite darf weder den Lauf noch die Startseite verhindern
            fehlerhafte += 1
            if fehlerhafte <= 3:
                log.exception("Seite %s nicht erzeugt, die alte bleibt stehen", s["pfad"])
            alt = site / s["pfad"] / "index.html"
            if alt.is_file():
                inhalte[s["pfad"]] = alt.read_text(encoding="utf-8")
                if s["index"]:
                    indexiert.append(s["pfad"])
            continue
        html = env.get_template("seite.html.j2").render(
            titel=s["h1"], kopf_titel=s["titel"], beschreibung=s["beschreibung"], inhalt=inhalt, stand=stand,
            oeffentlich=oeffentlich, base="/", spenden=spende, testband=Markup(TESTBAND), krumen_html=krumen_html,
            robots=None if s["index"] else "noindex, follow", seitenart="einzelseite",
            voll=s["vorlage"] in ("thema.html.j2", "entdecken.html.j2", "entstehung.html.j2", "ohne-status.html.j2"),
            canonical=f"{basis}/{s['pfad']}" if basis and s["index"] else None,
            jsonld=[Markup(j) for j in s["jsonld"]])
        schreibe(s["pfad"] + "index.html", html)
        inhalte[s["pfad"]] = html
        if s["index"]:
            indexiert.append(s["pfad"])
    if fehlerhafte:
        log.error("%d Einzelseiten nicht erzeugt (Fehler in der Vorlage)", fehlerhafte)
    neuer_stand = seiten_mod.lastmod(alter_stand, inhalte, heute.isoformat())
    for pfad in set(alter_stand) - set(neuer_stand):  # entfallene Seiten auch in der Vorschau entfernen
        alt = site / pfad / "index.html"
        if alt.is_file():
            alt.unlink()
            try:
                alt.parent.rmdir()
                alt.parent.parent.rmdir() if pfad.count("/") > 1 else None
            except OSError:
                pass
    _schreibe(site / seiten_mod.STAND_DATEI, _json(neuer_stand))
    if basis:
        start = [("", heute.isoformat())]  # Startseite aendert sich mit jedem Stand
        schreibe("sitemap.xml", seiten_mod.sitemap(basis, start + [(p, neuer_stand[p][1]) for p in indexiert]))
        if oeffentlich:
            schluessel = seiten_mod.indexnow_schluessel(basis)
            schreibe(f"{schluessel}.txt", schluessel)
    elif (site / "sitemap.xml").exists():
        (site / "sitemap.xml").unlink()
    schreibe("robots.txt", seiten_mod.robots(oeffentlich, basis))

    schreibe("daten.json", _json(index))  # zuletzt: erst jetzt sieht die Vorschau den neuen Stand

    # Dateien frueherer Laeufe, die es nicht mehr gibt (alte Hash-Namen, entfernte Regionen), aufraeumen
    for unterordner in ("daten", "strecken", "statistik"):
        for datei in (site / unterordner).glob("*.json"):
            if datei not in geschrieben:
                datei.unlink()
    return geschrieben
