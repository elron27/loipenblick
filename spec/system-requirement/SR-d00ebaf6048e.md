---
id: a2bd1e3e-6e5c-4676-8fb0-d00ebaf6048e
type: system-requirement
status: draft
title: "Schweiz-Zweitweg: Engadin, Davos, Klosters und Goms über Schweiz Tourismus"
kennung: P70
prio: kann
umfang: ausbau1
rationale: "Auswertung Greensolutions 16.12.2026: 14 Quellen hängen an tourinfra, Chiemgau ist seit 11.12. mit HTTP 410 abgeschaltet. Befund 19.12.2026: snow.myswitzerland.com zeigt Engadin, Davos, Klosters und Goms mit Status je Loipe (Daten infosnow.ch), die Namen sind zu 100 % dieselben wie bei tourinfra; die Goms-Seite nennt green-solutions.info als Quelle. Ein anderer Abrufweg, kein unabhängiger Datenbestand."
requirement-type: functional
acceptance-criteria:
  - "Das System liest die vier Ortsseiten von Schweiz Tourismus mit dem vorhandenen Adapter als eigene Quelle mit Rang 5 und Erlaubnis nur_test."
  - "Jede Loipe der Zweitquelle hat einen namensgleichen Eintrag der tourinfra-Quelle; sie erscheint dort als „auch bei“ und nicht als zusätzliche Loipe."
  - "Der Stand der Seite („Letzte Aktualisierung“) wird als Stand laut Quelle übernommen."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---
