"""Ende-zu-Ende im Docker-Teststack (docs/testumgebung.md): alles, was bisher erst am NAS sichtbar war.

Laeuft nur mit LOIPEN_TESTSTACK=1 gegen einen laufenden Stack, sonst uebersprungen:
    python scripts/teststack.py
Die Tests bauen aufeinander auf (Reihenfolge der Datei) und pruefen den echten Worker-Container:
Migrationen auf leerer Datenbank, Start-Lauf, statische Seite ueber nginx, Wetter, Push an ntfy,
Betriebsmeldung bei Ausfall, Sicherung und Wiederherstellung, Neustart ohne Datenverlust.
Quellen und Wetter kommen aus der Attrappe (Fixtures, Wetter im dokumentierten Format).
"""

import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ENV_DATEI = ROOT / "tests" / "stack" / "stack.env"
COMPOSE = ["docker", "compose", "-f", "docker-compose.yml", "-f", "docker-compose.test.yml",
           "--env-file", str(ENV_DATEI)]

pytestmark = pytest.mark.skipif(os.environ.get("LOIPEN_TESTSTACK") != "1",
                                reason="nur im Teststack (python scripts/teststack.py)")


def _env() -> dict[str, str]:
    werte = {}
    for zeile in ENV_DATEI.read_text(encoding="utf-8").splitlines():
        if zeile.strip() and not zeile.startswith("#"):
            k, _, v = zeile.partition("=")
            werte[k.strip()] = v.strip()
    return werte


