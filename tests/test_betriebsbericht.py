"""Betriebspruefer (Prueferplan 13.12.2026, Schritt 3): Ampel und Verlauf ohne Netz."""

from datetime import date, datetime

from loipen import betriebsbericht as bb

JETZT = datetime(2026, 12, 13, 8, 0)


def _haupt(erzeugt="2026-12-13T07:30+01:00", quellen=None):
    return {"erzeugt": erzeugt, "image": "abc1234", "kennzahlen": {"loipen": 10, "offen": 2},
            "quellen": quellen if quellen is not None else [{"key": "a", "status": "ok", "anzahl": 10, "fehler": None}]}


def test_gruen_wenn_alles_normal():
    b = bb.pruefe(_haupt(), JETZT, laeufe={"Tests": "success"})
    assert b.ampel == "gruen" and "Grün" in bb.als_markdown(b)


def test_alte_seite_ist_rot():
    b = bb.pruefe(_haupt(erzeugt="2026-12-13T02:00+01:00"), JETZT)
    assert b.ampel == "rot" and "nicht aktualisiert" in b.befunde[0].text


def test_neue_stoerung_rot_weiter_gestoert_gelb_bekannt_info():
    q = [{"key": "a", "status": "fehler", "anzahl": 0, "fehler": "HTTP 410"}]
    assert bb.pruefe(_haupt(quellen=q), JETZT).ampel == "rot"
    verlauf = "datum,quelle,anzahl,status\n2026-12-12,a,0,fehler\n"
    assert bb.pruefe(_haupt(quellen=q), JETZT, verlauf).ampel == "gelb"
    bekannte = [{"quelle": "a", "muster": "HTTP 410", "bis": date(2027, 1, 15)}]
    b = bb.pruefe(_haupt(quellen=q), JETZT, bekannte=bekannte)
    assert b.ampel == "gruen" and b.befunde[0].stufe == "info"
    abgelaufen = [{"quelle": "a", "muster": "HTTP 410", "bis": date(2026, 12, 1)}]
    assert bb.pruefe(_haupt(quellen=q), JETZT, bekannte=abgelaufen).ampel == "rot"


def test_einbruch_und_neue_warnung_gelb():
    verlauf = "datum,quelle,anzahl,status\n2026-12-12,a,100,ok\n"
    q = [{"key": "a", "status": "ok", "anzahl": 40, "fehler": None}]
    assert "Einbruch 100 → 40" in bb.pruefe(_haupt(quellen=q), JETZT, verlauf).befunde[0].text
    q = [{"key": "a", "status": "warnung", "anzahl": 100, "fehler": "Seite 2 fehlt"}]
    assert bb.pruefe(_haupt(quellen=q), JETZT, verlauf).ampel == "gelb"


def test_tests_rot_und_altes_image():
    b = bb.pruefe(_haupt(), JETZT, laeufe={"Tests": "failure", "Live-Pruefung": "success"},
                  main_sha="def5678", main_datum=date(2026, 12, 13), image_datum=date(2026, 12, 5))
    texte = [x.text for x in b.befunde]
    assert b.ampel == "rot" and any("Tests auf main" in t for t in texte) and any("Image-Update" in t for t in texte)


def test_verlauf_fortschreiben_ersetzt_tag_und_kuerzt():
    b = bb.pruefe(_haupt(), JETZT)
    alt = "datum,quelle,anzahl,status\n2026-09-01,a,5,ok\n2026-12-12,a,9,ok\n2026-12-13,a,1,ok\n"
    neu = bb.fortschreiben(alt, b)
    assert "2026-09-01" not in neu and "2026-12-12,a,9,ok" in neu and "2026-12-13,a,10,ok" in neu
    assert "2026-12-13,a,1,ok" not in neu


def test_betrieb_json_wird_geschrieben_und_geschwaerzt(tmp_path):
    """Pruefer-Plan Schritt 7: nur Zahlen und Zeiten, kein Fehlertext aus upload-status.json."""
    import json
    from datetime import timedelta, timezone

    from loipen import betriebsstatus
    from loipen.upload import upload_meldung

    sicherung, seite = tmp_path / "sicherung", tmp_path / "site"
    upload_meldung(sicherung / "upload-status.json", False, "ftps://nutzer:geheim@host: 530", dauer_s=901.4)
    beginn = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)
    betriebsstatus.schreibe(seite, sicherung, beginn, beginn + timedelta(minutes=12), 3, "a" * 40)
    roh = (seite / "betrieb.json").read_text(encoding="utf-8")
    assert "geheim" not in roh and "host" not in roh and "sicherung" not in roh
    d = json.loads(roh)
    assert d["lauf_dauer_s"] == 720 and d["quellen_mit_fehler"] == 3 and d["version"] == "aaaaaaa"
    assert d["upload_vorher"]["ok"] is False and d["upload_vorher"]["dauer_s"] == 901


