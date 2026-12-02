# Datenlücken je Feld und Region

Datenstand der Seite: 2026-11-20T12:00+01:00. Erzeugt aus den Schnappschüssen in tests/fixtures (Quellen bis 30.11.2026) und den OSM-Fixtures vom 20.11.2026, nicht aus dem NAS-Stand; die Zahlen sind deshalb für den Vergleich gedacht, nicht als Tageswert.

Gezählt wird, was die Seite zeigt. „Fehlt“ heißt: Die Seite zeigt nichts dazu. Ob es die Angabe in der Wirklichkeit gibt (eine Webcam, ein Verleih), sagt die Zahl nicht.

## Kurzfassung (02.12.2026)

2232 Loipen in 291 Gebieten, davon 570 Loipen in 53 deutschen Gebieten. Die größten Lücken:

| Was fehlt | Zahl | Wo es besonders fehlt |
| --- | --- | --- |
| Parkplatz an der Loipe | 2089 von 2232 fehlen (94 %) | überall außer Bayern; in Österreich, der Schweiz und Italien bisher keine einzige Loipe |
| Gehzeit | 1819 fehlen (81 %) | Tirol, Südtirol, Schweiz (außer Graubünden) |
| Merkmale (Kinderwagen, Hunde, Einkehr …) | 1755 fehlen (79 %) | alle Quellen außer tourinfra und ATS |
| Höhenangabe | 1534 fehlen (69 %) | Südtirol, Tirol, Zentralschweiz, Bern |
| Schwierigkeit | 1297 fehlen (58 %) | Schweiz außer Graubünden/Wallis, Tirol, Oberallgäu, Alpenwelt Karwendel |
| Beleuchtung bekannt | 1322 fehlen (59 %) | Tirol, Schweiz, Berchtesgadener Land, Ostallgäu |
| Streckenverlauf | 1195 fehlen (54 %) | Tirol, Südtirol, Schweiz, Oberallgäu, Berchtesgadener Land, Alpenwelt Karwendel |
| Loipengebühr je Gebiet | 220 von 291 Gebieten (76 %) | Bayern 9 von 52 Gebieten, Schweiz 21 von 103 |
| Webcam je Gebiet | 234 von 291 (80 %) | Italien 0 von 30, Steiermark 0 von 25 |
| Langlaufverleih je Gebiet | 194 von 291 (67 %) | Bayern 16 von 52, Bayerischer Wald 2 von 11 |
| Hunderegel, beleuchtete Loipen je Gebiet | 283 bzw. 277 von 291 | fast überall (nur wenige Handangaben) |

**Abdeckung (nicht Thema dieser Auswertung):** In Baden-Württemberg liegt nur ein Gebiet vor (Isny und Maierhöfen, 12 Loipen); Leutkirch und
Kempten stehen in PR #76, die Recherche zu Schwarzwald und Schwäbischer Alb in PR #85. Fehlende Regionen in Bayern und Baden-Württemberg
suchen die Threads „Finde alle Loipen in Bayern“ und „Finde alle Loipen in Baden-Württemberg“. Diese Auswertung zählt nur, wie vollständig die
Angaben der schon vorhandenen Loipen sind.

Wie man liest: Eine Lücke heißt nicht, dass es die Angabe gibt. Hunde, Beleuchtung und Webcams sind oft schlicht nicht vorhanden; die Seite
kann „keine“ nicht von „unbekannt“ unterscheiden (Aufgabe für ein späteres Feld „geprüft, nichts gefunden“).

## Gesamt

