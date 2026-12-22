"""P57: Chiemgau Tourismus (chiemsee-chiemgau.info), Schnappschuss vom 17.12.2026 (Listen und Detailseiten gekürzt)."""

import pytest

from loipen.adapters import ADAPTERS
from loipen.adapters.chiemgau_web import ChiemgauWebAdapter, parse_detail, technik_aus
from loipen.fetcher import HttpFehler
from loipen.models import Schwierigkeit, Status, Technik
from tests.helpers import FixtureFetcher, SEITEN_QUELLEN
from tests.test_nordschwarzwald import lauf, quelle


@pytest.mark.req("P57", ak=1)
def test_p57_79_loipen_mit_status_aus_liste_und_detailseiten():
    r = lauf("chiemgau-web", ChiemgauWebAdapter())
    assert isinstance(ADAPTERS["chiemgau_web"], ChiemgauWebAdapter)
    assert len(r.loipen) == 79 and not r.warnungen and r.vollstaendig
    assert len({d.source_key for d in r.loipen}) == 79
    assert not [d for d in r.loipen if d.unbekannte_begriffe]
    zahl = {s: sum(1 for d in r.loipen if d.status == s) for s in Status}
    assert zahl[Status.OFFEN] == 13 and zahl[Status.EINGESCHRAENKT] == 3 and zahl[Status.GESCHLOSSEN] > 40
    assert sum(zahl.values()) == 79
    sonne = next(d for d in r.loipen if d.name == "Sonnen-Loipe")
    assert sonne.status == Status.OFFEN and sonne.status_rohtext == "präpariert"
    assert sonne.gebiet_slug == "reit-im-winkl" and sonne.startpunkt == "Langlaufstadion"
    assert sonne.laenge_km == pytest.approx(3.4, abs=0.05) and sonne.schwierigkeit == Schwierigkeit.LEICHT
    assert sonne.lat == pytest.approx(47.67, abs=0.05) and sonne.verlauf and len(sonne.verlauf) > 5
    assert sonne.source_url == "https://www.chiemsee-chiemgau.info/sonnen-loipe"


@pytest.mark.req("P57", ak=1)
def test_p57_status_nicht_praepariert_ist_geschlossen_bedingt_nutzbar_eingeschraenkt_ohne_angabe_unbekannt():
    r = lauf("chiemgau-web", ChiemgauWebAdapter())
    nach = {d.name: d for d in r.loipen}
    assert nach["Andi-Birnbacher-Loipe"].status == Status.GESCHLOSSEN
    anschluss = next(d for n, d in nach.items() if n.startswith("Anschlussloipe Dreiseengebiet"))
    assert anschluss.status == Status.EINGESCHRAENKT and anschluss.status_rohtext == "Bedingt nutzbar"
    assert "|" not in anschluss.name  # "| 2,3 km" gehört nicht zum Namen
    leer = nach["Baumgarten - Raiten"]
    assert leer.status == Status.UNBEKANNT and leer.status_rohtext is None
    assert {d.gebiet_slug for d in r.loipen} == {
        "reit-im-winkl", "ruhpolding", "inzell", "schleching", "unterwoessen", "marquartstein-grassau", "bergen", "siegsdorf", "chieming"}


@pytest.mark.req("P57", ak=2)
def test_p57_fehlende_seiten_gelten_als_unvollstaendig_und_ohne_ort_wird_die_loipe_uebersprungen():
    q = quelle("chiemgau-web")

    class OhneDetail(FixtureFetcher):
        def get(self, url):
            if url.endswith("/sonnen-loipe"):
                raise HttpFehler(url, 503)
            if url.endswith("?page=3"):
                raise HttpFehler(url, 503)
            return super().get(url)

    f = OhneDetail("chiemgau-web", q["base_url"], seiten=SEITEN_QUELLEN["chiemgau-web"])
    r = ChiemgauWebAdapter().run(q["base_url"], q["config"], f)
    assert not r.vollstaendig and any("Seite 3" in w for w in r.warnungen) and any("Sonnen-Loipe" in w for w in r.warnungen)
    assert len(r.loipen) < 79
    assert "Sonnen-Loipe" not in [d.name for d in r.loipen]  # ohne Ort nicht ins Standardgebiet schieben
    assert parse_detail("<html></html>") == {}


