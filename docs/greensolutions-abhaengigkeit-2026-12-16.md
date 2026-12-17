# Greensolutions-Abhängigkeit: was hängt an tourinfra/green-solutions (16.12.2026)

Anlass: Antwort von Rainer Lampl (Greensolutions, Murnau) vom 16.12.2026. Loipenzustände gibt es nur über eine
kostenpflichtige REST-API für Plattformbetreiber (Angebot auf Anfrage); das Auslesen der Module durch Scraping sehen sie
kritisch. Diese Auswertung liest nur und ändert keine Quelle. Zahlen: `config/sources.yaml`, Live-Seite `daten.json`
und Regionsdateien vom 16.12.2026 14:35.

## Was von Greensolutions kommt

Alle `tourinfra`-Quellen sind Greensolutions-Module (`module.tourinfra.com/<kunde>`, Anbieter green-solutions GmbH & Co. KG).
Dazu der Widget-Ort Schwangau (Wintermanager `gs_wintermanager`, nicht angebunden).

| Quelle | Loipen live | Lauf 16.12. | Erlaubnis | Anderer Weg für den Status? |
|---|---|---|---|---|
| Chiemgau (9 Gebiete) | 69, alle „veraltet“ | HTTP 410 seit 11.12. | liegt_vor, nur nicht kommerziell, Abruf über Greensolutions | nein (Ortsseiten ohne Status, OSM nur Lage) |
| Tannheimer Tal | 21 | ok | liegt_vor (TVB, Beleg 19.11.) | teilweise: tirol.at führt 3 davon |
| Olympiaregion Seefeld | 42 | ok | ausstehend (Zusage gilt nur für seefeld.com) | ja: Loipenbericht seefeld.com (liegt_vor) und tirol.at, aber ohne Streckenverlauf |
| Ramsau am Dachstein | 44 | ok | ausstehend | kaum: steiermark.com nennt 2 |
| Gastein | 15 | ok | ausstehend | nein |
| Engadin | 108 | ok | ausstehend | nein: snow.myswitzerland.com zeigt dieselben Daten, Quelle dort ausdrücklich green-solutions.info |
| Davos Klosters | 36 | ok | ausstehend | wie Engadin (Schweiz Tourismus/infosnow) |
| Goms | 40 | ok | ausstehend | wie Engadin (Quelle green-solutions.info) |
| Bayerischer Wald | 253 | ok | ausstehend | nein (nur OSM-Lage) |
| Fichtelgebirge | 67 (75 in Stammdaten) | ok | ausstehend | nein |
| Frankenwald | 49 | ok | ausstehend | nein |
| Ammergauer Alpen | 27 | ok | ausstehend | nein |
| Fränkische Schweiz | 7 | ok | ausstehend; Verband nutzt den Bericht nicht (14.12.) | nein |
| Passauer Land | 2 | ok | ausstehend | nein |

Summe: 14 Quellen, 780 von 2656 Loipen (29 %) auf der Live-Seite. 29 davon haben eine zweite Quelle (Seefeld, Leutasch,
Ramsau, Tannheimer Tal). Bei allen anderen gibt es nur den Status von Greensolutions; fällt er weg, bleibt Lage/Strecke
aus OSM und den Stammdaten, aber kein Zustand.

Nicht von Greensolutions: Allgäu-Widgets Oberstaufen, Alpsee-Grünten, Bad Hindelang, Scheidegg, Nesselwang, Oy-Mittelberg
(OYA media bzw. eberl online). Nur Schwangau ist ein green-solutions-Widget und ohnehin nicht angebunden.

## Einordnung

- Nur Chiemgau ist abgeschaltet (410). Die anderen 13 Abrufe liefen am 16.12. weiter. Wer den Abruf abstellt, ist Greensolutions;
  Lampls Antwort betrifft ausdrücklich alle Kunden („alle Daten der Kunden“), also kann das jederzeit auch die anderen treffen.
- Das Impressum von module.tourinfra.com erlaubt Kopien nur für „privaten, nicht kommerziellen Gebrauch“
  (`docs/datenschutz-und-quellen.md`). Für 12 der 14 Quellen liegt keine Erlaubnis des Verbands vor.
- Chiemgau-Zusage (08.12.): nur nicht kommerziell. Eine kostenpflichtige Plattform-API passt dazu schlecht.

## Empfehlung

1. Nichts zahlen. Chiemgau bleibt „veraltet“ bis zur Klärung (Eintrag in `bekannte-stoerungen.yaml` läuft bis 15.01.2027).
2. Kein Angebot einholen, solange kein Budget dafür da ist. Wenn doch, nur als reine Preisfrage (was kostet es, pro Verband oder
   gesamt, gilt es für nicht kommerzielle Seiten); Mailentwurf nur ins Doc „Loipenblick Mail-Ausgang“, Stefan sendet.
3. Die 12 anderen Quellen weiterlaufen lassen wie bisher, aber das Risiko benennen: Abschaltung ohne Vorwarnung möglich.
   Die Erlaubnis-Mails an die Verbände (Bayerischer Wald, Fichtelgebirge, Frankenwald, Passauer Land, Ammergau, Engadin, Davos,
   Goms, Gastein, Ramsau, Seefeld) sind der eigentliche Hebel: Bekommt Loipenblick sie von den Verbänden, sind die Daten deren
   Eigentum und Greensolutions muss für sie liefern (Lampl nennt es selbst „Daten der Kunden“).
4. Alternativ prüfen: BayernCloud Tourismus (Wintersportwidget für ganz Bayern, Mail-Entwurf liegt im Postfach) für die
   bayerischen Regionen; für die Schweiz den Weg über Schweiz Tourismus/infosnow (gleiche Quelle, aber anderer Betreiber,
   Nutzungsbedingungen prüfen). Beides ungeprüft.
