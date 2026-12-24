---
id: 62f3903d-2859-4973-a323-36b9abc20ed9
type: system-requirement
status: draft
title: "Loipennetze im Alpenraum aus OpenStreetMap zeigen"
kennung: P85
prio: soll
umfang: ausbau1
rationale: "Lücke gegenüber loipe.it (24.12.2026): Viele Orte im Alpenraum haben Loipen, aber keine Seite mit Zustand. Lage und Strecke stehen in OpenStreetMap (ODbL)."
requirement-type: functional
acceptance-criteria:
  - "Je Loipennetz aus docs/inventur/alpen.json gibt es ein Gebiet mit Lage, Höhe und (in Österreich) Wetterstation und eine Loipe „Loipennetz <Ort>“ mit Länge und Strecke. Technik, Schwierigkeit, Beleuchtung und Rundkurs stehen nur da, wenn sie aus OSM-Tags oder Verlauf hervorgehen."
  - "Die Quelle meldet nie einen Zustand (unbekannt; ohne Schnee zeigt die Seite nach D19 AK 9 geschlossen), mit Hinweis, dass nicht jede Spur gespurt wird. Die Seite nennt OpenStreetMap als Quelle."
  - "Kein Netz liegt an einer Loipe, die eine andere öffentliche Quelle schon führt; meldet eine Testquelle dort den Zustand, entfällt das Netz mit ihrer Freigabe. Die Quelle osm-lage-alpen hat erlaubnis ausstehend (öffentlich mit Quellenhinweis, Stefan 24.12.2026) und ruft nichts ab."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll Loipennetze im Alpenraum, für die kein Betreiber einen Zustand veröffentlicht, mit Lage und Strecke aus OpenStreetMap zeigen.
