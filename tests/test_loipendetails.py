"""Mehr Daten je Loipe: tourinfra-Zusatzfelder (P41), keine Personendaten (B33), Stammdaten mit Herkunft (D21).

Fixtures: Loipenmanager-Schnappschuesse aller tourinfra-Quellen (Chiemgau 09.11., die anderen 13.11.2026).
"""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml
from sqlalchemy import select

from loipen.ablauf import rufe_quelle_ab
from loipen.adapters.tourinfra import TourinfraAdapter
from loipen.details import MERKMALE, lade_stammdaten, merkmale_aus, uebernimm_stammdaten
from loipen.generator.daten import baue
from loipen.konfig import CONFIG_DIR, lade_und_abgleichen, lade_yaml
from loipen.models import Loipe, Quelle, Status
from loipen.zustand import letzter_zustand
from tests.helpers import SEITEN_QUELLEN, FixtureFetcher

BERLIN = ZoneInfo("Europe/Berlin")
QUELLEN = {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["adapter"] == "tourinfra"}
JSON_PFAD = "inc/ajax.php?ajaxtype=getLoipenmanager"


def fetcher(key: str, ersetze=None) -> FixtureFetcher:
    return FixtureFetcher(key, QUELLEN[key]["base_url"], ersetze=ersetze, seiten=SEITEN_QUELLEN[key])


def lauf(key: str, daten=None):
    ersetze = {JSON_PFAD: json.dumps(daten)} if daten is not None else None
    q = QUELLEN[key]
    return TourinfraAdapter().run(q["base_url"], q["config"], fetcher(key, ersetze))


def loipe(key: str, tid: str, daten=None):
    return next(l for l in lauf(key, daten).loipen if l.source_key == tid)


def roh(key: str) -> list[dict]:
    f = fetcher(key)
    text = f.get(QUELLEN[key]["base_url"] + QUELLEN[key]["config"]["json_path"])
    d = json.loads(text)
    return [e for e in (d.values() if isinstance(d, dict) else d) if isinstance(e, dict)]


def test_alle_tourinfra_quellen_haben_einen_schnappschuss():
    assert set(QUELLEN) == {"chiemgau", "tannheimer", "seefeld-tourinfra", "engadin", "davos-klosters",
                            "goms", "gastein", "ramsau", "bayerischer-wald", "fichtelgebirge", "ammergauer-alpen", "fraenkische-schweiz", "passauer-land", "frankenwald-tourismus"}  # P44, P45, P46, 09.12.
    for key in QUELLEN:
        assert lauf(key).loipen, key


@pytest.mark.req("P41", ak=1)
def test_p41_datum_der_letzten_aenderung_wenn_kein_praeparierdatum():
    erg = lauf("davos-klosters")
    mit_stand = [l for l in erg.loipen if l.quelle_aktualisiert_at]
    assert len(mit_stand) == 5  # 31 von 36 Eintraegen haben datum "-"
    eintrag = next(e for e in roh("davos-klosters") if e.get("datum", "").startswith("13.11.2026 / 14:45"))
    l = next(l for l in erg.loipen if l.source_key == str(eintrag["tid"]))
    assert l.quelle_aktualisiert_at == datetime(2026, 11, 13, 14, 45, tzinfo=BERLIN)
    # Alle Engadiner Loipen haben jetzt einen Stand, vorher keine (praep_datum immer "---")
    assert all(l.quelle_aktualisiert_at for l in lauf("engadin").loipen)


@pytest.mark.req("P41", ak=1)
def test_p41_praeparierdatum_geht_vor():
    daten = roh("tannheimer")
    daten[0]["praep_datum"] = "24.11.2026 / 06:10"
    daten[0]["datum"] = "20.11.2026 / 18:00"
    l = loipe("tannheimer", str(daten[0]["tid"]), daten)
    assert l.quelle_aktualisiert_at == datetime(2026, 11, 24, 6, 10, tzinfo=BERLIN)
    daten[0]["praep_datum"], daten[0]["datum"] = "---", "-"
    assert loipe("tannheimer", str(daten[0]["tid"]), daten).quelle_aktualisiert_at is None


