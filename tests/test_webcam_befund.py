"""D19 AK 10 (Stefan 20.12.2026): Weissanteil der Webcam mittags als Hinweis bei grauen Loipen.

Die Bilder sind kuenstlich erzeugt: echte Webcam-Bilder gehoeren den Betreibern und kommen nicht ins Repo
(E-40). Die Schwellen wurden am 20.12.2026 an echten Bildern (Sachrang, Schleching, Tuxertal, Wallberg)
geprueft, siehe loipen/webcam.py.
"""
import io
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from jinja2 import ChainableUndefined, Environment, FileSystemLoader
from PIL import Image, ImageDraw

from loipen import generator, webcam
from loipen.generator import VORLAGEN
from loipen.models import WebcamBefund

from tests.test_plausibel import CONFIG_DIR, JETZT, Welt, baue, loipen_nach_name

BERLIN = ZoneInfo("Europe/Berlin")
MITTAG = datetime(2026, 12, 20, 12, 5, tzinfo=BERLIN)
BEREICH = [0.0, 0.6, 1.0, 1.0]
STATIC = Path(generator.__file__).parent / "static"


def bild(boden=(240, 242, 245), himmel=(40, 60, 40), streifen=None) -> bytes:
    """Oben dunkler Wald/Himmel, unten der Boden; streifen = Anteil des Bodens in Gruen."""
    im = Image.new("RGB", (400, 225), himmel)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 135, 400, 225), fill=boden)
    if streifen:
        d.rectangle((0, 135, int(400 * streifen), 225), fill=(70, 120, 50))
    puffer = io.BytesIO()
    im.save(puffer, "JPEG", quality=95)
    return puffer.getvalue()


@pytest.mark.req("D19", ak=10)
@pytest.mark.parametrize("url, erwartet", [
    ("https://www.foto-webcam.eu/webcam/schleching/", "https://www.foto-webcam.eu/webcam/schleching/current/720.jpg"),
    ("https://www.foto-webcam.org/webcam/kreuth/", "https://www.foto-webcam.org/webcam/kreuth/current/720.jpg"),
    ("https://terra-hd.com/sachrang2/", "https://terra-hd.com/sachrang2/img/current/400.jpg"),
    ("https://www.feratel.com/en/webcams/germany/bavaria/aschau-kampenwandbahn-3010", None),
])
def test_d19_bildadresse_nur_fuer_webcams_mit_direktem_bild(url, erwartet):
    assert webcam.bild_url(url) == erwartet


@pytest.mark.req("D19", ak=10)
@pytest.mark.parametrize("daten, befund", ids=["schnee", "wiese", "wenig", "nacht", "nebel"], argvalues=[
    (bild(), webcam.SCHNEE),
    (bild(boden=(70, 120, 50), himmel=(200, 205, 215)), webcam.KEIN),  # gruene Wiese, heller Himmel
    (bild(streifen=0.8), webcam.WENIG),  # 20 % Schnee
    (bild(boden=(30, 30, 35), himmel=(20, 20, 25)), webcam.UNKLAR),  # Nacht
    (bild(boden=(180, 180, 182), himmel=(170, 170, 172)), webcam.UNKLAR),  # Nebel: kaum Kontrast
])
def test_d19_weissanteil_im_ausschnitt(daten, befund):
    assert webcam.auswerten(daten, BEREICH)[0] == befund


class Kamera:
    def __init__(self, daten: bytes, aufnahme: datetime | None):
        self.daten, self.aufnahme, self.abgerufen = daten, aufnahme, []

    def get_bild(self, url):
        self.abgerufen.append(url)
        kopf = {"last-modified": format_datetime(self.aufnahme.astimezone(timezone.utc), usegmt=True)} if self.aufnahme else {}
        return self.daten, kopf


def _welt_mit_webcams(session):
    w = Welt(session)
    g = w.gebiet("sachrang", schnee_cm=50.0)  # genug Schnee: offene Meldung bleibt offen
    g.webcams = [{"name": "Sachrang-Loipe", "url": "https://terra-hd.com/sachrang2/", "weissanteil": BEREICH},
                 {"name": "Gipfel", "url": "https://terra-hd.com/hochfelln/"},  # ohne Ausschnitt: nie ausgewertet
                 {"name": "Seilbahn", "url": "https://www.feratel.com/x-3010", "weissanteil": BEREICH}]  # kein Bild
    session.flush()
    return w, g


@pytest.mark.req("D19", ak=10)
def test_d19_mittags_nur_ausgesuchte_webcams_mit_frischem_bild(session):
    _, g = _welt_mit_webcams(session)
    kamera = Kamera(bild(boden=(70, 120, 50), himmel=(200, 205, 215)), MITTAG - timedelta(minutes=10))
    assert webcam.aktualisiere(session, kamera, MITTAG.replace(hour=9)) == 0  # morgens nicht
    # stehengebliebene Kamera (Bild von gestern Abend) zaehlt nicht
    webcam.aktualisiere(session, Kamera(bild(), MITTAG - timedelta(hours=15)), MITTAG - timedelta(minutes=30))
    assert session.get(WebcamBefund, "https://terra-hd.com/sachrang2/").befund == webcam.UNKLAR
    assert webcam.aktualisiere(session, kamera, MITTAG) == 1
    assert kamera.abgerufen == ["https://terra-hd.com/sachrang2/img/current/400.jpg"]
    b = session.get(WebcamBefund, "https://terra-hd.com/sachrang2/")
    assert b.befund == webcam.KEIN and b.weiss_anteil == 0.0 and b.gebiet_slug == "sachrang"


