"""Upload der erzeugten Seite auf den Webspace (B8, B21, B22, B24).

Ablauf in zwei Phasen, damit Besucher nie einen halben Stand sehen:

1. Neue Daten-Dateien mit Inhalts-Hash (daten/, strecken/). Vorhandene Namen werden nicht neu
   geschrieben, weil gleicher Name gleicher Inhalt heisst.
2. Alle anderen Dateien, jeweils unter einem temporaeren Namen und dann per Umbenennen.
   daten.json, index.html und sw.js kommen ganz zum Schluss: erst jetzt sieht ein Besucher den
   neuen Stand.

Alle Dateien werden erst nach vollstaendiger Uebertragung umbenannt, ein Abbruch hinterlaesst also nie eine halbe
Datei unter dem richtigen Namen.

Danach werden Hash-Dateien geloescht, auf die weder der neue noch der vorige Stand verweist.
Der Stand des letzten Uploads liegt als .loipen-upload.json auf dem Server (die .htaccess sperrt
versteckte Dateien). Nur das NAS baut Verbindungen auf.
"""

from __future__ import annotations

import ftplib
import hashlib
import io
import json
import logging
import posixpath
import re
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol
from urllib.parse import unquote, urlparse

from loipen.betriebsstatus import code_von, klasse_von

log = logging.getLogger("loipen.upload")

STAND_DATEI = ".loipen-upload.json"
# B24 AK 1: nur diese Dateiarten gehen auf den Server
FREIGABE = {".html", ".css", ".js", ".json", ".png", ".webp", ".svg", ".webmanifest", ".pmtiles", ".txt", ".ico", ".xml"}
FREIGABE_NAMEN = {".htaccess"}
HASH_DATEI = re.compile(r"^(daten|strecken|statistik)/[^/]+\.[0-9a-f]{12}\.json$")
ZULETZT = ("daten.json", "sw.js", "index.html")  # Einstieg, in dieser Reihenfolge
# B17: eigene Seiten je Gebiet und Loipe (<gebiet>/index.html, <gebiet>/<loipe>/index.html)
SEITE = re.compile(r"^(?!abo/|zaehler/|mithilfe/)[a-z0-9-]+/(?:[a-z0-9-]+/)?index\.html$")
INDEXNOW = "https://api.indexnow.org/indexnow"
HASH_ORDNER = ("daten", "strecken", "statistik")
# Rund 3.000 Ordner per FTPS aufzulisten dauert viele Minuten (22.12.2026: 26 Minuten je Upload). Darum gilt fuer die
# Seiten der gemerkte Stand; vollstaendig aufgelistet wird nur ohne Stand und einmal am Tag.
VOLL_LISTE_S = 24 * 3600
# E-18, B13, E-47: Skripte abgeschalteter Teile verschwinden vom Server, ihre Daten und .htaccess-Sperren bleiben
BILD = re.compile(r"^bilder/[a-z0-9-]+\.webp$")  # B17 AK 13: faellt weg, wenn sein Gebiet nicht mehr gezeigt wird
SKRIPT = re.compile(r"^(abo|zaehler|mithilfe)/(?!daten/)[^/]+\.(php|js|css)$")
LANGSAM_S = 300  # B17 AK 9: ein Upload ueber 5 Minuten gibt eine Warnung


class UploadFehler(Exception):
    pass


class Ziel(Protocol):
    def dateien(self, ordner: tuple[str, ...] | None = None) -> set[str]: ...
    def lies(self, rel: str) -> bytes | None: ...
    def schreibe(self, rel: str, inhalt: bytes) -> None: ...
    def benenne(self, von: str, nach: str) -> None: ...
    def loesche(self, rel: str) -> bool | None: ...  # False: liegt vielleicht noch da
    def schliesse(self) -> None: ...


@dataclass
class Ergebnis:
    hochgeladen: list[str] = field(default_factory=list)
    unveraendert: int = 0
    geloescht: list[str] = field(default_factory=list)
    ausgelassen: list[str] = field(default_factory=list)
    erzeugt: str | None = None