ENV = _env()
VORSCHAU = f"http://localhost:{ENV['VORSCHAU_PORT']}"
ATTRAPPE = f"http://localhost:{ENV['ATTRAPPE_PORT']}"
NTFY = f"http://localhost:{ENV['NTFY_PORT']}"
THEMA = ENV["LOIPEN_NTFY_URL"].rstrip("/").rsplit("/", 1)[-1]
QUELLEN = {"tegernsee": 26, "bayrischzell": 9, "fischbachau": 7, "sachrang": 4,
           "tirol": 701, "kitzbueheler-alpen": 71, "langlaufdorf": 5, "berchtesgaden": 6,
           "tannheimer": 21, "seefeld": 49, "kufsteinerland": 21, "kaiserwinkl": 23,
           "dolomiti-nordicski": 118, "opendatahub": 190,
           "engadin": 108, "davos-klosters": 36, "goms": 39, "gastein": 15, "ramsau": 42, "seefeld-tourinfra": 42,
           "bayerischer-wald": 253, "fichtelgebirge": 75,  # P44
           "ammergauer-alpen": 27, "alpenwelt-karwendel": 15, "zwei-seen-land": 2,  # P45
           "jachenau": 1,  # 11.12.2026 (lenggries abgelehnt, Loipen ueber toelzerland)
           "oberaudorf": 6, "kiefersfelden-tourismus": 2,  # Handloipen 30.11.
           "fraenkische-schweiz": 7, "osm-lage-bayern": 40, "passauer-land": 2, "frankenwald-tourismus": 49,  # P46, P47, 09.12.
           "freudenstadt-loipen": 12, "loipenportal-nordschwarzwald": 39,  # P49
           # alb-sphaere (P50) abgelehnt am 10.12.2026 (B30), nie abgerufen
           "hochschwarzwald": 140,  # P51
           "muensingen": 22,  # P53
           "chiemgau-web": 79,  # P57
           "reitimwinkl": 21,  # P106
           "toelzerland": 13, "myswitzerland-zweitweg": 171,  # P58, P70
           "kaunertal": 9,  # P54
           "waldsportpark-ebersberg": 2, "tsv-oberpframmern": 2, "chiemsee-alpenland-zellerreit": 1,  # P55
           "pfaffenwinkel": 22,  # P56
           "regionalentwicklung-oberland": 75,  # P52
           "loipenportal": 246,  # P48
           "myswitzerland": 397, "st-anton": 15, "nassfeld-nlw": 6, "steiermark": 89,
           "alpbachtal": 7, "wildschoenau": 6, "wilderkaiser": 10,
           # P31: Ortsseiten Oetztal bis Paznaun (Oetztal: 6 von 22 Detailseiten im Schnappschuss)
           "oetztal": 6, "pitztal": 14, "tiroler-oberland": 11, "nauders": 11, "serfaus-fiss-ladis": 10, "paznaun": 20,
           "innsbruck": 40, "hall-wattens": 7, "silberregion-karwendel": 7,
           "osttirol": 59, "zugspitzarena": 21,
           "berchtesgaden-schneebericht": 27,  # P59
           "loipenportal-mittelgebirge": 249,  # P60
           "oberwiesenthal": 12,  # P61
           "wintersport-arena-sauerland": 117, "hohtann-belchen": 6, "notschrei": 5,  # P64, P65, P104
           "montafon": 37,  # P62
           "osm-lage-alpen": 83,  # P85
           "salzburger-sportwelt": 40, "hochkoenig": 11, "grossarltal": 2, "mittersill": 7, "wildkogel": 4,  # P80
           "lammertal": 22, "oberoesterreich": 170, "raurisertal": 4,  # P81, P82, P84
           "alpenregion-klostertal": 6, "alpenregion-brandnertal": 2,  # P83
           "damuels-mellau": 7,  # P63
           # P38: Allgaeu ueber Ortsseiten
           "oberstdorf": 14, "wertach": 3, "pfronten": 10, "kleinwalsertal": 19, "fuessen": 3, "isny": 12,
           "hoernerdoerfer": 26, "kempten": 6, "leutkirch": 26,
           "scheidegg": 3, "bregenzerwald-loipenbericht": 9,
           "oberreute": 5,  # P71, P72
           # P86-P90 (24.12.2026): Gemeinde- und Vereinsseiten
           "oberharz": 27, "loipenpark-rhoen": 23, "hoher-meissner": 4, "johanngeorgenstadt": 9, "muldenhammer": 5, "seiffen": 4,
           "schoeneck": 2, "marienberg": 6, "koenigsfeld": 6, "lossburg": 5, "heuberg": 15, "argenbuehl": 9, "traunstein": 4,
           "saalachtal": 14, "lungau": 14, "zell-am-see-kaprun": 9, "gais": 8,
           # P92-P94 (25.12.2026): Zustand je Loipennetz
           "trentino-bollettino": 5, "malosco": 1, "ahrntal": 1, "bedretto": 1, "campra": 1, "vallee-de-joux": 3, "gonten": 1, "le-cret": 1,
           "finsterwald": 1, "evolene": 1, "grimmialp": 1, "taesch": 1, "lech": 1, "gnadenalm": 3,
           # P95-P99 (25.12.2026): Allgaeu, elf Loipenberichte und 15 Stammdaten-Quellen ohne Bericht
           "kaufbeuren": 16, "stoettwang": 3, "oberguenzburg": 5, "eggenthal": 5, "nesselwang": 3, "wildpoldsried": 5, "dietmannsried": 7,
           "oy-mittelberg": 4, "immenstadt-stadt": 10, "westallgaeu": 23, "wintersportbericht-oberallgaeu": 36,
           "ostallgaeu": 29, "lechbruck-gemeinde": 1, "goerisried": 2, "wald-allgaeu": 1, "aitrang": 3, "buchenberg": 4, "haldenwang": 3,
           "altusried": 4, "weitnau": 2, "missen-wilhams": 6, "alpsee-gruenten": 5, "bad-hindelang": 3, "ottobeuren": 6, "unteregg": 2,
           "heimenkirch": 1, "thalhofen": 5, "bidingen": 1, "berger-hoehe": 4, "vogt": 6,
           # P100-P102 (25.12.2026): weisse Flecken in Bayern und Baden-Wuerttemberg
           "silberhuette": 10, "letzau": 4, "steinwald": 8, "kaltenbronn": 15, "nusplingen": 11, "tieringen": 1, "bitz": 1, "gerstetten": 5,
           "landkreis-esslingen": 4, "grainau": 2, "farchant": 11,
           "altenberg-portal": 23,  # Altenberg (25.12.2026): nur_test
           "biathlon-martell": 8,  # Martell (27.12.2026): nur_test
           # P107, P108, P110 (31.12.2026): Vereine und Gemeinden ausserhalb des Allgaeus
           "gibswil": 5, "heiden": 4, "urnerboden": 1, "vaettis": 2, "menzingen": 1, "alpthal": 1, "sigriswil-ski": 2, "rossberg": 1,
           "safiental": 1, "saentisloipe": 1, "speicher": 1, "schauenberg": 3, "rickenbach-lu": 3, "roemerswil": 1, "wiliberg": 1,
           "wasen": 1, "vorderpraettigau": 1, "schwedentritt": 5, "gutenbrunn": 10, "falkert": 2, "zoebern": 4, "baierbrunn": 1,
           "hohenfurch-skiclub": 2, "peiting-markt": 5, "osterzgebirge": 22, "gruenbach-vogtland": 1}
