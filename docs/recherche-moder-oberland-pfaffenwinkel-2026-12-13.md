# Moder-Plan: Isarwinkel, Oberland, Pfaffenwinkel (13.12.2026)

Stefan 13.12.: nach München/Ebersberg mit Isarwinkel und Oberland weiter. Regel wie zuvor: Moder nur Anhaltspunkt, eigene Quelle suchen, `nur_test`. Thread: [Setze Moder-Plan München und Ebersberg um](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyX7gU3V8XAVcUhJqsgzR8nC).

## Befund

| Gebiet (Moder) | Befund | Umgesetzt |
|---|---|---|
| Isarwinkel und Achensee (9), Mangfallgebirge (19), Werdenfelser Land/Außerfern (Teil) | Bereits über Lenggries, Jachenau, REO-Cloud (Landkreis Miesbach), Oberland (P45), tirol.at und Zugspitz Arena angebunden (Spalte „Bei uns“ = ja). Lücken: Fischhausen/Neuhaus, Neuhaus Hachelbach, Wörnsmühl (kein Treffer), Garmisch/Grainau (nur Intermaps-Bericht mit Stand 21.02.2026, bergfex als Drittquelle). | nichts neu |
| Pfaffenwinkel (Peiting, Wildsteig, Altenstadt, Ingenried, Böbing, Bernbeuren, Hohenfurch, Hohenpeißenberg, Steingaden, Rottenbuch, Penzberg; bei Moder unter „Ammergauer Alpen und Pfaffenwinkel“ und „Werdenfelser Land“) | pfaffen-winkel.de (Tourismusverband Pfaffenwinkel) listet je Gemeinde die Loipen mit Länge und Schwierigkeit und hat oben einen Satz „Aktuell sind keine Loipen gespurt in: Rottenbuch (Stand: 28.11.2025)“. Keine robots.txt (404). | Parser `pfaffenwinkel`, Quelle `pfaffenwinkel` (`nur_test`, `offen_beleg: pflicht`), 11 Gebiete, 22 Loipen, P56 |
| Bad Heilbrunn | bad-heilbrunn.de/a-loipe-bad-heilbrunn (Gemeinde): klassisch durchgehend, für Skating gespurt, Startpunkte Sportplatz, Ramsau, Reindlschmiede, Schönau; kein Zustand gefunden. | offen, Handloipe möglich (nächster Schritt) |
| Peiting | Zusätzlich peiting.de/…/langlauf mit „Derzeit keine Loipen gespurt (20.02.2026)“ und Nordic-Zentrum (bis 20 km, Start Schnaidbergalm); Pfaffenwinkel deckt die vier Peitinger Loipen ab. | als Querprüfung offen |
| Penzberg, Iffeldorf, Riegsee, Schlehdorf, Sindelsdorf, Garmisch, Grainau | Nur Penzberg über Pfaffenwinkel (eine Loipe an der Berghalde); sonst keine Betreiberquelle gefunden. | Penzberg angebunden, Rest offen |

## Hinweise

- Höhe der Gebiete: Ortsmitte-Koordinaten aus OpenStreetMap; `hoehe_m` aus OSM `ele` (Bernbeuren, Hohenfurch, Steingaden, Böbing, Rottenbuch) oder dem Mittel aus „Höchster/Niedrigster Punkt“ der ersten Tour (Ingenried, Penzberg, Hohenpeißenberg, Altenstadt, Wildsteig, Peiting), gerundet.
- Die Pfaffenwinkel-Seite meldet nur sehr grob (ein Satz, Stand je Satz). Ohne eigenen Stand der letzten 7 Tage bleibt der Status „unbekannt“. Technik, Startpunkt, Parken und Gebühr fehlen noch (stehen in den Detailseiten, Aufwand: je Loipe ein Abruf).
- Das OSM-Loipennetz Peiting (`osm-peiting`) steht daneben weiter als Lage ohne Status.
- Pfaffenwinkel-Seiten enthalten auch Loipen, die Moder nicht kennt (Hohenfurch, Bernbeuren, Hohenpeißenberg, Steingaden).
