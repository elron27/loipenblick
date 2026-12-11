# Fehlender „Stand laut Quelle“ nach Quelle (11.12.2026)

Messung an der Live-Seite loipen-blick.de, 2.581 sichtbare Loipen (Seitenprüfung vom 11.12., Befund „Stand fehlt bei 56 %“). Zahl vorher: 1.456 Loipen ohne Stand (56 %).

**Ursache in allen Fällen: die Quelle nennt keinen Zeitpunkt.** Der Stand wird nie geschätzt oder aus dem Abruf abgeleitet, weil er sonst wie eine Messung der Quelle aussähe. Stichprobe in den Schnappschüssen (`tests/fixtures/`: tirol, dolomiti-nordicski, steiermark, leutkirch, kleinwalsertal): kein „Aktualisiert“-Datum je Loipe gefunden; die übrigen Quellen sind nicht einzeln geprüft. Behoben werden kann das nur beim Betreiber; die Seite zeigt es ehrlich an („Quelle nennt kein Datum · geprüft vor 11 Std.“, Detailseite „Quelle nennt nur den Status, kein Präparierdatum“).

| Quelle | Loipen ohne Stand | Loipen gesamt | Ursache / Bemerkung |
|---|---:|---:|---|
| Tirol Werbung (tirol.at) | 545 | 545 | nur geöffnet/gesperrt, kein Datum (U30) |
| Hochschwarzwald Tourismus | 140 | 140 | Quelle liefert gar keinen Zustand (jetzt „Quelle meldet keinen Zustand“) |
| Bayerischer Wald (tourinfra) | 122 | 253 | Stand fehlt bei etwa der Hälfte; Ursache je Loipe nicht einzeln geprüft |
| Dolomiti NordicSki | 117 | 117 | Status ohne Datum |
| Steiermark Tourismus | 75 | 75 | Tourenportal, nur Status |
| Chiemgau (tourinfra) | 61 | 69 | wie Bayerischer Wald |
| Loipenportal (DSV) | 53 | 53 | Quelle liefert keinen Zustand (Stammdaten) |
| OSM-Loipennetze Bayern | 43 | 43 | bewusst ohne Status (Lage) |
| Frankenwald, Ramsau, Ammergauer Alpen, Gastein, Davos, Fränkische Schweiz, Passauer Land (tourinfra) | 37 + 31 + 23 + 12 + 4 + 7 + 2 | 49 + 44 + 27 + 15 + 36 + 7 + 2 | Stand fehlt teilweise; Ursache nicht einzeln geprüft |
| Leutkirch, Münsingen, Tannheimer Tal, Kleinwalsertal, Nordschwarzwald, Isny, REO-Cloud, Kitzbüheler Alpen, Kempten, Seefeld und 15 weitere kleine Ortsquellen | je 1 bis 26, zusammen 262 | – | Ortsseiten ohne Zeitstempel |

Andermatt/Sedrun (Schweiz Tourismus) trägt dagegen einen Stand je Ortsseite; dort lag das Problem bei den Dubletten (siehe unten).

## Dubletten (21 Namen, 43 Einträge vorher)

- **Andermatt/Sedrun, 19 Namen:** `config/sources.yaml` führt dieselbe Ortsseite doppelt (`andermatt-oberalp-sedrun-111` und `sedrun-oberalp-andermatt-125`, beide infosnow.ch). Beide haben keine Koordinate, daher griff die Dublettenregel nicht. Neu: gleiche Quelle, gleiches Gebiet, gleicher Name, gleiche Länge und Technik ergibt einen Eintrag; es führt der mit dem frischeren Stand (D18 AK 3).
- **Wildschönau „Loipe Oberau - Roggenboden“:** tirol.at führt Start und Ende als zwei Einträge, 2,2 km auseinander. Neu: gleiche Quelle, gleiches Gebiet, gleicher Name, höchstens 3 km (D18 AK 4).
- **Sonthofen „Einstieg Sonnenloipe“ (3×):** bleibt getrennt. Es sind drei Einstiege mit 1,25, 0,91 und 0,56 km. Offene Idee: Einstiege im Namen unterscheiden (Länge oder Nummer anhängen).
