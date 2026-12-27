---
id: 7ce6fd28-6b54-43d5-9435-ed83f6096bdf
type: system-requirement
status: draft
title: Scheidegg, Hittisau und Sulzberg anbinden (Raum Lindau und Bregenzerwald)
kennung: P71
prio: soll
umfang: ausbau1
rationale: "Rückmeldung eines Besuchers am 24.12.2026: In Scheidegg (Landkreis Lindau), Hittisau und Sulzberg (Vorarlberg) fehlten Loipen. Scheidegg nennt den Zustand der drei Loipen als HTML (scheidegg.de/schneebericht). Hittisau und Sulzberg stehen im Loipenbericht von Bregenzerwald Tourismus mit gespurten Kilometern je Ort. Nur Testversion, Erlaubnis steht aus."
requirement-type: functional
acceptance-criteria:
  - "Das System liest im Schneebericht von Scheidegg je Loipe Name, Technik, Zustand (kein Schnee = geschlossen, unbekannte Wörter = unbekannt und gemeldet), den Parkplatz als Hinweis und den Stand laut Seite; ohne Loipentabelle ergibt der Abruf eine Warnung."
  - "Das System liest im Loipenbericht des Bregenzerwalds je konfiguriertem Ort einen Eintrag mit gespurten Kilometern (klassisch und skating): 0 km = geschlossen, mehr als 0 km = offen, Keine Meldung = unbekannt; ein fehlender Ort ergibt eine Warnung. Offen ohne Beleg (offen_beleg pflicht) trägt den Hinweis „keine Zeitangabe“, weil der Bericht keinen Stand nennt."
  - "Die Quellen scheidegg und bregenzerwald-loipenbericht haben erlaubnis nur_test; die Gebiete scheidegg (Region Westallgäu), hittisau, sulzberg-vorarlberg, au-schoppernau, boedele, bezau, hochhaederich, sibratsgfaell und bizau (Region Bregenzerwald) sind angelegt; Warth-Schröcken gehört zum bestehenden Gebiet warth."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Loipenstatus von Scheidegg, Hittisau und Sulzberg aus den Berichten der Gemeinde Scheidegg und von Bregenzerwald Tourismus lesen, damit der Raum Lindau und der vordere Bregenzerwald in der Testversion erscheinen.
