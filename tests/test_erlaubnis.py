"""Erlaubnis je Quelle (B27, Stefan 19.11.2026): Quellen ohne Zustimmung laufen nur in der Testversion."""

import json
import re
from datetime import timedelta

import pytest

from loipen import generator
from loipen.generator.daten import baue
from loipen.konfig import CONFIG_DIR, ERLAUBNIS, lade_yaml, nur_test_quellen, pruefe
from tests.helpers import lade_alle_fixtures
from tests.test_livegang import JETZT as JETZT_FIXTURES, RECHT
from tests.test_plausibel import JETZT, Welt, loipen_nach_name


def _welt(session):
    w = Welt(session)
    g = w.gebiet("mayrhofen", schnee_cm=None, messtag=None)
    w.loipe(g, "Ginzling Loipe", "tirol", 3, stand=JETZT - timedelta(hours=2), km=3.0)
    w.loipe(g, "Zillergrund", "zillertal", 4, stand=JETZT - timedelta(hours=2), km=2.0, lat=47.05)
    w.quellen["zillertal"].config = {**w.quellen["zillertal"].config, "erlaubnis": "nur_test"}
    session.flush()
    return w


@pytest.mark.req("B27", ak=1)
def test_b27_nur_test_quelle_fehlt_auf_der_oeffentlichen_seite(session):
    _welt(session)
    oeffentlich = baue(session, JETZT, CONFIG_DIR, oeffentlich=True)
    assert set(loipen_nach_name(oeffentlich)) == {"Ginzling Loipe"}
    assert "zillertal" not in {q["key"] for q in oeffentlich["index"]["quellen"]}
    assert oeffentlich["index"]["nur_test"] == []


@pytest.mark.req("B27", ak=1)
def test_b27_testversion_zeigt_nur_test_quelle(session):
    _welt(session)
    test = baue(session, JETZT, CONFIG_DIR)
    assert set(loipen_nach_name(test)) == {"Ginzling Loipe", "Zillergrund"}
    assert test["index"]["nur_test"] == ["zillertal"]


@pytest.mark.req("B27", ak=2)
def test_b27_erlaubnis_nur_mit_erlaubten_werten():
    gebiete = lade_yaml(CONFIG_DIR / "gebiete.yaml")
    q = {"key": "x", "adapter": "tirolat", "name": "X", "base_url": "https://x.example", "default_gebiet": None,
         "nutzung": {"robots": "erlaubt", "robots_geprueft": "2026-11-19", "nutzungsbedingungen_geprueft": None,
                     "erlaubnis": "vielleicht"}, "config": {"default_gebiet": gebiete["gebiete"][0]["slug"]}}
    fehler = pruefe({"quellen": [q]}, gebiete)
    assert any("nutzung.erlaubnis" in f for f in fehler)
    q["nutzung"]["erlaubnis"] = "nur_test"
    assert not any("nutzung.erlaubnis" in f for f in pruefe({"quellen": [q]}, gebiete))
    assert ERLAUBNIS == ("liegt_vor", "ausstehend", "nur_test", "abgelehnt")


@pytest.mark.req("B27", ak=3)
def test_b27_livegang_liste_nennt_nur_test_quellen():
    sources = {"quellen": [{"key": "a", "nutzung": {"erlaubnis": "nur_test"}},
                           {"key": "b", "nutzung": {"erlaubnis": "liegt_vor"}},
                           {"key": "c", "enabled": False, "nutzung": {"erlaubnis": "nur_test"}},
                           {"key": "d"}]}
    assert nur_test_quellen(sources) == ["a"]
    assert isinstance(nur_test_quellen(lade_yaml(CONFIG_DIR / "sources.yaml")), list)
    checkliste = (CONFIG_DIR.parent / "docs" / "livegang-checkliste-stefan.md").read_text(encoding="utf-8")
    assert "nur_test" in checkliste and "kontaktliste.md" in checkliste


@pytest.mark.req("B27", ak=3)
def test_b27_chiemgau_nur_nicht_kommerziell_mit_beleg():
    """Chiemgau GmbH 08.12.2026: nur nicht kommerziell; Stefan 10.12.2026: gezeigt, er traegt die Verantwortung."""
    q = {x["key"]: x for x in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}["chiemgau"]
    assert q["enabled"] is False  # 17.12.2026: tourinfra-Abruf liefert HTTP 410, ersetzt durch chiemgau-web
    assert q["nutzung"]["erlaubnis"] == "liegt_vor" and "nicht kommerziell" in q["nutzung"]["bedingung"]
    assert "chiemgau" not in nur_test_quellen(lade_yaml(CONFIG_DIR / "sources.yaml"))