| Feld | Ebene | vorhanden | fehlt | Anteil vorhanden |
| --- | --- | ---: | ---: | ---: |
| Länge | Loipe | 1691 | 541 | 76 % |
| Schwierigkeit | Loipe | 935 | 1297 | 42 % |
| Technik klassisch/Skating | Loipe | 1324 | 908 | 59 % |
| Beleuchtung (ja/nein bekannt) | Loipe | 910 | 1322 | 41 % |
| Startpunkt (Koordinate) | Loipe | 1651 | 581 | 74 % |
| Streckenverlauf (GPX/Route) | Loipe | 1037 | 1195 | 46 % |
| Höhenangabe | Loipe | 698 | 1534 | 31 % |
| Gehzeit | Loipe | 413 | 1819 | 19 % |
| Merkmale | Loipe | 477 | 1755 | 21 % |
| Parkplatz an der Loipe | Loipe | 143 | 2089 | 6 % |
| Loipengebühr | Gebiet | 71 | 220 | 24 % |
| Parkplatz im Gebiet | Gebiet | 6 | 285 | 2 % |
| Parkinfo (Text) ohne Koordinate | Gebiet | 2 | 289 | 1 % |
| Haltestelle | Gebiet | 276 | 15 | 95 % |
| Webcam | Gebiet | 57 | 234 | 20 % |
| Langlaufverleih | Gebiet | 97 | 194 | 33 % |
| Hunderegel | Gebiet | 8 | 283 | 3 % |
| beleuchtete Loipen | Gebiet | 14 | 277 | 5 % |
| Wetterstation mit Schneehöhe | Gebiet | 126 | 165 | 43 % |

Grundlage: 2232 Loipen in 291 Gebieten.

## Je Land, Loipen

