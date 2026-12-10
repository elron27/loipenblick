# Plan: Datenlücken effizient schließen (10.12.2026)

Vollständiger Plan mit Tabellen: [Plan-Doc](https://claude.ai/artifact/RvDLDRmAgnPxzLvyAVWCWc). Status: **freigegeben von Stefan am 10.12.2026 (ganzer Plan)**, Umsetzung siehe Projektplan.

## Messung (echte Live-Seite vom 09.12.2026 abends, 2.350 Loipen)

| Feld | Echter Wert | Offen bzw. nur Leerangabe | Anteil echt |
| --- | --- | --- | --- |
| Rundkurs | 1.353 | 965 | 58 % |
| Parkgebühr | 1.445 | 905 | 61 % |
| Schwierigkeit | 1.550 | 768 | 67 % |
| Flutlicht | 1.827 | 523 | 78 % |
| Parkplatz | 2.090 | 260 | 89 % |
| Länge | 2.108 | 242 | 90 % |
| Technik | 2.162 | 188 | 92 % |
| Gespurt, Klassisch, Skating | 2.050–2.084 | 9–40 | 98–100 % |

Seit 10.12. setzt `loipenfelder.belege_luecken` jedes leere Feld außer Parkplatz automatisch auf „Quelle nennt keine Angabe“; das Prüfskript zählt das als gefüllt. Es braucht deshalb eine zweite Kennzahl „Anteil echter Werte“.

## Befunde

- Streckenverlauf entscheidet: 811 von 816 Loipen mit Verlauf haben Rundkurs; 734 der 800 Schwierigkeits-Lücken liegen bei Loipen ohne Verlauf.
- Schweiz Tourismus liefert 305 Ortszeilen je Technik (Netze), dort sind Schwierigkeit und Rundkurs strukturell leer.
- Open Data Hub Südtirol hat keine Länge und Schwierigkeit (API am 10.12. geprüft).
- tirol.at-Detailseiten enthalten den Verlauf als Polylinie (`tests/fixtures/tirol/2026-11-13/snowfactory-loipe-seefeld.html`), der Adapter nutzt sie nicht.
- OSM `piste:type=nordic`: 80 % mit Spurart, 52 % mit Schwierigkeit, 14 % mit Beleuchtung, nur 28 % mit Namen; `loipen/osmloipen.py` nimmt nur benannte Wege.
- Parkgebühr (213 Gebiete) und Flutlicht (135 Gebiete) sind Gebietsfragen.
- Lücken verteilen sich auf 297 Gebiete; die 100 größten tragen 78 %.

## Stufen (Kurzform)

0. Region-Threads bleiben pausiert, offene D28-PRs abschließen (#148 zuerst: tourinfra-Schwierigkeit verschoben).
1. `scripts/datenqualitaet.py`: echte Werte je Feld/Region/Quelle, Gebiets-Arbeitsliste; Handschicht als eine Datei je Gebiet. Sonnet 5.5, medium.
2. Skript-Hebel: Netz-Zeilen kennzeichnen, tirol.at-Polylinie, OSM räumlich (auch unbenannte Wege, gekennzeichnet), Textmuster über Schnappschüsse. Opus 5.5, high. Stopp, wenn ein Hebel unter 15 % der Lücken bringt.
3. Gebietsregeln (Parkregel, Nachtloipen-Liste) nach Arbeitsliste, Sonnet 5.5 low, ein Lauf am Tag.
4. Stefan: Mitmach-Seite für 20–30 Heimatgebiete.
5. Nach Livegang: Nutzer-Meldungen, wöchentliche Nachprüfung.

Schwellwerte für die Testphase (Anteil echter Werte): Parkplatz 95 %, Länge und Technik 90 %, Schwierigkeit, Flutlicht und Parkgebühr 75 %, Rundkurs 70 % bei Einzelloipen.

## Ergebnis Stufe 1 und 2 (10.12.2026, Thread „Baue Werkzeuge für Datenqualität“)

Stufe 1 (PR #152): `scripts/datenqualitaet.py` misst echte Werte je Feld, Region und Quelle; täglicher Bericht auf dem Branch [`datenqualitaet`](https://github.com/elron27/loipenblick/tree/datenqualitaet). Handangaben je Gebiet in `config/loipenfelder/gebiete/<gebiet>.yaml`.

Stufe 2, Vorher-nachher auf der Fixture-Seite (2.624 Loipen, fehlende echte Werte):

| Hebel | Vorher | Nachher | Wirkung |
| --- | ---: | ---: | --- |
| Netz-Kennzeichen nur für „Loipennetz …“ (jetzt jede Quelle, z. B. Nassfeld) | – | – | rund 25 Felder; die übrigen 273 Schweizer Zeilen sind Einzelloipen je Technik, keine Netze (Stefans Wahl: nur echte Netze) |
| tirol.at-Polylinie als Verlauf (566 Verläufe, `config/stammdaten/tirolat-verlauf.json`) | 3.469 | 3.367 | Rundkurs −95, Länge −7 |
| OSM: alle Regionen, auch unbenannte Wege in der Nähe des Starts (162 Loipen, Hinweis „laut OpenStreetMap, Wege in der Nähe“) | 3.367 | 3.261 | Schwierigkeit −58, Technik −22, Flutlicht −22; unter 15 % der Ziel-Lücken, nicht weiter getunt |
| Textmuster über die Host-Schnappschüsse (155 Seiten, 19 Hosts) | – | – | unter 1 % der Lücken (29 Namenstreffer), nicht umgesetzt; Kaunertal hat eine strukturierte Loipenliste (Kandidat für einen eigenen Parser) |

Summe Stufe 2: 3.469 → 3.261 (−6 %). Der Rest sind vor allem Parkgebühr, Rundkurs und Flutlicht ohne Quelle: Stufe 3 (Gebietsregeln nach `arbeitsliste.csv`).
