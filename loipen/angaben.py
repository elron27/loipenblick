"""Angaben von Besuchern zu Datenluecken (E-51, M14): "Weißt du das?" neben einem fehlenden Wert.

Weg: Loipenseite -> abo/angabe.php (Webspace) -> der Betreiber bestaetigt in abo/pruefen.php -> Warteschlange ->
`mailabo.uebernimm` -> Tabelle besucher_angaben -> hier in die Loipen der Seite. Eine Angabe fuellt nur, was sonst keine
Quelle und keine Handangabe nennt, und ist auf der Seite als Angabe eines Besuchers gekennzeichnet.

`fragen` legt fest, wonach gefragt wird. Der Webspace nimmt nur Antworten auf genau diese Fragen an (abo/luecken.php),
die App zeigt den Link nur dort (l["fragen"], Parkplatz p["frage"]).
"""

import re

from loipen.loipenfelder import LAGE_TOLERANZ_KM, OSM_OHNE_BETRAG, UNBEKANNT
from loipen.osm import km

AUSWAHL = {
    "schwierigkeit": ("leicht", "mittel", "schwer"),
    "technik": ("klassisch", "skating", "beides"),
    "rundkurs": ("ja", "nein"),
    "nachtloipe": ("ja", "nein"),
}
BETRAG = ("parkgebuehr", "loipengebuehr")
FELDER = (*AUSWAHL, "laenge_km", *BETRAG)
BETRAG_LOS = ("kostenlos", "kostet")  # Antworten ohne Betrag
BETRAG_MAX, LAENGE_MAX = 100, 150
ORT = re.compile(r"-?\d{1,2}\.\d{5},-?\d{1,3}\.\d{5}")
ZAHL = re.compile(r"\d{1,3}\.\d{2}")
HINWEIS = "Angabe eines Besuchers"


def ort_von(p: dict) -> str:
    return f"{p['lat']:.5f},{p['lon']:.5f}"


def waehrung(land: str | None) -> str:
    return "CHF" if land in ("CH", "LI") else "€"


def gueltig(feld, wert, ort="") -> bool:
    """Prueft, was vom Webspace kommt, noch einmal gegen dieselben Regeln wie abo/angabe.php."""
    if not (isinstance(feld, str) and isinstance(wert, str) and isinstance(ort, str)):
        return False
    if bool(ort) != (feld == "parkgebuehr") or (ort and not ORT.fullmatch(ort)):
        return False
    if feld in AUSWAHL:
        return wert in AUSWAHL[feld]
    zahl = float(wert) if ZAHL.fullmatch(wert) else None
    if feld == "laenge_km":
        return zahl is not None and 0 < zahl <= LAENGE_MAX
    return feld in BETRAG and (wert in BETRAG_LOS or (zahl is not None and 0 < zahl <= BETRAG_MAX))


def _betrag(wert: str, einheit: str) -> str:
    if wert == "kostenlos":
        return "kostenlos"
    if wert == "kostet":
        return "kostenpflichtig, Betrag unbekannt"
    return f"{wert.removesuffix('.00').replace('.', ',')} {einheit} pro Tag"


def _park_offen(p: dict) -> bool:
    text = p.get("gebuehr_text")
    return p.get("lat") is not None and p.get("gebuehr_eur_tag") is None and (
        text in UNBEKANNT or bool(OSM_OHNE_BETRAG.fullmatch(text)))


def _kostet_laut_quelle(p: dict) -> bool:
    """OpenStreetMap sagt "kostenpflichtig" ohne Betrag: offen ist nur noch der Betrag, "kostenlos" gilt hier nicht."""
    return bool(p.get("gebuehr_text"))


def _gebuehr_offen(gebuehr: dict) -> bool:
    return gebuehr.get("eur") is None and not gebuehr.get("text")


def _datum(a) -> str:
    return a.bestaetigt_at.date().isoformat()