| Land | Loipen | Länge | Schwierigkeit | Technik klassisch/Skating | Beleuchtung (ja/nein bekannt) | Startpunkt (Koordinate) | Streckenverlauf (GPX/Route) | Höhenangabe | Gehzeit | Merkmale | Parkplatz an der Loipe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DE | 570 | 564 (99 %) | 436 (76 %) | 509 (89 %) | 473 (83 %) | 494 (87 %) | 465 (82 %) | 397 (70 %) | 331 (58 %) | 322 (56 %) | 143 (25 %) |
| AT | 913 | 495 (54 %) | 217 (24 %) | 184 (20 %) | 124 (14 %) | 746 (82 %) | 317 (35 %) | 118 (13 %) | 53 (6 %) | 76 (8 %) | 0 (0 %) |
| CH | 522 | 515 (99 %) | 164 (31 %) | 521 (100 %) | 201 (39 %) | 218 (42 %) | 218 (42 %) | 183 (35 %) | 29 (6 %) | 68 (13 %) | 0 (0 %) |
| IT | 226 | 116 (51 %) | 118 (52 %) | 109 (48 %) | 112 (50 %) | 193 (85 %) | 37 (16 %) | 0 (0 %) | 0 (0 %) | 11 (5 %) | 0 (0 %) |
| LI | 1 | 1 (100 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |

## Je Land, Gebiete

| Land | Gebiete | Loipengebühr | Parkplatz im Gebiet | Parkinfo (Text) ohne Koordinate | Haltestelle | Webcam | Langlaufverleih | Hunderegel | beleuchtete Loipen | Wetterstation mit Schneehöhe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DE | 53 | 9 (17 %) | 6 (11 %) | 1 (2 %) | 44 (83 %) | 33 (62 %) | 16 (30 %) | 1 (2 %) | 3 (6 %) | 22 (42 %) |
| AT | 104 | 35 (34 %) | 0 (0 %) | 1 (1 %) | 100 (96 %) | 15 (14 %) | 44 (42 %) | 6 (6 %) | 8 (8 %) | 104 (100 %) |
| CH | 103 | 21 (20 %) | 0 (0 %) | 0 (0 %) | 102 (99 %) | 9 (9 %) | 26 (25 %) | 1 (1 %) | 3 (3 %) | 0 (0 %) |
| IT | 30 | 6 (20 %) | 0 (0 %) | 0 (0 %) | 29 (97 %) | 0 (0 %) | 11 (37 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| LI | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |

## Je Bundesland, Loipen

| Bundesland | Loipen | Länge | Schwierigkeit | Technik klassisch/Skating | Beleuchtung (ja/nein bekannt) | Startpunkt (Koordinate) | Streckenverlauf (GPX/Route) | Höhenangabe | Gehzeit | Merkmale | Parkplatz an der Loipe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DE Baden-Württemberg | 12 | 12 (100 %) | 12 (100 %) | 12 (100 %) | 0 (0 %) | 5 (42 %) | 5 (42 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| DE Bayern | 558 | 552 (99 %) | 424 (76 %) | 497 (89 %) | 473 (85 %) | 489 (88 %) | 460 (82 %) | 397 (71 %) | 331 (59 %) | 322 (58 %) | 143 (26 %) |
| AT Kärnten | 6 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| AT Salzburg | 21 | 21 (100 %) | 15 (71 %) | 15 (71 %) | 15 (71 %) | 16 (76 %) | 16 (76 %) | 15 (71 %) | 11 (52 %) | 12 (57 %) | 0 (0 %) |
| AT Steiermark | 117 | 116 (99 %) | 112 (96 %) | 42 (36 %) | 43 (37 %) | 52 (44 %) | 52 (44 %) | 39 (33 %) | 27 (23 %) | 23 (20 %) | 0 (0 %) |
| AT Tirol | 750 | 358 (48 %) | 90 (12 %) | 108 (14 %) | 66 (9 %) | 675 (90 %) | 246 (33 %) | 64 (9 %) | 15 (2 %) | 41 (5 %) | 0 (0 %) |
| AT Vorarlberg | 19 | 0 (0 %) | 0 (0 %) | 19 (100 %) | 0 (0 %) | 3 (16 %) | 3 (16 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Basel-Landschaft | 1 | 1 (100 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Bern | 57 | 55 (96 %) | 0 (0 %) | 56 (98 %) | 2 (4 %) | 9 (16 %) | 9 (16 %) | 0 (0 %) | 0 (0 %) | 2 (4 %) | 0 (0 %) |
| CH Freiburg | 7 | 7 (100 %) | 0 (0 %) | 7 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Graubünden | 241 | 241 (100 %) | 129 (54 %) | 241 (100 %) | 149 (62 %) | 154 (64 %) | 154 (64 %) | 144 (60 %) | 29 (12 %) | 52 (22 %) | 0 (0 %) |
| CH Jura | 16 | 16 (100 %) | 0 (0 %) | 16 (100 %) | 0 (0 %) | 1 (6 %) | 1 (6 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Ostschweiz | 32 | 29 (91 %) | 0 (0 %) | 32 (100 %) | 3 (9 %) | 2 (6 %) | 2 (6 %) | 0 (0 %) | 0 (0 %) | 3 (9 %) | 0 (0 %) |
| CH Tessin | 1 | 1 (100 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Waadt | 14 | 14 (100 %) | 0 (0 %) | 14 (100 %) | 0 (0 %) | 1 (7 %) | 1 (7 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Wallis | 94 | 94 (100 %) | 35 (37 %) | 94 (100 %) | 39 (41 %) | 44 (47 %) | 44 (47 %) | 39 (41 %) | 0 (0 %) | 3 (3 %) | 0 (0 %) |
| CH Zentralschweiz | 58 | 56 (97 %) | 0 (0 %) | 58 (100 %) | 8 (14 %) | 7 (12 %) | 7 (12 %) | 0 (0 %) | 0 (0 %) | 8 (14 %) | 0 (0 %) |
| CH Zürich | 1 | 1 (100 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| IT Südtirol | 203 | 93 (46 %) | 95 (47 %) | 109 (54 %) | 111 (55 %) | 193 (95 %) | 37 (18 %) | 0 (0 %) | 0 (0 %) | 10 (5 %) | 0 (0 %) |
| IT Venetien | 23 | 23 (100 %) | 23 (100 %) | 0 (0 %) | 1 (4 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (4 %) | 0 (0 %) |
| LI Liechtenstein | 1 | 1 (100 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |

## Je Bundesland, Gebiete

| Bundesland | Gebiete | Loipengebühr | Parkplatz im Gebiet | Parkinfo (Text) ohne Koordinate | Haltestelle | Webcam | Langlaufverleih | Hunderegel | beleuchtete Loipen | Wetterstation mit Schneehöhe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DE Baden-Württemberg | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) |
| DE Bayern | 52 | 9 (17 %) | 6 (12 %) | 1 (2 %) | 43 (83 %) | 33 (63 %) | 16 (31 %) | 1 (2 %) | 3 (6 %) | 21 (40 %) |
| AT Kärnten | 6 | 1 (17 %) | 0 (0 %) | 0 (0 %) | 6 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 6 (100 %) |
| AT Salzburg | 4 | 3 (75 %) | 0 (0 %) | 0 (0 %) | 3 (75 %) | 2 (50 %) | 3 (75 %) | 2 (50 %) | 1 (25 %) | 4 (100 %) |
| AT Steiermark | 25 | 2 (8 %) | 0 (0 %) | 0 (0 %) | 22 (88 %) | 0 (0 %) | 5 (20 %) | 0 (0 %) | 0 (0 %) | 25 (100 %) |
| AT Tirol | 68 | 29 (43 %) | 0 (0 %) | 1 (1 %) | 68 (100 %) | 13 (19 %) | 35 (51 %) | 4 (6 %) | 7 (10 %) | 68 (100 %) |
| AT Vorarlberg | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) |
| CH Basel-Landschaft | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Bern | 21 | 6 (29 %) | 0 (0 %) | 0 (0 %) | 21 (100 %) | 0 (0 %) | 2 (10 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Freiburg | 4 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 4 (100 %) | 0 (0 %) | 1 (25 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Graubünden | 22 | 10 (45 %) | 0 (0 %) | 0 (0 %) | 22 (100 %) | 7 (32 %) | 9 (41 %) | 1 (5 %) | 2 (9 %) | 0 (0 %) |
| CH Jura | 4 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 4 (100 %) | 0 (0 %) | 1 (25 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Ostschweiz | 6 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 6 (100 %) | 0 (0 %) | 1 (17 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Tessin | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Waadt | 7 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 7 (100 %) | 0 (0 %) | 3 (43 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Wallis | 23 | 5 (22 %) | 0 (0 %) | 0 (0 %) | 23 (100 %) | 2 (9 %) | 8 (35 %) | 0 (0 %) | 1 (4 %) | 0 (0 %) |
| CH Zentralschweiz | 13 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 13 (100 %) | 0 (0 %) | 1 (8 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| CH Zürich | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| IT Südtirol | 28 | 6 (21 %) | 0 (0 %) | 0 (0 %) | 27 (96 %) | 0 (0 %) | 11 (39 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| IT Venetien | 2 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 2 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| LI Liechtenstein | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |

## Deutsche Regionen, Loipen

| Region | Loipen | Länge | Schwierigkeit | Technik klassisch/Skating | Beleuchtung (ja/nein bekannt) | Startpunkt (Koordinate) | Streckenverlauf (GPX/Route) | Höhenangabe | Gehzeit | Merkmale | Parkplatz an der Loipe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Württembergisches Allgäu (Baden-Württemberg) | 12 | 12 (100 %) | 12 (100 %) | 12 (100 %) | 0 (0 %) | 5 (42 %) | 5 (42 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Alpenwelt Karwendel (Bayern) | 15 | 15 (100 %) | 0 (0 %) | 15 (100 %) | 1 (7 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (7 %) | 0 (0 %) |
| Ammergauer Alpen (Bayern) | 27 | 27 (100 %) | 27 (100 %) | 27 (100 %) | 27 (100 %) | 27 (100 %) | 27 (100 %) | 0 (0 %) | 0 (0 %) | 1 (4 %) | 0 (0 %) |
| Bayerischer Wald (Bayern) | 253 | 253 (100 %) | 206 (81 %) | 253 (100 %) | 253 (100 %) | 253 (100 %) | 253 (100 %) | 253 (100 %) | 187 (74 %) | 170 (67 %) | 56 (22 %) |
| Bayerisches Inntal (Bayern) | 8 | 8 (100 %) | 1 (12 %) | 8 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Berchtesgadener Land (Bayern) | 6 | 6 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 6 (100 %) | 1 (17 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (17 %) |
| Chiemgau (Bayern) | 69 | 69 (100 %) | 61 (88 %) | 69 (100 %) | 69 (100 %) | 69 (100 %) | 69 (100 %) | 69 (100 %) | 69 (100 %) | 61 (88 %) | 46 (67 %) |
| Fichtelgebirge (Bayern) | 75 | 75 (100 %) | 72 (96 %) | 75 (100 %) | 75 (100 %) | 75 (100 %) | 75 (100 %) | 75 (100 %) | 75 (100 %) | 61 (81 %) | 17 (23 %) |
| Leitzachtal (Bayern) | 17 | 15 (88 %) | 15 (88 %) | 0 (0 %) | 15 (88 %) | 17 (100 %) | 14 (82 %) | 0 (0 %) | 0 (0 %) | 13 (76 %) | 11 (65 %) |
| Oberallgäu (Bayern) | 43 | 42 (98 %) | 3 (7 %) | 28 (65 %) | 3 (7 %) | 2 (5 %) | 2 (5 %) | 0 (0 %) | 0 (0 %) | 3 (7 %) | 0 (0 %) |
| Ostallgäu (Bayern) | 13 | 10 (77 %) | 8 (62 %) | 10 (77 %) | 0 (0 %) | 10 (77 %) | 1 (8 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Priental (Bayern) | 4 | 4 (100 %) | 4 (100 %) | 0 (0 %) | 4 (100 %) | 4 (100 %) | 1 (25 %) | 0 (0 %) | 0 (0 %) | 1 (25 %) | 0 (0 %) |
| Tegernseer Tal (Bayern) | 26 | 26 (100 %) | 25 (96 %) | 10 (38 %) | 26 (100 %) | 26 (100 %) | 17 (65 %) | 0 (0 %) | 0 (0 %) | 11 (42 %) | 12 (46 %) |
| Zwei-Seen-Land (Kochelsee, Walchensee) (Bayern) | 2 | 2 (100 %) | 2 (100 %) | 2 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |

## Deutsche Regionen, Gebiete

| Region | Gebiete | Loipengebühr | Parkplatz im Gebiet | Parkinfo (Text) ohne Koordinate | Haltestelle | Webcam | Langlaufverleih | Hunderegel | beleuchtete Loipen | Wetterstation mit Schneehöhe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Württembergisches Allgäu (Baden-Württemberg) | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) |
| Alpenwelt Karwendel (Bayern) | 3 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Ammergauer Alpen (Bayern) | 3 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Bayerischer Wald (Bayern) | 11 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 11 (100 %) | 11 (100 %) | 2 (18 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Bayerisches Inntal (Bayern) | 2 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 2 (100 %) |
| Berchtesgadener Land (Bayern) | 5 | 0 (0 %) | 1 (20 %) | 0 (0 %) | 5 (100 %) | 3 (60 %) | 1 (20 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Chiemgau (Bayern) | 9 | 8 (89 %) | 0 (0 %) | 0 (0 %) | 9 (100 %) | 9 (100 %) | 8 (89 %) | 0 (0 %) | 2 (22 %) | 8 (89 %) |
| Fichtelgebirge (Bayern) | 5 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 5 (100 %) | 5 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| Leitzachtal (Bayern) | 2 | 1 (50 %) | 2 (100 %) | 0 (0 %) | 2 (100 %) | 1 (50 %) | 1 (50 %) | 1 (50 %) | 0 (0 %) | 2 (100 %) |
| Oberallgäu (Bayern) | 4 | 0 (0 %) | 0 (0 %) | 1 (25 %) | 4 (100 %) | 0 (0 %) | 2 (50 %) | 0 (0 %) | 0 (0 %) | 4 (100 %) |
| Ostallgäu (Bayern) | 2 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 2 (100 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 2 (100 %) |
| Priental (Bayern) | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (100 %) | 1 (100 %) | 1 (100 %) | 0 (0 %) | 1 (100 %) | 1 (100 %) |
| Tegernseer Tal (Bayern) | 4 | 0 (0 %) | 3 (75 %) | 0 (0 %) | 4 (100 %) | 3 (75 %) | 1 (25 %) | 0 (0 %) | 0 (0 %) | 2 (50 %) |
| Zwei-Seen-Land (Kochelsee, Walchensee) (Bayern) | 1 | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |

## Deutsche Gebiete mit den meisten Lücken

Je Gebiet die Felder, die bei mindestens einer Loipe bzw. im Gebiet fehlen.

| Region | Gebiet | Loipen | fehlt im Gebiet | fehlt bei Loipen |
| --- | --- | ---: | --- | --- |
| Alpenwelt Karwendel | Krün und Klais | 8 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Alpenwelt Karwendel | Mittenwald | 1 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Alpenwelt Karwendel | Wallgau | 6 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Ostallgäu | Füssen, Weißensee und Hopfen am See | 3 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Länge, Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerisches Inntal | Kiefersfelden | 2 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Schwierigkeit, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerisches Inntal | Oberaudorf | 6 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Schwierigkeit, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Berchtesgadener Land | Marktschellenberg | 1 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Zwei-Seen-Land (Kochelsee, Walchensee) | Kochel am See und Walchensee | 2 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Berchtesgadener Land | Schönau a. Königssee | 1 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Oberallgäu | Balderschwang | 4 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Schwierigkeit, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Oberallgäu | Hörnerdörfer (Fischen, Obermaiselstein, Bolsterlang, Ofterschwang) | 22 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Hunderegel, beleuchtete Loipen | Länge, Schwierigkeit, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Oberallgäu | Wertach | 3 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Berchtesgadener Land | Berchtesgaden | 2 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Berchtesgadener Land | Bischofswiesen | 1 | Loipengebühr, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale |
| Berchtesgadener Land | Ramsau | 1 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Oberallgäu | Oberstdorf | 14 | Loipengebühr, Parkplatz im Gebiet, Webcam, Hunderegel, beleuchtete Loipen | Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Ostallgäu | Pfronten | 10 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Schwierigkeit, Beleuchtung (ja/nein bekannt), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Tegernseer Tal | Gmund | 5 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Technik klassisch/Skating, Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Württembergisches Allgäu | Isny und Maierhöfen | 12 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Beleuchtung (ja/nein bekannt), Startpunkt (Koordinate), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Ammergauer Alpen | Bad Kohlgrub und Bad Bayersoien | 5 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Ammergauer Alpen | Oberammergau und Ettal | 13 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Ammergauer Alpen | Unterammergau und Saulgrub | 9 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Haltestelle, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Tegernseer Tal | Bad Wiessee | 4 | Loipengebühr, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Technik klassisch/Skating, Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Bodenmais und Bretterschachten | 31 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Dreisessel, Neureichenau und Wegscheid | 22 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Hohenbogen, Furth im Wald und Waldmünchen | 22 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Lamer Winkel (Arrach, Lohberg, Arnbruck) | 13 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Nationalpark (Spiegelau, Neuschönau, Grafenau) | 31 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Rusel und Oberbreitenau (Deggendorf) | 11 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Schöfweg und Dreiburgenland | 14 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Vorderer Bayerischer Wald (Falkenstein, Brennberg) | 11 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Leitzachtal | Bayrischzell | 11 | Parkinfo (Text) ohne Koordinate, beleuchtete Loipen | Länge, Schwierigkeit, Technik klassisch/Skating, Beleuchtung (ja/nein bekannt), Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Leitzachtal | Fischbachau | 6 | Loipengebühr, Parkinfo (Text) ohne Koordinate, Webcam, Langlaufverleih, Hunderegel, beleuchtete Loipen | Technik klassisch/Skating, Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Parkplatz an der Loipe |
| Tegernseer Tal | Rottach-Egern | 7 | Loipengebühr, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen | Schwierigkeit, Technik klassisch/Skating, Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Mauth, Finsterau und Freyung | 48 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Zwiesel, Bayerisch Eisenstein und Frauenau | 37 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Merkmale, Parkplatz an der Loipe |
| Fichtelgebirge | Ochsenkopf (Bischofsgrün, Fichtelberg, Warmensteinach) | 31 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Merkmale, Parkplatz an der Loipe |
| Fichtelgebirge | Waldstein und Weißenstadt | 16 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Merkmale, Parkplatz an der Loipe |
| Priental | Sachrang | 4 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel | Technik klassisch/Skating, Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Tegernseer Tal | Kreuth | 10 | Loipengebühr, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen | Streckenverlauf (GPX/Route), Höhenangabe, Gehzeit, Merkmale, Parkplatz an der Loipe |
| Bayerischer Wald | Sankt Englmar und Grandsberg | 13 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Schwierigkeit, Merkmale, Parkplatz an der Loipe |
| Fichtelgebirge | Steinwald | 8 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Merkmale, Parkplatz an der Loipe |
| Fichtelgebirge | Kornberg (Schönwald, Marktleuthen) | 6 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Parkplatz an der Loipe |
| Fichtelgebirge | Kösseine und Luisenburg (Tröstau, Wunsiedel) | 14 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Parkplatz an der Loipe |
| Chiemgau | Chieming | 2 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Langlaufverleih, Hunderegel, beleuchtete Loipen, Wetterstation mit Schneehöhe | Parkplatz an der Loipe |
| Chiemgau | Marquartstein / Grassau | 8 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen | Schwierigkeit, Merkmale |
| Chiemgau | Ruhpolding | 8 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen | Merkmale, Parkplatz an der Loipe |
| Chiemgau | Schleching | 9 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen | Merkmale, Parkplatz an der Loipe |
| Chiemgau | Inzell | 11 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel | Schwierigkeit, Merkmale |
| Chiemgau | Reit im Winkl | 22 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel | Schwierigkeit, Parkplatz an der Loipe |
| Chiemgau | Siegsdorf | 2 | Loipengebühr, Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen | – |
| Chiemgau | Bergen | 2 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen | – |
| Chiemgau | Unterwössen | 5 | Parkplatz im Gebiet, Parkinfo (Text) ohne Koordinate, Hunderegel, beleuchtete Loipen | – |

## Live-Stand (Live-Prüfung vom 02.12.2026, 17:56)

Die Live-Prüfung (PR #90) hat die Lückentabelle erstmals mit echten Quellen erzeugt. Sie zählt 2113 Loipen in 293 Gebieten. Die Fixture-Zahlen oben bleiben die Vergleichsbasis, die Live-Zahlen sind die ehrlichere.

| Feld | vorhanden | Anteil |
| --- | ---: | ---: |
| Länge | 1560 von 2113 | 74 % |
| Schwierigkeit | 870 | 41 % |
| Technik | 1298 | 61 % |
| Beleuchtung bekannt | 926 | 44 % |
| Startpunkt | 1581 | 75 % |
| Streckenverlauf | 737 | 35 % |
| Parkplatz an der Loipe | 141 | 7 % |

Gebiete (293): Loipengebühr 74 (25 %), Webcam 63 (22 %), Verleih 95 (32 %), Hunderegel 8 (3 %), beleuchtete Loipen 20 (7 %).

Bayern (582 Loipen, 94 Gebiete): Länge 99 %, Schwierigkeit 70 %, Startpunkt 80 %, Streckenverlauf 74 %, Gebühr 14 % der Gebiete, Webcam 40 %, Verleih 20 %, Hunderegel 1 %. Baden-Württemberg: 12 Loipen (nur Isny und das Württembergische Allgäu), alle ohne Koordinate und Streckenverlauf.

### Probleme der Live-Quellen am selben Tag

- kleinwalsertal: HTTP 403 (Quelle sperrt den Abruf).
- steiermark: HTTP 503 (vermutlich vorübergehend).
- osttirol: 0 Loipen, „Seitenaufbau geändert?“.
- tegernsee: 0 Loipen, keine Schneebericht-Seite liefert einen Loipenzustand.
- Unbekannte Statuswörter: fuessen „geöffnet ❄️“, myswitzerland „fahrbar-gut“, tirol „Heute geschlossen“.

Diese Quellprobleme brauchen jeweils zuerst einen Fixture-Test mit echtem Schnappschuss, dann die Reparatur (CLAUDE.md Regel 10).
