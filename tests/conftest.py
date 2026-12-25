"""Gemeinsame Test-Fixtures.

- Markierung @pytest.mark.req("P6", ak=2): schreibt die geprueften Anforderungen als
  JUnit-Eigenschaften reqseq:element / reqseq:criterion. `reqseq evidence enrich-junit`
  macht daraus Nachweise in ReqSeq (siehe Testkonzept).
- Kein Test darf ins Netz: echte Verbindungen ausser zur lokalen Datenbank schlagen fehl.
- `session`: echte PostgreSQL (D6). Jeder Test laeuft in einer Transaktion, die danach
  zurueckgerollt wird.
"""

import os
import socket
import socketserver
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from loipen.models import Base

ROOT = Path(__file__).resolve().parent.parent
_BASIS_URL = os.environ.get(
    "LOIPEN_TEST_DATABASE_URL", "postgresql+psycopg://loipen:loipen@localhost:5432/loipen_test"
)
# pytest -n N (xdist): jeder Worker bekommt eine eigene Datenbank (loipen_gw0_test, ...), damit sich die Tests
# nicht gegenseitig die Tabellen leeren. Ohne xdist bleibt es bei der einen Datenbank.
WORKER = os.environ.get("PYTEST_XDIST_WORKER", "")
SUFFIX = f"_{WORKER}" if WORKER else ""
TEST_DATABASE_URL = (
    _BASIS_URL if not WORKER else make_url(_BASIS_URL).set(database=f"loipen_{WORKER}_test").render_as_string(hide_password=False)
)


def _eigene_datenbank_anlegen():
    if not WORKER:
        return
    admin = create_engine(_BASIS_URL, isolation_level="AUTOCOMMIT")
    name = make_url(TEST_DATABASE_URL).database
    with admin.connect() as conn:
        if not conn.execute(text("select 1 from pg_database where datname = :n"), {"n": name}).scalar():
            conn.execute(text(f'CREATE DATABASE "{name}"'))
    admin.dispose()


def pytest_configure(config):
    _eigene_datenbank_anlegen()
    config.addinivalue_line("markers", "zeit: misst Laufzeit, laeuft in der CI allein und nicht parallel")
    config.addinivalue_line(
        "markers", "req(kennung, ak=None): Anforderung (und Akzeptanzkriterium), die der Test prueft"
    )


def _kacheln_sperren():
    """Die Karte laedt ohne Abfrage (B23): Browser-Tests duerfen trotzdem keine Kacheln bei OpenStreetMap holen
    (Kein Test ins Netz, Nutzungsregeln der OSMF). page.route() greift vorher und kann weiter Antworten liefern."""
    try:
        from playwright.sync_api import BrowserType
    except ImportError:
        return
    starten = BrowserType.launch

    def launch(self, *args, **kwargs):
        kwargs["args"] = [*(kwargs.get("args") or []), "--host-resolver-rules=MAP tile.openstreetmap.org ~NOTFOUND"]
        return starten(self, *args, **kwargs)

    BrowserType.launch = launch


_kacheln_sperren()


def _csp_in_browser_tests_aus():
    """page.wait_for_function braucht eval, das verbietet die Content-Security-Policy der Seite (B24). Browser-Tests laufen
    darum ohne sie, ausser mit bypass_csp=False (test_csp_ui.py prueft die Seite mit der echten Regel)."""
    try:
        from playwright.sync_api import Browser
    except ImportError:
        return
    for name in ("new_context", "new_page"):
        def neu(self, *args, _alt=getattr(Browser, name), **kwargs):
            kwargs.setdefault("bypass_csp", True)
            return _alt(self, *args, **kwargs)

        setattr(Browser, name, neu)


_csp_in_browser_tests_aus()


@pytest.fixture(autouse=True)
def _reqseq_properties(request, record_property):
    for mark in request.node.iter_markers("req"):
        for kennung in mark.args:
            record_property("reqseq:element", kennung)
            ak = mark.kwargs.get("ak")
            for nummer in ak if isinstance(ak, (list, tuple)) else ([ak] if ak else []):
                record_property("reqseq:criterion", f"{kennung}:{nummer}")


# Die Seite holt bis zu 84 Dateien auf einmal. Mit der Vorgabe von 5 wartenden Verbindungen verwirft der Kern den Rest,
# und die Wiederholung dauert unter Last laenger als die 30 s, die ein Browser-Test wartet (22.12.2026, CI).
socketserver.TCPServer.request_queue_size = 128

_LOKAL = {"localhost", "127.0.0.1", "::1"}
_echtes_connect = socket.socket.connect


def _nur_lokal(self, address):
    host = address[0] if isinstance(address, tuple) else address
    if isinstance(host, str) and host not in _LOKAL and not host.startswith("/"):
        raise RuntimeError(f"Test wollte ins Netz: {address!r}. Tests laufen nur mit Fixtures.")
    return _echtes_connect(self, address)


@pytest.fixture(autouse=True)
def _kein_netz(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _nur_lokal)


@pytest.fixture(scope="session")
def engine():
    engine = create_engine(TEST_DATABASE_URL)
    # Schutz: die Tests leeren die Datenbank, also nie gegen die echte laufen
    assert engine.url.database.endswith("_test"), "Testdatenbank muss auf _test enden"
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with engine.connect() as conn:
        trans = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            yield s
        finally:
            s.close()
            trans.rollback()
