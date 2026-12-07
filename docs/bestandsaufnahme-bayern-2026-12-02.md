# Bestandsaufnahme Loipen Bayern (02.12.2026)

Anlass: Stefans Ziel „alle Loipen in Bayern und Baden-Württemberg finden“. Diese Datei sagt, wie viel schon da ist,
wie viel fehlt und woran es hängt. Zahlen: `config/gebiete.yaml`, `config/sources.yaml`, OSM-Inventur
([inventur-loipen.md](inventur-loipen.md), `scripts/osm_inventur.py`) und tourinfra-Probe (Runde 32).
Baden-Württemberg hat einen eigenen Thread; die Inventur-Tabelle für BW steht trotzdem in der Inventur.

## 1. Was wir haben (Bayern)

- 56 Gebiete in 15 Regionen (vor diesem Thread 53 in 14); Quellen mit Status: Tegernseer Tal, Bayrischzell, Fischbachau,
  Sachrang, Chiemgau (tourinfra, 69), Bayerischer Wald (253), Fichtelgebirge (75), Ammergauer Alpen (27),
  Alpenwelt Karwendel (15), Kochel/Walchensee (2), Allgäu-Ortsseiten (Oberstdorf, Wertach, Pfronten, Füssen,
  Hörnerdörfer, Isny), Berchtesgaden (nur Stammdaten), Oberaudorf/Kiefersfelden (Handdaten, Status unbekannt),
  neu: Fränkische Schweiz (7 Loipen, tourinfra).
- Für keine bayerische Quelle liegt eine Erlaubnis vor (Chiemgau: Rückfrage offen, Achensee: abgelehnt). Alle neuen Quellen laufen
  deshalb nur auf der Testseite (`nur_test`); die öffentliche Seite zeigt sie nicht.

## 2. Was in OpenStreetMap liegt und was uns fehlt

Gezählt werden Loipennetze (Wege mit `piste:type=nordic`, höchstens 1,5 km Abstand), „abgedeckt“ heißt: unser Gebiet
liegt höchstens 8 km von der Netzmitte (Näherung, siehe Inventur).

