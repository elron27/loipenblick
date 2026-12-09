# Pflichtfelder Oberland und Allgäu (D28)

Regionen: oberallgaeu, ostallgaeu, kleinwalsertal, alpenwelt-karwendel, ammergauer-alpen, zwei-seen-land (177 Loipen).
Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe oberland-allgaeu` (Seite ohne Netz mit `scripts/seite_aus_fixtures.py`).
Handangaben: `config/loipenfelder/oberland-allgaeu.yaml`, je Eintrag Beleg und Prüfdatum. Tölz, Garmisch und Holzkirchen haben keine Quelle (anderer Thread).

## Stand (Fixture-Seite)

| Feld | 09.12. vorher | 09.12. 17 Uhr |
| --- | ---: | ---: |
| Parkplatz | 167 | 76 |
| Parkplatz: Gebühr oder kostenlos | – | 98 |
| Länge | 23 | 23 |
| Schwierigkeit | 137 | 111 |
| Technik | 23 | 23 |
| Rundkurs | 156 | 136 |
| Flutlicht | 145 | 106 |

Parkplatz sank durch den OSM-Rückfall aus dem Prüfskript-PR (#116), nicht durch Handarbeit.

## Was eingetragen ist
- Immenstadt, Blaichach, Oberstaufen: Schwierigkeit, Rundkurs, Technik, Flutlicht (Kalzhofer-Loipe) aus den Beschreibungen im Loipenportal.
- Hörnerdörfer: Rundkurs und Schwierigkeit laut Loipenplan; Flutlicht „nein“ für Hörnerdörfer, Balderschwang und Oberstdorf, weil dort nur je eine beleuchtete Loipe genannt wird.

## Offene Lücken und Gründe
- Parkplätze von Hand brauchen Koordinaten; Overpass war am 09.12. ausgefallen (Spiegel meldeten „open64 No such file“, overpass-api.de per robots.txt/Netz nicht erreichbar). `scripts/osm_pisten.py` und der Workflow `osm-pisten.yml` sind bereit, sobald Overpass wieder antwortet.
- Sonthofen, Kleinwalsertal, Kempten, Füssen, Pfronten: die Quellen nennen Länge und Status, aber nicht Schwierigkeit oder Rundkurs; Handrecherche folgt (Loipenplan Sonthofen als PDF, kleinwalsertal.com je Loipe, allgaeu.de je Loipe).
- Länge und Technik fehlen bei Oberstdorf (Technik), Füssen, Kleinwalsertal (Länge) und Kempten (Technik): nächste Etappe.
