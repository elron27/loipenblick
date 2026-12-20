"""D19 AK 10 (Stefan 20.12.2026): Weissanteil im Webcam-Bild als Indiz fuer fragliche Loipen.

Mittags laedt der Worker das aktuelle Bild der von Hand ausgesuchten Webcams (gebiete.yaml, Feld
``weissanteil`` = Bildausschnitt mit Talboden oder Loipe, relativ [x0, y0, x1, y1]) und zaehlt, wie viel
davon hell und farblos ist. Das Bild wird weder gespeichert noch gezeigt (E-40: Fakten ja, Bilder nein),
auf der Seite steht nur unser Satz mit Link zur Webcam. Der Zustand der Loipe aendert sich dadurch nicht.
"""
from __future__ import annotations

import io
import logging
import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

from PIL import Image, ImageStat
from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen.models import Gebiet, WebcamBefund

log = logging.getLogger(__name__)
BERLIN = ZoneInfo("Europe/Berlin")

STUNDEN = range(11, 15)  # mittags: Laeufe um 11, 12, 13 und 14 Uhr; der juengste Befund gilt
MAX_BILDALTER = timedelta(hours=3)  # stehengebliebene Kameras (z. B. Oed seit Mai) zaehlen nicht
DUNKEL_UNTER = 70  # mittlere Helligkeit des ganzen Bildes (0-255)
NEBEL_UNTER = 40  # Standardabweichung der Helligkeit des ganzen Bildes: Nebel oder Wolke vor der Linse
WEISS_AB_HELL, WEISS_BIS_FARBE = 150, 35  # ein Pixel gilt als Schnee: hell und fast ohne Farbe
SCHNEE_AB, KEIN_SCHNEE_UNTER = 0.35, 0.10  # Anteil der Schnee-Pixel im Ausschnitt

SCHNEE, WENIG, KEIN, UNKLAR = "schnee", "wenig_schnee", "kein_schnee", "nicht_erkennbar"
TEXT = {SCHNEE: "Schnee laut Webcam", WENIG: "wenig Schnee laut Webcam", KEIN: "kein Schnee laut Webcam"}


def bild_url(url: str) -> str | None:
    """Adresse des aktuellen Bildes fuer Webcams, die eines direkt liefern (robots.txt erlaubt /current/)."""
    m = re.match(r"https://www\.foto-webcam\.(eu|org)/webcam/([\w-]+)/?$", url)
    if m:
        return f"https://www.foto-webcam.{m[1]}/webcam/{m[2]}/current/720.jpg"
    m = re.match(r"https://terra-hd\.com/([\w-]+)/?$", url)
    if m:
        return f"https://terra-hd.com/{m[1]}/img/current/400.jpg"
    return None


def auswerten(daten: bytes, bereich: list[float]) -> tuple[str, float | None]:
    """Gibt (befund, weissanteil) zurueck. Dunkle oder neblige Bilder sind nicht erkennbar."""
    bild = Image.open(io.BytesIO(daten)).convert("RGB")
    grau = ImageStat.Stat(bild.convert("L"))
    if grau.mean[0] < DUNKEL_UNTER or grau.stddev[0] < NEBEL_UNTER:
        return UNKLAR, None
    b, h = bild.size
    x0, y0, x1, y1 = bereich
    teil = bild.crop((int(x0 * b), int(y0 * h), int(x1 * b), int(y1 * h))).resize((100, 50))
    pixel = list(teil.get_flattened_data() if hasattr(teil, "get_flattened_data") else teil.getdata())
    weiss = sum(1 for r, g, bl in pixel
                if 0.3 * r + 0.59 * g + 0.11 * bl >= WEISS_AB_HELL and max(r, g, bl) - min(r, g, bl) <= WEISS_BIS_FARBE)
    anteil = round(weiss / len(pixel), 2)
    return (SCHNEE if anteil >= SCHNEE_AB else KEIN if anteil < KEIN_SCHNEE_UNTER else WENIG), anteil


def _aufnahme(kopf: dict) -> datetime | None:
    try:
        return parsedate_to_datetime(kopf.get("last-modified") or "")
    except (TypeError, ValueError):
        return None


def aktualisiere(session: Session, fetcher, jetzt: datetime) -> int:
    """Wertet mittags alle Webcams mit Ausschnitt aus. Gibt die Zahl der neuen Befunde zurueck."""
    if jetzt.astimezone(BERLIN).hour not in STUNDEN:
        return 0
    neu = 0
    for g in session.scalars(select(Gebiet).where(Gebiet.webcams.is_not(None))):
        for w in g.webcams or []:
            adresse = bild_url(w.get("url") or "") if w.get("weissanteil") else None
            if not adresse:
                continue
            try:
                daten, kopf = fetcher.get_bild(adresse)
                aufnahme = _aufnahme(kopf)
                if aufnahme is None or jetzt - aufnahme > MAX_BILDALTER:
                    befund, anteil = UNKLAR, None  # Kamera steht oder sagt nicht, wann das Bild entstand
                else:
                    befund, anteil = auswerten(daten, w["weissanteil"])
            except Exception as e:  # eine Kamera darf den Lauf nie stoeren
                log.warning("Webcam %s: %s", w.get("url"), type(e).__name__)
                continue
            eintrag = session.get(WebcamBefund, w["url"]) or WebcamBefund(url=w["url"])
            eintrag.gebiet_slug, eintrag.name = g.slug, w.get("name") or "Webcam"
            eintrag.aufnahme_at, eintrag.geprueft_at = aufnahme, jetzt
            eintrag.befund, eintrag.weiss_anteil = befund, anteil
            session.add(eintrag)
            neu += 1
    session.flush()
    return neu


def befunde_heute(session: Session, jetzt: datetime) -> dict[str, dict]:
    """Je Gebiet der klarste Befund von heute (Schnee/kein Schnee vor 'wenig'), fuer die Seite."""
    heute = jetzt.astimezone(BERLIN).date()
    rang = {KEIN: 0, SCHNEE: 1, WENIG: 2}
    ergebnis: dict[str, dict] = {}
    for b in session.scalars(select(WebcamBefund).order_by(WebcamBefund.url)):
        if b.befund not in TEXT or not b.aufnahme_at or b.aufnahme_at.astimezone(BERLIN).date() != heute:
            continue
        alt = ergebnis.get(b.gebiet_slug)
        if alt is None or rang[b.befund] < rang[alt["befund"]]:
            ergebnis[b.gebiet_slug] = {"befund": b.befund, "text": TEXT[b.befund], "name": b.name, "url": b.url,
                                       "zeit": b.aufnahme_at.astimezone(BERLIN).strftime("%H:%M"),
                                       "weiss_anteil": b.weiss_anteil}
    return ergebnis
