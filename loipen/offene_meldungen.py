"""Ausgangskorb fuer Meldungen eines Laufs (B2).

Jede Quelle wird fuer sich festgeschrieben, versendet wird erst am Ende des Laufs. Dazwischen liegen
Wetter, Generator und Upload. Ein Ereignis entsteht nur, wenn sich ein Zustand aendert (D4); ginge es bei
einem Abbruch verloren, kaeme es nie wieder. Deshalb liegt es bis zur Uebernahme in der Datenbank.
"""

from dataclasses import asdict
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen.ereignisse import Ereignis
from loipen.models import OffeneMeldung, utcnow
from loipen.waechter import Meldung

HALTBAR_H = 12  # aeltere Nachrichten ("wurde frisch gespurt") stimmen womoeglich nicht mehr


def merke(session: Session, ereignisse: list[Ereignis], waechter: Meldung | None, jetzt: datetime | None = None) -> None:
    """Vor dem Commit der Quelle aufrufen."""
    jetzt = jetzt or utcnow()
    for e in ereignisse:
        session.add(OffeneMeldung(art="ereignis", daten=asdict(e), erkannt_at=jetzt))
    if waechter:
        daten = asdict(waechter) | {"seit": waechter.seit.isoformat() if waechter.seit else None}
        session.add(OffeneMeldung(art="waechter", daten=daten, erkannt_at=jetzt))


def uebernimm(session: Session, jetzt: datetime | None = None) -> tuple[list[Ereignis], list[Meldung]]:
    """Holt alles Offene ab und loescht es; gilt erst mit dem Commit des Aufrufers."""
    jetzt = jetzt or utcnow()
    ereignisse, waechter = [], []
    for o in session.scalars(select(OffeneMeldung).order_by(OffeneMeldung.id)).all():
        # Eine Quellen-Meldung veraltet nicht: "Entwarnung" kommt nur einmal
        if o.art == "waechter":
            seit = o.daten.get("seit")
            waechter.append(Meldung(**o.daten | {"seit": datetime.fromisoformat(seit) if seit else None}))
        elif jetzt - o.erkannt_at <= timedelta(hours=HALTBAR_H):
            ereignisse.append(Ereignis(**o.daten))
        session.delete(o)
    return ohne_ueberholte(ereignisse), waechter


def ohne_ueberholte(ereignisse: list[Ereignis]) -> list[Ereignis]:
    """Hat die Loipe seither wieder geoeffnet oder geschlossen, gilt nur noch der letzte Wechsel."""
    letzter = {e.loipe_id: i for i, e in enumerate(ereignisse) if e.art in ("oeffnet", "schliesst")}
    return [e for i, e in enumerate(ereignisse) if e.loipe_id is None or i >= letzter.get(e.loipe_id, 0)]
