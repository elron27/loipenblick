---
id: cbdbcaaf-f8e5-4360-9d13-4ecf62fe76db
type: system-requirement
status: draft
title: Langlauf Gais anbinden
kennung: P90
prio: soll
umfang: ausbau1
rationale: "Gais war nur als Loipennetz ohne Zustand geführt (24.12.2026). langlauf-gais.ch zeigt den Zustand je Loipe und Technik. Öffentlich seit der Entscheidung von Stefan am 25.12.2026, Erlaubnis steht aus."
requirement-type: functional
acceptance-criteria:
  - "Das System liest acht Loipen mit Zustand je Technik aus den Symbolen der Seite (offen, fahrbar mit wenig Schnee = eingeschränkt, geschlossen). Eine Strecke „retour“ gilt nicht als Loipenlänge."
  - "Die Quelle gais hat erlaubnis ausstehend (öffentlich mit Quellenhinweis) und offen_beleg pflicht; das Gebiet gais liegt in der Region Ostschweiz."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Loipenzustand von Langlauf Gais lesen, damit das Appenzellerland einen Zustand bekommt.
