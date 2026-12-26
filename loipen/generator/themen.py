"""Themenseiten /themen/<thema>/ (B17): Loipen ueber alle Gebiete hinweg nach einer Frage sortiert.

Jede Seite beginnt mit einer Winterlandschaft (config/landschaften.yaml), dann folgen Kapitel mit einem Befund, ein
kurzer eigener Text und Listen aus den Tagesdaten. Ein Thema ohne Treffer erzeugt keine Seite, und Gebiete unter
nur_test kommen nicht vor. Neue Themen: Funktion schreiben und in THEMEN eintragen."""

from __future__ import annotations

import re
from datetime import date
from functools import partial
from typing import Callable, NamedTuple
from urllib.parse import urlsplit

LAND = {"DE": "Deutschland", "AT": "Österreich", "IT": "Italien", "CH": "Schweiz", "LI": "Liechtenstein"}
BEFAHRBAR = ("offen", "eingeschraenkt")
MIN_SCHNEETAGE = 60  # "schneesicher": mindestens die halbe Saison (121 Tage von Dezember bis Maerz)
OSM_HOSTS = {"openstreetmap.org", "www.openstreetmap.org"}
PARKEN_NAH_M = 500  # Parkplaetze aus OpenStreetMap zaehlen nur so nah an der Loipe
# kostenlos ohne Haken; "1 Stunde kostenlos, dann ..." oder "mit Skipass kostenlos" zaehlt nicht
FREI = re.compile(r"(kostenlos|kostenfrei|gebührenfrei|im Winter kostenlos|bei Skibetrieb kostenlos)\b", re.IGNORECASE)
DIENST = {"dwd": ("Deutscher Wetterdienst", "https://www.dwd.de"),
          "geosphere": ("GeoSphere Austria (CC BY 4.0)", "https://data.hub.geosphere.at"),
          "slf": ("WSL-Institut für Schnee- und Lawinenforschung SLF (CC BY 4.0)", "https://www.slf.ch")}


WOCHENTAGE = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
WOCHENTAGE_LANG = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
ABEND = (16, 22)  # Stunden, die der Balken der Beleuchtungszeiten zeigt
WINTERTAGE = 121  # Dezember bis Maerz
HIMMEL = ("Norden", "Nordosten", "Osten", "Südosten", "Süden", "Südwesten", "Westen", "Nordwesten")


def _gebiete(daten: dict) -> list[tuple[dict, dict]]:
    """Gebiete mit ihren Loipen, ohne die ohne Status (P103): Themenseiten zaehlen und empfehlen nur, was gemeldet wird."""
    aus = ((r["region"], {**g, "loipen": [l for l in g["loipen"] if not l.get("ohne_status")]})
           for r in daten["regionen"].values() for g in r["gebiete"] if not g.get("nur_test"))
    return [(region, g) for region, g in aus if g["loipen"]]


def _offen(loipen: list[dict]) -> int:
    return sum(1 for l in loipen if l["status"] in BEFAHRBAR)


def _stand(loipen: list[dict]) -> str:
    """Zustand eines Gebiets in einem Satz. "0 von 5 offen" waere bei fuenf Loipen ohne Meldung falsch gelesen worden
    (26.12.2026): ohne Meldung, geschlossen und offen werden getrennt genannt."""
    n, o = len(loipen), _offen(loipen)
    zu = sum(1 for l in loipen if l["status"] == "geschlossen")
    ohne = n - o - zu
    if o:
        return f"{o} von {n} offen" + (f", {ohne} ohne Meldung" if ohne else "")
    if zu == n:
        return "alle geschlossen" if n > 1 else "geschlossen"
    if zu == 0:
        return "ohne Meldung" if n == 1 else f"alle {n} ohne Meldung"
    return f"{zu} von {n} geschlossen, {ohne} ohne Meldung"


def _land(region: dict) -> str:
    return region.get("bundesland") or LAND.get(region["land"], region["land"])


def _quellen(loipen: list[dict]) -> list[dict]:
    """B31: jede Quelle einmal, mit Link."""
    aus: dict[str, dict] = {}
    for l in loipen:
        aus.setdefault(l["quelle"]["name"], {"name": l["quelle"]["name"], "url": l["quelle"].get("url")})
    return [aus[n] for n in sorted(aus)]


def _beleuchtet(l: dict) -> bool:
    """Flutlicht laut Quelle; eine Angabe von Besuchern zaehlt hier nicht (M14 AK 4)."""
    return bool(l.get("nachtloipe")) and ((l.get("felder_von") or {}).get("nachtloipe") or {}).get("art") != "besucher"


def _gebiet(daten: dict, slug: str) -> dict | None:
    return next((g for _, g in _gebiete(daten) if g["slug"] == slug), None)


