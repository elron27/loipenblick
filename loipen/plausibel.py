"""Plausibilitaetspruefung offener Meldungen (D19, E-23, 19.11.2026).

Am Saisonanfang meldet etwa tirol.at Loipen als geoeffnet, ohne Datum, obwohl im Tal kein Schnee liegt
(Ginzling, Holzgau, Vals am 19.11.2026), oder ein Schneebericht steht seit Oktober unveraendert auf offen
(Samnaun). Diese Pruefung vergleicht jede Offen-Meldung mit dem, was wir selbst wissen:

1. Schnee: Die Quelle belegt die Meldung nicht (kein eigener Stand aus den letzten 48 h, keine gespurten
   Kilometer, keine Schneehoehe), und die Station des Gebiets misst 0 cm ohne Neuschnee in 72 h.
   Sonderloipen (Snowfarming, Opening, Gletscher, Gruppen) liegen auf technischem oder hochalpinem Schnee
   und sind ausgenommen.
2. Stand: Die Meldung der Quelle ist aelter als 7 Tage.
3. Widerspruch: Ein oertlicher Bericht (Rang 1 oder 2) oder eine Ortsseite zur Querpruefung (querpruefung: true
   in sources.yaml, E-24) meldet dieselbe Loipe geschlossen.
4. Ortsseite: Eine Ortsseite zur Querpruefung meldet fuer dieselbe Loipe 0 cm Schnee, und die fuehrende Quelle
   belegt ihre Meldung nicht (wie bei Regel 1, Sonderloipen ausgenommen).

Nachschaerfung 19.12.2026 (Fehlalarm Sulztal Loipe Gries, Oetztal: tirol.at und Oetztal Tourismus meldeten
offen, Station Umhausen auf 1035 m mass 0 cm, die Loipe liegt auf bis zu 1659 m). Die Regeln 1 und 4 greifen nicht,
a) wenn eine zweite, unabhaengige Quelle dieselbe Loipe ebenfalls offen oder eingeschraenkt meldet,
b) wenn die Loipe mehr als HOEHE_TOLERANZ_M ueber der Station liegt (eine Talstation sagt nichts ueber Hochlagen),
c) wenn die Loipe laut Namen beschneit ist (technischer Schnee wie bei Snowfarming).

Unplausibel heisst seit 19.12.2026 (Stefan, ersetzt E-23 "geschlossen"): Die Seite zeigt die Loipe "fraglich"
(Status unbekannt, grau mit Fragezeichen), mit dem Wortlaut der Quelle und dem Grund. Sie zaehlt nicht als befahrbar,
Push und Abo melden die Oeffnung nicht. In der Datenbank bleibt der Rohwert stehen, die Pruefung laeuft nur beim Erzeugen der Seite.
"""

import math
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from loipen.models import Status, Zustand

BERLIN = ZoneInfo("Europe/Berlin")
BEFAHRBAR = (Status.OFFEN.value, Status.EINGESCHRAENKT.value)
FRISCH_STUNDEN = 48  # AK 1: so alt darf ein eigener Stand der Quelle sein, damit er die Meldung belegt
MESSUNG_MAX_TAGE = 3  # AK 1: aeltere Schneemessungen sagen nichts ueber heute
STAND_MAX_TAGE = 7  # AK 2
OERTLICH_BIS_RANG = 2  # AK 3: Rang 1 und 2 sind Berichte vor Ort (tourinfra, Verbaende)
HOEHE_TOLERANZ_M = 200  # AK 7: liegt die Loipe hoeher ueber der Station, sagt deren 0 cm nichts ueber die Loipe
BESCHNEIT = re.compile(r"beschneit|kunstschnee|technisch(?:er|em)? schnee", re.I)  # AK 7: wie Snowfarming


PFLEGT_AB_LOIPEN = 3  # AK 11: so viele weitere Loipen derselben Quelle im Gebiet muessen einen frischen Stand haben


def winterbeginn(jetzt: datetime) -> datetime:
    """1. November des laufenden Winters (Ortszeit)."""
    return datetime(jetzt.year if jetzt.month >= 7 else jetzt.year - 1, 11, 1, tzinfo=BERLIN)


AENDERT_AB_LOIPEN = 2  # AK 14: so viele Loipen der Quelle im Gebiet muessen seit dem 1. November umgestellt sein
SAISON_MONATE = (12, 1, 2, 3, 4)  # AK 14: davor ist "geschlossen" vom Fruehjahr plausibel, die Saison hat nicht begonnen


