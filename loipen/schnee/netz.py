"""Schneenetz: eine Messstation fuer Gebiete ohne eigene DWD- oder GeoSphere-Station (Schneenetz, 19.12.2026).

Graue "Keine Meldung"-Loipen entstehen, wenn das Gebiet keine Schneemessung hat. Deutschland bekommt seine Stationen
ueber config/gebiete.yaml (scripts/wetterstationen_zuordnen.py), Oesterreich hat sie schon. Fuer die Schweiz und
Suedtirol greift diese Datei auf die Stationen der Schneekarte zurueck (Tabellen schnee_stationen und
schnee_messwerte): die naechste aktive Station im Umkreis von MAX_KM und hoechstens MAX_HOEHE_M Hoehenunterschied,
die in den letzten MESSUNG_MAX_TAGE Tagen eine Schneehoehe gemeldet hat.

Nur Quellen mit offener Lizenz und Erlaubnis liegt_vor (SLF CC BY 4.0, Suedtirol CC0) kommen auf die Seite.
Bayern, Salzburg und Euregio-Tirol sind nur_test (einnahmen unklar oder nein) und werden hier nicht verwendet.
"""

from datetime import date, datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt

from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen.models import SchneeMesswert, SchneeStation

MAX_KM = 25
MAX_HOEHE_M = 250
MESSUNG_MAX_TAGE = 3
QUELLEN = ("slf-stationen", "suedtirol-stationen")
QUELLE_NAMEN = {"slf-stationen": "SLF IMIS (CC BY 4.0)", "suedtirol-stationen": "Wetterdienst Südtirol (CC0)"}


def abstand_km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    h = sin(radians(b_lat - a_lat) / 2) ** 2 + cos(radians(a_lat)) * cos(radians(b_lat)) * sin(radians(b_lon - a_lon) / 2) ** 2
    return 6371 * 2 * asin(sqrt(h))


def _tageswerte(session: Session, station_id: int, groesse: str, von: datetime) -> dict[date, float]:
    """Je Tag der zuletzt gemessene Wert (neueste Fassung gewinnt)."""
    zeilen = session.scalars(
        select(SchneeMesswert).where(SchneeMesswert.station_id == station_id, SchneeMesswert.groesse == groesse,
                                     SchneeMesswert.zeitpunkt >= von)
        .order_by(SchneeMesswert.zeitpunkt, SchneeMesswert.fassung)).all()
    return {z.zeitpunkt.date(): z.wert for z in zeilen}


def schnee_von_station(session: Session, lat: float, lon: float, hoehe_m: int | None,
                       jetzt: datetime | None = None) -> dict | None:
    """Wie wetter.schnee_uebersicht, aber von der naechsten passenden Station der Schneekarte; sonst None."""
    jetzt = jetzt or datetime.now(timezone.utc)
    stationen = session.scalars(select(SchneeStation).where(SchneeStation.aktiv, SchneeStation.quelle.in_(QUELLEN))).all()
    kandidaten = []
    for s in stationen:
        if "hs" not in (s.messgroessen or []):
            continue
        if hoehe_m is not None and abs(s.hoehe_m - hoehe_m) > MAX_HOEHE_M:
            continue
        km = abstand_km(lat, lon, s.lat, s.lon)
        if km <= MAX_KM:
            kandidaten.append((km, s))
    von = jetzt - timedelta(days=MESSUNG_MAX_TAGE + 1)
    for km, s in sorted(kandidaten, key=lambda k: k[0]):
        hs = _tageswerte(session, s.id, "hs", von)
        if not hs:
            continue
        tag = max(hs)
        if (jetzt.date() - tag).days > MESSUNG_MAX_TAGE:
            continue
        hn = _tageswerte(session, s.id, "hn24", von)

        def summe(tage: int) -> float | None:
            werte = [hn.get(tag - timedelta(days=i)) for i in range(tage)]
            return sum(werte) if all(w is not None for w in werte) else None

        return {
            "messtag": tag, "schneehoehe_cm": hs[tag],
            "neuschnee_24h_cm": summe(1), "neuschnee_48h_cm": summe(2), "neuschnee_72h_cm": summe(3),
            "station_id": s.kennung, "station_name": s.name, "station_hoehe_m": s.hoehe_m,
            "station_abstand_km": round(km, 1), "quelle": QUELLE_NAMEN.get(s.quelle, s.quelle),
        }
    return None
