"""Daten fuer die statische Seite: ein Index und je Region eine Datei mit Gebieten, Loipen,
Wetter und Strecken. Die Seite liest nur diese JSON-Dateien (B7), keine Datenbank."""

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from loipen.adapters.normalisierung import bereinige_text
from loipen.adapters.stammdaten import KEIN_ZUSTAND
from loipen.details import MERKMALE
from loipen.dubletten import Eintrag, finde_dubletten
from loipen.generator.relief import relief_m
from loipen.konfig import ausgeblendet, lade_yaml, nur_test_gebiete
from loipen import (ableitung, angaben, gleiche, lage_loipe_it, langlaufpass, loipenfelder, osm, osmauszug, osmstrecke, plausibel, toiletten,
                    waechter, webcam)
from loipen.models import BesucherAngabe, Gebiet, Loipe, Quelle, Region, Status, Wetter, WetterArt, Zustand
from loipen.sonderloipen import sonderloipe
from loipen.wetter import gebiet_position, schnee_uebersicht

BERLIN = ZoneInfo("Europe/Berlin")
VERALTET_STUNDEN = 48  # U6
HISTORIE_TAGE = 21  # U5: drei Wochen als Kalender (Stefan 23.12.)
UEBERREGIONAL_AB_RANG = 3  # P22 AK 3: ab diesem Rang ist eine Quelle ein ueberregionales Portal
LAND_REIHENFOLGE = {"DE": 0, "AT": 1, "IT": 2, "CH": 3, "LI": 4}


def _iso(dt: datetime | None) -> str | None:
    return dt.astimezone(BERLIN).isoformat(timespec="minutes") if dt else None


ABRUF_RASTER_H = 3


def _abruf_iso(dt: datetime | None) -> str | None:
    """B21: Abrufzeit auf volle 3 Stunden abgerundet. Sonst aendert sie sich bei jedem Lauf, damit jede
    Datei einen neuen Hash bekommt und stuendlich komplett hochgeladen wird. Die Seite zeigt "geprueft vor
    x Stunden", dadurch hoechstens 3 Stunden zu alt, nie zu frisch."""
    if not dt:
        return None
    lokal = dt.astimezone(BERLIN)
    return lokal.replace(hour=lokal.hour // ABRUF_RASTER_H * ABRUF_RASTER_H, minute=0, second=0,
                         microsecond=0).isoformat(timespec="minutes")


def _historie(zustaende: list[Zustand], heute: date, config: dict | None = None) -> list[dict]:
    """Status am Ende jedes der letzten HISTORIE_TAGE Tage; Tage vor dem ersten Abruf haben keinen Eintrag."""
    verlauf = []
    for i in range(HISTORIE_TAGE - 1, -1, -1):
        tag = heute - timedelta(days=i)
        ende = datetime(tag.year, tag.month, tag.day, 23, 59, 59, tzinfo=BERLIN)
        gueltig = [z for z in zustaende if z.abgerufen_at <= ende]
        verlauf.append({"tag": tag.isoformat(), "status": plausibel.tageswert(gueltig[-1], config) if gueltig else None})
    return verlauf


HINWEIS_BETREIBER = "Hinweis des Betreibers"
HINWEIS_OHNE_ZUSTAND = "Hinweis der Quelle, ohne aktuellen Zustand (Status deshalb unbekannt)"


def _loipe(loipe: Loipe, zustaende: list[Zustand], quelle: Quelle, jetzt: datetime, stale_days: int) -> dict:
    z = zustaende[-1] if zustaende else None
    alter_h = (jetzt - z.zuletzt_bestaetigt_at).total_seconds() / 3600 if z else None
    # Ein Zustand, den seit stale_days Tagen niemand bestaetigt hat, gilt als unbekannt
    zu_alt = alter_h is not None and alter_h > stale_days * 24
    fehler = quelle.last_status == "fehler"
    return {
        "id": loipe.id,
        "name": bereinige_text(loipe.name),
        "laenge_km": loipe.laenge_km,
        "schwierigkeit": loipe.schwierigkeit,
        "technik": loipe.technik,
        "nachtloipe": loipe.nachtloipe,
        "rundkurs": loipe.rundkurs,
        "lat": loipe.lat,
        "lon": loipe.lon,
        "status": Status.UNBEKANNT.value if (z is None or zu_alt) else z.status,
        "status_klassisch": z.status_klassisch if z and not zu_alt else None,
        "status_skating": z.status_skating if z and not zu_alt else None,
        "gespurt_km": z.gespurt_gesamt_km if z else None,
        "gespurt_klassisch_km": z.gespurt_klassisch_km if z else None,
        "gespurt_skating_km": z.gespurt_skating_km if z else None,
        "quelle_stand": _iso(z.quelle_aktualisiert_at) if z else None,
        # U30: die Quelle meldet keinen Praeparierzeitpunkt; die Seite zeigt dann den Abrufzeitpunkt
        "ohne_datum": bool(z and z.quelle_aktualisiert_at is None),
        # P16: die Quelle fuehrt nur Stammdaten (Berchtesgaden)
        "ohne_zustand": bool(z and z.rohtext == KEIN_ZUSTAND),
        "abgerufen": _abruf_iso(z.zuletzt_bestaetigt_at) if z else None,
        "veraltet": bool(z is None or fehler or (alter_h is not None and alter_h > VERALTET_STUNDEN)),
        "quelle_fehler": fehler,
        "quelle": {"name": quelle.name, "url": loipe.source_url},
        "historie": _historie(zustaende, jetzt.astimezone(BERLIN).date(), quelle.config),
        "strecke_hinweis": None if loipe.verlauf else (quelle.config or {}).get("strecke_hinweis"),
        "sonder": sonderloipe(loipe.name),  # Snowfarming, Opening, Gletscher, nur fuer Gruppen
        # U43 AK 4: ein Loipennetz, fuer das die Quelle nur "x von y Loipen offen" meldet (P28)
        "netz": _netz(z.rohtext) if z else None,
        # P41: Hinweis und Sperrgrund des Betreibers, Schneehoehe am Berg
        "hinweis": z.hinweis if z and not zu_alt else None,
        "sperrgrund": z.sperrgrund if z and not zu_alt else None,
        # Ein Hinweis ohne aktuellen Zustand ("geschlossen bis Saison 2026/27", Stand Maerz) widerspricht sonst dem
        # Status "Unbekannt": die Ueberschrift sagt, dass er nicht fuer heute gilt (Anzeige in App und statischer Seite)
        "hinweis_titel": HINWEIS_OHNE_ZUSTAND if z and not zu_alt and z.status == Status.UNBEKANNT.value
                         and (z.hinweis or z.sperrgrund) else HINWEIS_BETREIBER,
        "schneehoehe_berg_cm": z.schneehoehe_berg_cm if z and not zu_alt else None,
        # U49, D21: Stammdaten mit Herkunft
        "details": _details(loipe),
    }


ZUSTAND_FELDER = ("status", "status_klassisch", "status_skating", "gespurt_km", "gespurt_klassisch_km", "gespurt_skating_km",
                  "quelle_stand", "ohne_datum", "ohne_zustand", "abgerufen", "veraltet", "quelle_fehler", "historie",
                  "hinweis", "sperrgrund", "hinweis_titel")


def _details(loipe: Loipe) -> dict | None:
    """U49: Zusatzangaben einer Loipe, nur gesetzte Felder; je Feld Herkunft und Pruefdatum (D21 AK 1)."""
    d = {f: getattr(loipe, f) for f in ("hoehenmeter", "hoechster_punkt_m", "tiefster_punkt_m", "dauer_min",
                                         "kondition", "technik_note", "loipengebiet", "einstiege", "webcams")
         if getattr(loipe, f) not in (None, [], "")}
    merkmale = list(loipe.merkmale or [])
    for feld, merkmal in (("nachtloipe", "nachtloipe"), ("hund_erlaubt", "hundeloipe"), ("kunstschnee", "kunstschnee")):
        if getattr(loipe, feld) and merkmal not in merkmale:
            merkmale.append(merkmal)
    if merkmale:
        d["merkmale"] = [m for m in MERKMALE if m in merkmale]  # feste Reihenfolge
    if loipe.hund_erlaubt is False:
        d["hund_erlaubt"] = False
    if not d:
        return None
    if loipe.herkunft:
        d["herkunft"] = {k: v for k, v in loipe.herkunft.items() if k in d and not v.get("intern")}
    return d


