"""Hoehenspanne rund um einen Ort fuer die Berge im Talprofil (U54 AK 9)."""

import pytest

from loipen.generator.relief import _gitter, relief_m


@pytest.mark.req("U54", ak=9)
def test_relief_unterscheidet_huegel_und_alpen():
    schwarzwald, holzkirchen = relief_m(48.46, 8.41), relief_m(47.88, 11.70)
    achensee, davos, zermatt = relief_m(47.43, 11.71), relief_m(46.80, 9.83), relief_m(46.02, 7.75)
    assert holzkirchen < 300 and schwarzwald < 600
    assert min(achensee, davos) > 1100 and zermatt > 1800


@pytest.mark.req("U54", ak=9)
def test_relief_ohne_lage_oder_ausserhalb():
    assert relief_m(None, 11.0) is None and relief_m(47.0, None) is None
    assert relief_m(60.0, 11.0) is None and relief_m(47.0, 2.0) is None
    assert relief_m(45.5, 5.7) is not None and relief_m(55.1, 17.4) is not None  # Ecken des Gitters


def test_gitter_ist_vollstaendig():
    g = _gitter()
    assert len(g) == 97 and {len(z) for z in g} == {79}
