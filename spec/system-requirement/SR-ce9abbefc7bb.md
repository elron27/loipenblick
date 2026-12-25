---
id: 88ad825b-1d7b-4873-8e33-ce9abbefc7bb
type: system-requirement
status: draft
title: "Loipenberichte im Oberallgäu"
kennung: P96
prio: soll
umfang: ausbau1
rationale: "Stefan am 25.12.2026: Das Allgäu muss vollständig sein. Vier Orte nennen den Zustand im HTML ihrer Seite."
requirement-type: functional
acceptance-criteria:
  - "Das System liest Wildpoldsried (5 Loipen). Das Datum je Technik ist der Tag der letzten Spur und der Stand der Loipe; eine leere Zelle ergibt unbekannt."
  - "Das System liest Dietmannsried (7 Loipen) mit Länge, Schwierigkeit und Lage. Das täglich gesetzte Datum der Seite zählt nicht als Stand; widersprüchliche Kreuze ergeben unbekannt."
  - "Das System liest Oy-Mittelberg (4 Loipen) und Immenstadt (10 Loipen) aus dem HTML der Detailseiten und ruft die Schnittstelle des Anbieters nicht auf."
  - "Die Quellen haben erlaubnis ausstehend (öffentlich mit Quellenhinweis, Stefan 25.12.2026) und offen_beleg pflicht. Wird eine Seite umgebaut, gibt der Lauf eine Warnung und gilt als unvollständig."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Zustand der Loipen in Wildpoldsried, Dietmannsried, Oy-Mittelberg und Immenstadt von den Seiten der Betreiber lesen.
