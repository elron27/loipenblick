# Recherche OpenSkiMap / OpenSkiData als GPX- und Streckenquelle (10.12.2026)

Auftrag von Stefan: Könnten wir die GPX-Strecken von openskimap.org holen? Dies ist nur ein Bericht, es wurde nichts angebunden.

## Ergebnis in drei Sätzen

OpenSkiMap hat Loipen-Geometrien zum Download, aber sie stammen **aus OpenStreetMap, also aus derselben Quelle, die wir schon nutzen** (Waymarked Trails, Geofabrik-Auszug). Der Zugewinn an Strecken ist klein (Messung unten), eine Anbindung als eigene Quelle lohnt sich nicht. Für den GPX-Download auf der Seite brauchen wir OpenSkiMap nicht: Die Strecken, die wir schon haben, lassen sich selbst als GPX ausgeben.

## Was OpenSkiMap anbietet

- openskimap.org ist nur das Kartenfrontend. Die Daten baut die Pipeline [openskidata-processor](https://github.com/russellporter/openskidata-processor) täglich aus OpenStreetMap und Skimap.org und stellt sie auf **openskidata.org** als GeoJSON, CSV und GeoPackage bereit (Ski areas, runs, lifts).
- Download: `https://tiles.openskimap.org/geojson/runs.geojson` (Stand 10.12.: 879 MB weltweit, 232.502 Abfahrten und Loipen). Davon `uses` enthält `nordic`: 97.941; im Kasten Deutschland/Österreich/Schweiz/Südtirol (mit Randländern) 25.589, davon 17.510 mit Namen (68 %). Fast alle Punkte haben eine Höhe (Mapterhorn).
- Es gibt **kein GPX**, nur GeoJSON-Linien. GPX müssten wir selbst daraus erzeugen (trivial). Je Eintrag steht ein Wegstück oder eine Route mit Name, Schwierigkeit, Spurart, Licht, Skigebiet, Quelle (OSM-ID).

## Lizenz und Bedingungen

- Daten: ODbL 1.0 (aus OpenStreetMap), kommerziell frei nutzbar, Weitergabe veränderter Daten unter ODbL. Vorgeschriebener Vermerk an allen Stellen, an denen wir die Daten zeigen: „Data from OpenSkiData / OpenSkiMap.org, © OpenStreetMap contributors (ODbL), Skimap.org, Who's On First, © Mapterhorn“. Für OSM-Strecken zeigen wir heute schon „© OpenStreetMap-Mitwirkende“ (Hinweise, Karte).
- Nutzungsbedingungen openskidata.org: automatisches Herunterladen **höchstens einmal pro Tag**; die Vektorkacheln unter tiles.openskimap.org dürfen **nicht direkt** genutzt werden; Formate sind nicht stabil (Felder können sich ändern).
- robots.txt openskimap.org: alles erlaubt (`Disallow:` leer). openskidata.org nutzt Cloudflare-Content-Signals ohne Verbot des Abrufs.

## Abgleich mit unserem Bestand

Methode: Seite aus den Schnappschüssen in tests/fixtures erzeugt (`scripts/seite_aus_fixtures.py`), alle nicht verdeckten Loipen ohne Streckenverlauf mit unserer Zuordnung `osm.strecke_fuer` (Name Jaccard ≥ 0,5, Abstand, Länge) gegen die OpenSkiData-Loipen gelegt (je Name und Skigebiet zusammengefasst, 8.433 benannte Gruppen).

| Messwert (Fixture-Seite, 842 Loipen) | Anzahl |
| --- | ---: |
| Loipen ohne Streckenverlauf (nach Waymarked Trails/Auszug/Quelle) | 252 |
| davon Loipennetze (Sammelnamen) | 70 |
| zusätzlich per Name+Lage aus OpenSkiData zuzuordnen | **10** (4 %) |
| von den 43 Loipen ohne Strecke **mit** Startpunkt: OpenSkiData-Weg ≤ 300 m | 40 |

Die Treffer liegen vor allem bei Oberaudorf, Kiefersfelden, Schwäbische Alb und der Westschweiz. Die 40 Wege in der Nähe sind unbenannte oder fremd benannte Nachbarwege; wie bei der „OSM-Wege in der Nähe“-Regel aus PR #159 (Mehrheit 2/3, ≤ 300 m) wären sie nur mit Vorsicht zuzuordnen. Das ist keine neue Information, die OSM-Wege haben wir schon im Auszug. Die Messung nutzt die Fixture-Seite (Quellen bis 19.11.), die Live-Seite hat mehr Loipen (2.639); die Größenordnung (wenige Prozent) wird sich nicht ändern, weil beide Wege dieselben OSM-Daten lesen.

Was OpenSkiData **besser** macht als unser Weg: tägliche Fertigdatei statt Waymarked-Trails-Abfragen und Overpass; Wegstücke bereits zu Loipen/Skigebieten gruppiert; Höhen je Punkt (unsere Strecken haben nur Breite/Länge, das würde ein Höhenprofil erlauben). Was schlechter ist: 879 MB weltweit, ein Format ohne Stabilitätszusage, zusätzliche Namensnennung, nur OSM-Qualität (kein Zugewinn bei Tirol, Bayerischer Wald, Schweiz, wo die Strecken von den Quellen selbst kommen).

## Empfehlung

1. **Als Streckenquelle nicht anbinden.** Zu wenig Zugewinn, gleiche Rechtsgrundlage wie jetzt. Wenn später Höhenprofile gewünscht sind, wäre ein täglicher Auszug (Filter DACH + `nordic`) aus `runs.geojson` die einfachste Höhenquelle für OSM-Strecken; das ist dann eine eigene Aufgabe.
2. **GPX-Download je Loipe aus unseren eigenen Strecken bauen.** Beim Erzeugen der Seite zu jeder Strecke eine `.gpx` schreiben (oder im Browser aus `strecken/*.json` erzeugen, ohne zusätzliche Dateien). Rechtlich zu trennen:
   - **OSM-Strecken** (437 auf der Live-Seite): ODbL, GPX mit Vermerk „© OpenStreetMap-Mitwirkende“ in Metadaten und Dateiname erlaubt.
   - **Strecken aus Quellen** (tourinfra, tirol.at-Polylinie, steiermark.com): Die Erlaubnis betrifft bisher die Darstellung auf der Seite. tirol.at sperrt GPX per robots.txt, die Chiemgau GmbH erlaubt Daten nur nicht kommerziell. Für einen Download sollte die Quelle ausdrücklich zustimmen; bis dahin GPX nur für OSM-Strecken anbieten.
3. Entwickler-Modus (PR #156) speichert GPX-Links bisher nur; für den Download braucht es zusätzlich Stefans Entscheidung, ob GPX auch für Quellstrecken angeboten werden soll.