@pytest.mark.req("B31", ak=1)
def test_b31_liegt_vor_nur_mit_beleg():
    gebiete = lade_yaml(CONFIG_DIR / "gebiete.yaml")
    q = {"key": "x", "adapter": "tirolat", "name": "X", "base_url": "https://x.example", "default_gebiet": None,
         "nutzung": {"robots": "erlaubt", "robots_geprueft": "2026-11-23", "nutzungsbedingungen_geprueft": None,
                     "erlaubnis": "liegt_vor"}, "config": {"default_gebiet": gebiete["gebiete"][0]["slug"]}}
    assert any("nutzung.beleg" in f for f in pruefe({"quellen": [q]}, gebiete))
    q["nutzung"]["beleg"] = "irgendwo/beleg.txt"
    assert any("nutzung.beleg" in f for f in pruefe({"quellen": [q]}, gebiete))
    q["nutzung"]["beleg"] = "docs/erlaubnisse/tirol-werbung-2026-11-23.md"
    assert not any("nutzung.beleg" in f for f in pruefe({"quellen": [q]}, gebiete))
    # die echte Konfiguration: jede Zustimmung ist belegt, und die Belegdatei liegt im Repo
    sources = lade_yaml(CONFIG_DIR / "sources.yaml")
    assert not any("nutzung.beleg" in f for f in pruefe(sources, gebiete))
    belege = [q["nutzung"]["beleg"] for q in sources["quellen"] if (q.get("nutzung") or {}).get("erlaubnis") == "liegt_vor"]
    assert belege and all((CONFIG_DIR.parent / b).is_file() for b in belege)


