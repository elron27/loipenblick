"""Worker-Container: Konfiguration abgleichen, Quellen abrufen, Seite erzeugen.

    python -m loipen.worker          Zeitplan starten (Standard im Container, B3)
    python -m loipen.worker sicherung  Datenbank sofort sichern (B14)
    python -m loipen.worker lauf     einmal alle Quellen abrufen und die Seite erzeugen
    python -m loipen.worker schnee   einmal alle Schneequellen abrufen (Schneekarte, S1)
    python -m loipen.worker schnee-archiv <quelle> [von] [bis]   fruehere Winter nachladen (S5)
"""

import logging
import signal
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import select

from loipen import generator, osm
from loipen.ablauf import rufe_quelle_ab
from loipen.benachrichtigung import PushKonfig, entprelle
from loipen.betriebslog import Betriebslog, smtp_mailer
from loipen.benachrichtigung import veroeffentliche as push_veroeffentliche
from loipen.config import get_settings
from loipen.db import session_scope
from loipen.ereignisse import (
    benachrichtige, lade_abos, ntfy_sender, pruefe_abos,
)
from loipen.fetcher import HoeflicherFetcher
from loipen.generator import abo as abo_vorlage
from loipen.generator import zaehler as zaehler_vorlage
from loipen.mailabo import AboKonfig, lauf_abo, smtp_versand
from loipen.konfig import ausgeblendet, lade_und_abgleichen, lade_yaml
from loipen.models import Quelle, utcnow
from loipen.sicherung import sichere
from loipen.waechter import melde as waechter_melde
from loipen.upload import UploadFehler, upload_meldung, veroeffentliche
from loipen.wetter import aktualisiere_wetter
from loipen.zeitplan import ist_faellig

log = logging.getLogger("loipen.worker")

# Ein Fetcher fuer die Lebensdauer des Workers, damit der ETag-Cache zwischen den Laeufen bleibt (P7)
_fetcher: HoeflicherFetcher | None = None


def fetcher() -> HoeflicherFetcher:
    global _fetcher
    if _fetcher is None:
        settings = get_settings()
        _fetcher = HoeflicherFetcher(settings.user_agent, settings.request_delay_s, umleitung=settings.umleitung)
    return _fetcher


