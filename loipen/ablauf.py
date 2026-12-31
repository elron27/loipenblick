"""Eine Quelle abrufen und das Ergebnis speichern: Stammdaten, Zustand, Historie, Monitoring."""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from loipen import plausibel
from loipen.adapters import ADAPTERS
from loipen.adapters.base import Fetcher, LoipenDaten
from loipen.adapters.normalisierung import bereinige_text
from loipen.models import Gebiet, Loipe, Quelle, Schwierigkeit, Status, Technik, Zustand, utcnow
from loipen.ereignisse import Ereignis, ereignis_fuer
from loipen.details import uebernimm_stammdaten, wende_gepflegte_an
from loipen.waechter import Meldung, pruefe
from loipen.zeitplan import uhrzeiten
from loipen.zustand import letzte_zustaende, letzter_zustand, speichere_zustand

log = logging.getLogger("loipen.ablauf")

# B29: Eine Loipe, die ihre Quelle in vollstaendigen Laeufen so lange nicht mehr meldet, wird ausgeblendet
# (active = False). Meldet die Quelle sie wieder, ist sie sofort wieder da.
VERSCHWUNDEN_STUNDEN = 48
HANDLISTE = "handloipen"  # Loipenliste in sources.yaml: dort gestrichene Loipen verschwinden sofort, nicht erst nach 48 Stunden
# Quellen mit mindestens vier Abrufen am Tag (z. B. Kaiserwinkl, alle 2 Stunden) haben zwischen zwei Abrufen nie mehr
# als eine Nacht Pause: Eine Loipe, die in drei Abrufen hintereinander fehlt, ist umbenannt oder abgebaut. Ohne diese
# Verkuerzung blieb eine umbenannte Loipe 2 Tage als "offen, seit 2 Tagen nichts Neues" stehen (Kaiserwinkl, 25.12.2026).
VERSCHWUNDEN_STUNDEN_OFT = 18
OFT_ABRUFE_PRO_TAG = 4


def verschwunden_stunden(quelle, jetzt: datetime) -> int:
    """18 h nur, wenn heute (in der Saison) mindestens vier Abrufe stattfinden; in der Nebensaison (ein Abruf am Tag) 48 h."""
    plan = (quelle.config or {}).get("zeitplan") or {}
    if not plan.get("saison_uhrzeiten"):
        return VERSCHWUNDEN_STUNDEN
    return VERSCHWUNDEN_STUNDEN_OFT if len(uhrzeiten(jetzt.date(), plan)) >= OFT_ABRUFE_PRO_TAG else VERSCHWUNDEN_STUNDEN


# Laenger ist keine Loipe (laengste echte: Rennsteig, 141 km). Groessere Werte sind Lesefehler, z. B. Meter als km.
MAX_LAENGE_KM = 200
STAMMDATEN_DIR = Path(__file__).resolve().parent.parent / "config" / "stammdaten"  # D21, wie loipen/konfig.py


@dataclass
class QuellenLauf:
    quelle: str
    gefunden: int = 0
    neu: int = 0
    geaendert: int = 0
    fehler: str | None = None
    warnungen: list[str] = field(default_factory=list)
    ereignisse: list[Ereignis] = field(default_factory=list)
    status_vorher: str | None = None
    status: str | None = None
    waechter: Meldung | None = None  # B26
    ausgeblendet: list[str] = field(default_factory=list)  # B29


