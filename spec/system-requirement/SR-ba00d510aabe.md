---
id: aa6ad77b-0ccf-4b68-abd5-ba00d510aabe
type: system-requirement
status: draft
title: Parkinfo je Gebiet ohne festen Parkplatz
kennung: D26
prio: soll
umfang: details
rationale: "Handrecherche vom 28.11.2026: Manche Orte nennen Parkregeln nur für das ganze Tal (Tannheimer Tal Ticket 5 € per App, Nachtparkverbot; Mautstraße ins Rohrmoostal), ohne einzelnen Parkplatz mit Lage. Parkplätze ohne Koordinate werden nicht gezeigt. Stefan hat am 29.11.2026 zugestimmt, solche Angaben anzuzeigen."
requirement-type: functional
acceptance-criteria:
  - Ein Gebiet kann in config/gebiete.yaml eine Parkinfo für das ganze Gebiet tragen (Text, URL, Prüfdatum), ohne Lage; fehlt sie, erscheint nichts.
  - Die Gebietsseite und die Loipenseite zeigen die Parkinfo unter Anreise mit Link zur Quelle; auf der Gebietsseite ersetzt sie den Hinweis „Parkplätze noch nicht erfasst“.
  - Die Saisonprüfung (B32) legt die Parkinfo wie Gebühr und Parkplätze zur Prüfung vor.
packages:
  - { id: 1554c39a-9747-4c4a-b1a2-2d04b1153c7d, version: n2:22b0303ec030d854, title: Datenmodell }
derives-from:
  - { id: db78e0b8-511a-4848-b88e-3ec9fe9d3892, version: n2:9cbef3ba9b12eee5, title: "Anreise planen: Parkplatz und Gebühr" }
---

Das System soll je Gebiet eine von Hand gepflegte Parkinfo ohne festen Parkplatz führen (z. B. ein Parkticket für das ganze Tal oder eine Mautzufahrt), mit Quell-URL und Prüfdatum, und sie unter Anreise auf der Gebiets- und Loipenseite zeigen.