@pytest.mark.req("P41", ak=2)
def test_p41_hinweis_des_betreibers():
    hinweise = {l.name: l.hinweis for l in lauf("chiemgau").loipen if l.hinweis}
    assert hinweise["Inzell Dorfloipe"] == "teilweise Wasser auf der Loipe"
    assert hinweise["Hinterwössen Runde"] == "Einstieg Wanderparkplatz Taubensee"
    assert len(hinweise) == 15
    goms = [l.hinweis for l in lauf("goms").loipen if l.hinweis]
    assert "Schneemangel, kann nicht mehr präpariert werden" in goms
    daten = roh("engadin")
    test = next(e for e in daten if e.get("bzustandinfo") == "Testeintrag")
    assert loipe("engadin", str(test["tid"]), daten).hinweis is None  # Testeintrag zaehlt nicht


@pytest.mark.req("P41", ak=3)
def test_p41_sperrgrund_ausser_unbekannt():
    erg = lauf("chiemgau")
    l = next(l for l in erg.loipen if l.source_key == "45988")
    assert l.status == Status.GESCHLOSSEN and l.sperrgrund == "Saisonvorbereitung"
    gruende = {l.sperrgrund for l in erg.loipen}
    assert "Unbekannt" not in gruende and "Saisonende" in gruende
    daten = roh("chiemgau")
    e = next(e for e in daten if str(e.get("tid")) == "45988")
    e["status_text"] = e["status_klassisch_text"] = e["status_skating_text"] = "Geöffnet"
    assert loipe("chiemgau", "45988", daten).sperrgrund is None  # offen: kein Sperrgrund


@pytest.mark.req("P41", ak=4)
def test_p41_schneehoehe_berg_und_tal():
    daten = roh("davos-klosters")
    daten[0]["sht"], daten[0]["shh"] = "35", "60"
    l = loipe("davos-klosters", str(daten[0]["tid"]), daten)
    assert (l.schneehoehe_cm, l.schneehoehe_berg_cm) == (35, 60)
    # leer, None und 0 (Vorgabewert) sind unbekannt
    assert all(l.schneehoehe_cm is None and l.schneehoehe_berg_cm is None for l in lauf("engadin").loipen)


@pytest.mark.req("P41", ak=5)
def test_p41_hund_und_kunstschnee():
    davos = lauf("davos-klosters").loipen
    assert sum(1 for l in davos if l.hund_erlaubt) == 5
    assert sum(1 for l in davos if l.kunstschnee) == 4
    assert all(l.hund_erlaubt is False for l in lauf("goms").loipen)


@pytest.mark.req("P41", ak=6)
def test_p41_einstiege_und_loipengebiet():
    goms = lauf("goms").loipen
    mit = [l for l in goms if l.einstiege]
    assert len(mit) == 36
    e = mit[0].einstiege[0]
    assert e["ort"] and "lat" in e and "lon" in e
    l = next(l for l in lauf("chiemgau").loipen if l.source_key == "45988")
    assert l.loipengebiet == "Loipengebiet Winklmoosalm"


@pytest.mark.req("B33", ak=[1, 2])
def test_b33_redakt_nie_im_ergebnis():
    for key in QUELLEN:
        namen = {str(e.get("redakt") or "").strip() for e in roh(key)} - {"", "System"}
        for l in lauf(key).loipen:
            text = json.dumps(l.__dict__, default=str, ensure_ascii=False)
            assert "redakt" not in text, key
            for name in namen:
                assert name not in text, (key, name)


@pytest.mark.req("P41")
def test_p41_lauf_speichert_neue_felder(session):
    lade_und_abgleichen(session)
    quelle = session.scalar(select(Quelle).where(Quelle.key == "chiemgau"))
    rufe_quelle_ab(session, quelle, fetcher("chiemgau"))
    l = session.scalar(select(Loipe).where(Loipe.quelle_id == quelle.id, Loipe.source_key == "45988"))
    assert l.loipengebiet == "Loipengebiet Winklmoosalm" and l.kunstschnee is False
    z = letzter_zustand(session, l)
    assert z.sperrgrund == "Saisonvorbereitung"
    inzell = session.scalar(select(Loipe).where(Loipe.quelle_id == quelle.id, Loipe.name == "Inzell Dorfloipe"))
    assert letzter_zustand(session, inzell).hinweis == "teilweise Wasser auf der Loipe"


