---
id: 0f33d857-c900-4e30-89b2-5cbe8a6eaf85
type: system-requirement
status: draft
title: "Loipengebiete in Oberösterreich anbinden"
kennung: P82
prio: soll
umfang: ausbau1
rationale: "Oberösterreich fehlte ganz. Stefan 18.12.2026: anbinden. oberoesterreich.at zeigt je Loipengebiet einen Loipenbericht und welche Loipen in Betrieb sind. robots.txt sperrt */poi/detail/, nach dem Wortlaut nicht /oesterreich-poi/detail/ (Grenzfall, von Stefan entschieden); Erlaubnis steht aus; Stefan entschied am 24.12.2026, sie trotzdem öffentlich zu zeigen."
requirement-type: functional
acceptance-criteria:
  - "Das System liest je Loipengebiet den Loipenbericht (Bericht vom, Loipen in Betrieb, Schneehöhe) und die Loipenliste. Das Schild „in Betrieb“ heißt offen, wenn der Bericht höchstens 7 Tage alt ist, sonst unbekannt; Schneehöhe und Kilometer älterer Berichte werden nicht übernommen; mit Bericht aus diesem Winter sind die übrigen Loipen geschlossen."
  - "„Loipen in Betrieb: nein“ ohne „Bericht vom“ heißt geschlossen ohne Datum (Stefan 31.12.2026; bei Schnee gilt D19, Kriterium 15). „ja“ ohne „Bericht vom“ bleibt unbekannt. Widersprechen sich Schild und Bericht oder fehlt bei „ja“ jedes Schild (mehr als eine Loipe), bleibt er ebenfalls unbekannt."
  - "Der Böhmerwald (Schöneben und Grünwald-Oberhaag) erscheint mit einzelnen Loipen statt als OSM-Netz (25.12.2026). Ein Gebiet ohne Loipenliste (in der Konfiguration markiert) erscheint als eine Zeile für das Loipennetz; fehlt die Liste unerwartet, gibt es eine Warnung. Eine Loipe in zwei Gebieten erscheint einmal, mit der Meldung, die mehr weiß."
  - "Länge, Schwierigkeit, Technik und Start kommen aus config/oberoesterreich-loipen.yaml (scripts/oberoesterreich_loipen.py), ohne Beschreibungen, Bilder und Strecken."
  - "Fällt ein Gebiet aus, laufen die anderen weiter; der Lauf gilt als unvollständig, und nur die Loipen des ausgefallenen Gebiets behalten ihren letzten Zustand. Die Quelle hat erlaubnis ausstehend (öffentlich mit Quellenhinweis, Stefan 24.12.2026) und offen_beleg pflicht und steht in der Kontaktliste."
packages:
  - { id: aecf250b-eb6d-41e6-9041-3ce5eb9763a3, version: n2:22b0303ec030d854, title: Datenerfassung }
derives-from:
  - { id: 93a6a006-58bf-4a79-b4f1-bc1b6d91988f, version: n2:6ca5edb7fee77c7d, title: Loipen überall abdecken }
based-on:
  - { id: a2715ad5-85dd-40c4-a964-8148c8fe3659, version: n2:cd357b270c742bf5, title: "Quellen ohne Zustimmung erst testen, dann mit Vorführung fragen" }
---

Das System soll die Loipengebiete von oberoesterreich.at mit Loipenbericht und Zustand je Loipe lesen, damit Pyhrn-Priel, Salzkammergut und Mühlviertel auf der Seite erscheinen.
