---
id: 8a6132ba-c4d4-420d-a53c-3fce3a105af3
type: system-requirement
status: draft
title: Push an Stefan mit Löschlink
kennung: M5
prio: muss
umfang: meldungen
rationale: "E-46: nachträgliche Moderation; Haftung entfällt nur bei unverzüglichem Entfernen ab Kenntnis (DSA Art. 6)."
requirement-type: functional
acceptance-criteria:
  - Der Webspace schickt bei jeder gespeicherten Meldung sofort einen Push mit Loipe, Auswahlen und Text, an Stefans Betriebsthema bei ntfy und an seine Geräte (M13), solange er den jeweiligen Weg nicht abgeschaltet hat.
  - Der Push über ntfy enthält einen Löschlink, der mit einem geheimen Schlüssel signiert ist und nur diese eine Meldung entfernt; ein veränderter Link wird abgelehnt.
  - Der Löschlink zeigt beim Öffnen nur einen Knopf „Meldung entfernen“, erst dessen Bestätigung löscht (Schutz vor Linkvorschau und Virenscanner).
  - Kommt der Push vom Webspace nicht an, meldet das NAS die Meldung beim nächsten Lauf über die Warteschlange.
  - Eine entfernte Meldung ist für alle Besucher sofort verschwunden.
packages:
  - { id: a6f1d0bb-483a-4c7c-be9b-7d3af3799ea7, version: n2:22b0303ec030d854, title: Benachrichtigung }
derives-from:
  - { id: 52226340-af9e-47b4-9881-6d1820b6be2f, version: n2:5a3ae277a5f1163c, title: Missbrauch in Meldungen schnell entfernen }
based-on:
  - { id: adc026db-e348-4a0e-bf75-5882b5377db0, version: n2:22b0303ec030d854, title: "Langläufer-Meldungen zum Loipenzustand über PHP im Ordner abo/, sofort sichtbar" }
  - { id: 061819e1-52ed-491c-8e09-5c0ecb309d33, version: n2:22b0303ec030d854, title: E-Mail-Abo und Fehlermeldungen über ein kleines PHP-Skript am Webspace }
  - { id: 107aed40-6fc9-4b14-8fe1-cfa1e7423f76, version: n2:36a0172651ed4446, title: "Betreiber-Bereich in der App mit einer Anmeldung, Push direkt vom Webspace" }
---

Das System muss Stefan jede neue Meldung als Push schicken, mit einem Link, der die Meldung entfernt.