def geschlossen_vom_vorwinter(status: str, stand: datetime | None, jetzt: datetime, geaendert_im_winter: int) -> bool:
    """AK 14 (23.12.2026): Ein "geschlossen", das seit dem letzten Winter niemand angefasst hat, sagt nichts ueber heute.
    Abgleich Open Data Hub gegen Dolomiti NordicSki am 23.12.2026: Hat der Verein in diesem Winter hoechstens eine Loipe
    umgestellt, waren 10 von 20 solchen Meldungen falsch (Toblach, Innichen), bei Vereinen mit mindestens drei 3 von 19.
    geaendert_im_winter: Loipen derselben Quelle im Gebiet mit einem Stand ab dem 1. November."""
    return (status == Status.GESCHLOSSEN.value and stand is not None and jetzt.astimezone(BERLIN).month in SAISON_MONATE
            and stand < winterbeginn(jetzt.astimezone(BERLIN)) and geaendert_im_winter < AENDERT_AB_LOIPEN)


SCHNEE_GEGEN_ZU_CM = 10  # AK 15: ab dieser Schneehoehe gilt ein "geschlossen" ohne Datum nicht mehr


def geschlossen_trotz_schnee(status: str, stand: datetime | None, schnee: dict | None, nachbar: dict | None,
                             jetzt: datetime) -> str | None:
    """AK 15 (Stefan 31.12.2026): Meldet eine Quelle "geschlossen" ohne Datum (oberoesterreich.at: "Loipen in Betrieb: nein"),
    ist nicht erkennbar, ob das von heute oder vom letzten Winter ist. Ohne Schnee stimmt es sicher; misst die eigene Station
    (sonst die eines Nachbargebiets) mindestens SCHNEE_GEGEN_ZU_CM, sagt es nichts mehr. Gibt den Grund zurueck, sonst None."""
    if status != Status.GESCHLOSSEN.value or stand is not None:
        return None
    s = schnee if _aussage(schnee, jetzt) else nachbar if _aussage(nachbar, jetzt) else None
    if s is None or s["schneehoehe_cm"] < SCHNEE_GEGEN_ZU_CM:
        return None
    messtag = s["messtag"] if isinstance(s["messtag"], date) else date.fromisoformat(s["messtag"])
    station = s.get("station_name") or s.get("station_id") or "des Gebiets"
    return f"Station {station} misst am {messtag:%d.%m.} {round(s['schneehoehe_cm'])} cm Schnee"


def tageswert(z: Zustand, config: dict | None) -> str:
    """AK 15: Status eines gespeicherten Zustands fuer Verlauf, Statistik und Push. Ein "geschlossen" ohne Datum
    (geschlossen_ohne_stand) belegt keinen bestimmten Tag und zaehlt dort wie "unbekannt"."""
    if (config or {}).get("geschlossen_ohne_stand") and z.status == Status.GESCHLOSSEN.value and z.quelle_aktualisiert_at is None:
        return Status.UNBEKANNT.value
    return z.status


def _schnee_grund(schnee: dict, heute: date, tmax_heute: float | None, bis_cm: float = 0) -> str | None:
    """bis_cm: so viel Schnee darf hoechstens liegen. Ohne Angabe zaehlt nur 0 cm ohne Neuschnee."""
    messtag = schnee.get("messtag")
    if isinstance(messtag, str):
        messtag = date.fromisoformat(messtag)
    if messtag is None or (heute - messtag).days > MESSUNG_MAX_TAGE:
        return None
    if schnee.get("schneehoehe_cm") is None or schnee["schneehoehe_cm"] > bis_cm:
        return None
    neu = (schnee.get("neuschnee_72h_cm") or 0) > 0
    if neu and not bis_cm:
        return None
    station = schnee.get("station_name") or schnee.get("station_id") or "des Gebiets"
    if schnee["schneehoehe_cm"] > 0 or neu:
        return f"Station {station} misst am {messtag:%d.%m.} nur {round(schnee['schneehoehe_cm'])} cm Schnee, zu wenig zum Spuren"
    grund = f"Station {station} misst am {messtag:%d.%m.} 0 cm Schnee, kein Neuschnee in 72 Stunden"
    if tmax_heute is not None and tmax_heute > 0:
        grund += f", heute bis {round(tmax_heute):+d} °C"
    return grund