def lauf(nur_faellige: datetime | None = None, abrufer=None, sender=None) -> None:
    """Ein Lauf. Mit nur_faellige werden nur Quellen abgerufen, deren Zeitplan passt."""
    settings = get_settings()
    sender = sender or ntfy_sender(settings.ntfy_url)
    ereignisse, meldungen, waechter = [], [], []
    with session_scope() as session:
        # Konfiguration bei jedem Lauf neu lesen: neue Quellen ohne Neustart (P2)
        lade_und_abgleichen(session, Path(settings.config_dir))
        quellen = session.scalars(select(Quelle).where(Quelle.enabled)).all()
        for quelle in quellen:
            if nur_faellige and not ist_faellig(nur_faellige, quelle.config.get("zeitplan")):
                continue
            if quelle.config.get("erlaubnis") == "abgelehnt":  # B30: doppelt abgesichert, enabled ist schon aus
                continue
            log.info("Quelle %s wird abgerufen", quelle.key)
            ergebnis = rufe_quelle_ab(session, quelle, abrufer or fetcher())
            ereignisse += ergebnis.ereignisse
            if ergebnis.waechter:  # B26 statt der alten Meldung bei jedem Statuswechsel
                waechter.append(ergebnis.waechter)
            log.info(
                "Quelle %s: %d Loipen, %d neue Zustaende%s",
                quelle.key, ergebnis.gefunden, ergebnis.neu,
                f", Fehler: {ergebnis.fehler}" if ergebnis.fehler else "",
            )
        try:
            wetter = aktualisiere_wetter(session, abrufer or fetcher())
            log.info("Wetter: %d Messwerte, %d Vorhersagewerte", wetter.messungen, wetter.vorhersagen)
            for w in wetter.warnungen:
                log.warning("Wetter: %s", w)
        except Exception:  # Wetter darf den Lauf nie verhindern
            log.exception("Wetter-Aktualisierung fehlgeschlagen")
        if abrufer is None:  # P40/P39: OpenStreetMap einmal pro Woche je Region, eigener Fetcher mit langem Zeitlimit
            try:
                osm_fetcher = HoeflicherFetcher(settings.user_agent, settings.request_delay_s, timeout_s=180,
                                                umleitung=settings.umleitung)
                try:
                    o = osm.aktualisiere(session, osm_fetcher)
                finally:
                    osm_fetcher.close()
                if o.abgerufen or o.fehler:
                    log.info("OpenStreetMap: %d Regionen aktualisiert, %d Fehler", len(o.abgerufen), len(o.fehler))
            except Exception:
                log.exception("OpenStreetMap-Aktualisierung fehlgeschlagen")
        unplausibel: set[int] = set()
        generator.erzeuge(session, settings.site_dir, config_dir=settings.config_dir, stale_days=settings.stale_days,
                          rechtliches=rechtliches(settings), oeffentlich=settings.oeffentlich,
                          abo_dateien=abo_dateien(session, settings), version=settings.version,
                          unplausibel=unplausibel, push=PushKonfig.aus_settings(settings).fuer_seite(),
                          zaehler_dateien=zaehler_dateien(session, settings),
                          basis_url=settings.oeffentliche_url,
                          mithilfe={"passwort": settings.mithilfe_passwort, "datenordner": settings.mithilfe_datenordner})
        if vorschau_aktiv(settings):
            baue_vorschau(session, settings)
        ereignisse = ohne_unplausible(ereignisse, unplausibel)
        ereignisse = ohne_ausgeblendete(ereignisse, Path(settings.config_dir))
        # N11: Wiederholungen zurueckhalten, fuer alle Kanaele. Eingetragen wird vor dem Versand: Ein
        # Versandfehler holt eine Nachricht nicht nach, sonst kaemen bei einer Stoerung spaeter Doppelte.
        ereignisse = entprelle(session, ereignisse)
    log.info("Seite erzeugt in %s", settings.site_dir)
    meldung = hochladen(settings)
    if meldung:
        meldungen.append(meldung)
    meldung = hochladen_vorschau(settings)
    if meldung:
        meldungen.append(meldung)
    _melde(settings, sender, ereignisse, meldungen)
    melde_waechter(settings, sender, waechter)


def melde_waechter(settings, sender, meldungen, mail=None) -> dict:
    """B26: nach dem Commit, damit ein Versandfehler nie Daten gefaehrdet."""
    an = settings.waechter_mail or settings.impressum_email
    absender = settings.abo_absender or an
    if mail is None and settings.smtp_host:
        versand = smtp_versand(AboKonfig.aus_settings(settings))

        def mail(m):
            fehler = versand([m])[0]
            if fehler:
                raise fehler
    try:
        return waechter_melde(meldungen, sender, mail, an, absender)
    except Exception:
        log.exception("Quellen-Waechter: Meldung fehlgeschlagen")
        return {"push": 0, "mail": 0}


def abo_dateien(session, settings) -> dict[str, bytes]:
    """E-18: Ordner abo/ nur, wenn Adresse, Schluessel und Absender in der .env stehen."""
    return abo_vorlage.dateien(session, AboKonfig.aus_settings(settings),
                               meldungen_an=settings.abo_meldungen_an or settings.impressum_email,
                               datenordner=settings.abo_datenordner,
                               meldungen=abo_vorlage.MeldungenKonfig.aus_settings(settings))


def zaehler_dateien(session, settings) -> dict[str, bytes]:
    """B13/E-42: Ordner zaehler/ nur mit LOIPEN_ZAEHLER_PASSWORT. Test- und Release-Seite liegen in
    getrennten Web-Ordnern und zaehlen darum getrennt; die Auswertung der Testseite traegt das Zeichen."""
    return zaehler_vorlage.dateien(session, settings.zaehler_passwort, oeffentlich=settings.oeffentlich,
                                   seite=settings.oeffentliche_url or "", datenordner=settings.zaehler_datenordner,
                                   config_dir=Path(settings.config_dir))