def _m(meter: int) -> str:
    return f"{meter:,}".replace(",", ".") + " m"


def leuchtzeit(text: str) -> tuple[set[int], float | None, float | None]:
    """"Di und Do 17:30 bis 21 Uhr" -> ({1, 3}, 17.5, 21.0). Was der Betreiber nicht nennt, bleibt leer oder None."""
    spanne = re.match(rf"({'|'.join(WOCHENTAGE)}) bis ({'|'.join(WOCHENTAGE)})\b", text)
    if "täglich" in text:
        tage = set(range(7))
    elif spanne:
        tage = set(range(WOCHENTAGE.index(spanne[1]), WOCHENTAGE.index(spanne[2]) + 1))
    else:
        tage = {i for i, t in enumerate(WOCHENTAGE) if re.search(rf"\b{t}\b", text)}
    uhr = r"(\d{1,2})(?:[:.](\d\d))?"
    stunde = lambda m: int(m[1]) + int(m[2] or 0) / 60 if m else None  # noqa: E731
    von = re.search(uhr + r"(?: Uhr)? bis\b", text) or re.search(r"\bab (?:ca\. )?" + uhr, text)
    return tage, stunde(von), stunde(re.search(r"\bbis (?:ca\. )?" + uhr, text))


def _uhr(stunde: float) -> str:
    h, m = divmod(round(stunde * 60), 60)
    return f"{h}:{m:02d} Uhr" if m else f"{h} Uhr"


def _heute_beleuchtet(zeiten: list[dict], offene: dict[str, str], heute: date) -> list[dict]:
    """Eine Zeile je Gebiet, dessen Flutlichtplan den heutigen Wochentag nennt. Der Balken zeigt die Uhrzeit, blass ohne
    offene Flutlichtloipe. offene: Gebiet -> "1 von 2 offen", nur mit mindestens einer befahrbaren Flutlichtloipe."""
    aus: dict[str, dict] = {}
    for z in zeiten:
        tage, von, bis = leuchtzeit(z["rechts"])
        if heute.weekday() not in tage:
            continue
        e = aus.setdefault(z["slug"], {"slug": z["slug"], "name": z["name"], "plan": [], "von": [], "bis": []})
        e["plan"].append(f"{z['klein']}: {z['rechts']}")
        e["von"] += [von] if von else []
        e["bis"] += [bis] if bis else []
    zeilen = []
    for e in aus.values():
        von, bis = min(e["von"], default=None), max(e["bis"], default=None)
        anteil = lambda h: round(min(max((h - ABEND[0]) / (ABEND[1] - ABEND[0]), 0), 1) * 100)  # noqa: E731
        zeilen.append({"slug": e["slug"], "name": e["name"], "klein": " · ".join(e["plan"]),
                       "rechts": f"bis {_uhr(bis)}" if bis else f"ab {_uhr(von)}" if von else "ohne Uhrzeit",
                       "befahrbar": offene.get(e["slug"], "nicht offen gemeldet"), "brennt": e["slug"] in offene,
                       "balken": {"von": anteil(von or ABEND[0]), "bis": anteil(bis or ABEND[1]),
                                  "blass": e["slug"] not in offene}})
    return sorted(zeilen, key=lambda z: (not z["brennt"], z["name"]))


