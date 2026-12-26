"""Adapter D: Landesportal tirol.at. P14, P18, U30 (Adapterseite), Schnappschuss 12.11.2026."""

import copy
import html
import json

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.normalisierung import normiere_zustand
from loipen.adapters.tirolat import TirolAtAdapter, laenge_km, marker, parse_detail, slug
from loipen.konfig import CONFIG_DIR, lade_yaml
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher

QUELLEN = lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]
GEBIETE = lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]
Q = next(q for q in QUELLEN if q["key"] == "tirol")
KUFSTEINERLAND = {"kufstein", "thiersee", "langkampfen", "bad-haering", "schwoich", "ebbs", "niederndorf"}
# Stufe 1 (Plan vom 12.11.): Kufsteinerland, Kaiserwinkl, Wilder Kaiser
STUFE1 = sorted(KUFSTEINERLAND | {"walchsee", "koessen", "schwendt", "ellmau", "going", "soell"})
ALLE = 701  # Loipen in der Kartenliste vom 12.11.2026 (711 Eintraege ohne Skischulen, Verleih, Geschaefte)


def konfig(**aenderung) -> dict:
    cfg = copy.deepcopy(Q["config"])
    cfg.update(aenderung)
    cfg["gebiet_punkte"] = {g["slug"]: [g["lat"], g["lon"]] for g in GEBIETE
                            if g["slug"] in cfg["gebiete"] and g.get("lat") is not None}
    return cfg


def fetcher(ersetze=None) -> FixtureFetcher:
    return FixtureFetcher("tirol", Q["base_url"], seiten=SEITEN_QUELLEN["tirol"], ersetze=ersetze)


def lauf(uhr=0.0, **aenderung):
    f = fetcher()
    return TirolAtAdapter(uhr=lambda: uhr).run(Q["base_url"], konfig(**aenderung), f), f


@pytest.mark.req("P14", ak=1)
def test_p14_kufsteinerland_aus_echtem_schnappschuss():
    assert isinstance(ADAPTERS["tirolat"], TirolAtAdapter)
    erg, _ = lauf(details_pro_lauf=1000)
    ku = {l.name: l for l in erg.loipen if l.gebiet_slug in KUFSTEINERLAND and l.laenge_km}
    # Detailseiten im Schnappschuss: KU1-KU7, HT1, SC1, EB1 -> mindestens 5 mit Name, Status und Laenge
    assert len(ku) >= 5
    l = ku["KU1 Weissach I"]
    assert (l.gebiet_slug, l.status, l.laenge_km) == ("kufstein", Status.GESCHLOSSEN, 2.5)
    assert l.schwierigkeit == Schwierigkeit.LEICHT and l.technik == Technik.BEIDES
    assert l.nachtloipe is True and l.rundkurs is True
    assert l.startpunkt == "Locherer Weg/ Hochwachtstraße"
    assert (l.lat, l.lon) == (47.57693, 12.16971)
    assert l.source_key == "addressbase_20460"
    assert l.source_url == "https://www.tirol.at/aktivitaeten/sport/langlaufen/loipen/ku1-weissach-i"
    assert ku["KU6 Morsbach I"].laenge_km == 0.7  # tirol.at schreibt "700 m"
    assert ku["EB1 Dorf-Loipe"].schwierigkeit == Schwierigkeit.MITTEL and ku["EB1 Dorf-Loipe"].gebiet_slug == "ebbs"
    assert ku["HT1 Übungs-Loipe"].technik == Technik.KLASSISCH


@pytest.mark.req("P14", ak=1)
def test_p14_ganz_tirol_alle_loipen_der_karte():
    """Alle 701 Loipen der Kartenliste landen in einem Gebiet aus sources.yaml."""
    erg, f = lauf(details_pro_lauf=0)
    assert len(f.abgerufen) == 5  # Liste, Filter "geoeffnet" (2 Seiten mit je 6), "teilweise" und "geschlossen"
    assert len(erg.loipen) == ALLE and not erg.warnungen
    assert len({l.source_key for l in erg.loipen}) == ALLE
    gebiete = {l.gebiet_slug for l in erg.loipen}
    assert gebiete == set(Q["config"]["gebiete"])  # jedes konfigurierte Gebiet hat Loipen
    nach = {l.name: l.gebiet_slug for l in erg.loipen}
    # Stichproben quer durch Tirol (Name nennt den Ort)
    assert nach["Claudialoipe Kühtai"] == "kuehtai" and nach["Romantikloipe Kals"] == "kals"
    assert nach["Sonnenloipe Sillian"] == "hochpustertal" and nach["Rundloipe Schattwald"] == "jungholz"
    assert nach["Loipe St. Christoph"] == "st-anton" and nach["Reschenloipe"] == "tiroler-oberland"
    # tirol.at fuehrt auch Bayrischzeller Loipen; dort fuehrt die Ortsquelle (D15)
    assert nach["Streinalm-Runde"] == "bayrischzell" and nach["Loipe Mariastein"] == "hohe-salve"


