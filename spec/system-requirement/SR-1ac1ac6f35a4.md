---
id: 0ce1b4c1-f681-409a-a65a-1ac1ac6f35a4
type: system-requirement
status: draft
title: "Martell: Zustand vom Biathlonzentrum"
kennung: P105
prio: soll
umfang: ausbau1
rationale: "Stefan am 27.12.2026: Der Open Data Hub meldet für Martell nichts Neues, das Biathlonzentrum Martell nennt den Zustand seiner Loipen auf der eigenen Seite. Impressum: Inhalte dürfen ohne Genehmigung nicht kopiert werden, darum nur Testversion bis zur Erlaubnis."
requirement-type: functional
acceptance-criteria:
  - "Das System liest den Zustand der Loipen im Martelltal von der Loipenseite des Biathlonzentrums Martell und ordnet ihn den Loipen des Open Data Hub mit gleichem Namen zu; die Seite nennt keinen Stand, darum zählt offen nur mit Beleg (offen_beleg pflicht)."
  - "Nennt die Seite zu einer Loipe eine nicht befahrbare Stelle (Schneemangel), gilt die Loipe als teilweise geöffnet und der Satz der Seite steht im Rohtext."
  - "Die Quelle hat erlaubnis nur_test, bis das Biathlonzentrum zugestimmt hat; sie ersetzt den Open Data Hub nicht, sondern ergänzt ihn (gleicher Rang)."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Zustand der Marteller Loipen vom Betreiber selbst übernehmen, soweit die Seite ihn nennt.