def nachtloipen(daten: dict, schneetage: dict, heute: date | None = None) -> dict | None:
    zeiten, je_land, alle, offene = [], {}, [], {}
    for region, g in _gebiete(daten):
        treffer = [l for l in g["loipen"] if _beleuchtet(l)]
        if _offen(treffer):
            offene[g["slug"]] = f"{_offen(treffer)} von {len(treffer)} offen"
        for b in g.get("beleuchtet") or []:
            if b.get("zeiten"):
                zeiten.append({"slug": g["slug"], "name": g["name"], "klein": b["name"], "rechts": b["zeiten"]})
        alle += treffer
        je_land.setdefault(_land(region), []).extend({"id": l["id"], "gebiet": g["name"], "l": l} for l in treffer)
    if not alle:
        return None
    gruppen = []
    abend = _heute_beleuchtet(zeiten, offene, heute) if heute else []
    brennt = sum(z["brennt"] for z in abend)  # Schlagzeile nur mit Orten, an denen man heute wirklich laufen kann
    if abend:
        gruppen.append({"titel": "Heute Abend", "eintraege": abend,
                        "text": f"Orte, deren Flutlichtplan den heutigen {WOCHENTAGE_LANG[heute.weekday()]} nennt. Der Balken "
                                f"reicht von {ABEND[0]} bis {ABEND[1]} Uhr. Nennt der Betreiber keinen Beginn, fängt er links "
                                "an. Blasse Balken: Dort ist gerade keine Flutlichtloipe als befahrbar gemeldet."})
    if zeiten:
        gruppen.append({"titel": "Alle Beleuchtungszeiten" if abend else "Beleuchtungszeiten",
                        "eintraege": sorted(zeiten, key=lambda e: e["name"]),
                        "text": "Diese Zeiten haben wir bei den Betreibern nachgelesen. Sie können sich "
                                "je nach Schneelage ändern, also vor der Abfahrt kurz beim Betreiber nachsehen."})
    for land, eintraege in sorted(je_land.items(), key=lambda x: (-len(x[1]), x[0])):
        if eintraege:
            eintraege.sort(key=lambda e: (e["l"]["status"] not in BEFAHRBAR, e["gebiet"], e["l"]["name"]))
            gruppen.append({"titel": land, "eintraege": eintraege, "klappbar": True,
                            "offen": _offen([e["l"] for e in eintraege])})
    kapitel = []
    seefeld = _gebiet(daten, "seefeld")
    plan = next((b["zeiten"] for b in (seefeld or {}).get("beleuchtet") or [] if b.get("zeiten")), None)
    if plan and leuchtzeit(plan)[2]:
        licht = [l for l in seefeld["loipen"] if _beleuchtet(l)]
        kapitel.append({"bild": "seefeld", "zahl": f"bis {_uhr(leuchtzeit(plan)[2])}", "titel": seefeld["name"],
                        "slug": "seefeld",
                        "text": f"Der Betreiber nennt {plan} als Flutlichtzeit. Das warme Licht im Bild folgt den Loipen, die "
                                "er als beleuchtet angibt.",
                        "fein": f"{_offen(licht)} von {len(licht)} Flutlichtloipen gerade als befahrbar gemeldet."})
    return {
        "titel": "Nachtloipen mit Flutlicht: Zeiten und Zustand heute",
        "h1": (f"Nachtloipen: Heute brennt an {brennt}\u00a0Orten Licht" if brennt > 1 else "Nachtloipen mit Flutlicht"),
        "kurz": f"heute Abend an {brennt} Orten" if brennt > 1 else f"{len(alle)} beleuchtete Loipen",
        "kapitel": kapitel,
        "beschreibung": (f"{len(alle)} beleuchtete Loipen in Bayern, Tirol, dem Schwarzwald und der Schweiz mit "
                         "Zustand, Länge und Beleuchtungszeiten. Täglich aktualisiert."),
        "absaetze": [
            f"{len(alle)} Loipen auf Loipenblick sind beleuchtet, {_offen(alle)} davon sind gerade als befahrbar gemeldet.",
            "Die meisten sind kurze Runden von ein bis fünf Kilometern am Ortsrand oder am Langlaufstadion, gedacht für "
            "die Stunde nach der Arbeit. Viele Orte schalten das Licht nur an bestimmten Wochentagen ein und "
            "spätestens gegen 21 oder 22 Uhr wieder aus.",
        ],
        "gruppen": gruppen, "klapptitel": "Alle beleuchteten Loipen", "quellen": _quellen(alle),
        "gebiete": {g["slug"] for _, g in _gebiete(daten) if any(_beleuchtet(l) for l in g["loipen"])},
    }


def _anteil(tage: int) -> int:
    return round(min(tage / WINTERTAGE, 1) * 100)


