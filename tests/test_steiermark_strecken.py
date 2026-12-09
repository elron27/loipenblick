"""D28: Streckenverlauf der steiermark.com-Loipen aus dem GPX-Download (Schnappschuss 09.12.2026)."""

from pathlib import Path
from types import SimpleNamespace

import yaml

from loipen.details import uebernimm_stammdaten
from loipen.gpx import MAX_PUNKTE, lies_gpx

FIX = Path(__file__).parent / "fixtures" / "steiermark"
CONFIG = Path(__file__).parent.parent / "config" / "stammdaten" / "steiermark.yaml"


def test_d28_gpx_der_sauschneiderboden_loipe():
    punkte = lies_gpx((FIX / "gpx-2026-12-09" / "36479364.gpx").read_text(encoding="utf-8"))
    assert 2 <= len(punkte) <= MAX_PUNKTE and punkte[0] == [47.18864, 13.98019]


def test_d28_gpx_lon_vor_lat_und_leer():
    assert lies_gpx('<trkpt lon="13.5" lat="47.5"/><trkpt lon="13.6" lat="47.6"/>') == [[47.5, 13.5], [47.6, 13.6]]
    assert lies_gpx("<gpx></gpx>") == []


def test_d28_alle_steiermark_loipen_haben_eine_strecke():
    inhalt = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    strecken = inhalt["quellen"]["steiermark"]
    assert len(strecken) >= 85 and inhalt["herkunft"] == "quelle"
    assert all(len(v["verlauf"]) >= 2 and v["url"].startswith("https://www.steiermark.com/") for v in strecken.values())


def test_d28_verlauf_wird_nur_in_leere_loipen_uebernommen():
    loipe = SimpleNamespace(verlauf=None, herkunft=None)
    gesetzt = uebernimm_stammdaten(loipe, {"verlauf": [[47.1, 13.1], [47.2, 13.2]]}, "quelle", "https://x/", "2026-12-09")
    assert gesetzt == ["verlauf"] and loipe.verlauf["coordinates"] == [[13.1, 47.1], [13.2, 47.2]]
    assert loipe.herkunft["verlauf"]["herkunft"] == "quelle"
    eigen = SimpleNamespace(verlauf={"type": "LineString", "coordinates": [[1, 2], [3, 4]]}, herkunft=None)
    assert uebernimm_stammdaten(eigen, {"verlauf": [[47.1, 13.1], [47.2, 13.2]]}, "quelle") == []


def _seite(name):
    return (FIX / "details-2026-12-09" / name).read_text(encoding="utf-8")


def test_d28_text_technik_rundkurs_flutlicht_aus_echten_seiten():
    from loipen.steiermark_text import werte_aus_beschreibung as w
    assert w(_seite("324614.html"), "Talloipe Laßnitz") == {"technik": "beides"}            # doppelt gespurt (klassisch und Skater)
    assert w(_seite("59833194.html"), "Hausloipe Hinterwildalpen") == {"technik": "beides", "rundkurs": True}  # "Talrunde", "Klassisch & Skating"
    assert w(_seite("7187609.html"), "Nachtloipe")["nachtloipe"] is True                    # "abends beleuchtet"
    assert w(_seite("36479364.html"), "Sauschneiderboden Loipe")["rundkurs"] is True        # "Rundkurs von etwa 1,2 km"
    assert w("<html>nichts</html>") == {}


def test_d28_hinweis_wird_an_der_herkunft_gespeichert():
    loipe = SimpleNamespace(verlauf=None, herkunft=None, nachtloipe=None)
    uebernimm_stammdaten(loipe, {"nachtloipe": False, "hinweise": {"nachtloipe": "Beschreibung nennt keine Beleuchtung"}}, "quelle")
    assert loipe.nachtloipe is False and loipe.herkunft["nachtloipe"]["hinweis"] == "Beschreibung nennt keine Beleuchtung"
