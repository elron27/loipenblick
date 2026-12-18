---
id: 2e84d9fb-74e0-4f2c-92e6-3ca3f31ce6db
type: system-requirement
status: draft
title: Berchtesgadener Land mit Zustand aus dem Intermaps-Wintersportbericht anbinden
kennung: P59
prio: soll
umfang: ausbau1
rationale: "Quellen-Durchgang 17.12.2026 (Stefan: loipe.it zeigt Loipen mit Status, die uns fehlen): berchtesgaden.de/schneebericht bettet einen Intermaps-Bericht mit 27 Loipen, Status-Symbol und gespurten km ein; bisher hatte das Berchtesgadener Land nur Stammdaten ohne Zustand. Intermaps ist Bezahldienst (P17), deshalb nur Testversion bis zur Zustimmung."
requirement-type: functional
acceptance-criteria:
  - "Das System liest unter der Überschrift LANGLAUFEN je Loipengebiet jede Loipe mit Name, Status aus dem Symbol (open = offen, closed = geschlossen, inprep = geschlossen), Schwierigkeit aus der Farbe (blau leicht, rot mittel, schwarz schwer), Technik bei classic/skating, gespurten km und Länge und dem Stand aus 'letzte Aktualisierung'. Ein unbekanntes Symbol lässt den Status unbekannt und wird als unbekannter Begriff gemeldet."
  - "Das Loipengebiet wird über die Zuordnung in sources.yaml einem Gebiet zugeordnet; ein unbekanntes Loipengebiet ergibt eine Warnung und das Standardgebiet Berchtesgaden. Ein leerer Bericht ergibt eine Warnung."
  - "Die Quelle berchtesgaden-schneebericht hat erlaubnis nur_test mit Begründung unter p17_ausnahme und steht in der Kontaktliste."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll den Zustand der Loipen im Berchtesgadener Land aus dem Wintersportbericht lesen, den berchtesgaden.de einbettet, damit Oberau, Scharitzkehl, Ramsau, Bischofswiesen, Marktschellenberg und Schönau am Königssee einen Status je Loipe haben.
