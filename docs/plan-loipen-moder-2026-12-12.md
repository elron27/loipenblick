# Plan: Loipen aus christoph-moder.de als künftige Gebiete (12.12.2026)

Stefan 12.12.: Die Seite [christoph-moder.de/winter/loipen.php](https://christoph-moder.de/winter/loipen.php) (Stand Januar 2022, private Seite) ist ein **Anhaltspunkt**, was es gibt, einschließlich der GPX-Tracks. Wir übernehmen daraus nichts automatisch, sondern suchen die Infos je Gebiet selbst zusammen (Betreiberseite, OSM, Streckenverlauf) und binden die Gebiete nach und nach an. So gehen wir generell bei neuen Gebieten vor. Diese Liste wird von Zeit zu Zeit ergänzt.

Hintergrund und Bewertung: [recherche-christoph-moder-2026-12-12.md](recherche-christoph-moder-2026-12-12.md). Schnappschuss: `tests/fixtures/christoph-moder/2026-12-12/loipen.html`.

## Vorgehen je Gebiet

1. Eigene Quelle suchen (Gemeinde, Tourismus, Verein, tourinfra/OSM); die Angaben der Moder-Seite sind nur der Hinweis, dass es die Loipe gab.
2. Länge, Technik, Parken, Flutlicht aus der eigenen Quelle belegen (Pflichtfelder D28), nicht aus der Moder-Seite.
3. Streckenverlauf aus OSM; ein GPX der Moder-Seite dient nur als Anhaltspunkt für die Lage (Rechte liegen bei den Spendern), wir kopieren es nicht.
4. Anbinden nach der Regel „erst einbinden, dann fragen“ (`nur_test`, Mail-Entwurf).

## Stand München und Ebersberger Land (13.12.2026)

Bearbeitet nach der Regel „Moder nur Anhaltspunkt“ ([Thread „Setze Moder-Plan München und Ebersberg um“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyX7gU3V8XAVcUhJqsgzR8nC)). Ausführlich: [recherche-moder-muenchen-ebersberg-2026-12-13.md](recherche-moder-muenchen-ebersberg-2026-12-13.md).

- **München Stadt (10):** keine belastbare Quelle. Die Stadt veröffentlicht keine Loipenliste und keinen Spurstatus (spurt nur selten, bei Schneelage, Zuständigkeit Baureferat Gartenbau); in OpenStreetMap sind die Stadtloipen nicht als `piste:type=nordic` getaggt (Abfrage 13.12.: 0 Treffer). Es gibt nur Drittseiten (in-muenchen.de, mux.de, Moder). Nicht angebunden, bis eine Stadtquelle oder OSM-Daten existieren.
- **Ebersberger Land:** Waldsportpark Ebersberg (2 Loipen mit Zustand und Stand, Parser) und TSV Oberpframmern (2 Loipen, von Hand) angebunden; Glonn, Niederpframmern, Höhenkirchen-Siegertsbrunn und Sauerlach bleiben bei OSM-Lage. Grafing, Harthausen/Grasbrunn, Brunnthal: nichts Belegbares gefunden.
- **Zellerreit** (Ramerberg, Landkreis Rosenheim, bei Moder unter „Östliche Umgebung“): von Hand aus dem Tourenportal Chiemsee-Alpenland, Zustand nur telefonisch beim WSV.

## Liste (209 Einträge; 106 davon grob ohne Treffer in unserer Konfiguration)

Stil, Länge (Fließtext, grob), Flutlicht und Parkhinweis stehen so auf der Moder-Seite. GPX = die Seite hat einen Track. Bei uns = Ortsname kommt in `gebiete.yaml`/`sources.yaml`/`orte.yaml` vor (grober Namensabgleich). Status = Stand der Bearbeitung.

### München (10)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Nymphenburg | klassisch | 4 km | – | – | ja | nein | keine Quelle |
| Westpark | klassisch | 4,5 km | – | – | ja | nein | keine Quelle |
| Isarauen | – | – | – | – | – | nein | keine Quelle |
| Ostpark | – | 5 km | – | – | ja | nein | keine Quelle |
| Pasing/Gräfelfing | – | 2 km | – | – | ja | nein | keine Quelle |
| Englischer Garten | – | – | – | – | ja | ja | keine Quelle |
| Perlacher Forst | klassisch | – | – | – | ja | nein | keine Quelle |
| Riem | klassisch Anreise: U2 bis Messestadt West oder Messestadt Ost | – | – | Parkplatz südlich vom De-Gasperi-Bogen) | – | nein | keine Quelle |
| Aschheim | – | 3.5 km | – | Parkplatz aus links Richtung Loch 1. | – | nein | keine Quelle |
| Oberschleißheim | – | – | – | – | – | nein | keine Quelle |

