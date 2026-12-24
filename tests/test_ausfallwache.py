"""Ausfall-Wache ausserhalb des NAS (B37): Seite steht, wichtige Quelle steht, Meldung nur bei Aenderung."""

import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from loipen import ausfallwache as aw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ausfallwache as skript  # noqa: E402

BERLIN = ZoneInfo("Europe/Berlin")
JETZT = datetime(2026, 12, 24, 10, 0, tzinfo=BERLIN)


def vor(stunden):
    return (JETZT - timedelta(hours=stunden)).isoformat(timespec="minutes")


def q(key="tirol", anzahl=600, lauf=1, **mehr):
    return {"key": key, "name": key.title(), "status": "ok", "anzahl": anzahl, "letzter_lauf": vor(lauf),
            "fehler": None, **mehr}


def daten(*quellen, alter=0.5):
    return {"erzeugt": vor(alter), "quellen": list(quellen)}


def schluessel(d, bekannte=None):
    return [p.schluessel for p in aw.pruefe(d, JETZT, bekannte)[0]]


@pytest.mark.req("B37", ak=1)
def test_b37_seite_steht_oder_ist_weg():
    assert schluessel(daten(q(), alter=2.9)) == []
    probleme, beurteilbar = aw.pruefe(daten(q(), alter=4), JETZT)
    assert [p.schluessel for p in probleme] == ["seite"] and not beurteilbar
    assert "steht seit 24.12. 06:00 Uhr" in probleme[0].text
    assert schluessel(None) == ["seite"]
    assert schluessel({"quellen": []}) == ["seite"]


@pytest.mark.req("B37", ak=2)
def test_b37_nur_wichtige_quellen_mit_alarm_oder_ohne_abruf():
    alarm = q(anzahl=0, alarm="leer", alarm_seit=vor(5), ueblich=600)
    probleme, _ = aw.pruefe(daten(alarm), JETZT)
    assert [p.schluessel for p in probleme] == ["quelle:tirol"]
    assert probleme[0].text == "Tirol: liefert 0 Loipen seit 24.12. 05:00 Uhr."
    assert schluessel(daten(q(anzahl=0, alarm="fehler", ueblich=8))) == []  # kleine Quelle
    assert schluessel(daten(q(lauf=31))) == ["quelle:tirol"]
    assert schluessel(daten(q(lauf=14))) == []
    assert schluessel(daten(q(anzahl=12, lauf=99))) == []
    bekannte = [{"quelle": "tirol", "muster": "robots", "bis": "2027-01-15"}]
    assert schluessel(daten(q(alarm="fehler", fehler="robots.txt verbietet den Abruf")), bekannte) == []


class Github:
    """Attrappe der gh-Aufrufe."""

    def __init__(self):
        self.issues, self.kommentare = [], []

    def __call__(self, pfad, daten=None, methode=None):
        if daten is None:
            return [i for i in self.issues if i["state"] == "open"]
        if pfad.endswith("/comments"):
            self.kommentare.append(daten["body"])
        elif methode == "PATCH":
            self.issues[int(pfad.rsplit("/", 1)[1]) - 1].update(daten)
        else:
            self.issues.append({"number": len(self.issues) + 1, "state": "open", **daten})
            return self.issues[-1]


def lauf(gh, d):
    probleme, beurteilbar = aw.pruefe(d, JETZT)
    return skript.melde("elron27/loipenblick", "elron27", probleme, beurteilbar, api=gh)


@pytest.mark.req("B37", ak=3)
def test_b37_meldet_nur_aenderungen_und_entwarnt():
    gh = Github()
    kaputt = q(alarm="fehler", alarm_seit=vor(3))
    assert lauf(gh, daten(q())) == "nichts" and gh.issues == []
    assert lauf(gh, daten(kaputt)) == "angelegt"
    assert gh.issues[0]["body"].startswith("@elron27 ") and gh.issues[0]["assignees"] == ["elron27"]
    assert gh.issues[0]["labels"] == ["ausfall"]
    assert lauf(gh, daten(kaputt)) == "nichts" and gh.kommentare == []
    # steht die Seite, gilt die Quelle nicht als behoben
    assert lauf(gh, daten(q(), alter=5)) == "geaendert"
    assert "neu dazugekommen" in gh.kommentare[-1] and "Wieder in Ordnung" not in gh.kommentare[-1]
    assert aw.offene(gh.issues[0]["body"]) == {"seite", "quelle:tirol"}
    assert lauf(gh, daten(kaputt)) == "geaendert"
    assert gh.kommentare[-1].startswith("Wieder in Ordnung: Seite.")
    assert lauf(gh, daten(q())) == "entwarnt"
    assert gh.issues[0]["state"] == "closed" and "alles wieder in Ordnung: tirol" in gh.kommentare[-1]


@pytest.mark.req("B37", ak=3)
def test_b37_quellentext_erwaehnt_niemanden():
    gh = Github()
    lauf(gh, daten({**q(alarm="fehler"), "name": "Ort @jemand"}))
    assert "@jemand" not in gh.issues[0]["body"]


@pytest.mark.req("B37", ak=3)
def test_b37_fremde_issues_und_pull_requests_bleiben_unberuehrt():
    gh = Github()
    gh.issues += [{"number": 1, "state": "open", "body": "mein PR", "pull_request": {}},
                  {"number": 2, "state": "open", "body": "von Hand angelegt"}]
    assert lauf(gh, daten(q())) == "nichts"
    assert lauf(gh, daten(q(alarm="fehler"))) == "angelegt"
    assert [i["body"] for i in gh.issues[:2]] == ["mein PR", "von Hand angelegt"]
    assert gh.kommentare == [] and all(i["state"] == "open" for i in gh.issues)


@pytest.mark.req("B37", ak=1)
def test_b37_unerreichbar_meldet_erst_der_zweite_rechner(monkeypatch, tmp_path):
    gemeldet, ausgabe = [], tmp_path / "output"
    monkeypatch.setattr(skript, "lade_daten", lambda seite: None)
    monkeypatch.setattr(skript, "melde", lambda repo, an, probleme, beurteilbar: gemeldet.append(probleme) or "angelegt")
    monkeypatch.setenv("GITHUB_OUTPUT", str(ausgabe))
    monkeypatch.setattr("sys.argv", ["ausfallwache.py", "--erstpruefung"])
    assert skript.main() == 0 and gemeldet == []
    assert ausgabe.read_text() == "nachpruefen=true\n"
    monkeypatch.setattr("sys.argv", ["ausfallwache.py"])
    assert skript.main() == 0 and [p.schluessel for p in gemeldet[0]] == ["seite"]


@pytest.mark.req("B37", ak=4)
def test_b37_probe_schickt_und_schliesst():
    gh = Github()
    skript.probe("elron27/loipenblick", "elron27", api=gh)
    assert gh.issues[0]["state"] == "closed" and "@elron27" in gh.issues[0]["body"]


@pytest.mark.req("B37", ak=1)
def test_b37_daten_nicht_ladbar_erst_nach_drei_versuchen():
    versuche = []

    def kaputt(*_):
        versuche.append(1)
        raise OSError("weg")

    assert skript.lade_daten("https://x", lies=kaputt, warte=lambda s: None) is None and len(versuche) == 3
