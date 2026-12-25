# Livegang: Deine Schritte bis zur vollen Seite

Stand: 10.12.2026, 18:20 Uhr. Schritte 1 bis 3 sind erledigt (Stefan). Entscheidung von Stefan am 10.12.: **Wir gehen komplett live, wie geplant, nach Ablauf der Antwortfrist am 11.12.** Keine verkleinerte Vorschau. Wer nicht geantwortet hat, kommt mit Quellenhinweis dazu. Nur wer ausdrücklich widersprochen hat, bleibt draußen (Achensee, Sphäre/Schwäbische Alb). Chiemgau ist dabei: Du bleibst dabei, dass die Seite nicht kommerziell ist, auch mit Spendenlink, und trägst dafür die Verantwortung (Beleg [erlaubnisse/chiemgau-2026-12-08.md](erlaubnisse/chiemgau-2026-12-08.md)).

Die kleine Vorschau aus PR #157 ([vorschau.md](vorschau.md)) **entfällt als Plan**. Setze die `LOIPEN_VORSCHAU*`-Zeilen in der `.env` nicht. Ihre Vorarbeiten (Image-Update, eigenes FTP-Konto, Let's Encrypt, kontakt@) brauchst du trotzdem, sie stehen unten.

Regeln: Ein Schritt ist eine Handlung. Passwörter und Schlüssel nie in den Chat, nur in die `.env` am NAS oder ins netcup-Panel. Fragen und Rückmeldungen schreibst du einfach in diesen Thread („Aktualisiere Livegang-Checkliste für Stefan“).

## Update 10.12., 18:58 Uhr: Wir gehen heute Abend live

Stefan hat entschieden, nicht bis zum 11.12. zu warten. Der Livegang-Tag ist heute. Reihenfolge für heute Abend (Rest bleibt wie unten):

1. **Claude (vorher):** Quellen ohne Widerspruch (inklusive Chiemgau und der nie Angefragten) auf öffentlich, Achensee und Sphäre ausblenden, PR mergen, Image bauen. Claude meldet hier, wann das Image fertig ist.
2. **Stefan 4a:** Passwort für `hosting255907` setzen (5 Min.).
3. **Stefan 7:** Image-Update am NAS, erst wenn Claude „Image fertig“ meldet (20 Min.).
4. **Stefan 8 und 13 zusammen:** `.env` ergänzen und umstellen, `LOIPEN_OEFFENTLICH=true`, Container neu erstellen (20 Min.).
5. **Stefan 14:** Hauptadresse prüfen (15 Min.). Schritte 15 bis 17 (Google, Bing, UptimeRobot) heute noch oder morgen.
6. Schritte 6, 9 und 10 (Search Console bestätigen, Testseite, Zähler) laufen parallel oder danach, sie halten den Start nicht auf.

## Schon erledigt (nichts mehr zu tun)

Domain `loipen-blick.de` und netcup Webhosting 1000 bestellt (19.11.), Vertrag zur Auftragsverarbeitung (AVV) abgeschlossen, Testadresse `test.loipen-blick.de` mit FTP-Konto `loipentest`, 15 Erlaubnis-Mails verschickt (19.11.), Impressum-Adresse und Datenschutzerklärung geklärt, Testseite durchgeklickt, Spendenlink-Entscheidung („nicht kommerziell“, 09./10.12.), Mail an Greensolutions (09.12.), Mitmach-Seite gebaut.

## Teil A: Jetzt, bis Donnerstag Abend (10.12.) und Freitag früh (11.12.)