def gruende(z: Zustand | None, status: str, sonder: dict | None, schnee: dict | None, tmax_heute: float | None,
            widerspruch: list[str], jetzt: datetime, ortsseite_ohne_schnee: list[str] | None = None, *,
            bestaetigt: list[str] | None = None, loipe_hoehe_m: float | None = None,
            station_hoehe_m: float | None = None, name: str = "", betreiber_pflegt: bool = False) -> list[str]:
    """Warum eine Offen-Meldung unplausibel ist. Leer heisst: plausibel oder gar nicht offen.

    bestaetigt: andere Quellen, die dieselbe Loipe aktuell offen oder eingeschraenkt melden (AK 7).
    loipe_hoehe_m, station_hoehe_m: Hoehe der Loipe (hoechster Punkt, sonst Ort) und der Schneestation (AK 7).
    betreiber_pflegt: der Betreiber haelt seinen Bericht aktuell, der Stand nennt nur die letzte Aenderung (AK 11)."""
    if z is None or status not in BEFAHRBAR:
        return []
    ergebnis = []
    stand = z.quelle_aktualisiert_at
    if (stand is not None and jetzt - stand > timedelta(days=STAND_MAX_TAGE)
            and not (betreiber_pflegt and stand >= winterbeginn(jetzt))):
        ergebnis.append(f"Die Meldung der Quelle ist vom {stand.astimezone(BERLIN):%d.%m.%Y}, älter als {STAND_MAX_TAGE} Tage")
    # Kilometer und Schneehoehe aus einer alten Meldung belegen nichts ueber heute (AK 11 laesst nur das Alter durchgehen)
    zahlen_gelten = stand is None or jetzt - stand <= timedelta(days=STAND_MAX_TAGE)
    beleg = (
        (stand is not None and jetzt - stand <= timedelta(hours=FRISCH_STUNDEN))
        or zahlen_gelten and any((km or 0) > 0 for km in (z.gespurt_gesamt_km, z.gespurt_klassisch_km, z.gespurt_skating_km))
        or zahlen_gelten and (z.schneehoehe_cm or 0) > 0
    )
    # AK 7: eine zweite Quelle, die ebenfalls offen meldet, oder technischer Schnee belegen die Meldung auch
    beleg = beleg or bool(bestaetigt) or bool(BESCHNEIT.search(name or ""))
    hochlage = (loipe_hoehe_m is not None and station_hoehe_m is not None
                and loipe_hoehe_m - station_hoehe_m > HOEHE_TOLERANZ_M)
    if not beleg and not sonder and schnee and not hochlage:
        grund = _schnee_grund(schnee, jetzt.astimezone(BERLIN).date(), tmax_heute)
        if grund:
            ergebnis.append(grund)
    if not beleg and not sonder:
        for ort in ortsseite_ohne_schnee or []:
            ergebnis.append(f"Die Ortsseite ({ort}) meldet 0 cm Schnee an der Loipe")
    for name in widerspruch:
        ergebnis.append(f"Der Loipenbericht vor Ort ({name}) meldet sie geschlossen")
    return ergebnis


# Hinweis, den der Abruf speichert, wenn eine Quelle offen ohne Zeitangabe meldet (config.offen_beleg pflicht); Status bleibt offen
OFFEN_OHNE_BELEG = "Der Betreiber meldet offen, nennt aber keine Zeitangabe oder nur eine ältere (kein Stand der letzten 7 Tage, keine Schneehöhe)"
# Wortlaut bis 26.12.2026: Zeilen aus alten Abrufen tragen ihn noch (Status damals unbekannt)
OFFEN_OHNE_BELEG_ALT = "Die Quelle meldet offen, belegt es aber nicht (kein aktueller Stand, keine Schneehöhe)"
OFFEN_OHNE_BELEG_TEXTE = (OFFEN_OHNE_BELEG, OFFEN_OHNE_BELEG_ALT)


def ist_offen_ohne_beleg(hinweis: str | None) -> bool:
    """Trägt der Hinweis die Begründung "offen ohne Beleg" (auch neben einem Hinweis der Quelle)?"""
    return any(t in (hinweis or "") for t in OFFEN_OHNE_BELEG_TEXTE)
SPUREN_AB_CM = 5  # AK 9: bis zu dieser Schneehoehe gilt eine Loipe ohne Meldung als geschlossen (Stefan 23.12.2026)
WARM_AB_GRAD = 10  # AK 9: ab dieser Tageshoechsttemperatur gilt eine Loipe ohne Meldung als geschlossen (einstellbar)
WARM_SCHNEE_BIS_CM = 30  # AK 9: liegen an der Station mehr, uebersteht die Loipe einen warmen Tag


NACHBAR_MAX_KM = 25  # AK 12: so weit weg darf das Gebiet mit der Ersatzstation liegen
NACHBAR_TIEFER_M = 50  # AK 12: die Ersatzstation darf hoechstens so viel tiefer liegen als die Loipe