@pytest.mark.req("D21", ak=2)
def test_d21_merkmale_aus_fester_liste():
    gefunden, unbekannt = merkmale_aus(["Einkehrmöglichkeit", "Kostenfrei", "Familientauglich", "Highlight Tour",
                                        "Höhenloipe (Großteil über 1000m)", "Mit Bergbahn/Lift erreichbar",
                                        "Schneesicher", "Panoramablick wie nie"])
    assert gefunden == ["einkehr", "kostenlos", "familientauglich", "hoehenloipe", "bergbahn", "schneesicher"]
    assert unbekannt == ["Panoramablick wie nie"]
    assert set(gefunden) <= set(MERKMALE)


@pytest.mark.req("D21", ak=[1, 3])
def test_d21_handangabe_geht_vor():
    l = Loipe(name="x", source_key="1", source_url="u")
    assert uebernimm_stammdaten(l, {"hoehenmeter": 120, "merkmale": ["einkehr", "quatsch"]}, "berechnet",
                                "https://dem", "2026-11-24") == ["hoehenmeter", "merkmale"]
    assert l.merkmale == ["einkehr"]
    assert l.herkunft["hoehenmeter"] == {"herkunft": "berechnet", "url": "https://dem", "geprueft_am": "2026-11-24"}
    uebernimm_stammdaten(l, {"hoehenmeter": 109}, "quelle", "https://q")
    assert l.hoehenmeter == 109  # Quelle vor berechnet
    uebernimm_stammdaten(l, {"hoehenmeter": 100}, "hand", "https://gemeinde")
    assert uebernimm_stammdaten(l, {"hoehenmeter": 109}, "quelle", "https://q") == []
    assert l.hoehenmeter == 100 and l.herkunft["hoehenmeter"]["herkunft"] == "hand"
    with pytest.raises(ValueError):
        uebernimm_stammdaten(l, {"hoehenmeter": 1}, "geraten")


@pytest.mark.req("D21", ak=4)
def test_d21_stammdaten_aus_yaml(session, tmp_path: Path):
    lade_und_abgleichen(session)
    quelle = session.scalar(select(Quelle).where(Quelle.key == "chiemgau"))
    rufe_quelle_ab(session, quelle, fetcher("chiemgau"))
    (tmp_path / "test.yaml").write_text(yaml.safe_dump({"quellen": {"chiemgau": {"45988": {
        "hoehenmeter": 109, "dauer_min": 80, "merkmale": ["einkehr", "bergbahn"],
        "url": "https://module.tourinfra.com/chiemgau/details.php?id=45988", "geprueft_am": "2026-11-24"}}}}),
        encoding="utf-8")
    assert lade_stammdaten(session, tmp_path) == 1
    l = session.scalar(select(Loipe).where(Loipe.quelle_id == quelle.id, Loipe.source_key == "45988"))
    assert (l.hoehenmeter, l.dauer_min, l.merkmale) == (109, 80, ["einkehr", "bergbahn"])
    assert l.herkunft["dauer_min"]["herkunft"] == "quelle"
    assert lade_stammdaten(session, tmp_path / "fehlt") == 0


@pytest.mark.req("D28", ak=[10])
def test_d28_interne_herkunft_erscheint_nicht_in_den_seitendaten(session):
    """Stefan 23.12.2026: der Wert ist sichtbar, Hinweis und Adresse bleiben in Stammdaten und Datenbank."""
    lade_und_abgleichen(session)
    quelle = session.scalar(select(Quelle).where(Quelle.key == "tannheimer"))
    rufe_quelle_ab(session, quelle, fetcher("tannheimer"))
    l = session.scalars(select(Loipe).where(Loipe.quelle_id == quelle.id, Loipe.active).order_by(Loipe.id)).first()
    l.schwierigkeit, l.rundkurs, l.herkunft = "unbekannt", None, None
    adresse = "https://region.example/tour/1"
    uebernimm_stammdaten(l, {"schwierigkeit": "mittel", "url": adresse, "intern": True}, "hand")
    uebernimm_stammdaten(l, {"rundkurs": True, "url": "https://ort.example/2"}, "hand")
    session.flush()
    assert l.herkunft["schwierigkeit"]["url"] == adresse and l.herkunft["schwierigkeit"]["intern"] is True
    daten = baue(session, datetime(2026, 11, 24, 12, tzinfo=ZoneInfo("Europe/Berlin")), CONFIG_DIR)
    d = next(x for r in daten["regionen"].values() for g in r["gebiete"] for x in g["loipen"] if x["id"] == l.id)
    assert (d["schwierigkeit"], d["rundkurs"]) == ("mittel", True)
    assert set(d["kern_von"]) == {"rundkurs"}
    assert adresse not in json.dumps(daten, default=str)


