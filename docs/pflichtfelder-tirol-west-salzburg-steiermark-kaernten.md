# Pflichtfelder Tirol West, Salzburg, Steiermark, Kärnten (D28)

Ziel (Stefan, 09.12.2026): Bei keiner Loipe der Region steht „unbekannt“. Pflichtfelder: Parkplatz (Name, Koordinate, Gebühr oder kostenlos), Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht.
Region (281 Loipen): Ötztal/Pitztal/Imst, Tiroler Oberland/Paznaun/Arlberg, Fuschlsee, Gastein, Lungau, Nassfeld/Gailtal, Weissensee, Ausseerland, Gesäuse, Hochsteiermark, Lipizzanerheimat, Murtal, Oststeiermark, Murau, Schladming-Dachstein.

Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe tirol-west-salzburg-steiermark-kaernten [--liste]`.
Die Seite entsteht aus den Schnappschüssen: `LOIPEN_UMLEITUNG=<Attrappe> python scripts/live_pruefung.py --erlaube-umleitung --ohne-osm` (Postgres und `python -m tests.stack.attrappe` laufen vorher).

## Wie die Felder gefüllt werden

| Feld | Quelle (in dieser Reihenfolge) | Kennzeichnung |
| --- | --- | --- |
| Länge, Schwierigkeit, Technik, Beleuchtung | Loipenquelle; tirol.at-Detailseiten (`config/stammdaten/tirolat.yaml`); OSM-Wege mit `piste:type=nordic` (`config/stammdaten/osm-loipen.yaml`, Lauf 09.12.: 53 von 314 Loipen zugeordnet); Steiermark: Beschreibung der steiermark.com-Tourenseite (`config/stammdaten/steiermark.yaml`) | „laut OpenStreetMap“, „laut Quelle“ |
| Flutlicht Steiermark | Nennt die Beschreibung keine Beleuchtung, gilt „nein“ | Hinweis „Beschreibung nennt keine Beleuchtung“ |
| Strecke, Länge, Rundkurs | Steiermark: GPX-Download der Tourenseite (89 Strecken, robots.txt erlaubt es); sonst OSM; Rundkurs und Länge daraus berechnet (`loipen/ableitung.py`) | „aus dem Streckenverlauf berechnet“ |
| Parkplatz | von Hand (`config/gebiete.yaml`); sonst OSM-Parkplatz bis 500 m am Loipenstart; sonst die OSM-Parkplätze des Gebiets (Fußweg zu den Loipenstarts, `config/osm/`) | „im Gebiet“, „laut OpenStreetMap“ |
| Gespurt, Klassisch, Skating | Tageswerte der Quelle, Ableitung durch den Thread Tirol Nord/Ost | „abgeleitet“, „keine Angabe der Quelle“ |

Neue Runner-Aufträge: `osm-loipen` (scripts/osm_loipen.py, Workflow Stammdaten) und Schnappschuss-Runden 36/37 (steiermark.com-Detailseiten und GPX, `tests/fixtures/steiermark/`).

## Stand

Ausgangslage (Seite aus Schnappschüssen, ohne neue Stammdaten, 09.12.): Parkplatz 281 von 281 unbekannt, Länge 67, Schwierigkeit 126, Technik 214, Rundkurs 234, Flutlicht 222.
Nach diesem Stand: Parkplatz 8, Parkplatz-Gebühr 85, Länge 21, Schwierigkeit 28, Technik 52, Rundkurs 74, Flutlicht 45 (141 Loipen mit mindestens einer Lücke).

## Belegte Lücken (Stefan, 10.12.2026)

Ist ein Feld nach allen Schichten leer, schreibt der Generator `keine_angabe[feld] = {url, geprueft_am}` (`loipenfelder.belege_luecken`): Quelle der Loipe und Tag des Abrufs. Die Seite zeigt „Quelle nennt keine Angabe, geprüft am <Datum>“, das Prüfskript zählt das Feld als beantwortet. Gilt für Länge, Schwierigkeit, Technik, Rundkurs, Flutlicht und Parkplatz-Gebühr; der Parkplatz selbst (Name, Lage) wird nie so beantwortet. Ohne Quellen-URL oder Abrufdatum bleibt das Feld unbekannt. Eine spätere Handangabe oder Quellenänderung ersetzt den Hinweis von selbst.

## Lücken mit Begründung

- **Parkplatz (8):** Gitschtal, Hintersee, Hebalm (3), Krakau, Lachtal, St. Peter am Kammersberg: OSM kennt in der Nähe keinen öffentlichen Parkplatz. Handrecherche offen.
- **Parkplatz-Gebühr (85):** OSM nennt `fee` nur bei einem Teil der Parkplätze; Handrecherche je Gebiet offen.
- **Loipennetze Nassfeld/Gailtal, Weissensee (6):** ein Eintrag je Ort für ein ganzes Netz, daher keine einzelne Länge/Technik.
- **Rundkurs ohne Strecke (Tirol West, 74):** tirol.at sperrt die GPX per robots.txt, OSM kennt die Loipe nicht.

## Hinweise für andere Threads

- Der Workflow Schnappschuss ruft **alle** nicht auskommentierten Zeilen aus `scripts/schnappschuss.txt` erneut ab und überschreibt bestehende Fixtures (hier: `loipenportal`, `recherche-2026-12-02`). Erledigte Zeilen deshalb auskommentieren.
- Der Workflow Stammdaten endet nur grün, wenn mindestens ein Auftrag aktiv ist; als leerer Lauf steht `tourinfra` am Ende von `scripts/stammdaten.txt`.
- `osmium` (pyosmium) steht in `requirements-dev.txt` für den Test von `loipen/osmloipen.py`.

## Echte Recherche statt Lückenhinweis (10.12.2026)

Neue Handschicht `config/loipenfelder/gebiete/<gebiet>.yaml` (bis 10.12. `tirol-west-salzburg-steiermark-kaernten.yaml`) (Felder `parkgebuehr` und `ersetze_im_gebiet`, siehe `loipen/loipenfelder.py`). Jeder Eintrag nennt Seite und Prüftag.

| Loipe | Angabe | Beleg |
| --- | --- | --- |
| Höhenloipe Kaiserau (Admont) | Parkplatz gebührenpflichtig, kostenlos bei Kauf eines Ski-/Langlauftickets (Parkticket wird an der Kassa entwertet) | steiermark.com, Tour 1430806 |
| Haus-Loipe Jogllandloipe, Blochplatz-Loipe (St. Jakob im Walde) | Parkplatz Gasthof Orthofer kostenlos (Koordinate = Loipenstart der Quelle, geschätzt) | steiermark.com, Touren 853712 und 853718 |

Geprüft, ohne Gebührenangabe der Quelle (bleibt „Quelle nennt keine Angabe, geprüft am“): übrige St.-Jakob-Loipen (Sport-Loipe V/VII und Flutlicht-Loipe nennen keine Gebühr), Wildalpen, Murau, Grimming-Donnersbachtal, Ardning, Haus im Ennstal, Schladming (Tettermoor), Ramsau (die Seite schladming-dachstein.at nennt Gebühr nur für Rittisberg und Rittisberg-Süd, gebührenfrei für Alte Mühle Rössing; die Parkplätze der betroffenen Loipen sind dort nicht aufgeführt).
Hinweise aus der Websuche, die noch nicht belegt sind (Quelle von der Cloud nicht erreichbar oder nur Suchausschnitt): Kaunertal (Tageskarte 6 €, Automat Quellalpin; Parkgebühr unbekannt), Hintersee („Parkplatz am Schilift kostenpflichtig, Langlaufkarte gilt als Parkticket“, salzkammergut.at), Serfaus (Parkplatz Waldbahn Winter gebührenpflichtig, nicht der Loipenstart), Gastein (Böckstein: kostenlose Parkplätze laut gastein.com, Seite in der Cloud nicht lesbar). Diese Quellen brauchen einen Abruf von Stefans PC oder eine Freigabe der Hosts (www.salzkammergut.at, www.kaunertal.com).
Nicht erreichbar in der Cloud: www.kaernten.at, www.bergfex.at, Overpass, Nominatim.

## Zweite Recherche und Fund (10.12.2026, alle Domains freigegeben)

- **Fund: tourinfra-Schwierigkeit war um eine Stufe verschoben.** Der Loipenmanager liefert 2 = leicht, 3 = mittel, 4 = schwer (an Detailseiten von Gastein, Ramsau und Chiemgau geprüft; „1“ kommt in keinem Schnappschuss vor). Der Adapter las 1/2/3, dadurch zeigte die Seite leicht als mittel, mittel als schwer, und schwer fehlte ganz. Behoben in `loipen/adapters/tourinfra.py`, Regressionstest `test_d28_schwierigkeitsstufen_stimmen_mit_den_detailseiten_ueberein` mit vier Gastein-Seiten (`tests/fixtures/gastein/2026-12-10/`). Wirkt auf alle tourinfra-Regionen (Chiemgau, Bayerischer Wald, Engadin, Davos, Goms, Seefeld u. a.).
- **Belegt gefüllt:** Gastein, Böckstein: vier Loipen mit kostenlosem Parken (tourinfra-Seiten 206173, 206180, 218103, 218105). Faistenau: „Parkgebühren keine“, Kugelberg-Loipe klassisch und Skating, bis 21 Uhr beleuchtet, Tiefbrunnau-Loipe klassisch und Skating, für Anfänger (salzkammergut.at, Tourismusverband Faistenau).
- **Geprüft ohne Gebührenangabe:** Pitztal (Parkplatz-Seiten St. Leonhard ohne Preis), Kaunertal (Loipenkarte 6 € Tag, Automat am Parkplatz Quellalpin; Parkgebühr nicht genannt), Nauders, Serfaus-Fiss-Ladis (Loipenseite nennt nichts). Hintersee: Seite nennt „Parkplatz Schilift ist kostenpflichtig“, das stand schon als Gebühr an der Loipe.
- Weiter gesperrt: bergfex.at (403).
