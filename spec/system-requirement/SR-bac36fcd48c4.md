---
id: 9493a55d-ac79-4e60-bb5e-bac36fcd48c4
type: system-requirement
status: draft
title: "Alter und Herkunft des Zustands auf einen Blick"
kennung: U58
prio: soll
umfang: livegang
rationale: "Stefan gab am 23.12.2026 „Alter und Herkunft des Status“ frei. Befund am selben Tag: Liste und Startseite nannten als Stand die Zeit unseres Abrufs; 44 von 743 offenen Loipen beruhten auf Meldungen, die älter als zwei Tage waren. Gewählt am 24.12.2026: Entwurf 1, Alter im Zustandsschild."
requirement-type: functional
acceptance-criteria:
  - "Neben dem Zustand steht das Alter der Meldung nach der Zeit der Quelle („heute 7:12 Uhr“, „gestern“, „vor 5 Tagen“), nie die Zeit unseres Abrufs. Kommt der Zustand aus der Zweitquelle, gilt deren Zeit und Name."
  - "Ist die Meldung zwei Tage oder älter, ist das Alter gelb hervorgehoben, auch wenn wir die Quelle eben erst geprüft haben."
  - "Nennt die Quelle keine Zeit, steht dort „ohne Uhrzeit“ und daneben, wann wir zuletzt geprüft haben; meldet sie keinen Zustand, steht das da."
  - "Das gilt gleich in Startseite, Liste, Tabelle, Gebietsansicht, Kartenauswahl und Loipenseite; die Quelle steht jeweils dabei."
  - "Die Sortierung nach Stand richtet sich nach der Meldung der Quelle, frisch zuerst, ohne Uhrzeit hinten."
packages:
  - { id: 7b29aa02-4a82-499c-9654-8d13c0c2d64c, version: n2:22b0303ec030d854, title: Oberfläche }
derives-from:
  - { id: 3cc0b4ba-48ea-4c59-bc3e-a269e781aa26, version: n2:641911ee7fdb8aa9, title: "Wissen, wie alt und woher die Daten sind" }
---

Die Seite soll bei jedem Zustand auf einen Blick zeigen, wie alt die Meldung ist und von wem sie stammt.
