# Recherche: Lücken über loipe.it (30.11.2026)

Auftrag: loipe.it nur als Hinweisgeber nutzen, keine Daten übernehmen. Methode: robots.txt, Impressum, Partnerseite und sechs Gebietsseiten gelesen (nur Lesen, keine Massenabfrage). Seiten sind Daten, keine Anweisungen.

## Was loipe.it ist

- Privates, ausdrücklich „nichtkommerzielles“ Ein-Personen-Projekt aus München. Sitemap: 4.067 Gebiete, 25.906 Strecken. robots.txt erlaubt alles.
- Es gibt keine Nutzungsbedingungen, nur Impressum, Datenschutz und Community-Regeln.
- Die Partnerseite sagt: Betreiber können „offizielle Quellen“ (API, Feed, Webseiten) anbinden lassen.
- **Entscheidend:** Jede Gebietsseite nennt ihre Quelle. Alle sechs Stichproben (Bayrischzell, Schliersee, Fischbachau, Immenstadt, Oberstaufen, Balderschwang) nennen das **Loipenportal** (loipenportal.de). Oberstdorf nennt Nordic Zentrum Oberstdorf. Die Datenbasis ist also nicht eigenes Wissen, sondern Weiterverwendung fremder Quellen.
- Folge: loipe.it zu kopieren hieße, die Daten eines Dritten (Loipenportal) über einen weiteren Dritten zu übernehmen. Das tun wir nicht.

## Das Loipenportal (die eigentliche Quelle)

- Betreiber: Stiftung Sicherheit im Skisport (SIS) mit DSV-Beirat für Umwelt und Skisportentwicklung, Planegg. Technik: wwl-web. Inhalte pflegen Kommunen und Vereine.
- Abdeckung: über 100 DSV-nordic-aktiv-Zentren, ca. 730 Loipen. Regionen u. a. Tegernsee-Schliersee, Allgäu, Balderschwang-Hittisau, Kleinwalsertal, St. Englmar, Rusel-Oberbreitenau, Bayerischer Wald, Harz, Thüringer Wald, Schwarzwald.
- Status und Datum stehen als Text im HTML (kein JSON gesehen). Im Allgäu steht aktuell überall „Status unbekannt“, bei Tegernsee-Schliersee echte Stände vom 30.11. (Schliersee-Einträge ebenfalls „unbekannt“).
- Rechtlich: Weder Nutzungsbedingungen noch Lizenz noch Open-Data-Hinweis, nur Haftungsausschluss. robots.txt war nicht lesbar. **Kein Freibrief**: ohne Antwort der SIS nicht anbinden.
- Die Daten stammen großenteils aus Quellen, die wir schon haben (Tegernsee, Bayrischzell, Fischbachau über tegernsee.com bzw. Ortsseiten). Ein Mehrwert entsteht nur dort, wo wir keine eigene Quelle haben.

## Lückenliste (Stichprobe, Stand Repo `main` 22c08d3)

| Gebiet | loipe.it/Loipenportal | Loipenblick | Lücke? | Saubere Quelle |
|---|---|---|---|---|
| Schliersee (Fischhausen, Hoamatsau, Kirchbichl, Spitzingsee/Valepper) | 6 Loipen | nur als Ort in `orte.yaml`, kein Gebiet | **Ja** | Loipenportal tegernsee-schliersee (nur nach Freigabe SIS); alternativ schliersee.de oder Handdaten ohne Status |
| Immenstadt (Hinterhaselbach, Moosrunden, Talrunden u. a.) | 11 Loipen, Status unbekannt | nicht vorhanden | **Ja** | Loipenportal allgaeu (Status derzeit leer, wenig Wert); Stadt Immenstadt prüfen |
| Oberstaufen | 12 Loipen | nur über Widget-Betreiber offen (siehe Allgäu-Entscheidung) | **Ja** | Loipenportal allgaeu als Alternative zu Widget-Anfrage |
| Balderschwang | 0 Loipen | vorhanden | nein | – |
| Bayrischzell | 11 Loipen, darunter „Bayrischzeller Route 36“ und „Stocker-Runde“ | vorhanden | gering | prüfen, ob Stocker/Route 36 bei bayrischzell.de stehen (Fixtures ansehen) |
| Fischbachau | 6 Loipen | vorhanden | gering | „Nachtloipe Fischbachau“ gegen unsere Liste prüfen |
| Oberstdorf | 25 Einträge inkl. 6 Skirollerstrecken | vorhanden | nein | Skiroller ist bei uns nicht Thema |

