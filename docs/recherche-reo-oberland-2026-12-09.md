# Recherche Regionalentwicklung Oberland (09.12.2026)

Auftrag von Stefan: Die Seite https://www.regionalentwicklung-oberland.de/schneebericht/ prüfen, was für das Oberland noch fehlt. Schnappschüsse: `tests/fixtures/regionalentwicklung-oberland/2026-12-09/` (Runden 36 bis 40, Protokoll in `tests/fixtures/schnappschuss-protokoll.txt`).

## Befund zur Quelle

| Frage | Antwort |
|---|---|
| Was ist die Seite? | Die Regionalentwicklung Oberland KU (Miesbach) bietet Gastgebern einen Schneebericht zum Einbinden an. Die Seite selbst enthält nur drei Widget-Platzhalter. „Oberland“ heißt hier der **Landkreis Miesbach** (17 Gemeinden), nicht das Tölzer Land oder Garmisch. |
| robots.txt | Beide Hosts erlauben den Abruf (`regionalentwicklung-oberland.de` sperrt nur Suche und wp-json, `datahub.tourismus-kompetenz.de` hat `Disallow:` leer). |
| Nutzungsbedingungen | Keine eigenen. Das Impressum untersagt Vervielfältigung und Weitergabe der Inhalte ohne schriftliche Genehmigung. Deshalb `nur_test` und eine Erlaubnismail. |
| Datenstruktur | Das Widget fragt per POST die öffentliche GraphQL-Schnittstelle `datahub.tourismus-kompetenz.de/pimcore-graphql-webservices/schneebericht` ab, ohne Schlüssel. GET liefert 403, deshalb braucht der Fetcher jetzt `post_json`. Es gibt 605 Aktivitäten, davon 75 in der Kategorie Langlaufen (id 47802). |
| Felder je Loipe | id, Titel, Länge in m, Schwierigkeit 1 bis 3, Status (1 offen, 2 geschlossen), Gemeinden, Nachtloipe, präparierte Länge klassisch und Skating, Stand der Gemeinde. Keine Koordinaten, kein Streckenverlauf. |
| Stand | Alle 75 Loipen stehen vor der Saison (Schnappschuss 09.12.): 74 geschlossen, 1 offen (Großhartpenninger Sportplatzrunde, Holzkirchen). |

## Abgleich mit dem Bestand

| Gemeinde | Loipen | Vorher | Jetzt |
|---|---|---|---|
| Bayrischzell 10, Fischbachau 6, Kreuth 11, Rottach-Egern 7, Gmund 6, Bad Wiessee 3 | 43 | eigene Seiten (ats) mit Status | zusätzlich REO (Rang 3), Dubletten gewinnt die eigene Seite |
| Schliersee 4, Hausham 2 | 6 | nur Loipenportal (Schliersee) | REO, Gebiet `schliersee` |
| **Holzkirchen 10** | 10 (40,2 km) | nur OSM-Lage ohne Status | neu mit Status, Gebiet `holzkirchen` |
| **Waakirchen 7, Valley 4, Warngau 3, Otterfing 1, Weyarn 1** | 16 | fehlten | neu, je ein Gebiet |

Nicht im Landkreis Miesbach und damit **nicht** in dieser Quelle: Bad Tölz, Lenggries, Jachenau, Garmisch-Partenkirchen, Murnau, Weilheim, Schongau (siehe [recherche-oberland-2026-11-30.md](recherche-oberland-2026-11-30.md)). Miesbach selbst hat in der Kategorie keine Loipe.

## Technik

- Neuer Adapter `loipen/adapters/reo_cloud.py` (P52), Fetcher mit `post_json` (robots.txt und Abstand je Domain gelten wie bei GET), Abfrage nur lesend.
- Quelle `regionalentwicklung-oberland`, `nur_test`, Rang 3. Sechs neue Gebiete in `config/gebiete.yaml`. Lage und Höhe der Gebiete sind Ortsmitten und gerundete Höhen von Hand, nicht aus einer Quelle.
- Tests: `tests/test_reo_cloud.py` mit echtem Schnappschuss der Antwort. Nicht getestet ist der offene Zustand außer dem einen Fall im Schnappschuss; `generalCondition` (Wert 5 oder 6) ist unklar und wird nur im Rohtext gehalten.
- Hosts `www.regionalentwicklung-oberland.de` und `datahub.tourismus-kompetenz.de` in `config/cloud-umgebung.yaml`; Stefan muss sie in der Umgebung ergänzen.

## Nächste Schritte

1. Stefan versendet die Mail `erlaubnis-mails-reo.md` (Projektordner `livegang/vorbereitung/`).
2. Zweiter Schnappschuss im Januar mit echten Zuständen (Status 1 und `generalCondition`).
3. Die übrigen Oberland-Orte (Tölz, Lenggries, Garmisch) bleiben offen, siehe Projektplan.