### Östliche Umgebung von München und Oberland (32)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Ebersberg | klassisch | – | – | – | – | ja | angebunden (nur_test, 13.12.) |
| Zellerreit | klassisch und skating | 10 km | – | – | – | nein | angebunden (nur_test, 13.12.) |
| Grafing | klassisch | – | – | – | ja | nein | keine Quelle |
| Glonn | klassisch | – | – | – | ja | ja | nur OSM-Lage |
| Oberpframmern | klassisch und skating | 6 km | – | – | ja | nein | angebunden (nur_test, 13.12.) |
| Höhenkirchen/Siegertsbrunn | – | – | – | – | ja | ja | nur OSM-Lage |
| Harthausen/Grasbrunn | – | – | – | – | ja | nein | keine Quelle |
| Brunnthal/Kirchstockach | klassisch und skating | 3 km | – | Parkplatz | – | nein | keine Quelle |
| Sauerlach/Deisenhofen | klassisch | – | – | – | ja | ja | nur OSM-Lage |
| Großeichenhausen/Geilertshausen | klassisch | – | – | – | – | nein | offen |
| Moosham/Feldkirchen/Dietramszell | klassisch und skating | – | – | – | ja | nein | offen |
| Otterfing | klassisch und skating | – | – | – | – | ja | offen |
| Holzkirchen/Roggersdorf/Erlkam/Föching | klassisch, nur die Schleife nördlich von Roggersdorf auch skating | – | – | – | ja | ja | offen |
| Holzkirchen/Thann | – | – | – | – | ja | ja | offen |
| Großhartpenning | klassisch und skating | – | – | – | ja | nein | offen |
| Großhartpenning Süd | – | – | – | – | ja | nein | offen |
| Darching/Valley | klassisch und skating | – | – | – | – | ja | offen |
| Weyarn | klassisch und skating | 5.3 km | – | – | – | ja | offen |
| Feldkirchen-Westerham | klassisch und skating | – | – | – | – | nein | offen |
| Vagen | – | – | – | – | – | nein | offen |
| Au bei Bad Aibling | – | 1.8 km | – | – | – | nein | offen |
| Bad Feilnbach | – | – | – | – | – | ja | offen |
| Langengeisling/Erding | – | – | – | – | – | ja | offen |
| Buch am Buchrain | klassisch und skating | – | – | Parkmöglichkeit: am Sportplatz und am östlichen Ortsausgang auf dem Parkplatz links am Anfang des Waldes | – | ja | offen |
| Thalham/Lappach/Sankt Wolfgang/Isen | klassisch | – | – | – | ja | ja | offen |
| Lengdorf–Aschberg | – | – | – | – | ja | nein | offen |
| Großhaager Forst/Marsmeier/Schützen | klassisch | – | – | Parkplatz vorbei | ja | nein | offen |
| Maitenbeth/Marsmeier | klassisch | – | – | – | – | nein | offen |
| Haag | klassisch | – | – | Parkplatz: bei Grandls Hofcafé in Sandgrub | – | nein | offen |
| Albaching | klassisch und skating | – | – | – | – | nein | offen |
| Altötting | klassisch | – | – | – | – | nein | offen |
| Reischach | – | – | – | – | – | nein | offen |

### Westliche Umgebung von München und Oberland (20)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Gilching | – | – | – | – | – | nein | offen |
| Weßling/Etterschlag | klassisch und skating | 5 km | – | – | ja | nein | offen |
| Schöffelding | klassisch bzw | – | – | – | ja | ja | offen |
| Augsburg Bezirkssportanlage Süd | klassisch und skating | – | ja | – | – | nein | offen |
| Augsburg Lechdamm | klassisch und skating | 10 km | – | – | – | nein | offen |
| Golfplatz Stadtbergen | klassisch und skating | – | – | – | – | ja | offen |
| Golfplatz Burgwalden | klassisch | – | – | – | – | ja | offen |
| Utting am Ammersee | – | 5 km | – | Parkplatz Sporthalle. | – | nein | offen |
| Obermühlhausen | – | – | – | – | – | ja | offen |
| Fuchstal | klassisch | – | – | – | ja | nein | offen |
| Andechs | – | – | – | – | ja | nein | offen |
| Gauting | klassisch | – | – | – | ja | nein | offen |
| Söcking/Hadorf | klassisch und skating | – | – | – | ja | nein | offen |
| Hadorf | – | – | – | – | ja | nein | offen |
| Perchting/Maising | – | – | – | – | – | nein | offen |
| Feldafing | – | – | – | – | ja | nein | offen |
| Tutzing | – | 5 km | – | – | ja | nein | offen |
| Baierbrunn/Buchenhain | klassisch Anreise: per S-Bahn bis Baierbrunn | – | – | – | ja | ja | offen |
| Icking | – | – | – | – | ja | nein | offen |
| Geretsried/Königsdorf | – | – | – | – | ja | nein | offen |