def rechtliches(settings) -> dict:
    """B6: Impressum und Datenschutz kommen aus der .env auf dem NAS, nie aus dem Repo."""
    text = None
    if settings.datenschutz_datei:
        try:
            text = Path(settings.datenschutz_datei).read_text(encoding="utf-8")
        except OSError:
            log.exception("Datenschutztext %s nicht lesbar, nehme die Vorlage", settings.datenschutz_datei)
    return {"name": settings.impressum_name, "anschrift": settings.impressum_anschrift,
            "email": settings.impressum_email, "hoster": settings.hoster, "log_tage": settings.log_tage,
            "datenschutz_html": text, "spenden_url": getattr(settings, "spenden_url", None)}


def hochladen(settings, **kw) -> tuple[str, str] | None:
    """B8: nach jedem Lauf hochladen, wenn ein Ziel eingerichtet ist. Gibt eine Push-Meldung zurueck."""
    if not settings.upload_url:
        return None
    fehlt = generator.rechtliches_fehlt(rechtliches(settings))
    status = Path(settings.backup_dir) / "upload-status.json"
    try:
        if fehlt:  # B6 AK 3: ohne vollstaendiges Impressum geht nichts online
            raise UploadFehler("Impressum unvollständig, es fehlen: " + ", ".join(fehlt))
        veroeffentliche(settings, settings.site_dir, **kw)
        return upload_meldung(status, True, None)
    except Exception as e:
        log.error("Upload: %s", e)
        return upload_meldung(status, False, str(e))


def vorschau_aktiv(settings) -> bool:
    """B35: Vorschau bauen, wenn sie eingeschaltet ist oder ein Upload-Ziel fuer sie in der .env steht."""
    return bool(getattr(settings, "vorschau", False) or getattr(settings, "vorschau_upload_url", None))


def baue_vorschau(session, settings) -> None:
    """B35: zweiter Seitenbau aus derselben Datenbank, ohne erneuten Abruf. Ein Fehler hier darf die
    Testseite nie verhindern."""
    try:
        ziel = _Vorschauziel(settings)
        zaehler = (zaehler_vorlage.dateien(session, settings.zaehler_passwort, oeffentlich=True,
                                           seite=settings.vorschau_url or "", datenordner=settings.zaehler_datenordner,
                                           config_dir=Path(settings.config_dir))
                   if getattr(settings, "zaehler_passwort", None) else None)
        generator.erzeuge(session, settings.vorschau_site_dir, config_dir=settings.config_dir,
                          stale_days=settings.stale_days, rechtliches=rechtliches(settings),
                          version=settings.version, vorschau=True, oeffentlich=ziel.oeffentlich,
                          vorschau_band=bool(getattr(settings, "vorschau_hinweis", False)),
                          push=PushKonfig.aus_settings(settings).fuer_seite(), zaehler_dateien=zaehler,
                          basis_url=settings.vorschau_url)
        log.info("Vorschau erzeugt in %s", settings.vorschau_site_dir)
    except Exception:
        log.exception("Vorschau nicht erzeugt")


class _Vorschauziel:
    """Die Einstellungen der Vorschau: eigenes Upload-Ziel und eigene Adresse, sonst wie die Testseite.
    Kein Heartbeat (gehoert zur Testseite). Suchmaschinen und IndexNow nur mit LOIPEN_VORSCHAU_SUCHMASCHINEN."""

    def __init__(self, basis):
        self._basis = basis
        self.upload_url = basis.vorschau_upload_url
        self.upload_passwort = basis.vorschau_upload_passwort
        self.oeffentliche_url = basis.vorschau_url
        self.oeffentlich = bool(getattr(basis, "vorschau_suchmaschinen", False))
        self.heartbeat_url = None

    def __getattr__(self, name):
        return getattr(self._basis, name)


def vorschau_fehlt(settings) -> list[str]:
    """B35 AK 5: Was vor dem ersten Upload der Vorschau noch fehlt. Leer heisst: darf hochladen."""
    r = rechtliches(settings)
    fehlt = ["Impressum " + f for f in generator.rechtliches_fehlt(r)]
    if not r.get("hoster") and not r.get("datenschutz_html"):
        fehlt.append("Datenschutz (LOIPEN_HOSTER oder eigener Text)")
    if not str(settings.vorschau_url or "").startswith("https://"):
        fehlt.append("https-Adresse in LOIPEN_VORSCHAU_URL")
    return fehlt