@pytest.mark.req("D21", ak=4)
def test_d21_berichtigte_und_entfernte_osm_werte_kommen_an(session, tmp_path: Path):
    """Regression 22.12.2026: Stammdaten fuellen nur Luecken, ein falscher OSM-Wert blieb deshalb dauerhaft stehen."""
    lade_und_abgleichen(session)
    quelle = session.scalar(select(Quelle).where(Quelle.key == "chiemgau"))
    rufe_quelle_ab(session, quelle, fetcher("chiemgau"))
    l = session.scalar(select(Loipe).where(Loipe.quelle_id == quelle.id, Loipe.source_key == "45988"))
    l.nachtloipe, l.schwierigkeit, l.rundkurs = True, "schwer", True
    l.herkunft = {"nachtloipe": {"herkunft": "osm"}, "schwierigkeit": {"herkunft": "osm"}, "rundkurs": {"herkunft": "hand"}}

    def schreibe(werte: dict) -> None:
        # ein zweiter Eintrag haelt die Datei gefuellt, auch wenn die Loipe selbst nichts mehr hat
        (tmp_path / "osm.yaml").write_text(yaml.safe_dump({"herkunft": "osm", "quellen": {"chiemgau": {
            "45988": werte, "andere": {"laenge_km": 1.0}}}}), encoding="utf-8")

    assert lade_stammdaten(session, tmp_path / "fehlt") == 0 and l.nachtloipe is True    # ohne Ordner nichts zuruecknehmen
    schreibe({"schwierigkeit": "leicht"})
    lade_stammdaten(session, tmp_path)
    assert (l.nachtloipe, l.schwierigkeit, l.rundkurs) == (None, "leicht", True)         # Handangaben bleiben
    assert "nachtloipe" not in l.herkunft and l.herkunft["schwierigkeit"]["herkunft"] == "osm"
    (tmp_path / "osm.yaml").unlink()
    schreibe({})
    lade_stammdaten(session, tmp_path)
    assert l.schwierigkeit == "unbekannt" and "schwierigkeit" not in l.herkunft


# --- P42: Detailseiten (Schnappschuss 24.11.2026) -------------------------------------------------------------

from loipen.adapters.tourinfra import parse_details  # noqa: E402

DETAILS = Path(__file__).parent / "fixtures" / "recherche-2026-11-24" / "tourinfra"


def detail(name: str, startort: str | None = None) -> dict:
    return parse_details((DETAILS / name).read_text(encoding="utf-8"), startort)


@pytest.mark.req("P42", ak=2)
def test_p42_fakten_der_detailseite():
    d = detail("chiemgau-details-45988.html", "Reit im Winkl                    ")
    assert (d["dauer_min"], d["hoehenmeter"], d["tiefster_punkt_m"], d["hoechster_punkt_m"]) == (80, 109, 1117, 1192)
    assert d["merkmale"] == ["einkehr", "kostenlos", "familientauglich", "hoehenloipe", "bergbahn", "schneesicher"]
    assert "unbekannte_merkmale" not in d  # Ortsname und "Highlight Tour" sind keine Merkmale
    assert d["webcams"][0] == {"name": "Reit im Winkl: Dürrnbachhornweg - Winklmoosalm",
                               "url": "https://www.webcams.travel/webcam/1431329412"}
    assert len(d["webcams"]) == 4
    t = detail("tannheimer-details-155767.html")
    assert (t["dauer_min"], t["hoehenmeter"]) == (270, 430) and "webcams" not in t and "merkmale" not in t


