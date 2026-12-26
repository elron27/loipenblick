"""Langlaeufer-Meldungen auf der NAS-Seite (E-46): Schalter und Dateien (M9), Uebernahme der festen Felder (M8),
Push mit Loeschlink bei Ausfall des Webspace-Push (M5 AK 4), Regeln und Datenschutz (M10), Upload (M7 AK 3).
Der PHP-Teil steht in test_meldungen_php.py."""

import json
import re
from contextlib import contextmanager
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import httpx
import pytest
from sqlalchemy import select

from loipen import generator, mailabo
from loipen.generator import abo as abo_vorlage
from loipen.mailabo import AboKonfig
from loipen.models import LanglaufMeldung, Loipe
from loipen.upload import freigegeben
from tests.helpers import lade_alle_fixtures

JETZT = datetime(2026, 12, 10, 8, 0, tzinfo=ZoneInfo("Europe/Berlin"))
CFG = AboKonfig(seite_url="https://loipen.example", schluessel="geheimer-schluessel", absender="abo@loipen.example")
RECHT = {"name": "Erika Muster", "anschrift": "Musterweg 1|83700 Rottach-Egern", "email": "kontakt@example.org"}
AN = abo_vorlage.MeldungenKonfig(aktiv=True, ntfy_url="https://ntfy.example/stefan")


def einstellungen(**kw):
    basis = dict(meldungen_aktiv=False, meldungen_oeffentlich=False, meldungen_vorab_freigabe=False,
                 meldungen_stunden=72, oeffentlich=False, ntfy_url="https://ntfy.example/stefan",
                 meldungen_passwort=None, zaehler_passwort=None)
    return SimpleNamespace(**{**basis, **kw})


def langlauf(id_="0123456789abcdef", **kw):
    e = {"typ": "langlauf_meldung", "id": id_, "ziel": "l:1", "gebiet": "tegernsee",
         "zeit": "2026-12-10T08:00:00+00:00", "wann": "jetzt", "spur": "frisch", "schnee": "griffig", "mit_text": True}
    return {**e, **kw}


# ---------- M9: Schalter ----------

@pytest.mark.req("M9", ak=[1, 3])
@pytest.mark.parametrize("kw,aktiv", [
    ({}, False),
    ({"meldungen_aktiv": True}, True),                                   # Testseite
    ({"meldungen_aktiv": True, "oeffentlich": True}, False),            # oeffentliche Seite braucht den zweiten Schalter
    ({"meldungen_aktiv": True, "oeffentlich": True, "meldungen_oeffentlich": True}, True),
    ({"meldungen_oeffentlich": True, "oeffentlich": True}, False),
])
def test_m9_schalter_testseite_und_oeffentlich(kw, aktiv):
    assert abo_vorlage.MeldungenKonfig.aus_settings(einstellungen(**kw)).aktiv is aktiv


@pytest.mark.req("M9", ak=1)
def test_m9_ohne_schalter_keine_skripte_und_kein_knopf(session, tmp_path):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    d = abo_vorlage.dateien(session, CFG)
    assert not abo_vorlage.MELDE_SKRIPTE & {k.removeprefix("abo/") for k in d}
    assert "abo/meldeziele.php" not in d
    assert "'meldungen_aktiv' => '0'" in d["abo/einstellungen.php"].decode()
    assert "ntfy.example" not in d["abo/einstellungen.php"].decode()
    generator.erzeuge(session, tmp_path, JETZT, rechtliches=RECHT, abo_dateien=d)
    assert json.loads((tmp_path / "daten.json").read_text())["meldungen"] is False
    assert "Meldungen von Langläufern" not in (tmp_path / "datenschutz.html").read_text(encoding="utf-8")


