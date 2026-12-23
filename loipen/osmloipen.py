"""D28: Loipen-Stammdaten aus OpenStreetMap-Wegen mit piste:type=nordic (Laenge, Technik, Schwierigkeit, Flutlicht, Rundkurs, Start).

Laeuft im Workflow "Stammdaten" (Auftrag "osm-loipen", scripts/osm_loipen.py) auf einem GitHub-Runner: ein Geofabrik-
Auszug wird auf nordische Pisten gefiltert, hier gelesen und den Loipen der Seite zugeordnet (gleiche Regeln wie die
Streckenzuordnung, loipen/osm.py: Name, Naehe, Laenge). Ergebnis: config/stammdaten/osm-loipen.yaml
(Herkunft "osm", ODbL, "© OpenStreetMap-Mitwirkende"), das loipen/details.py nur in leere Felder uebernimmt.

Wege in der Naehe (Plan Datenluecken Stufe 2, Stefan 10.12.2026): Nur 28 % der nordischen Wege in OSM tragen einen
Namen. Bleibt nach der Namenszuordnung ein Feld leer, zaehlen alle nordischen Wege (auch unbenannte), die hoechstens
NAH_KM vom Start der Loipe entfernt sind: Spurart, Schwierigkeit und Beleuchtung gelten, wenn mindestens MEHRHEIT der
markierten Weglaenge dasselbe sagt. Solche Werte tragen den Hinweis "laut OpenStreetMap, Wege in der Nähe".
Rundkurs und Laenge kommen nie aus der Umgebung (Wegstuecke sagen nichts ueber die ganze Loipe).
"""

import math

from loipen import osm

GROOMING = {"classic": "klassisch", "skating": "skating", "classic+skating": "beides", "classic;skating": "beides",
            "skating+classic": "beides"}
DIFFICULTY = {"novice": "leicht", "easy": "leicht", "intermediate": "mittel", "advanced": "schwer",
              "expert": "schwer", "extreme": "schwer"}
GESCHLOSSEN_KM = 0.05   # erster und letzter Punkt einer einzelnen Linie hoechstens 50 m auseinander: Rundkurs


def _tags(t) -> dict:
    return {x.k: x.v for x in t}


