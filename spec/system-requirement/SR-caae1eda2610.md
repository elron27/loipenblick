---
id: f6452055-dcad-41b4-bf59-caae1eda2610
type: system-requirement
status: draft
title: Meldungen per Schalter steuern
kennung: M9
prio: muss
umfang: meldungen
rationale: "E-46 und Livegang: zuerst nur auf der Testseite, öffentlich erst auf Stefans Wort."
requirement-type: functional
acceptance-criteria:
  - Ohne LOIPEN_MELDUNGEN_AKTIV=true gibt es weder Knopf noch Meldungs-Skripte auf der Seite; der Standard ist aus.
  - Die festen Auswahlfelder sind immer sofort sichtbar. Der Freitext ist es auch (Standard seit 23.12.2026, E-49). Mit LOIPEN_MELDUNGEN_VORAB_FREIGABE=true erscheint er erst, nachdem Stefan ihn über einen signierten Link in Mail oder Push oder in der Übersicht (M11) freigegeben hat; das gilt dann auch für Texte, die schon ohne Freigabe sichtbar waren; Texte, die beim Umschalten noch warteten, erscheinen nicht von selbst.
  - Die Testseite kann Meldungen zeigen, ohne dass die öffentliche Seite sie zeigt.
packages:
  - { id: a1e07cef-f067-4f3b-a290-7b0bc167bcfa, version: n2:22b0303ec030d854, title: Betrieb }
derives-from:
  - { id: 52226340-af9e-47b4-9881-6d1820b6be2f, version: n2:5a3ae277a5f1163c, title: Missbrauch in Meldungen schnell entfernen }
based-on:
  - { id: adc026db-e348-4a0e-bf75-5882b5377db0, version: n2:22b0303ec030d854, title: "Langläufer-Meldungen zum Loipenzustand über PHP im Ordner abo/, sofort sichtbar" }
  - { id: 061819e1-52ed-491c-8e09-5c0ecb309d33, version: n2:22b0303ec030d854, title: E-Mail-Abo und Fehlermeldungen über ein kleines PHP-Skript am Webspace }
---

Das System muss Meldungen über die .env ein- und ausschalten und auf Vorab-Freigabe umstellen lassen.