def _stammdaten(loipe: Loipe, d: LoipenDaten) -> None:
    """Uebernimmt, was die Quelle liefert. Ein leerer Wert ueberschreibt nie einen bekannten."""
    loipe.name = bereinige_text(d.name)
    loipe.source_url = d.source_url
    von_quelle: set[str] = set()
    for feld in ("laenge_km", "lat", "lon", "nachtloipe", "rundkurs", "hund_erlaubt", "kunstschnee",
                 "loipengebiet", "einstiege"):
        wert = getattr(d, feld)
        if wert is not None:
            setattr(loipe, feld, wert)
            von_quelle.add(feld)
    if d.stammdaten:
        uebernimm_stammdaten(loipe, d.stammdaten, herkunft="quelle", url=d.source_url)
    if d.technik != Technik.UNBEKANNT:
        loipe.technik = d.technik.value
        von_quelle.add("technik")
    if d.schwierigkeit != Schwierigkeit.UNBEKANNT:
        loipe.schwierigkeit = d.schwierigkeit.value
        von_quelle.add("schwierigkeit")
    # D40: was die Quelle selbst nennt, ist nicht mehr "von Hand" oder "aus OSM" (Herkunft der Kernfelder loeschen)
    if loipe.herkunft and von_quelle & set(loipe.herkunft):
        loipe.herkunft = {k: v for k, v in loipe.herkunft.items() if k not in von_quelle}
    if d.verlauf:
        # GeoJSON LineString, Koordinaten als [lon, lat]
        loipe.verlauf = {"type": "LineString", "coordinates": [[lon, lat] for lat, lon in d.verlauf]}
    loipe.active = True


def verwirf_unmoegliche_laenge(d: LoipenDaten, lauf: QuellenLauf) -> None:
    """Laengen ueber MAX_LAENGE_KM werden nicht uebernommen, sondern gemeldet."""
    if d.laenge_km is not None and d.laenge_km > MAX_LAENGE_KM:
        lauf.warnungen.append(f"{d.name}: Länge {d.laenge_km:g} km ist unmöglich und wird nicht übernommen")
        d.laenge_km = None


BELEG_STAND_TAGE = 7  # wie plausibel.STAND_MAX_TAGE
BEFAHRBAR = (Status.OFFEN, Status.EINGESCHRAENKT)


def hat_beleg(d: LoipenDaten, jetzt: datetime) -> bool:
    """Belegt die Quelle ein "offen" selbst? Eigener Stand der letzten Tage, gespurte Kilometer oder Schneehoehe > 0."""
    if d.quelle_aktualisiert_at is not None and jetzt - _aware(d.quelle_aktualisiert_at) <= timedelta(days=BELEG_STAND_TAGE):
        return True
    return any((km or 0) > 0 for km in (d.gespurt_gesamt_km, d.gespurt_klassisch_km, d.gespurt_skating_km)) or (d.schneehoehe_cm or 0) > 0


def wende_beleg_pflicht_an(d: LoipenDaten, jetzt: datetime) -> bool:
    """Meldet der Betreiber "offen" ohne Zeitangabe (Quellen mit config.offen_beleg == "pflicht"), bleibt es "offen",
    dazu steht der Hinweis, dass keine Zeit angegeben ist (Stefan 27.12.2026, Obertauern Weltcuploipe; vorher
    "unbekannt", Muensingen 11.12.2026). Den Schutz gegen "gruen ohne Beleg" uebernimmt die Schnee- und
    Wetterpruefung D19 (plausibel.gruende). Gibt True zurueck, wenn der Hinweis gesetzt wurde."""
    if d.status not in BEFAHRBAR or hat_beleg(d, jetzt):
        return False
    if not plausibel.ist_offen_ohne_beleg(d.hinweis):
        d.hinweis = f"{d.hinweis}. {plausibel.OFFEN_OHNE_BELEG}" if d.hinweis else plausibel.OFFEN_OHNE_BELEG
    return True


