# Stimmen die Loipenzustände? Prüfung vom 23.12.2026

Geprüft von Merle, Stand der Seite 23.12.2026, 22:06 Uhr (2.988 Loipen: 2.174 geschlossen, 679 offen, 64 eingeschränkt, 71 unbekannt). Verglichen mit den Betreiberseiten gegen 22:35 Uhr und mit den Seiten, die die Live-Prüfung am selben Tag mittags gespeichert hat.

## Ergebnis

**Stichprobe:** 48 Loipen aus allen Regionen. 42 stimmen mit der Quelle oder mit unserer Schneeregel überein, eine war falsch (Gsieser Tal, grau statt offen), fünf ließen sich nicht prüfen (Quelle gesperrt, Link tot oder kein Einzelzustand auf der Seite).

**Alle Quellen:** Zusätzlich liefen alle Parser gegen die echten Saisonseiten. Dabei kamen die systematischen Fehler heraus, die eine Stichprobe kaum trifft:

| Quelle | Fehler | Loipen | Behebung |
|---|---|---|---|
| tirol.at | „Teilweise geöffnet“ stand als geschlossen da, weil nur die Liste der geöffneten gelesen wurde | 17 | alle drei Listen lesen, teilweise = eingeschränkt (P14 AK 3) |
| tirol.at | Loipen ohne Zustand standen als „laut Quelle geschlossen“ da | 65 | unbekannt, dann entscheiden zweite Quelle und Schnee |
| Oberwiesenthal | offen gemeldet, bei uns geschlossen „ohne Meldung“ | 7 | Liste wird gepflegt, gilt jetzt als Meldung; bei 0 cm an der Station „fraglich“ (P61, D19 AK 8) |
| Dolomiti NordicSki | umbenannte Loipen (Biathlonzentrum Antholz, Saltria) ohne Gebiet, wären verschwunden | 7 | Namen ergänzt (P23 AK 3) |
| Gsieser Tal | dieselben Teilstücke doppelt, einmal offen, einmal grau | 8 | gleicher langer Name zählt trotz anderer Nummer (P24 AK 5) |
| Seefeld | „Nur Skatingspur geöffnet“ unbekannt | 2 | offen für Skating, geschlossen für klassisch (P21 AK 2) |
| Loipenportal Nordschwarzwald | „Loipe geöffnet“ unbekannt, die einzige offene Loipe stand geschlossen | 1 | Wort ergänzt (P49 AK 2) |
| Sachrang, Fischbachau, Schweiz u. a. | geschlossen und zugleich gespurte Kilometer | 16 | geschlossen heißt 0 km gespurt |
| Weyarn | Gebiet hieß „Frankenwald“ (verrutschter Block in `gebiete.yaml`) | 1 | behoben, Test gegen doppelte Felder (P2) |

## Südtirol: Open Data Hub gegen Dolomiti NordicSki

- **„Geschlossen“ ist oft alt.** Hat ein Verein in diesem Winter höchstens eine Loipe umgestellt, waren 10 von 20 solchen Meldungen falsch (Toblach, Innichen). Bei Vereinen mit mindestens drei Umstellungen waren es 3 von 19.
- **Neue Regel (D19 AK 14):** Ein „geschlossen“ vom letzten Winter zählt von Dezember bis April nur, wenn der Betreiber in diesem Winter mindestens zwei Loipen im Gebiet umgestellt hat. Sonst gilt es wie „keine Meldung“. Am 23.12. trifft das 43 Loipen: 32 bleiben wegen 0 cm Schnee geschlossen, bis zu 11 ohne Schneemessung werden grau (10 in Südtirol, 1 am Simplon), sofern keine zweite Quelle einen Zustand nennt. Alta Badia und Eggental (je zwei Umstellungen) bleiben geschlossen; ihre Ortsseiten zeigten am 23.12. denselben Zustand. Diese Seiten könnten dieselben Daten nutzen, sind also kein ganz unabhängiger Beleg.
- **„Offen“ aus diesem Winter stimmt.** 38 von 39 Meldungen bestätigt Dolomiti NordicSki, auch wenn sie älter als eine Woche sind. Beispiel Rundloipe Ridnauntal (Stand 04.12.): ratschings.info nennt sie am 23.12. um 15:43 Uhr präpariert. D19 AK 11 bleibt deshalb.

## Prüfung durch ein zweites Modell

Sonnet fand drei kleinere Lücken, alle behoben und getestet: ein wirkungsloser Filter „geschlossen“ bei wenigen offenen Loipen (tirol.at), die Namensregel gilt nur für Teilstücke von Ort zu Ort, und eine Meldung vom letzten Winter steht nicht mehr als „meldet dagegen geschlossen“ bei einer offenen Loipe.

## Offen

- Moasloipe Nauders: tirol.at nennt sie teilweise geöffnet, nauders.com „in Vorbereitung“. Die Seite zeigt sie geschlossen, bis die Ortsseite sie freigibt.
- Champex-Lac, Crans-Montana, Nendaz und Le Crêt: Schweiz Tourismus nennt „geschlossen“ und zugleich offene Kilometer. Der Zustand bleibt geschlossen, weil Wort und Symbol das sagen.
- Die Fixtures sind echte Schnappschüsse vom 23.12.2026, gekürzt um Skripte, Bilder und Kontaktdaten. Nur die beiden tirol.at-Listen zum Stand 13.11. sind abgeleitet und so benannt.
