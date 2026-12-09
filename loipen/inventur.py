"""Inventur der Loipen in OpenStreetMap je Landkreis, abgeglichen mit unseren Gebieten (ohne Netzzugriff testbar).

Das Skript scripts/osm_inventur.py schneidet mit osmium aus den Geofabrik-Auszuegen Bayern und Baden-Wuerttemberg
alle Wege mit piste:type=nordic, die Ortsnamen (place=*) und die Landkreisgrenzen (admin_level=6) und reicht sie
als GeoJSON-Zeilen hierher. Die Regeln stehen hier, damit sie ohne Runner testbar sind:

- Wege, deren Punkte hoechstens CLUSTER_KM auseinanderliegen, bilden ein Loipennetz (Cluster).
- Ein Cluster gilt als abgedeckt, wenn eines unserer Gebiete (Gebietsmitte aus config/gebiete.yaml) hoechstens
  ABDECKUNG_KM von der Mitte des Netzes entfernt ist, sonst als Luecke. Das ist eine Naeherung: ohne Loipenstart
  je Gebiet, nur mit der Gebietsmitte.
- Name eines Netzes: der naechste Ort (Stadt vor Dorf vor Weiler) innerhalb von 6 km.
Lizenz der Daten: ODbL 1.0, Quellenvermerk "© OpenStreetMap-Mitwirkende".
"""

import json
import math
from collections import defaultdict

CLUSTER_KM = 1.5
ABDECKUNG_KM = 8.0
ORT_MAX_KM = 6.0
RANG = {"city": 0, "town": 1, "village": 2, "suburb": 3, "hamlet": 3}


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    dlat = (a[0] - b[0]) * 111.2
    dlon = (a[1] - b[1]) * 111.2 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dlat, dlon)


def _zeilen(text: str):
    for z in text.splitlines():
        z = z.strip().lstrip("\x1e")
        if z:
            yield json.loads(z)


def lies_wege(text: str) -> list[dict]:
    """Loipenwege aus GeoJSON-Zeilen: {id, name, laenge_km, punkte [(lat, lon)], stil}."""
    wege = []
    for f in _zeilen(text):
        g = f.get("geometry") or {}
        if g.get("type") != "LineString":
            continue
        tags = f.get("properties") or {}
        if tags.get("piste:type") != "nordic":
            continue
        punkte = [(p[1], p[0]) for p in g["coordinates"]]
        if len(punkte) < 2:
            continue
        laenge = sum(km(a, b) for a, b in zip(punkte, punkte[1:]))
        wege.append({"id": f.get("id") or tags.get("@id"), "name": tags.get("name") or tags.get("piste:name") or "",
                     "laenge_km": laenge, "punkte": punkte,
                     "stil": tags.get("piste:grooming") or "", "difficulty": tags.get("piste:difficulty") or "",
                     "lit": tags.get("lit") or tags.get("piste:lit") or ""})
    return wege


def lies_orte(text: str) -> list[dict]:
    orte = []
    for f in _zeilen(text):
        g = f.get("geometry") or {}
        tags = f.get("properties") or {}
        if g.get("type") != "Point" or tags.get("place") not in RANG or not tags.get("name"):
            continue
        orte.append({"name": tags["name"], "lat": g["coordinates"][1], "lon": g["coordinates"][0],
                     "rang": RANG[tags["place"]]})
    return orte


def lies_kreise(text: str) -> list[dict]:
    """Landkreise und kreisfreie Staedte (admin_level=6) als Polygone {name, ringe, bbox}."""
    kreise = []
    for f in _zeilen(text):
        tags = f.get("properties") or {}
        g = f.get("geometry") or {}
        if tags.get("boundary") != "administrative" or str(tags.get("admin_level")) != "6":
            continue
        if g.get("type") == "Polygon":
            polys = [g["coordinates"]]
        elif g.get("type") == "MultiPolygon":
            polys = g["coordinates"]
        else:
            continue
        alle = [p for poly in polys for ring in poly for p in ring]
        lons = [p[0] for p in alle]
        lats = [p[1] for p in alle]
        kreise.append({"name": tags.get("name") or "?", "polys": polys,
                       "bbox": (min(lats), min(lons), max(lats), max(lons))})
    return kreise


