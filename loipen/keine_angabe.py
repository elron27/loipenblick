"""Ehrliche Antwort statt "unbekannt" (D28, Stefan 10.12.2026): "Quelle nennt keine Angabe, geprueft am <Datum>".

Zaehlt nur, wo wir die Quelle tatsaechlich gelesen haben und sie das Feld nicht fuehrt. Beleg ist immer Quelle und Datum.
d["keine_angabe"] = {feld: {"quelle": Name, "geprueft_am": "JJJJ-MM-TT"}}; Pflichtfelder-Pruefung und Seite lesen es.

- parkgebuehr: es gibt einen Parkplatz mit Name und Lage, aber weder Handangabe noch OSM-Tag nennen eine Gebuehr
  (Quelle OpenStreetMap, Datum = Stand des OSM-Auszugs).
- schwierigkeit, technik, flutlicht: die Quelle der Loipe nennt den Wert nicht und keine Stammdatenquelle fuellt ihn
  (Quelle = deren Name, Datum = letzter Abruf).
Laenge und Rundkurs gehoeren nicht dazu: sie lassen sich aus einem Streckenverlauf berechnen und bleiben dann eine Luecke.
"""

from loipen import osm

UNBEKANNT = (None, "", "unbekannt")


def markiere(d: dict, osm_stand: str | None = None) -> dict:
    """Ergaenzt d["keine_angabe"] fuer Felder, die leer sind, aber geprueft wurden. Gibt das Ergebnis zurueck."""
    quelle = (d.get("quelle") or {}).get("name")
    gelesen = (d.get("abgerufen") or "")[:10] or None
    k: dict[str, dict] = {}
    if quelle and gelesen:
        if d.get("schwierigkeit") in UNBEKANNT:
            k["schwierigkeit"] = {"quelle": quelle, "geprueft_am": gelesen}
        if d.get("technik") in UNBEKANNT:
            k["technik"] = {"quelle": quelle, "geprueft_am": gelesen}
        if d.get("nachtloipe") is None:
            k["nachtloipe"] = {"quelle": quelle, "geprueft_am": gelesen}
    parken = [p for p in d.get("parken") or [] if p.get("name") and p.get("lat") is not None and p.get("lon") is not None]
    if parken and not any(p.get("gebuehr_eur_tag") is not None or p.get("gebuehr_text") for p in parken):
        osm_p = [p for p in parken if p.get("quelle") == osm.QUELLE]
        if osm_p and osm_stand:
            k["parkgebuehr"] = {"quelle": "OpenStreetMap", "geprueft_am": str(osm_stand)}
    d["keine_angabe"] = k
    return k
