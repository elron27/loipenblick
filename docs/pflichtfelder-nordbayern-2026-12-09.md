# Pflichtfelder Nordbayern und Ostbayern (Stand 09.12.2026)

Ziel (Stefan, 09.12.2026): Auf der Seite steht bei keiner Loipe mehr „unbekannt“. Pflichtfelder: Parkplatz, Länge, Gespurt,
Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht. Region dieses Threads: Bayerischer Wald, Fichtelgebirge,
Fränkische Schweiz und die OSM-Netze Frankenalb/Mittelfranken, Frankenwald/Obermain, Oberpfalz, Rhön, Spessart.

Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --region <slug> ...` (gemeinsames Skript aller Regions-Threads, gebaut im
Thread Tirol Nord/Ost; Exit 1 solange etwas fehlt, `--liste` nennt jede Loipe). Die Zahlen unten stammen von einer ersten Fassung
ohne Parkplatz-Gebührenprüfung und ohne die Regel, dass Gespurt/Klassisch/Skating ohne Quellstatus nicht zählen.
Seite erzeugen ohne Netz: Attrappe starten und `scripts/live_pruefung.py --erlaube-umleitung --ohne-osm` (siehe testumgebung.md).

## Ausgangslage (Zahl der Loipen ohne Angabe)

| Region | Loipen | Parkplatz | Länge | Gespurt | Klassisch | Skating | Schwierigkeit | Technik | Rundkurs | Flutlicht |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bayerischer Wald | 253 | 197 | 0 | 24 | 30 | 49 | 47 | 0 | 14 | 0 |
| Fichtelgebirge | 75 | 58 | 0 | 0 | 0 | 0 | 3 | 0 | 20 | 0 |
| Frankenalb und Mittelfranken | 6 | 6 | 0 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| Frankenwald und Obermain | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 7 | 7 | 7 |
| Fränkische Schweiz | 7 | 7 | 0 | 7 | 7 | 7 | 0 | 0 | 2 | 0 |
| Oberpfalz | 6 | 6 | 0 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| Rhön (Bayern) | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| Spessart | 2 | 2 | 0 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| **Summe** | **359** | **286** | **0** | **55** | **61** | **80** | **74** | **24** | **60** | **24** |

Beobachtungen:

- Gespurt, Klassisch, Skating sind Livewerte der Quelle. Bei den 31 Loipen der OSM-Netze und der Fränkischen Schweiz gibt es keine
  Statusquelle; dort braucht die Seite einen ehrlichen Hinweis statt „unbekannt“.
- Strecken (Länge, Rundkurs, Technik) kommen aus OSM/Waymarked Trails erst zur Laufzeit auf dem NAS; im Cloud-Lauf ohne Netz sind
  sie leer. Die Zahlen oben sind deshalb eine Obergrenze für Länge/Rundkurs.
- Die Cloud-Umgebung erreicht tourinfra, Overpass und Waymarked Trails nicht; Stammdaten holt der Workflow `stammdaten.yml`.

## Stand nach PR 110 und den Stammdaten-Läufen (09.12.2026 abends)

Gruppe `nordbayern` im Prüfskript, 361 Loipen:

| Feld | vorher | jetzt | womit gefüllt |
| --- | ---: | ---: | --- |
| Parkplatz | 281 | 26 | OSM-Parkplätze (bis 12 je Gebiet) den Loipenstarts zugeordnet |
| Rundkurs | 24 | 0 | aus dem OSM-Verlauf der Netze berechnet (loipen/ableitung.py) |
| Technik | 24 | 10 | OSM-Tag piste:grooming (Netze), OSM-Wege zugeordnet |
| Flutlicht | 24 | 16 | OSM-Tag lit |
| Schwierigkeit | 74 | 54 | OSM-Tag piste:difficulty bzw. zugeordnete OSM-Wege |
| Parkplatz-Gebühr | 307 | 152 | OSM-Tag fee |
| Länge, Gespurt | 0 | 0 | schon vorhanden |

Offen: Parkplatz-Gebühr 152, Schwierigkeit 54, Skating 25, Flutlicht 16, Technik 10, Klassisch 6, Parkplatz 26. Das ist
Handarbeit je Gebiet (Ortsseiten, Flyer). Beleg erster Stichproben: Flyer „ferienregion-langlaufen-winter.pdf“ (Stand 2022,
nationalpark-ferienland-bayerischer-wald.de) nennt Parkplatz kostenlos bei Hohenzollernloipe (Zwiesel) und Langlaufzentrum Zwiesel,
Parkgebühr 1,50 bis 6 € in Finsterau/Mauth; Nachtloipen in Zwiesel, Frauenau, Hohenau, Klingenbrunn. Diese Angaben sind noch nicht
in `config/loipenfelder/` übernommen, weil Flyer von 2022 vor dem Eintragen gegen die aktuelle Ortsseite geprüft werden.

Lauf des Inventur-Workflows und der Stammdaten-Aufträge: Geofabrik war vom Runner aus mehrfach nicht erreichbar (404, Verbindungsfehler),
ein erneuter Lauf mit `workflow_dispatch` ging durch.

## Stand 10.12.2026 (Fortsetzung im neuen Thread)

Messung auf der Seite aus den Schnappschüssen (`scripts/seite_aus_fixtures.py`, Gruppe `nordbayern`, 361 Loipen): 57 Loipen mit
mindestens einem unbekannten Feld.

- **Klassisch/Skating (31 → 0):** Alle 31 sind Loipen mit nur einer Technik (tourinfra: Technik „klassisch“ oder „skating“). Die Quelle
  meldet für die andere Technik „unbekannt“. `loipen/ableitung.py` setzt dafür jetzt „nicht angeboten“ (Herkunft „aus der Technik der
  Loipe abgeleitet“), auch bei geschlossener Loipe und wenn die Quelle den Text „unbekannt“ liefert. Test in `tests/test_pflichtfelder.py`.
- **Parkplatz und Gebühr (26 offen):** 24 OSM-Netze (Franken, Frankenwald, Oberpfalz, Rhön, Spessart) und Büchlberg/Geiersberg
  (Passauer Land). Web-Recherche (passauer-land.de Winterseite, Suche) nennt für diese Loipen keinen Parkplatz; die Winterseite führt
  Büchlberg und Geiersberg nicht als Loipen. Nichts erfunden. Weg: Auftrag `osm` (OSM-Parkplätze am Start) steht in
  `scripts/stammdaten.txt`, zwei Läufe am 10.12. scheiterten an Geofabrik (Verbindung abgelehnt). Wiederholen, sobald Geofabrik
  erreichbar ist; bleibt danach eine Lücke, ist sie echt und braucht eine Handangabe vor Ort (Gemeinde anrufen).
- Erreichbarkeit der Cloud-Umgebung: erreichbar passauer-land.de, fichtelgebirge.bayern, bodenmais.de,
  nationalpark-ferienland-bayerischer-wald.de, fraenkische-schweiz.com; gesperrt zwiesel.de, tourinfra.com (HTTP 403 vom Proxy).

## Frankenwald (10.12.2026, nur_test)

Quelle `frankenwald-tourismus` (tourinfra, 49 Loipen in 15 Orten) angebunden, Region `frankenwald` in der Gruppe `nordbayern`.
Status, Länge, Schwierigkeit, Technik, Rundkurs und Flutlicht kommen aus dem Feed (0 Lücken). Offen bei allen 49: Parkplatz und Gebühr.
Die Detailseiten nennen nur „Hauptstartort: Ort / Straße beim Skilift“ und „Kostenfrei“ (Loipe), keinen Parkplatz mit Gebührenangabe.
Nächster Schritt: Auftrag `osm --region frankenwald` (OSM-Parkplätze am Start), sobald Geofabrik vom Runner erreichbar ist, danach Handangaben mit Beleg.
Die Stammdaten-Läufe vom 10.12. scheiterten an den Geofabrik-Aufträgen anderer Threads in `scripts/stammdaten.txt`, die Frankenwald-Detailseiten wurden trotzdem gelesen.

## Stand 11.12.2026: Gruppe nordbayern ohne unbekannte Pflichtfelder

Prüfskript, Fixture-Seite, 410 Loipen (361 + 49 Frankenwald): **0 unbekannte Felder**. Wie die letzten Lücken geschlossen wurden:

- **Frankenwald (49):** Detailseiten von `frankenwald-tourismus` einzeln gelesen (5 s Abstand, robots.txt). 16 Loipen nennen einen Parkplatz wörtlich
  (Wanderparkplatz Silberstein, Parkplatz am Sportheim/Skizentrum Döbraberg, Wanderparkplatz Geroldsreuth, Frankenhalle Naila,
  Freizeitzentrum Steinbach, Radspitzalm, Wanderparkplatz Ziegelhütte); Lage = Loipenstart (geschätzt). Die anderen 33 nennen nur einen
  Startort (Sportplatz, Schützenhaus, …): „Quelle nennt keine Angabe“ mit Detailseite und Datum. Eine Parkgebühr nennt keine Seite.
  Dateien: `config/loipenfelder/gebiete/<ort>.yaml` (15 Orte).
- **OSM-Netze (24):** Parkplätze direkt aus der OpenStreetMap-API (`api.openstreetmap.org`, Umkreis 2 km, Auswahl: nächster öffentlicher
  Parkplatz bis 1 km, ohne private, Kunden- oder Betreiberparkplätze). 16 Netze haben einen Parkplatz mit Beleg-URL (OSM-Objekt); Gebühr
  aus dem OSM-Tag `fee` (Leinburg, Roth, Habichsthal kostenlos, Altglashütte gebührenpflichtig), sonst „Quelle nennt keine Angabe“.
  8 Netze (Oberhochstatt, Reichenbach, Schwarzenbach am Wald, Letzau, Richt, Traunfeld, Oberwildflecken, Waldzell) haben bis 1 km keinen
  öffentlichen Parkplatz in OSM: „Quelle nennt keine Angabe“; echte Klärung nur vor Ort oder bei der Gemeinde.
- **Wichtig:** „Quelle nennt keine Angabe“ zählt im Prüfskript als beantwortet, ist aber kein echter Wert. Ehrliche Zahl: 32 Loipen haben
  einen belegten Parkplatz neu bekommen (16 Frankenwald, 16 OSM-Netze); bei 41 bleibt der Parkplatz eine Leerangabe, und eine Gebühr
  ist nur bei 5 Parkplätzen belegt.
- Geofabrik und Overpass sind weiter nicht erreichbar; die OSM-API (`/api/0.6/map`, kleine Ausschnitte) geht und ist für Nachträge brauchbar.