### Mangfallgebirge (19)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Miesbach | klassisch und skating | 4 km | – | – | – | ja | offen |
| Miesbach–Parsberg | – | – | – | – | – | ja | offen |
| Wall | klassisch und skating | 7.1 km | – | – | – | ja | offen |
| Hausham/Agatharied | – | – | – | – | – | ja | offen |
| Schliersee/Hausham | – | – | – | – | ja | ja | offen |
| Fischhausen/Neuhaus | klassisch und skating | 1.6 km | – | – | – | nein | offen |
| Neuhaus Hachelbach | klassisch und skating | – | – | – | – | nein | offen |
| Bayrischzell/Geitau/Neuhaus | – | – | – | – | ja | ja | offen |
| Bayrischzell/Zipflwirt | – | – | – | – | ja | ja | offen |
| Bayrischzell/Klooaschertal | – | – | – | – | ja | ja | offen |
| Hundham/Fischbachau | – | – | – | – | ja | ja | offen |
| Wörnsmühl | klassisch und skating | – | – | – | – | nein | offen |
| Spitzingsee-Valepp | – | – | – | – | ja | ja | offen |
| Hoamatsau (Spitzingsee-Nord) | klassisch und skating | – | – | – | – | ja | offen |
| Sutten-Runde (Moni-Alm) | klassisch und skaint | 4 km | – | Parkplatz am Maljer Weiher. | – | ja | offen |
| Rottach-Egern | ? Anreise: Mit dem Bus nach Rottach-Egern Post und zu Fuß weiter, oder mit dem Bus Richtung Valepp/Spitzingsee bis Kalkofen | – | – | – | – | ja | offen |
| Kreuth | – | – | – | – | ja | ja | offen |
| Gmund | – | – | – | – | – | ja | offen |
| Bad Wiessee | – | – | – | – | – | ja | offen |

### Isarwinkel und Achensee (9)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Bad Tölz/Lenggries:</a><a name="loipe_20100204a1"> | – | – | – | – | ja | ja | offen |
| Bad Tölz/Reutberg | – | – | – | – | ja | ja | offen |
| Schaftlach, Waakirchen, Sachsenkam | Die Schaftlacher Loipe ist weitgehend nur klassisch gespurt, alle anderen | – | – | – | ja | ja | offen |
| Hinterriß/Eng | klassisch | – | – | – | ja | ja | offen |
| Jachenau | – | – | – | – | ja | ja | offen |
| Pertisau | – | – | – | – | ja | ja | offen |
| Maurach | – | – | – | – | – | ja | offen |
| Achenkirch | klassisch und skating | – | – | – | – | ja | offen |
| Steinberg am Rofan | klassisch und skating | – | – | – | – | ja | offen |

### Ammergauer Alpen und Pfaffenwinkel (17)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Oberammergau/Graswangtal | – | – | – | Parkplatz Schloss Linderhof (im östlichen Teil, zwischen Ettaler Mühle und westlich von Graswang, gi | ja | ja | offen |
| Unterammergau, Saulgrub, Bad Bayersoien, Bad Kohlgrub | – | – | – | – | – | ja | offen |
| Schongau | – | – | – | – | – | ja | offen |
| Peiting | klassisch und skating | 30 km | ja | – | – | ja | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Altenstadt | klassisch und skating | – | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Ingenried/Erbenschwang | klassisch, skating nur auf einem kleinen Teil | 10 km | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Schwabsoien | klassisch und skating | 2.2 km | – | – | – | nein | offen |
| Hohenfurch | – | – | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Hohenpeißenberg | – | – | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Wildsteig | klassisch und skating | 15 km | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Steingaden | – | – | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Prem | – | – | – | – | – | ja | offen |
| Burggen | – | – | – | – | – | nein | offen |
| Bernbeuren | – | – | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Weilheim/Deutenhausen | – | 5 km | – | – | – | ja | offen |
| Rottenbuch | – | – | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Böbing | klassisch und skating | 6 km | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |

### Werdenfelser Land und Außerfern (21)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Garmisch-Partenkirchen | – | – | – | – | – | nein | offen |
| Farchant/Oberau/Eschenlohe | – | – | – | – | ja | ja | offen |
| Grainau | – | – | – | – | – | nein | offen |
| Ehrwald, Lermoos, Biberwier | – | – | – | – | ja | ja | offen |
| Lermoos, Lähn, Bichlbach, Heiterwang, Reutte | – | – | – | – | ja | ja | offen |
| Klais, Kaltenbrunn | – | – | – | – | ja | ja | offen |
| Klais–Barmsee | – | – | – | – | ja | ja | offen |
| Schloss Elmau | – | – | – | – | ja | ja | offen |
| Wallgau–Vorderriß–Fall | – | – | – | – | ja | ja | offen |
| Mittenwald, Scharnitz | – | – | – | – | – | ja | offen |
| Leutasch, Seefeld:</a><a name="loipe_20100123"> | – | – | – | – | ja | ja | offen |
| Walchensee | – | – | – | – | – | ja | offen |
| Iffeldorf | – | – | – | – | – | nein | offen |
| Penzberg | – | – | – | – | – | nein | angebunden über Pfaffenwinkel (nur_test, 13.12.) |
| Obersöchering/Hohenkasten/Eberfing | – | – | – | – | – | nein | offen |
| Riegsee | klassisch | 8.5 km | – | – | – | nein | offen |
| Schlehdorf | – | 15 km | – | – | – | nein | offen |
| Sindelsdorf | – | 5 km | – | – | – | nein | offen |
| Kochel | – | 8 km | – | – | – | ja | offen |
| Benediktbeuern/Bichl | – | 8 km | – | – | – | ja | offen |
| Bad Heilbrunn | – | 14 km | – | – | – | nein | offen |

### Inntal und Chiemgau (51)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Oberaudorf | – | – | – | – | ja | ja | offen |
| Kiefersfelden | klassisch und skating | – | – | – | – | ja | offen |
| Mühlau/Kiefersfelden | klassisch und skating | – | – | – | – | ja | offen |
| Tatzelwurm | – | – | – | – | – | ja | offen |
| Samerberg | klassisch und skating | 20 km | – | – | – | ja | offen |
| Frasdorf | klassisch | – | – | – | – | nein | offen |
| Aschau | – | – | – | – | – | ja | offen |
| Sachrang | – | – | – | – | – | ja | offen |
| Amerang | klassisch | 1 km | – | Parkplatz am Ende der öffentlich befahrbaren Straße; von dort aus gibt es mehrere Schleifen Richtung | – | nein | offen |
| Bad Endorf | klassisch | – | – | – | ja | ja | offen |
| Prien/Atzing | – | – | – | – | – | ja | offen |
| Eggstätt | klassisch und skating | – | – | – | – | nein | offen |
| Hittenkirchen | – | 6 km | – | – | – | nein | offen |
| Hintergschwendt | – | – | – | Parkplatz am Ende der asphaltierten Straße, auf der Lichtung östlich des Bachs. | – | nein | offen |
| Bernau am Chiemsee | klassisch und skating | – | – | – | – | ja | offen |
| Grassau, Rottau, Mietenkam, Marquartstein | klassisch und skating | – | – | Parkmöglichkeit beim Sportzentrum) | – | ja | offen |
| Schleching, Ettenhausen, Mettenham, Raiten | klassisch und skating | – | – | – | – | ja | offen |
| Staudach/Egerndach | – | – | – | – | – | nein | offen |
| Übersee | – | – | – | Parkplatz am Friedhof. | – | nein | offen |
| Unterwössen | klassisch und skating | – | – | – | – | ja | offen |
| Oberwössen | klassisch und skating | – | – | Parkplatz am Ortseingang von Hinterwössen (Taubenseestraße) an | – | ja | offen |
| Reit im Winkl | – | – | – | – | ja | ja | offen |
| Winklmoosalm/Heutal | klassisch und skating | 6 km | – | Parkplatz Seegatterl aus gibt es eine Aufstiegsloipe auf einer Forststraße, die über 6 km konstant a | – | ja | offen |
| Hemmersuppenalm | klassisch und skating | – | – | – | – | ja | offen |
| Schnaitsee | klassisch | – | – | – | – | nein | offen |
| Obing/Frabertsham/Ilzham | klassisch | – | – | – | – | nein | offen |
| Rabenden | klassisch | – | – | – | – | nein | offen |
| Gollenshausen, Gstadt, Breitbrunn, Langbürgener See | klassisch | – | – | – | – | nein | offen |
| Truchtlaching | klassisch und | – | – | – | – | nein | offen |
| Chieming/Hart/Knesing | – | – | – | – | – | ja | offen |
| Sondermoning | – | – | – | – | – | nein | offen |
| Grabenstätt/Marwang | klassisch und skating | 6 km | – | Parkplatz Tüttensee | – | nein | offen |
| Ruhpolding | – | – | – | – | – | ja | offen |
| Bergen | – | – | – | – | – | ja | offen |
| Rettenbach | klassisch und skating | – | – | – | – | nein | offen |
| Erlstätt | skating | 3.3 km | – | – | – | nein | offen |
| Wolkersdorf | – | – | – | – | – | nein | offen |
| Haslach/Einham | – | – | – | – | – | nein | offen |
| Hochberg (Traunstein/Siegsdorf, Tobias-Angerer-Loipe) | klassisch und skating | – | – | – | ja | ja | offen |
| St. Leonhard am Wonneberg/Waging | klassisch und skating | 12 km | – | – | – | ja | offen |
| Petting | – | – | – | – | – | nein | offen |
| Traunwalchen/Traunreut | klassisch und skating | 16 km | – | – | – | nein | offen |
| St. Georgen/Anning/Irsing | klassisch | 10 km | – | – | – | ja | offen |
| Trostberg | – | – | – | – | – | nein | offen |
| Vogling | klassisch und skating | 10 km | – | – | – | nein | offen |
| Hammer | klassisch und skating | 6.3 km | – | – | – | ja | offen |
| Siegsdorf-Rudhardt | – | – | ja | – | – | ja | offen |
| Eisenärzt/Höfling | klassisch und skating | 3.5 km | – | – | – | ja | offen |
| Inzell | klassisch und skating | – | – | – | – | ja | offen |
| Ramsau | – | – | – | – | – | ja | offen |
| Bischofswiesen | – | – | – | – | – | ja | offen |