def rufe_quelle_ab(
    session: Session, quelle: Quelle, fetcher: Fetcher, jetzt: datetime | None = None
) -> QuellenLauf:
    jetzt = jetzt or utcnow()
    lauf = QuellenLauf(quelle=quelle.key, status_vorher=quelle.last_status)
    adapter = ADAPTERS.get(quelle.adapter)
    if adapter is None:
        lauf.fehler = f"kein Adapter '{quelle.adapter}'"
        _monitoring(session, quelle, lauf, jetzt, 0.0)
        return lauf

    start = time.monotonic()
    try:
        config = dict(quelle.config or {})
        if getattr(adapter, "braucht_bestand", False):
            # tirol.at: Detailseiten zuerst fuer Loipen, deren Laenge noch unbekannt ist
            config["_mit_laenge"] = set(session.scalars(select(Loipe.source_key).where(
                Loipe.quelle_id == quelle.id, Loipe.laenge_km.is_not(None))))
        ergebnis = adapter.run(quelle.base_url, config, fetcher)
    except Exception as e:  # eine kaputte Quelle darf die anderen nicht stoppen
        log.exception("Quelle %s fehlgeschlagen", quelle.key)
        lauf.fehler = f"{type(e).__name__}: {e}"
        _monitoring(session, quelle, lauf, jetzt, time.monotonic() - start)
        return lauf

    lauf.warnungen = list(ergebnis.warnungen)
    gebiete = {g.slug: g for g in session.scalars(select(Gebiet))}
    # Loipen und letzte Zustaende der Quelle auf einmal, nicht je Loipe eine Abfrage
    bestand = {l.source_key: l for l in session.scalars(select(Loipe).where(Loipe.quelle_id == quelle.id))}
    letzte = letzte_zustaende(session, quelle.id)
    gesehen: set[str] = set()
    nicht_gespeichert = 0
    beleg_pflicht = (quelle.config or {}).get("offen_beleg") == "pflicht"
    for d in ergebnis.loipen:
        gesehen.add(d.source_key)
        if beleg_pflicht:
            wende_beleg_pflicht_an(d, jetzt)
        gebiet = gebiete.get(d.gebiet_slug)
        if gebiet is None:
            lauf.warnungen.append(f"{d.name}: unbekanntes Gebiet {d.gebiet_slug}")
            continue
        verwirf_unmoegliche_laenge(d, lauf)
        try:  # eigener Savepoint: ein Wert, den die Datenbank ablehnt, kostet nur diese eine Loipe
            with session.begin_nested():
                neu, ereignis = _speichere_loipe(session, quelle, d, gebiet, ergebnis.vollstaendig, jetzt, bestand, letzte)
        except SQLAlchemyError as e:
            log.exception("Quelle %s: Loipe %r nicht gespeichert", quelle.key, d.name[:80])
            lauf.warnungen.append(f"{d.name[:80]}: nicht gespeichert ({type(e).__name__})")
            nicht_gespeichert += 1
            continue
        lauf.gefunden += 1
        lauf.neu += neu
        if ereignis:
            lauf.ereignisse.append(ereignis)
    if ergebnis.vollstaendig and lauf.gefunden > 0:
        _blende_verschwundene_aus(session, quelle, gesehen, lauf, jetzt)
    elif not ergebnis.vollstaendig:
        lauf.warnungen.append("Nur ein Teil der Seiten lesbar; fehlende Loipen behalten ihren letzten Zustand")
    if nicht_gespeichert and not lauf.gefunden:
        lauf.fehler = f"Keine der {nicht_gespeichert} Loipen ließ sich speichern"
    _monitoring(session, quelle, lauf, jetzt, time.monotonic() - start)
    return lauf


