"""Gemeinsame Anzeige einer Loipe fuer die App (app.js, zeichneLoipe) und die statische Seite (loipe.html.j2).

Die App baut ihre Ansicht im Browser, die statische Seite im Generator. Damit beide dieselben Felder und
Begriffe zeigen, steht die Wortwahl hier an einer Stelle; die statische Seite rendert nur diese Werte, und
tests/test_loipenansicht.py prueft, dass app.js dieselben Beschriftungen benutzt. Aendert sich ein Begriff,
wird er in beiden Dateien geaendert.
"""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

BERLIN = ZoneInfo("Europe/Berlin")
WORT = {"offen": "Offen", "eingeschraenkt": "Eingeschränkt", "geschlossen": "Geschlossen", "unbekannt": "Unbekannt",
        "nicht_angeboten": "Nicht angeboten"}
# Symbole im Status-Chip (wie SYM in app.js)
SYMBOL = {
    "offen": '<path d="M20 6 9 17l-5-5"/>',
    "eingeschraenkt": '<path d="M12 8v5M12 17h.01"/><circle cx="12" cy="12" r="9"/>',
    "geschlossen": '<path d="M18 6 6 18M6 6l12 12"/>',
    "unbekannt": '<path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/>',
}
TECHNIK = {"klassisch": "klassisch", "skating": "Skating", "beides": "klassisch und Skating"}
HERKUNFT = {"quelle": "laut Quelle", "hand": "von Hand recherchiert", "osm": "laut OpenStreetMap",
            "berechnet": "aus dem Höhenmodell berechnet"}
# Kennfelder der Kachelzeile "Länge ... Flutlicht" in der Reihenfolge der App
KERN_FELDER = ("laenge_km", "gespurt_km", "status_klassisch", "status_skating", "schwierigkeit", "technik",
               "rundkurs", "nachtloipe")
HIST_ZEICHEN = {"offen": "✓", "eingeschraenkt": "!", "geschlossen": "✕", "unbekannt": "?"}
HIST_FARBE = {"offen": "ok", "eingeschraenkt": "mid", "geschlossen": "bad", "unbekannt": "unk"}


def zahl(x, n: int = 1) -> str:
    return "unbekannt" if x is None else f"{float(x):.{n}f}".replace(".", ",")


def datum(iso: str | None) -> str:
    """Wie datum() in app.js: nur Tag bei reinem Datum, sonst mit Uhrzeit (Berliner Zeit)."""
    if not iso:
        return "unbekannt"
    if len(iso) <= 10:
        return date.fromisoformat(iso).strftime("%d.%m.%Y")
    return datetime.fromisoformat(iso).astimezone(BERLIN).strftime("%d.%m.%Y, %H:%M Uhr")


def tag(iso: str | None) -> str:
    """Nur der Tag: die statische Seite nennt keine Uhrzeit, damit sie sich nicht bei jedem Lauf aendert (B17 AK 9)."""
    return datum(iso[:10]) if iso else "noch nie"


def _von(l: dict, feld: str) -> str | None:
    """kernVon/keineAngabe/abg aus app.js: Herkunft oder 'Quelle nennt keine Angabe' unter dem Wert."""
    v = (l.get("kern_von") or {}).get(feld)
    k = (l.get("keine_angabe") or {}).get(feld)
    if not v and k:
        return f"Quelle nennt keine Angabe, geprüft am {datum(k['geprueft_am'])}"
    if v and (v.get("hinweis") or HERKUNFT.get(v.get("herkunft"))):
        return v.get("hinweis") or HERKUNFT[v["herkunft"]]
    return None


def _abgeleitet(l: dict, feld: str) -> str | None:
    return (l.get("abgeleitet") or {}).get(feld)