def _netz(rohtext: str | None) -> dict | None:
    """{"offen": x, "alle": y} aus dem Rohtext eines Loipennetzes (NLW-Wintersportbericht), sonst None."""
    if not rohtext or not rohtext.startswith("{"):
        return None
    try:
        roh = json.loads(rohtext)
    except ValueError:
        return None
    if not isinstance(roh, dict) or not isinstance(roh.get("offen"), int) or not isinstance(roh.get("alle"), int):
        return None
    if roh["alle"] <= 0 or not 0 <= roh["offen"] <= roh["alle"]:
        return None
    return {"offen": roh["offen"], "alle": roh["alle"]}


def _start_aus_verlauf(d: dict, verlauf: dict, quelle_name: str) -> None:
    """Nennt keine Quelle einen Startpunkt, ist der erste Punkt des Streckenverlaufs der Start der Loipe (belegt,
    nicht geschaetzt). Lage und Herkunft stehen dann in lat/lon und lage_von."""
    if d["lat"] is None and verlauf and verlauf.get("coordinates"):
        lon, lat = verlauf["coordinates"][0][:2]
        d["lat"], d["lon"] = lat, lon
        d["lage_von"] = quelle_name


KERN_FELDER = ("laenge_km", "schwierigkeit", "technik", "rundkurs", "nachtloipe", "lat", "lon")
HAND_PARK_NAH_KM = 1.5  # P39 AK 1: recherchierter Parkplatz des Gebiets, der zur Loipe gehoert


def _stand_zeit(zs: list[Zustand] | None) -> float:
    """D18 AK 3: Zeitstempel des letzten Zustands (Stand laut Quelle, sonst Abruf); 0 ohne Zustand."""
    if not zs:
        return 0.0
    z = zs[-1]
    t = z.quelle_aktualisiert_at or z.zuletzt_bestaetigt_at
    return t.timestamp() if t else 0.0


def _eigene_lage(l: Loipe) -> tuple[float | None, float | None]:
    """Lage fuer den Dublettenvergleich: nur, was die Quelle der Loipe selbst nennt. Ein aus OpenStreetMap ergaenzter
    Start (D28, Stammdaten) liegt oft weit vom Start der anderen Quelle und liesse Dubletten ungleich erscheinen."""
    von = ((l.herkunft or {}).get("lat") or {}).get("herkunft")
    return (None, None) if von and von != "quelle" else (l.lat, l.lon)


GEBUEHR_NAH_KM = 1.0  # so weit darf ein zusaetzlicher Parkplatz mit bekannter Gebuehr von der Loipe weg sein


def _parken(d: dict, punkte: list | None, gebiet: Gebiet, osm_parkplaetze: list[dict],
            gebiet_osm: list[dict] | None = None) -> list[dict]:
    """Parkplaetze einer Loipe. Nennt keiner davon eine Gebuehr, kommt der naechste OSM-Parkplatz des Gebiets dazu, bei dem
    sie bekannt ist (hoechstens GEBUEHR_NAH_KM neben der Loipe; ohne bekannte Lage der Loipe irgendeiner des Gebiets), gekennzeichnet als
    "im Gebiet"."""
    liste = _parken_ohne_ersatz(d, punkte, gebiet, osm_parkplaetze, gebiet_osm)
    if not liste or any(p.get("gebuehr_eur_tag") is not None or p.get("gebuehr_text") for p in liste):
        return liste
    ziele = [(q[0], q[1]) for q in ([x for l in punkte for x in l] if punkte and isinstance(punkte[0][0], list) else punkte or [])]
    if d["lat"] is not None:
        ziele.append((d["lat"], d["lon"]))
    nah = [(min((osm.km((p["lat"], p["lon"]), q) for q in ziele), default=0.0), p) for p in gebiet_osm or [] if p.get("gebuehr_text")]
    nah = [x for x in nah if x[0] <= GEBUEHR_NAH_KM]
    return liste + ([_im_gebiet(min(nah, key=lambda x: (x[0], x[1]["lat"], x[1]["lon"]))[1])] if nah else [])


def _im_gebiet(p: dict) -> dict:
    return {"name": p.get("name") or "Parkplatz im Gebiet", "lat": p["lat"], "lon": p["lon"],
            "gebuehr_text": p.get("gebuehr_text"), "entfernung_m": None, "fuss_min": p.get("fuss_min"),
            "im_gebiet": True, "quelle": osm.QUELLE, "url": None}


def _parken_ohne_ersatz(d: dict, punkte: list | None, gebiet: Gebiet, osm_parkplaetze: list[dict],
                        gebiet_osm: list[dict] | None = None) -> list[dict]:
    """P39: Parkplaetze an dieser Loipe, der naechste zuerst. Von Hand recherchierte (config/gebiete.yaml) gehen vor;
    nur wenn keiner in der Naehe liegt, kommen oeffentliche Parkplaetze aus OpenStreetMap am Loipenstart dazu."""
    start = None
    if punkte:
        erster = punkte[0][0] if isinstance(punkte[0][0], list) else punkte[0]
        start = (erster[0], erster[1])
    if d["lat"] is not None:
        start = (d["lat"], d["lon"])
    hand = []
    for p in gebiet.parkplaetze:
        abstand = osm.km(start, (p.lat, p.lon)) if start else None
        if abstand is None or abstand <= HAND_PARK_NAH_KM:
            hand.append((abstand if abstand is not None else 0, {
                "name": p.name, "lat": p.lat, "lon": p.lon, "gebuehr_eur_tag": p.gebuehr_eur_tag,
                "gebuehr_text": None if p.gebuehr_text == "unbekannt" else p.gebuehr_text, "url": p.quelle_url, "geschaetzt": p.koordinate_geschaetzt,
                "entfernung_m": int(round(abstand * 1000, -1)) if abstand is not None else None, "quelle": "hand"}))
    if hand:
        return [p for _, p in sorted(hand, key=lambda x: (x[0], x[1]["name"] or ""))]  # Name: stabil auch nach Ruecksicherung
    bei = osm.parkplaetze_bei(start, osm_parkplaetze) if start else []
    if bei or not gebiet_osm:
        return bei
    # D28: ohne Parkplatz am Loipenstart die OSM-Parkplaetze des Gebiets (config/osm), die naechsten zur Strecke zuerst,
    # ehrlich als "im Gebiet" gekennzeichnet
    return [_im_gebiet(p) for p in sorted(gebiet_osm, key=lambda x: (_abstand_zur_loipe(x, start, punkte), x.get("fuss_min") is None,
                                                       x.get("fuss_min") or 0))][:osm.PARK_MAX]


def _abstand_zur_loipe(p: dict, start: tuple | None, punkte: list | None) -> float:
    """Grober Abstand (auf 0,5 km gerundet) eines Parkplatzes zur Loipe: zur Strecke, sonst zum Start; 0 ohne Lage."""
    linie = [q for l in punkte for q in l] if punkte and isinstance(punkte[0][0], list) else (punkte or [])
    ziele = linie[::5] or ([start] if start else [])
    return round(2 * min((osm.km((p["lat"], p["lon"]), (q[0], q[1])) for q in ziele), default=0)) / 2


WEBCAMS_JE_GEBIET = 4


