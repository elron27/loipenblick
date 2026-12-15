# BayernCloud Tourismus: Auswertung der Doku und angepasste Mail (15.12.2026)

Quelle: fünf von Stefan am 15.12. von Hand im Browser gespeicherte Seiten von data.bayerncloud.digital/docs (API, Anbindung von Systemen, Datenpflegestrategie, Datenqualität, KI-Beschreibungstexte). Der Leitfaden-PDF (23 MB) wurde nicht ausgewertet. Es gab keinen Abruf der Seite (robots.txt sperrt Automaten).

## Befund

- **API** `https://data.bayerncloud.digital/api/v4/endpoints/`, OpenAPI 3.0 (`BayernCloud_API_Documentation_v3.yaml`), Version 1.0.11, Apache 2.0. Endpunkte (alle GET, JSON, schema.org): `list_poi`, `list_tour`, `list_tracks`, `list_nature`, `list_attractions`, `list_events`, `list_current_events`, `list_occupancy` (Parkplatz-Auslastung als Zeitreihe), `list_accommodation(s)`, `list_gastronomy`, `list_food`, `list_retail`, `list_mobility`. Die Doku nennt nur einen Auszug; neue Endpunkte lassen sich dynamisch konfigurieren (Anfrage an die BayTM).
- **Loipen:** kein eigener Loipen- oder Wintersport-Endpunkt in der Doku. Loipen wären `Tour`/`Trail` (`list_tour`, `list_tracks`): Name, Beschreibung, Start (`location`), Verlauf (`geo.line`, MultiLineString Z), Länge (`dc:length`, Meter), Dauer, Höhenmeter, Höhe min/max, Klassifikation (`dc:classification`). **Kein Feld für Zustand, Gespurt oder Stand der Präparierung.** Das Wintersportwidget steht im Menü, die Seite dazu liegt nicht vor.
- **Echtzeit:** nur Auslastung von Parkplätzen und Attraktionen (über 180 Objekte, Push-API, offene Lizenz): Kapazität, belegt, Rate. Das könnte für Parkplätze nützlich sein, nicht für Loipenstatus.
- **Zugang:** Anmeldung/Registrierung nötig („BCT Login“, in der API-Doku „Authorize“ und „Registration“, Antworten 401 bei fehlendem Token, 403 bei fehlenden Rechten). Nähere Angaben zu Token, Kosten und Abrufgrenzen stehen in den gespeicherten Seiten nicht. Für Datensammlungen braucht man laut „Anbindung von Systemen“ ein Benutzerkonto.
- **Lizenz:** jeder Datensatz trägt `copyrightNotice` „CC BY 4.0 Bayern Tourismus Marketing GmbH“ und `sdLicense` CC BY 4.0. Das gilt für offene (Open-Data-)Datensätze; Lieferanten müssen Texte und Bilder CC-lizenzieren. CC BY 4.0 erlaubt auch kommerzielle Nutzung mit Namensnennung. Daten ohne Open-Data-Lizenz liefert ein Lieferant nur unter dem Datenlizenzvertrag der BayTM, nicht zur freien Weitergabe.
- **Regionen:** keine Liste in der Doku. Angebunden sind DMS-Systeme (u. a. **tourinfra/GreenSolutions**, OYA Media, deskline/Feratel, toubiz, Infomax, destination.one). Die Daten kommen also aus denselben Systemen wie unsere vorhandenen Quellen. Tägliche Aktualisierung („täglicher Import“).

## Folgerung

- Mit der BayernCloud lässt sich **Stammdaten-Ergänzung** (Verlauf, Länge, Höhe, Start) für Bayern anbinden, soweit Loipen als Tour/Track gepflegt sind und CC BY 4.0 haben. Für den **Loipenstatus** liefert die Doku nichts; dafür bleiben die DMS-Quellen (tourinfra usw.).
- Fehlt: Kontozugang, Nachweis, ob Loipen überhaupt enthalten sind, Abrufgrenzen, Winterstatus-Feld. Erst nach Konto (Stefan legt es an, Zugangsdaten nie in den Chat) und Probeabruf entscheiden.

## Mail-Entwurf: Anpassung nötig?

Ja, leicht. Frage 2 ist teils beantwortet (CC BY 4.0), und die Doku zeigt, dass es keinen Zustandswert gibt. Entwurf im Postfach ist noch alt (Anymail-Tageslimit 15/15 ausgeschöpft, Reset 16.12. 00:00 UTC). Ersatztext für den Entwurf `bayerncloud@bayern.info`:

```
Guten Tag,

ich betreibe privat, nicht kommerziell und ohne Werbung die Seite loipen-blick.de, eine Übersicht über den Loipenzustand in Bayern, Tirol, Salzburg und darüber hinaus.

Ich habe Ihre API-Dokumentation gelesen und möchte Loipen aus der BayernCloud (Verlauf, Länge, Höhe) für Bayern auf loipen-blick.de zeigen, mit Ihrem Namen als Quelle (CC BY 4.0) und einem Link.

Meine Fragen:
1. Sind Loipen in der BayernCloud enthalten, und über welchen Endpunkt (list_tour, list_tracks oder ein eigener)? Gibt es ein Feld für den aktuellen Zustand (gespurt, offen) und den Stand der Präparierung? Das Wintersportwidget zeigt gespurte Loipen und Schneehöhen: Woher stammen diese Daten, und sind sie über die API abrufbar?
2. Wie erhalte ich Zugang (Benutzerkonto, API-Token), was kostet er, und gibt es Abrufgrenzen (Anfragen pro Tag)? Ich würde höchstens dreimal täglich abrufen.
3. Gilt CC BY 4.0 für alle Loipen-Datensätze, oder gibt es Datensätze, die nur unter dem Datenlizenzvertrag stehen und nicht weitergegeben werden dürfen?
4. Welche Regionen liefern Loipendaten?

Über eine Rückmeldung freue ich mich.

Viele Grüße
Stefan
(Kontakt-Mail)
loipen-blick.de
```