@pytest.mark.req("P57", ak=3)
def test_p57_quelle_hat_beleg_bedingung_und_rang():
    q = quelle("chiemgau-web")
    n = q["nutzung"]
    assert n["erlaubnis"] == "liegt_vor" and n["beleg"] == "docs/erlaubnisse/chiemgau-2026-12-08.md"
    assert "nicht kommerziell" in n["bedingung"] and q["rang"] == 2 and q["adapter"] == "chiemgau_web"


@pytest.mark.req("P57", ak=2)
def test_p57_mehr_seiten_als_erwartet_werden_gelesen_und_gemeldet():
    q = quelle("chiemgau-web")
    seiten = dict(SEITEN_QUELLEN["chiemgau-web"])
    f0 = FixtureFetcher("chiemgau-web", q["base_url"], seiten=seiten)
    # Die Konfiguration kennt nur 7 Seiten, die Quelle hat 8: Seite 8 wird trotzdem gelesen und gemeldet
    r = ChiemgauWebAdapter().run(q["base_url"], {**q["config"], "seiten": 7}, f0)
    assert len(r.loipen) == 79 and any("Mehr Seiten als erwartet" in w for w in r.warnungen)


@pytest.mark.req("P57", ak=3)
def test_p57_offen_ohne_zeitstempel_ist_eine_bewusste_ausnahme_von_stefan():
    """20.12.2026: Der Status der Chiemgau-Website hat keinen Zeitstempel; Stefan will ihn trotzdem als offen zeigen."""
    assert quelle("chiemgau-web")["config"]["offen_beleg"] == "quelle_belegt"


@pytest.mark.req("P57", ak=4)
def test_p57_technik_und_beleuchtung_aus_den_texten_der_detailseite():
    """Untertitel und Beschreibung wurden am 22.12.2026 an die gekürzten Detailseiten angehängt (echt, kein Mock)."""
    r = lauf("chiemgau-web", ChiemgauWebAdapter())
    zahl = {t: sum(1 for d in r.loipen if d.technik == t) for t in Technik}
    assert zahl == {Technik.BEIDES: 57, Technik.KLASSISCH: 9, Technik.SKATING: 4, Technik.UNBEKANNT: 9}
    nach = {d.name: d for d in r.loipen}
    assert nach["Drei Seen Loipe"].technik == Technik.BEIDES
    assert nach["Grenzlandloipe"].technik == Technik.KLASSISCH
    # "schließen Sie an die Skating-Rundloipe an" sagt nichts über die Aufstiegsspur selbst
    assert next(d for n, d in nach.items() if n.startswith("Aufstiegsloipe")).technik == Technik.KLASSISCH
    assert nach["Sichernwiese"].technik == Technik.UNBEKANNT
    assert {n for n, d in nach.items() if d.nachtloipe} == {
        "Ettenhausen- / Nachtloipe", "Fürbergloipe", "Inzell Nachtloipe am Campingplatz",
        "Nr. 10a Flutlicht-Loipe klassisch + skating", "Rundkurs Eisenärzt"}
    assert nach["Spitzberg-Loipe"].nachtloipe is None  # führt nur an der Flutlicht-Loipe vorbei


@pytest.mark.parametrize("texte,technik", [
    (("Skating • Panorama", "Nr. 12", "Daten der Tour: 10 km - klassisch/Skating Beschreibung der Tour: x"), Technik.SKATING),
    (("Sonnige Loipe", "Runde", "Lauftechnik: 3 von 5"), Technik.UNBEKANNT),
    (("", "Runde", "Dort schließen Sie an die Skating-Rundloipe an."), Technik.UNBEKANNT),
    (("", "Runde", "Sie wird sowohl skating als auch klassisch gespurt."), Technik.BEIDES),
    (("", "Runde", "Technik: klassisch, kein Skating"), Technik.KLASSISCH),
    (("", "Runde", "Anschluss an die Loipe Moor: klassisch und Skating möglich."), Technik.UNBEKANNT),
])
@pytest.mark.req("P57", ak=4)
def test_p57_technik_nur_bei_aussage_ueber_die_loipe(texte, technik):
    assert technik_aus(*texte) == technik
