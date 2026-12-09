# Volle Live-Prüfung der Hosts (Mitternacht, Europe/Berlin)

Stand 09.12.2026. Gehört zu [cloud-hosts.md](cloud-hosts.md) und dem Workflow „Live-Prüfung“ (`.github/workflows/live.yml`, `scripts/live_pruefung.py`).

## Stichprobe vom 09.12.2026 (Cloud-Umgebung)

Ergebnis: **fast nichts erreichbar, Ursache ist die Umgebung, nicht die Quellen.** 81 Hosts aus Block A bis C abgerufen (alle 58 aus A und B, 16 zufällige aus C): jeder Abruf außer `api.github.com` (200), `objects.githubusercontent.com` (404, ohne Pfad normal) und `raw.githubusercontent.com` (400, ohne Pfad normal) endete mit `403 agent proxy: no rule or network setting allows this host`. Das ist die Sperre der Cloud-Umgebung, kein Fehler der Zielseite.

Grund: Der Thread lief in der Umgebung „Default“ (Netzwerk „limited“, keine eigenen Hosts). Die Umgebung „loipenblick“ hat nach wie vor nur die 16 alten Hosts (tegernsee, bayrischzell, fischbachau, aschau, module.tourinfra, www.tirol.at, tirol.mapservices.eu, kitzbueheler-alpen, langlaufdorf, berchtesgaden, salzburgerland, kufstein, saalfelden-leogang, geosphere, api.brightsky.dev, opendata.dwd.de). Die Liste aus `cloud-hosts.md` ist dort nicht eingetragen oder gilt erst für neue Sitzungen. Neue Threads müssen in „loipenblick“ gestartet werden.

## Was der volle Lauf prüfen soll

1. **Erreichbarkeit aller Hosts** aus `cloud-hosts.md` Block A bis C (D optional): `python scripts/host_erreichbarkeit.py --bloecke A B C --ausgabe bericht.md`. Je Host Status oder Fehler; 403 mit „agent proxy“ = Freigabe fehlt, 403 von der Seite selbst = Sperre der Quelle, 429/503 = später wiederholen.
2. **robots.txt** je Quelle: Abruf noch erlaubt? (Regel: robots-gesperrte Quellen werden nicht angebunden.)
3. **Struktur der Quellseiten**: Workflow „Live-Prüfung“ (`live_pruefung.py`) je Quelle: Anzahl Loipen > 0, keine Parser-Fehler, keine neuen unbekannten Begriffe, Vergleich mit dem letzten Fixture-Schnappschuss. Wetter: DWD und Bright Sky werden geparst.
4. **Schnittstellen**: tourinfra (module.tourinfra.com), Open Data Hub, Geosphere, Overpass (`/api/status`), Geofabrik, Waymarked Trails mit je einer leichten Anfrage.
5. **Bericht**: Tabelle erreichbar/nicht erreichbar mit Ursache, Liste der Quellen mit geänderter Struktur (erst Fixture-Test, dann Reparatur, CLAUDE.md Regel 10). Ergebnis in den Projektplan und an Stefan.

Regeln: nur lesend, höflicher User-Agent, 1 s Abstand (Workflow 5 s), nie Last. Der Lauf in der Cloud-Umgebung braucht die Freigabe; ohne sie läuft die Prüfung im GitHub-Runner (Workflow, startet mit „Run workflow“ unter Actions).
