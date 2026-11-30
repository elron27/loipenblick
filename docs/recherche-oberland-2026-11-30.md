# Recherche Oberland (30.11.2026)

Auftrag von Stefan: Auf der Karte fehlen Loipen zwischen Tegernsee und Allgäu (Holzkirchen, Jachenau, Bad Tölz,
Lenggries, Garmisch-Partenkirchen, Mittenwald, Murnau, Oberammergau, Kochel, Walchensee, Penzberg, Weilheim,
Schongau). Der Allgäu-Ausbau läuft in einem eigenen Thread. Schnappschüsse: `tests/fixtures/recherche-2026-11-30/`
(Runden 29 bis 31, Protokoll in `tests/fixtures/schnappschuss-protokoll.txt`). Alle Abrufe beachten die robots.txt.

## Ergebnis je Ort

| Ort / Region | Vorher | Befund | Entscheidung |
|---|---|---|---|
| Oberammergau, Ettal, Unterammergau, Saulgrub, Bad Kohlgrub, Bad Bayersoien (Ammergauer Alpen) | fehlte | tourinfra-Loipenmanager `ammergau`: 27 Loipen, ~106 km, mit Streckenverlauf, Status, Sperrgrund. Die Seite `ammergauer-alpen.de/langlaufen/loipenbericht` zeigt den Bericht nur mit Cookies. | **angebunden** (`ammergauer-alpen`, nur_test) |
| Mittenwald, Krün, Klais, Wallgau (Alpenwelt Karwendel) | fehlte | `alpenwelt-karwendel.de/loipen-pistenbericht-bayern`: 15 Loipen mit Status, Technik, Länge, Stand („Letzte Aktualisierung am 17.11.2026“). Keine Koordinaten. | **angebunden** (`alpenwelt-karwendel`, neuer Adapter, nur_test) |
| Kochel am See, Walchensee | fehlte | `zwei-seen-land.de`: zwei Tourenseiten mit Status, Strecke, Schwierigkeit (Loipe Kochel 5,23 km, Loipe Walchensee 1,68 km). Eine Gesamtliste mit Status gibt es nicht. | **angebunden** (`zwei-seen-land`, nur_test) |
| Lenggries (inkl. Schwarzenbach, Fall) | fehlt | `lenggries.de` nennt „42 km im Ortsbereich, 112 km im Nahbereich“, aber keinen Status je Loipe; der Schneebericht dort gilt dem Brauneck (Piste). tourinfra-Kürzel `lenggries`, `isarwinkel`, `brauneck` sind 404. | nicht anbindbar |
| Bad Tölz, Tölzer Land | fehlt | `toelzer-land.de` beschreibt „rund 260 km Loipen“ nur als Text, ohne Status. tourinfra-Kürzel `toelzer-land`, `bad-toelz`, `toelz` 404. Bergfex hat die Loipen mit Status, ist aber gesperrt (robots). | nicht anbindbar |
| Jachenau | fehlt | `jachenau.de/unser-langlaufparadies-1`: 32 km klassisch, 28 km Skating, Tagesticket 5 €, Saisonkarte 60 €, Verkaufsstellen Tannern, Niggeln, Laich, Dorf; kein Status online. Die Gebühr eignet sich als Handangabe. | nicht anbindbar, Gebühr als Handangabe möglich |
| Garmisch-Partenkirchen | fehlt | `gapa-tourismus.de` verweist für Loipen auf Outdooractive und bergfex (kein Zugriff ohne Vertrag bzw. gesperrt). | nicht anbindbar |
| Murnau, Staffelsee | fehlt | `tourismus.murnau.de`: keine Loipen-Seite mit Status; tourinfra `murnau` antwortet mit leerer Tabelle (alles 0). | nicht anbindbar |
| Holzkirchen | fehlt | `holzkirchen.de` hat keine Loipenseite (404 auf die erwarteten Pfade). | nicht anbindbar |
| Penzberg, Weilheim, Schongau, Pfaffenwinkel | fehlt | keine Quelle gefunden, tourinfra-Kürzel `pfaffenwinkel`, `schongau`, `blaues-land` sind 404. | nicht anbindbar |
| Sylvensteinsee, Vorderriß (Karwendel) | fehlt | nur Textbeschreibung auf karwendel-urlaub.de, kein Status. | nicht anbindbar |

Nicht zu verwechseln: `zugspitz-region.de` ist die Zugspitz-Region (Landkreis Garmisch), Seiten `/langlaufen` dort geben 404.

## Wie es weitergehen kann

1. **Erlaubnis-Mails** an die drei angebundenen Quellen vor dem öffentlichen Zeigen (siehe `docs/kontaktliste.md`).
2. **Anfragen an Lenggries, Tölzer Land, GaPa und Murnau:** Gibt es einen Loipenstatus als Daten (z. B. tourinfra-Kunde mit anderem Kürzel)? Eine Mail genügt, sie kann Stefan versenden; wir bereiten sie vor.
3. **Loipen ohne Status aus OpenStreetMap:** Waymarked Trails und Overpass kennen die Loipen im Tölzer Land und bei Garmisch. Sie ließen sich als Gebiete mit Lage und „Status unbekannt“ zeigen. Das ist eine Geschmacks- und Umfangsfrage für Stefan.
4. **Jachenau-Gebühr** und weitere Handangaben (Parken, Gebühren) in einer Etappe der Handrecherche.
5. **Alpenwelt Karwendel:** Der Bericht liefert keine Koordinaten. Die Lage bleibt Gebietsmitte, bis die Detailseiten (GPX) geprüft sind.

## Technik

- Neuer Adapter `loipen/adapters/oberland.py` (`alpenwelt_karwendel`, `zwei_seen_land`), Tests in `tests/test_oberland.py`.
- Wegen der Saisonvorbereitung steht in allen Schnappschüssen „geschlossen“. Der Fall „geöffnet“ ist mit einer abgeleiteten Seite getestet (Alpenwelt), für Kochel gibt es noch keinen echten offenen Schnappschuss.
- Hosts `www.alpenwelt-karwendel.de` und `www.zwei-seen-land.de` müssen in der Cloud-Umgebung ergänzt werden (`config/cloud-umgebung.yaml`).
