"""Abrufzeiten pro Quelle (P8): in der Saison standardmaessig 7, 10, 13 und 17 Uhr,
ausserhalb hoechstens einmal am Tag. Alles kommt aus der Konfiguration."""

from datetime import date, datetime, timezone

STANDARD = {
    "saison": {"von": "11-01", "bis": "04-30"},
    "saison_uhrzeiten": [7, 10, 13, 17],
    "nebensaison_uhrzeiten": [8],
}


def _monat_tag(text: str) -> tuple[int, int]:
    m, t = text.split("-")
    return int(m), int(t)


def ist_saison(tag: date, zeitplan: dict | None = None) -> bool:
    saison = {**STANDARD, **(zeitplan or {})}["saison"]
    von, bis = _monat_tag(saison["von"]), _monat_tag(saison["bis"])
    heute = (tag.month, tag.day)
    if von <= bis:
        return von <= heute <= bis
    return heute >= von or heute <= bis  # Saison ueber den Jahreswechsel


def uhrzeiten(tag: date, zeitplan: dict | None = None) -> list[int]:
    plan = {**STANDARD, **(zeitplan or {})}
    if ist_saison(tag, plan):
        return sorted(plan["saison_uhrzeiten"])
    # ausserhalb der Saison hoechstens ein Abruf pro Tag
    return sorted(plan["nebensaison_uhrzeiten"])[:1]


def ist_faellig(jetzt: datetime, zeitplan: dict | None = None, letzter_abruf: datetime | None = None) -> bool:
    """Wird stuendlich zur vollen Stunde aufgerufen.

    Nachholen (17.12.2026): Dauert der stuendliche Lauf laenger als eine Stunde (Erzeugen und Upload brauchen
    zusammen oft ueber 60 Minuten), faellt der naechste Zeitplan-Aufruf aus. Faellt er auf eine Abrufzeit,
    blieb die Quelle bis zur naechsten Abrufzeit veraltet (Kloo-Ascher-Runde, 16.12.: 17-Uhr-Abruf ausgefallen).
    Mit letzter_abruf ist deshalb auch faellig, wer seit der letzten heutigen Abrufzeit nicht abgerufen wurde.
    """
    if jetzt.hour in uhrzeiten(jetzt.date(), zeitplan):
        return True
    if letzter_abruf is None:
        return False
    letzter = letzter_abruf
    if letzter.tzinfo is None:
        letzter = letzter.replace(tzinfo=timezone.utc)
    if jetzt.tzinfo is None:
        letzter = letzter.replace(tzinfo=None)
    elif letzter.tzinfo is not None:
        letzter = letzter.astimezone(jetzt.tzinfo)
    verpasst = [h for h in uhrzeiten(jetzt.date(), zeitplan) if h < jetzt.hour]
    if not verpasst:
        return False
    return letzter < jetzt.replace(hour=max(verpasst), minute=0, second=0, microsecond=0)
