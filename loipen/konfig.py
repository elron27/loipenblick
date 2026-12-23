"""Konfiguration als Daten (P2): config/sources.yaml und config/gebiete.yaml.

Beide Dateien werden bei jedem Lauf neu gelesen und mit der Datenbank abgeglichen.
Der Abgleich legt an und aktualisiert, er loescht nichts: Historie bleibt erhalten.
"""

from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from loipen import osmauszug
from loipen.models import Gebiet, Herkunft, Parkplatz, Quelle, Region

# Erlaubnis des Betreibers (Stefan, 19.11.2026; docs/kontaktliste.md): nur_test = Daten nur in der Testversion,
# die oeffentliche Seite blendet die Quelle aus, bis der Betreiber zustimmt. abgelehnt (B30, 20.11.2026) = der
# Betreiber hat widersprochen: die Quelle wird nie abgerufen und nirgends gezeigt, auch nicht in der Testversion
ERLAUBNIS = ("liegt_vor", "ausstehend", "nur_test", "abgelehnt")
ERLAUBNIS_STANDARD = "ausstehend"
CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"



def _json(wert):
    """YAML liefert Datumsangaben (geprueft_am: 2026-11-24) als date; JSON-Spalten brauchen Text."""
    import json
    return json.loads(json.dumps(wert, default=str)) if wert is not None else None