def nachbar_schnee(loipe_hoehe_m: float | None, lage: tuple[float, float] | None, messungen: list[dict],
                   jetzt: datetime) -> dict | None:
    """AK 12 (23.12.2026): Sagt die eigene Station nichts (keine Schneemessung, zu alt oder die Loipe liegt weit darueber),
    zaehlt die naechste Messung eines Nachbargebiets, aber nur von einer Station, die etwa so hoch wie die Loipe oder
    hoeher liegt: Liegt oben kein Schnee, liegt unten auch keiner. messungen: {lat, lon, station_hoehe_m, schnee}."""
    if loipe_hoehe_m is None or lage is None:
        return None
    heute = jetzt.astimezone(BERLIN).date()
    beste = None
    for m in messungen:
        if m["station_hoehe_m"] < loipe_hoehe_m - NACHBAR_TIEFER_M or (heute - m["schnee"]["messtag"]).days > MESSUNG_MAX_TAGE:
            continue
        km = math.hypot((m["lat"] - lage[0]) * 111.2, (m["lon"] - lage[1]) * 111.2 * math.cos(math.radians(lage[0])))
        if km <= NACHBAR_MAX_KM and (beste is None or km < beste[0]):
            beste = (km, m["schnee"])
    return beste[1] if beste else None


def ohne_meldung(schnee: dict | None, tmax_heute: float | None, jetzt: datetime, *, sonder: dict | None = None,
                 name: str = "", loipe_hoehe_m: float | None = None, station_hoehe_m: float | None = None,
                 nachbar: dict | None = None) -> list[str]:
    """D19 AK 9 (Stefan 19.12.2026): Meldet die Quelle keinen Zustand und spricht das Wetter klar dagegen (Station in
    passender Hoehe misst hoechstens SPUREN_AB_CM, oder heute werden es WARM_AB_GRAD Grad oder mehr), ist die Loipe
    geschlossen. Sonderloipen und beschneite Loipen sind ausgenommen."""
    if sonder or BESCHNEIT.search(name or ""):
        return []
    ergebnis = []
    hochlage = (loipe_hoehe_m is not None and station_hoehe_m is not None
                and loipe_hoehe_m - station_hoehe_m > HOEHE_TOLERANZ_M)
    if schnee and not hochlage:
        grund = _schnee_grund(schnee, jetzt.astimezone(BERLIN).date(), None, SPUREN_AB_CM)
        if grund:
            ergebnis.append(grund)
    eigene = _aussage(schnee, jetzt)  # misst schon die tiefere eigene Station Schnee, liegt oben auch welcher
    if not ergebnis and nachbar and (not eigene or (hochlage and schnee["schneehoehe_cm"] <= SPUREN_AB_CM)):
        grund = _schnee_grund(nachbar, jetzt.astimezone(BERLIN).date(), None, SPUREN_AB_CM)
        if grund:
            ergebnis.append(grund)
    viel_schnee = bool(schnee and not hochlage and (schnee.get("schneehoehe_cm") or 0) >= WARM_SCHNEE_BIS_CM)
    if tmax_heute is not None and tmax_heute >= WARM_AB_GRAD and not viel_schnee:
        ergebnis.append(f"Heute werden es bis {round(tmax_heute):+d} °C")
    return ergebnis


def _aussage(schnee: dict | None, jetzt: datetime) -> bool:
    """Hat die eigene Station in den letzten Tagen ueberhaupt eine Schneehoehe gemessen?"""
    if not schnee or schnee.get("schneehoehe_cm") is None or schnee.get("messtag") is None:
        return False
    messtag = schnee["messtag"]
    messtag = date.fromisoformat(messtag) if isinstance(messtag, str) else messtag
    return (jetzt.astimezone(BERLIN).date() - messtag).days <= MESSUNG_MAX_TAGE


def anwenden(d: dict, gruende_liste: list[str], vor_ort_geschlossen: bool = False) -> bool:
    """D19 AK 8 (19.12.2026): unplausibel = fraglich (unbekannt), nicht geschlossen; eine geringe Chance auf offen
    soll niemanden wegschicken. Nur wenn ein Bericht vor Ort die Loipe geschlossen meldet (Regel 3), zeigt die Seite
    geschlossen, denn dafuer gibt es einen Beleg. Der Wortlaut der Quelle bleibt als status_laut_quelle sichtbar."""
    if not gruende_liste:
        return False
    neu = Status.GESCHLOSSEN.value if vor_ort_geschlossen else Status.UNBEKANNT.value
    d["status_laut_quelle"] = d["status"]
    d["status"] = neu
    for feld in ("status_klassisch", "status_skating"):
        if d.get(feld) in BEFAHRBAR:
            d[feld] = neu
    d["unplausibel"] = gruende_liste
    return True