@pytest.mark.req("B31", ak=2)
def test_b31_tirol_at_freigegeben_mit_beleg_ohne_telefonnummern():
    """Tirol Werbung GmbH 23.11.2026: Abholung mit Quellangabe und Verlinkung zu tirol.at in Ordnung."""
    tirol = next(q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"] if q["key"] == "tirol")
    assert tirol["nutzung"]["erlaubnis"] == "liegt_vor"
    beleg = (CONFIG_DIR.parent / tirol["nutzung"]["beleg"]).read_text(encoding="utf-8")
    assert "23.11.2026" in beleg and "Quellangabe und Verlinkung zu unserer Seite" in beleg
    assert "LTO Freigabetool" in beleg
    assert not re.search(r"\+\d{2}[\d ]{6,}", beleg), "keine Telefonnummern im Beleg"
    assert "tirol" not in nur_test_quellen(lade_yaml(CONFIG_DIR / "sources.yaml"))
    kontakte = (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")
    zeile = next(z for z in kontakte.splitlines() if z.startswith("| Tirol Werbung GmbH"))
    assert "Erlaubnis am 23.11.2026" in zeile and "nachfassen, falls" not in zeile


@pytest.mark.req("B31", ak=3)
def test_b31_tirol_loipen_oeffentlich_mit_quellangabe_und_link(session, tmp_path):
    lade_alle_fixtures(session, JETZT_FIXTURES)
    generator.erzeuge(session, tmp_path, JETZT_FIXTURES, oeffentlich=True, rechtliches=RECHT)
    index = json.loads((tmp_path / "daten.json").read_text(encoding="utf-8"))
    tirol = [l for r in index["regionen"]
             for g in json.loads((tmp_path / r["datei"]).read_text(encoding="utf-8"))["gebiete"]
             for l in g["loipen"] if l["quelle"]["name"] == "Tirol Werbung (tirol.at)"]
    assert tirol, "tirol.at-Loipen fehlen auf der oeffentlichen Seite"
    assert all(l["quelle"]["url"].startswith("https://www.tirol.at/") for l in tirol)
    hinweise = (tmp_path / "hinweise.html").read_text(encoding="utf-8")
    assert "Tirol Werbung (tirol.at)" in hinweise and 'href="https://www.tirol.at"' in hinweise


@pytest.mark.req("B31", ak=2)
def test_b31_kaiserwinkl_freigegeben_mit_beleg_und_vorbehalt():
    """Tourismusverband Kaiserwinkl 24.11.2026: Umsetzung wie angefragt erlaubt, bis ein Widget geklaert ist (E-41)."""
    sources = lade_yaml(CONFIG_DIR / "sources.yaml")
    kw = next(q for q in sources["quellen"] if q["key"] == "kaiserwinkl")
    assert kw["nutzung"]["erlaubnis"] == "liegt_vor"
    assert "kaiserwinkl.com" in kw["nutzung"]["bedingung"]
    beleg = (CONFIG_DIR.parent / kw["nutzung"]["beleg"]).read_text(encoding="utf-8")
    assert "24.11.2026" in beleg and "Bis dahin können Sie gerne das wie von Ihnen gewünscht umsetzen" in beleg
    assert "Widget" in beleg and "meldet sich" in beleg
    assert not re.search(r"\+\d{2}[\d ]{6,}", beleg), "keine Telefonnummern im Beleg"
    assert "Hamberger" not in beleg, "kein Personenname im Beleg"
    assert "kaiserwinkl" not in nur_test_quellen(sources)
    kontakte = (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")
    zeile = next(z for z in kontakte.splitlines() if z.startswith("| TVB Kaiserwinkl"))
    assert "Erlaubnis am 24.11.2026" in zeile and "Widget" in zeile


@pytest.mark.req("B31", ak=5)
def test_b31_kaiserwinkl_loipen_oeffentlich_mit_quellangabe_und_link(session, tmp_path):
    lade_alle_fixtures(session, JETZT_FIXTURES)
    generator.erzeuge(session, tmp_path, JETZT_FIXTURES, oeffentlich=True, rechtliches=RECHT)
    index = json.loads((tmp_path / "daten.json").read_text(encoding="utf-8"))
    kw = [l for r in index["regionen"]
          for g in json.loads((tmp_path / r["datei"]).read_text(encoding="utf-8"))["gebiete"]
          for l in g["loipen"] if l["quelle"]["name"] == "Tourismusverband Kaiserwinkl (Loipenbericht)"]
    assert kw, "Kaiserwinkl-Loipen fehlen auf der oeffentlichen Seite"
    assert all(l["quelle"]["url"].startswith("https://www.kaiserwinkl.com/") for l in kw)
    hinweise = (tmp_path / "hinweise.html").read_text(encoding="utf-8")
    assert "Tourismusverband Kaiserwinkl (Loipenbericht)" in hinweise and 'href="https://www.kaiserwinkl.com"' in hinweise


@pytest.mark.req("B31", ak=2)
def test_b31_seefeld_freigegeben_mit_beleg():
    """Tourismusverband Seefeld 27.11.2026: Loipenstatus wie beschrieben mit Quellenangabe und Link (E-45)."""
    sources = lade_yaml(CONFIG_DIR / "sources.yaml")
    sf = next(q for q in sources["quellen"] if q["key"] == "seefeld")
    assert sf["nutzung"]["erlaubnis"] == "liegt_vor"
    assert "seefeld.com" in sf["nutzung"]["bedingung"]
    beleg = (CONFIG_DIR.parent / sf["nutzung"]["beleg"]).read_text(encoding="utf-8")
    assert "27.11.2026" in beleg and "Loipenstatus wie beschrieben auf loipen-blick.de anzeigen" in beleg
    assert not re.search(r"\+\d{2}[\d ]{6,}", beleg), "keine Telefonnummern im Beleg"
    assert "Lackner" not in beleg and "Bahnhofplatz" not in beleg, "kein Personenname, keine Anschrift im Beleg"
    assert "seefeld" not in nur_test_quellen(sources)
    kontakte = (CONFIG_DIR.parent / "docs" / "kontaktliste.md").read_text(encoding="utf-8")
    zeile = next(z for z in kontakte.splitlines() if z.startswith("| TVB Olympiaregion Seefeld"))
    assert "Erlaubnis am 27.11.2026" in zeile


@pytest.mark.req("B31", ak=6)
def test_b31_seefeld_tourinfra_nicht_mit_freigegeben():
    """Die Zusage nennt nur den Loipenbericht auf seefeld.com; der tourinfra-Loipenmanager bleibt ausstehend."""
    sources = lade_yaml(CONFIG_DIR / "sources.yaml")
    st = next(q for q in sources["quellen"] if q["key"] == "seefeld-tourinfra")
    assert st["nutzung"].get("erlaubnis", "ausstehend") == "ausstehend"


@pytest.mark.req("B31", ak=6)
def test_b31_seefeld_loipen_oeffentlich_mit_quellangabe_und_link(session, tmp_path):
    lade_alle_fixtures(session, JETZT_FIXTURES)
    generator.erzeuge(session, tmp_path, JETZT_FIXTURES, oeffentlich=True, rechtliches=RECHT)
    index = json.loads((tmp_path / "daten.json").read_text(encoding="utf-8"))
    name = "Olympiaregion Seefeld (Loipenbericht)"
    loipen = [l for r in index["regionen"]
              for g in json.loads((tmp_path / r["datei"]).read_text(encoding="utf-8"))["gebiete"]
              for l in g["loipen"]]
    fuehrend = [l["quelle"] for l in loipen if l["quelle"]["name"] == name]
    auch = [a for l in loipen for a in l["auch_bei"] if a["quelle"] == name]
    assert fuehrend and auch, "Seefeld-Loipenbericht fehlt auf der oeffentlichen Seite"
    assert all(q["url"].startswith("https://www.seefeld.com/") for q in fuehrend + auch)
    hinweise = (tmp_path / "hinweise.html").read_text(encoding="utf-8")
    assert name in hinweise and 'href="https://www.seefeld.com"' in hinweise


@pytest.mark.req("B31", ak=2)
def test_b31_tannheimer_faistenau_hochschwarzwald_belegt_ohne_telefonnummern():
    """Antworten vom 19.11. (Tannheimer Tal, Faistenau) und 11.12.2026 (Hochschwarzwald Tourismus)."""
    quellen = {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}
    for key in ("tannheimer", "langlaufdorf", "hochschwarzwald", "sachrang"):
        assert quellen[key]["nutzung"]["erlaubnis"] == "liegt_vor", key
        beleg = (CONFIG_DIR.parent / quellen[key]["nutzung"]["beleg"]).read_text(encoding="utf-8")
        assert not re.search(r"\+\d{2}[\d ]{6,}", beleg), f"keine Telefonnummern im Beleg {key}"
    hs = (CONFIG_DIR.parent / quellen["hochschwarzwald"]["nutzung"]["beleg"]).read_text(encoding="utf-8")
    assert "Schnittstelle zu unserem Schneebericht" in hs
    adapter = (CONFIG_DIR.parent / "loipen/adapters/hochschwarzwald.py").read_text(encoding="utf-8")
    assert "mein.toubiz.de" not in adapter.split('"""', 2)[2], "der Zustand wird nicht abgerufen"


@pytest.mark.req("B31", ak=2)
def test_b31_betreiber_antworten_30_12_belegt_und_bedingungen_umgesetzt():
    """Zustimmungen vom 30./31.12.2026 (Farchant bis Lech Zürs); Scheidegg bleibt ohne ausdrückliche Zustimmung."""
    quellen = {q["key"]: q for q in lade_yaml(CONFIG_DIR / "sources.yaml")["quellen"]}
    gebiete = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}
    keys = ("farchant", "grainau", "zell-am-see-kaprun", "ahrntal", "alpenregion-klostertal", "alpenregion-brandnertal",
            "hoher-meissner", "toelzerland", "lossburg", "lech")
    for key in keys:
        n = quellen[key]["nutzung"]
        assert n["erlaubnis"] == "liegt_vor" and n["bedingung"], key
        beleg = (CONFIG_DIR.parent / n["beleg"]).read_text(encoding="utf-8")
        assert not re.search(r"\+\d{2}[\d ]{6,}", beleg) and "@" not in beleg.replace("service@loipen-blick.de", ""), key
    assert quellen["scheidegg"]["nutzung"]["erlaubnis"] == "ausstehend"
    # Bludenz: mehrmals täglich abrufen; Zell am See: kein Stand wird erfunden
    for key in ("alpenregion-klostertal", "alpenregion-brandnertal"):
        assert len(quellen[key]["zeitplan"]["saison_uhrzeiten"]) >= 4, key
    assert quellen["zell-am-see-kaprun"]["config"]["offen_beleg"] == "quelle_belegt"
    # Lech Zürs: nur ein Netz (Lech und Zug), Loipen kostenfrei; Frau-Holle-Land: Parkplatz und Haltestelle
    assert [n["gebiet"] for n in quellen["lech"]["config"]["netze"]] == ["osm-lech-zug"]
    assert gebiete["osm-lech-zug"]["loipengebuehr"]["eur"] == 0.0
    park = gebiete["hoher-meissner"]["parken_gebiet"]["text"]
    assert "Großparkplatz" in park and "Bushaltestelle" in park