def test_betrieb_json_ohne_upload_status(tmp_path):
    import json
    from datetime import timezone

    from loipen import betriebsstatus

    t = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)
    betriebsstatus.schreibe(tmp_path / "site", tmp_path / "leer", t, t, 0)
    assert json.loads((tmp_path / "site" / "betrieb.json").read_text())["upload_vorher"] is None


def test_bericht_wertet_betrieb_json_aus():
    haupt = {"erzeugt": "2026-12-13T09:05+01:00", "quellen": []}
    jetzt = datetime(2026, 12, 13, 9, 30)
    b = bb.pruefe(haupt, jetzt, betrieb={"lauf_dauer_s": 3300,
                                          "upload_vorher": {"ok": False, "zeit": "x", "dauer_s": 1000}})
    texte = [x.text for x in b.befunde if x.stufe == "gelb"]
    assert len(texte) == 3 and b.ampel == "gelb"
    assert "Lauf" in bb.als_markdown(b)
    ohne = bb.pruefe(haupt, jetzt)
    assert ohne.ampel == "gruen" and any("betrieb.json fehlt" in x.text for x in ohne.befunde)


def test_hand_parkplaetze_gleicher_abstand_stabil_sortiert():
    """Ruecksicherungsprobe 13.12.2026: gleich weit entfernte Parkplaetze kamen nach pg_restore in anderer
    Reihenfolge (Datenbank-Reihenfolge), die Seite unterschied sich. Jetzt Name als zweiter Schluessel."""
    from types import SimpleNamespace

    from loipen.generator.daten import _parken

    def p(name):
        return SimpleNamespace(name=name, lat=46.5, lon=11.6, gebuehr_eur_tag=None, gebuehr_text=None,
                               quelle_url=None, koordinate_geschaetzt=False)

    d = {"lat": 46.5, "lon": 11.6}
    a = _parken(d, None, SimpleNamespace(parkplaetze=[p("P2"), p("P1")]), [], None)
    b = _parken(d, None, SimpleNamespace(parkplaetze=[p("P1"), p("P2")]), [], None)
    assert [x["name"] for x in a] == [x["name"] for x in b] == ["P1", "P2"]


def test_bericht_entschaerft_erwaehnungen():
    haupt = {"erzeugt": "2026-12-13T09:05+01:00",
             "quellen": [{"key": "x", "status": "fehler", "anzahl": 0, "fehler": "kontakt @jemand"}]}
    text = bb.als_markdown(bb.pruefe(haupt, datetime(2026, 12, 13, 9, 30)))
    assert "@jemand" not in text and "@​jemand" in text


def test_betrieb_json_upload_status_kein_objekt(tmp_path):
    import json
    from datetime import timezone

    from loipen import betriebsstatus

    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "upload-status.json").write_text("[1]")
    t = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)
    betriebsstatus.schreibe(tmp_path / "site", tmp_path / "s", t, t, 0)
    assert json.loads((tmp_path / "site" / "betrieb.json").read_text())["upload_vorher"] is None


def test_betriebsbericht_skript_laeuft_ohne_datenbank_pakete():
    """Workflow betrieb.yml installiert nur pyyaml: das Skript darf sqlalchemy & Co. nicht importieren
    (erster Lauf am 13.12.2026 brach daran ab)."""
    import subprocess
    import sys
    from pathlib import Path

    wurzel = Path(__file__).resolve().parent.parent
    code = ("import sys; [sys.modules.__setitem__(m, None) for m in ('sqlalchemy', 'psycopg', 'httpx')]; "
            "sys.argv=['x','--help']; import runpy; runpy.run_path('scripts/betriebsbericht.py', run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", code], cwd=wurzel, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_hart_beendet_in_betrieb_json_und_bericht(tmp_path):
    """Harte Abbrueche (neustarts.json) erscheinen als Zeiten in betrieb.json und als gelber Befund."""
    import json
    from datetime import timezone

    from loipen import betriebsstatus

    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "neustarts.json").write_text(json.dumps(["2026-12-14T21:38:00+00:00"]))
    t = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
    betriebsstatus.schreibe(tmp_path / "site", tmp_path, t, t, 0, log_dir=logs)
    d = json.loads((tmp_path / "site" / "betrieb.json").read_text())
    assert d["hart_beendet"] == ["2026-12-14T21:38:00+00:00"]
    b = bb.pruefe({"erzeugt": "2026-12-14T09:05+01:00", "quellen": []}, datetime(2026, 12, 14, 9, 30), betrieb=d)
    assert any("hart beendet" in x.text for x in b.befunde)