def schneesicher(daten: dict, schneetage: dict, heute: date | None = None) -> dict | None:
    messung = schneetage.get("gebiete") or {}
    je_land: dict[str, list] = {}
    dienste, slugs = [], set()
    for region, g in _gebiete(daten):
        s = messung.get(g["slug"])
        if not s or s["tage"] < MIN_SCHNEETAGE:
            continue
        slugs.add(g["slug"])
        if s["dienst"] not in dienste:
            dienste.append(s["dienst"])
        je_land.setdefault(region["land"], []).append({
            "slug": g["slug"], "name": g["name"], "tage": s["tage"],
            "klein": (f"Station {s['station']}, {_m(s['hoehe_m'])} · schwächster Winter {s['min']} Tage"),
            "balken": {"von": _anteil(s["min"]), "bis": _anteil(s["max"]), "punkt": _anteil(s["tage"])},
            "rechts": f"{s['tage']} Tage", "befahrbar": _stand(g["loipen"])})
    if not je_land:
        return None
    gruppen = [{"titel": LAND.get(land, land), "eintraege": sorted(je_land[land], key=lambda e: (-e["tage"], e["name"]))}
               for land in ("DE", "AT", "IT", "CH", "LI") if land in je_land]
    anzahl = sum(len(x) for x in je_land.values())
    gruppen[0]["text"] = ("Der Punkt im Balken ist der Durchschnitt. Der Balken reicht vom schwächsten bis zum besten der "
                          "ausgewerteten Winter.")
    kapitel = []
    if "obergoms" in slugs:
        s, g = messung["obergoms"], _gebiet(daten, "obergoms")
        kapitel.append({"bild": "obergoms", "zahl": f"{s['tage']} Tage", "titel": "Obergoms", "slug": "obergoms",
                        "text": f"Von {WINTERTAGE} Wintertagen liegen hier im Schnitt an {s['tage']} mindestens 15 cm. Selbst "
                                f"im schwächsten Winter waren es {s['min']}.",
                        "fein": f"Heute gemeldet: {_stand(g['loipen'])}."})
    if {"kreuth", "st-moritz"} <= slugs and messung["kreuth"]["min"] > messung["st-moritz"]["min"]:
        s, hoch, g = messung["kreuth"], messung["st-moritz"], _gebiet(daten, "kreuth")
        kapitel.append({"bild": "kreuth", "zahl": f"{s['min']} Tage", "titel": "Kreuth schlägt St. Moritz", "slug": "kreuth",
                        "text": f"So lange lag in Kreuth selbst im schwächsten Winter genug Schnee, und das auf nur "
                                f"{_m(s['hoehe_m'])}. In St. Moritz auf {_m(hoch['hoehe_m'])} waren es im schwächsten Winter "
                                f"{hoch['min']}."
                                + (f" Im Schnitt liegt St. Moritz mit {hoch['tage']} zu {s['tage']} Tagen vorn."
                                   if hoch["tage"] > s["tage"] else ""),
                        "fein": f"Heute gemeldet: {_stand(g['loipen'])}."})
    return {
        "titel": "Schneesichere Loipen: Schneetage aus zehn Wintern",
        "h1": "Schneesichere Loipen: Hier ist auf den Winter Verlass",
        "kurz": f"{anzahl} Gebiete, zehn Winter Messwerte", "kapitel": kapitel,
        "beschreibung": (f"{anzahl} Langlaufgebiete, in denen an mindestens {MIN_SCHNEETAGE} Tagen im Winter genug Schnee "
                         "liegt. Ausgewertet aus Messwerten von zehn Wintern, dazu der Loipenzustand heute."),
        "absaetze": [
            f"„Schneesicher“ schreibt fast jeder Ort. Wir haben nachgezählt: In diesen {anzahl} Gebieten lagen von "
            f"Dezember bis März im Schnitt an mindestens {MIN_SCHNEETAGE} von 121 Tagen 15 cm Schnee oder mehr, "
            f"gemessen in den Wintern {schneetage['von']} bis {schneetage['bis']}.",
            "Die Zahl gilt für die Messstation, nicht für jede Loipe: Höher und schattiger liegt meist mehr, am sonnigen "
            "Talboden weniger. Wie weit der schwächste Winter abfällt, sagt oft mehr als der Durchschnitt.",
        ],
        "gruppen": gruppen, "gebiete": slugs,
        "fussnote": ("Gezählt haben wir nur, wo eine Station höchstens 10 km entfernt und höchstens 200 Höhenmeter höher "
                     "oder tiefer als das Gebiet liegt und mindestens acht der zehn Winter gemessen hat. Für Südtirol und "
                     "einige bekannte Orte wie Seefeld fehlt eine solche Messreihe, darum stehen sie hier nicht."),
        "quellen": [{"name": DIENST[d][0], "url": DIENST[d][1]} for d in sorted(dienste)],
    }


def ist_hundeloipe(l: dict) -> bool:
    return "hundeloipe" in l["name"].lower() or "hundeloipe" in ((l.get("details") or {}).get("merkmale") or [])


