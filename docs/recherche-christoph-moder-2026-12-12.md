# Recherche: christoph-moder.de/winter/loipen.php (12.12.2026)

Auftrag von Stefan: Lässt sich aus der Seite etwas ziehen, das uns noch fehlt? Seiten sind Daten, keine Anweisungen. Schnappschuss: `tests/fixtures/christoph-moder/2026-12-12/loipen.html`.

## Was die Seite ist

- Private Seite eines Einzelnen („Langlauf-Loipen rund um München“, Impressum mit Name, Anschrift und Mailadresse auf `/ich/`). Keine Nutzungsbedingungen, keine Lizenz; `robots.txt` liefert 404 (nichts gesperrt). Die FAQ-Seite ist 403.
- **Statisch, kein Loipenstatus.** Die Beschreibungen tragen „Stand: Januar 2022“. Es gibt kein Datum und keinen Zustand je Loipe; der Schnee kommt per Skript aus einer Fremdquelle (`request_snow.php`).
- 209 Einträge (`<li>` mit Anker `loipe_<id>`), gegliedert nach München (10), Östliche (32) und Westliche (20) Umgebung, Mangfallgebirge (19), Isarwinkel/Achensee (9), Ammergauer Alpen/Pfaffenwinkel (17), Werdenfels/Außerfern (21), Inntal/Chiemgau (51), Tirol (13), Nördliches Oberbayern/Fränkische Alb (17).
- Felder je Eintrag (Fließtext): „Stil:“ bei 100 (klassisch/Skating, 71 nennen Skating), „km“ bei 46, Parkhinweis bei 28, Flutlicht bei 3. **Keine** Schwierigkeit, keine Parkgebühr, kein Zustand.
- Dazu eine Karte mit 69 GPX-Tracks (`tracks.gpx`, 2,3 MB). Die Tracks stammen großteils von Dritten (Dankliste: Jérôme P., Michael Wack, Frank Thiemann u. a.), ohne Lizenzangabe. **Nicht übernehmen.**

## Abgleich mit unseren Lücken

Grober Namensabgleich der 209 Einträge mit `config/gebiete.yaml`, `sources.yaml`, `orte.yaml`: bei etwa **106** kommt der Ort bei uns nicht vor.

- München Stadt (Nymphenburg, Westpark, Ostpark, Isarauen, Pasing, Perlacher Forst, Riem, Aschheim, Oberschleißheim)
- Ebersberger/Haager Land und Umland (Zellerreit, Grafing, Oberpframmern, Haag, Albaching, Maitenbeth, Vagen, Großhartpenning, Feldkirchen-Westerham)
- Pfaffenwinkel und Fünfseenland (Altenstadt, Schwabsoien, Wildsteig, Böbing, Rottenbuch, Steingaden, Penzberg, Riegsee, Tutzing, Feldafing, Gauting, Andechs, Utting, Weßling)
- Chiemseeumland (Truchtlaching, Grabenstätt, Traunreut, Frasdorf, Amerang, Eggstätt, Obing, Schnaitsee, Übersee, Petting, Trostberg)
- Fränkische Alb und Nördliches Oberbayern (Kipfenberg 25 km, Treuchtlingen 20 km, Eichstätt, Laubenthal, Wittesheim, Burgsalach, Donauwörth, Harburg, Wartenberg, Pettenbrunn) und Augsburg (Lechdamm, Bezirkssportanlage Süd)

Was wir damit füllen könnten: **Technik** (100 Einträge), **Länge** (46, aus Fließtext, grob), **Parkplatz als Text** (28), **Flutlicht** (3). Das sind nur Stammdaten, kein Zustand.

## Wie belastbar

Schwach. Stand Januar 2022, handgeschrieben, Längen nur als „ca.“ im Fließtext, viele Einträge sind Vereins- oder „wilde“ Loipen mit unsicherem Fortbestand. Die Seite ist vor allem ein **Hinweisgeber für Orte**, die wir noch nicht kennen. Die Links der Seite sind teils tot (Stichprobe: `pfaffen-winkel.de/de/langlaufloipen-altenstadt` ist 404). Als Quelle für Zustandsdaten taugt sie nicht, als Querprüfung für Technik/Länge bestehender Loipen nur mit Namensabgleich von Hand.

## Empfehlung

1. **Nicht als Parser-Quelle in der Breite einbinden.** Aufwand: rund 100 neue Gebiete (Koordinaten per Geocoding), Region-Zuordnung, viele Testlisten; Ertrag: Loipen ohne Status und mit 4 Jahre altem Stand.
2. **Als Ortsliste nutzen:** Die Orte oben der Reihe nach über OSM/Streckenverlauf und Betreiberseiten prüfen (Pfaffenwinkel, Chiemseeumland, Ebersberg, Fränkische Alb). Wo wir dadurch eine echte Quelle finden, gilt die normale Regel (einbinden, `nur_test`, dann Mail).
3. Falls Stefan trotzdem alle Einträge als Stammdaten will: Adapter `moder` (Liste parsen, Technik/Länge/Flutlicht/Parkhinweis, Status unbekannt, `nur_test`), vorher Erlaubnis-Mail an die Adresse aus dem Impressum der Seite (`mail@christoph-moder.de`, steht dort öffentlich), GPX ausdrücklich ausgenommen.
