"""Regionalentwicklung Oberland (REO-Cloud, Landkreis Miesbach): Loipen mit Status aus der GraphQL-Schnittstelle.

Befund vom 09.12.2026 (tests/fixtures/regionalentwicklung-oberland/2026-12-09/):
- regionalentwicklung-oberland.de/schneebericht/ bindet nur ein Widget ein (datahub.tourismus-kompetenz.de). Das
  Widget fragt die oeffentliche GraphQL-Schnittstelle der REO-Cloud per POST ab, ohne Schluessel. robots.txt beider
  Hosts verbietet das nicht. Die Daten pflegen laut Seite alle 17 Gemeinden des Landkreises Miesbach.
- Die Kategorie "Langlaufen" (id 47802) hat 75 Loipen: id, Titel, Laenge in Metern, Schwierigkeit (1 bis 3),
  Status (1 offen, 2 geschlossen, leer unbekannt, wie im Widget), Regionen (Gemeinden), Nachtloipe, praeparierte
  Laenge klassisch und Skating. Koordinaten und Streckenverlauf liefert die Schnittstelle nicht.
- Zwei Regionen je Loipe sind ueblich: die Gemeinde und die Sammelregion "Tegernsee-Schliersee". Verwendet wird die
  erste Gemeinde, die config["gebiet_map"] kennt.
"""

import json
from datetime import datetime

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import BERLIN
from loipen.models import Schwierigkeit, Status, Technik

SAMMELREGION = "Tegernsee-Schliersee"
SEITE = 100
STATUS = {"1": Status.OFFEN, "2": Status.GESCHLOSSEN}
SCHWIERIGKEIT = {1: Schwierigkeit.LEICHT, 2: Schwierigkeit.MITTEL, 3: Schwierigkeit.SCHWER}
FELDER = ("id status length title difficulty generalCondition nightTrackAvailable lengthClassicPrepared "
          "lengthSkatingPrepared imxLastChange regions{... on object_ActivityRegion{id name}}")


def anfrage(kategorie_id: str, ab: int = 0) -> dict:
    """GraphQL-Abfrage wie im Widget: nur lesen, Filter auf eine Kategorie."""
    filter_ = json.dumps({"$and": [{"category__id": kategorie_id}]}, separators=(",", ":")).replace('"', '\\"')
    kopf = f'getActivityListing(first:{SEITE},after:{ab},filter:"{filter_}",defaultLanguage:"de")'
    return {"query": "{" + kopf + "{totalCount edges{node{" + FELDER + "}}}}"}


def _zeit(text: str | None) -> datetime | None:
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").replace(tzinfo=BERLIN) if text else None
    except ValueError:
        return None


def _technik(klassisch, skating) -> Technik:
    return (Technik.BEIDES if klassisch and skating else Technik.KLASSISCH if klassisch
            else Technik.SKATING if skating else Technik.UNBEKANNT)


class ReoCloudAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = config["api_url"]
        gebiet_map = config["gebiet_map"]
        knoten, ab, gesamt = [], 0, None
        while gesamt is None or ab < gesamt:
            antwort = json.loads(fetcher.post_json(url, anfrage(str(config["kategorie_id"]), ab)))
            if antwort.get("errors") or not (antwort.get("data") or {}).get("getActivityListing"):
                ergebnis.warnungen.append(f"Schnittstelle meldet einen Fehler: {str(antwort.get('errors'))[:200]}")
                ergebnis.vollstaendig = False
                break
            seite = antwort["data"]["getActivityListing"]
            gesamt = seite["totalCount"]
            neu = [e["node"] for e in seite["edges"]]
            knoten += neu
            ab += SEITE
            if not neu:
                break
        for n in knoten:
            gemeinden = [r["name"] for r in n.get("regions") or [] if r["name"] != SAMMELREGION]
            slug = next((gebiet_map[g] for g in gemeinden if g in gebiet_map), None)
            if slug is None:
                slug = config["default_gebiet"]
                ergebnis.warnungen.append(f"{n['title']}: Gemeinde {gemeinden or '-'} fehlt in gebiet_map")
            d = LoipenDaten(source_key=str(n["id"]), name=n["title"].strip(), source_url=base_url, gebiet_slug=slug)
            roh = str(n.get("status") or "")
            d.status_rohtext = roh or None
            d.status = STATUS.get(roh, Status.UNBEKANNT)
            if roh and roh not in STATUS:
                d.unbekannte_begriffe.append(("status", roh))
            d.schwierigkeit = SCHWIERIGKEIT.get(n.get("difficulty"), Schwierigkeit.UNBEKANNT)
            if n.get("length"):
                d.laenge_km = round(n["length"] / 1000, 2)
            d.technik = _technik(n.get("lengthClassicPrepared"), n.get("lengthSkatingPrepared"))
            d.nachtloipe = bool(n["nightTrackAvailable"]) if n.get("nightTrackAvailable") is not None else None
            d.quelle_aktualisiert_at = _zeit(n.get("imxLastChange"))
            d.rohtext = f"status={roh}; zustand={n.get('generalCondition') or '-'}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen gefunden, Schnittstelle geaendert?")
        return ergebnis
