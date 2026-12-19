"""Datenpruefer-Stichprobe (Prueferplan 13.12.2026, Schritt 2): Auswahl und automatische Befunde ohne Netz."""

import json
from datetime import date, datetime

from loipen import stichprobe as sp


def _loipe(name, status="geschlossen", quelle="Q1", **kw):
    d = {"name": name, "status": status, "quelle": {"name": quelle, "url": f"https://q.example/{name}"}}
    d.update(kw)
    return d


def _seite(tmp_path, loipen, schnee=None):
    (tmp_path / "daten").mkdir()
    teil = {"region": {"slug": "r"}, "gebiete": [{"name": "G", "schnee": {"schneehoehe_cm": schnee}, "loipen": loipen}]}
    (tmp_path / "daten" / "r.json").write_text(json.dumps(teil), encoding="utf-8")
    haupt = {"erzeugt": "2026-12-13T12:00+01:00", "regionen": [{"slug": "r", "name": "R", "datei": "daten/r.json"}],
             "quellen": [{"key": "q1", "name": "Q1"}, {"key": "alt", "name": "Alt"}]}
    (tmp_path / "daten.json").write_text(json.dumps(haupt), encoding="utf-8")


def test_lade_aus_ordner(tmp_path):
    _seite(tmp_path, [_loipe("a"), _loipe("b")])
    haupt, loipen = sp.lade(str(tmp_path))
    assert haupt["erzeugt"].startswith("2026-12-13") and [l["name"] for _, _, l in loipen] == ["a", "b"]


def test_befunde_offen_ohne_beleg_alt_und_0_cm():
    jetzt = datetime(2026, 12, 13, 12)
    g0 = {"schnee": {"schneehoehe_cm": 0}}
    assert any("ohne Beleg" in b for b in sp.befunde(_loipe("a", "offen"), {}, jetzt))
    alt = sp.befunde(_loipe("a", "offen", quelle_stand="2026-11-30T08:00+01:00"), {}, jetzt)
    assert any("aelter als 7 Tage" in b for b in alt) and not any("ohne Beleg" in b for b in alt)
    assert any("0 cm" in b for b in sp.befunde(_loipe("a", "offen", gespurt_km=3), g0, jetzt))
    assert not sp.befunde(_loipe("a", "offen", gespurt_km=3, sonder="snowfarming"), g0, jetzt)
    assert sp.befunde(_loipe("a", "geschlossen"), g0, jetzt) == []


def test_befunde_zweitquelle_und_beleg():
    jetzt = datetime(2026, 12, 13, 12)
    l = _loipe("a", "geschlossen", auch_bei=[{"quelle": "REO", "status": "offen"}])
    assert sp.befunde(l, {}, jetzt) == ["Zweitquelle REO meldet offen"]
    l = _loipe("a", "geschlossen", auch_bei=[{"quelle": "REO", "status": "geschlossen"}],
               keine_angabe={"parkplatz": {"url": "https://x"}})
    assert sp.befunde(l, {}, jetzt) == ["Beleg fuer fehlende Angabe 'parkplatz' ohne Link oder Datum"]


def test_waehle_gewichtet_begrenzt_und_wiederholbar():
    loipen = []
    for i in range(30):
        loipen.append(({"name": "R"}, {"name": "G"}, _loipe(f"o{i}", "offen", quelle=f"Q{i % 10}", gespurt_km=1)))
        loipen.append(({"name": "R"}, {"name": "G"}, _loipe(f"g{i}", quelle="Alt" if i < 5 else f"Q{i % 10}")))
    a = sp.waehle(loipen, {"alt"}, {"Alt": "alt"}, 20, date(2026, 12, 13))
    b = sp.waehle(loipen, {"alt"}, {"Alt": "alt"}, 20, date(2026, 12, 13))
    assert [p.name for p in a] == [p.name for p in b]
    assert len(a) == 20 and len({p.name for p in a}) == 20
    assert sum(p.grund == "offen" for p in a) == 10
    assert sum(p.grund.startswith("Altbestand") for p in a) == 3  # hoechstens drei je Quelle
    from collections import Counter
    assert max(Counter(p.quelle for p in a).values()) <= sp.JE_QUELLE


def test_markdown_hat_leere_pruefspalten():
    p = sp.Probe("R", "G", "Loipe A", "offen", "Q1", "https://q", None, None, None, [], "offen", ["x"])
    md = sp.als_markdown([p], "2026-12-13", "site", date(2026, 12, 13))
    assert "| 1 | Loipe A | G (R) | offen | – | offen | x | [Q1](https://q) |  |  |" in md


def test_markdown_maskiert_senkrechte_striche():
    p = sp.Probe("R", "G", "Loipe Obergurgl | Abschnitt #3", "offen", "Q1", None, None, None, None, [], "offen", [])
    zeile = [z for z in sp.als_markdown([p], "x", "site", date(2026, 12, 13)).splitlines() if z.startswith("| 1 |")][0]
    assert "Loipe Obergurgl \\| Abschnitt #3" in zeile and zeile.count(" | ") == 9


def test_waehle_nimmt_von_der_plausibilitaetsregel_geschlossene_loipen_mit():
    """19.12.2026 (Sulztal Loipe Gries): jede Stichprobe prueft auch Loipen, die D19 geschlossen hat."""
    grund = ["Station Umhausen misst am 19.12. 0 cm Schnee, kein Neuschnee in 72 Stunden"]
    loipen = [({"name": "R"}, {"name": "G"}, _loipe(f"o{i}", "offen", quelle=f"Q{i}", gespurt_km=1)) for i in range(30)]
    loipen += [({"name": "R"}, {"name": "G"}, _loipe(f"u{i}", quelle=f"T{i}", status_laut_quelle="offen",
                                                     unplausibel=grund)) for i in range(5)]
    proben = sp.waehle(loipen, set(), {}, 20, date(2026, 12, 19))
    u = [p for p in proben if p.grund == "von Plausibilitaetsregel fraglich oder geschlossen"]
    assert len(u) == sp.UNPLAUSIBEL_JE_PROBE
    assert u[0].befunde == ["von der Plausibilitaetsregel fraglich oder geschlossen, Quelle meldet offen: " + grund[0]]