@pytest.mark.req("P42", ak=2)
def test_p42_dauer_null_ist_keine_angabe_und_keine_beschreibung():
    d = detail("engadin-details-210056.html")
    assert "dauer_min" not in d and d["hoehenmeter"] == 88
    for name in DETAILS.glob("*details*.html"):
        werte = json.dumps(parse_details(name.read_text(encoding="utf-8")), ensure_ascii=False)
        assert "Beschreibung" not in werte and "Winklmoos-Alm führt" not in werte  # E-40: kein Fliesstext


@pytest.mark.req("P42", ak=[1, 3, 4])
def test_p42_skript_haelt_abstand_und_holt_nur_neue(monkeypatch, tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("tourinfra_details",
                                                  Path(__file__).parent.parent / "scripts" / "tourinfra_details.py")
    skript = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(skript)
    monkeypatch.setattr(skript, "ZIEL", tmp_path / "tourinfra.yaml")
    abrufe: list[str] = []
    seite = (DETAILS / "tannheimer-details-155767.html").read_text(encoding="utf-8")
    liste = (Path(__file__).parent / "fixtures" / "tannheimer" / "2026-11-13" / "loipenmanager.json").read_text()

    class Fetcher:
        def __init__(self, ua, delay_s):
            assert delay_s >= 5  # AK 1
        def get(self, url):
            abrufe.append(url)
            return liste if "ajax.php" in url else seite
        def close(self):
            pass

    monkeypatch.setattr(skript, "HoeflicherFetcher", Fetcher)
    monkeypatch.setattr(sys, "argv", ["x", "--quelle", "tannheimer"])
    assert skript.main() == 0
    daten = yaml.safe_load((tmp_path / "tourinfra.yaml").read_text(encoding="utf-8"))
    assert daten["herkunft"] == "quelle"
    eintrag = daten["quellen"]["tannheimer"]["155767"]
    assert eintrag["hoehenmeter"] == 430 and eintrag["url"].endswith("details.php?id=155767")  # AK 3
    assert eintrag["geprueft_am"]
    erste = len(abrufe)
    assert erste == 1 + 21
    assert skript.main() == 0
    assert len(abrufe) == erste + 1  # AK 4: nur der Loipenmanager, keine Detailseite noch einmal


import sys  # noqa: E402


# --- P43: tirol.at-Stammdaten ----------------------------------------------------------------------------------

from loipen.adapters.tirolat import parse_detail  # noqa: E402
from tests import test_adapter_tirol as tirol  # noqa: E402

TIROL = Path(__file__).parent / "fixtures" / "tirol" / "2026-11-12"


@pytest.mark.req("P43", ak=[1, 3])
def test_p43_hoechster_punkt_kondition_technik():
    f = parse_detail((TIROL / "dorfloipe-ellmau.html").read_text(encoding="utf-8"))
    assert (f["hoechster_punkt_m"], f["kondition"], f["technik_note"], f["einkehr"]) == (803, 1, 1, True)
    erg, _ = tirol.lauf()
    mit = [l for l in erg.loipen if l.stammdaten]
    assert mit, "der erste Lauf liest Detailseiten"
    assert all(set(l.stammdaten) <= {"hoechster_punkt_m", "kondition", "technik_note", "merkmale"} for l in mit)
    for l in mit:
        assert "Beschreibung" not in json.dumps(l.stammdaten, ensure_ascii=False)


@pytest.mark.req("P43", ak=2)
def test_p43_merkmale_auf_feste_liste():
    gefunden, unbekannt = merkmale_aus(["Beleuchtet", "Beschneit", "Für Familien geeignet", "Loipengütesiegel",
                                        "Rundtour", "Tiroler Langlaufspezialisten"])
    assert gefunden == ["nachtloipe", "kunstschnee", "familientauglich"] and unbekannt == []


@pytest.mark.req("P43", ak=1)
def test_p43_stammdaten_bleiben_ohne_detailseite(session):
    lade_und_abgleichen(session)
    quelle = session.scalar(select(Quelle).where(Quelle.key == "tirol"))
    quelle.config = tirol.konfig()
    rufe_quelle_ab(session, quelle, tirol.fetcher(), jetzt=datetime(2026, 11, 24, 6, tzinfo=BERLIN))
    mit = session.scalars(select(Loipe).where(Loipe.quelle_id == quelle.id, Loipe.hoechster_punkt_m.is_not(None))).all()
    assert mit
    vorher = {l.id: (l.hoechster_punkt_m, l.herkunft["hoechster_punkt_m"]["herkunft"]) for l in mit}
    assert {h for _, h in vorher.values()} == {"quelle"}
    # Ein spaeterer Lauf liest andere Detailseiten; die gespeicherten Werte bleiben
    rufe_quelle_ab(session, quelle, tirol.fetcher(), jetzt=datetime(2026, 11, 24, 9, tzinfo=BERLIN))
    for l in mit:
        session.refresh(l)
        assert (l.hoechster_punkt_m, l.herkunft["hoechster_punkt_m"]["herkunft"]) == vorher[l.id]


@pytest.mark.req("U49")
def test_u49_bestandsaufnahme_zaehlt_zusatzangaben(tmp_path):
    from loipen.bestandsaufnahme import als_markdown, lies_seite

    (tmp_path / "daten").mkdir()
    (tmp_path / "daten.json").write_text(json.dumps({"erzeugt": "2026-11-24", "regionen": [
        {"name": "Testtal", "datei": "daten/testtal.json", "strecken": "strecken/testtal.json"}]}), encoding="utf-8")
    loipe = {"quelle": {"name": "Q"}, "lat": 47.6, "lon": 12.0, "laenge_km": 5}
    gebiete = [
        {"name": "A", "land": "DE", "parkplaetze": [], "loipengebuehr": {"text": "5 €"}, "haltestellen": [{"name": "H"}],
         "webcams": [{"name": "W", "url": "https://x"}], "verleih": [],
         "loipen": [dict(loipe, id=1, hinweis="Spur neu", details={"hoehenmeter": 40, "merkmale": ["einkehr"]}),
                    dict(loipe, id=2, details={"dauer_min": 90})]},
        {"name": "B", "land": "AT", "parkplaetze": [], "verleih": [{"name": "V"}], "loipen": [dict(loipe, id=3)]}]
    (tmp_path / "daten" / "testtal.json").write_text(json.dumps({"gebiete": gebiete}), encoding="utf-8")
    b = lies_seite(tmp_path)
    g = b.gesamt
    assert (g.loipen, g.hoehe, g.dauer, g.merkmale, g.hinweis) == (3, 1, 1, 1, 1)
    md = als_markdown(b)
    assert "| mit Merkmalen | 1 | 1 (33 %) |" in md
    assert "| mit Webcam | 1 | 1 (50 %) |" in md and "| mit Skiverleih | 1 | 1 (50 %) |" in md
    assert "| mit Loipengebühr | 1 | 1 (50 %) |" in md


@pytest.mark.req("B32", ak=[1, 2])
def test_b32_saisonpruefung_listet_handangaben_und_markiert_befunde():
    from datetime import date

    from loipen import saison
    from loipen.konfig import CONFIG_DIR

    heute = date(2026, 11, 24)
    assert saison.winter(heute) == "2026/27" and saison.winter(date(2027, 3, 28)) == "2026/27"
    assert saison.betraege("Tageskarte 7 € · Woche € 25,- · 7,50 EUR") == {7.0, 25.0, 7.5}
    # Pitztal schreibt "Tageskarte: Euro 12,00" (Handrecherche 28.11.2026)
    assert saison.betraege("Tageskarte: Euro 12,00") == {12.0}
    angaben = saison.lade(CONFIG_DIR)
    bay = [a for a in angaben if a.art == "Loipengebühr" and a.url == "https://www.bayrischzell.de/langlaufen"]
    assert bay and bay[0].eur == 7.0
    a = bay[0]
    a.geprueft_am = "2026-11-09"
    assert saison.pruefe(a, 200, "Loipengebühr 7 € pro Tag", heute) == []
    assert saison.pruefe(a, 200, "Loipengebühr 9 € pro Tag", heute) == [
        "Betrag 7 € nicht mehr auf der Seite gefunden, Gebühr prüfen"]
    assert saison.pruefe(a, 404, None, heute) == ["Seite nicht erreichbar (404)"]
    a.geprueft_am = "2025-12-01"
    assert "Prüfdatum 2025-12-01 aus Winter 2025/26" in saison.pruefe(a, 200, "7 €", heute)
    for x in angaben:
        x.befund = saison.pruefe(x, 200, None, heute)
    md = saison.bericht(angaben, heute)
    assert md.startswith("# Saisonprüfung der Handangaben, Winter 2026/27")
    assert "| Gebiet | Art | Angabe | Prüfdatum | Befund | Quelle |" in md
    assert len(md.splitlines()) == len(angaben) + 6
    wf = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "saisonpruefung.yml").read_text(encoding="utf-8")
    assert "cron: \"0 6 3 11 *\"" in wf and "cron: \"0 6 28 3 *\"" in wf and "gh issue create" in wf


