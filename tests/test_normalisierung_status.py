from loipen.adapters.normalisierung import normiere_zustand
from loipen.models import Status


def test_intermaps_partially_open_ist_eingeschraenkt():
    """Isny meldet 'partiallyOpen' (Worker-Fehler 17.12.2026)."""
    assert normiere_zustand("partiallyOpen") == (Status.EINGESCHRAENKT, True)