def fuelle(d: dict, angaben: list, land: str | None = None, felder: tuple = FELDER) -> None:
    """Setzt bestaetigte Angaben in die Luecken einer Loipe. `angaben` sind die Zeilen ihres Gebiets, aelteste zuerst."""
    for a in reversed(angaben):  # die juengste Bestaetigung gilt
        if a.feld not in felder or a.feld == "loipengebuehr":
            continue
        if a.feld == "parkgebuehr":
            lat, lon = map(float, a.ort.split(","))
            for p in d.get("parken") or []:
                if _park_offen(p) and not (a.wert in BETRAG_LOS and _kostet_laut_quelle(p)) and km((p["lat"], p["lon"]), (lat, lon)) <= LAGE_TOLERANZ_KM:
                    p["gebuehr_text"] = f"{_betrag(a.wert, waehrung(land))} ({HINWEIS})"
                    p["gebuehr_von"] = {"art": "besucher", "geprueft_am": _datum(a)}
        elif a.ziel == f"l:{d['id']}" and d.get(a.feld) in UNBEKANNT and not (
                d.get("loipennetz") and a.feld in ("schwierigkeit", "rundkurs")):
            d[a.feld] = float(a.wert) if a.feld == "laenge_km" else {"ja": True, "nein": False}.get(a.wert, a.wert)
            d["kern_von"] = {**(d.get("kern_von") or {}), a.feld: {"herkunft": "besucher", "geprueft_am": _datum(a)}}
            d["felder_von"] = {**(d.get("felder_von") or {}), a.feld: {"art": "besucher", "geprueft_am": _datum(a)}}


def loipengebuehr(gebuehr: dict, angaben: list, land: str | None = None) -> dict:
    """Loipengebuehr des Gebiets, bei einer Luecke aus der juengsten bestaetigten Angabe."""
    a = next((x for x in reversed(angaben) if x.feld == "loipengebuehr"), None)
    if a is None or not _gebuehr_offen(gebuehr):
        return gebuehr
    zahl = float(a.wert) if ZAHL.fullmatch(a.wert) else None
    euro = 0 if a.wert == "kostenlos" else zahl if waehrung(land) == "€" else None
    return {"eur": euro, "text": f"{HINWEIS}, nicht vom Betreiber der Loipen bestätigt.", "url": None, "geprueft_am": _datum(a), "art": "besucher",
            "wort": "nein" if a.wert == "kostenlos" else "ja", "kurz": _betrag(a.wert, waehrung(land))}


def fragen(regionen: dict, ziele: dict) -> dict[str, str]:
    """Traegt in jede Loipe ein, wonach die Seite fragt, und gibt die Liste fuer den Webspace zurueck:
    "l:<id>|<feld>|<ort>" -> "<Einheit>|<Name des Parkplatzes>". ziele: nur diese Loipen (B30, wie Abo und Meldungen)."""
    aus: dict[str, str] = {}
    for reg in regionen.values():
        einheit = waehrung(reg["region"]["land"])
        for g in reg["gebiete"]:
            for l in g["loipen"]:
                ziel = f"l:{l['id']}"
                if ziel not in ziele:
                    continue
                offen = [f for f in (*AUSWAHL, "laenge_km") if l.get(f) in UNBEKANNT
                         and not (l.get("loipennetz") and f in ("schwierigkeit", "rundkurs"))]
                if _gebuehr_offen(g["loipengebuehr"]):
                    offen.append("loipengebuehr")
                for f in offen:
                    aus[f"{ziel}|{f}|"] = einheit + "|"
                if offen:
                    l["fragen"] = offen
                for p in l.get("parken") or []:
                    if _park_offen(p):
                        p["frage"] = ort_von(p)
                        if _kostet_laut_quelle(p):
                            p["frage_betrag"] = True  # die App fragt nur noch nach dem Betrag
                        aus[f"{ziel}|parkgebuehr|{p['frage']}"] = f"{einheit}|{p.get('name') or 'Parkplatz'}"
    return aus


def kennzeichne_technik(d: dict) -> None:
    """Klassisch und Skating werden aus der Technik abgeleitet: Kam sie von einem Besucher, steht das auch dort."""
    if ((d.get("felder_von") or {}).get("technik") or {}).get("art") != "besucher":
        return
    for feld in ("status_klassisch", "status_skating"):
        text = (d.get("abgeleitet") or {}).get(feld)
        if text and "Technik" in text:
            d["abgeleitet"][feld] = f"{text}, {HINWEIS}"
