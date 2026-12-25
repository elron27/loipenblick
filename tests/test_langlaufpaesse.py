"""D29: Langlaufpaesse je Gebiet aus config/langlaufpaesse.yaml (Angaben der Anbieter, ohne Netzzugriff)."""

from pathlib import Path

import pytest

from loipen import langlaufpass, saison
from loipen.generator import ansicht
from loipen.konfig import lade_yaml

CONFIG_DIR = Path(__file__).parent.parent / "config"
APP = (Path(__file__).parent.parent / "loipen/generator/static/app.js").read_text(encoding="utf-8")
VORLAGEN = Path(__file__).parent.parent / "loipen/generator/vorlagen"


def slugs():
    return {g["slug"] for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}


@pytest.mark.req("D29", ak=[1])
def test_d29_konfig_ist_vollstaendig_und_verweist_nur_auf_vorhandene_gebiete():
    paesse = langlaufpass.lade_liste(CONFIG_DIR)
    assert len(paesse) >= 10
    assert langlaufpass.pruefe(paesse, slugs()) == []
    assert all(p["url"].startswith("https://") and str(p["geprueft_am"]) >= "2026-12-24" for p in paesse)


@pytest.mark.req("D29", ak=[1])
def test_d29_pruefung_meldet_fehler():
    kaputt = [{"id": "a", "name": "A", "gilt": "x", "url": "http://x", "geprueft_am": "2026-12-24", "gebiete": ["gibt-es-nicht"]},
              {"id": "a", "name": "B"}]
    fehler = langlaufpass.pruefe(kaputt, {"da"})
    assert any("kein https" in f for f in fehler) and any("gibt-es-nicht" in f for f in fehler)
    assert any("Id doppelt" in f for f in fehler) and any("Feld gilt fehlt" in f for f in fehler)


@pytest.mark.req("D29", ak=[1])
def test_d29_pass_gilt_in_den_genannten_gebieten_und_sonst_nirgends():
    je_gebiet = langlaufpass.lade(CONFIG_DIR)
    assert [p["id"] for p in je_gebiet["davos"]] == ["schweizer-langlaufpass", "saisonpass-davos-klosters"]
    assert {p["id"] for p in je_gebiet["osttirol-lienz"]} == {"dolomitinordicski", "saisonkarte-osttirol"}
    assert [p["id"] for p in je_gebiet["tannheimer-tal"]] == ["loipenticket-tannheimer-tal"]
    assert "bayrischzell" not in je_gebiet  # kein Pass belegt


@pytest.mark.req("D29", ak=[2])
def test_d29_ansicht_nennt_paesse_mit_quelle_und_pruefdatum():
    g = {"slug": "davos", "loipengebuehr": {}, "langlaufpaesse": langlaufpass.lade(CONFIG_DIR)["davos"]}
    i = ansicht.gebuehr_info(g)
    assert [x["name"] for x in i["paesse"]] == ["Schweizer Langlaufpass", "Saisonpass Davos Klosters"]
    assert i["paesse"][0]["geprueft"] == "24.12.2026" and i["paesse"][0]["url"] == "https://www.langlauf.ch/de/langlaufpass"
    assert ansicht.gebuehr_info({"loipengebuehr": {}})["paesse"] == []


@pytest.mark.req("D29", ak=[2])
def test_d29_seiten_und_app_zeigen_den_pass():
    assert "function paesseHtml" in APP and "g.langlaufpaesse" in APP and "Langlaufpass" in APP
    for name in ("loipe.html.j2", "gebiet.html.j2"):
        assert "gebuehr.paesse" in (VORLAGEN / name).read_text(encoding="utf-8")


@pytest.mark.req("D29", ak=[3])
def test_d29_saisonpruefung_legt_paesse_vor():
    pass_angaben = [a for a in saison.lade(CONFIG_DIR) if a.art == "Langlaufpass"]
    assert {a.gebiet for a in pass_angaben} >= {"Schweizer Langlaufpass", "Dolomiti NordicSki Pass"}
    assert all(a.url and a.geprueft_am for a in pass_angaben)


@pytest.mark.req("D28", ak=[1])
def test_tux_loipengebuehr_ist_kostenlos_mit_betreiberbeleg():
    """Nutzerhinweis 24.12.2026 zur Luggi-Gredler-Loipe, belegt durch tirol.at (TVB Tux-Finkenberg)."""
    tux = {g["slug"]: g for g in lade_yaml(CONFIG_DIR / "gebiete.yaml")["gebiete"]}["tux"]
    gebuehr = tux["loipengebuehr"]
    assert gebuehr["eur"] == 0.0
    assert gebuehr["url"].startswith("https://www.tirol.at/") and str(gebuehr["geprueft_am"]) == "2026-12-25"
