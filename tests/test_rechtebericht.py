"""Rechte-Pruefer (Prueferplan 13.12.2026, Schritt 6): Erlaubnis gegen Live-Seite und robots.txt, ohne Netz."""

from loipen import rechtebericht as rb


def _q(key, e=None, beleg=None, base="https://q.example"):
    n = {"robots": "erlaubt"}
    if e:
        n["erlaubnis"] = e
    if beleg:
        n["beleg"] = beleg
    return {"key": key, "name": key.upper(), "base_url": base, "nutzung": n}


def test_abgelehnt_und_nur_test_sichtbar_ist_rot(tmp_path):
    haupt = {"testversion": False, "quellen": [{"key": "a"}, {"key": "b"}]}
    r = rb.pruefe([_q("a", "abgelehnt"), _q("b", "nur_test"), _q("c", "nur_test")], haupt, set(), tmp_path)
    assert len(r.rot) == 2 and "abgelehnt" in r.rot[0] and "nur_test" in r.rot[1]
    r = rb.pruefe([_q("b", "nur_test")], {"testversion": True, "quellen": [{"key": "b"}]}, set(), tmp_path)
    assert r.rot == []


def test_sichtbar_ueber_quellname_an_loipe(tmp_path):
    r = rb.pruefe([_q("a", "abgelehnt")], {"quellen": []}, {"A"}, tmp_path)
    assert r.rot


def test_liegt_vor_braucht_beleg(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ok.md").write_text("x", encoding="utf-8")
    r = rb.pruefe([_q("a", "liegt_vor", "docs/ok.md"), _q("b", "liegt_vor", "docs/fehlt.md"), _q("c", "liegt_vor")],
                  {"quellen": []}, set(), tmp_path)
    assert len(r.rot) == 2 and "fehlt.md" in r.rot[0]


def test_ausstehend_sichtbar_steht_in_offen(tmp_path):
    r = rb.pruefe([_q("a", "ausstehend"), _q("b")], {"quellen": [{"key": "a"}, {"key": "b"}]}, set(), tmp_path)
    assert r.rot == [] and len(r.offen) == 2 and "keine Angabe" in r.offen[1]


def test_robots_sperre_ist_gelb(tmp_path):
    robots = {"https://q.example": "User-agent: *\nDisallow: /\n", "https://w.example": "User-agent: *\nAllow: /\n"}
    r = rb.pruefe([_q("a", "ausstehend"), _q("b", "ausstehend", base="https://w.example"), _q("c", base="https://x.example")],
                  {"quellen": []}, set(), tmp_path, robots)
    assert len(r.gelb) == 1 and r.gelb[0].startswith("a:")


def test_markdown_ampel(tmp_path):
    assert "Grün" in rb.als_markdown(rb.Rechte(), "12/2026", "x")
    assert "Rot" in rb.als_markdown(rb.Rechte(rot=["a"]), "12/2026", "x")