def _im_ring(lat: float, lon: float, ring: list) -> bool:
    drin = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            drin = not drin
        j = i
    return drin


def kreis_von(lat: float, lon: float, kreise: list[dict]) -> str:
    for k in kreise:
        s, w, n, o = k["bbox"]
        if not (s <= lat <= n and w <= lon <= o):
            continue
        for poly in k["polys"]:
            if _im_ring(lat, lon, poly[0]) and not any(_im_ring(lat, lon, loch) for loch in poly[1:]):
                return k["name"]
    return "ausserhalb"


def netze(wege: list[dict]) -> list[list[dict]]:
    """Fasst Wege zu Loipennetzen zusammen (Punkte hoechstens CLUSTER_KM auseinander)."""
    zelle = CLUSTER_KM / 111.2
    raster: dict[tuple[int, int], list[tuple[int, tuple[float, float]]]] = defaultdict(list)
    eltern = list(range(len(wege)))

    def finde(i: int) -> int:
        while eltern[i] != i:
            eltern[i] = eltern[eltern[i]]
            i = eltern[i]
        return i

    for i, w in enumerate(wege):
        # jeder Weg: alle Punkte, aber hoechstens etwa alle 300 m (genug fuer 1,5 km Abstand)
        schritt = max(1, len(w["punkte"]) // max(1, int(w["laenge_km"] / 0.3) + 1))
        for p in w["punkte"][::schritt] + [w["punkte"][-1]]:
            zx, zy = int(p[0] / zelle), int(p[1] / zelle)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j, q in raster.get((zx + dx, zy + dy), ()):
                        if j != i and km(p, q) <= CLUSTER_KM:
                            eltern[finde(i)] = finde(j)
            raster[(zx, zy)].append((i, p))
    gruppen: dict[int, list[dict]] = defaultdict(list)
    for i, w in enumerate(wege):
        gruppen[finde(i)].append(w)
    return list(gruppen.values())


def netz_mitte(netz: list[dict]) -> tuple[float, float]:
    punkte = [p for w in netz for p in w["punkte"]]
    return (sum(p[0] for p in punkte) / len(punkte), sum(p[1] for p in punkte) / len(punkte))


def orts_name(mitte: tuple[float, float], orte: list[dict]) -> str:
    kandidaten = [(o["rang"], km(mitte, (o["lat"], o["lon"])), o["name"]) for o in orte
                  if abs(o["lat"] - mitte[0]) < 0.1 and abs(o["lon"] - mitte[1]) < 0.15]
    nah = [k for k in kandidaten if k[1] <= ORT_MAX_KM]
    if not nah:
        return ""
    # naechster Ort, ein groesserer Ort gewinnt nur, wenn er nicht viel weiter weg liegt
    nah.sort(key=lambda k: k[1] + k[0] * 1.5)
    return nah[0][2]


SCHWER = {"novice": "leicht", "easy": "leicht", "intermediate": "mittel", "advanced": "schwer", "expert": "schwer"}


def netz_attribute(netz: list[dict]) -> dict:
    """Pflichtfelder (D28) eines Loipennetzes aus den OSM-Tags und dem Verlauf seiner Wege.

    technik: klassisch/skating/beides aus piste:grooming (classic, skating, classic+skating), sonst nichts.
    schwierigkeit: die Stufe mit den meisten Kilometern (piste:difficulty), sonst nichts.
    nachtloipe: True, wenn ein Weg lit=yes traegt; False, wenn das Netz getaggt ist, aber nirgends beleuchtet.
    rundkurs: True, wenn ein Weg ab 1 km Start und Ziel dicht beieinander hat (loipen.ableitung); sonst False.
    start: erster Punkt des laengsten Weges.
    """
    from loipen.ableitung import rundkurs_aus_verlauf

    stile = {x.strip() for w in netz for x in w["stil"].replace(";", "+").split("+") if x.strip()}
    klassisch, skating = "classic" in stile, "skating" in stile
    technik = "beides" if klassisch and skating else "klassisch" if klassisch else "skating" if skating else None
    je_stufe: dict[str, float] = defaultdict(float)
    for w in netz:
        if w["difficulty"] in SCHWER:
            je_stufe[SCHWER[w["difficulty"]]] += w["laenge_km"]
    schwierigkeit = max(je_stufe, key=je_stufe.get) if je_stufe else None
    nacht = True if any(w["lit"] == "yes" for w in netz) else False if any(w["lit"] for w in netz) else None
    laengster = max(netz, key=lambda w: w["laenge_km"])
    rund = any(w["laenge_km"] >= 1.0 and rundkurs_aus_verlauf(w["punkte"]) for w in netz)
    return {"technik": technik, "schwierigkeit": schwierigkeit, "nachtloipe": nacht, "rundkurs": rund,
            "start": [round(laengster["punkte"][0][0], 5), round(laengster["punkte"][0][1], 5)]}


def bewerten(wege: list[dict], orte: list[dict], kreise: list[dict], gebiete: list[dict]) -> list[dict]:
    """Je Loipennetz: Mitte, Landkreis, Ort, Laenge, abgedeckt (naechstes unserer Gebiete)."""
    mitten = [(g["slug"], (g["lat"], g["lon"])) for g in gebiete if g.get("lat") is not None]
    ergebnis = []
    for netz in netze(wege):
        mitte = netz_mitte(netz)
        nah = min(((km(mitte, m), s) for s, m in mitten), default=(9999.0, ""))
        ergebnis.append({
            "kreis": kreis_von(mitte[0], mitte[1], kreise), "ort": orts_name(mitte, orte),
            "lat": round(mitte[0], 4), "lon": round(mitte[1], 4), "wege": len(netz),
            "laenge_km": round(sum(w["laenge_km"] for w in netz), 1),
            "abgedeckt": nah[0] <= ABDECKUNG_KM, "naechstes_gebiet": nah[1], "abstand_km": round(nah[0], 1),
            **netz_attribute(netz),
        })
    return ergebnis


def je_kreis(netze_: list[dict]) -> list[dict]:
    kreise: dict[str, dict] = {}
    for n in netze_:
        k = kreise.setdefault(n["kreis"], {"kreis": n["kreis"], "netze": 0, "km": 0.0, "km_abgedeckt": 0.0, "luecken": []})
        k["netze"] += 1
        k["km"] += n["laenge_km"]
        if n["abgedeckt"]:
            k["km_abgedeckt"] += n["laenge_km"]
        else:
            k["luecken"].append(n)
    for k in kreise.values():
        k["luecken"].sort(key=lambda n: -n["laenge_km"])
        k["km"] = round(k["km"], 1)
        k["km_abgedeckt"] = round(k["km_abgedeckt"], 1)
    return sorted(kreise.values(), key=lambda k: -(k["km"] - k["km_abgedeckt"]))


def als_markdown(land: str, netze_: list[dict], hinweis: str = "") -> str:
    zeilen = [f"## {land}", ""]
    if hinweis:
        zeilen += [hinweis, ""]
    gesamt = sum(n["laenge_km"] for n in netze_)
    abgedeckt = sum(n["laenge_km"] for n in netze_ if n["abgedeckt"])
    zeilen += [f"{len(netze_)} Loipennetze, {gesamt:.0f} km in OpenStreetMap; davon {abgedeckt:.0f} km "
               f"({100 * abgedeckt / gesamt if gesamt else 0:.0f} %) nahe eines unserer Gebiete (höchstens {ABDECKUNG_KM:.0f} km "
               "Abstand zur Gebietsmitte), Lücke: " f"{gesamt - abgedeckt:.0f} km.", "",
               "| Landkreis | Netze | km in OSM | km abgedeckt | km Lücke | größte Lücken (Ort, km) |",
               "|---|---:|---:|---:|---:|---|"]
    for k in je_kreis(netze_):
        top = "; ".join(f"{n['ort'] or 'ohne Ort'} {n['laenge_km']:.0f}" for n in k["luecken"][:4])
        zeilen.append(f"| {k['kreis']} | {k['netze']} | {k['km']:.0f} | {k['km_abgedeckt']:.0f} | "
                      f"{k['km'] - k['km_abgedeckt']:.0f} | {top} |")
    return "\n".join(zeilen) + "\n"
