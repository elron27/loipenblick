# Pflichtfelder Nordbayern und Ostbayern (Stand 09.12.2026)

Ziel (Stefan, 09.12.2026): Auf der Seite steht bei keiner Loipe mehr „unbekannt“. Pflichtfelder: Parkplatz, Länge, Gespurt,
Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht. Region dieses Threads: Bayerischer Wald, Fichtelgebirge,
Fränkische Schweiz und die OSM-Netze Frankenalb/Mittelfranken, Frankenwald/Obermain, Oberpfalz, Rhön, Spessart.

Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --region <slug> ...` (gemeinsames Skript aller Regions-Threads, gebaut im
Thread Tirol Nord/Ost; Exit 1 solange etwas fehlt, `--liste` nennt jede Loipe). Die Zahlen unten stammen von einer ersten Fassung
ohne Parkplatz-Gebührenprüfung und ohne die Regel, dass Gespurt/Klassisch/Skating ohne Quellstatus nicht zählen.
Seite erzeugen ohne Netz: Attrappe starten und `scripts/live_pruefung.py --erlaube-umleitung --ohne-osm` (siehe testumgebung.md).

## Ausgangslage (Zahl der Loipen ohne Angabe)

| Region | Loipen | Parkplatz | Länge | Gespurt | Klassisch | Skating | Schwierigkeit | Technik | Rundkurs | Flutlicht |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bayerischer Wald | 253 | 197 | 0 | 24 | 30 | 49 | 47 | 0 | 14 | 0 |
| Fichtelgebirge | 75 | 58 | 0 | 0 | 0 | 0 | 3 | 0 | 20 | 0 |
| Frankenalb und Mittelfranken | 6 | 6 | 0 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| Frankenwald und Obermain | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 7 | 7 | 7 |
| Fränkische Schweiz | 7 | 7 | 0 | 7 | 7 | 7 | 0 | 0 | 2 | 0 |
| Oberpfalz | 6 | 6 | 0 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| Rhön (Bayern) | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| Spessart | 2 | 2 | 0 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| **Summe** | **359** | **286** | **0** | **55** | **61** | **80** | **74** | **24** | **60** | **24** |

Beobachtungen:

- Gespurt, Klassisch, Skating sind Livewerte der Quelle. Bei den 31 Loipen der OSM-Netze und der Fränkischen Schweiz gibt es keine
  Statusquelle; dort braucht die Seite einen ehrlichen Hinweis statt „unbekannt“.
- Strecken (Länge, Rundkurs, Technik) kommen aus OSM/Waymarked Trails erst zur Laufzeit auf dem NAS; im Cloud-Lauf ohne Netz sind
  sie leer. Die Zahlen oben sind deshalb eine Obergrenze für Länge/Rundkurs.
- Die Cloud-Umgebung erreicht tourinfra, Overpass und Waymarked Trails nicht; Stammdaten holt der Workflow `stammdaten.yml`.
