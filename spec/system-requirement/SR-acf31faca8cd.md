---
id: 9a7e1553-b01a-452e-8328-acf31faca8cd
type: system-requirement
status: draft
title: "Wohin heute? Drei Orte zur Wahl und im Vergleich"
kennung: U59
prio: soll
umfang: livegang
rationale: "Stefan gab am 23.12.2026 „Wohin heute?“ frei (die drei besten offenen Loipen nach Anfahrt, Neuschnee und Länge ganz oben) und wählte am 24.12.2026 Entwurf 1 (Umschalter) mit dem Vergleich aus Entwurf 3 unter dem Wetter."
requirement-type: functional
acceptance-criteria:
  - "Die Reihenfolge richtet sich nach Anfahrt (Luftlinie), Länge (jeder fehlende km bis 6 km zählt wie 7 km Anfahrt) und Neuschnee (jeder cm der letzten 48 Stunden spart 1 km, höchstens 15). Je Ort zählt die beste Loipe."
  - "Alte Meldungen zählen wie zusätzliche Anfahrt (ab 2 Tagen 15 km, ab 8 Tagen 40 km). Offene Loipen ohne Uhrzeit, deren Station weniger als 5 cm Schnee misst, stehen nur zur Wahl, wenn es sonst im Umkreis von 100 km keine drei Orte gibt."
  - "Unter dem Tal stehen bis zu drei Orte als Umschalter mit Entfernung, längster offener Loipe und Schnee. Ein Tippen wechselt Überschrift, Tal und Angaben gemeinsam. Ohne gewählten Ausgangsort oder mit nur einem Ort entfällt er."
  - "Unter dem Wetterausblick vergleicht eine Tabelle dieselben Orte nach Entfernung, Neuschnee, Schneehöhe, längster offener Loipe und Alter der Meldung; hervorgehoben ist ein Wert nur, wenn er allein vorn liegt. Am Handy passt sie ohne waagerechtes Scrollen."
packages:
  - { id: 7b29aa02-4a82-499c-9654-8d13c0c2d64c, version: n2:22b0303ec030d854, title: Oberfläche }
derives-from:
  - { id: a1ad23a0-cdad-4ff8-bb51-af00893d9a9d, version: n2:83edd6a0956f785e, title: "Heute gut langlaufen in meiner Nähe" }
---

Die Startseite soll die drei besten Orte für heute zur Wahl stellen und miteinander vergleichen.
