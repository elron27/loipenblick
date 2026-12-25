# Allgäu: restliche Gebiete der Liste von loipen-allgaeu.de (Stand 30.11.2026)

> **Überholt am 25.12.2026:** Viele der hier „nicht anbindbar“ oder „nicht geprüft“ genannten Orte sind über andere Seiten angebunden (P71, P72, P95 bis P98). Aktueller Stand im Projektplan unter „Allgäu-Rest“.

Anlass: Stefan gab am 30.11. die Ortsliste von loipen-allgaeu.de und fragte, ob sich die dort genannten Quellen überall abrufen lassen. `loipen-allgaeu.de` selbst bleibt **keine Quelle** (robots-gesperrt, Sammeldienst; E-27, siehe [kontaktliste.md](kontaktliste.md) Abschnitt 4 und 5). Die Gebietsseiten dort wurden nicht abgerufen. Stattdessen wurden die Ortsseiten selbst geprüft.

Vorgehen: Die Cloud-Umgebung erreicht die Ortsseiten nicht; die Seiten kamen über den GitHub-Workflow „Schnappschuss“ (beachtet robots.txt, 5 s Abstand), Rohdaten unter `tests/fixtures/recherche-2026-11-30/`. Geprüft wurden die Startseiten von 30 Orten und 16 Langlauf-/Wintersportseiten. Orte, die nicht einzeln geprüft wurden, sind unten ausdrücklich so markiert. Die Beschreibung „kein Status“ gilt für die geprüften Seiten, nicht für jede Unterseite.

## Antwort auf „kannst du überall zugreifen?“

Nein, nicht überall, aber die Ortsseiten sind fast alle abrufbar (nur Kaufbeuren lief in ein Zeitlimit). Das Problem ist selten der Zugriff, sondern dass die meisten Orte **keinen Loipenstatus im HTML** haben: entweder nur Beschreibungen, ein PDF, eine Einbettung von Outdooractive oder ein Widget, das erst im Browser mit Schlüssel lädt. Daraus lässt sich nichts zuverlässig lesen.

## Ergebnis je Ort