def freigegeben(rel: str) -> bool:
    name = posixpath.basename(rel)
    if name in FREIGABE_NAMEN:
        return True
    if any(teil.startswith(".") for teil in rel.split("/")):
        return False
    # E-18: PHP nur fuer das E-Mail-Abo im Ordner abo/, nie dessen Daten (die erzeugt der Webspace selbst)
    if rel.startswith("abo/") and name.endswith(".php"):
        return not rel.startswith("abo/daten/")
    # B13/E-42: PHP des Besucherzaehlers im Ordner zaehler/, nie dessen Daten
    if rel.startswith("zaehler/daten/"):
        return False
    if rel.startswith("zaehler/") and name.endswith(".php"):
        return True
    # E-47: Mitmach-Seite (nur Testseite): PHP, JS und CSS im Ordner mithilfe/, nie deren Daten
    if rel.startswith("mithilfe/daten/"):
        return False
    if rel.startswith("mithilfe/") and name.endswith(".php"):
        return True
    return posixpath.splitext(name)[1].lower() in FREIGABE


def _sha(inhalt: bytes) -> str:
    return hashlib.sha256(inhalt).hexdigest()


def _verweise(index: dict) -> set[str]:
    return ({r[f] for r in index.get("regionen", []) for f in ("datei", "strecken") if r.get(f)}
            | {v for v in (index.get("statistik") or {}).values() if v})


def _schreibe_alle(ziel: Ziel, auftraege: list[tuple[str, bytes, bool]], parallel: int) -> None:
    """Schreibt (rel, inhalt, atomar) auf das Ziel. atomar: unter temporaerem Namen, dann Umbenennen.
    Mit parallel > 1 und einem Ziel mit klon() schreiben mehrere Verbindungen gleichzeitig; jede Datei
    geht genau einmal raus, ein Fehler in einer Verbindung bricht den ganzen Upload ab."""

    def schreibe(z: Ziel, rel: str, inhalt: bytes, atomar: bool) -> None:
        if not atomar:
            z.schreibe(rel, inhalt)
            return
        kopf, name = posixpath.split(rel)
        tmp = posixpath.join(kopf, f".tmp-{name}")
        z.schreibe(tmp, inhalt)
        z.benenne(tmp, rel)

    n = min(parallel, len(auftraege))
    if n <= 1 or not hasattr(ziel, "klon"):
        for rel, inhalt, atomar in auftraege:
            schreibe(ziel, rel, inhalt, atomar)
        return

    abbruch = threading.Event()  # nach einem Fehler schreibt keine Verbindung weiter

    def arbeite(z: Ziel, teil: list[tuple[str, bytes, bool]]) -> None:
        try:
            for rel, inhalt, atomar in teil:
                if abbruch.is_set():
                    return
                schreibe(z, rel, inhalt, atomar)
        except BaseException:
            abbruch.set()
            raise
        finally:
            if z is not ziel:
                try:
                    z.schliesse()
                except Exception:
                    pass

    # n Verbindungen insgesamt: die offene und n-1 weitere
    zusaetzlich: list[Ziel] = []
    try:
        for _ in range(n - 1):
            zusaetzlich.append(ziel.klon())
    except BaseException:
        for z in zusaetzlich:
            z.schliesse()
        raise
    teile = [auftraege[i::n] for i in range(n)]
    with ThreadPoolExecutor(max_workers=n) as pool:
        for f in [pool.submit(arbeite, z, t) for z, t in zip([ziel] + zusaetzlich, teile)]:
            f.result()


def _lies_stand(ziel: Ziel) -> dict:
    roh = ziel.lies(STAND_DATEI)
    try:
        stand = json.loads(roh) if roh else {}
    except ValueError:  # beschaedigt: wie der erste Upload, mit vollstaendiger Liste
        stand = {}
    return {"dateien": {}, "verweise": [], **(stand if isinstance(stand, dict) else {})}


