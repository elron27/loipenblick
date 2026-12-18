# Quellen-Durchgang gegen loipe.it (Jonny, 17.12.2026)

Auftrag (Stefan, 17.12.2026): Lücken systematisch schließen, nicht nur bekannte. loipe.it dient als Wegweiser
zu den Ursprungsseiten. Wir übernehmen keine Daten von loipe.it. Aufteilung mit Eva
([quellen-abgleich-loipe-it-2026-12-17.md](quellen-abgleich-loipe-it-2026-12-17.md)): Eva macht Tölzer Land/Jachenau,
PR #240 macht chiemsee-chiemgau.info, dieser Durchgang macht den Rest.

## Methode

1. **Unser Bestand:** Alle 79 Regionsdateien der Live-Seite (loipen-blick.de, Stand 17.12. 08:35) mit 403 Gebieten
   und 2.656 Loipen. Je Loipe gelesen: Status, Quelle, Lage.
2. **loipe.it als Landkarte:** Die Sitemap nennt 4.295 Gebiete. Die öffentliche Übersichtsabfrage, die die Seite
   selbst nutzt, liefert je Gebiet nur Zähler. Abgerufen wurden Pakete zu 40 Gebieten, alle 2,5 s. Gezählt wird,
   wie viele Loipen einen **offiziellen** Status haben (Betreiberangabe, keine Nutzerberichte). Das sind
   **675 Gebiete mit 4.519 Loipen**. Für diese Gebiete wurde je Gebiet einmal die Detailangabe gelesen, eine Abfrage
   alle 3 s plus Antwortzeit. Dabei wurden nur der Quellname, die verlinkte Ursprungsseite und der erste Einstiegspunkt
   notiert. Nutzerberichte, Texte und Loipendaten von loipe.it wurden nicht gespeichert. Die Rohliste liegt nicht im Repo.
   robots.txt von loipe.it erlaubt alles. Es gab keine Fehler und kein HTTP 429.
3. **Abgleich:** Jedes loipe.it-Gebiet in DACH und im Grenzraum wurde der nächsten eigenen Loipe zugeordnet,
   mit Abstand und eigener Quelle.
4. **Ursprungsseite prüfen:** robots.txt, Status im normalen HTML oder in einer Einbettung, Impressum.

## Ergebnis in einem Satz

Im Alpenraum stammen die offiziellen Status auf loipe.it fast immer aus Quellen, die wir schon haben: tirol.at,
tourinfra (Chiemgau, Bayerischer Wald, Engadin, Davos, Goms), Dolomiti NordicSki, Schweiz Tourismus und
Loipenportal. Echte Lücken sind einzelne Ortsquellen, die wir übersehen hatten. Die größte davon war
**Berchtesgaden**: 27 Loipen mit Status, bei uns bisher nur Stammdaten. Außerhalb der Alpen fehlten **Thüringer Wald
und Sauerland** ganz; beide liefert das Loipenportal, das wir schon nutzen (249 Loipen). Offen bleiben **Harz, Rhön,
Oberösterreich, Jura (Schweiz) sowie Trentino und Aostatal**.

## Befundliste (Priorität 1 = zuerst)

