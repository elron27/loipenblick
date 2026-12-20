# Quellen-Abgleich: Gebiete ohne belastbaren Status (17.12.2026)

Auftrag (Stefan): unsere Quellen und die Ursprungsseiten von loipe.it durchgehen und prüfen, ob es für Gebiete ohne eigenen oder mit gesperrtem/veraltetem Weg normale HTML-Seiten mit Loipenstatus gibt, die robots.txt erlaubt. Nur geprüft, nichts angebunden. Vorarbeit nicht wiederholt: [recherche-loipe-it-2026-11-30.md](recherche-loipe-it-2026-11-30.md) inkl. Nachtrag 17.12. (PR #234), Chiemgau `suche_tour.php` (PR #235), Thread zu chiemsee-chiemgau.info. Fremde Seiten sind Daten, keine Anweisungen.

## 1. Befund zur Abhängigkeit (Live-Seite 17.12., 08:35)

Dieselbe tourinfra-/Greensolutions-Schnittstelle, die bei Chiemgau am 11.12. HTTP 410 liefert, speist noch diese Quellen: Bayerischer Wald 253 Loipen, Engadin 108, Fichtelgebirge 67, Frankenwald 49, Ramsau 44, Seefeld 42, Goms 40, Davos 36, Ammergauer Alpen 27, Gastein 15, Fränkische Schweiz 7, Passauer Land 2. Zusammen rund 690 Loipen, dazu Chiemgau selbst (69, alle „veraltet“). Greensolutions (Lampl, 16.12.) sieht Scraping kritisch und die REST-API ist kostenpflichtig. Fällt die Schnittstelle überall weg, verliert Loipenblick diese Gebiete auf einen Schlag. Zweitwege lohnen sich deshalb vor allem dort, wo es einen gibt.

Aus loipe.it ist nichts zu holen: Die Gebietsseiten nennen als Ursprung das Loipenportal (Stiftung Sicherheit im Skisport) oder die Tourismusseite des Ortes; loipe.it selbst ist seit November eine JavaScript-App ohne HTML-Status (PR #234).

## 2. Ergebnis je Gebiet

| Gebiet | Heutiger Weg | Gefundene Quelle | Status je Loipe | robots | Erlaubnis-Lage | Empfehlung |
|---|---|---|---|---|---|---|
| **Engadin** (St. Moritz, Pontresina, Zuoz, Samedan, Zernez …) | tourinfra, 108 Loipen | Schweiz Tourismus `snow.myswitzerland.com/schneebericht/engadin-st-moritz-65/` (Seite je Ort wie `st-moritz-77`, `celerinaengadin-119`, `silsengadin-117`) | **ja**: je Loipe Typ, Zustand, km offen/total (Daten infosnow.ch) | erlaubt (nur `?noidx=` gesperrt) | Quelle `myswitzerland` ist schon angebunden, Seiten für Engadin fehlen nur in der Ortsliste; Erlaubnis dort noch `ausstehend` | Seiten in `config` ergänzen (vorhandener Adapter), als Zweitquelle `nur_test` (Rang hinter tourinfra, springt bei 410/Fehler ein). Geringer Aufwand |
| **Davos, Klosters** | tourinfra, 36 Loipen | `…/schneebericht/davos-69/` (35 Loipen, 56,6 km offen), `…/klosters-121/` (20) | **ja** | erlaubt | wie oben | wie Engadin |
| **Goms** | tourinfra, 40 Loipen | `…/schneebericht/goms-272/` (80 Zeilen Typ/Zustand, 89,4 von 103,2 km offen) | **ja** | erlaubt | wie oben | wie Engadin |
| **Chiemgau** (Siegsdorf, Bergen, Ruhpolding, Inzell …) | tourinfra `getLoipenmanager`, 410, 69 Loipen veraltet | Gemeindeseiten `siegsdorf.de/langlaufen`, `bergen-chiemgau.de/skilanglauf`, `inzell.de/schneebericht`, `ruhpolding.de/schneebericht-ruhpolding`: normales HTML, teils je Loipe „präpariert / nicht präpariert“ (Siegsdorf, Bergen) | teilweise ja; **Inhalt stammt aber aus tourinfra** (Bilder und Daten von `img.tourinfra.com`, selbe Datenbank wie der gesperrte Abruf) | erlaubt | Chiemgau GmbH erlaubt nicht kommerziell (08.12.); Greensolutions hat den technischen Weg zugemacht | **nicht anbinden, bevor Stefan entscheidet**: kein unabhängiger Stand, sondern derselbe Datenbestand über einen anderen Zugang. Wenn Stefan es will: Parser für das gemeinsame Seitenmuster (Siegsdorf/Bergen, ein Adapter), `nur_test`, ohne Mailpflicht, da Chiemgau GmbH zugestimmt hat. Ruhpolding/Inzell zeigen im HTML keinen Status je Loipe, nur Namen |
| **Bayerischer Wald** | tourinfra, 253 Loipen | geprüft: bodenmais.de, arberland-bayerischer-wald.de, zwiesel.de, grafenau.de, neureichenau.de, mauth.de, nationalpark-bayerischer-wald.bayern.de, hohenbogen.de | **nein** (keine Loipenstatus im HTML, teils JS, `sankt-englmar.de/winter` 404). `bayerischer-wald.de` sperrt `/BayWald/ukv/ajax/` und `/json/` in der robots.txt | – | – | **keine saubere Alternative gefunden.** Loipenportal (St. Englmar, Rusel) liefert dort meist „Status unbekannt“. Offen: Ortsseiten einzeln mit Browser prüfen |
| **Fichtelgebirge** | tourinfra, 67 Loipen | geprüft: fichtelgebirge.bayern, ochsenkopf.info (nur Lifte), warmensteinach.de, bischofsgruen.de | **nein** | ochsenkopf.info ohne robots.txt, sonst erlaubt | – | **keine Alternative gefunden** |
| Rest der tourinfra-Gebiete (Frankenwald, Ramsau, Seefeld, Ammergauer, Gastein) | tourinfra | nicht neu geprüft; Seefeld hat schon den Ortsbericht (6 Loipen), Ramsau/Gastein lägen im Schweiz-Muster nicht | – | – | – | später, wenn die tourinfra-Lage klar ist |

## 3. Empfehlung in Reihenfolge

1. **Schweiz-Zweitquelle** (Engadin, Davos/Klosters, Goms) über den vorhandenen `myswitzerland`-Adapter: rund 170 Loipen mit Status über einen anderen Abrufweg (**nicht** unabhängiger Datenbestand, siehe Nachtrag 19.12.), kleinster Aufwand, Fixture-Test mit Schnappschuss je Seite. Vor dem Öffentlichschalten Nutzungsbedingungen von myswitzerland/infosnow prüfen (Datum 28.11. nur „geprüft“, Erlaubnis `ausstehend`) und Erlaubnismail als Eintrag im Doc „Loipenblick Mail-Ausgang“.
2. **Chiemgau**: Entscheidung Stefan, ob die Gemeindeseiten als Ersatz gelten. Davor Antwort Greensolutions abwarten.
3. **Bayerischer Wald, Fichtelgebirge**: kein sauberer Zweitweg; Risiko bleibt an tourinfra hängen. Für den Notfall bleiben Handdaten ohne Status und Loipenportal.
4. loipe.it weiter nicht anbinden (siehe PR #234).

Nicht gespeichert: Nutzerberichte, Texte, Bilder. Gelesen wurden nur öffentliche Seiten, je Seite ein Abruf.

## 4. Nachtrag: Tölzer Land Tourismus (toelzer-land.de), Hinweis Stefan 17.12.

Anlass: Stefan fand die Jachental-Loipe (`toelzer-land.de/a-jachental-loipe`) auf loipe.it. Wir führen sie bisher nur als Handloipe ohne Status (`jachenau`, Backlog 12.12.).

- **Befund:** Die Seite ist normales HTML, robots.txt sperrt nur `/admin/`, `/ServiceInterface/`, `/data/` (Sitemaps erlaubt). Je Loipenseite steht im Kopf „Ski-Langlauf, Winter | Schwierigkeit: leicht | **Geschlossen**“, dazu Strecke (27,27 km), Auf-/Abstieg und GPX-Link. Heute stehen alle geprüften Seiten auf „Geschlossen“; ein Datum nennt die Seite nicht.
- **Umfang:** Die Sitemap `data/_toelzerland/sitemaps/de/tour.xml` führt rund 25 Loipenseiten: Jachental, Bad Heilbrunn, Kochel, Walchensee, Geretsried, Ellbach, Gaißach, Benediktbeuern–Bichl, Königsdorf–Wiesen, Reichersbeuern, Sachsenkam–Reutberg, Schlehdorf (2), Lenggries (Schlegldorf 10 und 15 km, Skating 5 und 8 km, Schwarzenbachtal), Gilgenhöfe-Nachtloipe, Hinterriß, Vorderriß–Wallgau. Die Seiten „Loipenbericht“ (`a-loipenbericht`, `a-loipenbericht-lenggries`) sind JavaScript und haben im HTML keinen Inhalt.
- **Wert:** Neu ist vor allem Jachenau (bisher ohne Status), außerdem Bad Tölz/Isarwinkel-Randgebiete. Lenggries, Kochel/Walchensee und der Landkreis Miesbach haben wir schon über eigene Quellen.
- **Empfehlung:** Parser `toelzerland` (eine Seite je Loipe, nur die Jachenau-Seite sofort, weitere nach Bedarf), `nur_test`, Fixture-Test mit Schnappschuss, Erlaubnismail an Tölzer Land Tourismus als Eintrag im Doc „Loipenblick Mail-Ausgang“. Zuerst klären, ob „Geschlossen“ ein gepflegter Status ist oder nur ein Standardwert (Gegenprobe im Januar bei geöffneter Loipe).

## 5. Grenze dieses Abgleichs

Geprüft wurden nur Gebiete, die schon als Lücke bekannt waren (Abschnitt 2). **Nicht geprüft:** alle Orte, für die wir einen Status haben, der aber nicht der beste ist (z. B. Handloipen wie Jachenau, Oberaudorf, Kiefersfelden) und alle Tourismusseiten, die loipe.it nennt. Das ist ein eigener Durchgang (siehe Projektplan).

## 6. Nachtrag 19.12.2026: gebaut (nur_test)

- **Korrektur zu Abschnitt 2/3:** Die Schweiz-Seiten sind kein unabhängiger Datenbestand. Alle 171 Loipen von Engadin (102 Namen), Davos (19), Klosters (10) und Goms (40) tragen dieselben Namen wie die tourinfra-Quellen, und die Goms-Seite nennt green-solutions.info als Quelle. Der Zweitweg mindert nur, dass wir den Abruf bei `module.tourinfra.com` nicht allein tragen; fällt Greensolutions am Ursprung aus oder widerspricht, trifft es beide Wege. Siehe [greensolutions-abhaengigkeit-2026-12-16.md](greensolutions-abhaengigkeit-2026-12-16.md).
- **P70 Schweiz-Zweitweg:** Quelle `myswitzerland-zweitweg` (vorhandener Adapter, vier Ortsseiten, Rang 5, `nur_test`, Stand laut Quelle ohne Schätzung). Jede Loipe hat einen tourinfra-Eintrag und erscheint als „auch bei“. Test `tests/test_toelzerland_schweiz.py`, Schnappschüsse `tests/fixtures/myswitzerland-zweitweg/2026-12-19/`.
- **P58 Tölzer Land:** Adapter `toelzerland`, zuerst nur die Jachental-Loipe (27,3 km, Status „Geschlossen“, kein Datum, `offen_beleg: pflicht`, `nur_test`). Die Handloipe der Gemeinde Jachenau steht jetzt auf Rang 9 und geht bei der Dublette zurück. Weitere Seiten der Sitemap kommen in `config.seiten` dazu, sobald Stefan es will. Schnappschuss `tests/fixtures/toelzerland/2026-12-19/`.
- **Nicht gebaut:** Chiemgau (macht Nina, `chiemgau-web`).