def lade_yaml(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def pruefe(sources: dict, gebiete: dict) -> list[str]:
    """Findet Widersprueche zwischen den beiden Dateien, bevor etwas gespeichert wird."""
    fehler: list[str] = []
    regionen = {r["slug"] for r in gebiete.get("regionen", [])}
    slugs = [g["slug"] for g in gebiete.get("gebiete", [])]
    if len(slugs) != len(set(slugs)):
        fehler.append("gebiete.yaml: ein Gebiet-Slug kommt doppelt vor")
    for g in gebiete.get("gebiete", []):
        if g.get("region") not in regionen:
            fehler.append(f"Gebiet {g['slug']}: unbekannte Region {g.get('region')}")
        if not g.get("tourist_url"):
            fehler.append(f"Gebiet {g['slug']}: tourist_url fehlt")
        for n in g.get("nachbarn", []):
            if n not in slugs:
                fehler.append(f"Gebiet {g['slug']}: unbekannter Nachbar {n}")
        for p in g.get("parkplaetze", []):
            if p.get("lat") is None or p.get("lon") is None or not p.get("name"):
                fehler.append(f"Gebiet {g['slug']}: Parkplatz ohne Name oder Koordinaten")
    # B30 AK 3 und AK 5: ausgeblendete und nur_test-Gebiete und -Loipen nennen ein bekanntes Gebiet und einen Grund
    for block in ("ausgeblendet", "nur_test"):
        aus = gebiete.get(block) or {}
        for slug, grund in (aus.get("gebiete") or {}).items():
            if slug not in slugs:
                fehler.append(f"{block}: unbekanntes Gebiet {slug}")
            if not str(grund or "").strip():
                fehler.append(f"{block}: Gebiet {slug} ohne Grund")
        for l in aus.get("loipen") or []:
            if l.get("gebiet") not in slugs or not l.get("name") or not str(l.get("grund") or "").strip():
                fehler.append(f"{block}: Loipe {l.get('name')} braucht bekanntes Gebiet, Name und Grund")
    keys = [q["key"] for q in sources.get("quellen", [])]
    if len(keys) != len(set(keys)):
        fehler.append("sources.yaml: ein Quellen-Key kommt doppelt vor")
    for q in sources.get("quellen", []):
        cfg = q.get("config", {})
        # P17: jede Quelle nennt, wann robots.txt und Nutzungsbedingungen geprueft wurden
        nutzung = q.get("nutzung") or {}
        for feld in ("robots_geprueft", "nutzungsbedingungen_geprueft"):
            if feld not in nutzung:
                fehler.append(f"Quelle {q['key']}: nutzung.{feld} fehlt")
        if nutzung.get("erlaubnis", ERLAUBNIS_STANDARD) not in ERLAUBNIS:
            fehler.append(f"Quelle {q['key']}: nutzung.erlaubnis muss {', '.join(ERLAUBNIS)} sein")
        # B31: eine Zustimmung ist belegt (Datei unter docs/erlaubnisse/ mit Datum und Wortlaut). Ob die Datei
        # existiert, prueft der Test: im Image und auf dem NAS gibt es den Ordner docs/ nicht.
        if nutzung.get("erlaubnis") == "liegt_vor":
            beleg = str(nutzung.get("beleg") or "")
            if not (beleg.startswith("docs/erlaubnisse/") and beleg.endswith(".md")):
                fehler.append(f"Quelle {q['key']}: erlaubnis liegt_vor braucht nutzung.beleg unter docs/erlaubnisse/")
        if str(nutzung.get("robots", "erlaubt")) != "erlaubt":
            fehler.append(f"Quelle {q['key']}: robots.txt erlaubt den Abruf nicht")
        # P20: eine Ortsseite nur, wenn sie ein Gebiet ohne andere Quelle schliesst
        if q.get("art") == "ortsseite" and not q.get("schliesst"):
            fehler.append(f"Quelle {q['key']}: Ortsseite ohne Angabe, welches Gebiet sie schliesst")
        for slug in q.get("hauptseite") or []:
            if slug not in slugs:
                fehler.append(f"Quelle {q['key']}: hauptseite nennt unbekanntes Gebiet {slug}")
        for slug in q.get("schliesst") or []:
            if slug not in slugs:
                fehler.append(f"Quelle {q['key']}: schliesst unbekanntes Gebiet {slug}")
        for ort in cfg.get("orte") or []:
            if ort.get("gebiet") not in slugs:
                fehler.append(f"Quelle {q['key']}: orte nennt unbekanntes Gebiet {ort.get('gebiet')}")
        for slug in cfg.get("gebiete", []):
            if slug not in slugs:
                fehler.append(f"Quelle {q['key']}: gebiete nennt unbekanntes Gebiet {slug}")
        if cfg.get("default_gebiet") not in slugs:
            fehler.append(f"Quelle {q['key']}: unbekanntes default_gebiet {cfg.get('default_gebiet')}")
        for slug in list(cfg.get("gebiet_map", {}).values()) + list(cfg.get("verein_map", {}).values()):
            if slug not in slugs:
                fehler.append(f"Quelle {q['key']}: gebiet_map nennt unbekanntes Gebiet {slug}")
    return fehler


def _get_or_new(session: Session, model, **key):
    obj = session.scalar(select(model).filter_by(**key))
    if obj is None:
        obj = model(**key)
        session.add(obj)
    return obj


def abgleichen(session: Session, sources: dict, gebiete: dict, config_dir: Path = CONFIG_DIR) -> None:
    """Legt Regionen, Gebiete, Parkplaetze und Quellen an oder aktualisiert sie."""
    fehler = pruefe(sources, gebiete)
    if fehler:
        raise ValueError("Konfiguration fehlerhaft:\n" + "\n".join(fehler))

    osm_auszug = osmauszug.lade(config_dir)
    regionen: dict[str, Region] = {}
    for r in gebiete.get("regionen", []):
        region = _get_or_new(session, Region, slug=r["slug"])
        region.name = r["name"]
        region.land = r.get("land", "DE")
        region.bundesland = r.get("bundesland")
        regionen[r["slug"]] = region

    alle: dict[str, Gebiet] = {}
    for g in gebiete.get("gebiete", []):
        gebiet = _get_or_new(session, Gebiet, slug=g["slug"])
        gebiet.name = g["name"]
        gebiet.region = regionen[g["region"]]
        gebiet.tourist_url = g["tourist_url"]
        gebiet.lat = g.get("lat")
        gebiet.lon = g.get("lon")
        gebuehr = g.get("loipengebuehr") or {}
        gebiet.loipengebuehr_eur = gebuehr.get("eur")
        gebiet.loipengebuehr_text = gebuehr.get("text")
        gebiet.loipengebuehr_url = gebuehr.get("url")
        # U26, D22: Haltestellen von Hand zuerst, dann aus dem OSM-Auszug mit Fussweg in Minuten (D24)
        aus_osm = osm_auszug.get(g["slug"]) or {}
        gebiet.haltestellen = _json(osmauszug.zusammen(g.get("haltestellen", []), aus_osm.get("haltestellen")))
        station = g.get("wetterstation") or {}
        gebiet.hoehe_m = g.get("hoehe_m")
        gebiet.wetterstation_id = station.get("id")
        gebiet.wetterstation_name = station.get("name")
        gebiet.wetterdienst = station.get("dienst")
        gebiet.namen = g.get("namen") or None
        gebiet.grenzinfo = g.get("grenzinfo")
        # D9, D10, B32: Webcams und Verleih nur als Link, Pruefdatum der Handangaben
        gebiet.webcams = _json(g.get("webcams")) or None
        gebiet.verleih = _json(osmauszug.zusammen(g.get("verleih"), aus_osm.get("verleih"))) or None
        gebiet.hand_geprueft_am = g.get("geprueft_am")
        # D25: Hunderegel und beleuchtete Loipen, fehlt die Angabe, ist sie unbekannt
        gebiet.hunde = _json(g.get("hunde")) or None
        gebiet.beleuchtet = _json(g.get("beleuchtet")) or None
        # D26: Parkinfo je Gebiet ohne Koordinate (z. B. Parkticket fuer das ganze Tal)
        gebiet.parken_gebiet = _json(g.get("parken_gebiet")) or None
        alle[g["slug"]] = gebiet
    session.flush()

    for g in gebiete.get("gebiete", []):
        gebiet = alle[g["slug"]]
        gebiet.nachbarn = [alle[n] for n in g.get("nachbarn", [])]
        # Aus der Konfiguration entfernte oder umbenannte Parkplaetze nicht weiter zeigen
        namen = {p["name"] for p in g.get("parkplaetze", [])}
        for weg in [p for p in gebiet.parkplaetze if p.herkunft == Herkunft.HAND and p.name not in namen]:
            gebiet.parkplaetze.remove(weg)
            session.delete(weg)
        for p in g.get("parkplaetze", []):
            park = _get_or_new(session, Parkplatz, gebiet_id=gebiet.id, name=p["name"])
            park.lat = p["lat"]
            park.lon = p["lon"]
            park.gebuehr_eur_tag = p.get("gebuehr_eur_tag")
            park.gebuehr_text = p.get("gebuehr_text")
            park.quelle_url = p.get("url")
            park.herkunft = Herkunft.HAND
            park.koordinate_geschaetzt = bool(p.get("koordinate_geschaetzt", False))

    standard_zeitplan = sources.get("zeitplan", {})
    standard_waechter = sources.get("waechter", {})
    for q in sources.get("quellen", []):
        quelle = _get_or_new(session, Quelle, key=q["key"])
        quelle.adapter = q["adapter"]
        quelle.name = q["name"]
        quelle.base_url = q["base_url"].rstrip("/")
        config = dict(q.get("config", {}))
        config["zeitplan"] = {**standard_zeitplan, **q.get("zeitplan", {})}
        # B26: Schwellen des Quellen-Waechters, je Quelle ueberschreibbar
        config["waechter"] = {**standard_waechter, **(q.get("waechter") or {})}
        # D15: Rang der Quelle bei Dubletten (1 = fuehrend), Standard 10
        config["rang"] = int(q.get("rang", 10))
        config["erlaubnis"] = (q.get("nutzung") or {}).get("erlaubnis", ERLAUBNIS_STANDARD)
        # E-24: Ortsseite nur zur Querpruefung (Schneehoehe, Status) der fuehrenden Quelle
        config["querpruefung"] = bool(q.get("querpruefung", False))
        # Hauptseite einer Region: Gebiete, in denen diese Quelle jede andere uebersteuert (12.12.2026)
        config["hauptseite"] = list(q.get("hauptseite") or [])
        # U36: warum Loipen dieser Quelle keinen Streckenverlauf haben (steht auf der Loipenseite)
        if q.get("strecke_hinweis"):
            config["strecke_hinweis"] = q["strecke_hinweis"]
        if "gebiete" in config:
            # Adapter, die nach Koordinaten zuordnen (tirol.at), bekommen die Gebietsmitten aus gebiete.yaml
            config["gebiet_punkte"] = {
                g["slug"]: [g["lat"], g["lon"]] for g in gebiete.get("gebiete", [])
                if g["slug"] in config["gebiete"] and g.get("lat") is not None}
        quelle.config = config
        # B30: eine abgelehnte Quelle ist immer aus, auch wenn enabled fehlt oder true ist
        quelle.enabled = q.get("enabled", True) and config["erlaubnis"] != "abgelehnt"
    session.flush()


PARK_FELDER = ("gebuehr_text", "gebuehr_eur_tag", "url", "geprueft_am", "quelle_hinweis")


def parkplaetze_ueberlagern(gebiete: dict, config_dir: Path) -> None:
    """Handschicht: config/loipenfelder/*.yaml und gebiete/<slug>.yaml, Schluessel `parkplaetze: {gebiet_slug: [...]}`.

    Ein Eintrag mit bekanntem Namen ergaenzt Gebuehr und Beleg des Parkplatzes (auch aus parkplaetze_ohne_koordinate,
    dann rueckt er mit Koordinate nach parkplaetze); ein neuer Name mit lat/lon wird ein neuer Parkplatz, ohne
    Koordinate landet er in parkplaetze_ohne_koordinate. Die Datei gebiete.yaml bleibt unveraendert."""
    verz = Path(config_dir) / "loipenfelder"
    if not verz.is_dir():
        return
    nach_slug = {g["slug"]: g for g in gebiete.get("gebiete", [])}
    from loipen.loipenfelder import handdateien

    for datei in handdateien(config_dir):
        inhalt = lade_yaml(datei) or {}
        park = inhalt.get("parkplaetze") or {}
        if isinstance(park, list):   # Datei je Gebiet (loipenfelder/gebiete/<slug>.yaml): Liste ohne Slug-Ebene
            park = {datei.stem: park}
        for slug, eintraege in park.items():
            g = nach_slug.get(slug)
            if g is None:
                continue
            for e in eintraege or []:
                name = e.get("name")
                if not name:
                    continue
                mit = g.setdefault("parkplaetze", [])
                ohne = g.setdefault("parkplaetze_ohne_koordinate", [])
                ziel = next((p for p in mit if p.get("name") == name), None)
                ziel_ohne = next((p for p in ohne if p.get("name") == name), None)
                koord = e.get("lat") is not None and e.get("lon") is not None
                if ziel is None and ziel_ohne is not None and koord:
                    ohne.remove(ziel_ohne)
                    mit.append(ziel_ohne)
                    ziel = ziel_ohne
                if ziel is None and ziel_ohne is None:
                    ziel = {"name": name}
                    (mit if koord else ohne).append(ziel)
                ziel = ziel if ziel is not None else ziel_ohne
                if koord:
                    ziel.update(lat=e["lat"], lon=e["lon"], koordinate_geschaetzt=False)
                for k in PARK_FELDER:
                    if e.get(k) is not None:
                        ziel[k] = e[k]
    for g in gebiete.get("gebiete", []):
        for k in ("parkplaetze", "parkplaetze_ohne_koordinate"):
            if k in g and not g[k]:
                del g[k]


def lade_und_abgleichen(session: Session, config_dir: Path = CONFIG_DIR) -> None:
    gebiete = lade_yaml(config_dir / "gebiete.yaml")
    parkplaetze_ueberlagern(gebiete, Path(config_dir))
    abgleichen(
        session,
        lade_yaml(config_dir / "sources.yaml"),
        gebiete,
        config_dir,
    )
    # D21: gepflegte Stammdaten der Loipen (Detailseiten, Handrecherche, Hoehenmodell)
    from loipen.details import lade_stammdaten
    lade_stammdaten(session, config_dir / "stammdaten")


def abgelehnte_quellen(sources: dict) -> list[str]:
    """B30: Quellen, deren Betreiber der Uebernahme widersprochen hat (nie abrufen, nie zeigen)."""
    return [q["key"] for q in sources.get("quellen", []) if (q.get("nutzung") or {}).get("erlaubnis") == "abgelehnt"]


def ausgeblendet(gebiete: dict, oeffentlich: bool = True) -> tuple[dict[str, str], set[tuple[str, str]]]:
    """B30 AK 3: Gebiete (slug -> Grund) und einzelne Loipen ((gebiet, name)), die die Seite in keiner Version
    zeigt, z. B. weil der oertliche Verband widersprochen hat und dieselben Daten auch ueber tirol.at kommen.
    B30 AK 5: Mit oeffentlich (Standard, also die sichere Seite) kommen die Eintraege unter nur_test dazu; nur die
    Testversion (oeffentlich=False) zeigt sie."""
    bloecke = ("ausgeblendet", "nur_test") if oeffentlich else ("ausgeblendet",)
    gebiete_aus: dict[str, str] = {}
    loipen_aus: set[tuple[str, str]] = set()
    for block in bloecke:
        aus = gebiete.get(block) or {}
        gebiete_aus.update(aus.get("gebiete") or {})
        loipen_aus |= {(l["gebiet"], l["name"]) for l in aus.get("loipen") or []}
    return gebiete_aus, loipen_aus


def nur_test_gebiete(gebiete: dict) -> tuple[dict[str, str], dict[tuple[str, str], str]]:
    """B30 AK 5: Gebiete (slug -> Grund) und Loipen ((gebiet, name) -> Grund), die nur die Testversion zeigt."""
    aus = gebiete.get("nur_test") or {}
    return (dict(aus.get("gebiete") or {}),
            {(l["gebiet"], l["name"]): l.get("grund") for l in aus.get("loipen") or []})


def nur_test_quellen(sources: dict) -> list[str]:
    """Livegang-Pflichtpunkt: Quellen, die ohne Zustimmung des Betreibers nur in der Testversion laufen."""
    return [q["key"] for q in sources.get("quellen", [])
            if q.get("enabled", True) and (q.get("nutzung") or {}).get("erlaubnis") == "nur_test"]
