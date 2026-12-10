# Schwäbische Alb nach der SPHÄRE-Absage: Ersatzquellen (10.12.2026)

Anlass: Sphäre-Online (Redaktion alb#entdecken) hat am 10.12.2026 abgelehnt, `alb-sphaere` ist aus (B30). Weg waren 42 Loipen in elf Gebieten: Westerheim, St. Johann, Römerstein, Münsingen, Mehrstetten, Lenningen-Schopfloch, Laichingen, Heroldstatt, Grabenstetten, Blaubeuren-Seißen, Wiesensteig.

## Befund

| Quelle | Inhalt | robots.txt | Stand |
|---|---|---|---|
| muensingen.com (Stadt Münsingen, toubiz-Tourenportal) | je Loipe Status offen/geschlossen; Münsingen 13, Hohenstein 4, Gomadingen 3, St. Johann 2 | nur `/neos/` gesperrt | wird im Thread zu Münsingen als Quelle `muensingen` (nur_test) angebunden |
| schwaebischealb.de (Schwäbische Alb Tourismusverband, toubiz) | Sitemap nennt rund 130 Loipen-Touren und 10 Loipen-Orte (Münsingen, Mehrstetten, Laichingen/Heroldstatt, Grabenstetten, Römerstein, St. Johann, Gomadingen, Hohenstein, Albstadt, Heidenheim, Aalen, Messstetten u. a.), dazu die Seite `/winter/schnee/langlaufen` | nur `/neos/` gesperrt | nicht angebunden; Server-HTML enthält nur das toubiz-Widget (`widget.toubiz.de`, `mein.toubiz.de`), Daten kommen per Schnittstelle nach. Vermutlich dasselbe System wie muensingen.com. |
| OpenStreetMap (`piste:type=nordic`) | für 13 der 42 Sphäre-Loipen liegen Länge, Technik, Lage vor (`config/stammdaten/osm-loipen.yaml`, Abschnitt `alb-sphaere`, jetzt ohne Quelle) | ODbL | Overpass war am 10.12. von der Cloud nicht erreichbar (504); ein Lauf des Workflows `osm-loipen` über das BW-Geofabrik-Extrakt steht aus |
| Orts-Websites (westerheim.de, st-johann.de, roemerstein.de, lenningen.de, heroldstatt.de, grabenstetten.de, blaubeuren.de, wiesensteig.de) | erreichbar, Loipenbericht nicht geprüft; laichingen.de antwortet der Cloud mit 403 | nicht geprüft | nur als `tourist_url` verlinkt |

## Lücke

Bis eine dieser Quellen angebunden ist, haben die elf Albgebiete **keine Loipen mit Status** auf der Seite (auch nicht in der Testversion). Münsingen ist durch den Münsingen-Thread bald wieder da, die übrigen zehn Gebiete nicht.

## Vorschlag (Modell Opus 5.5, neuer Parser)

1. Nach dem Merge der Münsingen-Quelle prüfen, ob derselbe toubiz-Adapter auch die Touren auf schwaebischealb.de liest (Schnittstelle des Widgets, Fixture-Schnappschuss, Test). Das deckt Albstadt, Heidenheim, Aalen und Messstetten gleich mit ab (neue Gebiete, nur_test).
2. Die elf Gebiete anhand der Loipennamen aus der alten Sphäre-Liste (siehe `config/sources.yaml`, Quelle `alb-sphaere`, nur noch Testdaten) den neuen Touren zuordnen.
3. Workflow `osm-loipen` mit BW-Extrakt laufen lassen, damit Länge und Technik aus OSM wieder greifen.
4. Wie immer erst anbinden (`nur_test`), danach Mail an Schwäbische Alb Tourismusverband (Bismarckstraße 21, 72574 Bad Urach, info@schwaebischealb.de) vorbereiten; Stefan versendet.
