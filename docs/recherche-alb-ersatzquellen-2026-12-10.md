# Schwäbische Alb nach der SPHÄRE-Absage: Ersatzquellen (10.12.2026)

Anlass: Sphäre-Online (Redaktion alb#entdecken) hat am 10.12.2026 abgelehnt, `alb-sphaere` ist aus (B30). Weg waren 42 Loipen in elf Gebieten: Westerheim, St. Johann, Römerstein, Münsingen, Mehrstetten, Lenningen-Schopfloch, Laichingen, Heroldstatt, Grabenstetten, Blaubeuren-Seißen, Wiesensteig.

## Befund

| Quelle | Inhalt | robots.txt | Stand |
|---|---|---|---|
| muensingen.com (Stadt Münsingen, toubiz-Tourenportal) | je Loipe Status offen/geschlossen; Münsingen 13, Hohenstein 4, Gomadingen 3, St. Johann 2 | nur `/neos/` gesperrt | wird im Thread zu Münsingen als Quelle `muensingen` (nur_test) angebunden |
| schwaebischealb.de (Schwäbische Alb Tourismusverband, toubiz) | Sitemap nennt rund 130 Loipen-Touren und 10 Loipen-Orte (Münsingen, Mehrstetten, Laichingen/Heroldstatt, Grabenstetten, Römerstein, St. Johann, Gomadingen, Hohenstein, Albstadt, Heidenheim, Aalen, Messstetten u. a.), dazu die Seite `/winter/schnee/langlaufen` | nur `/neos/` gesperrt | **Nur Browser-Widget, nicht anbindbar ohne Entscheidung (geprüft 11.12.):** Die Tourenseiten enthalten im HTML nur `<toubiz-widget>` mit einem Token und `base-uri=https://mein.toubiz.de`; Name, Länge, Status stehen nicht im HTML (anders als bei muensingen.com, das serverseitig rendert). Ein Abruf ginge nur direkt gegen die toubiz-Schnittstelle mit dem Token aus dem Widget. Das ist dieselbe Lage wie bei den Allgäu-Widget-Orten (loipen-allgaeu): nicht ohne Stefans Entscheidung bzw. Freigabe des Betreibers. Es wurde nichts gegen `mein.toubiz.de` abgefragt. |
| OpenStreetMap (`piste:type=nordic`) | für 13 der 42 Sphäre-Loipen liegen Länge, Technik, Lage vor (`config/stammdaten/osm-loipen.yaml`, Abschnitt `alb-sphaere`, jetzt ohne Quelle) | ODbL | Overpass war am 10.12. von der Cloud nicht erreichbar (504); ein Lauf des Workflows `osm-loipen` über das BW-Geofabrik-Extrakt steht aus |
| Orts-Websites (westerheim.de, st-johann.de, roemerstein.de, lenningen.de, heroldstatt.de, grabenstetten.de, blaubeuren.de, wiesensteig.de) | erreichbar, Loipenbericht nicht geprüft; laichingen.de antwortet der Cloud mit 403 | nicht geprüft | nur als `tourist_url` verlinkt |

## Lücke

Bis eine dieser Quellen angebunden ist, haben die elf Albgebiete **keine Loipen mit Status** auf der Seite (auch nicht in der Testversion). Münsingen ist durch den Münsingen-Thread bald wieder da, die übrigen zehn Gebiete nicht.

## Vorschlag (Modell Opus 5.5, neuer Parser)

1. Entscheidung Stefan: Schwäbische Alb Tourismusverband (info@schwaebischealb.de) um Freigabe oder um eine Schnittstelle bitten, statt das Widget-Token zu nutzen. Bei Zustimmung toubiz-Adapter bauen (Fixture, Test); das deckt Albstadt, Heidenheim, Aalen und Messstetten gleich mit ab. Die Münsingen-Quelle (`muensingen`, in main) deckt Münsingen, Hohenstein, Gomadingen und St. Johann bereits ab.
2. Die elf Gebiete anhand der Loipennamen aus der alten Sphäre-Liste (siehe `config/sources.yaml`, Quelle `alb-sphaere`, nur noch Testdaten) den neuen Touren zuordnen.
3. Workflow `osm-loipen` mit BW-Extrakt laufen lassen, damit Länge und Technik aus OSM wieder greifen.
4. Wie immer erst anbinden (`nur_test`), danach Mail an Schwäbische Alb Tourismusverband (Bismarckstraße 21, 72574 Bad Urach, info@schwaebischealb.de) vorbereiten; Stefan versendet.