@pytest.mark.req("P14", ak=1)
def test_p14_stufe1_nur_kufsteinerland_kaiserwinkl_wilder_kaiser():
    erg, f = lauf(details_pro_lauf=0, gebiete=STUFE1, radius_km=3)
    gebiete = {l.gebiet_slug for l in erg.loipen}
    assert gebiete <= set(STUFE1)
    assert len(erg.loipen) == 61
    namen = {l.name for l in erg.loipen}
    # Skischulen und Verleih aus der Kartenliste sind keine Loipen
    assert not any("schule" in n.lower() or "Rental" in n for n in namen)
    # Bayrischzeller Loipen (in der tirol.at-Liste) und Hohe Salve liegen ausserhalb der Gebiete
    assert "Streinalm-Runde" not in namen and "Loipe Mariastein" not in namen
    assert {"Kaiserwinklloipe Schwendt", "Dorfloipe Ellmau", "VT1 See-Loipe"} <= namen


@pytest.mark.req("P14", ak=2)
@pytest.mark.req("P13", ak=1)
def test_p14_neue_region_nur_ueber_konfiguration():
    """Ein weiteres Tiroler Gebiet: nur Eintrag in gebiete und Koordinate, kein Code."""
    cfg = konfig(details_pro_lauf=0, gebiete=STUFE1, radius_km=3)
    cfg["gebiete"] = cfg["gebiete"] + ["seefeld"]
    cfg["gebiet_punkte"]["seefeld"] = [47.33, 11.19]
    erg = TirolAtAdapter(uhr=lambda: 0).run(Q["base_url"], cfg, fetcher())
    seefeld = [l for l in erg.loipen if l.gebiet_slug == "seefeld"]
    assert len(seefeld) >= 5
    assert any("IBU" in l.name for l in seefeld)


def test_p14_ein_gebiet_ohne_koordinate_meldet_warnung():
    cfg = konfig(details_pro_lauf=0)
    cfg["gebiete"] = cfg["gebiete"] + ["irgendwo"]
    erg = TirolAtAdapter().run(Q["base_url"], cfg, fetcher())
    assert "Gebiet irgendwo ohne Koordinate in gebiete.yaml, nicht zugeordnet" in erg.warnungen


@pytest.mark.req("U30", ak=1)
@pytest.mark.req("P14", ak=1)
def test_status_aus_filter_geoeffnet_und_ohne_datum():
    """tirol.at nennt den Zustand nur ueber den Filter und kein Praeparierdatum."""
    seite = fetcher().seite("2026-11-12/loipen_offen.html")
    alle = marker(fetcher().seite("2026-11-12/loipen.html"))
    offen = marker(seite)
    assert len(alle) == 711 and len(offen) == 11
    # Eine Kufsteiner Loipe als geoeffnet melden: dann steht sie auf "offen"
    ku1 = next(m for m in alle if m["title"] == "KU1 Weissach I")
    neu = seite.replace('data-markers="[', 'data-markers="[' + _marker_html(ku1) + ",", 1)
    f = fetcher({"aktivitaeten/sport/langlaufen/loipen?addressbaseOpened%5B209%5D%5B%5D=OPEN": neu})
    erg = TirolAtAdapter(uhr=lambda: 0).run(Q["base_url"], konfig(details_pro_lauf=0), f)
    l = next(l for l in erg.loipen if l.name == "KU1 Weissach I")
    assert l.status == Status.OFFEN and l.status_rohtext == "tirol.at: geöffnet"
    andere = next(l for l in erg.loipen if l.name == "KU2 Weissach II")
    assert andere.status == Status.GESCHLOSSEN and andere.status_rohtext == "tirol.at: geschlossen"
    assert all(l.quelle_aktualisiert_at is None for l in erg.loipen)