def mit_hund(daten: dict, schneetage: dict, heute: date | None = None) -> dict | None:
    je_land, alle, regeln, slugs = {}, [], [], set()
    for region, g in _gebiete(daten):
        treffer = [l for l in g["loipen"] if ist_hundeloipe(l)]
        regel = g.get("hunde")
        if treffer or regel:
            slugs.add(g["slug"])
        if regel:
            nur = regel["text"].startswith("nur ")
            wort = "nur Hundeloipe" if nur else "erlaubt" if regel["erlaubt"] else "nicht erlaubt"
            regeln.append({"slug": g["slug"], "name": g["name"], "rechts": wort, "url": regel["url"],
                           "klein": regel["text"] if regel["text"] != wort else _land(region)})
        alle += treffer
        je_land.setdefault(_land(region), []).extend({"id": l["id"], "gebiet": g["name"], "l": l} for l in treffer)
    if not alle:
        return None
    gruppen = [{"titel": f"Hundeloipen {'im' if land == 'Wallis' else 'in'} {land}",
                "eintraege": sorted(x, key=lambda e: (e["l"]["status"] not in BEFAHRBAR, e["gebiet"], e["l"]["name"]))}
               for land, x in sorted(je_land.items(), key=lambda x: (-len(x[1]), x[0])) if x]
    if regeln:
        gruppen.append({"titel": "Was die Betreiber vorschreiben", "eintraege": sorted(regeln, key=lambda e: e["name"]),
                        "text": "Nachgelesen auf den Seiten der Betreiber. Steht ein Gebiet nicht dabei, heißt das nur, dass "
                                "wir dort keine Regel gefunden haben."})
    kapitel = []
    goms = _gebiet(daten, "obergoms")
    runde = next((l for l in (goms or {}).get("loipen") or [] if ist_hundeloipe(l) and l.get("laenge_km")), None)
    if runde:
        km = f"{runde['laenge_km']:.1f}".replace(".", ",").removesuffix(",0")
        kapitel.append({"bild": "obergoms", "zahl": f"{km} km", "titel": "Eine eigene Spur für den Hund", "slug": "obergoms",
                        "text": f"Im Obergoms gibt es eine Loipe, die der Betreiber ausdrücklich für Hunde ausweist: "
                                f"{runde['name'].removeprefix('Hundeloipe: ')}.",
                        "fein": "Sie ist gerade " + ("" if _offen([runde]) else "nicht ") + "als befahrbar gemeldet."})
    quellen = _quellen(alle)
    quellen += [{"name": n, "url": u} for n, u in sorted(_seitennamen(e["url"] for e in regeln).items())]
    return {
        "titel": "Hundeloipen: Langlaufen mit Hund, Zustand heute", "kapitel": kapitel,
        "h1": "Langlaufen mit Hund" + (f": {_offen(alle)}\u00a0Loipen sind heute offen" if _offen(alle) > 1 else ""),
        "kurz": f"{len(alle)} Hundeloipen, {_offen(alle)} heute offen",
        "beschreibung": (f"{len(alle)} Hundeloipen in Tirol, Salzburg, Graubünden und dem Wallis mit Zustand und Länge. "
                         "Dazu Gebiete, in denen Hunde auf der Loipe verboten sind."),
        "absaetze": [
            f"{len(alle)} Loipen auf Loipenblick sind ausdrücklich für Hunde freigegeben, {_offen(alle)} davon sind gerade "
            "als befahrbar gemeldet.",
            "Auf normalen Loipen sind Hunde meist nicht erwünscht: Pfoten treten die Spur kaputt, und viele Loipen führen "
            "über Futterwiesen. Auf den Hundeloipen gilt in der Regel Leinenpflicht, und der Kotbeutel kommt wieder mit."
            + ("" if je_land.get("Bayern") else " In Bayern haben wir bisher keine Loipe gefunden, die ein Betreiber selbst "
               "als Hundeloipe ausweist."),
        ],
        "gruppen": gruppen, "quellen": quellen, "gebiete": slugs,
    }


def _seitennamen(urls) -> dict[str, str]:
    """{"seefeld.com": erste Adresse}: Handrecherche nennt nur die gelesene Seite, keinen Namen."""
    aus: dict[str, str] = {}
    for u in urls:
        if u:
            aus.setdefault(urlsplit(u).netloc.removeprefix("www."), u)
    return aus


def _freie_parkplaetze(g: dict) -> tuple[list[dict], list[dict]]:
    """(von Hand nachgelesen, laut OpenStreetMap und nah an einer Loipe), jeder Parkplatz einmal."""
    hand, osm = {}, {}
    for p in [*(g.get("parkplaetze") or []), *(p for l in g["loipen"] for p in l.get("parken") or [])]:
        text = p.get("gebuehr_text") or ""
        if (p.get("gebuehr_von") or {}).get("art") == "besucher":  # M14: hier steht nur, was eine Quelle nennt
            continue
        if p.get("gebuehr_eur_tag") or not FREI.match(text or ("kostenlos" if p.get("gebuehr_eur_tag") == 0 else "")):
            continue
        schluessel = (p["name"], p["lat"], p["lon"])
        url = (p.get("gebuehr_von") or p).get("url") or ""
        if "OpenStreetMap" in text or urlsplit(url).hostname in OSM_HOSTS:
            if p.get("entfernung_m") is not None and p["entfernung_m"] <= PARKEN_NAH_M:
                if schluessel not in osm or p["entfernung_m"] < osm[schluessel]["entfernung_m"]:
                    osm[schluessel] = p
        else:
            hand.setdefault(schluessel, p)
    return list(hand.values()), sorted(osm.values(), key=lambda p: p["entfernung_m"])


