---
id: b39f38aa-5dc4-4e17-a44b-dbe18cfcb9a3
type: system-requirement
status: draft
title: Keine unbekannten Felder je Region
kennung: D40
prio: soll
umfang: details
rationale: "Stefan will am 09.12.2026, dass auf der Loipenseite bei keiner Loipe mehr \"unbekannt\" steht: Länge, Schwierigkeit, Technik, Rundkurs, Flutlicht und ein Parkplatz sollen überall ausgefüllt sein, die Werte aus Quellen, GPX und OpenStreetMap."
requirement-type: functional
acceptance-criteria:
  - "Ein gemeinsames Prüfskript (scripts/pruefe_unbekannt.py) zählt je Region und Feld, bei wie vielen Loipen Länge, Schwierigkeit, Technik, Rundkurs, Flutlicht, Parkplatz und die Live-Angaben Gespurt, Klassisch und Skating fehlen, und endet mit Exit-Code 1, solange Pflichtfelder fehlen."
  - "Abgeleitete Werte (aus GPX berechnet, aus OpenStreetMap, geschätzt) sind als solche gekennzeichnet; wo nichts zu finden ist, zeigt die Seite einen ehrlichen Hinweis statt \"unbekannt\"."
packages:
  - { id: 1554c39a-9747-4c4a-b1a2-2d04b1153c7d, version: n2:22b0303ec030d854, title: Datenmodell }
derives-from:
  - { id: db78e0b8-511a-4848-b88e-3ec9fe9d3892, version: n2:9cbef3ba9b12eee5, title: "Anreise planen: Parkplatz und Gebühr" }
---

Das System soll messbar machen, welche Loipen noch unbekannte Pflichtfelder haben, damit alle Regionen auf "null unbekannt" hinarbeiten.
