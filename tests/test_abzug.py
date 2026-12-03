"""Issue #93: Der gemerkte Abzug der Beispieldaten muss denselben Stand liefern wie das echte Laden."""

from sqlalchemy import text

from loipen.models import Gebiet, Loipe, Quelle
from tests.helpers import _ABZUG, _tabellen, lade_alle_fixtures
from tests.test_website_ui import JETZT


def _inhalt(session):
    erg = {}
    for t in _tabellen():
        spalten = ", ".join(f'"{c.name}"::text' for c in t.columns)
        erg[t.name] = sorted(tuple(z) for z in session.execute(text(f'SELECT {spalten} FROM "{t.name}"')).all())
    return erg


def test_abzug_wird_identisch_zum_echten_laden_eingespielt(session):
    _ABZUG.clear()
    lade_alle_fixtures(session, JETZT, mit_wetter=False)  # echtes Laden, Abzug wird gemerkt
    echt = _inhalt(session)
    assert (JETZT, False) in _ABZUG and echt["loipen"]
    session.rollback()
    assert _inhalt(session)["loipen"] == []
    lade_alle_fixtures(session, JETZT, mit_wetter=False)  # jetzt aus dem Abzug
    assert _inhalt(session) == echt


def test_neue_zeilen_nach_dem_einspielen_bekommen_freie_kennungen(session):
    lade_alle_fixtures(session, JETZT, mit_wetter=False)
    q = session.query(Quelle).first()
    n = session.query(Loipe).count()
    session.add(Loipe(quelle=q, gebiet=session.query(Gebiet).first(), source_key="neu-abzug-test", name="Neu", source_url="http://x"))
    session.flush()
    assert session.query(Loipe).count() == n + 1