@pytest.mark.req("M9", ak=[1, 2])
@pytest.mark.req("M2", ak=1)
def test_m9_mit_schalter_skripte_ziele_und_einstellungen(session):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    d = abo_vorlage.dateien(session, CFG, meldungen=abo_vorlage.MeldungenKonfig(
        aktiv=True, vorab=True, stunden=48, ntfy_url="https://ntfy.example/stefan"))
    assert {f"abo/{n}" for n in abo_vorlage.MELDE_SKRIPTE} <= set(d)
    einst = d["abo/einstellungen.php"].decode()
    for teil in ("'meldungen_aktiv' => '1'", "'meldungen_vorab' => '1'", "'meldungen_stunden' => '48'",
                 "'meldungen_ntfy' => 'https://ntfy.example/stefan'"):
        assert teil in einst, teil
    melde = d["abo/meldeziele.php"].decode()
    from loipen.models import Gebiet
    loipe = session.scalar(select(Loipe).join(Gebiet).where(Loipe.active, Gebiet.slug == "bayrischzell").limit(1))
    assert f"'l:{loipe.id}' => '{loipe.gebiet.slug}'" in melde
    assert "'g:bayrischzell' => 'bayrischzell'" in melde


@pytest.mark.req("M2", ak=1)
def test_m2_meldeziele_nur_fuer_bekannte_ziele(session):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    loipe = session.scalar(select(Loipe).limit(1))
    z = abo_vorlage.meldeziele(session, {f"l:{loipe.id}": "x", "g:irgendwo": "y", "l:999999": "z", "q:1": "w"})
    assert z == {f"l:{loipe.id}": loipe.gebiet.slug, "g:irgendwo": "irgendwo"}


# ---------- M10 und M3 in der Seite ----------

@pytest.mark.req("M10", ak=[1, 2, 3])
@pytest.mark.req("M3", ak=4)
def test_m10_regeln_und_datenschutz_mit_meldungen(session, tmp_path):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    d = abo_vorlage.dateien(session, CFG, meldungen_an="kontakt@example.org",
                            meldungen=abo_vorlage.MeldungenKonfig(aktiv=True, stunden=48))
    generator.erzeuge(session, tmp_path, JETZT, rechtliches=RECHT, abo_dateien=d)
    assert json.loads((tmp_path / "daten.json").read_text())["meldungen"] is True
    ds = (tmp_path / "datenschutz.html").read_text(encoding="utf-8")
    for teil in ('id="langlaeufer-meldungen"', "samt Text sofort für alle Besucher sichtbar", "nach 48 Stunden",
                 "ntfy", "Art. 6 Abs. 1 lit. f DSGVO", "höchstens 24 Stunden", "hinweise.html#regeln-meldungen"):
        assert teil in ds, teil
    hw = (tmp_path / "hinweise.html").read_text(encoding="utf-8")
    assert "passwortgeschützten Übersicht" not in ds  # ohne Passwort keine Uebersicht, also auch kein Satz dazu
    for teil in ('id="regeln-meldungen"', "Sie erscheinen sofort", "Ich halte die Regeln ein", "ändert ihn nie", "Keine Personen", "Keine Werbung, keine Links",
                 "beanstanden", "nach 48 Stunden"):
        assert teil in hw, teil


@pytest.mark.req("M10", ak=[2, 4])
def test_m10_datenschutz_nennt_uebersicht_und_vorab_freigabe(session, tmp_path):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    d = abo_vorlage.dateien(session, CFG, meldungen=abo_vorlage.MeldungenKonfig(aktiv=True, vorab=True, passwort=PASSWORT))
    generator.erzeuge(session, tmp_path, JETZT, rechtliches=RECHT, abo_dateien=d)
    ds = (tmp_path / "datenschutz.html").read_text(encoding="utf-8")
    for teil in ("ein Text erst nach unserer Prüfung", "passwortgeschützten Übersicht", "nach 24 Stunden endgültig entfernt",
                 "höchstens 30 Tage", "Anmeldung zur Übersicht der Meldungen (nur für den Betreiber)"):
        assert teil in ds, teil
    assert "Texte zeigen wir erst, nachdem wir sie gelesen haben" in (tmp_path / "hinweise.html").read_text(encoding="utf-8")


# ---------- M11: Uebersicht des Betreibers ----------

PASSWORT = "nur-fuer-den-test-1"


