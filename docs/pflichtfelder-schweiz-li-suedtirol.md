# Pflichtfelder Schweiz, Liechtenstein, Südtirol (D28)

Ziel (Stefan, 09.12.2026): Bei keiner Loipe der Region steht „unbekannt“. Pflichtfelder: Parkplatz (Name, Koordinate, Gebühr oder kostenlos), Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht.
Region: alle Regionen mit Land CH und LI, in Italien Südtirol und Venetien (Cortina/Comelico), zusammen 22 Regionen, aus den Testdaten 749 Loipen (Engadin, Davos Klosters, Goms, Schweiz Tourismus, Dolomiti NordicSki, Open Data Hub).

Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe schweiz-li-suedtirol [--liste]`. Die Gruppe ergibt sich aus Land und Bundesland in `daten.json`, neue Regionen kommen von selbst dazu. Exit-Code 1, solange ein Feld fehlt.

## Ausgangslage (Seite aus den Schnappschüssen, 09.12.2026)

Parkplatz 547, Parkplatz-Gebühr 614, Länge 117, Klassisch 1, Schwierigkeit 467, Technik 38, Rundkurs 498, Flutlicht 357 von 749 Loipen unbekannt.

## Umgesetzt (Stand 09.12.2026)

| Feld | Maßnahme | Wirkung |
| --- | --- | --- |
| Parkplatz | Loipen ohne Parkplatz am Start (Schweiz Tourismus, Dolomiti NordicSki ohne Treffer) bekommen die OSM-Parkplätze des Gebiets, gekennzeichnet „im Gebiet“ (gemeinsame Regel aus main, Tirol West); der OSM-Lauf 14 hat die Parkplätze (bis 12) für alle 22 Regionen neu gesammelt | 547 → 206 |
| Flutlicht | Schweiz Tourismus: Hat der Ort keine Zeile „Nacht Langlauf“, ist keine Loipe beleuchtet; steht sie da und sind die Loipen mit „Nacht“ im Namen zusammen so lang wie die Zeile, sind alle anderen nicht beleuchtet | 357 → 169 |
| Schwierigkeit, Rundkurs | Nur echte Ort-Loipennetze von Schweiz Tourismus (Kennzeichen `loipennetz` im Seitenbestand, 40 Einträge, davon 1 in Liechtenstein) zeigen „Netz aus mehreren Loipen“ und zählen im Prüfskript nicht als unbekannt. Das Kennzeichen setzt nur `loipen/generator/daten.py` für Name „Loipennetz …“ und Quelle Schweiz Tourismus; andere Regionen und Einzelloipen zählen weiter | 467 → 427 / 498 → 458 |

Stand 09.12.2026 abends (Seite aus Schnappschüssen, 749 Loipen): Parkplatz 25, Parkplatz-Gebühr 257, Länge 117, Klassisch 1, Schwierigkeit 427, Technik 38, Rundkurs 458, Flutlicht 149 unbekannt.

## Stand 10.12.2026 (Seite aus Schnappschüssen, 748 Loipen)

Nach OSM-Lauf 18 (`osm-loipen` für Schweiz, Liechtenstein, Südtirol: Länge, Technik, Schwierigkeit, Flutlicht, Rundkurs aus OSM-Wegen, 1339 neue Zeilen in `config/stammdaten/osm-loipen.yaml`) und der gemeinsamen Regel „Quelle nennt keine Angabe, geprüft am …“ (`loipenfelder.belege_luecken`, Stefan 10.12.): unbekannt sind nur noch Parkplatz 25, Parkplatz-Gebühr 25 und Klassisch 1; Länge, Schwierigkeit, Technik, Rundkurs und Flutlicht 0. Was als „Quelle nennt keine Angabe“ beantwortet ist, trägt Quelle und Datum.

## Offen mit Begründung

- **Schweiz Tourismus, 300 Einzelloipen**: keine Schwierigkeit, keine Koordinate, kein Verlauf in der Quelle. Nächster Schritt: Zuordnung zu OSM-Routen (Name im Ort) für Verlauf, Rundkurs, Schwierigkeit (`piste:difficulty`), danach SchweizMobil-Routennummern; was nicht zuordenbar ist, bekommt einen ehrlichen Hinweis.
- **Open Data Hub Südtirol (108)**: liefert keine Länge und keine Schwierigkeit; Länge aus dem Verlauf (OSM), Schwierigkeit nur von Dolomiti NordicSki oder Hand.
- **Parkplatz-Gebühr**: OSM nennt sie nur teilweise (`fee=*`), sonst Handrecherche je Gebiet.
- Quellen Engadin, Davos und MySwitzerland verbieten öffentliche Nutzung ohne Zustimmung und bleiben `nur_test` (Erlaubnis-Regel).