def test_fehlersammler_nur_feste_felder(tmp_path):
    """Konzept 18.12.: Fehlerliste ohne Meldungstext, Host, Pfad oder Zugangsdaten; gleiche Fehler zusammengefasst."""
    import ftplib
    import json
    import logging
    from datetime import timezone

    from loipen import betriebsstatus

    sammler = betriebsstatus.FehlerSammler()
    lg = logging.getLogger("loipen.test_sammler")
    lg.addHandler(sammler)
    try:
        for _ in range(3):
            try:
                raise ftplib.error_perm("530 Login incorrect fuer nutzer geheim@ftp.example.org /var/pfad")
            except ftplib.error_perm:
                lg.exception("Upload zu ftps://nutzer:geheim@ftp.example.org kaputt")
        lg.warning("Wetter: Token geheim123 abgelehnt")
        for i in range(40):
            lg.warning("x", stacklevel=1) if i == 0 else None
    finally:
        lg.removeHandler(sammler)
    sammler.phase("abruf")
    t = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)
    betriebsstatus.schreibe(tmp_path / "site", tmp_path / "leer", t, t, 0, sammler=sammler)
    roh = (tmp_path / "site" / "betrieb.json").read_text(encoding="utf-8")
    for tabu in ("geheim", "example.org", "pfad", "Login", "Token"):
        assert tabu not in roh
    d = json.loads(roh)
    e = [x for x in d["fehler"] if x["klasse"] == "error_perm"]
    assert len(e) == 1 and e[0]["anzahl"] == 3 and e[0]["code"] == 530
    assert "abruf" in d["phasen_s"] and len(d["fehler"]) <= 20


def test_upload_status_traegt_klasse_und_code(tmp_path):
    import ftplib
    import json

    from loipen import betriebsstatus
    from loipen.upload import upload_meldung

    datei = tmp_path / "s" / "upload-status.json"
    upload_meldung(datei, False, "ftps://nutzer:geheim@host: 530", ex=ftplib.error_perm("530 nein"))
    d = betriebsstatus._upload(datei)
    assert d["klasse"] == "error_perm" and d["code"] == 530 and "geheim" not in json.dumps(d)


def test_plausibilitaetsregel_schliesst_zu_viele_offen_meldungen_gelb():
    """19.12.2026: 59 von 558 Offen-Meldungen geschlossen (Sulztal Loipe Gries), davon 39 Fehlalarme."""
    h = _haupt()
    h["kennzahlen"] = {"loipen": 2692, "offen": 438, "eingeschraenkt": 61, "unplausibel": 59}
    b = bb.pruefe(h, JETZT, laeufe={"Tests": "success"})
    assert b.ampel == "gelb" and "Plausibilitätsregel D19 zeigt 59 von 558 Offen-Meldungen als fraglich" in b.befunde[0].text
    h["kennzahlen"]["unplausibel"] = 20
    assert bb.pruefe(h, JETZT, laeufe={"Tests": "success"}).ampel == "gruen"


def test_plausibilitaetsanteil_zaehlt_erst_ab_100_offen_meldungen():
    h = _haupt()
    h["kennzahlen"] = {"loipen": 300, "offen": 27, "eingeschraenkt": 0, "unplausibel": 3}  # Saisonanfang
    assert bb.pruefe(h, JETZT, laeufe={"Tests": "success"}).ampel == "gruen"


def test_graue_loipen_als_kennzahl_und_gelb_ab_einem_viertel():
    """Stefan 19.12.2026: "Unbekannt ist immer schlecht" -> Kennzahl graue Loipen im Betriebsbericht."""
    h = _haupt()
    h["kennzahlen"] = {"loipen": 2692, "offen": 438, "eingeschraenkt": 61, "unplausibel": 20, "unbekannt": 534,
                       "ohne_meldung": 63}
    b = bb.pruefe(h, JETZT, laeufe={"Tests": "success"})
    grau = [x for x in b.befunde if x.text.startswith("Graue Loipen")]
    assert grau[0].stufe == "info" and grau[0].text == ("Graue Loipen: 534 von 2692 (20%), davon 20 fraglich; "
                                                       "63 ohne Meldung wegen Wetter geschlossen")
    assert b.ampel == "gruen"
    h["kennzahlen"]["unbekannt"] = 800
    assert bb.pruefe(h, JETZT, laeufe={"Tests": "success"}).ampel == "gelb"


def test_gesperrte_skripte_auf_dem_webspace_sind_rot():
    """22.12.2026: abo/meldungen.php antwortete wochenlang mit 403, ohne dass es jemand merkte."""
    haupt = {**_haupt(), "abo": True, "meldungen": True}
    assert bb.webspace_skripte(haupt) == ["abo/anmelden.php", "abo/bestaetigen.php", "abo/abmelden.php", "abo/melden.php", "abo/meldungen.php", "abo/meldung.php", "abo/beanstanden.php"]
    assert bb.webspace_skripte({**haupt, "meldungen": False}) == ["abo/anmelden.php", "abo/bestaetigen.php", "abo/abmelden.php", "abo/melden.php"]
    assert bb.webspace_skripte(_haupt()) == []
    gut = {"abo/anmelden.php": 405, "abo/meldungen.php": 400}
    assert bb.pruefe(haupt, JETZT, webspace=gut).ampel == "gruen"
    for code in (403, 404, 500, None):
        b = bb.pruefe(haupt, JETZT, webspace={**gut, "abo/meldungen.php": code})
        assert b.ampel == "rot" and "abo/meldungen.php" in b.befunde[0].text