def kacheln(l: dict) -> list[dict]:
    """Die acht Kacheln unter dem Namen, Beschriftungen und Ersatztexte wie in der App."""
    netz = "Netz aus mehreren Loipen" if l.get("loipennetz") else "keine Angabe"
    k = []

    def add(name, wert, *notizen):
        k.append({"name": name, "wert": wert, "notizen": [n for n in notizen if n]})

    add("Länge", "Länge unbekannt" if l.get("laenge_km") is None else f"{zahl(l['laenge_km'])} km",
        f"laut {l['laenge_von']}" if l.get("laenge_von") else None, _abgeleitet(l, "laenge_km"), _von(l, "laenge_km"))
    add("Gespurt", f"{zahl(l['gespurt_km'])} km" if l.get("gespurt_km") is not None
        else f"{zahl(l['gespurt_geschaetzt_km'])} km" if l.get("gespurt_geschaetzt_km") is not None
        else "keine Angabe der Quelle", _abgeleitet(l, "gespurt_km"))
    add("Klassisch", WORT[l["status_klassisch"]] if l.get("status_klassisch") else "keine Angabe",
        _abgeleitet(l, "status_klassisch"))
    add("Skating", WORT[l["status_skating"]] if l.get("status_skating") else "keine Angabe",
        _abgeleitet(l, "status_skating"))
    add("Schwierigkeit", netz if l.get("schwierigkeit") in (None, "unbekannt") else l["schwierigkeit"],
        _abgeleitet(l, "schwierigkeit"), _von(l, "schwierigkeit"))
    add("Technik", "keine Angabe" if l.get("technik") in (None, "unbekannt") else TECHNIK.get(l["technik"], l["technik"]),
        _abgeleitet(l, "technik"), _von(l, "technik"))
    add("Rundkurs", netz if l.get("rundkurs") is None else "ja" if l["rundkurs"] else "nein",
        _abgeleitet(l, "rundkurs"), _von(l, "rundkurs"))
    add("Flutlicht", "keine Angabe" if l.get("nachtloipe") is None else "ja" if l["nachtloipe"] else "nein",
        _abgeleitet(l, "nachtloipe"), _von(l, "nachtloipe"))
    return k


def hinweis(l: dict) -> dict | None:
    """Hinweis des Betreibers (oder der Quelle, wenn kein aktueller Zustand vorliegt)."""
    if not (l.get("hinweis") or l.get("sperrgrund")):
        return None
    text = ". ".join(t for t in (f"gesperrt wegen {l['sperrgrund']}" if l.get("sperrgrund") else "", l.get("hinweis") or "") if t)
    return {"titel": l.get("hinweis_titel") or "Hinweis des Betreibers", "text": text}


def _dauer(min_: int) -> str:
    return f"{min_ // 60} h {min_ % 60} min".replace(" 0 min", "") if min_ >= 60 else f"{min_} min"


def details(l: dict, merkmale: dict[str, str]) -> dict | None:
    """'Strecke und Merkmale' wie detailsHtml in app.js."""
    d = l.get("details") or {}
    kv = []
    if d.get("hoehenmeter") is not None:
        kv.append(("Höhenmeter", f"{zahl(d['hoehenmeter'], 0)} m"))
    if d.get("hoechster_punkt_m") is not None:
        kv.append(("Höchster Punkt", f"{zahl(d['hoechster_punkt_m'], 0)} m"))
    if d.get("tiefster_punkt_m") is not None:
        kv.append(("Tiefster Punkt", f"{zahl(d['tiefster_punkt_m'], 0)} m"))
    if d.get("dauer_min"):
        kv.append(("Dauer", _dauer(int(d["dauer_min"]))))
    if d.get("kondition"):
        kv.append(("Kondition", f"{d['kondition']} von 6"))
    if d.get("technik_note"):
        kv.append(("Technik", f"{d['technik_note']} von 6"))
    m = [merkmale.get(x, x) for x in d.get("merkmale") or []]
    einstiege = d.get("einstiege") or []
    if not (kv or m or einstiege or d.get("loipengebiet")):
        return None
    herkunft = []
    for f in ("hoehenmeter", "hoechster_punkt_m", "tiefster_punkt_m", "dauer_min", "kondition", "technik_note", "merkmale"):
        h = (d.get("herkunft") or {}).get(f)
        if not h:
            continue
        t = HERKUNFT.get(h.get("herkunft"), h.get("herkunft")) + (f", Stand {datum(h['geprueft_am'])}" if h.get("geprueft_am") else "")
        if t not in [x[0] for x in herkunft]:
            herkunft.append((t, h.get("url")))
    return {"kv": kv, "merkmale": m, "keine_hunde": d.get("hund_erlaubt") is False, "gebiet": d.get("loipengebiet"),
            "einstiege": einstiege, "herkunft": herkunft}