def _webcams(gebiet: Gebiet, loipen: list[dict]) -> list[dict]:
    """D9: Webcams von Hand (gebiete.yaml) zuerst und alle, dann die der Loipen (tourinfra, P42), ohne Doppelte.

    Die Handliste ist ausgesucht (z. B. acht Kameras in Sachrang) und wird nicht gekuerzt; die automatisch
    gefundenen fuellen nur bis WEBCAMS_JE_GEBIET auf."""
    liste, urls = [], set()
    hand = gebiet.webcams or []
    auto = [w for l in loipen for w in ((l.get("details") or {}).get("webcams") or [])]
    for i, w in enumerate(hand + auto):
        if i >= len(hand) and len(liste) >= WEBCAMS_JE_GEBIET:
            break
        if w.get("url") and w["url"] not in urls:
            urls.add(w["url"])
            liste.append({"name": w.get("name") or "Webcam", "url": w["url"]})
    return liste


def _vorhersage(session: Session, gebiet: Gebiet, heute: date) -> list[dict]:
    zeilen = session.scalars(
        select(Wetter).where(
            Wetter.gebiet_id == gebiet.id, Wetter.art == WetterArt.VORHERSAGE.value, Wetter.datum >= heute
        ).order_by(Wetter.datum)
    ).all()
    return [
        {"datum": z.datum.isoformat(), "tmin": z.temp_min_c, "tmax": z.temp_max_c, "niederschlag_mm": z.niederschlag_mm,
         "sonne_h": z.sonne_h, "symbol": z.symbol}
        for z in zeilen
    ]


def _mitte(gebiete: list[dict]) -> list[float] | None:
    punkte = [(g["lat"], g["lon"]) for g in gebiete if g["lat"] is not None]
    if not punkte:
        return None
    return [round(sum(p[0] for p in punkte) / len(punkte), 3), round(sum(p[1] for p in punkte) / len(punkte), 3)]


def _standard_ort(name: str | None, orte: list[dict], regionen: dict[str, dict]) -> dict | None:
    """Koordinaten des Standard-Orts im Index: Die Seite laedt damit zuerst die Regionen in seiner Naehe, statt alle
    Regionsdateien abzuwarten (GUI-Durchgang 22.12.2026, Befund 28)."""
    kandidaten = [*orte, *(g for r in regionen.values() for g in r["gebiete"])]
    for ort in kandidaten:
        if name and ort["name"] == name and ort.get("lat") is not None:
            return {"name": name, "lat": ort["lat"], "lon": ort["lon"]}
    return None


def _nur_ohne_status(gebiete: list[dict]) -> bool:
    loipen = [l for g in gebiete for l in g["loipen"]]
    return bool(loipen) and all(l["ohne_status"] for l in loipen)


def _befahrbar(regionen: dict[str, dict]) -> int:
    """Befahrbare Loipen wie auf der Startseite: offen oder eingeschraenkt, ohne Sonderloipen (app.js befahrbar)."""
    return sum(1 for r in regionen.values() for g in r["gebiete"] for l in g["loipen"]
               if l["status"] in ("offen", "eingeschraenkt") and not l.get("sonder"))


def _sonder_offen(regionen: dict[str, dict]) -> int:
    """Offene Sonderloipen, die die Startseite getrennt nennt (U44 AK 2)."""
    return sum(1 for r in regionen.values() for g in r["gebiete"] for l in g["loipen"]
               if l["status"] in ("offen", "eingeschraenkt") and l.get("sonder"))


def sichtbar(quelle: Quelle, oeffentlich: bool) -> bool:
    """Eine Quelle ohne Zustimmung (erlaubnis nur_test) erscheint nur in der Testversion (docs/kontaktliste.md).
    Eine abgelehnte Quelle (B30) erscheint nie, auch wenn noch alte Daten in der Datenbank liegen."""
    erlaubnis = (quelle.config or {}).get("erlaubnis")
    return (quelle.enabled and erlaubnis != "abgelehnt"
            and not (oeffentlich and erlaubnis == "nur_test"))


def _zustaende(session: Session, heute: date) -> dict[int, list[Zustand]]:
    """Je Loipe die Zustaende der letzten HISTORIE_TAGE und den letzten davor (gilt am Anfang des Zeitraums).
    Die ganze Historie bleibt in der Datenbank, die Seite braucht sie nicht."""
    ab = heute - timedelta(days=HISTORIE_TAGE - 1)
    beginn = datetime(ab.year, ab.month, ab.day, tzinfo=BERLIN)
    letzter_davor = (select(Zustand.id).where(Zustand.abgerufen_at < beginn).distinct(Zustand.loipe_id)
                     .order_by(Zustand.loipe_id, Zustand.abgerufen_at.desc(), Zustand.id.desc()))
    zustaende: dict[int, list[Zustand]] = {}
    for z in session.scalars(select(Zustand).where(or_(Zustand.abgerufen_at >= beginn, Zustand.id.in_(letzter_davor)))
                             .order_by(Zustand.abgerufen_at, Zustand.id)):
        zustaende.setdefault(z.loipe_id, []).append(z)
    return zustaende


def _alarm(session: Session, q: Quelle) -> dict:
    """Bestaetigter Alarm des Quellen-Waechters (B26) mit dem ueblichen Wert, fuer die Ausfall-Wache (B37)."""
    if not q.waechter_alarm:
        return {}
    return {"alarm": q.waechter_alarm, "alarm_seit": _iso(q.waechter_seit), "ueblich": waechter.grundwert(session, q)}


def _stoerung(quelle: Quelle) -> str | None:
    """Kurzer Grund fuer daten.json. Meldungstexte mit Adressen und Interna bleiben im Log und im Abrufprotokoll."""
    if not quelle.last_error:
        return None
    if treffer := re.search(r"\bHTTP (\d{3})\b", quelle.last_error):
        return f"HTTP {treffer[1]}"
    if "RobotsVerbot" in quelle.last_error:
        return "robots.txt verbietet den Abruf"
    if quelle.last_status == "fehler":
        return "Abruf fehlgeschlagen"
    return "0 Loipen" if not quelle.last_count else "Warnung"


def nur_weblinks(daten):
    """Adressen aus Quellen erscheinen nur mit http oder https, sonst fehlt der Link. Aendert daten an Ort und Stelle."""
    if isinstance(daten, dict):
        for k, v in daten.items():
            if isinstance(v, str) and (k == "url" or k.endswith("_url")):
                if not re.match(r"https?://", v, re.I):
                    daten[k] = None
            else:
                nur_weblinks(v)
    elif isinstance(daten, list):
        for v in daten:
            nur_weblinks(v)
    return daten


