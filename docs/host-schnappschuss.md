# Host-Schnappschuss: Seiten holen, die die Cloud-Umgebung nicht erreicht

Die Cloud-Umgebung „loipenblick“ lässt höchstens 128 Hosts zu. Für alle anderen holt ein Skript Schnappschüsse, und
die Region-Threads lesen sie aus dem Repo.

## Ablauf

1. Hosts in `scripts/host_schnappschuss.txt` eintragen (`host [pfad-oder-url ...]`). Nur Quellen mit `erlaubnis: nur_test`
   oder reine Recherche; die Schnappschüsse sind intern und werden nicht öffentlich gezeigt.
2. Workflow **Host-Schnappschuss** von Hand starten (Actions > Run workflow; optional `nur` = einzelne Hosts) oder auf Stefans PC:
   `python scripts/host_schnappschuss.py --nur www.schliersee.de --ausgabe C:\...\Loipenblick\schnappschuesse\2026-12-10`
3. Ergebnis: Branch `schnappschuesse`, Ordner `schnappschuesse/<Datum>/<host>/…` plus `manifest.json` (Status je Adresse:
   200, `ROBOTS_VERBOT`, `ROBOTS_403_VERBOT`, `NICHT_ERREICHBAR`, `FEHLER`). Auch als Workflow-Artefakt herunterladbar.
4. Lesen in der Cloud: `git fetch origin schnappschuesse && git show FETCH_HEAD:schnappschuesse/<Datum>/<host>/manifest.json`
   (oder `git worktree add /tmp/sn FETCH_HEAD`). Wird daraus ein Parser, kommt der Schnappschuss als Fixture
   (`tests/fixtures/<quelle>/JJJJ-MM-TT/`) in den PR, wie bisher (CLAUDE.md Regel 10).

## Regeln des Skripts

- Pro Host zuerst `robots.txt` (wird mitgespeichert). 401/403 oder Verbot heißt: nichts abrufen, im Manifest vermerkt.
  `Crawl-delay` wird beachtet. Mindestens 5 s Pause je Host, nie parallel, 40 s Zeitlimit, maximal 5 MB je Datei.
- Ohne Pfade: Startseite und bis zu 15 Links desselben Hosts mit Loipe/Langlauf/Schnee/Winter/Ski in Adresse oder Text.
  Mit Pfaden oder URLs: genau diese, keine Links.
- Eingebettete Browser-Schlüssel (Google Maps, Outdooractive) werden vor dem Speichern entfernt.
- Overpass, Geofabrik und tourinfra bleiben bei ihren eigenen Workflows (Stammdaten, OSM); Overpass sperrt Roboter per robots.txt,
  das Skript würde es also überspringen.

Test: `tests/test_host_schnappschuss.py` (lokaler Testserver, kein Netz).
