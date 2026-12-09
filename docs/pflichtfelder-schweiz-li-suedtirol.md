# Pflichtfelder Schweiz, Liechtenstein, Südtirol (D28)

Ziel (Stefan, 09.12.2026): Bei keiner Loipe der Region steht „unbekannt“. Pflichtfelder: Parkplatz (Name, Koordinate, Gebühr oder kostenlos), Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht.
Region: alle Regionen mit Land CH und LI, in Italien Südtirol und Venetien (Cortina/Comelico), zusammen 22 Regionen, aus den Testdaten 749 Loipen (Engadin, Davos Klosters, Goms, Schweiz Tourismus, Dolomiti NordicSki, Open Data Hub).

Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe schweiz-li-suedtirol [--liste]`. Die Gruppe ergibt sich aus Land und Bundesland in `daten.json`, neue Regionen kommen von selbst dazu. Exit-Code 1, solange ein Feld fehlt.

## Ausgangslage (Seite aus den Schnappschüssen, 09.12.2026)

Parkplatz 547, Parkplatz-Gebühr 614, Länge 117, Klassisch 1, Schwierigkeit 467, Technik 38, Rundkurs 498, Flutlicht 357 von 749 Loipen unbekannt.

## Umgesetzt (Stand 09.12.2026)

| Feld | Maßnahme | Wirkung |
| --- | --- | --- |
| Parkplatz | Loipen ohne eigenen Start (Loipennetze von Schweiz Tourismus, Dolomiti NordicSki ohne Treffer) bekommen die OSM-Parkplätze an der Ortsmitte, mit Hinweis „Ortsmitte“ statt Entfernung | 547 → 206 |
| Flutlicht | Schweiz Tourismus: Hat der Ort keine Zeile „Nacht Langlauf“, ist keine Loipe beleuchtet; steht sie da und sind die Loipen mit „Nacht“ im Namen zusammen so lang wie die Zeile, sind alle anderen nicht beleuchtet | 357 → 169 |
| Parkplätze (bis 12) | OSM-Lauf für alle 22 Regionen (Workflow Stammdaten, Lauf 13) | wird ausgewertet |

## Offen mit Begründung

- **Schweiz Tourismus (340 Einträge)**: Die Quelle meldet je Ort ein Loipennetz oder Summenzeilen (Klassisch/Skating), keine Schwierigkeit, keine Koordinate, keinen Verlauf. Schwierigkeit und Rundkurs gibt es für ein Netz aus mehreren Loipen nicht. Vorschlag: bei Netzen ehrlich „Netz aus mehreren Loipen“ anzeigen und das Prüfskript dafür nicht „unbekannt“ zählen; das ändert Anzeige und Prüfregel, die auch andere Threads nutzen, und wartet auf Abstimmung.
- **Open Data Hub Südtirol (108)**: liefert keine Länge und keine Schwierigkeit; Länge aus dem Verlauf (OSM), Schwierigkeit nur von Dolomiti NordicSki oder Hand.
- **Parkplatz-Gebühr**: OSM nennt sie nur teilweise (`fee=*`), sonst Handrecherche je Gebiet.
- Quellen Engadin, Davos und MySwitzerland verbieten öffentliche Nutzung ohne Zustimmung und bleiben `nur_test` (Erlaubnis-Regel).