def anreise(l: dict, g: dict) -> list[dict]:
    """Eintraege der Anreise wie anreiseHtml in app.js: {titel, text, link, link_text}."""
    nav = lambda lat, lon: f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"
    oev = lambda lat, lon: nav(lat, lon) + "&travelmode=transit"
    e = []
    p = l.get("parken") or []
    for x in p:
        gebuehr = x.get("gebuehr_text") or (f"{zahl(x['gebuehr_eur_tag'], 2)} € pro Tag" if x.get("gebuehr_eur_tag") is not None
                  else f"Quelle nennt keine Gebühr, geprüft am {datum(l['keine_angabe']['parkgebuehr']['geprueft_am'])}"
                  if (l.get("keine_angabe") or {}).get("parkgebuehr") else "unbekannt")
        teile = [f"Gebühr: {gebuehr}"]
        m = x.get("entfernung_m")
        if m is not None:
            teile.append(("am Loipenstart" if m < 50 else f"{round(m)} m" if m < 1000 else f"{zahl(m / 1000)} km") + " vom Loipenstart")
        if x.get("geschaetzt"):
            teile.append("Lage ungefähr (Loipenstart)")
        if x.get("im_gebiet"):
            teile.append("im Gebiet" + (f", {x['fuss_min']} min zu Fuß zu den Loipen" if x.get("fuss_min") is not None else ""))
        if x.get("quelle") == "OpenStreetMap":
            teile.append("laut OpenStreetMap, nicht von der Loipenquelle bestätigt")
        e.append({"titel": x.get("name"), "text": " · ".join(teile), "link": nav(x["lat"], x["lon"]) if x.get("lat") is not None else None,
                  "link_text": "Navigation"})
    if not p:
        e.append({"titel": None, "text": None, "kurz": "Parkplatz", "wert": "noch keiner bekannt"})
        if l.get("lat") is not None:
            e.append({"titel": "Start der Loipe", "text": None, "link": nav(l["lat"], l["lon"]), "link_text": "Navigation"})
    pg = g.get("parken_gebiet")
    if pg and pg.get("text"):
        e.append({"titel": "Parken im Gebiet", "text": pg["text"], "link": pg.get("url"), "link_text": "Quelle"})
    if g.get("grenzinfo"):
        e.append({"titel": None, "text": None, "kurz": "Vignette", "wert": g["grenzinfo"]})
    gb = g.get("loipengebuehr") or {}
    e.append({"titel": None, "text": None, "kurz": "Loipengebühr",
              "wert": gb.get("text") or (f"{zahl(gb['eur'], 2)} €" if gb.get("eur") is not None else "Gebühr unbekannt")})
    for s in (g.get("haltestellen") or [])[:2]:
        t = f"Haltestelle ({s.get('art') or 'ÖPNV'})" + (f" · {s['fuss_min']} min zu Fuß zur Loipe" if s.get("fuss_min") is not None else "") \
            + (" · laut OpenStreetMap" if s.get("herkunft") == "osm" else "")
        e.append({"titel": s["name"], "text": t, "link": oev(s["lat"], s["lon"]), "link_text": "Fahrplan"})
    for v in (g.get("verleih") or [])[:2]:
        t = []
        if v.get("fuss_min") is not None:
            t.append(f"{v['fuss_min']} min zu Fuß")
        if v.get("auto_min") is not None:
            t.append(f"{v['auto_min']} min mit dem Auto")
        if v.get("verleih_bestaetigt") is False:
            t.append("Skigeschäft, Verleih nicht bestätigt")
        if v.get("herkunft") == "osm":
            t.append("laut OpenStreetMap")
        link = (v["url"], "Website") if v.get("url") else (nav(v["lat"], v["lon"]), "Navigation") if v.get("lat") is not None else (None, None)
        e.append({"titel": v["name"], "text": "Skiverleih" + (" · " + " · ".join(t) if t else ""), "link": link[0], "link_text": link[1]})
    return e


def historie(l: dict) -> list[dict]:
    out = []
    for t in l.get("historie") or []:
        s = t.get("status")
        out.append({"zeichen": HIST_ZEICHEN[s] if s else "·", "farbe": HIST_FARBE[s] if s else None,
                    "titel": f"{t['tag']}: {WORT[s] if s else 'noch keine Daten'}"})
    return out


def quelle_stand(l: dict) -> list[tuple[str, str]]:
    stand = ("Quelle meldet keinen Zustand" if l.get("ohne_zustand") else datum(l["quelle_stand"]) if l.get("quelle_stand")
             else "Quelle nennt nur den Status, kein Präparierdatum" if l.get("ohne_datum") else "nicht angegeben")
    return [("Stand laut Quelle", stand), ("Zuletzt von uns geprüft", tag(l.get("abgerufen")))]