@pytest.mark.req("D21", ak=1)
def test_d21_gepflegte_stammdaten_auch_fuer_neue_loipen(tmp_path):
    """Lauf 5: beim ersten Abruf entstehen die Loipen erst nach dem Laden der Konfiguration; die Stammdaten
    muessen trotzdem ankommen (vorher: 1 von 378 tourinfra-Loipen mit Hoehe auf der Seite)."""
    from loipen import ablauf
    from loipen.details import wende_gepflegte_an
    from loipen.models import Loipe

    (tmp_path / "tourinfra.yaml").write_text(yaml.safe_dump({"herkunft": "quelle", "quellen": {"chiemgau": {
        "101089": {"hoehenmeter": 24, "merkmale": ["familientauglich"], "url": "https://x", "geprueft_am": "2026-11-24"}}}}),
        encoding="utf-8")
    loipe = Loipe(source_key="101089", name="Neu")
    assert wende_gepflegte_an(loipe, "chiemgau", tmp_path)
    assert loipe.hoehenmeter == 24 and loipe.merkmale == ["familientauglich"]
    assert not wende_gepflegte_an(Loipe(source_key="1"), "chiemgau", tmp_path)
    src = Path(ablauf.__file__).read_text(encoding="utf-8")
    assert "wende_gepflegte_an(loipe, quelle.key, STAMMDATEN_DIR)" in src


