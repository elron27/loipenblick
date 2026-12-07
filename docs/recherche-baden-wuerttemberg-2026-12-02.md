# Recherche Baden-Württemberg (2.12.2026)

Auftrag (Stefan, 2.12.2026): alle Loipen in Baden-Württemberg und Bayern finden, Lücken in den Loipendaten schließen, Status mit Zahlen. Dieses Dokument behandelt Baden-Württemberg (BW). Bayern und die OSM-Zählung beider Länder macht der Bayern-Thread (`scripts/osm_inventur.py`, Branch `claude/project-thread-8mf5a0`); hier wird das nicht doppelt gebaut.

Grenze dieser Recherche: Die Cloud-Sitzung erreicht die Quellen nicht direkt. Alle Angaben unten stammen aus Seitenzusammenfassungen (WebSearch, web-fetch), **nicht aus echten HTML-Schnappschüssen**. Ein Parser darf darauf nicht gebaut werden (CLAUDE.md Regel 10). Die Schnappschüsse stehen als Runde 33 in `scripts/schnappschuss.txt`.

## 1. Blindspot-Pass (was, warum, ein Satz)

| Blindspot | Warum wichtig | Ein Satz |
|---|---|---|
| Es gibt in BW **kein einheitliches Loipenportal** wie tourinfra in Bayern (alle BW-Kürzel `schwarzwald`, `hochschwarzwald`, `schwaebische-alb` liefern 404). | Wir können nicht eine Quelle anbinden, sondern brauchen eine je Gebiet. | BW besteht aus vielen kleinen Betreibern (Fördervereine, Gemeinden, Liftbetreiber), jeder mit eigener Seite. |
| Die großen Tourismusseiten (schwarzwald-tourismus.info, hochschwarzwald.de) zeigen Loipen als Liste mit Länge und Schwierigkeit, aber **keinen Zustand**. | Ohne Zustand ist es nur ein Verzeichnis. | Stammdaten sind leicht zu haben, der Status liegt bei den Ortsbetreibern. |
| Der Zustand kommt oft über **Outdooractive** (Belchen, Baiersbronn nennen es im Impressum) oder **Intermaps** (Feldberg verweist auf winter.intermaps.com). | Outdooractive nur mit Vertrag, Intermaps ist nach E-15/P17 ausgeschlossen. | Ein Teil des Südschwarzwalds ist rechtlich und technisch nicht anbindbar, solange kein Betreiber zustimmt. |
| Es ist Anfang Dezember: fast alles ist „nicht gespurt“ oder „geschlossen“. | Ein Parser lässt sich nur an echten Zuständen prüfen, nicht an „alles zu“. | Zweiter Schnappschuss mit echten Zuständen im Januar nötig (wie P18, Backlog 1). |
| Die Alb liegt auf **Sphäre-Online** (Verlag, robots.txt nicht lesbar) und auf Gemeindeseiten ohne Statusliste. | Dort ist die einzige strukturierte Liste ein WordPress-Beitrag eines Verlags. | Für die Alb braucht es Erlaubnis oder Handangaben, kein Selbstläufer. |
| Odenwald, Hohenlohe, Bodensee-Hinterland: **nichts** in den gelesenen Quellen. | Vermutlich keine regelmäßigen Loipen (zu niedrig). | Erst die OSM-Inventur zeigt, ob dort überhaupt `piste:type=nordic` existiert. |

## 2. Gefundene Quellen (Befunde, ungeprüft gegen echtes HTML)

