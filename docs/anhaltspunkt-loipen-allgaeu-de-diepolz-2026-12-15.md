# Anhaltspunkt: Loipen Diepolz/Knottenried (loipen-allgaeu.de, von Hand eingesehen)

Stand 15.12.2026. Herkunft: **Anhaltspunkt loipen-allgaeu.de, von Stefan am 15.12.2026 im Browser von Hand eingesehen und in den Chat kopiert. Nicht belegt.** Die Angaben dienen nur dem Abgleich mit lokalen Quellen. Sie werden nicht angezeigt und nicht als Wert übernommen.

## Regel für loipen-allgaeu.de (Stefan 15.12.2026)

- loipen-allgaeu.de ist per robots.txt gesperrt und ein Sammeldienst. Es wird **nichts automatisiert abgerufen** (kein Schnappschuss-Workflow, kein Parser, kein Umgehen).
- Aufgenommen wird nur, was Stefan von Hand schickt, und nur als Anhaltspunkt in dieser Art Datei.
- Der Gespurt-Hinweis („nicht gespurt“) ist eine Momentaufnahme der Seite und wird **nicht** als Status übernommen.
- Belegt und angezeigt wird erst, was eine lokale Quelle (Gemeinde, Tourismus, Verein, OSM) hergibt.
- Rechtlich heikel: Die Übersichten sind die Datenbank eines Betreibers (Datenbankschutz, §§ 87a ff. UrhG). Ganze Übersichten systematisch zu übernehmen wäre problematisch. Einzelne Angaben (Länge, Schwierigkeit) als Hinweis zum Abgleich mit der lokalen Quelle sind unkritischer, weil wir am Ende die Werte der lokalen Quelle zeigen.

## Die fünf Loipen

| Loipe | Charakter | Max. Höhendiff. | Starthöhe | Startpunkt | Technik und Länge | Mögliche Entsprechung bei uns |
|---|---|---|---|---|---|---|
| Diepolzer Talrunde (offenes, leicht hügeliges Gelände über Moorwiesen) | mittel | 40 m | 980 m | P Diepolz-Reute | klassisch und Skating, je 4,5 km | Loipenportal Immenstadt „Talrunde leicht“ (4,4 km) bzw. „Talrunde schwer“ (4,1 km) |
| Moosrunde (Wald und Moor, Anschluss an Niedersonthofen) | mittel | 70 m | 980 m | P Diepolz-Reute | klassisch und Skating, je 6,5 km | „Obere Moosrunde“ (3,4 km, gleiche Beschreibung „Idyllische und abwechslungsreiche Strecke durch Wald- und Moorlandschaften“), ggf. mit „Untere Moosrunde“ |
| Panoramaloipe Stixner Wald (Bergblick, Wald und Moor) | mittel | 50 m | 980 m | P Knottenried | nur klassisch, 7,3 km | „Hinterhaselbachloipe“ (7,3 km, Parkplatz Knottenried, Stixnerwald), Länge stimmt überein |
| Reutener Traumrunde (Rundkurs mit kleinen Steigungen) | leicht bis mittel | 40 m | 995 m | P Knottenried | klassisch und Skating, je 2,3 km | „Traumrunde“ (2,0 km, leicht, Parkplatz Knottenried) |
| Schwandwegloipe | schwer | 80 m | 960 m | P Knottenried | nur Skating, 2,5 km | „Schwandrunde“ (2,0 km, schwer) |

Die Zuordnung ist nach Name, Beschreibung und Länge geschätzt. Die Längen weichen bei vier von fünf Loipen ab; das ist ein Hinweis, die lokale Quelle (Stadt Immenstadt, Loipenflyer DSV) nachzulesen, nicht ein Wert zum Übernehmen.

## Abgleich mit unserem Bestand

- Alle fünf (und die Verbindungsloipen Diepolz/Knottenried) sind bei uns schon **vorhanden**: Quelle Loipenportal (SIS/DSV), Gebiet `immenstadt`, `nur_test`, Handfelder in `config/loipenfelder/gebiete/immenstadt.yaml` (Parkplatz Knottenried bzw. Loipenparkplatz Diepolz, Schwierigkeit mit Beleg). Haltestellen und Parkplätze aus OSM stehen in `config/osm/oberallgaeu.yaml` (Diepolz Parkpl. Moosrunde, P4 Knottenried, P3 Bergbauernmuseum).
- Offen bleibt: ein eigener Beleg für Länge, Höhendifferenz und Starthöhe. Kandidat ist der Loipenflyer der Stadt Immenstadt (PDF, im Loipenportal verlinkt) und die Seite alpsee-gruenten.de; deren Wintersportbericht ist ein Browser-Widget (OYA media), siehe [recherche-allgaeu-restgebiete-2026-11-30.md](recherche-allgaeu-restgebiete-2026-11-30.md). Der Status kommt weiter über das Loipenportal.
- Höhendifferenz und Starthöhe führt unser Datenmodell nicht; sie bleiben hier als Anhaltspunkt.