def baue(session: Session, jetzt: datetime, config_dir: Path, stale_days: int = 7, oeffentlich: bool = False) -> dict:
    """Gibt {"index": ..., "regionen": {slug: {...}}, "strecken": {slug: {...}}, "verdeckt": {id: fuehrend}} zurueck.
    "verdeckt" (Dubletten) braucht die Saisonstatistik fuer den Quellenvergleich (U39)."""
    heute = jetzt.astimezone(BERLIN).date()
    zustaende = _zustaende(session, heute)

    # D15: Dubletten ueber Quellen hinweg einmal zeigen, bei der fuehrenden Quelle
    # B16 AK 2: eine abgeschaltete Quelle verschwindet von der Seite
    # B30 AK 3: ausgeblendete Gebiete und Loipen fehlen in beiden Versionen, gleich von welcher Quelle
    # B30 AK 5: Gebiete und Loipen unter nur_test fehlen nur auf der oeffentlichen Seite
    gebiete_yaml = lade_yaml(config_dir / "gebiete.yaml") if (config_dir / "gebiete.yaml").exists() else {}
    gebiete_aus, loipen_aus = ausgeblendet(gebiete_yaml, oeffentlich=oeffentlich)
    # B29 AK 4: aus gebiete.yaml gestrichene Gebiete bleiben in der Datenbank, ohne aktive Loipe zeigt sie niemand mehr
    if gebiete_yaml:
        bekannt = {g["slug"] for g in gebiete_yaml.get("gebiete", [])}
        belegt = set(session.scalars(select(Loipe.gebiet_id).where(Loipe.active)))
        gebiete_aus = set(gebiete_aus) | {g.slug for g in session.scalars(select(Gebiet)) if g.slug not in bekannt and g.id not in belegt}
    test_gebiete, test_loipen = ({}, {}) if oeffentlich else nur_test_gebiete(gebiete_yaml)

    def gezeigt(l: Loipe) -> bool:
        return (sichtbar(l.quelle, oeffentlich) and l.gebiet.slug not in gebiete_aus
                and (l.gebiet.slug, l.name) not in loipen_aus)
    aktive = [l for l in session.scalars(select(Loipe).join(Quelle).where(Loipe.active, Quelle.enabled))
              if gezeigt(l)]
    def hauptseite(l: Loipe) -> bool:
        """Hauptseite der Region (sources.yaml hauptseite): ihre Angabe gilt immer, sie uebersteuert jede andere Quelle."""
        return l.gebiet.slug in ((l.quelle.config or {}).get("hauptseite") or [])
    zuordnung = gleiche.Zuordnung(gleiche.lade(config_dir), aktive)  # P91: von Hand zugeordnete Loipen
    verdeckt = finde_dubletten([
        Eintrag(l.id, l.name, l.quelle.key, 0 if hauptseite(l) else int((l.quelle.config or {}).get("rang", 10)),
                l.gebiet.slug, l.gebiet.name, *_eigene_lage(l), l.gebiet.region.slug if l.gebiet.region else "",
                l.laenge_km, str(getattr(l.technik, "value", l.technik) or ""), _stand_zeit(zustaende.get(l.id)))
        for l in aktive], zuordnung.paare)
    auch_bei: dict[int, list[dict]] = {}
    widerspruch: dict[int, list[str]] = {}  # D19 AK 3: oertliche Berichte, die die Loipe geschlossen melden
    ohne_schnee: dict[int, list[str]] = {}  # E-24: Ortsseiten, die an der Loipe 0 cm Schnee melden
    bestaetigt: dict[int, list[str]] = {}  # D19 AK 7: andere Quellen, die dieselbe Loipe aktuell offen melden
    ersatz: dict[int, Loipe] = {}  # D19 AK 13: verdeckte Dublette mit Zustand, falls die fuehrende Quelle keinen meldet
    webcam_heute = webcam.befunde_heute(session, jetzt)  # D19 AK 10: Indiz fuer fragliche Loipen
    stationshoehe = {g.get("slug"): (g.get("wetterstation") or {}).get("hoehe_m")
                     for g in (gebiete_yaml or {}).get("gebiete") or []}  # D19 AK 7
    lage: dict[int, tuple[float, float]] = {}
    laenge: dict[int, tuple[float, str]] = {}
    strecke: dict[int, tuple[dict, str]] = {}  # P40: Streckenverlauf einer verdeckten Quelle
    grund: dict[int, dict[str, tuple]] = {}  # D28: Grundangaben verdeckter Dubletten, die der fuehrenden Quelle fehlen
    nach_id = {l.id: l for l in aktive}

    # D19 AK 11: Haelt eine Quelle ihren Bericht im Gebiet aktuell (mehrere Loipen mit frischem Stand), ist ein aelterer Stand
    # nur das Datum der letzten Aenderung (Davos "Koenigsetappe", Goms "Rottenloipe", 23.12.2026)
    frische: dict[tuple[int, int], int] = {}
    geaendert: dict[tuple[int, int], int] = {}
    for l in aktive:
        zl = zustaende.get(l.id)
        stand = zl[-1].quelle_aktualisiert_at if zl else None
        if stand is not None and jetzt - stand <= timedelta(hours=plausibel.FRISCH_STUNDEN):
            frische[(l.quelle_id, l.gebiet_id)] = frische.get((l.quelle_id, l.gebiet_id), 0) + 1
        # AK 14: Loipen, die der Betreiber in diesem Winter schon umgestellt hat
        if stand is not None and stand >= plausibel.winterbeginn(jetzt.astimezone(BERLIN)):
            geaendert[(l.quelle_id, l.gebiet_id)] = geaendert.get((l.quelle_id, l.gebiet_id), 0) + 1

    def vom_vorwinter(l: Loipe, status: str | None) -> bool:
        """D19 AK 14: "geschlossen" vom letzten Winter ohne gepflegten Bericht ist keine Meldung ueber heute."""
        zl = zustaende.get(l.id)
        return bool(zl) and not hauptseite(l) and plausibel.geschlossen_vom_vorwinter(
            status, zl[-1].quelle_aktualisiert_at, jetzt, geaendert.get((l.quelle_id, l.gebiet_id), 0))

    # D19 AK 12: alle Schneemessungen mit bekannter Stationshoehe, Ersatz fuer Gebiete ohne eigene Aussage
    schnee_je_gebiet: dict[int, dict] = {}
    messungen: list[dict] = []
    for g in session.scalars(select(Gebiet).order_by(Gebiet.id)):
        s = schnee_je_gebiet[g.id] = schnee_uebersicht(session, g)
        pos, hoehe = gebiet_position(g), s.get("station_hoehe_m") or stationshoehe.get(g.slug)
        if pos is not None and hoehe is not None and s["messtag"] and s["schneehoehe_cm"] is not None:
            messungen.append({"lat": pos[0], "lon": pos[1], "station_hoehe_m": hoehe, "schnee": s})

    def trotz_schnee(l: Loipe, status: str | None) -> str | None:
        """D19 AK 15: "geschlossen" ohne Datum, obwohl genug Schnee liegt (nur Quellen mit geschlossen_ohne_stand). Grund oder None."""
        zl = zustaende.get(l.id)
        if not zl or hauptseite(l) or not (l.quelle.config or {}).get("geschlossen_ohne_stand"):
            return None
        lage_l = (l.lat, l.lon) if l.lat is not None else gebiet_position(l.gebiet)
        return plausibel.geschlossen_trotz_schnee(
            status, zl[-1].quelle_aktualisiert_at, schnee_je_gebiet[l.gebiet_id],
            plausibel.nachbar_schnee(l.hoechster_punkt_m or l.gebiet.hoehe_m, lage_l, messungen, jetzt), jetzt)

    def keine_meldung(l: Loipe, status: str | None) -> bool:
        """AK 14 und AK 15: ein "geschlossen", das nichts ueber heute sagt."""
        return vom_vorwinter(l, status) or trotz_schnee(l, status) is not None

    for versteckt, fuehrend in sorted(verdeckt.items()):
        v = nach_id[versteckt]
        if v.quelle_id == nach_id[fuehrend].quelle_id:
            continue  # Doppeleintrag derselben Quelle: nur verdecken, nicht als "auch bei" nennen
        # D18: der Status der verdeckten Quelle, damit die Seite eine Abweichung zeigen kann
        zv = zustaende.get(versteckt) or []
        eintrag = {"quelle": v.quelle.name, "name": v.name, "url": v.source_url,
                   "status": zv[-1].status if zv else None}
        if keine_meldung(v, eintrag["status"]):
            eintrag["status"] = Status.UNBEKANNT.value  # AK 14, AK 15: keine Meldung, also auch keine Abweichung
        # D18: fuehrt eine Quelle ohne Koordinaten (Seefeld), kommt die Lage von der verdeckten Loipe
        if v.lat is not None and fuehrend not in lage:
            lage[fuehrend] = (v.lat, v.lon)
        # ebenso die Laenge, wenn die fuehrende Quelle keine nennt (13.11.2026)
        if v.laenge_km is not None and fuehrend not in laenge:
            laenge[fuehrend] = (v.laenge_km, v.quelle.name)
        # D28: ebenso Schwierigkeit, Technik, Rundkurs und Beleuchtung der verdeckten Dublette
        for feld in ("schwierigkeit", "technik", "rundkurs", "nachtloipe"):
            wert = getattr(v, feld)
            if wert not in (None, "", "unbekannt"):
                grund.setdefault(fuehrend, {}).setdefault(feld, (wert, v.quelle.name))
        # P40 AK 1: ebenso der Streckenverlauf
        if v.verlauf and fuehrend not in strecke:
            strecke[fuehrend] = (v.verlauf, v.quelle.name)
        vcfg = v.quelle.config or {}
        quer = bool(vcfg.get("querpruefung"))  # E-24: Ortsseite, die nur zum Gegenpruefen dient
        if (eintrag["status"] == Status.GESCHLOSSEN.value
                and (quer or int(vcfg.get("rang", 10)) <= plausibel.OERTLICH_BIS_RANG)
                and v.quelle.name not in widerspruch.get(fuehrend, [])):
            widerspruch.setdefault(fuehrend, []).append(v.quelle.name)
        if (quer and zv and zv[-1].schneehoehe_cm == 0
                and v.quelle.name not in ohne_schnee.get(fuehrend, [])):
            ohne_schnee.setdefault(fuehrend, []).append(v.quelle.name)
        abgerufen = bool(zv) and jetzt - zv[-1].zuletzt_bestaetigt_at <= timedelta(hours=plausibel.FRISCH_STUNDEN)
        stand_v = zv[-1].quelle_aktualisiert_at if zv else None
        aktuell = abgerufen and (stand_v is None or jetzt - stand_v <= timedelta(days=plausibel.STAND_MAX_TAGE))
        # AK 13: ein "geschlossen" aus diesem Winter gilt, bis die Quelle es aendert; nur "offen" veraltet nach 7 Tagen
        gilt = aktuell or (abgerufen and zv[-1].status == Status.GESCHLOSSEN.value
                           and stand_v >= plausibel.winterbeginn(jetzt.astimezone(BERLIN)))
        # D19 AK 13: der Zustand der verdeckten Quelle mit dem kleinsten Rang springt ein
        if gilt and eintrag["status"] != Status.UNBEKANNT.value and (
                fuehrend not in ersatz
                or int(vcfg.get("rang", 10)) < int((ersatz[fuehrend].quelle.config or {}).get("rang", 10))):
            ersatz[fuehrend] = v
        # D19 AK 7: eine zweite Quelle bestaetigt die Offen-Meldung, wenn sie die Loipe noch fuehrt (frisch abgerufen)
        # und ihre eigene Meldung nicht veraltet ist
        # Eine Quelle, die selbst 0 cm an der Loipe meldet, bestaetigt nicht (Code-Review PR 254)
        if (aktuell and zv[-1].status in plausibel.BEFAHRBAR and zv[-1].schneehoehe_cm != 0
                and v.quelle.name not in bestaetigt.get(fuehrend, [])):
            bestaetigt.setdefault(fuehrend, []).append(v.quelle.name)
        liste = auch_bei.setdefault(fuehrend, [])
        # tirol.at-Doppeleintraege einer Loipe nur einmal nennen; ein "offen" zaehlt fuer die Abweichung
        gleich = next((a for a in liste if a["quelle"] == eintrag["quelle"] and a["name"] == eintrag["name"]), None)
        if gleich is None:
            liste.append(eintrag)
        elif eintrag["status"] in (Status.OFFEN.value, Status.EINGESCHRAENKT.value):
            gleich["status"] = eintrag["status"]

    # P22 AK 3: Fuehrt in einem Gebiet ein oertlicher Loipenbericht (kleinerer Rang), gilt er dort als
    # massgeblich. Loipen, die nur eine nachrangige Quelle (tirol.at) nennt, bekommen einen Hinweis; meldet
    # diese sie als offen, zeigt die Seite "unbekannt", weil der Bericht des Verbands sie nicht fuehrt.
    def rang(l: Loipe) -> int:
        return int((l.quelle.config or {}).get("rang", 10))
    bericht: dict[int, Quelle] = {}
    for l in aktive:
        if l.id in verdeckt:
            continue
        b = bericht.get(l.gebiet_id)
        if b is None or rang(l) < int((b.config or {}).get("rang", 10)):
            bericht[l.gebiet_id] = l.quelle

    def seit_diesem_winter_offen(l: Loipe) -> bool:
        """P22 AK 3: der Betreiber hat die Loipe in diesem Winter selbst auf offen gestellt (Open Data Hub: Stand = Umstellung)."""
        zl = zustaende.get(l.id)
        stand = zl[-1].quelle_aktualisiert_at if zl else None
        return (bool((l.quelle.config or {}).get("stand_ist_aenderung")) and stand is not None
                and stand >= plausibel.winterbeginn(jetzt.astimezone(BERLIN)))

    def aus_teilen(l: Loipe) -> tuple[Loipe, dict] | None:
        """P91 AK 3: Zustand der ganzen Loipe aus den Teilstuecken; Stand und Abruf vom aeltesten Teil."""
        teile = [(t, _loipe(t, zustaende.get(t.id, []), t.quelle, jetzt, stale_days)) for t in zuordnung.teile.get(l.id, [])]
        # D19 AK 14: "geschlossen" vom letzten Winter ist auch fuer ein Teilstueck keine Meldung
        status = gleiche.zustand_aus_teilen([Status.UNBEKANNT.value if keine_meldung(t, d["status"]) else d["status"] for t, d in teile])
        if status == Status.UNBEKANNT.value:
            return None
        befahrbar = [(t, d) for t, d in teile if d["status"] in plausibel.BEFAHRBAR]
        melder, basis = min(befahrbar or teile, key=lambda x: (x[1]["quelle_stand"] or "", x[1]["abgerufen"] or ""))
        historie = [{"tag": tage[0]["tag"], "status": None if None in (je_teil := [t["status"] for t in tage])
                     else gleiche.zustand_aus_teilen(je_teil)} for tage in zip(*(d["historie"] for _, d in teile), strict=True)]
        laengen = [d["gespurt_km"] or t.laenge_km for t, d in befahrbar]
        return melder, {**{feld: basis[feld] for feld in ZUSTAND_FELDER}, "status": status, "status_klassisch": None, "status_skating": None,
                        "gespurt_km": round(sum(laengen), 1) if laengen and all(laengen) else None,
                        "gespurt_klassisch_km": None, "gespurt_skating_km": None, "hinweis": None, "sperrgrund": None,
                        "hinweis_titel": HINWEIS_BETREIBER, "historie": historie}

    def liefert_zustand(l: Loipe) -> bool:
        """Hat die Quelle fuer diese Loipe je einen Zustand gemeldet, oder fuehrt sie nur Lage und Laenge (KEIN_ZUSTAND)?"""
        return any(z.rohtext != KEIN_ZUSTAND for z in zustaende.get(l.id) or [])

    fuehrt: dict[int, list[Loipe]] = {}
    for versteckt, fuehrend in verdeckt.items():
        fuehrt.setdefault(fuehrend, []).append(nach_id[versteckt])

    def ohne_status(l: Loipe, d: dict) -> bool:
        """P103 AK 1: Weder die eigene noch eine zusammengefuehrte Quelle (Dublette, Teilstueck) kann einen Zustand liefern."""
        return d["ohne_zustand"] and not any(
            liefert_zustand(x) for x in [l, *fuehrt.get(l.id, []), *zuordnung.teile.get(l.id, [])])

    def betreiber_pflegt(l: Loipe) -> bool:
        return (bool((l.quelle.config or {}).get("stand_ist_aenderung"))
                or frische.get((l.quelle_id, l.gebiet_id), 0) >= plausibel.PFLEGT_AB_LOIPEN)

    regionen: dict[str, dict] = {}
    strecken: dict[str, dict] = {}
    abdeckung: list[dict] = []
    kennzahl = {s.value: 0 for s in Status}
    veraltet = 0
    gesamt = 0
    unplausibel: list[int] = []
    unplausibel_ids: set[int] = set()  # dazu die einspringende Quelle (AK 13): auch ihr Ereignis wird nicht gemeldet
    ohne_status_n = 0  # P103: eigene Sammelseite, zaehlt nirgends mit
    ohne_meldung: list[int] = []  # D19 AK 9: geschlossen, weil keine Meldung und Wetter dagegen
    osm_daten = osm.lade(session)
    osm_auszug = osmauszug.lade(config_dir)
    wc_liste = toiletten.lade(config_dir)  # Toiletten an Parkplaetzen (OSM)
    paesse = langlaufpass.lade(config_dir)  # D29: Langlaufpaesse je Gebiet
    handfelder = loipenfelder.lade(config_dir)  # Pflichtfelder von Hand (config/loipenfelder/)
    vom_besucher: dict[str, list[BesucherAngabe]] = {}  # M14: bestaetigte Angaben je Gebiet, aelteste zuerst
    for a in session.scalars(select(BesucherAngabe).order_by(BesucherAngabe.bestaetigt_at, BesucherAngabe.id)):
        vom_besucher.setdefault(a.gebiet, []).append(a)
    osm_strecken = osmstrecke.lade(config_dir)  # GPX-Plan C: OSM-Strecken ohne Namen, nach Lage und Laenge
    loipe_it_lage = {} if oeffentlich else lage_loipe_it.lade(config_dir)  # D28 AK 12: nur Testseite
    # D16: nach Land (Deutschland zuerst), Bundesland und Region geordnet
    for region in sorted(session.scalars(select(Region)),
                         key=lambda r: (LAND_REIHENFOLGE.get(r.land, 9), r.bundesland or "", r.name)):
        if region.gebiete and all(g.slug in gebiete_aus for g in region.gebiete):
            continue  # B30 AK 3: Region ganz ausgeblendet
        gebiete = []
        verlaeufe: dict[str, list] = {}
        osm_region = osm_daten.get(region.slug) or {}
        if not osm_region.get("parkplaetze"):
            # D22: ohne Overpass-Stand die Parkplaetze aus dem OSM-Auszug (config/osm/)
            osm_region = {**osm_region, "parkplaetze": [p for g in region.gebiete
                                                        for p in (osm_auszug.get(g.slug) or {}).get("parkplaetze") or []]}
        for g in sorted(region.gebiete, key=lambda x: x.name):
            if g.slug in gebiete_aus:
                continue
            pos = gebiet_position(g)
            schnee = schnee_je_gebiet[g.id]
            vorhersage = _vorhersage(session, g, heute)
            tmax_heute = next((v["tmax"] for v in vorhersage if v["datum"] == heute.isoformat()), None)
            loipen = []
            for l in sorted(g.loipen, key=lambda x: x.name):
                if not l.active or not gezeigt(l) or l.id in verdeckt:
                    continue
                d = _loipe(l, zustaende.get(l.id, []), l.quelle, jetzt, stale_days)
                d["auch_bei"] = auch_bei.get(l.id, [])
                d["ohne_status"] = ohne_status(l, d)
                # D19 AK 14: "geschlossen" vom letzten Winter gilt wie "keine Meldung" (danach AK 13 und AK 9)
                # AK 15: ebenso ein "geschlossen" ohne Datum, wenn inzwischen Schnee liegt
                schnee_dagegen, vorwinter = trotz_schnee(l, d["status"]), vom_vorwinter(l, d["status"])
                if schnee_dagegen or vorwinter:
                    d["status"] = Status.UNBEKANNT.value
                    for feld in ("status_klassisch", "status_skating"):
                        if d.get(feld) == Status.GESCHLOSSEN.value:
                            d[feld] = None
                if schnee_dagegen:
                    d["hinweis_titel"] = "Geschlossen gemeldet ohne Datum"
                    d["hinweis"] = ". ".join(x for x in (d["hinweis"], schnee_dagegen + ", die Meldung kann veraltet sein") if x)
                elif vorwinter:
                    seit = f"{zustaende[l.id][-1].quelle_aktualisiert_at.astimezone(BERLIN):%d.%m.%Y}"
                    if d["hinweis"] or d["sperrgrund"]:
                        d["hinweis_titel"] = HINWEIS_OHNE_ZUSTAND
                        d["hinweis"] = ". ".join(x for x in (d["hinweis"], f"Geschlossen gemeldet seit dem {seit}") if x)
                    else:
                        d["hinweis_titel"] = f"Geschlossen gemeldet seit dem {seit}"
                        d["hinweis"] = "Die Quelle hat diese Meldung im laufenden Winter noch nicht erneuert"
                # D19 AK 13: ohne Zustand der fuehrenden Quelle gilt der Zustand der zweiten Quelle, mit deren Stand und Namen
                melder = l
                d["zustand_von"] = None
                if d["status"] == Status.UNBEKANNT.value and l.id in ersatz:
                    melder = ersatz[l.id]
                    e = _loipe(melder, zustaende[melder.id], melder.quelle, jetzt, stale_days)
                    d.update({feld: e[feld] for feld in ZUSTAND_FELDER})
                    d["zustand_von"] = melder.quelle.name
                elif d["status"] == Status.UNBEKANNT.value and (teile := aus_teilen(l)):
                    melder, felder = teile
                    d.update(felder)
                    d["zustand_von"] = melder.quelle.name
                    d["auch_bei"] = [*d["auch_bei"], {"quelle": melder.quelle.name, "name": f"{len(zuordnung.teile[l.id])} Teilstücke",
                                                      "url": melder.source_url, "status": d["status"]}]
                # D28: Herkunft von Angaben, die nicht aus der Loipenquelle stammen (Hand, OSM, berechnet)
                # (Eintraege mit "intern" bleiben in der Datenbank: kein Hinweis und keine Adresse in den Seitendaten)
                d["kern_von"] = {k: v for k, v in (l.herkunft or {}).items() if k in KERN_FELDER and not v.get("intern")} or None
                # B30 AK 5: nur in der Testversion sichtbar, mit Grund
                d["nur_test"] = test_gebiete.get(g.slug) or test_loipen.get((g.slug, l.name))
                b = bericht.get(l.gebiet_id)
                d["nicht_im_bericht"] = None
                # Nur ueberregionale Quellen (Rang ab 3, z. B. tirol.at) werden so zurueckgestuft; zwei oertliche
                # Berichte desselben Verbands (Seefeld: tourinfra Rang 1, Loipenbericht Rang 2) gelten beide.
                # Eine Ortsseite (querpruefung) wird nie zurueckgestuft, nur weil das Landesportal die Loipe nicht fuehrt:
                # der Betreiber vor Ort geht vor (Regelkonzept 19.12.2026; Paznaun, Nauders, Pitztal, Oetztal am 23.12.2026)
                if (b is not None and b.id not in (l.quelle_id, melder.quelle_id) and rang(l) >= UEBERREGIONAL_AB_RANG
                        and not (melder.quelle.config or {}).get("querpruefung")
                        and not (melder.quelle.config or {}).get("eigener_bericht")  # Verbund der Betreiber selbst (P64)
                        and not d["sonder"]  # Sonderloipen (Snowfarming) fuehrt der Ortsbericht nie (SnowFactory Seefeld, 26.12.2026)
                        and rang(l) > int((b.config or {}).get("rang", 10))):
                    d["nicht_im_bericht"] = b.name
                    if d["status"] in (Status.OFFEN.value, Status.EINGESCHRAENKT.value) and not seit_diesem_winter_offen(melder):
                        d["status_laut_quelle"] = d["status"]
                        d["status"] = Status.UNBEKANNT.value
                # D19, E-23: offensichtliche Fehlmeldungen erscheinen geschlossen, mit Grund
                zl = zustaende.get(melder.id) or []
                # die einspringende Quelle bestaetigt sich nicht selbst
                zweite = [q for q in bestaetigt.get(l.id, []) if q != d["zustand_von"]]
                if (d["status"] in plausibel.BEFAHRBAR and not (melder is l and hauptseite(l)) and plausibel.anwenden(d, plausibel.gruende(
                        zl[-1] if zl else None, d["status"], d["sonder"], schnee if schnee["messtag"] else None,
                        tmax_heute, widerspruch.get(l.id, []), jetzt, ohne_schnee.get(l.id, []),
                        bestaetigt=zweite, betreiber_pflegt=betreiber_pflegt(melder), station_hoehe_m=schnee.get("station_hoehe_m") or stationshoehe.get(g.slug),
                        loipe_hoehe_m=l.hoechster_punkt_m or g.hoehe_m,
                        # beschneit laut Namen oder Merkmal "kunstschnee" der Quelle (Kitzbuehel Golfclub, 19.12.2026)
                        name=l.name + (" kunstschnee" if "kunstschnee" in (l.merkmale or []) else "")),
                        vor_ort_geschlossen=bool(widerspruch.get(l.id)))):
                    unplausibel.append(l.id)
                    unplausibel_ids.update((l.id, melder.id))
                # D19 AK 9: keine Meldung der Quelle, das Wetter spricht klar dagegen -> geschlossen mit Grund
                # Ob die Quelle stockt, veraltet ist oder ein Bericht die Loipe nicht fuehrt, aendert daran nichts: der Beleg ist
                # die Schneemessung, nicht die Quelle (23.12.2026)
                # P103 AK 1: Loipen ohne Status bleiben ohne Status, ein "geschlossen" waere dort nur unsere Vermutung
                elif ((d["status"] == Status.UNBEKANNT.value and not d.get("status_laut_quelle") and not hauptseite(l)
                       and not d["ohne_status"]
                       and not schnee_dagegen)  # AK 15: bei genug Schnee bleibt es unbekannt, auch an einem warmen Tag
                      # 27.12.2026: "offen" ohne Zeitangabe bleibt offen; spricht das Wetter klar dagegen, gilt wie bisher "fraglich"
                      or (d["status"] in plausibel.BEFAHRBAR and plausibel.ist_offen_ohne_beleg(d["hinweis"])
                          and not hauptseite(l))):
                    hoehe = l.hoechster_punkt_m or g.hoehe_m
                    gruende_ohne = plausibel.ohne_meldung(
                        schnee if schnee["messtag"] else None, tmax_heute, jetzt, sonder=d["sonder"],
                        name=l.name + (" kunstschnee" if "kunstschnee" in (l.merkmale or []) else ""),
                        station_hoehe_m=schnee.get("station_hoehe_m") or stationshoehe.get(g.slug), loipe_hoehe_m=hoehe,
                        nachbar=plausibel.nachbar_schnee(hoehe, (l.lat, l.lon) if l.lat is not None else pos, messungen, jetzt))
                    if gruende_ohne and plausibel.ist_offen_ohne_beleg(d["hinweis"]) and (d["ohne_datum"] or d["status"] in plausibel.BEFAHRBAR):
                        # AK 8: die Quelle meldet heute offen, nur ohne Beleg. Das ist ein Widerspruch zum Schnee, keine fehlende
                        # Meldung (Oberwiesenthal, 23.12.2026): fraglich statt geschlossen
                        d["status"], d["hinweis"] = Status.OFFEN.value, None
                        plausibel.anwenden(d, gruende_ohne)
                        unplausibel.append(l.id)
                        unplausibel_ids.update((l.id, melder.id))
                    elif gruende_ohne and d["status"] == Status.UNBEKANNT.value:
                        d["status"] = Status.GESCHLOSSEN.value
                        for feld in ("status_klassisch", "status_skating"):
                            if d.get(feld) in (None, Status.UNBEKANNT.value):
                                d[feld] = None  # ableitung setzt sie aus dem Gesamtstatus
                        d["ohne_meldung"] = gruende_ohne
                        ohne_meldung.append(l.id)
                # D19 AK 10 (Stefan 20.12.2026): Weissanteil der Webcam als Hinweis, aendert den Zustand nicht
                if (d["status"] == Status.UNBEKANNT.value or d.get("ohne_meldung")) and g.slug in webcam_heute:
                    d["webcam_befund"] = webcam_heute[g.slug]
                if d["lat"] is None and l.id in lage:
                    d["lat"], d["lon"] = lage[l.id]
                    d["lage_von"] = auch_bei[l.id][0]["quelle"] if auch_bei.get(l.id) else None
                if d["laenge_km"] is None and l.id in laenge:
                    d["laenge_km"], d["laenge_von"] = laenge[l.id]
                # D28: ein Loipennetz ist keine einzelne Loipe: Schwierigkeit und Rundkurs entfallen. Nur Zeilen, die die
                # Quelle selbst "Loipennetz ..." nennt (Schweiz Tourismus, Nassfeld); die uebrigen Schweizer Zeilen sind
                # Einzelloipen je Technik (Pruefung 10.12.2026, Stefans Wahl: nur echte Netze kennzeichnen)
                d["loipennetz"] = l.name.startswith("Loipennetz ")
                d["abgeleitet"] = {}
                for feld, (wert, quelle_name) in (grund.get(l.id) or {}).items():
                    if d[feld] in (None, "", "unbekannt"):
                        d[feld] = wert
                        d["abgeleitet"][feld] = f"laut {quelle_name}"
                d["strecke_von"] = None
                if l.verlauf:
                    # Strecken getrennt, damit die Startseite klein bleibt; [lat, lon]
                    verlaeufe[str(l.id)] = [[lat, lon] for lon, lat in l.verlauf["coordinates"]]
                    _start_aus_verlauf(d, l.verlauf, l.quelle.name)
                elif l.id in strecke:
                    verlauf, von = strecke[l.id]
                    verlaeufe[str(l.id)] = [[lat, lon] for lon, lat in verlauf["coordinates"]]
                    d["strecke_von"], d["strecke_hinweis"] = von, None
                    _start_aus_verlauf(d, verlauf, von)
                elif (hand_gpx := loipenfelder.hand_verlauf(handfelder.get((l.quelle.key, str(l.source_key))), config_dir)):
                    # Von Stefan gelieferte GPX (GPX-Liste), mit Quelle und Datum; geht vor der OSM-Zuordnung
                    verlaeufe[str(l.id)] = hand_gpx[0]
                    d["strecke_von"], d["strecke_hinweis"] = hand_gpx[1], None
                    if d["lat"] is None:
                        d["lat"], d["lon"] = hand_gpx[0][0]
                        d["lage_von"] = "Hand-Eintrag"
                else:
                    # P40 AK 2: benannte OSM-Loipe, die nach Name, Lage und Laenge passt; mehrteilig als Liste von Linien
                    o = osm.strecke_fuer(d, {"name": g.name, "lat": pos[0] if pos else None,
                                             "lon": pos[1] if pos else None}, osm_region.get("loipen", []))
                    if o:
                        linien = osm.linien_fuer_seite(o["linien"])
                        verlaeufe[str(l.id)] = linien[0] if len(linien) == 1 else linien
                        d["strecke_von"], d["strecke_hinweis"] = osm.QUELLE, None
                        d["strecke_osm"] = {"name": o["namen"][0], "url": f"https://www.openstreetmap.org/{o['id']}",
                                            "laenge_km": o["laenge_km"]}
                        if d["lat"] is None:
                            d["lat"], d["lon"] = linien[0][0]
                            d["lage_von"] = osm.QUELLE
                    elif (os_ := osm_strecken.get((l.quelle.key, str(l.source_key)))):
                        linien = osm.linien_fuer_seite(os_["linien"])
                        verlaeufe[str(l.id)] = linien[0] if len(linien) == 1 else linien
                        d["strecke_von"], d["strecke_hinweis"] = osm.QUELLE, None
                        d["strecke_osm"] = {"name": os_.get("name") or osmstrecke.HINWEIS,
                                            "url": f"https://www.openstreetmap.org/{os_['osm'][0]}",
                                            "laenge_km": os_["laenge_km"]}
                        _start_aus_verlauf(d, {"coordinates": [[p[1], p[0]] for p in linien[0]]}, osm.QUELLE)
                if d["lat"] is None and (l.quelle.key, str(l.source_key)) in loipe_it_lage:
                    d["lat"], d["lon"] = loipe_it_lage[(l.quelle.key, str(l.source_key))]
                    d["lage_von"] = lage_loipe_it.QUELLE
                d["parken"] = _parken(d, verlaeufe.get(str(l.id)), g, osm_region.get("parkplaetze", []),
                                      (osm_auszug.get(g.slug) or {}).get("parkplaetze"))
                for pp in d["parken"]:
                    if (wc := toiletten.naechste(pp.get("lat"), pp.get("lon"), wc_liste)):
                        pp["toilette"] = wc
                loipenfelder.ergaenze(d, l.quelle.key, l.source_key, verlaeufe.get(str(l.id)), handfelder, g.slug)
                besucher = vom_besucher.get(g.slug, [])
                angaben.fuelle(d, besucher, region.land, ("technik",))  # vorher: daraus folgen Klassisch und Skating
                ableitung.ableiten(d, verlaeufe.get(str(l.id)))  # D28: abgeleitete Pflichtfelder mit Kennzeichnung
                angaben.fuelle(d, besucher, region.land)  # M14: nur, was auch die Berechnung offen laesst
                angaben.kennzeichne_technik(d)
                loipenfelder.belege_luecken(d)  # D28: Rest mit Quelle und Datum als "Quelle nennt keine Angabe"
                loipen.append(d)
                if d["ohne_status"]:
                    ohne_status_n += 1
                    continue
                kennzahl[d["status"]] += 1
                veraltet += d["veraltet"]
                gesamt += 1
            gebiete.append({
                "slug": g.slug,
                "name": g.name,
                "namen": g.namen or {},
                "land": region.land,
                "bundesland": region.bundesland,
                "grenzinfo": g.grenzinfo,
                "lat": pos[0] if pos else None,
                "lon": pos[1] if pos else None,
                "hoehe_m": g.hoehe_m,
                "relief_m": relief_m(*pos) if pos else None,  # U54 AK 9: nur fuer die Form der Berge im Talprofil
                "tourist_url": g.tourist_url,
                "nur_test": test_gebiete.get(g.slug),  # B30 AK 5: Grund, nur in der Testversion gesetzt
                "nachbarn": sorted(n.slug for n in g.nachbarn if n.slug not in gebiete_aus),
                "loipengebuehr": angaben.loipengebuehr(
                    {"eur": g.loipengebuehr_eur, "text": g.loipengebuehr_text, "url": g.loipengebuehr_url},
                    vom_besucher.get(g.slug, []), region.land),
                "langlaufpaesse": paesse.get(g.slug, []),
                "parkplaetze": [
                    {"name": p.name, "lat": p.lat, "lon": p.lon, "gebuehr_eur_tag": p.gebuehr_eur_tag,
                     "gebuehr_text": None if p.gebuehr_text == "unbekannt" else p.gebuehr_text, "url": p.quelle_url, "geschaetzt": p.koordinate_geschaetzt}
                    for p in sorted(g.parkplaetze, key=lambda x: x.name)
                ],
                "haltestellen": g.haltestellen or [],
                # D9, D10, U49: Webcams (von Hand, sonst aus den Loipen des Gebiets) und Skiverleih, nur als Link
                "webcams": _webcams(g, loipen),
                "verleih": g.verleih or [],
                # D25: Hunderegel (None = unbekannt) und beleuchtete Loipen
                "hunde": g.hunde,
                "beleuchtet": g.beleuchtet or [],
                # D26: Parkinfo fuer das ganze Gebiet, ohne festen Parkplatz
                "parken_gebiet": g.parken_gebiet,
                # B32 AK 3: Pruefdatum der Handangaben; aelter als eine Saison zeigt die Seite "Stand Winter ..."
                "hand_geprueft_am": g.hand_geprueft_am.isoformat() if g.hand_geprueft_am else None,
                "schnee": {**schnee, "messtag": schnee["messtag"].isoformat() if schnee["messtag"] else None},
                "vorhersage": vorhersage,
                "loipen": loipen,
            })
        regionen[region.slug] = {"region": {"slug": region.slug, "name": region.name, "land": region.land,
                                            "bundesland": region.bundesland}, "gebiete": gebiete}
        # P13 AK 2: Anbindungsstand je Region
        mit_zustand = sum(1 for g in gebiete if any(not l["ohne_zustand"] for l in g["loipen"]))
        nur_stamm = sum(1 for g in gebiete if g["loipen"] and all(l["ohne_zustand"] for l in g["loipen"]))
        abdeckung.append({"region": region.name, "land": region.land, "bundesland": region.bundesland,
                          "gebiete": len(gebiete), "angebunden": mit_zustand, "nur_stammdaten": nur_stamm,
                          "ohne_quelle": len(gebiete) - mit_zustand - nur_stamm})
        strecken[region.slug] = verlaeufe

    orte_yaml = lade_yaml(config_dir / "orte.yaml") if (config_dir / "orte.yaml").exists() else {}
    orte = orte_yaml.get("orte", [])
    standard = orte_yaml.get("standard")
    index = {
        "version": 1,
        "erzeugt": jetzt.astimezone(BERLIN).isoformat(timespec="minutes"),
        "regionen": [
            {"slug": s, "name": r["region"]["name"], "land": r["region"]["land"],
             "bundesland": r["region"]["bundesland"], "gebiete": len(r["gebiete"]),
             "mitte": _mitte(r["gebiete"]),
             "datei": f"daten/{s}.json", "strecken": f"strecken/{s}.json",
             # U32/P21: die Karte laedt die Strecken aller Regionen, die welche haben
             "strecken_anzahl": len(strecken[s]),
             # P103: Region nur mit Loipen ohne Status, fehlt in der Regionsauswahl der Liste
             "nur_ohne_status": _nur_ohne_status(r["gebiete"])}
            for s, r in regionen.items()
        ],
        "orte": orte,
        "standardort": standard,
        "standard_ort": _standard_ort(standard, orte, regionen),
        "quellen": [
            {"key": q.key, "name": q.name, "status": q.last_status, "letzter_lauf": _iso(q.last_run_at),
             "anzahl": q.last_count, "dauer_s": q.last_dauer_s, "fehler": _stoerung(q),
             **_alarm(session, q)}
            for q in session.scalars(select(Quelle).order_by(Quelle.key))
            if q.enabled and (q.config or {}).get("erlaubnis") != "abgelehnt"  # abgeschaltete Quellen (z. B. chiemgau) nicht mehr melden
            and not (oeffentlich and (q.config or {}).get("erlaubnis") == "nur_test")
        ],
        "abdeckung": abdeckung,
        # Quellen ohne Zustimmung, die nur die Testversion zeigt (docs/kontaktliste.md)
        "nur_test": [] if oeffentlich else sorted(
            q.key for q in session.scalars(select(Quelle).where(Quelle.enabled))
            if (q.config or {}).get("erlaubnis") == "nur_test"),
        "dubletten": len(verdeckt),
        # U57 AK 2: gemerkte Nummern zusammengelegter Loipen laufen auf die fuehrende Loipe um
        "ersetzt": {str(v): f for v, f in sorted(verdeckt.items())},
        # B30 AK 5: die Testversion traegt einen sichtbaren Hinweis "nur Test, nicht oeffentlich"
        "testversion": not oeffentlich,
        "kennzahlen": {"loipen": gesamt, "gebiete": sum(len(r["gebiete"]) for r in regionen.values()),
                       "veraltet": veraltet, "unplausibel": len(unplausibel),
                       "ohne_meldung": len(ohne_meldung), "ohne_status": ohne_status_n, "befahrbar": _befahrbar(regionen),
                       "sonder_offen": _sonder_offen(regionen), **kennzahl},
    }
    return {"index": index, "regionen": nur_weblinks(regionen), "strecken": strecken, "verdeckt": verdeckt,
            "unplausibel": sorted(unplausibel_ids)}
