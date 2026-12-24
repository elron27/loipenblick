# Neue Loipen vom 24.12. gegen die Betreiberseiten (24.12.2026)

Geprüft wurde der Code auf `main` (ae1ef23): Die Parser liefen live gegen die Betreiberseiten, die erzeugte Seite wurde
mit den in demselben Lauf gespeicherten Antworten verglichen. Nicht geprüft ist der Stand auf dem NAS: Testseite und
Live-Seite zeigten um 22:26 Uhr Daten von 21:06/21:07 Uhr mit Image 4629299, also ohne PR 320 bis 328.

**Nachtrag 24.12., 23:10 Uhr:** Die Testseite zeigt jetzt Image ae1ef23 mit den neuen Quellen (Stand 22:51 Uhr). Die Zahl
der offenen Loipen stimmt bei allen verglichenen Quellen mit dem direkten Lauf überein. Mehr Loipen als dort stehen auf
„geschlossen“ statt „unbekannt“ (Oberösterreich, Oberreute, Mittersill, Lammertal); der direkte Lauf lief ohne Wetter,
also ohne die Schneeregel.

## Ergebnis

**Keine falschen Zustände gefunden.** Kein Code geändert.

| Quelle | Loipen | Vergleich |
|---|---|---|
| Oberösterreich Tourismus | 158 | „Bericht vom“, „in Betrieb“ und Schilder auf den 67 Gebietsseiten passen zu den Zuständen |
| Salzburger Sportwelt | 40 | 29 „closed“ = geschlossen, 11 „open“ = unbekannt (kein Stand, `offen_beleg: pflicht`) |
| Hochkönig | 11 | 6 „closed“ = geschlossen, 5 „open“ = unbekannt (ebenso) |
| Lammertal | 22 | Zustandsklasse je Karte stimmt, Gosau ohne Meldung |
| Mittersill | 7 | Quelle nennt keinen Zustand, alle unbekannt |
| Großarltal, Wildkogel, Scheidegg | 9 | alle geschlossen, wie die Quelle |
| Rauris | 4 | nur L4 als geöffnet genannt (Stand 21.12.), wie angezeigt |
| Bregenzerwald | 9 | gespurte km stimmen |
| Klostertal, Brandnertal | 8 | geschlossen wie die Quelle; 2 „Geöffnet“ im Klostertal = unbekannt (kein Stand) |
| Oberreute | 5 | Bericht vom 23.02.2026, alle unbekannt |
| Schweiz Tourismus, neun neue Orte | 57 | gespurte km und Zustand passen; Bivio und Vue des Alpes je Loipe nachgelesen |

**Lagen:** Bei den neuen Quellen liegt keine Loipe mit Koordinate weiter als 8,2 km von der Gebietsmitte. Die
eingetragenen Startpunkte aus `betreiber-lage.yaml` und `lage.yaml` teilen sich nur bei Klassisch/Skating derselben Loipe
einen Punkt, die größten Abstände erklären sich durch weitläufige Gebiete. Gegen eine Karte wurden die Punkte nicht einzeln
geprüft.

## Zum Ansehen, kein Fehler

- Wo die Quelle „offen“ ohne Stand meldet (Sportwelt 11, Hochkönig 5, Klostertal 2), steht „unbekannt“. Das ist die
  bestehende Regel (AGENT.md 9). Ändert sich die Liste in zwei Wochen, kann man eine Ausnahme wie beim Montafon prüfen.
- Bregenzerwald: „0 km“ mit „keine Meldung“ beim Zustand wird als geschlossen gezeigt (Bizau, Hittisau, Sibratsgfäll,
  Hochhäderich).

Anna, Datenprüfer
