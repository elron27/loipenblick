# Moder-Plan: München Stadt und Ebersberger Land (13.12.2026)

Auftrag (Stefan 12./13.12.): Die Liste von christoph-moder.de ist nur Anhaltspunkt. Je Gebiet eigene Quelle suchen, belegen, als `nur_test` anbinden, danach Betreiber fragen (Mail nur als Entwurf). Plan: [plan-loipen-moder-2026-12-12.md](plan-loipen-moder-2026-12-12.md). Thread: [Setze Moder-Plan München und Ebersberg um](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyX7gU3V8XAVcUhJqsgzR8nC). Modell Sonnet 5.5 (Parser nach Vorbild Kaunertal).

## Ergebnis

| Gebiet | Befund | Umgesetzt |
|---|---|---|
| München Stadt (10 Einträge) | Keine Stadtquelle: kein Loipenverzeichnis, kein Spurstatus; die Stadt (Baureferat, Gartenbau) spurt nur selten und bei ausreichender Schneelage. OSM: im Stadtgebiet und Umland (48,05–48,30 N, 11,35–11,80 O) kein Weg mit `piste:type=nordic` und keine Skirouten (Overpass-Abfrage 13.12.2026, 0 Treffer). Nur Drittseiten (in-muenchen.de, mux.de, Moder). | nichts angebunden; Status „keine Quelle“ im Plan |
| Ebersberg (Waldsportpark) | waldsportpark-ebersberg.de/index.php/sportangebot/skilanglauf/: Loipe Ludwigshöhe 4,5 km (Start Parkplatz Ebersberger Alm, Waldmuseum), Loipe Egglburg 9,5 km (Start Weiher zwischen B304 und Egglsee), je „Loipenzustand … (Stand …)“. Stand am 13.12.: „nicht gespurt (Stand: 18.01.24)“, die Saison 2026/27 ist noch nicht eingetragen. robots.txt ohne Sperre. Kostenlos laut Stadt Ebersberg (Pflege ehrenamtlich, Spende erwünscht); Parken Wochentags an der Straße, sonntags Edeka-Vorplatz (Stadt Ebersberg). | Parser `waldsportpark`, Quelle `waldsportpark-ebersberg` (`nur_test`, `offen_beleg: pflicht`), Gebiet `ebersberg`, P55 AK 1–3 |
| Oberpframmern | TSV Oberpframmern (tsv-oberpframmern.de/skilanglauf, Wix): Sportloipe Tal 3 km, Loipe Esterndorf 6 km, klassisch und Skating, Waldloipe nach Wetter (nur bis 16:30 Uhr wegen Wildtierfütterung), Parken am Vereinsheim, keine Mitgliedschaft nötig, Spenden erbeten. Kein Zustand auf der Seite (ein Loipenbericht ist nur verlinkt). | Handloipen `tsv-oberpframmern` (`nur_test`), Gebiet `osm-niederpframmern` (dasselbe Netz wie die OSM-Lage), P55 AK 4 |
| Zellerreit (Gemeinde Ramerberg, Landkreis Rosenheim) | Tourenportal Chiemsee-Alpenland: Zellerreiter Loipen des WSV, 15,28 km, „je nach Witterung und Schneelage gespurt“, Zustand nur telefonisch (08039/5126, wsv-zellerreit@t-online.de), Start/Parken Tennisheim Zellerreit. | Handloipen `chiemsee-alpenland-zellerreit` (`nur_test`), Gebiet `zellerreit`, P55 AK 4 |
| Glonn, Niederpframmern, Höhenkirchen-Siegertsbrunn, Sauerlach | bereits als OSM-Lage (ohne Status) vorhanden; Oberpframmern-Netz liegt in OSM als Relationen „Loipe Tal“, „Loipe Esterndorf“, „Sportplatzloipe“. | unverändert |
| Grafing, Harthausen/Grasbrunn, Brunnthal/Kirchstockach, Aschheim, Oberschleißheim | Nur Moder und private Seiten, keine Betreiber- oder Gemeindeangabe gefunden. | nichts angebunden |

## Offene Lücken (Pflichtfelder D28)

- Ebersberg: Parkplatz mit Koordinate und Gebühr nicht eingetragen (Parkplatz Ebersberger Alm lässt sich nicht eindeutig einer OSM-Fläche zuordnen); Technik, Schwierigkeit, Rundkurs, Flutlicht nennt die Seite nicht.
- Oberpframmern und Zellerreit: Zustand nur über den Verein (Oberpframmern: Loipenbericht nur verlinkt), Parkplatz-Koordinate fehlt.
- Overpass (overpass-api.de, kumi, private.coffee) war am 13.12. von der Cloud-Umgebung aus nicht nutzbar; die OSM-Abfragen liefen über den Spiegel maps.mail.ru nur zur Recherche.

## Erlaubnis

Mailentwurf (ein Text für drei Stellen) in `livegang/vorbereitung/erlaubnis-mails-ebersberger-land.md`: Förderverein Waldsportpark (info@waldsportpark-ebersberg.de), TSV Oberpframmern (info@tsv-oberpframmern.de), Chiemsee-Alpenland Tourismus (info@chiemsee-alpenland.de). Ein Entwurf im Postfach service@loipen-blick.de ist nicht möglich, solange die Anymail-Verbindung gestört ist (Projektplan „Offen bei Stefan“).