@pytest.mark.req("M11", ak=1)
def test_m11_uebersicht_nur_mit_passwort_und_ohne_klartext(session):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    for passwort in (None, "zu-kurz"):
        d = abo_vorlage.dateien(session, CFG, meldungen=abo_vorlage.MeldungenKonfig(aktiv=True, passwort=passwort))
        assert not {f"abo/{n}" for n in abo_vorlage.PRUEF_SKRIPTE} & set(d)
        assert "pruefen_" not in d["abo/einstellungen.php"].decode()
    d = abo_vorlage.dateien(session, CFG, meldungen=abo_vorlage.MeldungenKonfig(aktiv=True, passwort=PASSWORT))
    assert {f"abo/{n}" for n in abo_vorlage.PRUEF_SKRIPTE} <= set(d)
    assert "'pruefen_pbkdf2' => '" in d["abo/einstellungen.php"].decode()
    assert not [n for n, inhalt in d.items() if PASSWORT.encode() in inhalt]
    # ohne Meldungen auch mit Passwort keine Uebersicht
    aus = abo_vorlage.dateien(session, CFG, meldungen=abo_vorlage.MeldungenKonfig(aktiv=False, passwort=PASSWORT))
    assert not {f"abo/{n}" for n in abo_vorlage.PRUEF_SKRIPTE} & set(aus)


@pytest.mark.req("M11", ak=1)
def test_m11_eigenes_passwort_vor_zaehler_passwort():
    def passwort(**kw):
        return abo_vorlage.MeldungenKonfig.aus_settings(einstellungen(meldungen_aktiv=True, **kw)).passwort
    assert passwort(zaehler_passwort="zaehler-passwort") == "zaehler-passwort"
    assert passwort(zaehler_passwort="zaehler-passwort", meldungen_passwort=PASSWORT) == PASSWORT
    assert passwort() is None


@pytest.mark.req("M11", ak=1)
def test_m11_dateien_sind_am_webspace_erlaubt():
    """Eine Datei, die in der .htaccess fehlt, antwortet mit 403 (so fehlten die Meldungen bis 22.12.2026)."""
    htaccess = (abo_vorlage.PHP / ".htaccess").read_text(encoding="utf-8")
    muster = re.findall(r'<FilesMatch "([^"]+)">', htaccess)
    assert len(muster) == 4 and muster[:2] == muster[2:]  # Apache 2.4 und aelter
    erlaubt = re.compile("|".join(muster[:2]))
    for name in ("pruefen.php", "pruefen.js", "pruefen.css", "meldung.php", "export.php"):
        assert erlaubt.search(name) and freigegeben(f"abo/{name}"), name
    for name in ("_pruefen.php", "_meldungen.php", "einstellungen.php", "ziele.php", "pruefen.js.bak"):
        assert not erlaubt.search(name), name
    assert not freigegeben("abo/daten/hinweise_besucher.php")


# ---------- M7 AK 3: Daten des Webspace werden nie hochgeladen ----------

@pytest.mark.req("M7", ak=3)
def test_m7_daten_der_meldungen_werden_nie_hochgeladen():
    assert freigegeben("abo/meldung.php") and freigegeben("abo/meldeziele.php")
    assert not freigegeben("abo/daten/langlauf_meldungen.php")
    assert not freigegeben("abo/daten/limits.php")


# ---------- M8: Uebernahme am NAS ----------

@pytest.mark.req("M8", ak=[1, 2])
def test_m8_feste_felder_werden_uebernommen_ohne_text(session):
    e = langlauf(text="darf nie ankommen", a="hash")
    erg = mailabo.uebernimm(session, [e, dict(e)])  # doppelt schadet nicht
    assert erg.langlauf == 1 and erg.langlauf_push == []
    m = session.get(LanglaufMeldung, e["id"])
    assert (m.ziel, m.gebiet, m.wann, m.spur, m.schnee, m.mit_text, m.entfernt) == (
        "l:1", "tegernsee", "jetzt", "frisch", "griffig", True, False)
    assert not hasattr(m, "text")
    assert set(LanglaufMeldung.__table__.columns.keys()) == {
        "id", "ziel", "gebiet", "zeit", "wann", "spur", "schnee", "mit_text", "entfernt"}