@pytest.mark.req("D19", ak=10)
def test_d19_kaputte_webcam_stoert_den_lauf_nicht(session):
    _welt_mit_webcams(session)

    class Kaputt:
        def get_bild(self, url):
            raise TimeoutError

    assert webcam.aktualisiere(session, Kaputt(), MITTAG) == 0


@pytest.mark.req("D19", ak=10)
def test_d19_hinweis_nur_bei_grauen_loipen_und_nur_heute(session):
    w, g = _welt_mit_webcams(session)
    w.loipe(g, "Sachrang-Loipe", "bayerwald", 1, status="unbekannt")
    w.loipe(g, "Offene Loipe", "bayerwald", 1, status="offen")
    session.add(WebcamBefund(url="https://terra-hd.com/sachrang2/", gebiet_slug="sachrang", name="Sachrang-Loipe",
                             aufnahme_at=JETZT - timedelta(minutes=7), geprueft_at=JETZT, befund=webcam.KEIN,
                             weiss_anteil=0.02))
    session.flush()
    loipen = loipen_nach_name(baue(session, JETZT, CONFIG_DIR))
    assert loipen["Sachrang-Loipe"]["webcam_befund"]["text"] == "kein Schnee laut Webcam"
    assert loipen["Sachrang-Loipe"]["webcam_befund"]["zeit"] == "12:05"
    assert loipen["Sachrang-Loipe"]["status"] == "unbekannt"  # nur ein Hinweis, der Zustand bleibt
    assert loipen["Offene Loipe"]["status"] == "offen" and "webcam_befund" not in loipen["Offene Loipe"]
    morgen = loipen_nach_name(baue(session, JETZT + timedelta(days=1), CONFIG_DIR))
    assert "webcam_befund" not in morgen["Sachrang-Loipe"]


@pytest.mark.req("D19", ak=10)
def test_d19_webcam_hinweis_in_app_und_statischer_seite():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "webcamBadge(l)" in js and 'id="webcam-befund"' in js and "<summary>Details</summary>" in js
    env = Environment(loader=FileSystemLoader(VORLAGEN), autoescape=True, undefined=ChainableUndefined)
    l = {"status": "unbekannt", "quelle": {"name": "Q"}, "sonder": None, "veraltet": False,
         "webcam_befund": {"text": "kein Schnee laut Webcam", "name": "Sachrang-Loipe", "zeit": "12:00",
                           "url": "https://terra-hd.com/sachrang2/", "weiss_anteil": 0.02}}
    html = env.get_template("loipe.html.j2").render(l=l, wort="Unbekannt", symbol="", kacheln=[], g={"name": "G"})
    assert "Kein Schnee laut Webcam.</b>" in html and "Webcam ansehen" in html and "<summary>Details</summary>" in html
    assert "2 % des Talbodens" in html  # erst unter Details (Stefan 20.12.2026)
    assert 'href="https://terra-hd.com/sachrang2/"' in html


@pytest.mark.req("D19", ak=10)
def test_d19_nebel_spaeter_loescht_klaren_befund_nicht_und_erste_kamera_gilt(session):
    """Zweitpruefung: ein Nebelbild um 13 Uhr ueberschrieb den Befund von 12 Uhr; bei Widerspruch gilt die
    zuerst gelistete Kamera, nicht immer "kein Schnee"."""
    _, g = _welt_mit_webcams(session)
    g.webcams = [{"name": "Ueber der Loipe", "url": "https://terra-hd.com/sachrang2/", "weissanteil": BEREICH},
                 {"name": "Ortsmitte", "url": "https://terra-hd.com/sachrang/", "weissanteil": BEREICH}]
    session.flush()
    gruen = bild(boden=(70, 120, 50), himmel=(200, 205, 215))

    class Zwei:
        def __init__(self, loipe, ort, aufnahme):
            self.bilder, self.aufnahme = {"sachrang2": loipe, "sachrang": ort}, aufnahme

        def get_bild(self, url):
            kopf = {"last-modified": format_datetime(self.aufnahme.astimezone(timezone.utc), usegmt=True)}
            return self.bilder[url.split("/")[3]], kopf

    webcam.aktualisiere(session, Zwei(bild(), gruen, MITTAG - timedelta(minutes=5)), MITTAG)
    assert webcam.befunde_heute(session, MITTAG)["sachrang"]["befund"] == webcam.SCHNEE  # erste Kamera
    nebel = bild(boden=(180, 180, 182), himmel=(170, 170, 172))
    spaeter = MITTAG + timedelta(hours=1)
    webcam.aktualisiere(session, Zwei(nebel, nebel, spaeter - timedelta(minutes=5)), spaeter)
    assert webcam.befunde_heute(session, spaeter)["sachrang"]["befund"] == webcam.SCHNEE


@pytest.mark.req("D19", ak=10)
def test_d19_riesiges_webcambild_wird_nicht_entpackt(monkeypatch):
    monkeypatch.setattr(webcam, "MAX_PIXEL", 100)
    assert webcam.auswerten(bild(), BEREICH) == (webcam.UNKLAR, None)