| # | Was du tust | Dauer | Wo du klickst |
|---|---|---|---|
| 1 ✅ | ~~**Let's Encrypt einschalten.**~~ erledigt 10.12. Zertifikat für `loipen-blick.de` und `www.loipen-blick.de` anfordern, „HTTP auf HTTPS umleiten“ aktivieren. Danach `https://loipen-blick.de` im Browser öffnen: Es muss ein Schloss erscheinen (die Seite selbst ist noch leer, das ist richtig). | 5 Min. | netcup-Kundenmenü (CCP) › Webhosting › SSL |
| 2 ✅ | ~~**kontakt@ einrichten.**~~ erledigt 10.12. Weiterleitung `kontakt@loipen-blick.de` auf dein Postfach, auch `service@` als Alias. Mit deinem privaten Konto eine Testmail schicken und prüfen, dass sie ankommt. Antworten der Quellbetreiber gehen dorthin. | 10 Min. | netcup-CCP › E-Mail |
| 3 ✅ | ~~**Log-Frist und PHP nachsehen.**~~ erledigt 10.12. Wie lange speichert netcup die Zugriffs-Logs (die Datenschutzerklärung sagt 7 Tage), und läuft PHP 8.x für `loipen-blick.de`? Ergebnis in einem Satz in den Livegang-Thread schreiben. | 5 Min. | netcup-CCP › Webhosting |
| 4 ✅ | ~~**Ordner der Hauptadresse nachsehen.**~~ erledigt 10.12.: `/loipen-blick.de/httpdocs`. Im Tarif gibt es nur zwei FTP-Konten (`hosting255907` mit Basis `/` und `loipentest` mit Basis `/test.loipen-blick.de`). `loipentest` bleibt unverändert für die Testseite. | – | – |
| 4a | **Passwort des Hauptkontos `hosting255907` setzen.** Panel › Websites & Domains › FTP-Konten › `hosting255907` › neues Passwort vergeben und nur notieren (nicht in den Chat). Dieses Konto lädt am Livegang-Tag auf die Hauptadresse hoch. | 5 Min. | netcup-Panel › FTP-Konten |
| 5 ✅ | ~~**DWD-Quellenhinweis nachsehen.**~~ erledigt 10.12., Wortlaut in [dwd-quellenhinweis.md](dwd-quellenhinweis.md), Seite angepasst. | – | – |
| 6 | **Google Search Console anmelden.** „Property hinzufügen“ › Typ **Domain** › `loipen-blick.de`. Den TXT-Wert im netcup-CCP unter Domains › DNS als neuen Eintrag (Typ `TXT`, Host `@`) speichern, nach 10 bis 60 Minuten „Bestätigen“. **Noch keine Sitemap senden.** Den TXT-Wert nicht in den Chat schreiben. | 20 Min. | search.google.com/search-console, netcup-CCP |
| 7 | **NAS: Image aktualisieren.** Genau nach [nas-update.md](nas-update.md): Projekt stoppen, Image `ghcr.io/elron27/loipenblick` löschen, neu erstellen. Prüfen, dass die Fußzeile der Testseite eine neue Version zeigt. Am besten **nach** dem Merge der letzten Livegang-PRs (Claude meldet im Thread, wann). | 20 Min. | Synology › Container Manager |
| 8 | **NAS: `.env` ergänzen** (nur diese Namen, Werte nur dort): `LOIPEN_OEFFENTLICHE_URL=https://loipen-blick.de`, `LOIPEN_USER_AGENT` (mit `service@loipen-blick.de`), `LOIPEN_ZAEHLER_PASSWORT`. Optional `LOIPEN_SMTP_*` für Absturz-Mails. **`LOIPEN_OEFFENTLICH` bleibt noch `false`**, keine `LOIPEN_VORSCHAU*`-Zeilen. Container neu erstellen. | 15 Min. | Synology › File Station, Container Manager |
| 9 | **Testseite durchklicken** (Handy und PC): Stimmen offen/geschlossen für deine Hausloipen, Karte, Standort, Impressum, Datenschutz, Seite „Hinweise und Betreiber“. Auffälliges mit Screenshot in den Thread. | 30 Min. | `test.loipen-blick.de` |
| 10 | **Zähler-Passwort einmal anmelden** (PC und Handy), damit deine eigenen Aufrufe nicht zählen: `https://test.loipen-blick.de/zaehler/auswertung.php`. | 10 Min. | Browser |

## Teil B: Am Livegang-Tag (Freitag, 11.12.)

| # | Was du tust | Dauer | Wo du klickst |
|---|---|---|---|
| 11 | **Postfach nach Antworten durchsehen.** Alles, was seit dem 19.11. von den Quellbetreibern gekommen ist. Jede Antwort mit „Nein“ oder Widerspruch in den Thread schreiben. Ohne Widerspruch kommt die Quelle dazu. | 15 Min. | Dein Postfach |
| 12 | **Im Thread sagen: „Livegang freigeben“.** Das ist der Punkt ohne Rückweg: Die Seite wird öffentlich und für Google geöffnet. Davor sorgt Claude dafür, dass die Quellen ohne Widerspruch (inklusive Chiemgau) freigeschaltet und Achensee und Sphäre ausgeblendet sind, und meldet, wann das Image dafür bereit ist. Danach Schritt 7 wiederholen. | 5 Min. + 20 Min. Image | Livegang-Thread, Synology |
| 13 | **NAS auf die Hauptadresse umstellen.** In der `.env`: `LOIPEN_UPLOAD_URL` auf das Hauptkonto `hosting255907` mit Pfad `/loipen-blick.de/httpdocs` (Claude schreibt dir die genaue Zeile ohne Passwort), `LOIPEN_UPLOAD_PASSWORT` auf das neue Passwort aus Schritt 4a, `LOIPEN_OEFFENTLICH=true`. Container neu erstellen. Es gibt ein Upload-Ziel: Die Testseite `test.loipen-blick.de` bleibt erreichbar, wird aber nicht mehr aktualisiert, bis ein zweites Upload-Ziel gebaut ist (Folgeaufgabe unten). | 15 Min. | Synology |
| 14 | **Hauptadresse prüfen** (nach dem nächsten Lauf, bis etwa 1 Stunde): `https://loipen-blick.de` auf Handy und PC. Kein gelbes Testband, kein Achensee-Gebiet, Impressum, Datenschutz, Quellenseite mit Links. `https://loipen-blick.de/robots.txt` zeigt `Allow: /` und die Sitemap. Auffälliges in den Thread. | 15 Min. | Browser |
| 15 | **Sitemap an Google senden.** Search Console › Sitemaps › `sitemap.xml` › Senden. | 5 Min. | search.google.com/search-console |
| 16 | **Bing Webmaster.** Mit dem Google-Konto anmelden, „Aus Google Search Console importieren“. Versorgt auch DuckDuckGo, Ecosia und die ChatGPT-Suche. | 15 Min. | bing.com/webmasters |
| 17 | **UptimeRobot und Healthchecks** auf `https://loipen-blick.de/` umstellen (Monitor-URL ändern, Ping-URL in die `.env`). | 10 Min. | uptimerobot.com, healthchecks.io |

