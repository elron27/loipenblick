---
id: ac0080b3-2466-4419-8fde-4cb60be952eb
type: system-requirement
status: draft
title: Geschlossen und unbekannt auf Karte und Talprofil unterscheidbar
kennung: U50
prio: soll
umfang: ausbau1
rationale: "Impeccable-Prüfung vom 25.11.2026, Vorschlag 2 und Markergröße; von Stefan am 28.11.2026 freigegeben."
requirement-type: functional
acceptance-criteria:
  - Auf Karte und Talprofil sind geschlossen und ohne Angabe (hell, gestrichelter Rand, Fragezeichen) in Farbe und Form verschieden. Geschlossen ist überall (Legende, Karte, Liste, Talprofil) Schiefergrau (#56626d), auf der Karte mit hellem Kreuz und hellem Rand, damit es in hellem und dunklem Modus lesbar bleibt; die Talprofil-Köpfe tragen keine Zeichen (Stefan 29.11. und 21.12.2026). Die Nadel eines Gebiets zeigt den besten Zustand seiner Loipen (offen vor eingeschränkt vor geschlossen); „ohne Angabe“ zählt nicht gegen geschlossen und steht nur, wenn alle Loipen ohne Angabe sind (Stefan 21.12.2026).
  - Die Karte hat eine Legende mit allen vier Zuständen, das Talprofil eine mit den Zuständen, die dort vorkommen.
  - Jeder Kartenmarker hat eine Tippfläche von mindestens 44 × 44 px, auf Handy und Desktop.
  - Der Hinweis unten auf der Karte lässt sich mit einem Schließen-Knopf (mindestens 44 × 44 px) wegmachen; das Schließen wird im Browser gemerkt, die Karte nutzt den Platz, der Weg zu den Loipen ohne Standort bleibt (Issue #97).
  - Die Legende der Karte ist ein Zustandsfilter, jeder Eintrag ist ein Schalter (mindestens 44 × 44 px, aria-pressed, ausgeschaltet leer und durchgestrichen), er blendet Marker, Bündel und Strecken dieses Zustands aus oder ein; sind alle aus, erscheint ein Hinweis mit Weg zurück. Der Filter bleibt beim Wechsel der Ansicht erhalten, ein Neuladen setzt ihn zurück. Die Legende im Talprofil bleibt reine Anzeige (Issue #98).
  - Die Auswahl einer Loipe auf der Karte lässt sich schließen, per Knopf (mindestens 44 × 44 px), Escape oder Tippen auf die freie Karte; der Fokus geht zurück an den Marker oder die Karte (Issue #99).
packages:
  - { id: 7b29aa02-4a82-499c-9654-8d13c0c2d64c, version: n2:22b0303ec030d854, title: Oberfläche }
derives-from:
  - { id: 21549a25-7de6-45a5-9fb3-19a1873e2bb4, version: n2:c59908d64ea67dab, title: Überblick über die Lage in der Region }
---

Das System soll den Zustand einer Loipe auf Karte und Talprofil nicht nur über die Farbe zeigen, sondern auch über ein Zeichen, damit geschlossene und unbekannte Loipen auch bei Farbschwäche und in der Sonne unterscheidbar sind.
