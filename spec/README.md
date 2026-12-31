# spec/ – Anforderungen von Loipenblick

Dieser Ordner ist ein [ReqSeq](https://github.com/ThomasBirkmaier/ReqSeq)-Workspace (getestet mit ReqSeq 0.8.3). Jede Anforderung ist eine Markdown-Datei mit Eigenschaften im Kopf. ReqSeq prüft die Dateien, verfolgt die Beziehungen und zeigt, was abgedeckt und nachgewiesen ist.

Der Inhalt stammt aus dem [Anforderungsdokument](https://claude.ai/artifact/RWrftfaPcM8nDDuxnN5MDA), der [Produktdefinition](https://claude.ai/artifact/WVMQVo2gnzPbrdqTBGUWWT) und dem [Plan Version 1](https://claude.ai/artifact/61MjfbbRGU1kt2km3ELSr7). Ab jetzt gilt dieser Ordner als Quelle der Wahrheit für die Anforderungen.

## Aufbau

| Ordner | Typ | Inhalt |
|---|---|---|
| `need/` | Bedürfnis (N) | Was Langläufer und Betreiber wollen, in ihren Worten: N-01 bis N-46 (N-05 ersetzt durch N-09; N-41 bis N-44 für die Schneekarte; N-45/N-46 Langläufer-Meldungen) |
| `system-requirement/` | Systemanforderung (SR) | Was das System können muss, mit Akzeptanzkriterien: P1–P65, P80–P105, P109 (ohne P35–P37, P46, P47: nie als Element angelegt; P58 nicht vergeben; P106–P108 im Thread für die übrigen Gebiete), D1–D27, D29, U1–U52 (U57 = Merkliste als Link, 19.12.2026; U58 = Alter und Herkunft des Zustands, U59 = Wohin heute, U60 = nichts liegt übereinander, 24.12.2026), N1–N12, B1–B34, B36–B38 (B35 nie angelegt, U45 ebenso), S1–S26 (Schneekarte), M1–M14 (Langläufer-Meldungen, 05.12.2026; M11 = Übersicht zum Durchgehen, M12 = Besucherzahlen im Betreiber-Bereich, M13 = Push an seine Geräte, 23.12.2026; M14 = „Weißt du das?“, 24.12.2026); P41–P43, D21–D24, U49, B32, B33 und D9/D10 = Mehr Daten je Loipe (24.11.2026); D25 = Hunderegel und beleuchtete Loipen (27.11.2026); D26 = Parkinfo je Gebiet ohne festen Parkplatz (29.11.2026); D29 = Langlaufpässe je Gebiet (24.12.2026); D27 = Datenlücken je Feld und Region (02.12.2026); B34 = Worker-Log als Datei und Mail bei Absturz (27.11.2026); B36 = Testseite mit eigenem Upload-Ziel (10.12.2026); B37, B38 = Ausfall-Wache außerhalb des NAS und prüfbare Meldewege (23.12.2026); P44 = Bayerischer Wald und Fichtelgebirge über tourinfra (27.11.2026); P45 = Oberland (Ammergauer Alpen, Alpenwelt Karwendel, Kochel/Walchensee) (30.11.2026); P46, P47 = Bayern-Bestandsaufnahme, P48 = Loipenportal, P49 = Nordschwarzwald, P50 = Schwäbische Alb, P51 = Hochschwarzwald (2.12.2026); P52 = REO-Cloud Landkreis Miesbach (9.12.2026); P53 = Münsingen und Umgebung (10.12.2026); P54 = Kaunertal (11.12.2026); P57 = Chiemgau-Website chiemsee-chiemgau.info (17.12.2026); P59 = Berchtesgadener Land über den Intermaps-Wintersportbericht, P60 = Thüringer Wald und Sauerland über das Loipenportal, P61 = Kurort Oberwiesenthal, P62 = Montafon, P63 = Damüls-Mellau über den Intermaps-Schneebericht (17.12.2026); P86–P90 = Gemeinde- und Vereinsseiten: Harz und Rhön, Erzgebirge und Vogtland, Baden-Württemberg und Traunstein, Salzburger Land, Gais (24.12.2026); P91 = doppelt geführte Loipen von Hand zusammenführen, P92–P94 = Zustand je Loipennetz (Trentino, Südtirol und Tessin; übrige Schweiz; Lech und Gnadenalm) (25.12.2026); P103 = eigene Seite für Loipen ohne Status (25.12.2026); P104 = Loipenbericht Notschrei (25.12.2026) |
| `decision/` | Entscheidung (D) | Getroffene Festlegungen: E-01 bis E-51 (E-26 nie vergeben; u. a. E-51: Besucher ergänzen fehlende Angaben, Betreiber bestätigt; E-50: Betreiber-Bereich in der App, Push direkt vom Webspace; E-49: Meldungen samt Freitext sofort zeigen, Übersicht zum Durchgehen; E-48: Achensee, Steinberg und Buchbergl wieder öffentlich über tirol.at, ersetzt E-43; E-47: versteckte Mitmach-Seite; E-46: Langläufer-Meldungen über PHP in abo/, sofort sichtbar, keine Bewertung; E-45: Seefeld-Loipenbericht freigegeben, tourinfra bleibt ausstehend; E-43: Achensee nach endgültiger Ablehnung nur auf der Testseite; E-42: Besucherzähler selbst gehostet ohne Cookies; E-41: Kaiserwinkl freigegeben, Widget-Klärung abwarten; E-40: nur Fakten übernehmen, keine Beschreibungstexte, kein Outdooractive; E-39: keine fremden Bewertungen, kein Google-Link; E-38: Schneefall flächig aus ERA5-Land, Stationen als Referenz; E-37: tirol.at freigegeben, Achensee über tirol.at wieder zeigen; E-31 bis E-36: Schneekarte als Modul, keine eigene Lawinenbewertung, kein Open-Meteo, zuerst sammeln, Warnregionen als Zuschnitt, Abgrenzung zu Skitourenguru; E-30: Achensee nach Absage ganz ausblenden, auch die tirol.at-Daten; E-28: Spenden nur über einen einfachen Link; E-25: Push ohne Konto über öffentliche ntfy-Themen je Loipe und Gebiet; E-24: Quellen ohne Zustimmung erst testen, dann fragen; E-23: unplausible Offen-Meldungen als geschlossen zeigen; E-22: Steiermark über das Tourenportal von Steiermark Tourismus; E-19: Südtirol über Dolomiti NordicSki und Open Data Hub; E-18: E-Mail-Abo und Fehlermeldungen über PHP im Ordner abo/; E-17: Livegang mit deutschem Webspace; E-16: regionale Loipenberichte vor tirol.at; E-15: Ausbaustufe 1 Tirol und Salzburg; E-10: NAS parst, statische Website extern; E-11: Version 1 zuerst lokal testen) |
| `package/` | Paket (PKG) | Themen: Datenerfassung, Datenmodell, Oberfläche, Benachrichtigung, Betrieb, Schneekarte |
| `filters/` | gespeicherte Filter | `version-1`, `ausbau-1`, `ausbau-2`, `ausbau-3`, `livegang`, `schneekarte-sammeln`, `schneekarte-v1`, `loipendetails`, `meldungen` und `spaeter` |
| `metamodel/` | Metamodell | Standardmodell plus `loipen.yaml` |

Beziehungen: Jede Systemanforderung *leitet sich ab von* (`derives-from`) einem oder mehreren Bedürfnissen und *beruht auf* (`based-on`) den Entscheidungen, die sie betreffen.

Eigene Eigenschaften (`metamodel/loipen.yaml`):

- `kennung`: lesbare ID wie `P1`, `U5`, `N-01`, `E-05`. Jeder Befehl nimmt sie als Verweis.
- `prio`: `muss`, `soll`, `kann` wie im Anforderungsdokument.
- `umfang`: `v1`, `ausbau1` (Kufstein/Tirol und Salzburg, Plan vom 12.11.2026), `ausbau2` (Südtirol und Cortina/Comelico, 13.11.2026), `livegang` (öffentlicher Betrieb im Winter 2026/27, [docs/livegang.md](../docs/livegang.md)), `schnee0` (Schneekarte: Sammel-Job, Quellen, Lizenzen und Datenmodell, sofort), `schnee1` (Schneekarte Version 1: Karte, Zeitachse, Lawinenanzeige), `details` (mehr Daten je Loipe, Plan vom 24.11.2026), `meldungen` (Langläufer-Meldungen, Plan vom 05.12.2026) oder `spaeter`.

Alle Elemente stehen auf `draft`. Den Status setzt nur ein Mensch, ReqSeq berechnet ihn nie.

## Bedienung (Kommandozeile)

Aus dem Ordner `spec/` heraus, oder überall mit `--workspace spec`:

```sh
reqseq workspace check                          # alles prüfen, Exit-Code 1 bei Fehlern
reqseq element get U5                           # eine Anforderung mit Text und Beziehungen
reqseq element list --filter version-1          # alles für Version 1
reqseq element list --package Oberfläche --where-type system-requirement --sort kennung
reqseq element search "Push"                    # Volltextsuche
reqseq trace chain N-03                         # vom Bedürfnis zu Anforderungen und Nachweisen

reqseq element create system-requirement "Titel" --text "Das System muss …" \
  --set kennung=U14 --set prio=soll --set umfang=v1 --set requirement-type=functional \
  --set 'acceptance-criteria=["Kriterium 1"]' --set 'packages=[{"id":"Oberfläche"}]' \
  --relations derives-from=N-01
reqseq element update U5 --set umfang=spaeter   # ändern
reqseq relation add U14 based-on E-07           # Beziehung ergänzen
reqseq element set-status approved --refs U5    # freigeben (nur durch Stefan)
reqseq element supersede U9 obsolete            # ungültig setzen statt löschen
```

Wird ein Bedürfnis geändert, zeigt ReqSeq die Beziehungen der davon abgeleiteten Anforderungen als „outdated“, bis jemand sie geprüft hat.

## Tests mit Anforderungen verknüpfen

Ein Test nennt die Anforderung in seinem Namen, z. B. `test_p6_datum_parsen` oder `[P6] parst das Datum`. Aus dem JUnit-XML von pytest (`pytest --junitxml=…`) macht `reqseq evidence enrich-junit` Nachweise, und `reqseq evidence without-passed-test` listet die Anforderungen, die noch kein Test zeigt.

## Desktop-App

Die App gibt es für macOS, Windows und Linux in den [Releases](https://github.com/ThomasBirkmaier/ReqSeq/releases/latest). Ordner `spec/` öffnen, dann Strg+Umschalt+P (⌘⇧P) für die Befehlsliste: Element anlegen, Beziehung anlegen, Nachbarschaft zeigen (Strg+J), Workspace prüfen.

## Bekannte Grenze

Der Workspace liegt in einem Unterordner des Git-Repositorys. ReqSeq sieht dort kein Git: Versionen haben kein Datum, und `workspace check --changed-since` geht nicht.