def hochladen_vorschau(settings, **kw) -> tuple[str, str] | None:
    """B35: die Vorschau auf ihr eigenes Ziel hochladen, nur mit Impressum, Datenschutz und HTTPS."""
    if not getattr(settings, "vorschau_upload_url", None):
        return None
    status = Path(settings.backup_dir) / "upload-status-vorschau.json"
    try:
        fehlt = vorschau_fehlt(settings)
        if fehlt:
            raise UploadFehler("Vorschau nicht hochgeladen, es fehlen: " + ", ".join(fehlt))
        veroeffentliche(_Vorschauziel(settings), settings.vorschau_site_dir, **kw)
        meldung = upload_meldung(status, True, None)
    except Exception as e:
        log.error("Upload Vorschau: %s", e)
        meldung = upload_meldung(status, False, str(e))
    return (meldung[0].replace("Upload", "Upload der Vorschau"), meldung[1]) if meldung else None


def ohne_ausgeblendete(ereignisse: list, config_dir: Path) -> list:
    """B30 AK 3: Was die Seite nicht zeigt, meldet auch kein Push und kein Abo-Mail. B30 AK 5: Meldungen gehen
    nach aussen, deshalb gilt hier immer die oeffentliche Seite; nur_test-Gebiete melden auch in der Testversion nichts."""
    gebiete_aus, loipen_aus = ausgeblendet(lade_yaml(config_dir / "gebiete.yaml"))
    return [e for e in ereignisse if e.gebiet not in gebiete_aus and (e.gebiet, e.loipe) not in loipen_aus]


def ohne_unplausible(ereignisse: list, unplausibel: set[int]) -> list:
    """D19 AK 5: Die Seite zeigt eine unplausible Offen-Meldung geschlossen, also meldet auch kein Push
    und kein Abo-Mail sie als befahrbar oder frisch gespurt."""
    bleiben = []
    for e in ereignisse:
        if e.art != "schliesst" and e.loipe_id in unplausibel:
            log.info("Ereignis %s fuer %s nicht gemeldet: Offen-Meldung unplausibel (D19)", e.art, e.loipe)
        else:
            bleiben.append(e)
    return bleiben


def _melde(settings, sender, ereignisse, meldungen) -> None:
    """Push nach dem Commit, damit ein Versandfehler nie Daten gefaehrdet (N4)."""
    try:
        cfg = Path(settings.config_dir)
        abos = lade_abos(cfg)
        for f in pruefe_abos(abos, lade_yaml(cfg / "gebiete.yaml")):
            log.warning("abos.yaml: %s", f)
        n = benachrichtige(abos, ereignisse, sender)
        if sender:
            for titel, text in meldungen:
                sender(titel, text)
        log.info("%d Ereignisse, %d Alarme gesendet", len(ereignisse), n)
    except Exception:
        log.exception("Benachrichtigung fehlgeschlagen")
    try:  # E-18: Abgleich mit dem Webspace, Meldungen als Push, Abo-Mails per SMTP
        lauf_abo(session_scope, AboKonfig.aus_settings(settings), ereignisse, sender)
    except Exception:
        log.exception("E-Mail-Abo fehlgeschlagen")
    push = PushKonfig.aus_settings(settings)
    if push.aktiv and ereignisse:
        try:  # N10: oeffentliche ntfy-Themen je Loipe und Gebiet
            with session_scope() as session:
                n = push_veroeffentliche(session, push, ereignisse, betreiber=sender)
            log.info("%d oeffentliche Push-Nachrichten", n)
        except Exception:
            log.exception("Oeffentlicher Push fehlgeschlagen")


def sicherung() -> None:
    settings = get_settings()
    try:
        ziel = sichere(settings.database_url, settings.backup_dir, utcnow())
        log.info("Sicherung geschrieben: %s", ziel)
    except Exception:
        log.exception("Sicherung fehlgeschlagen")
        sender = ntfy_sender(settings.ntfy_url)
        if sender:
            try:
                sender("Loipenblick: Sicherung fehlgeschlagen", "Siehe Log des Worker-Containers.")
            except Exception:
                log.exception("Meldung ueber fehlgeschlagene Sicherung nicht gesendet")


def tick() -> None:
    lauf(nur_faellige=datetime.now(ZoneInfo(get_settings().timezone)))


