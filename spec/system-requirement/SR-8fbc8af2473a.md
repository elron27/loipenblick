---
id: 5bca9492-a2b5-4614-9589-8fbc8af2473a
type: system-requirement
status: draft
title: Montafon über den Öffnungsstatus von montafon.at anbinden
kennung: P62
prio: soll
umfang: ausbau1
rationale: "Quellen-Durchgang 17.12.2026: Vorarlberg hatte nur das Kleinwalsertal. montafon.at zeigt den Öffnungsstatus von 37 Loipen im HTML; vorarlberg.travel und bregenzerwald.at liefern Loipen nur über Outdooractive bzw. ein Widget (E-40). Erlaubnis steht aus, deshalb nur Testversion; ohne Stand gilt offen_beleg pflicht."
requirement-type: functional
acceptance-criteria:
  - "Das System liest je Eintrag im Öffnungsstatus Name, Technik aus der Klammer (klassisch, skating, beides) und den Status aus der Klasse item--status--open/closed und ordnet die Loipe über die erste passende Gebietsregel zu. Eine andere Klasse lässt den Status unbekannt und wird gemeldet; eine Loipe ohne Regel ergibt eine Warnung und das Standardgebiet."
  - "Eine Seite ohne Öffnungsstatus ergibt eine Warnung und einen unvollständigen Lauf."
  - "Die Quelle montafon hat eine Zustimmung und offen_beleg quelle_belegt als bewusste Ausnahme (Betreiber pflegt die Liste, Seite nennt keinen Stand; 23.12.2026) und steht in der Kontaktliste."
  - "Aus den Detailseiten stammen Start, Strecke, Parkplatz und Beleuchtung; nur ausdrückliche Aussagen zur Loipe selbst zählen, eine Beleuchtung der Nachbarloipe nicht. Loipen ohne genannte Beleuchtung gelten als unbeleuchtet mit Hinweis."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Öffnungsstatus der Loipen im Montafon von montafon.at lesen, damit Vorarlberg über das Kleinwalsertal hinaus in der Testversion erscheint.