def frei_parken(daten: dict, schneetage: dict, heute: date | None = None) -> dict | None:
    nachgelesen, je_land, urls, slugs = [], {}, [], set()
    ohne_gebuehr, anzahl_osm = [], 0
    for region, g in _gebiete(daten):
        hand, osm = _freie_parkplaetze(g)
        if not hand and not osm:
            continue
        slugs.add(g["slug"])
        gebuehr = g.get("loipengebuehr") or {}
        gratis = gebuehr.get("eur") == 0 and gebuehr.get("art") != "besucher"
        if gratis:
            ohne_gebuehr.append(g)
        zeile = {"slug": g["slug"], "name": g["name"], "befahrbar": "Loipe auch ohne Gebühr" if gratis else None}
        if hand:
            urls += [(p.get("gebuehr_von") or p).get("url") for p in hand]
            namen = list(dict.fromkeys(
                p["name"] + ("" if len(p["gebuehr_text"] or "") < 13 else f" ({p['gebuehr_text']})") for p in hand))
            nachgelesen.append({**zeile, "klein": ", ".join(namen[:3]), "rechts": _anzahl(len(hand))})
        else:
            anzahl_osm += 1
            je_land.setdefault(_land(region), []).append({
                **zeile, "klein": _naechster(osm[0]), "rechts": _anzahl(len(osm))})
    if not slugs:
        return None
    gruppen = []
    if nachgelesen:
        gruppen.append({"titel": "Beim Ort nachgelesen", "eintraege": sorted(nachgelesen, key=lambda e: e["name"]),
                        "text": "Hier steht auf der Seite des Ortes oder Betreibers, dass das Parken nichts kostet."})
    for land, x in sorted(je_land.items(), key=lambda x: (-len(x[1]), x[0])):
        gruppen.append({"titel": land, "eintraege": sorted(x, key=lambda e: e["name"]), "klappbar": True,
                        "kurz": f"{len(x)} Gebiet" + ("e" if len(x) != 1 else "")})
    kapitel = []
    beispiel = next((g for g in ohne_gebuehr if g["slug"] == "reit-im-winkl"), None)
    if beispiel and len(ohne_gebuehr) > 1:
        kapitel.append({"bild": "reit-im-winkl", "zahl": f"{len(ohne_gebuehr)} Gebiete", "titel": "Auch die Loipe kostet nichts",
                        "slug": beispiel["slug"],
                        "text": f"Kein Parkschein und keine Loipengebühr: Das gibt es in {len(ohne_gebuehr)} von {len(slugs)} "
                                f"Gebieten, zum Beispiel hier in {beispiel['name']}.",
                        "fein": f"{_offen(beispiel['loipen'])} von {len(beispiel['loipen'])} Loipen gerade als befahrbar gemeldet."})
    quellen = [{"name": n, "url": u} for n, u in sorted(_seitennamen(urls).items())]
    if anzahl_osm:
        quellen.append({"name": "© OpenStreetMap-Mitwirkende", "url": "https://www.openstreetmap.org/copyright"})
    return {
        "titel": "Langlaufen und kostenlos parken: Parkplätze an der Loipe", "h1": "Kostenlos parken an der Loipe",
        "kurz": f"{len(slugs)} Gebiete, {len(ohne_gebuehr)} auch ohne Loipengebühr", "kapitel": kapitel,
        "beschreibung": (f"{len(slugs)} Langlaufgebiete mit kostenlosen Parkplätzen nahe der Loipe, dazu Entfernung und "
                         "Hinweis, wo auch die Loipe nichts kostet."),
        "absaetze": [
            f"In {len(slugs)} Langlaufgebieten kennen wir mindestens einen Parkplatz ohne Gebühr nahe der Loipe. "
            f"In {len(ohne_gebuehr)} davon kostet auch die Loipe selbst nichts.",
            "Gezählt sind nur Parkplätze, die ohne Bedingung kostenlos sind oder höchstens eine Parkscheibe verlangen. "
            "Plätze, die erst mit Skipass oder Gästekarte frei werden, stehen auf der Seite des Gebiets.",
        ],
        "gruppen": gruppen, "klapptitel": "Laut OpenStreetMap kostenlos", "quellen": quellen, "gebiete": slugs,
        "fussnote": ("Die Angaben aus OpenStreetMap tragen Freiwillige ein, sie können veraltet sein. Es zählen nur Plätze "
                     f"bis {PARKEN_NAH_M} m Luftlinie zur Loipe. Es gilt das Schild vor Ort."),
    }


def _naechster(p: dict) -> str:
    weg = "direkt an der Loipe" if p["entfernung_m"] < 50 else f"{p['entfernung_m']} m von der Loipe"
    return f"{p['name']}, {weg}" if not p["name"].startswith("Parkplatz") else f"nächster {weg}"


def _anzahl(n: int) -> str:
    return f"{n} " + ("Parkplatz" if n == 1 else "Parkplätze")


