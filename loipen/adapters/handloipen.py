"""Adapter G: von Hand gepflegte Loipen ohne Zustandsquelle (Stammdaten aus der Konfiguration).

Fuer Gebiete, deren Tourismusseite Loipen nennt, aber keinen Loipenbericht liefert (z. B. Oberaudorf,
Kiefersfelden). Es wird nichts abgerufen: Name, Laenge, Technik und Quelle stehen in config["loipen"]
und werden bei der Handrecherche mit Datum und URL belegt. Der Status bleibt "unbekannt"; ein Hinweis des
Betreibers (z. B. "geschlossen bis zur Saison 2026/27") steht im Feld hinweis.
"""

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.models import Schwierigkeit, Status, Technik

KEIN_ZUSTAND = "Quelle meldet keinen Zustand"


class HandloipenAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        for e in config.get("loipen", []):
            d = LoipenDaten(source_key=e["key"], name=e["name"], source_url=e["url"],
                            gebiet_slug=e.get("gebiet", config.get("default_gebiet")))
            d.laenge_km = e.get("laenge_km")
            d.technik = Technik(e.get("technik", "unbekannt"))
            d.schwierigkeit = Schwierigkeit(e.get("schwierigkeit", "unbekannt"))
            d.rundkurs = e.get("rundkurs")
            d.nachtloipe = e.get("nachtloipe")
            d.hinweis = e.get("hinweis")
            d.startpunkt = e.get("startpunkt")
            d.lat, d.lon = e.get("lat"), e.get("lon")
            d.status = Status.UNBEKANNT
            d.status_rohtext = KEIN_ZUSTAND
            d.rohtext = KEIN_ZUSTAND
            ergebnis.loipen.append(d)
        return ergebnis