@pytest.mark.req("D25", ak=3)
def test_d25_saisonpruefung_legt_hunde_und_beleuchtung_vor():
    from loipen import saison
    angaben = saison.lade(CONFIG_DIR)
    hunde = [a for a in angaben if a.art == "Hunde"]
    licht = [a for a in angaben if a.art == "Beleuchtung"]
    assert {a.gebiet for a in hunde} >= {"Bayrischzell", "Faistenau"}
    assert any(a.gebiet == "Sachrang" and a.url == "https://www.aschau.de/langlauf" for a in licht)
    tage = {"2026-11-27", "2026-11-28", "2026-12-02", "2026-12-19", "2026-12-23", "2026-12-24"}
    assert all(a.geprueft_am in tage for a in hunde + licht)


@pytest.mark.req("D9", ak=1)
def test_d9_handwebcams_alle_tourinfra_nur_bis_zum_limit():
    from types import SimpleNamespace

    from loipen.generator.daten import WEBCAMS_JE_GEBIET, _webcams

    hand = [{"name": f"H{i}", "url": f"https://hand/{i}"} for i in range(6)]
    auto = [{"name": f"A{i}", "url": f"https://auto/{i}"} for i in range(5)] + [{"name": "doppelt", "url": "https://hand/0"}]
    liste = _webcams(SimpleNamespace(webcams=hand), [{"details": {"webcams": auto}}])
    assert [w["name"] for w in liste] == [f"H{i}" for i in range(6)]  # Handliste ungekuerzt, nichts aufgefuellt
    nur_auto = _webcams(SimpleNamespace(webcams=None), [{"details": {"webcams": auto}}])
    assert len(nur_auto) == WEBCAMS_JE_GEBIET
    eine = _webcams(SimpleNamespace(webcams=hand[:1]), [{"details": {"webcams": auto}}])
    assert [w["name"] for w in eine] == ["H0", "A0", "A1", "A2"]