def _marker_html(m: dict) -> str:
    import html
    import json
    return html.escape(json.dumps(m, ensure_ascii=False), quote=True)


def test_detailseiten_im_wechsel():
    """Je Lauf hoechstens details_pro_lauf Detailseiten, ueber die Laeufe alle (Blindspot 5)."""
    gesehen, abrufe = set(), 0
    je_lauf = Q["config"]["details_pro_lauf"]
    for stunde in range(-(-ALLE // je_lauf)):
        _, f = lauf(uhr=stunde * 3600.0)
        details = [u for u in f.abgerufen if u.rsplit("/", 1)[-1] != "loipen" and "?" not in u]
        assert len(details) <= je_lauf
        gesehen |= set(details)
        abrufe += len(details)
    # nach 18 Laeufen (6 Tage) jede Loipe genau einmal; gleiche Namen teilen sich zunaechst eine Adresse
    # (tirol.at haengt -2, -3 an, die Kennungspruefung meldet das, siehe test_falsche_detailseite_wird_erkannt)
    assert abrufe == ALLE and len(gesehen) > 600


def test_fehlende_detailseite_stoppt_den_lauf_nicht():
    erg, _ = lauf(details_pro_lauf=1000)
    assert len(erg.loipen) == ALLE
    # B29: 404-Seiten kommen in eine Sammelwarnung und werden eine Woche lang nicht mehr abgerufen
    assert any("Detailseiten nicht gefunden (404)" in w for w in erg.warnungen)


def test_falsche_detailseite_wird_erkannt():
    """Gleiche Namen bekommen bei tirol.at -2, -3: die Kennung auf der Seite muss passen."""
    andere = fetcher().seite("2026-11-12/ku2-weissach-ii.html")
    f = fetcher({"aktivitaeten/sport/langlaufen/loipen/ku1-weissach-i": andere})
    erg = TirolAtAdapter(uhr=lambda: 0).run(Q["base_url"], konfig(details_pro_lauf=100), f)
    l = next(l for l in erg.loipen if l.name == "KU1 Weissach I")
    assert l.laenge_km is None
    assert any("KU1 Weissach I: Detailseite" in w and "config.slugs" in w for w in erg.warnungen)


def test_pfade_aus_listeneintraegen_und_slug():
    assert slug("KU1 Weissach I") == "ku1-weissach-i"
    assert slug("1,5 km IBU-Rennstrecke") == "15-km-ibu-rennstrecke"
    assert slug("1 Nordloipe  - Längenfeld") == "1-nordloipe-laengenfeld"
    assert slug("Rundloipe Gaichtpaß") == "rundloipe-gaichtpass"
    assert laenge_km("700 m") == 0.7 and laenge_km(" 27,0 km ") == 27.0


def test_detailseite_felder():
    d = parse_detail(fetcher().seite("2026-11-12/kaiserwinklloipe-schwendt.html"))
    assert d["status"] == "gesperrt" and d["verband"] == "TVB Kaiserwinkl"
    assert d["schwierigkeit"] == "schwierig" and d["laenge_km"] == 27.0
    assert d["stile"] == "skating / klassisch" and d["kennung"] == "23506"
    assert "Loipengütesiegel" in d["merkmale"]


@pytest.mark.req("P18", ak=1)
@pytest.mark.parametrize("wort, status", [
    ("gesperrt", Status.GESCHLOSSEN), ("Geöffnet", Status.OFFEN), ("teilweise geöffnet", Status.EINGESCHRAENKT),
    ("eingeschränkt befahrbar", Status.EINGESCHRAENKT), ("nur eingeschränkt befahrbar", Status.EINGESCHRAENKT),
    ("in Betrieb", Status.OFFEN),
])
def test_p18_oesterreichische_zustandswoerter(wort, status):
    assert normiere_zustand(wort) == (status, True)


@pytest.mark.req("P18", ak=1)
def test_p18_unbekanntes_wort_landet_in_der_quellenmeldung():
    seite = fetcher().seite("2026-11-12/ku1-weissach-i.html").replace(
        "data-openinghours-text>gesperrt<", "data-openinghours-text>Spur in Arbeit<")
    f = fetcher({"aktivitaeten/sport/langlaufen/loipen/ku1-weissach-i": seite})
    erg = TirolAtAdapter(uhr=lambda: 0).run(Q["base_url"], konfig(details_pro_lauf=100), f)
    l = next(l for l in erg.loipen if l.name == "KU1 Weissach I")
    assert ("status", "Spur in Arbeit") in l.unbekannte_begriffe


@pytest.mark.req("P12", ak=2)
@pytest.mark.parametrize("wort, status", [
    ("aperta", Status.OFFEN), ("chiusa", Status.GESCHLOSSEN), ("parzialmente aperta", Status.EINGESCHRAENKT),
])
def test_p12_italienische_zustandswoerter(wort, status):
    assert normiere_zustand(wort) == (status, True)


@pytest.mark.req("D28", ak=[2])
def test_verlauf_aus_der_karte_der_detailseite():
    """Plan Datenluecken Stufe 2: Die Detailseite traegt die Strecke als Polylinie (data-marker), Fixture vom 13.11.2026."""
    from pathlib import Path

    from loipen import ableitung

    seite = (Path(__file__).parent / "fixtures" / "tirol" / "2026-11-13" / "snowfactory-loipe-seefeld.html").read_text(encoding="utf-8")
    v = parse_detail(seite)["verlauf"]
    assert len(v) == 46 and v[0] == (47.32202, 11.1757)
    assert round(ableitung.laenge_km(ableitung.linien(v)), 1) == 1.0   # Seite nennt 1,0 km
    lang = (Path(__file__).parent / "fixtures" / "tirol" / "2026-11-20" / "bichlachrunde.html").read_text(encoding="utf-8")
    assert len(parse_detail(lang)["verlauf"]) == 120   # 913 Punkte, ausgeduennt
    assert "verlauf" not in parse_detail("<html></html>")


@pytest.mark.req("D28", ak=[2])
def test_gespeicherter_verlauf_gilt_ohne_detailabruf(tmp_path):
    import json

    from loipen.adapters import tirolat

    datei = tmp_path / "verlauf.json"
    ergebnis, _ = lauf(details_pro_lauf=0, verlauf_datei=None)
    ident = ergebnis.loipen[0].source_key
    assert ergebnis.loipen[0].verlauf is None
    datei.write_text(json.dumps({"verlaeufe": {ident: [[47.0, 11.0], [47.01, 11.0], [47.0, 11.01]]}}), encoding="utf-8")
    tirolat.gespeicherte_verlaeufe.cache_clear()
    ergebnis, _ = lauf(details_pro_lauf=0, verlauf_datei=str(datei))
    d = next(d for d in ergebnis.loipen if d.source_key == ident)
    assert d.verlauf == [(47.0, 11.0), (47.01, 11.0), (47.0, 11.01)]


@pytest.mark.req("D28", ak=[2])
def test_gespeicherte_tirol_verlaeufe_passen_zur_liste():
    """config/stammdaten/tirolat-verlauf.json (Stammdaten-Lauf 19, 10.12.2026): je Loipe eine Linie [lat, lon] in Tirol."""
    from loipen.adapters.tirolat import gespeicherte_verlaeufe

    v = gespeicherte_verlaeufe(Q["config"]["verlauf_datei"])
    assert len(v) >= 500 and all(k.startswith("addressbase_") for k in v)
    for linie in v.values():
        assert 2 <= len(linie) <= 120
        assert all(46.0 < lat < 48.5 and 9.5 < lon < 13.5 for lat, lon in linie)


@pytest.mark.req("B28")
def test_wirkungsloser_offen_filter_macht_nicht_alles_offen():
    """Zeigt die gefilterte Liste alle Loipen, wirkt der Filter nicht mehr: Status unbekannt statt 701-mal "offen"."""
    from loipen.adapters.tirolat import LISTE

    class OhneFilter:
        def __init__(self):
            self.f = fetcher()

        def get(self, url):
            return self.f.get(Q["base_url"].rstrip("/") + LISTE) if "addressbaseOpened" in url else self.f.get(url)

    e = TirolAtAdapter(uhr=lambda: 0).run(Q["base_url"], konfig(details_pro_lauf=0), OhneFilter())
    assert len(e.loipen) > 100 and {d.status for d in e.loipen} == {Status.UNBEKANNT}
    assert not e.vollstaendig  # der Ablauf behaelt dann den letzten bekannten Zustand (B28)
    assert any("Filter nach Zustand wirkt nicht" in w for w in e.warnungen)


WINTER = {f"aktivitaeten/sport/langlaufen/loipen{q}": f"2026-12-23/{datei}.html" for q, datei in (
    ("", "loipen"), ("?addressbaseOpened%5B209%5D%5B%5D=OPEN", "loipen_offen"),
    ("?addressbaseOpened%5B209%5D%5B%5D=PARTIALLY_OPEN", "loipen_teilweise"),
    ("?addressbaseOpened%5B209%5D%5B%5D=CLOSED", "loipen_geschlossen"))}


def winterlauf(ersetze=None):
    f = FixtureFetcher("tirol", Q["base_url"], seiten=WINTER, ersetze=ersetze)
    return TirolAtAdapter(uhr=lambda: 0).run(Q["base_url"], konfig(details_pro_lauf=0, offen_seiten_max=1), f)


@pytest.mark.req("P14", ak=3)
def test_p14_teilweise_geoeffnet_und_ohne_zustand_sind_nicht_geschlossen():
    """Schnappschuss vom 23.12.2026, mitten in der Saison: 17 Loipen "teilweise geöffnet" standen auf der Seite
    geschlossen, ebenso rund 70 Loipen, fuer die tirol.at gar keinen Zustand nennt."""
    erg = winterlauf()
    assert erg.vollstaendig and not erg.warnungen
    nach = {s: {l.name for l in erg.loipen if l.status == s} for s in Status}
    assert {"Reithamloipe", "Gschnitztalloipe", "Dolomitenloipe", "Moasloipe Nauders"} <= nach[Status.EINGESCHRAENKT]
    zahl = {s: sum(l.status == s for l in erg.loipen) for s in Status}
    assert zahl[Status.EINGESCHRAENKT] == 17
    assert zahl[Status.OFFEN] > 170 and zahl[Status.GESCHLOSSEN] > 340 and 40 < zahl[Status.UNBEKANNT] < 80
    assert {l.status_rohtext for l in erg.loipen} == {
        "tirol.at: geöffnet", "tirol.at: teilweise geöffnet", "tirol.at: geschlossen", "tirol.at: kein Zustand angegeben"}
    # 26.12.2026: wer in keiner Liste steht, bekommt die Erklaerung "Quelle meldet keinen Zustand" (Feld ohne_zustand)
    assert {l.rohtext for l in erg.loipen if l.status == Status.UNBEKANNT} == {"Quelle meldet keinen Zustand"}


@pytest.mark.req("B28")
def test_wirkungsloser_filter_fuer_geschlossene_wird_erkannt():
    """Liefert der Filter "geschlossen" ploetzlich alle Loipen, stehen die offenen in zwei Listen: Zustand nicht uebernehmen."""
    alle = fetcher().seite("2026-12-23/loipen.html")
    erg = winterlauf({"aktivitaeten/sport/langlaufen/loipen?addressbaseOpened%5B209%5D%5B%5D=CLOSED": alle})
    assert not erg.vollstaendig and {l.status for l in erg.loipen} == {Status.UNBEKANNT}


@pytest.mark.req("B28")
def test_wirkungsloser_filter_fuer_geschlossene_wird_auch_bei_wenigen_offenen_erkannt():
    """Saisonanfang: nur eine Loipe teilweise offen, der Filter "geschlossen" liefert trotzdem alle (Review PR 308)."""
    alle = fetcher().seite("2026-12-23/loipen.html")
    leer = fetcher().seite("2026-11-13/loipen_teilweise_abgeleitet.html")
    assert not marker(leer)
    eine = json.dumps([marker(alle)[0]])
    basis = "aktivitaeten/sport/langlaufen/loipen?addressbaseOpened%5B209%5D%5B%5D="
    f = winterlauf({basis + "CLOSED": alle, basis + "OPEN": leer, basis + "PARTIALLY_OPEN": leer.replace("[]", html.escape(eine))})
    assert not f.vollstaendig and {l.status for l in f.loipen} == {Status.UNBEKANNT}