def heute_offen(passt, wo: str, daten: dict, schneetage: dict, heute: date | None = None) -> dict | None:
    """Gebiete mit befahrbaren Loipen in einem Land. Die Seite bleibt auch ohne offene Loipe bestehen, damit ihre
    Adresse stabil ist."""
    offen, zu, alle = [], [], []
    for region, g in _gebiete(daten):
        if not passt(region):
            continue
        befahrbar = [l for l in g["loipen"] if l["status"] in BEFAHRBAR]
        alle += g["loipen"]
        verhaeltnis = f"{len(befahrbar)} von {len(g['loipen'])} offen"
        if not befahrbar:
            zu.append({"slug": g["slug"], "name": g["name"], "klein": region["name"], "rechts": verhaeltnis})
            continue
        km = sum(l.get("laenge_km") or 0 for l in befahrbar)
        staende = [l["quelle_stand"] for l in befahrbar if l.get("quelle_stand")]
        stand = max(staende) if staende else None
        offen.append({"slug": g["slug"], "name": g["name"], "km": km,
                      "klein": region["name"] + (f" · Stand {stand[8:10]}.{stand[5:7]}." if stand else " · Quelle ohne Datum"),
                      "rechts": f"{km:.0f} km" if km >= 1 else verhaeltnis, "befahrbar": verhaeltnis if km >= 1 else None})
    if not alle:
        return None
    gruppen = []
    meiste = max((e["km"] for e in offen), default=0)
    for e in offen:
        e["balken"] = {"von": 0, "bis": round(e["km"] / meiste * 100) if meiste else 0}
    if offen:
        gruppen.append({"titel": "Hier läuft es", "eintraege": sorted(offen, key=lambda e: (-e["km"], e["name"])),
                        "text": "Sortiert nach Kilometern, die gerade als befahrbar gemeldet sind."})
    if zu:
        gruppen.append({"titel": "Gebiete ohne offene Loipe", "eintraege": sorted(zu, key=lambda e: e["name"]),
                        "klappbar": True, "kurz": f"{len(zu)} Gebiet" + ("e" if len(zu) != 1 else "")})
    n = _offen(alle)
    if n:
        satz = (f"{n} von {len(alle)} Loipen in {wo} sind gerade als befahrbar gemeldet, verteilt auf {len(offen)} "
                f"von {len(offen) + len(zu)} Gebieten.")
    else:
        satz = f"In {wo} ist gerade keine der {len(alle)} Loipen als befahrbar gemeldet."
    return {
        "titel": f"Langlaufen in {wo}: welche Loipen heute offen sind",
        "h1": f"Langlaufen in {wo}" + (f": {n}\u00a0Loipen sind heute offen" if n > 1 else ""),
        "kurz": f"{n} von {len(alle)} Loipen offen",
        "beschreibung": (f"Welche Langlaufgebiete in {wo} heute offene Loipen haben, mit Kilometern, Stand der Meldung und "
                         "Quelle. Mehrmals täglich aktualisiert."),
        "absaetze": [satz, "Wir lesen die Meldungen der Betreiber mehrmals am Tag. Hinter dem Gebiet steht, von wann die "
                           "jüngste Meldung ist, sofern die Quelle ein Datum nennt. Ist sie älter als ein, zwei Tage, "
                           "lohnt vor der Abfahrt ein Blick auf die Webcam oder ein Anruf."],
        "gruppen": gruppen, "klapptitel": "Alle anderen Gebiete", "quellen": _quellen(alle),
        "gebiete": {e["slug"] for e in offen + zu},
    }


def _bundesland(*namen: str):
    return lambda region: region.get("bundesland") in namen


class Thema(NamedTuple):
    name: str  # in Links
    kachel: str  # kurz, auf /entdecken/
    bilder: tuple[str, ...]  # aus config/landschaften.yaml: das erste gezeigte steht oben, bei Laendern der Rest als Kapitel
    funktion: Callable
    land: bool = False


def _land_thema(wo: str, kachel: str, bilder: tuple[str, ...], passt=None, name: str | None = None) -> Thema:
    return Thema(f"Heute offen in {name or wo}", kachel, bilder, partial(heute_offen, passt or _bundesland(wo), wo), True)


