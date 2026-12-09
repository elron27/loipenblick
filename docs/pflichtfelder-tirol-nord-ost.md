# Pflichtfelder Tirol Nord und Ost (D28)

Ziel (Stefan, 09.12.2026): Bei keiner Loipe der Region steht „unbekannt“. Pflichtfelder: Parkplatz (Name, Koordinate, Gebühr oder kostenlos), Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht.
Region: Achensee/Karwendel, Alpbachtal/Wildschönau, Außerfern, Innsbruck, Kaiserwinkl, Kitzbüheler Alpen, Kufsteinerland, Osttirol, Seefeld, Wilder Kaiser, Zillertal (613 Loipen).

Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe tirol-nord-ost [--liste]` (Exit-Code 1, solange ein Feld fehlt).

## Wie die Felder gefüllt werden

| Feld | Quelle, in dieser Reihenfolge | Kennzeichnung auf der Seite |
| --- | --- | --- |
| Länge, Schwierigkeit, Technik, Beleuchtung | Quelle der Loipe; tirol.at-Detailseiten (`config/stammdaten/tirolat.yaml`, Runner-Lauf 09.12.); Angaben einer verdeckten Dublette | „laut …“ bei Dubletten |
| Länge, Rundkurs | sonst aus dem Streckenverlauf (GPX/OSM) berechnet | „aus dem Streckenverlauf berechnet“ |
| Rundkurs | tirol.at: Ausgangspunkt gleich Endpunkt | – |
| Klassisch, Skating, Gespurt | Quelle; sonst aus Gesamtstatus und Technik abgeleitet; geschlossen = 0 km; offen = ganze Länge als Schätzung | „abgeleitet“ bzw. „geschätzt“ |
| Parkplatz | von Hand recherchiert (`config/gebiete.yaml`), sonst OSM-Parkplatz bis 1 km am Loipenstart (`config/osm/`) | „laut OpenStreetMap“ |

Gespurt, Klassisch und Skating sind Tageswerte: Meldet die Quelle keinen Status, verlangt das Prüfskript sie nicht, die Seite zeigt „keine Angabe der Quelle“.

## Stand

Ausgangslage aus den Schnappschüssen (ohne Stammdaten): Parkplatz 613 von 613 unbekannt, Länge 332, Schwierigkeit 551, Technik 515, Rundkurs 556, Flutlicht 548.
Nach den tirol.at-Stammdaten und der Dublettenübernahme (Seite aus Schnappschüssen, 09.12.): Parkplatz 373, Parkplatz-Gebühr 467, Länge 67, Schwierigkeit 104, Technik 75, Rundkurs 234, Flutlicht 102.

## Lücken mit Begründung

Wird mit jedem Lauf fortgeschrieben. Offen: Parkplatz-Gebühren (OSM nennt sie nur teilweise), Rundkurs ohne Streckenverlauf (tirol.at sperrt die GPX per robots.txt), Loipen, deren Detailseite bei tirol.at fehlt (404).