# B30: ausgeblendete Loipen (config/gebiete.yaml). Bis 23.11.2026 waren es 24 tirol.at-Loipen von Achensee Tourismus;
# seit E-37 zeigt die Seite sie ueber tirol.at wieder, der Block ausgeblendet ist leer.
AUSGEBLENDET = 0
TABELLEN = ["quellen", "regionen", "gebiete", "loipen", "zustaende", "wetter", "parkplaetze"]


def compose(*args: str, eingabe: bytes | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    erg = subprocess.run([*COMPOSE, *args], cwd=ROOT, input=eingabe, capture_output=True, timeout=timeout)
    if erg.returncode:  # Fehlertext des Befehls in die Testausgabe, sonst sieht man in der CI nur den Exit-Code
        raise AssertionError(f"{' '.join(args)} -> {erg.returncode}\n{erg.stderr.decode(errors='replace')[-3000:]}")
    return erg


def worker(*args: str) -> str:
    return compose("exec", "-T", "worker", "python", "-m", "loipen.worker", *args).stdout.decode()


def http_json(url: str):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


def http_text(url: str) -> str:
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.read().decode("utf-8")


def psql(sql: str, db: str = "loipen") -> str:
    return compose("exec", "-T", "db", "psql", "-U", ENV["POSTGRES_USER"], "-d", db, "-tAc", sql).stdout.decode().strip()


def anzahlen(db: str = "loipen") -> dict[str, int]:
    return {t: int(psql(f"SELECT count(*) FROM {t}", db)) for t in TABELLEN}


def ntfy_nachrichten() -> list[dict]:
    with urllib.request.urlopen(f"{NTFY}/{THEMA}/json?poll=1&since=all", timeout=10) as r:
        zeilen = r.read().decode("utf-8").splitlines()
    return [m for m in map(json.loads, zeilen) if m.get("event") == "message"]


def steuere(**szenario: str) -> None:
    query = "&".join(f"{k}={v}" for k, v in szenario.items())
    http_json(f"{ATTRAPPE}/_steuerung?{query}")


def warte_auf_startlauf(timeout_s: int = 180) -> None:
    """Der Worker laeuft beim Start einmal durch; erst danach ist der Stand fuer die Tests stabil."""
    ende = time.monotonic() + timeout_s
    while time.monotonic() < ende:
        logs = compose("logs", "worker").stdout.decode()
        if "Scheduler started" in logs:
            return
        time.sleep(2)
    pytest.fail("Worker hat den Start-Lauf nicht beendet:\n" + compose("logs", "worker").stdout.decode()[-3000:])


def sekunden_bis_ruhe(sek_der_stunde: float, dauer_s: int = 240, stundenlauf_s: int = 90) -> float:
    """Wartezeit, damit ein Test von dauer_s nicht mit dem Stundenlauf des Workers (Minute 0) zusammenfaellt."""
    if sek_der_stunde < stundenlauf_s:
        return stundenlauf_s - sek_der_stunde
    rest = 3600 - sek_der_stunde
    return rest + stundenlauf_s if rest < dauer_s else 0


@pytest.fixture(scope="module", autouse=True)
def stack_bereit():
    steuere()
    warte_auf_startlauf()


@pytest.mark.req("B4", ak=1)
def test_migrationen_laufen_auf_leerer_datenbank():
    assert psql("SELECT version_num FROM alembic_version")
    status = compose("ps", "-a", "--format", "{{.Service}} {{.State}} {{.ExitCode}}").stdout.decode()
    assert "migrate exited 0" in status


@pytest.mark.req("B3", ak=1)
def test_start_lauf_holt_alle_quellen_und_erzeugt_die_seite():
    index = http_json(f"{VORSCHAU}/daten.json")
    quellen = {q["key"]: q for q in index["quellen"]}
    assert set(quellen) == set(QUELLEN)
    for key, anzahl in QUELLEN.items():
        assert quellen[key]["anzahl"] == anzahl, key
        assert quellen[key]["status"] in ("ok", "warnung"), quellen[key]
    # D15: Hauswies-Runde (Bayrischzell/Fischbachau), Bayrischzell und Kitzbuehel auch bei tirol.at: einmal gezaehlt
    assert index["dubletten"] >= 50
    kz = index["kennzahlen"]  # P103: Loipen ohne Status zaehlen getrennt
    assert kz["loipen"] + kz["ohne_status"] == sum(QUELLEN.values()) - AUSGEBLENDET - index["dubletten"]
    for region in index["regionen"]:
        daten = http_json(f"{VORSCHAU}/{region['datei']}")
        assert daten["gebiete"], region["slug"]
        http_json(f"{VORSCHAU}/{region['strecken']}")
    html = http_text(f"{VORSCHAU}/")
    assert "__STAND__" not in html and "<html" in html.lower()


@pytest.mark.req("D11", ak=1)
def test_wetter_landet_mit_quelle_in_der_seite():
    index = http_json(f"{VORSCHAU}/daten.json")
    gebiete = [g for r in index["regionen"] for g in http_json(f"{VORSCHAU}/{r['datei']}")["gebiete"]]
    import yaml

    konfig = yaml.safe_load((ROOT / "config" / "gebiete.yaml").read_text(encoding="utf-8"))
    aus = set((konfig.get("ausgeblendet") or {}).get("gebiete") or {})  # B30: ausgeblendete Gebiete fehlen
    mit_station = {g["slug"] for g in konfig["gebiete"] if g.get("wetterstation") and g["slug"] not in aus}
    mit_schnee = [g for g in gebiete if g["schnee"]["schneehoehe_cm"] is not None]
    assert {g["slug"] for g in mit_schnee} == mit_station
    mit_position = [g for g in gebiete if g["lat"] is not None]
    assert mit_position and all(len(g["vorhersage"]) >= 7 for g in mit_position)
    assert all(g["schnee"]["quelle"] for g in mit_schnee)


@pytest.mark.req("P7", ak=3)
def test_alle_abrufe_mit_user_agent_und_robots():
    protokoll = http_json(f"{ATTRAPPE}/_protokoll")
    assert protokoll, "der Worker hat nichts abgerufen"
    assert {a["user_agent"] for a in protokoll} == {ENV["LOIPEN_USER_AGENT"]}
    assert any(a["pfad"] == "/robots.txt" for a in protokoll)


@pytest.mark.req("N1")
@pytest.mark.req("N4", ak=1)
@pytest.mark.req("B2", ak=1)
@pytest.mark.req("B26", ak=[2, 3])
def test_push_bei_oeffnung_und_bei_ausfall_einer_quelle():
    # Der Stundenlauf im Worker saehe den Ausfall als zweiten in Folge, der Waechter meldete dann zu frueh (24.12.2026)
    time.sleep(sekunden_bis_ruhe(time.time() % 3600))
    vorher = len(ntfy_nachrichten())
    steuere(offen="1", ausfall="bayrischzell")
    worker("lauf")
    neu = ntfy_nachrichten()[vorher:]
    texte = [f"{m.get('title')}: {m.get('message')}" for m in neu]
    assert any("Ringseeloipe" in t and "befahrbar" in t for t in texte), texte
    # B26: ein einzelner Ausfall bleibt still, erst der zweite in Folge loest den Quellen-Waechter aus
    assert not any("Quellen-Wächter" in t for t in texte), texte
    vorher = len(ntfy_nachrichten())
    worker("lauf")
    texte += [f"{m.get('title')}: {m.get('message')}" for m in ntfy_nachrichten()[vorher:]]
    assert any("Quellen-Wächter" in t and "Abruf schlägt fehl" in t for t in texte), texte
    # nur das Abo auf Kreuth meldet sich: keine Loipe aus einem anderen Gebiet in der Nachricht
    assert not any("Golfplatzrunde" in t for t in texte), texte
    index = http_json(f"{VORSCHAU}/daten.json")
    assert {q["key"]: q["status"] for q in index["quellen"]}["bayrischzell"] == "fehler"
    assert index["kennzahlen"]["offen"] > 0

    vorher = len(ntfy_nachrichten())
    steuere()  # Quelle wieder da, Loipen wieder zu
    worker("lauf")
    texte = [f"{m.get('title')}: {m.get('message')}" for m in ntfy_nachrichten()[vorher:]]
    assert any("Quellen-Wächter" in t and "läuft wieder" in t for t in texte), texte
    assert any("geschlossen" in t for t in texte), texte


@pytest.mark.req("B14", ak=3)
def test_sicherung_und_wiederherstellung_im_container():
    # pg_dump im Worker muss zur Datenbank passen, sonst liest pg_restore im db-Container den Dump nicht
    client = compose("exec", "-T", "worker", "pg_dump", "--version").stdout.decode()
    server = psql("SHOW server_version")
    assert re.search(r"\) (\d+)\.", client).group(1) == server.split(".")[0], (client, server)
    worker("sicherung")
    dumps = sorted((ROOT / ".teststack" / "backup").glob("loipen-*.dump"))
    assert dumps, "kein Dump im Backup-Ordner"
    dump = dumps[-1]
    assert dump.stat().st_size > 1000

    user = ENV["POSTGRES_USER"]
    compose("exec", "-T", "db", "dropdb", "-U", user, "--if-exists", "loipen_restore")
    compose("exec", "-T", "db", "createdb", "-U", user, "loipen_restore")
    compose("exec", "-T", "db", "pg_restore", "-U", user, "-d", "loipen_restore", "--no-owner",
            eingabe=dump.read_bytes())
    assert anzahlen("loipen_restore") == anzahlen("loipen")
    assert psql("SELECT version_num FROM alembic_version", "loipen_restore") == psql("SELECT version_num FROM alembic_version")


@pytest.mark.req("B4", ak=1)
def test_neustart_und_update_behalten_die_daten():
    """Wie 'docker compose pull && docker compose up -d' auf dem NAS: Container neu, Daten bleiben."""
    vorher = anzahlen()
    compose("up", "-d", "--no-build", "--force-recreate", "--wait", "db", "worker", timeout=300)
    warte_auf_startlauf()
    nachher = anzahlen()
    assert nachher["loipen"] == vorher["loipen"]  # keine doppelten Loipen nach dem Neustart
    assert nachher["zustaende"] >= vorher["zustaende"]
    index = http_json(f"{VORSCHAU}/daten.json")
    kz = index["kennzahlen"]  # P103: Loipen ohne Status zaehlen getrennt
    assert kz["loipen"] + kz["ohne_status"] == sum(QUELLEN.values()) - AUSGEBLENDET - index["dubletten"]


def test_bildschirmfotos_der_vorschau():
    """Fotos von Desktop und Handy fuer das CI-Artefakt; prueft, dass die Seite ohne JS-Fehler laedt."""
    sync_api = pytest.importorskip("playwright.sync_api")
    ziel = ROOT / ".teststack" / "screenshots"
    ziel.mkdir(parents=True, exist_ok=True)
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:
            try:
                browser = p.chromium.launch(executable_path=os.environ.get("LOIPEN_CHROMIUM", "/opt/pw-browsers/chromium"))
            except Exception:
                pytest.skip("kein Chromium verfuegbar")
        for name, opts in {"desktop": {"viewport": {"width": 1440, "height": 900}},
                           "handy": {**p.devices["Pixel 7"]}}.items():
            seite = browser.new_page(**opts)
            fehler = []
            seite.on("pageerror", lambda e: fehler.append(str(e)))
            seite.goto(VORSCHAU + "/", wait_until="networkidle")
            seite.screenshot(path=str(ziel / f"vorschau-{name}.png"), full_page=True)
            assert not fehler, fehler
            seite.close()
        browser.close()