@pytest.mark.req("M1", ak=7)
@pytest.mark.req("M8", ak=1)
def test_m1_mehrfachauswahl_wird_uebernommen_und_als_push_lesbar(session):
    e = langlauf(spur="frisch,keine", schnee="griffig,eisig", loeschlink="https://x/l", name="Ringsee")
    erg = mailabo.uebernimm(session, [e])
    assert erg.langlauf == 1
    m = session.get(LanglaufMeldung, e["id"])
    assert (m.spur, m.schnee) == ("frisch,keine", "griffig,eisig")
    titel, text = mailabo.langlauf_als_push(e)
    assert "Ringsee: frisch gespurt + nicht gespurt, griffig + eisig (gerade eben)" in text


@pytest.mark.req("M1", ak=7)
@pytest.mark.parametrize("kaputt", [{"spur": ""}, {"spur": "frisch,frisch"}, {"schnee": "griffig,toll"}, {"spur": "frisch,"},
                                    {"schnee": ["griffig"]}])
def test_m1_mehrfachauswahl_ungueltig_wird_ignoriert(session, kaputt):
    assert mailabo.uebernimm(session, [langlauf(**kaputt)]).langlauf == 0


@pytest.mark.req("M8", ak=1)
@pytest.mark.parametrize("kaputt", [{"id": "kurz"}, {"id": "Z" * 16}, {"ziel": "x:1"}, {"gebiet": ""},
                                    {"spur": "super"}, {"wann": "morgen"}, {"schnee": None}])
def test_m8_ungueltige_eintraege_werden_ignoriert(session, kaputt):
    erg = mailabo.uebernimm(session, [langlauf(**kaputt)])
    assert erg.langlauf == 0
    assert session.scalar(select(LanglaufMeldung)) is None


@pytest.mark.req("M8", ak=3)
def test_m8_entfernte_meldung_wird_markiert(session):
    mailabo.uebernimm(session, [langlauf()])
    mailabo.uebernimm(session, [{"typ": "langlauf_meldung_entfernt", "id": "0123456789abcdef"},
                                {"typ": "langlauf_meldung_entfernt", "id": "ffffffffffffffff"}])
    assert session.get(LanglaufMeldung, "0123456789abcdef").entfernt is True
    # M11: Loeschen in der Uebersicht zurueckgenommen, die Meldung zaehlt wieder
    mailabo.uebernimm(session, [{"typ": "langlauf_meldung_zurueck", "id": "0123456789abcdef"}])
    assert session.get(LanglaufMeldung, "0123456789abcdef").entfernt is False


@pytest.mark.req("M5", ak=4)
@pytest.mark.req("M4", ak=1)
def test_m5_nas_schickt_push_mit_loeschlink_wenn_webspace_push_scheiterte(session):
    e = langlauf(name="Ringseeloipe (Tegernsee)",
                 loeschlink="https://loipen.example/abo/moderation.php?a=loeschen&id=0123456789abcdef&s=x")
    eintraege = [e]

    def webspace(request: httpx.Request) -> httpx.Response:
        form = dict(x.split("=", 1) for x in request.content.decode().split("&"))
        if "quittung" in form:
            return httpx.Response(200, json={"geloescht": int(form["quittung"])})
        return httpx.Response(200, json={"eintraege": eintraege, "anzahl": len(eintraege)})

    @contextmanager
    def scope():
        yield session
        session.flush()

    pushes = []
    cfg = AboKonfig(seite_url="https://loipen.example/", schluessel="geheimer-schluessel",
                    absender="abo@loipen.example", smtp_host="smtp.example")
    abgleich, _ = mailabo.lauf_abo(scope, cfg, [], lambda t, x: pushes.append((t, x)),
                                   http=httpx.Client(transport=httpx.MockTransport(webspace)), versand=lambda m: [])
    assert abgleich.langlauf == 1
    assert len(pushes) == 1
    titel, text = pushes[0]
    assert titel == "Loipenblick: neue Langläufer-Meldung zu Ringseeloipe (Tegernsee)"
    assert "frisch gespurt, griffig (gerade eben)" in text and "Mit Text" in text
    assert "Entfernen: https://loipen.example/abo/moderation.php?a=loeschen" in text
    assert "status" not in text.lower()