| Land | Netze | km in OSM | km abgedeckt | km Lücke |
|---|---:|---:|---:|---:|
| Bayern (vor Fränkische Schweiz und OSM-Lage) | 170 | 2826 | 1674 (59 %) | 1152 |
| Bayern (nach PR #87, erneute Inventur) | 170 | 2826 | 2288 (81 %) | 538 |
| Baden-Württemberg | 105 | 2392 | 76 (3 %) | 2316 |

Größte Lücken in Bayern (km in OSM ohne Gebiet bei uns):

| Region | km | Ort | Status online? | Stand |
|---|---:|---|---|---|
| Lenggries, Tölzer Land | 146 | Lenggries 75, Moosham, Kirchseemoor, Geretsried | nein (tourinfra 404, bergfex gesperrt) | Oberland-Thread, Projektplan Backlog |
| Oberallgäu | 97 | Börlas, Eschachried, Hinterstein | teils (Widgets) | Allgäu-Thread (PR #76) |
| Lindau, Westallgäu | 90 | Hopfen, Scheidegg | nur Widgets | Allgäu-Thread |
| Rhön-Grabfeld | 66 | Roth 50, Oberwildflecken | nein gefunden | offen |
| Nürnberger Land, Forchheim | 56 + 36 | Hegendorf, Leinburg; Gräfenberg, Gößweinstein | tourinfra `fraenkische-schweiz` für Gräfenberg, Pegnitz, Pottenstein | **neu angebunden**, Rest offen |
| Miesbach | 56 | Holzkirchen 40, Spitzingsee 8 | nein | offen |
| Ostallgäu | 49 | Gennachhausen, Willofs | nein | offen |
| Rosenheim (Landkreis) | 38 | Samerberg 20, Atzing, Flintsbach | nein (Samerberg nur PDF-Flyer) | offen |
| Kronach (Frankenwald) | 35 | Kleintettau 22, Nordhalben | nein gefunden | offen |
| Main-Spessart | 34 | Habichsthal 24 | nein gefunden | offen |
| Neumarkt, Neustadt a. d. Waldnaab, Amberg-Sulzbach, Weiden | 41 + 40 + 30 + 9 | Traunfeld, Altglashütte … | nein gefunden (Oberpfälzer Wald) | offen |
| Weilheim-Schongau | 30 | Peiting 12 | nein | offen |
| übrige (München, Ebersberg, Landsberg, Donau-Ries …) | rund 150 | Höhenkirchen, Glonn, … | nein, meist Ortsloipen | offen |

## 3. Ergebnis der Quellensuche (tourinfra-Probe, 84 Kürzel)

- Neu: **Fränkische Schweiz** (7 Loipen, 39 km), Passauer Land liefert 2 Loipen mehr als der Bayerische Wald (Büchlberg,
  Geiersberg; noch offen). Cham, Grafenau, Deggendorf sind Teilmengen des Bayerischen Waldes.
- Kunden mit leerer Antwort (vor der Saison oder ohne Loipen): Traunstein, Waging, Spessart, Murnau. Im Dezember
  nochmal prüfen.
- 404 (kein Kunde): Schliersee, Spitzingsee, Samerberg, Rosenheim, Prien, Oberpfälzer Wald, Waldmünchen, Rennsteig,
  Steigerwald, Allgäu-Kürzel, Garmisch, Tölzer Land und weitere (Liste in `tests/fixtures/schnappschuss-protokoll.txt`).
- **BayernCloud Tourismus** (Bayern Tourismus Marketing GmbH, Schnappschuss-Runde 33): Das Wintersportwidget zeigt „Echtzeit-Daten
  aus rund 200 Wintersportgebieten“ inklusive Loipenstatus, wird aber über Intermaps ausgeliefert (Konfiguration auf
  mapsaas.intermaps.com, Beispiel-Widget `sdds4.intermaps.com/basic_report`); Intermaps ist bei uns als Bezahldienst
  ausgeschlossen. Die REST-API liegt auf `data.bayerncloud.digital` (Token nötig); deren robots.txt verbietet den Abruf der
  Spezifikation, und die öffentlichen Beispiele kennen keine Loipen als Datentyp. Fazit: **heute nicht parsbar**. Die Mail
  an bayerncloud@bayern.info (Entwurf `erlaubnis-mails-p46.md`) fragt gezielt nach API-Zugang, Lizenz und Loipendaten.
- **Rhön, Frankenwald, Oberpfälzer Wald, Samerberg, frankenjura.com (Runden 34/35)**: Rhön (rhoen.info) zeigt den Wintersportbericht
  als Widget (ThüCAT und Intermaps, Intermaps ausgeschlossen), die Seite enthält keinen Loipenstatus im HTML. Frankenwald
  („rund 500 km gespurte Loipen“) und Oberpfälzer Wald (Silberhütte, Nordic-Sport-Centrum u. a.) beschreiben ihre Loipen nur als Text
  ohne Liste und Status. Samerberg verweist auf einen PDF-Flyer („Loipen- und Winterkarte“) und Outdooractive-Karten. frankenjura.com
  lieferte leere Seiten (nur per Browser lesbar). Fazit: **keine parsbare Statusquelle**; diese Gebiete bleiben bei OSM-Lage, und
  eine Anfrage an die Tourismusstellen (Rhön: ThüCAT/Intermaps-Betreiber, Frankenwald, Oberpfälzer Wald) wäre der nächste Weg.

## 4. Fazit

Nach der OSM-Lage (PR #87) liegen 81 % der Loipen-Kilometer in Bayern nahe eines unserer Gebiete (vorher 59 %). Das heißt Lage, nicht Status.

Status online gibt es für den Rest Bayerns fast nirgends. „Alle Loipen“ geht deshalb nur als Lage ohne Status
(aus OpenStreetMap), oder über Anfragen bei BayernCloud und einzelnen Tourismusstellen.
