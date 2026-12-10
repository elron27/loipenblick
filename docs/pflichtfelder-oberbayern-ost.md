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
| 09.12.2026 später | 68 (eigenes Skript) | Chiemgau (Inzell, Reit im Winkl, Achental), Sachrang, Kiefersfelden, Schliersee |

Messung: `python scripts/seite_aus_fixtures.py --ausgabe /tmp/site`, danach `python scripts/pflichtfelder.py --seite /tmp/site --gruppe oberbayern-ost --liste` (gemeinsames Skript, D28).
Die Fixture-Seite hat weniger Streckenverläufe und OSM-Parkplätze als die Live-Seite; Rundkurs und Parkplatz sind dort besser.

## Offene Lücken

Siehe die Liste, die das Prüfskript mit `--liste` ausgibt. Größte Blöcke: Parkplätze Chiemgau (Reit im Winkl, Ruhpolding),
Oberaudorf/Kiefersfelden, Schliersee, OSM-Netze, Schwierigkeit Inzell und Reit im Winkl.
| 09.12.2026 17 Uhr | 41 | mit D28 (Rundkurs aus Verlauf, OSM-Parkplätze) und Fischbachau; Messung mit dem gemeinsamen Skript, das zusätzlich Parkgebühr verlangt (24 Loipen ohne) |

## Stichprobe des unabhängigen Testers (09.12.2026)

Ein getrennter Agent hat 11 Einträge gegen ihre Belegseiten geprüft: von rund 38 Werten stimmen etwa 30 direkt, keiner ist falsch.
Schwächer belegt, aber im Hinweis des Eintrags so benannt: Flutlicht „nein“ (Seite nennt keine Beleuchtung), Rundkurs bei Netzen aus
Schleifen, Schwierigkeit „mittel“ als Mittelwert, Technik Valepper-Almen. Korrigiert: Laiming Schwierigkeit „leicht“ ergänzt.

## Bekannte Grenzen

- Oberaudorf: die Seite des Tourismusbüros nennt nur Name und Länge; Schwierigkeit, Parkplatz, Rundkurs, Flutlicht bleiben offen.
- Koordinaten: ein Parkplatz ohne eigene Koordinate bekommt den Loipenstart als Näherung (Kennzeichen „geschätzt“). Loipen ohne
  Startkoordinate (Oberaudorf, Schliersee Loipenportal, OSM-Netze) zeigen deshalb keinen Parkplatz.
- Hemmersuppenalm (Nr. 8, 8a, 12, 12a): Parkplatz Fellhornweg/Blindau mit Shuttle, Koordinate fehlt, deshalb nicht eingetragen.

## Ehrliche Antwort statt „unbekannt“ (Stefan, 10.12.2026)

Nennt eine Quelle ein Feld nicht, gilt „Quelle nennt dazu nichts, geprüft am <Datum>“ als Antwort (Feld `nicht_genannt` je Loipe, Beleg mit URL und Datum Pflicht, sonst zählt es nicht). Zwei Wege:

- Von Hand: `nicht_genannt: [schwierigkeit, rundkurs, ...]` in `config/loipenfelder/*.yaml` (je Loipe oder je Gebiet). Bisher: Oberaudorf.
- Automatisch: OSM-Parkplatz ohne Tag `fee` zählt als „OSM nennt keine Gebühr, geprüft am Stand des Auszugs“.

Die Seite zeigt den Hinweis nur, solange das Feld wirklich leer ist; ein später gefundener Wert ersetzt ihn. Nicht damit abgedeckt: Parkplatz bei Loipen ohne jeden Parkplatz in der Nähe, das bleibt Aufgabe der Recherche.