@pytest.mark.req("D9", ak=1)
def test_d9_sachrang_webcams_aus_der_handrecherche_vom_28_11():
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    cams = gebiete["sachrang"]["webcams"]
    assert cams[0]["url"] == "https://terra-hd.com/sachrang2/"  # die Kamera mit Blick ueber die Loipe zuerst
    terra = [w for w in cams if "terra-hd.com" in w["url"]]
    assert len(terra) == 8 and all(str(w["geprueft_am"]) == "2026-11-28" for w in terra)


@pytest.mark.req("U49")
def test_u49_handwebcams_sind_seiten_keine_rohen_bilder():
    for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]:
        for w in g.get("webcams") or []:
            assert w["url"].startswith(("https://", "http://")), (g["slug"], w)
            assert not w["url"].lower().endswith((".jpg", ".jpeg", ".png", ".webp")), (g["slug"], w)
            assert w.get("name"), (g["slug"], w)


@pytest.mark.req("D25", ak=3)
def test_d25_etappe6_schiestlhofloipe_beleuchtet_und_linkpruefung():
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    licht = gebiete["silberregion-karwendel"]["beleuchtet"][0]
    assert licht["zeiten"] == "Fr und Sa 16:30 bis 21:00 Uhr" and "schiestlhofloipe" in licht["url"]
    # Link-Pruefung 28.11.: terra-hd.de leitet auf terra-hd.com um, eingetragen ist die Zieladresse
    alle = [w["url"] for g in gebiete.values() for w in (g.get("webcams") or [])]
    assert not [u for u in alle if "terra-hd.de/" in u]


@pytest.mark.req("D25", ak=3)
def test_d25_etappe7_schweiz_suedtirol_und_keine_feratel_player_mehr_ausser_hohe_salve():
    from loipen import saison
    angaben = saison.lade(CONFIG_DIR)
    davos = [a for a in angaben if a.gebiet == "Davos"]
    assert {a.art for a in davos} >= {"Webcam", "Hunde", "Beleuchtung"}
    assert any(a.gebiet.startswith("Obergoms") and a.art == "Verleih" for a in angaben)
    assert any(a.gebiet == "Toblach" and a.art == "Verleih" for a in angaben)
    player = [a.url for a in angaben if a.art == "Webcam" and "webtv.feratel.com" in (a.url or "")]
    assert player == ["https://webtv.feratel.com/webtv/?design=v5&cam=5687"]  # Hohe Salve: keine Ansichtsseite bekannt


@pytest.mark.req("D26", ak=[1, 3])
def test_d26_parkinfo_je_gebiet_in_konfig_und_saisonpruefung():
    from loipen import saison
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    pg = gebiete["tannheimer-tal"]["parken_gebiet"]
    assert pg["url"].startswith("https://www.tannheimertal.com") and "lat" not in pg
    parken = [a for a in saison.lade(CONFIG_DIR) if a.art == "Parken"]
    assert {a.gebiet for a in parken} >= {"Tannheimer Tal", "Oberstdorf"}
    assert all(a.url and str(a.geprueft_am) >= "2026-11-28" for a in parken)


@pytest.mark.req("U31", ak=[1])
def test_loipenticket_tannheimer_tal_stimmt_mit_schnappschuss_vom_12_12_2026():
    """Preise gegen echten Schnappschuss von tannheimertal.com/…/loipenticket-preise (Saison 2026/27)."""
    html = (Path(__file__).parent / "fixtures/tannheimer/2026-12-12/loipenticket-preise.html").read_text(encoding="utf8")
    assert "Preis: € 10,00" in html and "Preis: € 120,00" in html
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    for slug in ("tannheimer-tal", "jungholz"):
        gb = gebiete[slug]["loipengebuehr"]
        assert gb["eur"] == 10.0 and "120 €" in gb["text"]
        assert gb["url"].endswith("/loipenticket-preise") and str(gb["geprueft_am"]) == "2026-12-12"