def schnee_tick() -> None:
    """S1: Schneekarte stuendlich um :20, jede Quelle zu ihren Uhrzeiten. Getrennt vom Loipen-Lauf (E-34)."""
    from loipen.schnee import job
    try:
        job.lauf(nur_faellige=True, sender=ntfy_sender(get_settings().ntfy_url))
    except Exception:
        log.exception("Schneekarte: Sammel-Lauf fehlgeschlagen")


def _beenden(signum, frame):
    """docker stop schickt SIGTERM: sauber beenden, damit die Marke weg ist und keine Absturz-Mail kommt."""
    raise SystemExit(0)


def job(fn, betrieb: Betriebslog | None):
    """B34: Ein Job darf den Worker nie beenden; danach gesammelte Fehler melden."""
    def ausfuehren(*args, **kwargs):
        try:
            fn(*args, **kwargs)
        except Exception:
            log.exception("Job %s fehlgeschlagen", getattr(fn, "__name__", fn))
        finally:
            if betrieb:
                betrieb.pruefe()
    ausfuehren.__name__ = getattr(fn, "__name__", "job")
    return ausfuehren


def starte(betrieb: Betriebslog | None = None, scheduler_klasse=BlockingScheduler) -> None:
    settings = get_settings()
    log.info("Loipenblick Version %s startet", settings.version)
    # Beim Start einmal, damit die Vorschau sofort etwas zeigt. B34: Ein Fehler hier (z. B. Datenbank noch
    # nicht bereit) beendete frueher den ganzen Container; jetzt laeuft der Zeitplan trotzdem an.
    job(lauf, betrieb)()
    scheduler = _Zeitplan(scheduler_klasse(timezone=settings.timezone), betrieb)
    scheduler.add_job(tick, "cron", minute=0)
    scheduler.add_job(schnee_tick, "cron", minute=20, max_instances=1, coalesce=True)  # Schneekarte (S1)
    scheduler.add_job(sicherung, "cron", hour=3, minute=30)  # taeglich, B14
    scheduler.start()


class _Zeitplan:
    """BlockingScheduler, dessen Jobs ueber job() laufen (B34): kein Job beendet den Worker."""

    def __init__(self, scheduler, betrieb: Betriebslog | None):
        self.scheduler, self.betrieb = scheduler, betrieb

    def add_job(self, fn, *args, **kwargs):
        return self.scheduler.add_job(job(fn, self.betrieb), *args, **kwargs)

    def start(self):
        self.scheduler.start()


def befehl(argv: list[str], betrieb: Betriebslog | None = None) -> None:
    if argv[:1] == ["lauf"]:
        lauf()
        return
    if argv[:1] == ["sicherung"]:
        sicherung()
        return
    if argv[:1] == ["schnee"]:
        from loipen.schnee import job as schnee_job
        schnee_job.lauf()
        return
    if argv[:1] == ["schnee-archiv"] and len(argv) >= 2:
        from loipen.schnee import job as schnee_job
        log.info("Archiv: %s", schnee_job.nachladen(*argv[1:4]))
        return
    starte(betrieb)


def main(argv: list[str], mailer=None, sender=None) -> None:
    """B34: Log in Datei und Container-Protokoll; Absturz und Fehler per Mail (und Push, falls eingerichtet)."""
    settings = get_settings()
    dauerbetrieb = not argv
    betrieb = Betriebslog(settings, mailer=mailer if mailer is not None else smtp_mailer(settings),
                          sender=sender if sender is not None else ntfy_sender(settings.ntfy_url))
    betrieb.richte_ein(marke=dauerbetrieb)
    vorher = None
    if dauerbetrieb:
        try:
            vorher = signal.signal(signal.SIGTERM, _beenden)
        except ValueError:  # pragma: no cover - nur im Hauptthread moeglich
            pass
    try:
        befehl(argv, betrieb)
    except (SystemExit, KeyboardInterrupt):
        log.info("Worker wird beendet")
        raise
    except BaseException as ex:
        betrieb.absturz(ex)
        raise
    finally:
        betrieb.schliesse()
        if vorher is not None:
            signal.signal(signal.SIGTERM, vorher)


if __name__ == "__main__":
    main(sys.argv[1:])
