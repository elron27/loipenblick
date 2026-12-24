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
            "berechnet": "aus dem Höhenmodell berechnet", "besucher": "Angabe eines Besuchers"}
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


def kacheln(l: dict, g: dict | None = None) -> list[dict]:
    """Die sieben Kacheln unter dem Namen, Texte wie in der App. Die Technik zeigt nur die Ableitung in Klassisch/Skating,
    die Loipengebuehr steht als eigenes Band (gebuehr_info)."""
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


IK = {
    "auto": '<path d="M5 16l1.6-5.2A2 2 0 0 1 8.5 9.4h7a2 2 0 0 1 1.9 1.4L19 16"/><rect x="3" y="16" width="18" height="4" rx="1.5"/><circle cx="7.5" cy="18" r=".6"/><circle cx="16.5" cy="18" r=".6"/>',
    "bus": '<rect x="4" y="4" width="16" height="13" rx="2.5"/><path d="M4 11h16M7 20v-3M17 20v-3"/><circle cx="8" cy="14" r=".6"/><circle cx="16" cy="14" r=".6"/>',
    "park": '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M10 16V8h3a2.5 2.5 0 0 1 0 5h-3"/>',
    "ski": '<path d="M4 19l15-6M5 15l15-6"/><circle cx="16.5" cy="5" r="1.4"/>',
    "schule": '<path d="M3 9l9-4 9 4-9 4-9-4z"/><path d="M7 11.5V16c3 2 7 2 10 0v-4.5"/>',
    "nav": '<path d="M12 3l7 17-7-4-7 4z"/>',
    "fahrplan": '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "web": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c3 3.4 3 13.6 0 17M12 3.5c-3 3.4-3 13.6 0 17"/>',
    "vig": '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M8 9h8M8 12h8M8 15h4"/>',
}


def ik(name: str) -> str:
    return ('<svg class="ik" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IK[name]}</svg>')


def gebuehr_info(g: dict) -> dict:
    """Loipengebuehr wie gebuehrInfo in app.js: wort ja/nein/unbekannt (eur 0 = nein, > 0 = ja, None = unbekannt, D8),
    kurz mit Betrag, text/url/geprueft fuer 'Details'."""
    gb = g.get("loipengebuehr") or {}
    e = gb.get("eur")
    return {"wort": gb.get("wort") or ("unbekannt" if e is None else "nein" if e == 0 else "ja"),
            "kurz": gb.get("kurz") or ("" if e is None else "kostenlos" if e == 0 else f"{zahl(e, 2 if e % 1 else 0)} € pro Tag"),
            "text": gb.get("text") or "", "url": gb.get("url") or "",
            "geprueft": datum(gb["geprueft_am"]) if gb.get("geprueft_am") else "",
            "paesse": [{**x, "geprueft": datum(x["geprueft_am"])} for x in g.get("langlaufpaesse") or []]}


def anreise(l: dict, g: dict) -> dict:
    """Anreise wie anreiseHtml in app.js, gegliedert in Auto, Bus und Bahn, Ausruestung.

    Jede Zeile: {icon, titel, text, knoepfe: [(url, text, icon)]}. Die Loipengebuehr steht nicht mehr hier,
    sondern als Kachel oben (kacheln mit Gebiet)."""
    nav = lambda lat, lon: f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"
    oev = lambda lat, lon: nav(lat, lon) + "&travelmode=transit"
    auto = []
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
        auto.append({"icon": "park", "titel": x.get("name"), "text": " · ".join(teile),
                     "knoepfe": [(nav(x["lat"], x["lon"]), "Navigation", "nav")] if x.get("lat") is not None else []})
    if not p:
        auto.append({"icon": "park", "titel": "Parkplatz", "text": "noch keiner bekannt", "knoepfe": []})
        if l.get("lat") is not None:
            auto.append({"icon": "nav", "titel": "Start der Loipe", "text": None, "knoepfe": [(nav(l["lat"], l["lon"]), "Navigation", "nav")]})
    pg = g.get("parken_gebiet")
    if pg and pg.get("text"):
        auto.append({"icon": "park", "titel": "Parken im Gebiet", "text": pg["text"],
                     "knoepfe": [(pg["url"], "Quelle", "web")] if pg.get("url") else []})
    if g.get("grenzinfo"):
        auto.append({"icon": "vig", "titel": "Vignette", "text": g["grenzinfo"], "knoepfe": []})
    oev_z = []
    hs = (g.get("haltestellen") or [])[:2]
    for s in hs:
        t = f"Haltestelle ({s.get('art') or 'ÖPNV'})" + (f" · {s['fuss_min']} min zu Fuß zur Loipe" if s.get("fuss_min") is not None else "") \
            + (" · laut OpenStreetMap" if s.get("herkunft") == "osm" else "")
        oev_z.append({"icon": "bus", "titel": s["name"], "text": t, "knoepfe": [(oev(s["lat"], s["lon"]), "Fahrplan", "fahrplan")]})
    if not hs:
        oev_z.append({"icon": "bus", "titel": "Haltestelle", "text": "keine bekannt", "knoepfe": []})
    ausr = []
    vl = (g.get("verleih") or [])[:2]
    for v in vl:
        t = []
        if v.get("fuss_min") is not None:
            t.append(f"{v['fuss_min']} min zu Fuß")
        if v.get("auto_min") is not None:
            t.append(f"{v['auto_min']} min mit dem Auto")
        if v.get("verleih_bestaetigt") is False:
            t.append("Skigeschäft, Verleih nicht bestätigt")
        if v.get("herkunft") == "osm":
            t.append("laut OpenStreetMap")
        k = []
        if v.get("url"):
            k.append((v["url"], "OpenStreetMap" if "openstreetmap.org/" in v["url"] else "Website", "web"))
        if v.get("lat") is not None:
            k.append((nav(v["lat"], v["lon"]), "Navigation", "nav"))
        ausr.append({"icon": "schule" if "schule" in v["name"].lower() else "ski", "titel": v["name"],
                     "text": "Skiverleih" + (" · " + " · ".join(t) if t else ""), "knoepfe": k})
    if p:
        n0 = p[0].get("name") or ""
        kurz_auto = n0 if n0.lower().startswith("parkplatz") else f"Parkplatz {n0}"
        m = p[0].get("entfernung_m")
        if m is not None:
            kurz_auto += ", " + ("am Start" if m < 50 else f"{round(m)} m" if m < 1000 else f"{zahl(m / 1000)} km")
    else:
        kurz_auto = "Parkplatz: noch keiner bekannt"
    kurz_oev = "Bus: " + ", ".join(s["name"] for s in hs) if hs else "Haltestelle: keine bekannt"
    return {"auto": auto, "oev": oev_z, "ausruestung": ausr, "anz_auto": len(p) or (1 if l.get("lat") is not None else 0),
            "anz_oev": len(hs), "anz_ausr": len(vl), "kurz_auto": kurz_auto, "kurz_oev": kurz_oev}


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