### Tirol (13)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Niederndorf | klassisch und skating | – | – | Parkplatz am Jennbach, vor dem Ortseingang von Ebbs), und im Osten die Sebi-Loipe (Startpunkt: am ös | – | ja | offen |
| Ebbs | klassisch und skating | – | – | – | – | ja | offen |
| Kufstein-Sparchen | klassisch und skating | – | – | – | – | ja | offen |
| Kufstein-Weissach | klassisch und skating | – | – | – | – | ja | offen |
| Kufstein-Endach | klassisch und skating | – | – | – | – | ja | offen |
| Kufstein-Morsbach | klassisch und skating | – | – | – | – | ja | offen |
| Unterlangkampfen/Niederbreitenbach | klassisch und skating | – | – | – | – | nein | offen |
| Schwoich/Sonnendorf | klassisch und skating | – | – | – | – | ja | offen |
| Bad Häring | klassisch und skating | – | – | – | – | ja | offen |
| Hinterthiersee | v | – | – | – | – | nein | offen |
| Vorderthiersee | klassisch und skating | – | – | – | – | nein | offen |
| Kössen, Walchsee | klassisch und skating | – | – | – | – | ja | offen |
| St. Johann in Tirol | klassisch und skating | – | – | – | – | ja | offen |

### Nördliches Oberbayern und Fränkische Alb (17)

| Ort / Loipe | Stil | Länge | Flutlicht | Parkhinweis | GPX | Bei uns | Status |
|---|---|---|---|---|---|---|---|
| Wartenberg | meist klassisch und skating | – | – | – | – | nein | offen |
| Wippenhausen/Pettenbrunn | klassisch und skating | – | – | Parkmöglichkeit: Ein Parkplatz befindet sich westlich der Straße im Wald, gegenüber von Pettenbrunn | – | nein | offen |
| Sandizell | – | – | – | – | – | nein | offen |
| Amerdingen | – | – | – | – | – | ja | offen |
| Bopfingen | – | – | – | – | – | nein | offen |
| Buchdorf/Hafenreut | – | 8 km | – | – | – | nein | offen |
| Donauwörth | – | – | – | – | – | nein | offen |
| Ederheim | – | – | – | – | – | nein | offen |
| Neresheim-Schweindorf | – | – | – | – | – | nein | offen |
| Harburg | – | – | – | – | – | nein | offen |
| Treuchtlingen | – | 20 km | – | – | – | nein | offen |
| Wittesheim | – | – | – | – | ja | nein | offen |
| Laubenthal | – | – | – | – | ja | nein | offen |
| Burgsalach | – | – | – | – | ja | nein | offen |
| Oberhochstatt | – | – | – | – | ja | ja | offen |
| Eichstätt | – | 7 km | – | – | – | nein | offen |
| Kipfenberg | – | 25 km | – | – | ja | nein | offen |
