---
id: 13d75b55-26f5-4064-8e7e-f7d6b776f0ac
type: system-requirement
status: draft
title: Loipenbericht des Nordic-Centers Notschrei anbinden
kennung: P104
prio: soll
umfang: ausbau1
rationale: "Hinweis von Stefan 25.12.2026: Der Loipenbericht von notschrei-loipe.de nennt je Spur ein Status-Symbol und den Stand. robots.txt erlaubt den Abruf, Erlaubnis steht aus, deshalb nur Testversion."
requirement-type: functional
acceptance-criteria:
  - "Das System liest je Spur Name, Status-Symbol und den Stand des Berichts. Das Symbol Nein bei einem Bericht aus diesem Winter heißt geschlossen. Jedes andere Symbol und ein alter Bericht bleiben unbekannt, nie offen. Die Haldenspur gilt für ihre drei Längen."
  - "Eine Seite ohne Spuren ergibt eine Warnung und einen unvollständigen Lauf. Die Quelle hat erlaubnis nur_test und steht in der Kontaktliste."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Loipenbericht des Nordic-Centers Notschrei lesen, damit Stübenwasen-, Schauinsland- und Haldenspur einen Zustand mit Stand bekommen.
