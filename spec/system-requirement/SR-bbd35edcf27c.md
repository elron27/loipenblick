---
id: 0a6eaee6-c8c8-4afe-8c38-bbd35edcf27c
type: system-requirement
status: draft
title: "Salzburger Sportwelt, Hochkönig, Großarltal, Wildkogel und Mittersill anbinden"
kennung: P80
prio: soll
umfang: ausbau1
rationale: "Stefan 24.12.2026: loipe.it ist im Alpenraum besser aufgestellt. Im Salzburger Land fehlten Pongau und Pinzgau ganz. Fünf Betreiberseiten nutzen denselben Baukasten wie Hall-Wattens (P32) und liefern Loipen mit Zustand, Länge, Schwierigkeit und Start. robots.txt erlaubt den Abruf, Erlaubnis steht aus; Stefan entschied am 24.12.2026, sie trotzdem öffentlich zu zeigen."
requirement-type: functional
acceptance-criteria:
  - "Das System liest die Langlauftouren aus der Tourenliste der Seite (TourApi/List.api, nur tourObjectType crosscountry) mit Name, Länge, Schwierigkeit, Start und Zustand und ordnet sie über gebiet_je_loipe, dann über den Ort einem Gebiet zu. Längen in Metern werden umgerechnet."
  - "Mehrfach geführte Strecken und Entwürfe stehen in auslassen und erscheinen nicht. Eine Tour ohne Zustand bleibt unbekannt, ohne als unbekannter Begriff gemeldet zu werden."
  - "Eine Liste mit weniger Einträgen als angekündigt oder ohne Loipen ergibt eine Warnung und einen unvollständigen Lauf."
  - "Alle fünf Quellen haben erlaubnis ausstehend (öffentlich mit Quellenhinweis, Stefan 24.12.2026) und stehen in der Kontaktliste. offen_beleg ist pflicht, weil keine einen Stand je Loipe nennt: „offen“ erscheint als offen mit dem Hinweis „keine Zeitangabe“."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll die Loipen der Salzburger Sportwelt, am Hochkönig, im Großarltal, am Wildkogel und in Mittersill mit dem Zustand der Betreiber lesen, damit Pongau und Pinzgau auf der Seite erscheinen.
