# Stimmen die Loipenzustände? Prüfung vom 01.01.2027

Geprüft von Ines. Live-Seite von 9:24 Uhr (Image `3a74a01`, 3.531 Loipen mit Zustand: 2.498 geschlossen, 825 offen, 87 eingeschränkt, 121 unbekannt), verglichen mit den Betreiberseiten, abgerufen zwischen 9:38 und 9:49 Uhr. Nachprüfung mit der Seite von 12:01 Uhr (Image `a645ca9`).

## Ergebnis

Fünf Loipen standen falsch da, 23 waren grau, obwohl der Betreiber sie geschlossen meldet. Alle anderen Unterschiede kommen aus unseren Regeln oder daher, dass der Betreiber nach unserem 7-Uhr-Abruf aktualisiert hat.

| Quelle | Betreiber | Wir | Ursache | Stand |
|---|---|---|---|---|
| [Rauris](https://www.raurisertal.at/de/winter/aktiv-im-winter/langlauf) | Bucheben, Lohningwiese, Bodenhaus offen (30.12.) | 3 × geschlossen | Liste nennt Namen statt „L4“, Satz steht im eigenen Absatz | behoben, PR 382 (P84) |
| [Campra](https://www.campra.ch/) | blaue Piste offen, rot und schwarz zu | unbekannt | neuer Wortlaut je Pistenfarbe, dazu Rennsperre am 3.1. | behoben, PR 382 (P92) |
| [Seefeld C10 Mundeknie](https://www.seefeld.com/de/loipenbericht.html) | „Nur Skatingspur geöffnet“ | geschlossen | tourinfra (Stand 26.12.) und tirol.at melden geschlossen; die Quellen widersprechen sich | nicht geändert |
| [Dolomiti NordicSki, Niederdorf 27A/27B](https://www.dolomitinordicski.com/de/regionen/alta-badia/geoeffnete-loipen/2.html) | in Vorbereitung | 2 × unbekannt | Zustandswort `in_preperation` fehlte | behoben, PR 382 (P23) |
| [Oberösterreich](https://www.oberoesterreich.at/) | „Loipen in Betrieb: nein“ | 21 × unbekannt | „nein“ ohne Datum galt als keine Meldung | behoben, PR 375; siehe Nachprüfung |

Ohne falsche Anzeige, aber ebenfalls nicht gelesen und in PR 382 behoben: Alpthal („Zum Langlaufen reicht es noch nicht.“, ergab 0 Loipen). Die Leseregel für lenggries.de aus PR 382 ist samt Schnappschuss wieder entfernt: Der Betreiber hat den automatischen Abruf abgelehnt, die Loipen kommen künftig über das Tölzer Land (PR 384).

## Was geprüft wurde

- **Von Hand gelesen:** die Originalseiten von rund 150 kleinen und mittleren Quellen.
- **Aus den Rohdaten nachgezählt, unabhängig vom Parser:** tourinfra (735 Treffer, kein Widerspruch), die drei Zustandslisten von tirol.at (Trefferzahl 203 offen, 13 teilweise, 339 geschlossen gegen 202, 13 und 337 gelesene) und die Tabelle von Dolomiti NordicSki.
- **Nur mit unserem Parser verglichen:** Loipenportal, Open Data Hub, Schweiz Tourismus, Steiermark, Oberösterreich, Chiemgau. Ein Lesefehler im Parser fiele hier nur auf, wenn er ein unbekanntes Wort meldet.
- **Stand-Datum:** Live zeigte nie einen neueren Stand als die Quelle. 552 Loipen hatten bei der Quelle schon einen neueren.

**Nicht prüfbar:** St. Anton (HTTP 503), Rossberg (Verbindung abgebrochen), Münsingen (robots.txt verbietet die Datei mit dem Zustand). Nicht abgerufen: Achensee Tourismus und biosphaere-alb.com (abgelehnt). Quellen ohne Zustandsangabe (Hochschwarzwald, OpenStreetMap) entfallen.

## Zeitversatz

Rund 35 Loipen unterschieden sich, weil der Betreiber nach unserem Abruf um 7 Uhr umgestellt hat: Engadin (11), Oberhof (4), Nesselwängle (3), Postalm und Abtenau, Leukerbad Daubensee, Engelberg, Elm, Sainte-Croix, La Chaux-de-Fonds, Val-de-Travers, Hermagor, Viote, Ettaler Mühle. Bei diesen nennt die Quelle selbst einen späteren Zeitpunkt oder Tag. Ohne Zeitangabe und deshalb nur vermutet: Mühlwald-Lappach, Übungsloipe Pertisau, Hochpillberg, Lärchenhofloipe.

**Nachprüfung mit der Seite von 12:01 Uhr** (erster voller Abruf mit dem neuen Image, 3.691 Loipen mit Zustand): Engadin, Oberhof, Nesselwängle, Postalm, Viote, Ettaler Mühle, Mühlwald-Lappach, Hochpillberg und Lärchenhofloipe stimmen jetzt. Noch nicht neu abgerufen waren Schweiz Tourismus und Hermagor (Abruf nur 7 und 13 Uhr) sowie Oberösterreich (8 und 14 Uhr). Die 21 grauen Loipen dort sollten nach dem 14-Uhr-Abruf stimmen; das ist nicht nachgeprüft. Übungsloipe Pertisau bleibt geschlossen und ist ungeklärt.

## Regeln, die gewollt abweichen

- **Offen gemeldet, aber 0 cm an der Station: „fraglich“ (D19).** Oberwiesenthal (5), Ruhpolding (2), Falzthurn-Gramai, Steinberg A2 und die [Höhenloipe Almenwelt Lofer](https://www.lofer.com/de/tour/hoehenloipe-almenwelt-lofer-l4~194). Die letzte ist wahrscheinlich ein Fehlalarm: Sie liegt auf rund 1.400 m, die Station im Tal.
- **Offen, aber Stand älter als 7 Tage:** Lavarone und Passo San Pellegrino (24.12.), Wildpoldsried (11.01.2026), Grünbach-Muldenberg (17.12.).
- **Örtlicher Bericht führt die Loipe nicht oder widerspricht (P22):** Steirerloipe Vorberg, Romantikloipe Kals.

## Offen

- [Bedretto](https://scbedretto.ch/) meldet „Pista aperta“, gespurt sind aber nur Blau und Grün (5,2 km). Wir zeigen offen, „eingeschränkt“ wäre genauer.
- Nauders: Arsangsloipe und Libaneresloipe stehen doppelt auf der Seite (Ortsseite und tirol.at).
- Höhe der Loipe Almenwelt Lofer eintragen, dann greift die Ausnahme für hoch gelegene Loipen (D19 AK 7).
