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