def _speichere_loipe(session: Session, quelle: Quelle, d: LoipenDaten, gebiet: Gebiet, vollstaendig: bool,
                     jetzt: datetime, bestand: dict[str, Loipe],
                     letzte: dict[int, Zustand]) -> tuple[bool, Ereignis | None]:
    """Eine Loipe samt Zustand speichern. Gibt (neuer Zustand?, Ereignis) zurueck. bestand und letzte werden
    fortgeschrieben, weil eine Quelle dieselbe Loipe zweimal nennen kann."""
    loipe = bestand.get(d.source_key)
    if loipe is None:
        loipe = Loipe(quelle=quelle, source_key=d.source_key, name=bereinige_text(d.name), source_url=d.source_url)
        session.add(loipe)
    loipe.gebiet = gebiet
    _stammdaten(loipe, d)
    session.flush()
    wende_gepflegte_an(loipe, quelle.key, STAMMDATEN_DIR)  # D21: auch fuer neue Loipen

    for feld, roh in d.unbekannte_begriffe:
        log.warning(
            "Unbekannter Quelltext in Quelle %s, Loipe %s: Feld %s, Rohtext %r",
            quelle.key, d.name, feld, roh,
        )
    alt = letzte.get(loipe.id)
    if not vollstaendig and not d.zustand_gelesen and d.status == Status.UNBEKANNT and alt is not None:
        # B28: Seite mit dem Zustand fehlt in diesem Teillauf, der letzte bekannte Zustand bleibt stehen
        return False, None
    zustand, neu = speichere_zustand(
        session,
        loipe,
        {
            "status": d.status,
            "status_klassisch": d.status_klassisch.value if d.status_klassisch else None,
            "status_skating": d.status_skating.value if d.status_skating else None,
            "gespurt_klassisch_km": d.gespurt_klassisch_km,
            "gespurt_skating_km": d.gespurt_skating_km,
            "gespurt_gesamt_km": d.gespurt_gesamt_km,
            "schneehoehe_cm": d.schneehoehe_cm,
            "schneehoehe_berg_cm": d.schneehoehe_berg_cm,
            "hinweis": d.hinweis,
            "sperrgrund": d.sperrgrund,
            "quelle_aktualisiert_at": d.quelle_aktualisiert_at,
            "rohtext": d.rohtext or d.status_rohtext,
        },
        jetzt,
        alt,
    )
    bestand[d.source_key], letzte[loipe.id] = loipe, zustand
    if d.status == Status.GESCHLOSSEN and plausibel.tageswert(zustand, quelle.config) == Status.UNBEKANNT.value:
        return neu, None  # D19 AK 15: "geschlossen" ohne Datum meldet niemandem eine Schliessung
    return neu, ereignis_fuer(loipe, alt, zustand, d.stand_ist_spurung) if neu else None


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _blende_verschwundene_aus(session: Session, quelle: Quelle, gesehen: set[str], lauf: QuellenLauf,
                              jetzt: datetime) -> None:
    """B29: Loipen, die die Quelle seit VERSCHWUNDEN_STUNDEN nicht mehr fuehrt, nicht mehr zeigen.

    Nur nach einem vollstaendigen Lauf ohne Fehler. Liefert die Quelle weniger als die Haelfte der bisher
    gezeigten Loipen, ist eher die Seite kaputt als das Angebot geschrumpft (B26): dann wird nichts
    ausgeblendet. Eine Handliste kann nicht ausfallen, dort gilt die Wartezeit nicht."""
    aktive = session.scalars(select(Loipe).where(Loipe.quelle_id == quelle.id, Loipe.active)).all()
    if len(gesehen) * 2 < len(aktive):
        return
    grenze = _aware(jetzt) - timedelta(hours=verschwunden_stunden(quelle, jetzt))
    for loipe in aktive:
        if loipe.source_key in gesehen:
            continue
        z = letzter_zustand(session, loipe)
        zuletzt = (z.zuletzt_bestaetigt_at if z else None) or loipe.created_at
        if zuletzt is not None and _aware(zuletzt) > grenze and quelle.adapter != HANDLISTE:
            continue
        loipe.active = False
        lauf.ausgeblendet.append(loipe.name)
    if lauf.ausgeblendet:
        log.info("Quelle %s: %d Loipen nicht mehr gemeldet, ausgeblendet: %s", quelle.key,
                 len(lauf.ausgeblendet), ", ".join(lauf.ausgeblendet))


def _monitoring(session: Session, quelle: Quelle, lauf: QuellenLauf, jetzt: datetime, dauer_s: float) -> None:
    """Letzter Lauf, Anzahl und Fehler pro Quelle (B2)."""
    quelle.last_run_at = jetzt
    quelle.last_count = lauf.gefunden
    quelle.last_dauer_s = round(dauer_s, 2)
    if lauf.fehler:
        quelle.last_status = "fehler"
        quelle.last_error = lauf.fehler
    elif lauf.gefunden == 0:
        quelle.last_status = "warnung"
        quelle.last_error = "Quelle lieferte 0 Loipen"
    else:
        quelle.last_status = "warnung" if lauf.warnungen else "ok"
        quelle.last_error = "; ".join(lauf.warnungen) or None
    lauf.status = quelle.last_status
    lauf.waechter = pruefe(session, quelle, lauf.gefunden, quelle.last_status, quelle.last_error,
                           quelle.last_dauer_s, jetzt)
