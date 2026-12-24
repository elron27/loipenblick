---
id: cbb0eec9-7b3c-455b-beb3-e4b94af4a2c8
type: system-requirement
status: draft
title: Langlaufpässe je Gebiet
kennung: D29
prio: soll
umfang: details
rationale: "loipe.it zeigt, welcher Pass wo gilt (z. B. Schweizer Langlaufpass). Wir führen bisher nur Gebührenangaben je Gebiet. Stefan hat am 24.12.2026 zugestimmt, Pässe aus den Originalquellen der Anbieter zu ergänzen, nichts aus loipe.it."
requirement-type: functional
acceptance-criteria:
  - config/langlaufpaesse.yaml führt je Pass Name, Geltungsbereich, Quell-URL (https, Seite des Anbieters), Prüfdatum und die Gebiete, in denen er gilt; ein Gebiet, das nicht genannt ist, zeigt nichts. Die Prüfung der Konfiguration meldet fehlende Felder, unbekannte Gebiete und doppelte Ids.
  - Die Gebietsseite und die Loipenseite (statische Seite und App) nennen die Pässe des Gebiets unter Loipengebühr mit Geltungsbereich, Preis (nur wenn die Quelle ihn mit Saison nennt), Link zur Quelle und Prüfdatum.
  - Die Saisonprüfung (B32) legt die Pässe wie Gebühr und Parkplätze zur Prüfung vor.
packages:
  - { id: 1554c39a-9747-4c4a-b1a2-2d04b1153c7d, version: n2:22b0303ec030d854, title: Datenmodell }
derives-from:
  - { id: db78e0b8-511a-4848-b88e-3ec9fe9d3892, version: n2:9cbef3ba9b12eee5, title: "Anreise planen: Parkplatz und Gebühr" }
---

Das System soll Langlaufpässe, die in mehreren Gebieten gelten (z. B. Schweizer Langlaufpass, Dolomiti NordicSki Pass), je Gebiet mit Geltungsbereich, Link zur Anbieterseite und Prüfdatum zeigen.
