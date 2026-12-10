# Pflichtfelder Oberland und Allgäu (D28)

Regionen: oberallgaeu, ostallgaeu, kleinwalsertal, alpenwelt-karwendel, ammergauer-alpen, zwei-seen-land (177 Loipen).
Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe oberland-allgaeu` (Seite ohne Netz mit `scripts/seite_aus_fixtures.py`).
Handangaben: `config/loipenfelder/gebiete/<gebiet>.yaml` (bis 10.12. `oberland-allgaeu.yaml`), je Eintrag Beleg und Prüfdatum. Tölz, Garmisch und Holzkirchen haben keine Quelle (anderer Thread).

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

## Offene Lücken und Gründe
- Parkplätze von Hand brauchen Koordinaten; Overpass war am 09.12. ausgefallen (Spiegel meldeten „open64 No such file“, overpass-api.de per robots.txt/Netz nicht erreichbar). `scripts/osm_pisten.py` und der Workflow `osm-pisten.yml` sind bereit, sobald Overpass wieder antwortet.
- Sonthofen, Kleinwalsertal, Kempten, Füssen, Pfronten: die Quellen nennen Länge und Status, aber nicht Schwierigkeit oder Rundkurs; Handrecherche folgt (Loipenplan Sonthofen als PDF, kleinwalsertal.com je Loipe, allgaeu.de je Loipe).
- Länge und Technik fehlen bei Oberstdorf (Technik), Füssen, Kleinwalsertal (Länge) und Kempten (Technik): nächste Etappe.

## Recherche Parkgebühr (10.12.2026, Beleg und Datum je Eintrag)
- Oberstdorf: Parkplatz Nordic Zentrum (Winter 3 €/Std., max. 15 €, nachts max. 5 €) und Faistenoy (1,50 €/Std., max. 15 €), Beleg oberstdorf.de/parken. Lage nicht belegt, daher als Gebietstext (`parken_gebiet`), nicht mit Navigation.
- Pfronten: Skizentrum Steinach/Breitenbergbahn gebührenpflichtig, Betrag nicht genannt; übrige Lots ohne Angabe (pfronten.de Langlaufen).
- Mittenwald Riedboden: kostenpflichtig, Betrag nicht genannt.
- Nordic Zentrum zweiter Beleg (Betreiber, 10.12.): nordic-zentrum-oberstdorf.de/service/anfahrtparken.html, Winter 3 €/Std., Tagesticket 15 €, Nacht 5 €, 30 Min. frei; auch hier keine Koordinate.
- Ohne Treffer: Füssen (fuessen.de), Immenstadt-Diepolz, Sonthofen (alpsee-gruenten.de nennt 20 km gespurte Loipen, aber keine Parkplätze oder Gebühren). Hosts sind seit 10.12. freigegeben; kleinwalsertal.com liefert weiter 403.
- Nächster Schritt: alpsee-gruenten.de/tour/<name> nennt je Loipe Rundtour, Technik, Einstieg (robots erlaubt); nur 10 Touren stehen im HTML, die Zuordnung zu unseren Loipen fehlt noch.
- Die „Quelle nennt keine Angabe“-Antworten erzeugt jetzt der allgemeine Mechanismus aus main (`belege_luecken`); die gebietsweise Liste aus PR 137 entfällt.