THEMEN = {  # Adresse unter /themen/
    "schneesichere-loipen": Thema("Schneesichere Loipen", "Schneesicher", ("ramsau",), schneesicher),
    "nachtloipen": Thema("Nachtloipen mit Flutlicht", "Flutlicht", ("st-johann", "seefeld"), nachtloipen),
    "langlaufen-mit-hund": Thema("Langlaufen mit Hund", "Mit Hund", ("davos",), mit_hund),
    "kostenlos-parken": Thema("Kostenlos parken", "Kostenlos parken", ("kreuth", "bayrischzell"), frei_parken),
    "heute-offen-bayern": _land_thema("Bayern", "Bayern", ("bayrischzell", "kreuth")),
    "heute-offen-tirol": _land_thema("Tirol", "Tirol", ("tannheimer-tal",)),
    "heute-offen-salzburg-steiermark-kaernten": _land_thema(
        "Salzburg, Steiermark und Kärnten", "Salzburg, Steiermark, Kärnten", ("ramsau-west",),
        _bundesland("Salzburg", "Steiermark", "Kärnten")),
    "heute-offen-suedtirol": _land_thema("Südtirol", "Südtirol", ("seiser-alm",)),
    "heute-offen-vorarlberg": _land_thema("Vorarlberg", "Vorarlberg", ("kleinwalsertal",)),
    "heute-offen-oberoesterreich-niederoesterreich": _land_thema(
        "Oberösterreich und Niederösterreich", "Ober- und Niederösterreich", ("gosau",),
        _bundesland("Oberösterreich", "Niederösterreich"), "Ober- und Niederösterreich"),
    "heute-offen-baden-wuerttemberg": _land_thema("Baden-Württemberg", "Baden-Württemberg", ("hochschwarzwald",)),
    "heute-offen-mittelgebirge": _land_thema(
        "Thüringen, Sachsen und im Sauerland", "Thüringen, Sachsen, Sauerland", ("oberwiesenthal",),
        _bundesland("Thüringen", "Sachsen", "Nordrhein-Westfalen")),
    "heute-offen-schweiz": _land_thema("der Schweiz", "Schweiz", ("oberengadin", "davos"),
                                       lambda region: region["land"] == "CH"),
}


def _bild(name: str, daten: dict, landschaften: dict) -> dict | None:
    """Ein Bild erscheint nur, solange sein Gebiet oeffentlich gezeigt wird: darin stehen dessen Loipen."""
    b = landschaften.get(name)
    g = _gebiet(daten, b["gebiet"]) if b else None
    if not g:
        return None
    blick = HIMMEL[round(b["richtung"] / 45) % 8]
    farbe = "Hell leuchten die Loipen mit Flutlicht." if b.get("nacht") else "Blau sind die Loipen."
    return {"datei": f"bilder/{name}", "nacht": bool(b.get("nacht")), "ort": f"{g['name']}, Blick nach {blick}. {farbe}",
            "alt": f"Berechnete Winterlandschaft: {g['name']}, Blick nach {blick}", "slug": g["slug"]}


def verborgene_bilder(daten: dict, landschaften: dict) -> set[str]:
    """Bilddateien von Gebieten, die gerade nicht gezeigt werden: Sie kommen gar nicht erst auf die Seite."""
    return {f"bilder/{name}{endung}.webp" for name in landschaften if not _bild(name, daten, landschaften)
            for endung in ("", "-klein", "-hoch")}


def _gebiet_kapitel(name: str, daten: dict, landschaften: dict) -> dict | None:
    """Kapitel "so viel ist dort heute offen" fuer die Laenderseiten; ohne offene Kilometer gibt es nichts zu zeigen."""
    g = _gebiet(daten, landschaften[name]["gebiet"])
    offen = [l for l in g["loipen"] if l["status"] in BEFAHRBAR]
    km = sum(l.get("laenge_km") or 0 for l in offen)
    if km < 1:
        return None
    return {"bild": name, "slug": g["slug"], "titel": g["name"], "zahl": f"{km:.0f} km",
            "text": f"{len(offen)} von {len(g['loipen'])} Loipen sind hier gerade als befahrbar gemeldet."}


def baue_themen(daten: dict, schneetage: dict, landschaften: dict | None = None,
                heute: date | None = None) -> dict[str, dict]:
    """{adresse: thema}, nur Themen mit Treffern. heute: Tag in Deutschland, fuer den Flutlichtplan."""
    landschaften = landschaften or {}
    aus = {}
    for adresse, art in THEMEN.items():
        thema = art.funktion(daten, schneetage, heute)
        if not thema:
            continue
        bilder = [n for n in art.bilder if _bild(n, daten, landschaften)]
        kapitel = thema.get("kapitel") or []
        if art.land:
            kapitel = [k for n in bilder[1:] if (k := _gebiet_kapitel(n, daten, landschaften))]
        # ein Kapitel ohne Bild waere nur eine leere Flaeche, und dasselbe Bild kommt nicht zweimal auf eine Seite
        kapitel = [{**k, "bild": _bild(k["bild"], daten, landschaften)} for k in kapitel if k["bild"] not in bilder[:1]]
        aus[adresse] = {**thema, "name": art.name, "kachel": art.kachel, "land": art.land, "pfad": f"themen/{adresse}/",
                        "bild": _bild(bilder[0], daten, landschaften) if bilder else None,
                        "kapitel": [k for k in kapitel if k["bild"]]}
    return aus
