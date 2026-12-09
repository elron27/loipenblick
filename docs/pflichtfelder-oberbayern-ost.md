# Pflichtfelder Oberbayern Ost

Ziel: Bei keiner Loipe der Region steht "unbekannt" bei Parkplatz, Länge, Schwierigkeit, Technik, Rundkurs und Flutlicht.
Gespurt, Klassisch und Skating sind Live-Status; sie kommen aus dem Abruf der Quelle und fehlen nur bei Loipen ohne Statusquelle
(Oberaudorf, Kiefersfelden, Berchtesgaden, Schliersee, OSM-Netze).

## Wie es gefüllt wird

1. Quelle selbst (Seite, tourinfra-Stammdaten), sie geht immer vor.
2. Berechnet (Rundkurs und Länge aus dem Streckenverlauf, `loipen/ableitung.py`), mit Kennzeichnung.
3. Von Hand: `config/loipenfelder/oberbayern-ost.yaml`, je Eintrag mit Belegseite und Prüfdatum (`loipen/loipenfelder.py`).
   Die Seite führt die Herkunft je Feld in `felder_von`.

## Stand

| Datum | Loipen mit Lücke (von 142) | Anmerkung |
| --- | ---: | --- |
| 09.12.2026 morgens | 97 | Ausgangslage, Seite aus den Schnappschüssen (Netz fehlt in der Cloud) |
| 09.12.2026 | 83 | Technik Tegernseer Tal und Bayrischzell, Berchtesgaden, Teile Fischbachau/Schliersee |

Messung: `python scripts/seite_aus_fixtures.py --ausgabe /tmp/site`, danach das gemeinsame Prüfskript `scripts/pflichtfelder.py`.
Die Fixture-Seite hat weniger Streckenverläufe und OSM-Parkplätze als die Live-Seite; Rundkurs und Parkplatz sind dort besser.

## Offene Lücken

Siehe die Liste, die das Prüfskript mit `--liste` ausgibt. Größte Blöcke: Parkplätze Chiemgau (Reit im Winkl, Ruhpolding),
Oberaudorf/Kiefersfelden, Schliersee, OSM-Netze, Schwierigkeit Inzell und Reit im Winkl.