## Teil C: Danach, kein Hindernis für den Start

- Nach einer Woche: Search Console › Seiten ansehen, Ziel etwa 600 aufgenommene Seiten.
- Spendenlink: prüfen, dass `LOIPEN_SPENDEN_URL` in der `.env` steht und in Fußzeile und Datenschutz erscheint.
- Mail-Abo und „Angabe falsch? Melden“: Postfach `abo@` anlegen, `LOIPEN_ABO_*` und `LOIPEN_SMTP_*` eintragen (Checkliste 10a). Bleibt bis dahin aus.
- Push für Besucher: `LOIPEN_PUSH_PRAEFIX` setzen (Checkliste 10b).
- Mitmach-Seite einschalten: `LOIPEN_MITHILFE_PASSWORT` (nur Testseite, wird mit Schritt 13 nicht mehr aktualisiert; Claude klärt mit dir, wo sie dann läuft).
- Rechnungsbeträge an den Thread schicken.
- Workflow „Live-Prüfung“ einmal von Hand starten (GitHub › Actions).

## Folgeaufgabe: Testseite weiter aktualisieren

Stefan will die Testseite behalten, um Neues auszuprobieren. Dafür braucht der Worker ein zweites Upload-Ziel (Test) neben der öffentlichen Seite. Das ist eine Code-Änderung (neuer `.env`-Name für das Testziel, `loipentest` bleibt). Bis dahin ist die Testseite auf dem Stand von vor Schritt 13 eingefroren. Wer: `Claude`, Thread wird über den Koordinator gestartet.

## Später / volle Seite: offene Entscheidungen und Anfragen

| Thema | Stand | Was nötig ist |
|---|---|---|
| Quellen, die nie angefragt wurden (elf: St. Anton, Kitzbüheler Alpen, Dolomiti NordicSki, Engadin, Davos Klosters, Goms, Gastein, Ramsau, MySwitzerland, Nassfeld, Steiermark) und die neu angebundenen `nur_test`-Quellen | **Entschieden (Stefan, 10.12.): Wir zeigen sie, mit Quellenhinweis.** Claude stellt sie vor Schritt 12 von `nur_test` auf öffentlich. Ausnahmen bleiben draußen, solange du nichts anderes sagst: ausdrücklich Abgelehnte, Quellen, deren robots.txt den Abruf verbietet, und Bezahldienste (Intermaps; Ausnahme seit 25.12.2026: Innsbruck und Lech). | Die Erlaubnis-Mails an diese Betreiber solltest du trotzdem verschicken (je 5 Min., Entwürfe im Projektordner `livegang/vorbereitung/`), damit sie sich melden können. Kommt ein Widerspruch, sag es hier, dann wird die Quelle sofort abgeschaltet. |
| Kufsteinerland | Keine Antwort, Impressum verbietet Speichern in Datenbanken | **Entschieden (Stefan, 10.12.): wird gezeigt.** Das Risiko trägst du bewusst. |
| Sphäre / Schwäbische Alb | Abgelehnt am 10.12. | Thread „Setze Absage Sphäre Schwäbische Alb um“ blendet sie wie Achensee aus. Muss vor Schritt 12 gemergt sein. |
| Münsingen | in Prüfung (Thread „Prüfe Münsingen als Loipenquelle“) | Nichts für dich, bleibt `nur_test`. |
| Chiemgau | Nutzung erlaubt (nicht kommerziell), Datenexport mit Greensolutions offen | Mail an Lampl ist raus. Antwort an den Thread geben. |
| Sachrang, Seefeld-Loipenmanager, SIS/Loipenportal, Zillertal | Antwort bzw. Mail offen | Siehe [projektplan.md](projektplan.md) Abschnitt 3. |
| Widersprüche nach dem Livegang | möglich | Quelle sofort in `sources.yaml` auf `abgelehnt` (Muster Achensee, B30). Sag es im Thread. |

## Was Claude vor Schritt 12 erledigt

Quellen ohne Widerspruch (inklusive Chiemgau) auf öffentlich stellen, mit Beleg und Quellenhinweis; Achensee und Sphäre ausblenden; Kontaktliste auf weitere Absagen prüfen (Stand 10.12.: nur Achensee und Sphäre); Livegang-PR gemergt und Image gebaut; Plan, Aufgabenseite und diese Liste nachführen.
