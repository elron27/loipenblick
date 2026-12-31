---
id: ff0eef06-183f-4533-8ea6-9f1fddac6956
type: system-requirement
status: draft
title: Punkte auf der Karte ausblendbar
kennung: U61
prio: kann
umfang: livegang
rationale: "Ein Nutzer wünschte am 29.12.2026, auf der Karte die Punkte der Loipen auszublenden und nur die GPX-Strecken zu sehen. Stefan wählte Entwurf A zum Ausprobieren auf der Testseite (31.12.2026). Weil 41 % der offenen Loipen keine Strecke haben, dürfen sie nicht unsichtbar werden."
requirement-type: functional
acceptance-criteria:
  - "In der Legende der Karte steht neben den Zuständen und Webcams ein Schalter „Punkte“ (mindestens 44 px hoch, Standard an). Ist er aus, zeigt die Karte für Loipen mit Strecke keinen Punkt, nur die Strecke; die Strecken bleiben unverändert."
  - "Loipen ohne Strecke behalten bei ausgeblendeten Punkten einen kleinen Punkt in ihrer Zustandsfarbe (Tippfläche weiter 44 px), damit keine Loipe unsichtbar wird."
  - "Bei ausgeblendeten Punkten nennt ein Hinweis auf der Karte, wie viele Loipen ohne Strecke im Ausschnitt als kleiner Punkt bleiben und wie viele davon offen oder eingeschränkt sind; ohne solche Loipen gibt es keinen Hinweis."
  - "Die Wahl bleibt im Browser (nicht auf dem Server) und gilt unabhängig von den Zustandsfiltern der Legende."
packages:
  - { id: 7b29aa02-4a82-499c-9654-8d13c0c2d64c, version: n2:22b0303ec030d854, title: Oberfläche }
derives-from:
  - { id: 21549a25-7de6-45a5-9fb3-19a1873e2bb4, version: n2:c59908d64ea67dab, title: Überblick über die Lage in der Region }
---

Das System soll auf der Karte die Punkte der Loipen mit Strecke ausblenden können, ohne Loipen ohne Strecke unsichtbar zu machen.
