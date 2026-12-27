---
id: ee294b18-a848-4ce1-91b4-9b52efd4b4cc
type: system-requirement
status: draft
title: Meldeformular bei Loipe und Gebiet
kennung: M1
prio: muss
umfang: meldungen
rationale: "E-46: Melden in unter einer Minute (N-45). Feste Knöpfe machen Meldungen vergleichbar und halten wenig Freitext."
requirement-type: functional
acceptance-criteria:
  - "Das Formular hat drei Pflichtauswahlen mit festen Knöpfen: wann (gerade eben, heute früher, gestern), Spur (frisch gespurt, gespurt älter, nicht gespurt) und Zustand (griffig, pulvrig, eisig, sulzig, abgefahren, Steine oder Erde)."
  - Freiwillig ist die Technik zum Anklicken (klassisch, Skating, klassisch und Skating). Das Formular steht bei jeder Loipe, auch wenn die Quelle geschlossen oder unbekannt meldet; ein Hinweis sagt, dass der Status trotzdem von der Quelle kommt.
  - Ein Freitext ist freiwillig und auf 200 Zeichen begrenzt; ein Zähler zeigt die verbleibenden Zeichen.
  - Das Formular fragt weder Name noch Mailadresse noch Foto ab und verweist auf die Regeln für Meldungen und die Datenschutzerklärung.
  - Am Handy (390 px breit) passt das Formular ohne seitliches Scrollen, alle Knöpfe sind mindestens 44 px hoch.
  - Vor dem Absenden ist das Häkchen „Ich halte die Regeln ein“ Pflicht; daneben stehen die Regeln in Kurzform mit Link zu allen Regeln (E-49).
  - "Spur und Schnee sind eine Mehrfachauswahl (Kundenrückmeldung 26.12.2026): Es ist mindestens eine Auswahl Pflicht, mehrere sind möglich (z. B. frisch gespurt und nicht gespurt, griffig und eisig). Jede Auswahl erscheint als eigenes Schild in der Meldung, in der Kurzzeile, im Push und in der Übersicht des Betreibers (mit „ + “ verbunden). Gespeichert wird kommagetrennt in fester Reihenfolge; Meldungen mit einer Auswahl aus der Zeit davor bleiben gültig. Eine Meldung ändert den Status weiter nie (M4)."
packages:
  - { id: 7b29aa02-4a82-499c-9654-8d13c0c2d64c, version: n2:22b0303ec030d854, title: Oberfläche }
derives-from:
  - { id: 588586e1-b57a-4f14-bd8b-92bfc66ead3f, version: n2:5fd75111e58d3120, title: "Wissen, wie die Loipe heute wirklich ist" }
based-on:
  - { id: adc026db-e348-4a0e-bf75-5882b5377db0, version: n2:22b0303ec030d854, title: "Langläufer-Meldungen zum Loipenzustand über PHP im Ordner abo/, sofort sichtbar" }
---

Das System muss auf jeder Loipen- und Gebietsseite einen Knopf „Ich war heute da“ mit einem kurzen Meldeformular anbieten.
