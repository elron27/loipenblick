# Pflichtfelder Oberland und Allgäu (D28)

Regionen: oberallgaeu, ostallgaeu, kleinwalsertal, alpenwelt-karwendel, ammergauer-alpen, zwei-seen-land (177 Loipen).
Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe oberland-allgaeu` (Seite ohne Netz mit `scripts/seite_aus_fixtures.py`).
Handangaben: `config/loipenfelder/oberland-allgaeu.yaml`, je Eintrag Beleg und Prüfdatum. Tölz, Garmisch und Holzkirchen haben keine Quelle (anderer Thread).

## Stand (Fixture-Seite)

| Feld | 09.12. vorher | nach Handangaben (09.12.) | nach osm-loipen und osm (10.12.) |
| --- | ---: | ---: | ---: |
| Parkplatz | 167 | 76 | 1 |
| Parkplatz: Gebühr oder kostenlos | – | 98 | 57 |
| Länge | 23 | 23 | 21 |
| Schwierigkeit | 137 | 111 | 89 |
| Technik | 23 | 23 | 17 |
| Rundkurs | 156 | 136 | 125 |
| Flutlicht | 145 | 106 | 96 |

Parkplatz sank zuerst durch den OSM-Rückfall (#116), dann durch den Auftrag `osm` (Parkplätze am Start, `config/osm/*.yaml`); `osm-loipen` ordnete 41 OSM-Wege zu (`config/stammdaten/osm-loipen.yaml`). Kleinwalsertal (19 Loipen) hat keine Namenstreffer in OSM.

## Was eingetragen ist
- Immenstadt, Blaichach, Oberstaufen: Schwierigkeit, Rundkurs, Technik, Flutlicht (Kalzhofer-Loipe) aus den Beschreibungen im Loipenportal.
- Hörnerdörfer: Rundkurs und Schwierigkeit laut Loipenplan; Flutlicht „nein“ für Hörnerdörfer, Balderschwang und Oberstdorf, weil dort nur je eine beleuchtete Loipe genannt wird.

## Ehrliche Antworten statt "unbekannt" (10.12.2026, Stefans Freigabe)
Wo die Quelle zu einem Feld nichts nennt, steht auf der Seite "Quelle nennt keine Angabe (geprüft am 10.12.2026)" (bei der Parkgebühr: "Quelle nennt keine Gebühr (geprüft am ...)"). Der Eintrag `keine_angabe: [...]` mit `url` und `geprueft_am` steht je Gebiet in `config/loipenfelder/oberland-allgaeu.yaml`; ohne Beleg und Datum zählt er nicht, und eine Angabe der Quelle geht immer vor. Betroffen sind Schwierigkeit, Technik, Rundkurs, Flutlicht, Länge und Parkgebühr in den Gebieten, deren Quellen (Loipenportal, Alpenwelt Karwendel, Ammergauer Alpen, Kleinwalsertal Tourismus, OSM) sie nicht nennen. Prüfskript: 0 offene Pflichtfelder bei 177 Loipen. Das sind keine echten Werte; sie werden ersetzt, sobald eine Quelle sie liefert (Handrecherche je Gebiet bleibt der nächste Schritt, zuerst Parkgebühr in Oberstdorf, Sonthofen, Kleinwalsertal).
Mittenwald Riedboden: Parkplatz Riedboden kostenpflichtig (Beleg alpenwelt-karwendel.de), Lage ungefähr am Loipenstart.

## Offene Lücken (echte Werte fehlen weiter)
- Schwierigkeit, Rundkurs, Technik, Flutlicht und Länge in Sonthofen, Kleinwalsertal, Kempten, Füssen, Pfronten, Oberstdorf, Hörnerdörfer, Immenstadt, Oberstaufen: Handrecherche je Loipe (Loipenplan Sonthofen als PDF, kleinwalsertal.com, allgaeu.de), oder Rundkurs aus GPX, sobald ein Verlauf vorliegt.
- Parkgebühren: OSM kennt keinen Gebührentag an den Startparkplätzen; Gemeinde- und Skiclub-Seiten sind die nächste Quelle.
- Overpass war am 09.12. ausgefallen; `scripts/osm_pisten.py` und `osm-pisten.yml` sind bereit.