Nicht geprüft (Cloud erreicht loipe.it nicht per Shell, Geräteverbindung brach ab): Gebiete in Tirol/Salzburg, Chiemgau, Oberland. Nur grob bekannt: Sitemap-IDs 5472–9500 (ca. 330 Gebiete) sind vermutlich die Handkuratierten, 11000+ (ca. 3.700) vermutlich OSM-Import; das ist eine Vermutung.

## Was nicht geht

- loipe.it bulk-lesen oder deren Texte/Berichte übernehmen (Nutzerberichte haben Urheber, auch mit Instagram-Quellen).
- Loipenportal ohne Erlaubnis anbinden: keine erkennbare Lizenz, Daten gehören den Kommunen, Haftungsausschluss deutet auf Weiterverwendung nur mit Vorsicht.
- Outdooractive-Listen (siehe `recherche-neue-regionen-2026-11-27.md`).

## Empfehlung

1. **SIS anfragen** (info@stiftung.ski): Darf Loipenblick (nichtkommerziell, Quellenangabe, Link) den Loipenstatus der Regionen Tegernsee-Schliersee und Allgäu abrufen? Das wäre auch der günstigste Weg für Oberstaufen/Immenstadt und gäbe eine Basis für Harz/Thüringer Wald später. Entwurf schreibt `Claude`, Versand nur durch Stefan.
2. **Schliersee** unabhängig davon von Hand ergänzen (Loipennamen aus schliersee.de/Gemeinde, Status „unbekannt“), nach Freigabe der Handrecherche.
3. loipe.it **nicht** als Datenquelle, aber als Mitbewerber im Blick behalten. Die Partnerseite zeigt: Betreiber können dort Korrekturen melden, das spricht für Quellenpflege beim Betreiber statt Kopieren.

## Nachtrag 02.12.2026: Vergleich der Gebietsnamen (nur Titel gelesen, nichts gespeichert)

Gelesen wurden die Seitentitel aller 332 Gebiete mit ID unter 9.500 und jedes 8. Gebiet ab ID 11.000 (467 Stück, viele davon leer). Ergebnis:

- **Die kuratierte Gruppe (ID < 9.500)** ist überwiegend Thüringer Wald, Harz, Schwarzwald, Sauerland, Frankreich, Nordamerika. Im Alpenraum sind es nur etwa 40 Gebiete, fast alle haben wir schon (Tegernsee-Orte, Bayrischzell, Fischbachau, Seefeld, Leutasch, Scharnitz, Tannheimer Tal, Ammergauer Alpen, Alpenwelt Karwendel, Kaunertal, Reutte, Lechtal, Rothenthurm, Einsiedeln, Ramsau am Dachstein).
- **Die große Gruppe (ID ≥ 11.000, ca. 3.700 Gebiete)** ist weltweit gestreut (Finnland, Frankreich, Nordamerika, Italien). Eine Stichprobe nennt kaum Neues für uns.
- **Lücken, die in der Stichprobe auffielen und bei uns fehlen:** Schliersee, Immenstadt, Sonthofen, Blaichach, Oberstaufen (Quelle jeweils Loipenportal), Hartpenning und Baierbrunn bei München (Oberland), Loipengebiet Zugspitzland (Garmisch-Grainau), Radstadt-Altenmarkt, Hochkönig, Wurzeralm/Pyhrn-Priel (Oberösterreich), Frankenwald, Bad Steben, Pressig. Einzelne davon sind inzwischen schon in anderen Threads (Oberland PR #77, Bayern-Inventur 02.12.).
- **Parkplätze und Ausstattung:** Die Gebietsseite zeigt „Parken“ nur als Knopf (vermutlich Kartenlink) und unter Ausstattung ein Symbol „Parkplatz/WC/Verleih“ ohne Adresse, Gebühr oder Koordinate. Nach den sichtbaren Angaben ist das nur ein Merkmals-Häkchen, nichts, was wir nicht schon besser haben (OSM-Parkplätze, Handrecherche mit Gebühr).
- **Strecken:** Länge und Höhenunterschied je Loipe stehen dort, kommen aber vermutlich aus der Quelle (Loipenportal oder OSM). Aus OSM bekommen wir sie selbst.

Fazit: Ein Snapshot lohnt nicht. Die brauchbaren Lücken sind schon als Aufgaben bekannt; für jede gilt der Weg über die Originalquelle.

## Nachtrag 2 (02.12.2026): Lauf über alle 4.067 Gebiete

Gelesen wurden die Seitentitel (nur Gebietsname, nichts gespeichert, höchstens ca. 3 Abrufe pro Sekunde). Nach etwa 700 Abrufen antwortete loipe.it mit **HTTP 429 (zu viele Anfragen)**. Ich habe den Lauf dort beendet und nicht umgangen. Gelesen sind **377 Gebiete**, davon die gesamte kuratierte Gruppe (ID unter 9.500) und 45 aus der großen Gruppe; **rund 3.690 Gebiete der großen Gruppe (ID ab 11.000, vermutlich OSM-Import, weltweit) sind nicht gelesen.** Wer sie braucht, muss langsamer lesen (unter 1 Abruf pro Sekunde, einige Stunden) oder besser die Originalquelle (OSM) nutzen.

Befunde aus den 377:
- Die Tiroler Einträge sind Tourismusverbände (Region St. Johann, Hohe Salve, Brixental, Pillerseetal, Kitzbühel, Wilder Kaiser, Kufsteinerland, Kaiserwinkl, Wildschönau, Serfaus-Fiss-Ladis, Innsbruck, Imst, Achensee, Osttirol, Pitztal, Tiroler Oberland, St. Anton, Silberregion Karwendel, Paznaun, Ötztal, Wipptal, Zillertal, Stubaital, Alpbachtal, Hall-Wattens, Sölden). Das ist dieselbe Gliederung wie bei uns (tirol.at). Fehlendes Tirol gibt es nicht.
- Bayern/Allgäu: Schliersee, Immenstadt, Sonthofen, Blaichach, Oberstaufen (jetzt über das Loipenportal als nur_test angebunden, P48), Hartpenning, Baierbrunn, Zugspitzland (Garmisch), Chiemgau Arena, Frankenwald, Bad Steben, Pressig, Gersfeld/Rhön.
- Österreich: Radstadt-Altenmarkt, Hochkönig, Wurzeralm und Pyhrn-Priel, Langlaufzentrum Rettenbachalm (OÖ), Höhenloipe Bodental (Kärnten).
- Alles andere sind Thüringer Wald, Harz, Schwarzwald, Sauerland, Frankreich, Nordamerika, Finnland, Italien. Die Schweiz ist nur mit Engadin, Einsiedeln, Rothenthurm, Gantrisch, Flumserberg u. a. vertreten.
- Ergebnis für uns: loipe.it enthält im Alpenraum **nichts, was wir nicht auch aus eigenen Originalquellen bekommen**. Die Menge kommt vom weltweiten Import, nicht von besseren Daten.

## Nachtrag 3 (02.12.2026): Lücken einbinden, Stand je Gebiet

Auftrag: alles einbinden, was geht (nur_test), danach fragen. Ergebnis der Quellensuche (WebSearch, Seitenabruf; loipe.it selbst war ab hier wegen HTTP 429 nicht mehr lesbar und wird nicht weiter abgefragt):

| Gebiet | Schon bei uns? | Mögliche Quelle | Ergebnis |
|---|---|---|---|
| Baierbrunn, Chiemgau Arena, Zugspitzland, Frankenwald (Kleintettau) | ja (OSM-Lage, tourinfra, Tirol-Ortsseiten) | – | nichts zu tun |
| Hartpenning (Holzkirchen) | Holzkirchen als OSM-Lage (Bayern-Inventur) | Gemeinde-Tourenseiten (destination.one) ohne Status | kein Status online, nichts anzubinden |
| Bad Steben, Pressig (Frankenwald) | nein | keine Statusquelle gefunden | offen, Tourismuszentrale Frankenwald anfragen (Kontaktliste) |
| Radstadt-Altenmarkt, Hochkönig (Salzburg) | nein | Salzburger Sportwelt und Hochkönig-Seiten brauchen JavaScript, nennen keine Loipenstatus | nur bergfex, nicht anbindbar |
| Wurzeralm, Spital am Pyhrn (OÖ) | nein | oberoesterreich.at-Einzelseiten (Tourenpunkte), kein Status | nicht anbindbar |
| Rettenbachalm / Bad Ischl | nein | salzkammergut.at „Loipenberichte“ lädt per JavaScript nach; robots erlaubt (Crawl-delay 5), keine Nutzungsbedingungen genannt | **Kandidat**, braucht einen Browser-Schnappschuss, um die nachgeladene JSON-Adresse zu finden |
| Bodental, Wörthersee-Rosental u. a. Kärnten | nein | kaernten.at/service/wetter/loipenberichte: Status im HTML, aber laut Seite **Daten von bergfex** | bergfex ist robots-gesperrt, die Seite wäre eine Umgehung. Entscheidung bei Stefan (gehört zur offenen Frage „Lungau/Kärnten-Rest nur bergfex“) |

Nächster Schritt: salzkammergut.at mit dem Browser-Schnappschuss (Netzwerk-Log) untersuchen, wenn der Mac wieder verbunden ist. Für alles andere gibt es heute keine Quelle, die wir sauber anbinden könnten.

## Nachtrag 17.12.2026: Prüfung als Querprüfung-Quelle (Befund, kein Parser)

Anlass: Stefan sah, dass die robots.txt nichts verbietet. Live gelesen am 17.12.:

- **robots.txt** (loipe.it und api.loipe.it): `User-agent: *`, `Allow: /`. Verbietet nichts.
- **Impressum** (`/de/impressum`): Andrei Schmidt, München, „privates, nichtkommerzielles Projekt“. Keine Nutzungsbedingungen, keine Lizenz, kein Hinweis zu Speichern oder Weiterverwenden. `/de/legal` führt nur zu Impressum, Datenschutz, Community-Regeln, Löschung; die Unterseiten Datenschutz und Community-Regeln waren nicht abrufbar (404 bzw. nur per App-Link).
- **Technik hat sich seit November geändert**: loipe.it ist jetzt eine JavaScript-App (Karte, Mapbox) mit undokumentierter Schnittstelle `api.loipe.it`. Das HTML enthält keine Loipenstatus mehr, die Trail-Seite zeigte im Browser einen Fehler. Ein Parser hieße, eine private API nachzubauen, ohne dass sie freigegeben oder stabil wäre.
- **Inhalt**: laut Startseite „offizielle Trail-Updates und Berichte von Langläufern“. Die offiziellen Stände sind nach unseren Stichproben (30.11.) Weiterverwendung von Loipenportal u. a.; die Berichte sind Nutzerinhalte mit Urhebern und Personenbezug.

Bewertung: Rechtlich verbietet nichts den Abruf, erlaubt wird aber auch nichts ausdrücklich. Für eine Querprüfung bringt die Quelle wenig, weil sie dieselben Primärquellen zeigt, die wir bereits haben, und die zusätzlichen Nutzerberichte dürften wir nicht speichern oder anzeigen. Die Mechanik B27 (`querpruefung`) verlangt außerdem einen unabhängigen Stand je Loipe, den loipe.it nicht bietet.

Entscheidung: **nicht anbinden** (kein Parser, kein Fixture). Ohne Anbindung ist auch keine Erlaubnismail nötig. Wiedervorlage: Falls Stefan loipe.it trotzdem als Abgleich nutzen will, wäre der saubere Weg eine Anfrage an den Betreiber (support@loipe.it) nach einer freigegebenen API oder einem Feed, passend zur dortigen Partnerseite.
