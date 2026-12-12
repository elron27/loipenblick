---
id: f0dbd38f-289a-422b-a6cd-f6d4aae1b02c
type: system-requirement
status: draft
title: Meldungen nach 72 Stunden löschen
kennung: M7
prio: muss
umfang: meldungen
rationale: "Speicherbegrenzung (DSGVO Art. 5) und E-46: Zustand von gestern ist nach drei Tagen wertlos."
requirement-type: functional
acceptance-criteria:
  - Nach LOIPEN_MELDUNGEN_STUNDEN (Standard 168, also 7 Tage; höchstens 336) ist eine Meldung nicht mehr sichtbar und wird beim nächsten Schreib- oder Lesezugriff aus der Datei gelöscht.
  - Die Hashes der Anschlüsse für Sperren werden nach 24 Stunden gelöscht.
  - Der Upload bringt die Meldungs-Skripte auf den Webspace, aber nie Dateien aus abo/daten/, und überschreibt keine gespeicherten Meldungen.
packages:
  - { id: a1e07cef-f067-4f3b-a290-7b0bc167bcfa, version: n2:22b0303ec030d854, title: Betrieb }
derives-from:
  - { id: 52226340-af9e-47b4-9881-6d1820b6be2f, version: n2:5a3ae277a5f1163c, title: Missbrauch in Meldungen schnell entfernen }
based-on:
  - { id: adc026db-e348-4a0e-bf75-5882b5377db0, version: n2:22b0303ec030d854, title: "Langläufer-Meldungen zum Loipenzustand über PHP im Ordner abo/, sofort sichtbar" }
  - { id: 061819e1-52ed-491c-8e09-5c0ecb309d33, version: n2:22b0303ec030d854, title: E-Mail-Abo und Fehlermeldungen über ein kleines PHP-Skript am Webspace }
---

Das System muss Meldungen samt Freitext nach der eingestellten Dauer am Webspace löschen.