| Quelle | Gebiet | Inhalt | Zustand? | robots / Bedingungen | Eignung |
|---|---|---|---|---|---|
| loipenportal.de/nordschwarzwald (Stiftung Sicherheit im Skisport / DSV) | Nordschwarzwald | ca. 60 Einträge: Kniebis 11, Obertal-Buhlbach 9, Bad Peterstal-Griesbach 14, Baiersbronn/Seebach 9, Forbach 8, Unterstmatt 7, Skifernwanderweg 2; Name, Ort, Länge, Höhenmeter | ja, mit Stand (1.12.26: 14 geschlossen, 46 „unbekannt“) | robots.txt nicht abrufbar, Impressum ohne Aussage zu automatischer Nutzung; Kontakt info@stiftung.ski | **beste BW-Quelle**, Erlaubnis anfragen |
| freudenstadt-loipen.de (Loipenförderverein Freudenstadt) | Kniebis/Freudenstadt | 12 Loipen, 73,6 km, Zustand, „zuletzt präpariert“, Technik, Stand 29.11.2026 | ja | robots nicht geprüft; Kontakt info@freudenstadt-loipen.de | sehr gut, überschneidet sich mit Loipenportal (Dubletten) |
| biosphaere-alb.com `?p=914` (Sphäre-Online) | Schwäbische Alb (Westerheim, Laichingen, Römerstein, Hohenstein, Münsingen/Mehrstetten, Grabenstetten, Wiesensteig, St. Johann, Blaubeuren) | Liste je Loipe: Spur ja/nein, Schnee cm, Stand 28.11.2026 | ja | robots.txt 4xx; Kontakt info@biosphaere-alb.com | gut, Erlaubnis anfragen |
| hochschwarzwald.de `/planen-buchen/touren-finden/langlauf-loipen` | Hochschwarzwald | 139 Loipen (Seiten 1–12), Länge, Schwierigkeit, Dauer, Höhenmeter | nein (Schneebericht per Skript, Datenquelle unbekannt) | robots erlaubt Langlauf-Pfade | Stammdaten ja, Zustand offen |
| schwarzwald-tourismus.info `/langlauf/alle-loipen` | ganzer Schwarzwald | „mehr als 2000 km“, Übersicht per JavaScript (`#/article`) | nein | robots erlaubt `/erleben/` | nur über Browser/Outdooractive, nicht anbindbar |
| feldberg-erlebnis.de (Feldbergbahnen GmbH) | Feldberg | Schneebericht für Lifte, Loipen per Intermaps-Pistenplan | nein im HTML | robots `Disallow: /neos/` | über Intermaps, nicht anbindbar |
| schwarzwaldregion-belchen.de | Belchen | Schneebericht, Outdooractive-Technik | per JS | robots `/data/` gesperrt | nicht anbindbar ohne Betreiber |
| baiersbronn.de `/wintersportbericht` | Baiersbronn | TYPO3 + Outdooractive | per JS | robots ok | über Loipenportal Nordschwarzwald schon abgedeckt |
| Westerheim (westerheim.de) | Westerheim | Alb-Bad-Loipe ca. 10 km, Schertelshöhlen-Loipe ca. 13 km, Halde 14 + 3,5 km; nur Satz „derzeit nicht gespurt“ | nein (Telefonansage 07333/6039) | robots ok für Freizeitseiten | Handloipen |
| Leutkirch / Isny | Württ. Allgäu | siehe PR #76, Isny schon angebunden | ja | – | läuft über den Allgäu-Thread |
| ADAC Nordbaden Wintersportbericht | Nord- und Südschwarzwald | Loipen mit Längen (Auswahl) | Stand 13.4.2026, nur Frühjahr | – | nur als Gegenprobe der Namen |
| bergfex BW | alle | Verzeichnis | ja | robots sperrt | nicht anbinden (E-15) |

## 3. Zahlen (Stand 2.12.2026)

| Kennzahl | Wert | Quelle |
|---|---|---|
| Gebiete in BW im Bestand | 1 (Württembergisches Allgäu: Isny, Leutkirch in PR #76 offen) | `config/gebiete.yaml` |
| BW-Loipen angebunden | Isny-Bericht (Zahl je Lauf), sonst 0 | `config/sources.yaml` |
| Loipen laut Tourismusseiten | ca. 140 (Hochschwarzwald, Doppelungen mit Nordschwarzwald unklar) + ca. 60 (Loipenportal) + 12 (Freudenstadt, überlappend) + ca. 40 (Alb) + 145 km um Leutkirch | Abschnitt 2 |
| Mit Zustand je Loipe lesbar | Nordschwarzwald (ca. 60), Alb (ca. 35), Leutkirch/Isny; **nicht** Hochschwarzwald, Feldberg, Belchen | Abschnitt 2 |
| Vollständige Zählung | offen, kommt aus der OSM-Inventur des Bayern-Threads | – |

## 4. Empfehlung (Reihenfolge)

1. **Nordschwarzwald** über loipenportal.de und freudenstadt-loipen.de: strukturierte Listen mit Zustand und Stand, Dubletten zwischen beiden (Zollstock, Kniebis-Spur). Zuerst nur Testseite (`nur_test`, B27), Erlaubnis-Mail an Stiftung Sicherheit im Skisport und Loipenförderverein Freudenstadt.
2. **Schwäbische Alb** über Sphäre-Online: Erlaubnis anfragen, bis dahin `nur_test`.
3. **Hochschwarzwald/Feldberg/Belchen/Bernau/Todtnau**: Stammdaten aus hochschwarzwald.de (139 Loipen) als `stammdaten`-Quelle ohne Zustand; für den Zustand die Betreiber ansprechen (Feldbergbahnen, Schwarzwaldregion Belchen, Hochschwarzwald Tourismus), ob sie eine Statusliste ohne Intermaps/Outdooractive liefern.
4. **Odenwald, Hohenlohe, Bodensee-Hinterland**: erst die OSM-Inventur abwarten.

Alle drei Anbindungen brauchen echte HTML-Schnappschüsse (Runde 33) und einen zweiten Satz im Januar mit echten Zuständen. Parser = Opus 5.5, high (AGENT.md); diese Recherche lief auf Sonnet 5.5, die Parser-Arbeit sollte ein Opus-Thread machen.