| Ort(e) auf der Liste | Ergebnis | Grund / Quelle |
|---|---|---|
| Kempten, Durach (Kempten-Gruppe: Kempten, Betzigau) | **neu angebunden** (nur_test) | Seite der Stadt `kempten.de/loipen-531.html`: 6 Loipen mit „Tour ist gespurt: Ja/Nein“, Länge, Startpunkt; Betriebshof aktualisiert donnerstags |
| Leutkirch (mit Winterstetten, Friesenhofen, Herlazhofen/Urlau, Wuchzenhofen, Hofs/Ausnang, Engerazhofen) | **neu angebunden** (nur_test) | `leutkirch.de/.../Loipenbericht`: Tabelle je Ortsteil mit „gespurt am“ und Zustand, 26 Loipen |
| Oberstdorf, Tiefenbach | vorhanden | PR #37 |
| Wertach | vorhanden | PR #37 |
| Isny / Maierhöfen | vorhanden | PR #37 |
| Pfronten | vorhanden | PR #37 |
| Füssen, Weißensee, Hopfen am See | vorhanden | PR #37 |
| Hörnerdörfer: Fischen, Bolsterlang, Obermaiselstein, Ofterschwang, Balderschwang | vorhanden | PR #37 (Intermaps) |
| Kleinwalsertal | vorhanden | PR #37 |
| Tannheimer Tal, Unterjoch (Tirol) | vorhanden (Tannheimer Tal, tourinfra) | früher; Unterjoch/Oberjoch gehören zu Bad Hindelang (Bayern), siehe unten |
| Oberstaufen | nicht anbindbar | Loipenstatus nur als Bergsportbericht-Widget (OYA media, lädt im Browser); Seite hat sonst nur Beschreibungen |
| Alpsee-Grünten: Immenstadt, Sonthofen, Rettenberg/Kranzegg, Missen-Wilhams, Diepolz/Knottenried, Alpsee | nicht anbindbar | `alpsee-gruenten.de/wintersportbericht` bettet den Bericht von OYA media ein, erst nach Klick auf „Akzeptieren“ |
| Bad Hindelang, Hinterstein, Oberjoch, Unterjoch | nicht anbindbar | eo-POI-Widget mit Schlüssel / PDF (Befund vom 20.11.) |
| Scheidegg | nicht anbindbar | eo-POI-Widget mit Schlüssel (Befund vom 20.11.) |
| allgaeu.de (Allgäu GmbH, Schneebericht) | nicht anbindbar | Sammelbericht über OYA/eo-Widget |
| Schwangau | nicht anbindbar | „Aktueller Loipenbericht“ ist ein green-solutions-Wintermanager-Widget (`gs_wintermanager`, Gebiet 326) mit Schlüssel im Seitentext; Schlüssel nicht nutzen. Möglich: Schwangau fragen, wie beim Chiemgau (green-solutions) |
| Nesselwang, Allgäuer Seenland, Oy-Mittelberg | nicht anbindbar | eo-Widget (eberl online), Status nur im Browser |
| Halblech/Buching-Trauchgau, Buchloe | nicht anbindbar | Status nur als Freitext der Gemeinde („wird dieses Jahr nicht mehr gespurt“, „am 19.02.2026 präpariert“), nicht maschinenlesbar |
| Lindenberg | kein Status | nur PDF-Loipenkarte, Startseite ohne Loipenbericht |
| Wangen, Kisslegg, Weiler-Simmerberg, Buchenberg, Wiggensbach, Weitnau, Seeg, Marktoberdorf, Ottobeuren, Bad Wörishofen, Heimenkirch, Oberthingau, Sulzberg (A) | kein Status gefunden | Beschreibung oder Outdooractive-Einbettung der Loipen, kein Statusbericht auf Start- und Langlaufseite (Wangen: nur Text; Sulzberg: nur Gemeindestartseite) |
| Kaufbeuren | nicht geprüft | Abruf lief in ein Zeitlimit |
| Altusried, Dietmannsried, Waltenhofen, Ronsberg, Stiefenhofen, Oberreute, Argenbühl, Stötten, Aitrang, Markt Oberdorf (Ortsteile), Unterthingau, Görisried, Wald/Lengenwang, Rieden, Lechbruck, Eisenberg, Roßhaupten, Ettringen, Bad Grönenbach, Ottobeuren-Umland | nicht einzeln geprüft | meist Kleinstgemeinden ohne eigene Statusseite; Lechbruck `winter-sport.html` gibt es nicht (404) |

## Was angebunden wurde

- `kempten` (Adapter `KemptenAdapter`) und `leutkirch` (Adapter `LeutkirchAdapter`) in `loipen/adapters/allgaeu_stadt.py`, beide `art: ortsseite`, `rang: 2`, `erlaubnis: nur_test`. robots.txt beider Hosts sperrt nur SEO-Bots. Nutzungsbedingungen/Impressum wurden nicht auf eine Freigabe zur Datenübernahme geprüft und die Städte nicht angefragt; vor dem Livegang gilt die Beleg-Pflicht B31 wie bei allen anderen Ortsseiten.
- Neue Gebiete `kempten` (Region Oberallgäu, DWD 02559) und `leutkirch` (Württembergisches Allgäu, Wetter wie Isny, weil die Station Leutkirch seit 2006 stillgelegt ist).
- Schnappschuss ist von Saisonbeginn: bei Kempten alle 6 Loipen „nicht gespurt“, bei Leutkirch die Spalten „gespurt am“/„Zustand“ leer. Leere Spalten gelten als geschlossen (Annahme; sobald die ersten Daten eingetragen sind, einen neuen Schnappschuss machen und die Zuordnung prüfen, zuerst Test).

## Offen

- Eine ausdrückliche Freigabe oder Anfrage bei Kempten und Leutkirch (Stefan entscheidet; Regel: kein Nachfassen).
- Wenn mehr Orte gewünscht sind, ist der einzige größere Hebel eine Anfrage bei **OYA media / Alpsee-Grünten / Bad Hindelang / Oberstaufen**, ob der Statusbericht als Liste zur Verfügung steht, und bei **Schwangau/Nesselwang** (green-solutions bzw. eberl online). Ohne Zustimmung nicht anbindbar.
- ReqSeq: Die Tests laufen unter P38 (AK 3 und 4). Die Texte von P38 und E-27 nennen Kempten und Leutkirch noch nicht; das geht nur mit ReqSeq auf Stefans PC (Hashes).
