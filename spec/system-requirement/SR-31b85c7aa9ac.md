---
id: ee04e420-479d-4f81-a8d0-31b85c7aa9ac
type: system-requirement
status: draft
title: Harz, Rhön und Hoher Meißner über Betreiberseiten
kennung: P86
prio: soll
umfang: ausbau1
rationale: "Harz, hessische Rhön, Vogelsberg und Hoher Meißner fehlten ganz (Durchgang durch rund 480 Seiten, 24.12.2026). oberharz.de, loipenpark.de und naturparkfrauholle.land nennen den Zustand je Loipe im HTML. Öffentlich seit der Entscheidung von Stefan am 25.12.2026, Erlaubnis steht aus."
requirement-type: functional
acceptance-criteria:
  - "Das System liest aus dem Wintersportbericht Oberharz je Loipe Name, Ortschaft, Schwierigkeit, Länge und Zustand und ordnet sie sechs Orten zu. Eine unmöglich kurze Länge bleibt leer."
  - "Das System liest vom Loipenpark Rhön drei Seiten: Ampelbilder je Technik nach der Legende der Seite, Länge nur bei einem einzelnen Wert, Stand je Seite. Winterwanderwege und Hütten werden keine Loipen; ein unbekanntes Bild wird gemeldet."
  - "Das System liest vom Hohen Meißner vier Strecken mit Stand; ein Strich als Zustand bleibt unbekannt."
  - "Die Quellen oberharz, loipenpark-rhoen und hoher-meissner haben erlaubnis ausstehend (öffentlich mit Quellenhinweis) und offen_beleg pflicht; die Gebiete liegen in den Regionen Harz, Rhön und Nordhessen."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Loipenzustand in Oberharz, Rhön, Vogelsberg und am Hohen Meißner von den Seiten der Betreiber lesen, damit diese Mittelgebirge erscheinen.