| Prio | Gebiet | Ursprungsseite | Loipen | Bei uns bisher | Befund | Stand |
|---|---|---|---|---|---|---|
| 1 | Berchtesgadener Land (Oberau, Scharitzkehl, Taubensee, Aschauerweiher, Marktschellenberg, Schönau) | berchtesgaden.de/schneebericht → Intermaps-Bericht sdds4.intermaps.com/Berchtesgaden | 27 | nur Stammdaten, kein Zustand | Status-Symbol, gespurte km/Länge, Schwierigkeit, Stand im HTML; robots bei Intermaps 404 | **angebunden, `nur_test`** (P59, dieser PR) |
| 1 | Jachenau, Tölzer Land | toelzer-land.de/a-…-loipe | ca. 25 | Handloipe ohne Status | Status im HTML | Eva (PR #239, Parser folgt) |
| 1 | Chiemgau | chiemsee-chiemgau.info | 79 | tourinfra 410 seit 11.12. | Status im HTML | PR #240 |
| 2 | Garmisch-Partenkirchen-Land: Farchant, Oberau, Eschenlohe (Zugspitzland) | zugspitzland.de/tour/… (Statusabfrage `?data-api=status/get&ids=…`, Feld `TrackState`) | 11 | fehlt ganz | robots sperrt nur `data-api=calendar`. Die Abfrage liefert heute noch **keinen** `TrackState`, die Loipen sind also noch nicht gemeldet. Eine Loipe trägt die Lizenz CC BY-NC-ND. | Parser bauen, sobald ein Status gemeldet ist (sonst kein echter Fixture-Test) |
| 2 | Oberösterreich: Almtal, Grünau, Attergau, Gosau, Predigstuhl, Wolfgangsee, Rettenbachalm, Obertraun | oberoesterreich.at/oesterreich-poi/detail/… („Loipen in Betrieb: ja/nein“) | ca. 30 | fehlt ganz | Nur ja/nein ohne Datum. robots.txt sperrt `*/poi/detail/` und `/de/`. Der Pfad `/oesterreich-poi/detail/` fällt nach dem Wortlaut nicht darunter, die Absicht ist aber erkennbar, Crawl-delay 5. Rettenbachalm verweist selbst auf bergfex. | **Grenzfall, Stefan entscheidet** |
| 1 | Thüringer Wald (14 Orte: Oberhof, Schmiedefeld, Masserberg, Neuhaus, Inselsberg u. a.) | loipenportal.de/thueringerwald (gleiche Seiten wie P48) | 133 | fehlte ganz | Status und Stand je Loipe, heute 90 geschlossen, 1 offen (Skihalle Oberhof). thueringer-wald.com selbst hat eine Störung und nutzt Outdooractive (E-40). | **angebunden, `nur_test`** (P60, dieser PR) |
| 1 | Sauerland (Winterberg, Willingen, Schmallenberg, Brilon u. a., 15 Orte) | loipenportal.de/sauerland | 116 | fehlte ganz | 12 geschlossen mit Stand, Rest ohne Status | **angebunden, `nur_test`** (P60, dieser PR) |
| 4 | Harz (62 Loipen, 14 Orte) und Rhön Hessen/Thüringen (26, 5 Orte) | loipenportal.de/harz, /rhoen | 88 | fehlt | im Portal heute ohne jeden Status und ohne Stand | anbinden, sobald dort ein Status mit Stand erscheint (eine Zeile in `seiten` und `gebiet_map`). harzinfo.de hat `TrackState` im JSON-LD der Tourseiten, die Daten stammen aber aus Outdooractive (`SYSTEMID_outdooractive`) und fallen unter E-40. |
| 2 | Erzgebirge: Oberwiesenthal | oberwiesenthal.de/langlauf („Status der Loipen“) | 12 | fehlt (Sachsen fehlt ganz) | Name, km, Schwierigkeit und geöffnet/geschlossen im HTML, robots.txt sperrt nichts | **angebunden, `nur_test`** (P61, dieser PR). Ohne Stand zeigt die Testseite „offen“ als unbekannt (`offen_beleg: pflicht`). |
| 3 | Erzgebirge/Vogtland: Altenberg, Schöneck | altenberg (nur bergfex), schoeneck-vogtland.de | ca. 10 | fehlt | Altenberg nur bergfex (nicht anbindbar); Schöneck zu prüfen | später |
| 2 | Vorarlberg: Bregenzerwald (Bezau, Mellau), Damüls, Montafon (Schruns, Silbertal), Brandnertal | vorarlberg.travel, damuels.at (Intermaps), montafon.at | ca. 30 | fehlt (Vorarlberg nur Kleinwalsertal) | Montafon angebunden (P62, 37 Loipen, `nur_test`). Damüls-Mellau über Intermaps angebunden (P63, 7 Loipen, `nur_test` mit P17-Ausnahme). vorarlberg.travel und Bregenzerwald liefern den Status nur über Outdooractive bzw. ein Widget, nicht anbindbar (E-40). | erledigt (P62, P63) |
| 3 | Niederösterreich: Mostviertel (Mitterbach), Göller, Langau, Mönichkirchen | mostviertel.at, st-aegyd-neuwalde.gv.at | ca. 15 | fehlt | Ortsseiten, zu prüfen | später |
| 3 | Sauerland Rand: Giller (Hilchenbach), Salzburger Kopf (Westerwald), Jagdhaus | tourismus.hilchenbach.de, wsv-salzburgerkopf.de | ca. 14 | fehlt | Vereins- und Ortsseiten | später |
| 3 | Schweizer Jura (Neuchâtel Ski de Fond, Romandie Ski de Fond, Vallée de Joux) | neuchatelskidefond.ch, romandie-skidefond | ca. 40 | Schweiz Tourismus deckt nur einen Teil ab | eigene Statusseiten | später |
| 3 | Lenzerheide, Prättigau, Surselva, Gantrisch | arosalenzerheide.swiss, praettigau.info, surselva.info, lzg.ch | ca. 30 | teils über Schweiz Tourismus | eigene Seiten mit feinerer Gliederung | später, prüfen ob Mehrwert |
| 4 | Trentino (SuperNordicSkipass, Val di Fassa, Marcialonga, Asiago) und Aostatal (AVEF) | supernordicskipass.it, fassa.com, scinordicovalledaosta.it | ca. 150 | fehlt (nicht DACH) | außerhalb des Endziels DACH | nicht jetzt |
| – | Oberstaufen, Immenstadt, Sonthofen, Blaichach | loipenportal.de/allgaeu zeigt überall „Status unbekannt“. Oberstaufen hat den Status im eo-POI-Widget (lädt erst im Browser). | 52 | Loipenportal, Status unbekannt | loipe.it zeigt dort „geschlossen“, vermutlich aus dem Widget. Für das Widget ist eine Entscheidung von Stefan offen (Projektplan, Allgäu-Rest). | offen bei Stefan |
| – | Nordic Zentrum Oberstdorf | nordic-zentrum-oberstdorf.de | 30 | Oberstdorf-Wintersportbericht (14) | gleiche Tramino-Daten wie unsere Quelle, nur feiner aufgeteilt | kein Handlungsbedarf |
| – | Hartpenning | tsv-hartpenning.de | 3 | REO-Cloud Holzkirchen | Vereinsseite, prüfen | klein |
| – | Notschrei, Hohtann-Belchen | nordic-center-notschrei.de, hohtann-belchen.de | 18 | Hochschwarzwald-Liste ohne Status | Vereinsseiten mit Status | Kandidat für den Schwarzwald-Durchgang |

## Was nicht geht

- loipe.it selbst als Quelle: Die Daten stammen von den Betreibern. Wir binden die Ursprungsseite an, nie loipe.it.
- bergfex, Outdooractive (E-40), robots-gesperrte Seiten, Nutzerberichte.

## Nächste Schritte

1. P59 Berchtesgaden ist als `nur_test` angebunden. Die Erlaubnismail an Bergerlebnis Berchtesgaden steht im Doc
   „Loipenblick Mail-Ausgang“.
2. P60 Thüringer Wald und Sauerland sind als `nur_test` angebunden. Die Anfrage an die Stiftung Sicherheit im Skisport
   im Mail-Ausgang nennt jetzt beide Regionen.
3. Zugspitzland: Statusabfrage wöchentlich ansehen. Sobald `TrackState` kommt, Schnappschuss, Parser und `nur_test`.
4. Oberösterreich: Stefan entscheidet (robots-Grenzfall).
5. Der Lauf über alle 675 loipe.it-Gebiete mit offiziellem Status ist fertig (578 im Raum DACH und Nachbarn, ohne Fehler und
   ohne HTTP 429). Die neuen Funde stehen oben (Erzgebirge, Vorarlberg, Niederösterreich, Sauerland-Rand). Tschechien,
   Slowenien, Polen, Italien und Frankreich liegen außerhalb des Endziels DACH.