def lies_nordisch(pfad: str, alle_wege: list | None = None) -> list[dict]:
    """Benannte nordische Wege und Routen aus einer .osm/.osm.pbf-Datei im Format von osm.verdichte (loipen, linien,
    laenge_km) plus tags {grooming, difficulty, lit, roundtrip}. Mit alle_wege (Liste) kommen dort zusaetzlich alle
    Wege mit piste:type=nordic hinein, benannt oder nicht (fuer umgebung_werte)."""
    import osmium

    class Sammler(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.wege: dict[int, tuple[dict, list]] = {}
            self.relationen: list[tuple[int, dict, list[int]]] = []

        def way(self, w):
            pkte = [[round(n.location.lat, 5), round(n.location.lon, 5)] for n in w.nodes if n.location.valid()]
            if len(pkte) >= 2:
                self.wege[w.id] = (_tags(w.tags), pkte)

        def relation(self, r):
            t = _tags(r.tags)
            if t.get("piste:type") == "nordic" or t.get("route") in ("ski", "piste"):
                self.relationen.append((r.id, t, [m.ref for m in r.members if m.type == "w"]))

    s = Sammler()
    s.apply_file(pfad, locations=True)
    liste = []
    verwendet: set[int] = set()
    for rid, t, member in s.relationen:
        if t.get("piste:type") not in (None, "nordic"):
            continue
        namen = osm._namen(t)
        linien = [s.wege[m][1] for m in member if m in s.wege]
        if not namen or not linien:
            continue
        verwendet.update(m for m in member if m in s.wege)
        eigene = {**_wegtags_mehrheit([s.wege[m] for m in member if m in s.wege]), **t}
        liste.append(_eintrag(f"relation/{rid}", namen, linien, eigene))
    if alle_wege is not None:
        alle_wege.extend(_eintrag(f"way/{wid}", [], [pkte], t) for wid, (t, pkte) in s.wege.items()
                         if t.get("piste:type") == "nordic")
    for wid, (t, pkte) in s.wege.items():
        if t.get("piste:type") != "nordic" or wid in verwendet:
            continue
        namen = osm._namen(t)
        if namen:
            liste.append(_eintrag(f"way/{wid}", namen, [pkte], t))
    return liste


WEGTAGS = ("piste:grooming", "piste:difficulty", "lit", "piste:lit", "piste:type")


def _wegtags_mehrheit(wege: list[tuple[dict, list]]) -> dict:
    """Tags der Teilwege fuer die ganze Route, aber nur, wenn sie auf mindestens MEHRHEIT der Streckenlaenge stehen:
    Ein einzelnes beleuchtetes oder schweres Teilstueck sagt nichts ueber die ganze Loipe."""
    gesamt = 0.0
    laengen: dict[tuple[str, str], float] = {}
    for t, pkte in wege:
        km = osm.laenge_km([pkte])
        gesamt += km
        for k in WEGTAGS:
            if k in t:
                laengen[(k, t[k])] = laengen.get((k, t[k]), 0.0) + km
    return {k: v for (k, v), km in laengen.items() if gesamt and km / gesamt >= MEHRHEIT}


def _eintrag(oid: str, namen: list[str], linien: list, t: dict) -> dict:
    return {"id": oid, "namen": namen, "linien": linien, "laenge_km": round(osm.laenge_km(linien), 2),
            "tags": {"grooming": t.get("piste:grooming"), "difficulty": t.get("piste:difficulty"),
                     "lit": t.get("lit") or t.get("piste:lit"), "roundtrip": t.get("roundtrip")}}


def stammdaten_aus(o: dict) -> dict:
    """Kernfelder fuer config/stammdaten aus einem zugeordneten OSM-Eintrag (nur, was OSM belegt)."""
    t = o.get("tags") or {}
    w: dict = {"laenge_km": round(o["laenge_km"], 1) if o.get("laenge_km") else None}
    w["technik"] = GROOMING.get((t.get("grooming") or "").lower())
    w["schwierigkeit"] = DIFFICULTY.get((t.get("difficulty") or "").lower())
    lit = (t.get("lit") or "").lower()
    w["nachtloipe"] = True if lit in ("yes", "24/7", "automatic") else False if lit == "no" else None
    linien = o.get("linien") or []
    if (t.get("roundtrip") or "").lower() == "yes":
        w["rundkurs"] = True
    elif len(linien) == 1 and len(linien[0]) >= 3 and (o.get("laenge_km") or 0) >= 1.0:
        a, b = linien[0][0], linien[0][-1]
        abstand = osm.km((a[0], a[1]), (b[0], b[1]))
        w["rundkurs"] = True if abstand <= GESCHLOSSEN_KM else False if abstand >= 0.6 else None
    else:
        w["rundkurs"] = None
    if linien:
        w["lat"], w["lon"] = linien[0][0][0], linien[0][0][1]
    w["url"] = f"https://www.openstreetmap.org/{o['id']}"
    return {k: v for k, v in w.items() if v is not None}


def zuordnen(loipe: dict, gebiet: dict, kandidaten: list[dict]) -> dict | None:
    """Stammdaten fuer eine Loipe (dict mit name, lat, lon, laenge_km) oder None, wenn keine OSM-Loipe belegbar passt."""
    o = osm.strecke_fuer(loipe, gebiet, kandidaten)
    if not o:
        return None
    km, osm_km = loipe.get("laenge_km"), o.get("laenge_km")
    if km and osm_km and max(km, osm_km) / min(km, osm_km) > LAENGE_FAKTOR:
        return None     # gleicher Name, aber eine andere Strecke (z. B. nur ein Teilstueck)
    return stammdaten_aus(o)


LAENGE_FAKTOR = 1.5  # so stark darf die OSM-Laenge hoechstens von der Laenge der Quelle abweichen
NAH_KM = 0.3        # Weg fuehrt hoechstens so weit am Start der Loipe vorbei
MEHRHEIT = 2 / 3    # Anteil der markierten Weglaenge, der dasselbe sagen muss
IN_DER_NAEHE = "laut OpenStreetMap, Wege in der Nähe"


def _nah(start: tuple[float, float], weg: dict, nah_km: float) -> bool:
    dlat = nah_km / 111.0
    dlon = nah_km / (111.0 * max(0.2, math.cos(math.radians(start[0]))))
    for linie in weg["linien"]:
        for p in linie:
            if abs(p[0] - start[0]) <= dlat and abs(p[1] - start[1]) <= dlon and osm.km(start, (p[0], p[1])) <= nah_km:
                return True
    return False


def wege_in_der_naehe(start: tuple[float, float], wege: list[dict], nah_km: float = NAH_KM) -> list[dict]:
    return [w for w in wege if _nah(start, w, nah_km)]


def umgebung_werte(start: tuple[float, float], wege: list[dict], nah_km: float = NAH_KM) -> dict:
    """Technik, Schwierigkeit und Flutlicht aus allen nordischen Wegen nahe am Start (Mehrheit nach Laenge), mit Hinweis."""
    nahe = wege_in_der_naehe(start, wege, nah_km)
    werte: dict = {}
    for feld in ("technik", "schwierigkeit", "nachtloipe"):
        stimmen: dict = {}
        for w in nahe:
            v = stammdaten_aus({**w, "linien": []}).get(feld)   # nur Tags, keine Geometrie-Ableitung
            if v is not None:
                stimmen[v] = stimmen.get(v, 0.0) + max(w.get("laenge_km") or 0.0, 0.01)
        summe = sum(stimmen.values())
        if summe:
            wert, gewicht = max(stimmen.items(), key=lambda x: x[1])
            if gewicht / summe >= MEHRHEIT:
                werte[feld] = wert
    if werte:
        werte["hinweise"] = {f: IN_DER_NAEHE for f in werte}
        werte["url"] = f"https://www.openstreetmap.org/#map=17/{start[0]:.5f}/{start[1]:.5f}"
    return werte
