"""Themenseiten /themen/<thema>/ (B17): Loipen ueber alle Gebiete hinweg nach einer Frage sortiert.

Jede Seite besteht aus einem kurzen eigenen Text und Listen aus den Tagesdaten. Ein Thema ohne Treffer erzeugt keine
Seite, und Gebiete unter nur_test kommen nicht vor. Neue Themen: Funktion schreiben und in THEMEN eintragen."""

from __future__ import annotations

import re
from functools import partial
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


def _gebiete(daten: dict) -> list[tuple[dict, dict]]:
    return [(r["region"], g) for r in daten["regionen"].values() for g in r["gebiete"]
            if g["loipen"] and not g.get("nur_test")]


def _offen(loipen: list[dict]) -> int:
    return sum(1 for l in loipen if l["status"] in BEFAHRBAR)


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


def nachtloipen(daten: dict, schneetage: dict) -> dict | None:
    zeiten, je_land, alle = [], {}, []
    for region, g in _gebiete(daten):
        treffer = [l for l in g["loipen"] if _beleuchtet(l)]
        for b in g.get("beleuchtet") or []:
            if b.get("zeiten"):
                zeiten.append({"slug": g["slug"], "name": g["name"], "klein": b["name"], "rechts": b["zeiten"]})
        alle += treffer
        je_land.setdefault(_land(region), []).extend({"id": l["id"], "gebiet": g["name"], "l": l} for l in treffer)
    if not alle:
        return None
    gruppen = []
    if zeiten:
        gruppen.append({"titel": "Beleuchtungszeiten", "eintraege": sorted(zeiten, key=lambda e: e["name"]),
                        "text": "Diese Zeiten haben wir bei den Betreibern nachgelesen. Sie können sich "
                                "je nach Schneelage ändern, also vor der Abfahrt kurz beim Betreiber nachsehen."})
    for land, eintraege in sorted(je_land.items(), key=lambda x: (-len(x[1]), x[0])):
        if eintraege:
            eintraege.sort(key=lambda e: (e["l"]["status"] not in BEFAHRBAR, e["gebiet"], e["l"]["name"]))
            gruppen.append({"titel": land, "eintraege": eintraege, "klappbar": True,
                            "offen": _offen([e["l"] for e in eintraege])})
    return {
        "titel": "Nachtloipen mit Flutlicht: Zeiten und Zustand heute",
        "h1": "Nachtloipen mit Flutlicht",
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


def schneesicher(daten: dict, schneetage: dict) -> dict | None:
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
            "klein": (f"Station {s['station']}, {s['hoehe_m']} m · schwächster Winter {s['min']} Tage"),
            "rechts": f"{s['tage']} Tage", "befahrbar": f"{_offen(g['loipen'])} von {len(g['loipen'])} offen"})
    if not je_land:
        return None
    gruppen = [{"titel": LAND.get(land, land), "eintraege": sorted(je_land[land], key=lambda e: (-e["tage"], e["name"]))}
               for land in ("DE", "AT", "IT", "CH", "LI") if land in je_land]
    anzahl = sum(len(x) for x in je_land.values())
    return {
        "titel": "Schneesichere Loipen: Schneetage aus zehn Wintern",
        "h1": "Schneesichere Loipen",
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


def mit_hund(daten: dict, schneetage: dict) -> dict | None:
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
    quellen = _quellen(alle)
    quellen += [{"name": n, "url": u} for n, u in sorted(_seitennamen(e["url"] for e in regeln).items())]
    return {
        "titel": "Hundeloipen: Langlaufen mit Hund, Zustand heute", "h1": "Langlaufen mit Hund",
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


def frei_parken(daten: dict, schneetage: dict) -> dict | None:
    nachgelesen, je_land, urls, slugs = [], {}, [], set()
    ohne_gebuehr = anzahl_osm = 0
    for region, g in _gebiete(daten):
        hand, osm = _freie_parkplaetze(g)
        if not hand and not osm:
            continue
        slugs.add(g["slug"])
        gebuehr = g.get("loipengebuehr") or {}
        gratis = gebuehr.get("eur") == 0 and gebuehr.get("art") != "besucher"
        ohne_gebuehr += gratis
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
    quellen = [{"name": n, "url": u} for n, u in sorted(_seitennamen(urls).items())]
    if anzahl_osm:
        quellen.append({"name": "© OpenStreetMap-Mitwirkende", "url": "https://www.openstreetmap.org/copyright"})
    return {
        "titel": "Langlaufen und kostenlos parken: Parkplätze an der Loipe", "h1": "Kostenlos parken an der Loipe",
        "beschreibung": (f"{len(slugs)} Langlaufgebiete mit kostenlosen Parkplätzen nahe der Loipe, dazu Entfernung und "
                         "Hinweis, wo auch die Loipe nichts kostet."),
        "absaetze": [
            f"In {len(slugs)} Langlaufgebieten kennen wir mindestens einen Parkplatz ohne Gebühr nahe der Loipe. "
            f"In {ohne_gebuehr} davon kostet auch die Loipe selbst nichts.",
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


def heute_offen(passt, wo: str, daten: dict, schneetage: dict) -> dict | None:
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
        "titel": f"Langlaufen in {wo}: welche Loipen heute offen sind", "h1": f"Heute offen: Langlaufen in {wo}",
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


# Adresse unter /themen/ -> (Name in Links, Funktion)
THEMEN = {"nachtloipen": ("Nachtloipen mit Flutlicht", nachtloipen),
          "schneesichere-loipen": ("Schneesichere Loipen", schneesicher),
          "langlaufen-mit-hund": ("Langlaufen mit Hund", mit_hund),
          "kostenlos-parken": ("Kostenlos parken", frei_parken),
          "heute-offen-bayern": ("Heute offen in Bayern", partial(heute_offen, _bundesland("Bayern"), "Bayern")),
          "heute-offen-tirol": ("Heute offen in Tirol", partial(heute_offen, _bundesland("Tirol"), "Tirol")),
          "heute-offen-salzburg-steiermark-kaernten": (
              "Heute offen in Salzburg, Steiermark und Kärnten",
              partial(heute_offen, _bundesland("Salzburg", "Steiermark", "Kärnten"), "Salzburg, Steiermark und Kärnten")),
          "heute-offen-suedtirol": ("Heute offen in Südtirol", partial(heute_offen, _bundesland("Südtirol"), "Südtirol")),
          "heute-offen-vorarlberg": ("Heute offen in Vorarlberg",
                                     partial(heute_offen, _bundesland("Vorarlberg"), "Vorarlberg")),
          "heute-offen-oberoesterreich-niederoesterreich": (
              "Heute offen in Ober- und Niederösterreich",
              partial(heute_offen, _bundesland("Oberösterreich", "Niederösterreich"),
                      "Oberösterreich und Niederösterreich")),
          "heute-offen-baden-wuerttemberg": (
              "Heute offen in Baden-Württemberg",
              partial(heute_offen, _bundesland("Baden-Württemberg"), "Baden-Württemberg")),
          "heute-offen-mittelgebirge": (
              "Heute offen in Thüringen, Sachsen und im Sauerland",
              partial(heute_offen, _bundesland("Thüringen", "Sachsen", "Nordrhein-Westfalen"),
                      "Thüringen, Sachsen und im Sauerland")),
          "heute-offen-schweiz": ("Heute offen in der Schweiz",
                                  partial(heute_offen, lambda region: region["land"] == "CH", "der Schweiz"))}


def baue_themen(daten: dict, schneetage: dict) -> dict[str, dict]:
    """{adresse: thema}, nur Themen mit Treffern."""
    aus = {}
    for adresse, (name, funktion) in THEMEN.items():
        thema = funktion(daten, schneetage)
        if thema:
            aus[adresse] = {"name": name, "pfad": f"themen/{adresse}/", **thema}
    return aus