def _schreibe_stand(ziel: Ziel, stand: dict) -> None:
    ziel.schreibe(".tmp-" + STAND_DATEI, json.dumps(stand, ensure_ascii=False).encode())
    ziel.benenne(".tmp-" + STAND_DATEI, STAND_DATEI)


def lade_hoch(site_dir: str | Path, ziel: Ziel, parallel: int = 1, uhr: Callable[[], float] = time.time) -> Ergebnis:
    """Laedt site_dir nach ziel. Wirft bei einem Fehler; der alte Stand bleibt dann vollstaendig."""
    site = Path(site_dir)
    erg = Ergebnis()
    lokal: dict[str, bytes] = {}
    for p in sorted(site.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(site).as_posix()
        if freigegeben(rel):
            lokal[rel] = p.read_bytes()
        else:
            erg.ausgelassen.append(rel)
    if "daten.json" not in lokal or "index.html" not in lokal:
        raise UploadFehler("Im Seitenordner fehlen daten.json oder index.html, nichts hochgeladen.")
    index = json.loads(lokal["daten.json"])
    erg.erzeugt = index.get("erzeugt")
    fehlende = _verweise(index) - lokal.keys()
    if fehlende:
        raise UploadFehler(f"daten.json verweist auf fehlende Dateien: {sorted(fehlende)[:3]}")

    vorher = _lies_stand(ziel)
    jetzt, voll_am = uhr(), vorher.get("voll_am")
    if vorher["dateien"] and voll_am and 0 <= jetzt - voll_am < VOLL_LISTE_S:
        auf_server = ziel.dateien(HASH_ORDNER) | set(vorher["dateien"])
    else:
        auf_server, voll_am = ziel.dateien(), jetzt
        for rel in [r for r in auf_server if posixpath.basename(r).startswith(".tmp-")]:
            ziel.loesche(rel)  # Rest eines abgebrochenen Uploads
            auf_server.discard(rel)

    # Phase 1: Hash-Dateien, die es auf dem Server noch nicht gibt
    neu = []
    for rel, inhalt in lokal.items():
        if HASH_DATEI.match(rel):
            if rel in auf_server:
                erg.unveraendert += 1
                continue
            neu.append((rel, inhalt, True))
    _schreibe_alle(ziel, neu, parallel)
    erg.hochgeladen.extend(r for r, _, _ in neu)
    auf_server.update(r for r, _, _ in neu)

    # Phase 2: alles andere per temporaerem Namen und Umbenennen, der Einstieg zuletzt
    def geaendert(rel: str) -> bool:
        return not (vorher["dateien"].get(rel) == _sha(lokal[rel]) and rel in auf_server)

    rest = [r for r in lokal if not HASH_DATEI.match(r) and r not in ZULETZT]
    erg.unveraendert += sum(1 for r in rest if not geaendert(r))
    neu = [(r, lokal[r], True) for r in rest if geaendert(r)]
    if vorher["dateien"] and neu:
        # Bricht der Upload ab, liegt von diesen Dateien ein unbekannter Stand auf dem Server: vorher im
        # gemerkten Stand entwerten, damit der naechste Versuch sie sicher neu schreibt
        # (leerer Hash = passt zu keinem Inhalt; der Eintrag bleibt, damit entfallene Seiten spaeter geloescht werden)
        offen = {r for r, _, _ in neu} | set(ZULETZT)
        _schreibe_stand(ziel, {**vorher, "voll_am": voll_am,
                               "dateien": {r: "" if r in offen else s for r, s in vorher["dateien"].items()}})
    _schreibe_alle(ziel, neu, parallel)  # erst wenn alle fertig sind, folgt der Einstieg
    erg.hochgeladen.extend(r for r, _, _ in neu)
    for rel in [r for r in ZULETZT if r in lokal]:
        if not geaendert(rel):
            erg.unveraendert += 1
            continue
        _schreibe_alle(ziel, [(rel, lokal[rel], True)], 1)
        erg.hochgeladen.append(rel)

    # B17 AK 7: Seiten entfallener Gebiete und Loipen entfernen; die .htaccess leitet ihre Adresse weiter
    bleibt: dict[str, str] = {}
    for rel in sorted(vorher["dateien"]):
        if (SEITE.match(rel) or BILD.match(rel) or SKRIPT.match(rel)) and rel not in lokal and rel in auf_server:
            if ziel.loesche(rel) is False:
                bleibt[rel] = ""  # im gemerkten Stand lassen, damit der naechste Upload es wieder versucht
            else:
                erg.geloescht.append(rel)

    # Stand merken, dann aufraeumen: alte Hash-Dateien des vorletzten Stands und fruehere Reste
    # Zweiter Versuch mit demselben Stand (Pruefung danach fehlgeschlagen): der wirkliche Vorgaenger bleibt behalten
    davor = vorher.get("verweise_davor", []) if vorher.get("erzeugt") == erg.erzeugt else vorher["verweise"]
    behalten = _verweise(index) | set(davor)
    stand = {"erzeugt": erg.erzeugt, "verweise": sorted(_verweise(index)), "verweise_davor": sorted(davor), "voll_am": voll_am,
             "dateien": {r: _sha(i) for r, i in lokal.items() if not HASH_DATEI.match(r)} | bleibt}
    _schreibe_stand(ziel, stand)
    for rel in sorted(auf_server):
        if HASH_DATEI.match(rel) and rel not in behalten:
            ziel.loesche(rel)
            erg.geloescht.append(rel)
    return erg


def pruefe_oeffentlich(url: str, erzeugt: str | None, abruf: Callable[[str], bytes] | None = None) -> None:
    """B21 AK 2: daten.json ueber die oeffentliche Adresse holen und den Stand vergleichen."""
    if abruf is None:
        import httpx

        def abruf(u: str) -> bytes:
            r = httpx.get(u, timeout=30, headers={"Cache-Control": "no-cache"}, follow_redirects=True)
            r.raise_for_status()
            return r.content
    roh = abruf(url.rstrip("/") + f"/daten.json?pruefung={int(time.time())}")
    online = json.loads(roh).get("erzeugt")
    if online != erzeugt:
        raise UploadFehler(f"Öffentliche Seite zeigt Stand {online}, erwartet {erzeugt}.")


# ---------- Ziele ----------

class OrdnerZiel:
    """Ein lokaler Ordner als Ziel: fuer Tests und fuer ein eingebundenes Netzlaufwerk."""

    def __init__(self, ordner: str | Path):
        self.ordner = Path(ordner)
        self.ordner.mkdir(parents=True, exist_ok=True)

    def dateien(self, ordner=None) -> set[str]:
        wurzeln = [self.ordner] if ordner is None else [self.ordner / o for o in ordner if (self.ordner / o).is_dir()]
        return {p.relative_to(self.ordner).as_posix() for w in wurzeln for p in w.rglob("*") if p.is_file()}

    def lies(self, rel):
        p = self.ordner / rel
        return p.read_bytes() if p.exists() else None

    def schreibe(self, rel, inhalt):
        p = self.ordner / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(inhalt)

    def benenne(self, von, nach):
        (self.ordner / von).replace(self.ordner / nach)

    def loesche(self, rel):
        (self.ordner / rel).unlink(missing_ok=True)

    def klon(self):
        return self

    def schliesse(self):
        pass


class SftpZiel:
    """SFTP mit Passwort oder Schluessel. Der Server muss in known_hosts stehen (kein blindes Vertrauen)."""

    def __init__(self, host, port, benutzer, pfad, passwort=None, schluessel=None, known_hosts=None):
        import paramiko

        self._args = (host, port, benutzer, pfad, passwort, schluessel, known_hosts)
        self.pfad = pfad.rstrip("/") or "."
        self.client = paramiko.SSHClient()
        if not known_hosts or not Path(known_hosts).exists():
            raise UploadFehler("SFTP braucht eine known_hosts-Datei mit dem Fingerabdruck des Servers "
                               "(LOIPEN_UPLOAD_KNOWN_HOSTS).")
        self.client.load_host_keys(known_hosts)
        self.client.set_missing_host_key_policy(paramiko.RejectPolicy())
        self.client.connect(host, port=port, username=benutzer, password=passwort, key_filename=schluessel,
                            timeout=30, allow_agent=False, look_for_keys=False)
        self.sftp = self.client.open_sftp()
        self._ordner: set[str] = set()

    def _abs(self, rel):
        return posixpath.join(self.pfad, rel)

    def dateien(self, ordner=None) -> set[str]:
        import stat
        gefunden, offen = set(), [""] if ordner is None else list(ordner)
        while offen:
            rel = offen.pop()
            try:
                eintraege = self.sftp.listdir_attr(self._abs(rel) if rel else self.pfad)
            except FileNotFoundError:
                if ordner is None:
                    raise
                continue  # diesen Ordner gibt es auf dem Server noch nicht
            for e in eintraege:
                r = posixpath.join(rel, e.filename) if rel else e.filename
                if stat.S_ISDIR(e.st_mode or 0):
                    offen.append(r)
                else:
                    gefunden.add(r)
        return gefunden

    def lies(self, rel):
        try:
            with self.sftp.open(self._abs(rel), "rb") as f:
                return f.read()
        except FileNotFoundError:
            return None

    def _mkdirs(self, rel_ordner):
        teile, aktuell = [t for t in rel_ordner.split("/") if t], self.pfad
        for t in teile:
            aktuell = posixpath.join(aktuell, t)
            if aktuell in self._ordner:
                continue
            try:
                self.sftp.stat(aktuell)
            except FileNotFoundError:
                try:
                    self.sftp.mkdir(aktuell)
                except OSError:  # eine andere Verbindung war schneller
                    self.sftp.stat(aktuell)
            self._ordner.add(aktuell)

    def schreibe(self, rel, inhalt):
        self._mkdirs(posixpath.dirname(rel))
        self.sftp.putfo(io.BytesIO(inhalt), self._abs(rel))

    def benenne(self, von, nach):
        self.sftp.posix_rename(self._abs(von), self._abs(nach))  # ersetzt atomar

    def loesche(self, rel):
        try:
            self.sftp.remove(self._abs(rel))
        except FileNotFoundError:
            pass  # schon weg, z. B. nach einem abgebrochenen Aufraeumen

    def klon(self):
        return SftpZiel(*self._args)

    def schliesse(self):
        self.client.close()


class FtpsZiel:
    """FTP ueber TLS (explizit), fuer Webspace ohne SSH. Umbenennen ersetzt je nach Server nicht; dann weicht
    die alte Datei kurz auf einen Zwischennamen aus und kommt zurueck, wenn das Umbenennen scheitert."""

    def __init__(self, host, port, benutzer, pfad, passwort):
        self._args = (host, port, benutzer, pfad, passwort)
        self.ftp = ftplib.FTP_TLS(context=ssl.create_default_context(), timeout=60)
        self.ftp.connect(host, port or 21)
        self.ftp.login(benutzer, passwort or "")
        self.ftp.prot_p()
        self.pfad = pfad.rstrip("/") or "."
        self._ordner: set[str] = set()  # schon angelegte Ordner: spart je Datei einen Rundlauf pro Ebene

    def _abs(self, rel):
        return posixpath.join(self.pfad, rel)

    def dateien(self, ordner=None) -> set[str]:
        gefunden, offen = set(), [""] if ordner is None else list(ordner)
        while offen:
            rel = offen.pop()
            try:
                eintraege = list(self.ftp.mlsd(self._abs(rel) if rel else self.pfad, facts=["type"]))
            except ftplib.error_perm:
                if ordner is None:
                    raise
                continue  # diesen Ordner gibt es auf dem Server noch nicht
            for name, fakten in eintraege:
                if name in (".", ".."):
                    continue
                r = posixpath.join(rel, name) if rel else name
                (offen.append(r) if fakten.get("type") == "dir" else gefunden.add(r))
        return gefunden

    def lies(self, rel):
        puffer = io.BytesIO()
        try:
            self.ftp.retrbinary("RETR " + self._abs(rel), puffer.write)
        except ftplib.error_perm:
            return None
        return puffer.getvalue()

    def schreibe(self, rel, inhalt):
        aktuell = self.pfad
        for t in [t for t in posixpath.dirname(rel).split("/") if t]:
            aktuell = posixpath.join(aktuell, t)
            if aktuell in self._ordner:
                continue
            try:
                self.ftp.mkd(aktuell)
            except ftplib.error_perm:
                pass
            self._ordner.add(aktuell)
        self.ftp.storbinary("STOR " + self._abs(rel), io.BytesIO(inhalt))

    def benenne(self, von, nach):
        try:
            self.ftp.rename(self._abs(von), self._abs(nach))
        except ftplib.error_perm:
            kopf, name = posixpath.split(nach)
            alt = self._abs(posixpath.join(kopf, f".tmp-alt-{name}"))
            self.ftp.rename(self._abs(nach), alt)
            try:
                self.ftp.rename(self._abs(von), self._abs(nach))
            except Exception:
                self.ftp.rename(alt, self._abs(nach))
                raise
            self.ftp.delete(alt)

    def loesche(self, rel):
        try:
            self.ftp.delete(self._abs(rel))
        except ftplib.error_perm as e:  # meist schon weg; ein Rest darf den Upload nicht verhindern
            log.warning("Upload: %s nicht gelöscht: %s", rel, e)
            return False

    def klon(self):
        return FtpsZiel(*self._args)

    def schliesse(self):
        try:
            self.ftp.quit()
        except Exception:
            self.ftp.close()


def oeffne_ziel(url: str, passwort: str | None = None, schluessel: str | None = None,
                known_hosts: str | None = None) -> Ziel:
    u = urlparse(url)
    pfad = unquote(u.path) or "."
    if u.scheme == "sftp":
        return SftpZiel(u.hostname, u.port or 22, unquote(u.username or ""), pfad, passwort, schluessel, known_hosts)
    if u.scheme == "ftps":
        return FtpsZiel(u.hostname, u.port or 21, unquote(u.username or ""), pfad, passwort)
    if u.scheme == "file":
        return OrdnerZiel(pfad)
    raise UploadFehler(f"Unbekanntes Upload-Ziel {u.scheme!r}: erlaubt sind sftp://, ftps:// und file://")


def geaenderte_seiten(site_dir: str | Path, erg: Ergebnis, basis: str) -> list[str]:
    """B17 AK 10: Adressen der neu hochgeladenen Seiten, die in der Sitemap stehen (noindex-Seiten nicht)."""
    karte = Path(site_dir) / "sitemap.xml"
    if not karte.is_file():
        return []
    gelistet = set(re.findall(r"<loc>([^<]+)</loc>", karte.read_text(encoding="utf-8")))
    basis = basis.rstrip("/")
    urls = []
    for rel in erg.hochgeladen:
        if rel == "index.html":
            url = basis + "/"
        elif SEITE.match(rel):
            url = basis + "/" + rel[: -len("index.html")]
        else:
            continue
        if url in gelistet:
            urls.append(url)
    return urls


def melde_indexnow(basis: str, urls: list[str], senden: Callable[[str, dict], None] | None = None) -> None:
    """B17 AK 10: geaenderte Seiten an IndexNow melden (Bing, Yandex, Seznam, Naver). Google nutzt IndexNow
    nicht und liest die Sitemap. Ein Fehler hier stoert den Upload nie."""
    from loipen.generator.seiten import indexnow_schluessel
    if not urls:
        return
    basis = basis.rstrip("/")
    schluessel = indexnow_schluessel(basis)
    if senden is None:
        import httpx

        def senden(url: str, daten: dict) -> None:
            httpx.post(url, json=daten, timeout=30).raise_for_status()
    for i in range(0, len(urls), 10000):  # hoechstens 10.000 Adressen je Meldung
        senden(INDEXNOW, {"host": urlparse(basis).hostname, "key": schluessel,
                          "keyLocation": f"{basis}/{schluessel}.txt", "urlList": urls[i:i + 10000]})
    log.info("IndexNow: %d geänderte Seiten gemeldet", len(urls))


def veroeffentliche(settings, site_dir, oeffne=oeffne_ziel, pruefe=pruefe_oeffentlich,
                    schlafe=time.sleep, ping: Callable[[str], None] | None = None,
                    indexnow: Callable[[str, dict], None] | None = None,
                    uhr: Callable[[], float] = time.monotonic) -> Ergebnis:
    """Bis zu drei Versuche (B21 AK 3), danach UploadFehler. Nach Erfolg der Heartbeat (B22) und auf der
    oeffentlichen Seite die Meldung an IndexNow (B17 AK 10)."""
    wartezeiten = [int(w) for w in str(settings.upload_wartezeiten_s).split(",") if w.strip()]
    letzter: Exception | None = None
    for versuch in range(len(wartezeiten) + 1):
        ziel = None
        try:
            ziel = oeffne(settings.upload_url, settings.upload_passwort, settings.upload_schluessel,
                          settings.upload_known_hosts)
            beginn = uhr()
            erg = lade_hoch(site_dir, ziel, getattr(settings, "upload_parallel", 1))
            dauer = uhr() - beginn
            if dauer > LANGSAM_S:
                log.warning("Upload dauerte %d s für %d Dateien, länger als %d s", dauer, len(erg.hochgeladen),
                            LANGSAM_S)
            if settings.oeffentliche_url:
                pruefe(settings.oeffentliche_url, erg.erzeugt)
            log.info("Upload fertig: %d Dateien neu, %d unverändert, %d gelöscht",
                     len(erg.hochgeladen), erg.unveraendert, len(erg.geloescht))
            if settings.heartbeat_url:
                try:
                    (ping or _ping)(settings.heartbeat_url)
                except Exception:
                    log.exception("Heartbeat nicht erreichbar")
            if getattr(settings, "oeffentlich", False) and settings.oeffentliche_url:
                try:
                    melde_indexnow(settings.oeffentliche_url,
                                   geaenderte_seiten(site_dir, erg, settings.oeffentliche_url), indexnow)
                except Exception:
                    log.exception("IndexNow nicht erreichbar")
            return erg
        except Exception as e:  # Netz, Anmeldung, Pruefung: alles zaehlt als Fehlversuch
            letzter = e
            log.warning("Upload Versuch %d fehlgeschlagen: %s", versuch + 1, e)
            if versuch < len(wartezeiten):
                schlafe(wartezeiten[versuch])
        finally:
            if ziel is not None:
                try:
                    ziel.schliesse()
                except Exception:
                    pass
    raise UploadFehler(f"Upload nach {len(wartezeiten) + 1} Versuchen fehlgeschlagen: {letzter}")


def _ping(url: str) -> None:
    import httpx
    httpx.get(url, timeout=15).raise_for_status()


def upload_meldung(status_datei: Path, ok: bool, fehler: str | None,
                   dauer_s: float | None = None, ex: BaseException | None = None) -> tuple[str, str] | None:
    """Push nur beim Wechsel zwischen ok und Fehler, wie bei den Quellen (B2)."""
    vorher = None
    if status_datei.exists():
        try:
            vorher = json.loads(status_datei.read_text(encoding="utf-8")).get("ok")
        except ValueError:
            vorher = None
    status_datei.parent.mkdir(parents=True, exist_ok=True)
    status_datei.write_text(json.dumps({"ok": ok, "fehler": fehler, "zeit": time.time(), "dauer_s": dauer_s,
                                        "klasse": klasse_von(ex), "code": code_von(ex)}), encoding="utf-8")
    if not ok and vorher is not False:
        return ("Loipenblick: Upload fehlgeschlagen", f"Die öffentliche Seite zeigt weiter den alten Stand. {fehler}")
    if ok and vorher is False:
        return ("Loipenblick: Upload wieder in Ordnung", "Die öffentliche Seite ist wieder aktuell.")
    return None
