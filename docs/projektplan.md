# Projektplan Loipenblick

Eine Datei für den Überblick: was ansteht, wer etwas tun muss, was schon erledigt ist.
Stand: 08.12.2026.

> **Zum Abhaken zwischendurch:** [Aufgabenseite](https://claude.ai/artifact/De32XcMwwvhvkXQMtFxqia) mit allen Stefan-Aufgaben bis zum Livegang, nach Dauer sortiert, mit Abhängigkeiten, Filter 5/10/30 Min und gespeichertem Häkchen. Diese Datei bleibt die Quelle; wer hier eine Stefan-Aufgabe ergänzt oder abhakt, pflegt auch die Aufgabenseite nach (Datenbank-Sammlung `aufgaben`, Vorlage im Projektordner `aufgaben/`). Hakt Stefan dort ab, übernimmt der Koordinator das hierher.

**So wird die Datei gepflegt**

- `[ ]` = offen, `[x]` = erledigt. Erledigtes wandert mit Datum und PR nach unten in „Erledigt“.
- **Wer:** `Stefan` = nur du kannst es tun. `Claude` = ein Thread macht es. `beide` = Claude bereitet vor, du entscheidest oder klickst.
- Jeder Thread hakt hier ab, was er erledigt hat, und trägt neue Aufgaben ein, die aus deinen Nachrichten entstehen. Du kannst auch selbst abhaken, im Browser auf GitHub mit dem Stift-Symbol.
- **Neue Punkte, bei denen Stefan gebraucht wird, und neue Kontaktanfragen** trägt jeder Thread (auch der Koordinator) sofort ein: unter „Offen bei Stefan“ bzw. in Abschnitt 3, mit Thread-Link (Format `https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=<Thread-Id>`, Titel als Linktext; ohne bekannte Id Titel und PR-Link).
- Hintergrund steht in [livegang.md](livegang.md) und Schritt für Schritt in [livegang-checkliste-stefan.md](livegang-checkliste-stefan.md). Diese Datei verweist nur darauf.

---

## Offen bei Stefan

Alles, wofür Claude dich braucht: Entscheidungen, Schritte am NAS, PC und im netcup-Panel, Freigaben, Mails. Kontaktanfragen an Dritte stehen gesammelt in Abschnitt 3. Hinter jedem Punkt steht der Thread, in dem du nachfragen kannst (Links öffnen den Thread im Projekt). Wer neuen Stefan-Bedarf entdeckt, trägt ihn hier sofort ein ([AGENT.md](../AGENT.md) Abschnitt 7). Ist ein Punkt erledigt, wird er hier und, wo er auch steht, in Abschnitt 1 abgehakt.

### Entscheidungen

- [ ] **Allgäu: Widget-Betreiber ansprechen?** Mehr Orte (Oberstaufen, Alpsee-Grünten, Bad Hindelang, Scheidegg, Schwangau, Nesselwang, Oy-Mittelberg) gibt es nur, wenn OYA media, green-solutions oder eberl online eine Statusliste liefern. Ja oder lassen? Siehe [recherche-allgaeu-restgebiete-2026-11-30.md](recherche-allgaeu-restgebiete-2026-11-30.md). [Thread „Binde restliche Allgäu-Gebiete an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyGtSFWdn4mLvJmx1gsifUhA), PR #76.
- [ ] **Mail an das Loipenportal (SIS) prüfen und absenden**: Entwurf `erlaubnis-mails-sis.md` im Projektordner `livegang/vorbereitung/`. Anbindung zuerst als `nur_test`, öffentlich erst nach Zustimmung. [Thread „Finde Loipen-Lücken über loipe.it“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy59u2utZQ3rqCCamSzVboab).
- [ ] **Host `www.loipenportal.de` in der Cloud-Umgebung „loipenblick“ ergänzen** (P48): Einstellung der Umgebung; neue Loipenportal-Schnappschüsse brauchen den Host. Kein neuer `.env`-Name. [Thread „Finde Loipen-Lücken über loipe.it“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy59u2utZQ3rqCCamSzVboab).
- [ ] **Cloud-Hosts wirklich eintragen und Thread in „loipenblick“ starten** (Stichprobe 09.12. abends: 80 von 81 Hosts gesperrt, die Umgebung „loipenblick" hat weiter nur die 16 alten Hosts, Befund in [live-pruefung-mitternacht.md](live-pruefung-mitternacht.md)). Ursprünglicher Punkt: In claude.ai unter Funktionen > Erlaubte Websites die Domains aus [cloud-hosts.md](cloud-hosts.md) eintragen, zuerst Block A (Quellen), dann B (OSM, Wetter, GitHub), dann C (Handrecherche Parken/Webcams). Block D ist optional. Fasst die Einzelpunkte zu `www.loipenportal.de` und den Baden-Württemberg-/Oberland-Hosts zusammen. Wer: `Stefan`. [Thread „Liste Hosts für Cloud-Freigabe erstellen“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyJjrg2juNFVg4r9s9SVpzDY).
- [ ] **Elf noch nie angefragte Quellen**: anfragen oder bis zur Antwort `nur_test`? Vorschlag in [datenschutz-und-quellen.md](datenschutz-und-quellen.md) 2.3. [Thread „Bereite Datenschutz und Quellen-Bedingungen vor“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyThzi3MudFDrWewttLRbQyh).
- [ ] **Kufsteinerland nach dem 11.12.**: Impressum untersagt Speichern in Datenbanken; trotzdem zeigen oder nicht? [Thread „Bereite Datenschutz und Quellen-Bedingungen vor“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyThzi3MudFDrWewttLRbQyh).
- [x] **Chiemgau: Spendenlink und „nur nicht kommerziell“** (09.12., Stefan): Der freiwillige Spendenlink gilt als nicht kommerziell und bleibt; der Abruf der Quelle `chiemgau` auf der Testseite wird nicht pausiert. Werbung und Affiliate bleiben ausgeschlossen. Beleg [chiemgau-2026-12-08.md](erlaubnisse/chiemgau-2026-12-08.md). [Thread „Trage Chiemgau-Freigabe ein“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyH1oL8NZkMZWqckLf75Z4mJ).
- [ ] **seefeld-tourinfra**: Rückfrage an region@seefeld.com, ob auch der Loipenmanager freigegeben ist? [Thread „Trage Seefeld-Freigabe ein“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyJLdpNrdH1b2cBQuE8Z5g9k).
- [ ] **Lungau/Kärnten-Rest** (nur bergfex) und **Zugspitz Arena** (nur Intermaps, Bezahldienst): anbinden oder lassen? [Thread „Binde Lungau, Kärnten und Steiermark an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy4EoS7GHrsmvb4CLaMnijZB), [Thread „Recherchiere neue Loipen-Regionen“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5nPYo64evvvjqEwMdNseSp).
- [ ] **OSM-Lage-Gebiete ansehen (nur Testseite):** 43 Loipennetze in Rhön, Frankenwald, Franken, Spessart, Oberpfalz, Miesbacher Land, Rosenheimer Land, Voralpenland, zusammen 573 km, Status immer „unbekannt“ (Lage aus OpenStreetMap, nicht jede Spur wird gespurt). Behalten, kürzen oder löschen? Löschen = Block `OSM-LAGE` in `config/gebiete.yaml`/`sources.yaml` entfernen (Claude macht es auf Zuruf). [Thread „Finde alle Loipen in Bayern“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyAD3XLANeNC7h1wvBJcCnma), [bestandsaufnahme-bayern-2026-12-02.md](bestandsaufnahme-bayern-2026-12-02.md).
- [ ] **Augsburg-Regel (erst ab 15 cm Schnee zeigen)**: Claude schreibt die Anforderung, du gibst sie frei. [Thread „Recherchiere neue Loipen-Regionen“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5nPYo64evvvjqEwMdNseSp), PR #70.
- [ ] **Design-Vorschläge** aus der Impeccable-Prüfung (Filter am Handy, Startseite schlanker, alte Daten ehrlich zeigen). [Thread „Prüfe Website mit Impeccable-Skill“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyKxUQY6v8Psr8yGjKFQfWm9).
- [ ] **SEO Phasen 3–5** freigeben (Themenseiten, Outreach, Messen) und **Cookie-Banner** nur falls nötig. [Thread „Plane Auffindbarkeit und Reichweite (SEO)“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy1DksA1r9A9Qgjk81QYcwjZ).
- [ ] **Langläufer-Meldungen auf der Testseite ausprobieren** (ca. 10 Min.): nach dem Merge von PR #101 in der `.env` am NAS `LOIPEN_MELDUNGEN_AKTIV=true` setzen, Container neu starten, nach dem nächsten Lauf auf test.loipen-blick.de eine Loipe öffnen und melden. Der Push kommt an dein bisheriges ntfy-Thema. Öffentlich (`LOIPEN_MELDUNGEN_OEFFENTLICH`) erst auf dein Wort. [Thread „Plane Nutzerkommentare zum Loipenzustand“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy3PsUWwVHUjAd3jRaM3vcS1).
- [ ] **Livegang freigeben** (Hauptadresse, Suchmaschinen an). Nicht umkehrbar, nur auf dein Wort. [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA).
- [ ] **Hosts `www.regionalentwicklung-oberland.de` und `datahub.tourismus-kompetenz.de` in der Cloud-Umgebung „loipenblick“ ergänzen** (P52): Einstellung der Umgebung, damit künftige Schnappschüsse der REO-Cloud laufen (der Schnappschuss-Workflow läuft auf GitHub, der NAS braucht nichts). Kein neuer `.env`-Name. [Thread „Ergänze Oberland-Loipen, Mail vorbereiten“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyS6KcCC23PxN2yg77icXAba).

### Am PC

- [ ] **ReqSeq-Texte von P38 ergänzen** (Kempten und Leutkirch, ab PR #76) und bei P45 (Oberland, PR #77) nachsehen. Geht nur bei dir am PC. [Thread „Binde restliche Allgäu-Gebiete an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyGtSFWdn4mLvJmx1gsifUhA), [Thread „Binde Loipen Oberland (Tölz, Garmisch) an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy3EKyJARw7QDUyij2Rq4v3z).
- [ ] **kontakt@loipen-blick.de in Outlook einbinden**, damit Antworten der Quellbetreiber ankommen (Weiterleitung oder Postfach, Checkliste Schritt 10). [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA).
- [ ] **Impressum von steiermark.com und kitzbueheler-alpen.com** im Browser suchen (Adresse für die Anfrage, Datenschutz). [Thread „Bereite Datenschutz und Quellen-Bedingungen vor“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyThzi3MudFDrWewttLRbQyh).
- [ ] **Wortlaut des DWD-Quellenhinweises** auf dwd.de nachsehen und in einen Thread schreiben. [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA).

### Am NAS

- [ ] **Image-Update** (Projekt stoppen, Bereinigen, Image `ghcr.io/elron27/loipenblick` löschen, neu erstellen, [nas-update.md](nas-update.md)). Nötig nach jedem Merge, der etwas Sichtbares ändert; zuletzt für die Zähler-Korrektur und die neuen Gebiete (Fußzeile muss neuer sein als a008d60). [Thread „Baue Besucherzähler für Release“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy2LyF7tsoG9qCfjqY52c5uN).
- [ ] **`.env` ergänzen** (nur Namen, siehe Abschnitt 2): `LOIPEN_ZAEHLER_PASSWORT`, `LOIPEN_SMTP_*`, `LOIPEN_USER_AGENT`, `LOIPEN_OEFFENTLICHE_URL`; danach Container neu erstellen und das Zähler-Passwort einmal am PC und Handy eintragen. [Thread „Baue Besucherzähler für Release“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy2LyF7tsoG9qCfjqY52c5uN), [Thread „Sichere Worker-Log bei Absturz per Mail und Datei“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyMVoGrayYTnV9hz3FUdnGdn).
- [ ] **Nur am NAS prüfbar**: Hyper-Backup-Ordner, Push in der Handy-App, Dauerbetrieb, Absturz-Log in `logs/worker.log`. [Thread „Sichere Worker-Log bei Absturz per Mail und Datei“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyMVoGrayYTnV9hz3FUdnGdn).

### Im netcup-Panel und bei Dienstleistern

- [ ] **netcup: echte Log-Frist** im CCP nachsehen (Standard 7 Tage, `LOIPEN_LOG_TAGE`) und **PHP-Version von test.loipen-blick.de** prüfen (Mail-Abo und Meldungen laufen in PHP). [Thread „Bereite Datenschutz und Quellen-Bedingungen vor“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyThzi3MudFDrWewttLRbQyh), [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA).
- [ ] **Let's Encrypt für die Hauptadresse**, „HTTP auf HTTPS“, kontakt@/service@-Weiterleitung prüfen. [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA).
- [ ] **Google Search Console jetzt schon anmelden** (Domain-Property, DNS-TXT im netcup-CCP, ca. 20 Min). Gefahrlos, Google nimmt dadurch nichts auf; die Sitemap folgt erst am Livegang-Tag. Checkliste 16a ohne den Sitemap-Schritt. [Thread „Plane Auffindbarkeit und Reichweite (SEO)“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy1DksA1r9A9Qgjk81QYcwjZ).
- [ ] **Am Livegang-Tag**: Sitemap in der Search Console senden, Bing Webmaster, UptimeRobot und Healthchecks auf die Hauptadresse. [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA).
- [ ] **Spendenlink** (PayPal.Me), **Mail-Abo-Postfach**, **Push-Präfix**, **Rechnungsbeträge** in `config/kosten.yaml`: Schritte in Abschnitt 1 Priorität 2. [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA).
- [ ] **GitHub, ein Klick**: Workflow „Live-Prüfung“ unter „Actions“ einmal von Hand starten. [Thread „Prüfe Stand Livegang und Anforderungen“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyHWPTghzUXDTjC1N2szXckW).

---

> **Standardregel (Stefan, 02.12.2026):** Neue Quellen erst einbinden (`nur_test`, nicht öffentlich, robots/Bedingungen beachtet), danach die Betreiber um Erlaubnis fragen. Erlaubnismails werden nur vorbereitet, Stefan versendet sie. Siehe [AGENT.md](../AGENT.md) Abschnitt 8.

## 1. Offene Aufgaben nach Priorität

### Priorität 1: bis zum Livegang am 11.12.

- [ ] **Volle Live-Prüfung aller Hosts um Mitternacht (Europe/Berlin, 09./10.12.)**: Erreichbarkeit aller Hosts aus [cloud-hosts.md](cloud-hosts.md) mit `scripts/host_erreichbarkeit.py`, robots.txt, Struktur der Quellseiten über den Workflow „Live-Prüfung“; Umfang in [live-pruefung-mitternacht.md](live-pruefung-mitternacht.md). Braucht die Hosts in der Umgebung „loipenblick“ (siehe Punkt Cloud-Hosts) oder läuft im GitHub-Runner. Wer: `Claude` (Koordinator plant), `Stefan` (Freigabe der Hosts). [Thread „Teste Erreichbarkeit der Cloud-Hosts“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyCDTMoVLJAZADyxCe5Eetwb).

- [ ] **Pflichtfelder Nordbayern/Ostbayern füllen** (Stefan 09.12.: keine „unbekannt“-Werte mehr; Parkplatz, Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht). Prüfskript `scripts/pflichtfelder.py` (D28, gebaut im Thread Tirol Nord/Ost), Ausgangslage in [pflichtfelder-nordbayern-2026-12-09.md](pflichtfelder-nordbayern-2026-12-09.md); Status 7/12/17 Uhr. Wer: `Claude`. [Thread „Fülle Loipendaten: Nordbayern“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGySXjs46a5XmYUEp6eJ1ZZqb)
- [ ] **Schliersee von Hand ergänzen** (Fischhausen, Hoamatsau, Kirchbichl, Valepper/Spitzingsee; Status unbekannt), Lücke aus loipe.it-Stichprobe, [recherche-loipe-it-2026-11-30.md](recherche-loipe-it-2026-11-30.md). Wer: `Claude`.
- [ ] **salzkammergut.at „Loipenberichte“ anbinden** (Rettenbachalm/Bad Ischl, lädt per JavaScript): Netzwerk-Log im Browser auf dem Mac auswerten, dann Parser als `nur_test`. Wer: `Claude`, braucht verbundenen Mac. [Thread „Finde Loipen-Lücken über loipe.it“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy59u2utZQ3rqCCamSzVboab).
- [ ] **Loipen näher recherchieren, weitere Etappen**: Salzburger Land (Gastein), weitere Gebiete in der Schweiz und Südtirol, Celerina als Gebiet; Verleih-Lücken Inzell, Tegernseer Tal und Berchtesgadener Land. Etappen 1–7 erledigt (PR #57, PR #61, PR #66, Etappen 6–7 am 28.11.), Stand und Lücken in [recherche-handdaten-2026-11-27.md](recherche-handdaten-2026-11-27.md). Wer: `Claude`, gut für freie Kapazität.
- [ ] **Datenlücken auffüllen** (Thread „Analysiere Datenlücken und vervollständige Loipendaten“, Start 02.12.2026): Zahlen je Feld und Region in [datenluecken-2026-12-02.md](datenluecken-2026-12-02.md) (`python scripts/datenluecken.py --seite site`, D27; Auswertung PR #86 erledigt 02.12., Etappe 8/9 Handdaten und OSM-Auszug Oberland/Inntal erledigt in PR #88 am 02.12.; Live-Prüfung repariert in PR #90, Live-Stand im Bericht). Offen: Fichtelgebirge, Tegernseer Tal (Gebühr als PDF), Verleih/Hunde Bayerischer Wald, Quellen Kleinwalsertal 403, Steiermark 503; Tegernsee-Seitenvariante (Zustand statt Loipenzustand) repariert am 09.12., Osttirol 0 Loipen: Diagnose im Warntext, echte Ursache nach nächster Live-Prüfung. Danach Etappen je Region aus erlaubten Quellen (tourinfra-Stammdaten, OSM, Ortsseiten, Handrecherche), nichts erfunden. Wer: `Claude`.
- [ ] **Pflichtfelder Oberbayern Ost füllen** (Thread „Fülle Loipendaten: Oberbayern Ost“, Start 09.12.2026): keine „unbekannt“ mehr bei Parkplatz, Länge, Schwierigkeit, Technik, Rundkurs, Flutlicht (Tegernseer Tal, Leitzachtal, Priental, Chiemgau, Berchtesgadener Land, Bayerisches Inntal, Schlierseer Land, OSM-Netze). Handangaben in `config/loipenfelder/oberbayern-ost.yaml` (Beleg je Eintrag), Stand und Lücken in [pflichtfelder-oberbayern-ost.md](pflichtfelder-oberbayern-ost.md); Läufe täglich 7, 12 und 17 Uhr. Wer: `Claude`.
- [x] **NAS aktualisieren**, damit die Testseite den aktuellen Stand zeigt (zuletzt war sie mehrere Versionen hinterher). Ablauf in [nas-update.md](nas-update.md). Wer: `Stefan`.
- [x] **Absturz-Log am NAS einschalten** (B34): Image neu holen ([nas-update.md](nas-update.md)). Danach steht das Log in `backup/logs/worker.log`, mit der neuen `docker-compose.yml` in `logs/worker.log` neben der `.env`. Für die Mail die `LOIPEN_SMTP_*`-Werte eintragen (Abschnitt 2). Wer: `Stefan`, Claude führt Schritt für Schritt.
- [x] **Impressum-Adresse klären** (eigene Adresse oder Familienadresse mit Zustellungsvollmacht). Checkliste Schritt 3. Wer: `Stefan`.
- [x] **Datenschutzerklärung** mit Generator erstellen oder eingebaute Vorlage bestätigen. Checkliste Schritt 11. Wer: `Stefan`, Claude hilft beim Text.
- [x] **Testseite auf Handy und PC durchklicken** (Standort, Karte, Impressum, Datenschutz, Push, Zähler). Checkliste Schritt 12. Wer: `Stefan`.
- [ ] **Wortlaut DWD-Quellenhinweis** auf dwd.de nachsehen und in einen Thread schreiben. Checkliste Schritt 14. Wer: `Stefan`.
- [ ] **Antworten der Quellen entscheiden** und alle `nur_test`-Quellen durchgehen (siehe Abschnitt 3). Checkliste Schritt 15 und 15a. Wer: `beide`.
- [ ] **Elf noch nie angefragte Quellen anfragen** (St. Anton, Kitzbüheler Alpen, Dolomiti NordicSki, Engadin, Davos Klosters, Goms, Gastein, Ramsau, MySwitzerland, Nassfeld, Steiermark) und entscheiden, ob Engadin, Davos, MySwitzerland und Nassfeld bis zur Antwort `nur_test` werden (ihre Bedingungen verbieten öffentliche bzw. Datenbank-Nutzung). Vorschlag in [datenschutz-und-quellen.md](datenschutz-und-quellen.md) Abschnitt 2.3. Wer: `Stefan` entscheidet und verschickt, `Claude` passt Mails und `sources.yaml` an.
- [ ] **Kufsteinerland**: Impressum untersagt die „Speicherung in Datenbanken“. Entscheiden, ob nach der Frist trotzdem gezeigt wird. Wer: `Stefan`.
- [ ] **Datenschutz zu klären** ([datenschutz-und-quellen.md](datenschutz-und-quellen.md) Abschnitt 1): echte Log-Frist bei netcup im CCP nachsehen (`LOIPEN_LOG_TAGE`, Standard 7), Impressum von steiermark.com und kitzbueheler-alpen.com im Browser suchen. Wer: `Stefan`.
- [ ] **Livegang freigeben** (Hauptadresse statt test., Suchmaschinen an). Nicht umkehrbar, nur auf dein Wort. Checkliste Schritt 16. Wer: `Stefan`.
- [ ] **Am Livegang-Tag:** Google Search Console und Bing Webmaster anmelden, UptimeRobot auf Hauptadresse umstellen. Checkliste 16a–16c. Wer: `Stefan`.

### Priorität 2: bald, aber kein Livegang-Hindernis

- [ ] **Oberaudorf/Kiefersfelden: Status und Strecken**: Tourismusbüros nennen keinen Loipenbericht (Schneelage nur über bergfex, robots-gesperrt). Offen: Erlaubnis-Mail an Tourismus Oberaudorf und Tourismus Kiefersfelden, im Dezember prüfen, ob Mühlau/Dörfl und Laiming wieder öffnen (Café Dörfl nennt die Loipe „gespurt“, undatiert), OSM-Strecken über `scripts/osm-abgleich.txt`. Wer: `Claude`.
- [ ] **Keine unbekannten Pflichtfelder: Tirol Nord und Ost** (D28, Start 09.12.2026): Parkplatz, Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht bei allen 613 Loipen füllen oder ehrlich kennzeichnen. Prüfskript `scripts/pflichtfelder.py`, Stand und Lücken in [pflichtfelder-tirol-nord-ost.md](pflichtfelder-tirol-nord-ost.md). Läuft täglich 7/12/17 Uhr weiter. Wer: `Claude`.
- [ ] **Keine unbekannten Pflichtfelder: Schweiz, Liechtenstein, Südtirol** (D28, Start 09.12.2026): wie Tirol Nord/Ost, 22 Regionen, Prüfskript `scripts/pflichtfelder.py --gruppe schweiz-li-suedtirol`. Stand und Lücken in [pflichtfelder-schweiz-li-suedtirol.md](pflichtfelder-schweiz-li-suedtirol.md). Läuft täglich 7/12/17 Uhr weiter. Wer: `Claude`.
- [ ] **Keine unbekannten Pflichtfelder: Tirol West, Salzburg, Steiermark, Kärnten** (D28, Start 09.12.2026): gleiche Pflichtfelder bei 281 Loipen. Neu: OSM-Loipenauszug (`osm-loipen`), steiermark.com-Strecken aus GPX, Gebiets-Parkplätze aus OSM. Stand 09.12.: Parkplatz 281→8, Länge 67→21, Schwierigkeit 126→28, Technik 214→52, Rundkurs 234→74, Flutlicht 222→45; Lücken in [pflichtfelder-tirol-west-salzburg-steiermark-kaernten.md](pflichtfelder-tirol-west-salzburg-steiermark-kaernten.md). Läuft täglich 7/12/17 Uhr weiter. Wer: `Claude`.
- [ ] **Keine unbekannten Pflichtfelder: Oberland und Allgäu** (D28, Start 09.12.2026, [Thread „Fülle Loipendaten: Oberland und Allgäu“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy7eh6iEsH2mVHeCRehEEmrx)): 177 Loipen in Oberallgäu, Ostallgäu, Kleinwalsertal, Alpenwelt Karwendel, Ammergauer Alpen, Zwei-Seen-Land. Handangaben in `config/loipenfelder/oberland-allgaeu.yaml`, Stand und Lücken in [pflichtfelder-oberland-allgaeu.md](pflichtfelder-oberland-allgaeu.md); Stand 10.12.: Parkplatz 167→1, Schwierigkeit 137→89, Rundkurs 156→125, Flutlicht 145→96 (OSM-Aufträge `osm-loipen` und `osm`). Läuft täglich 0/7/12/17 Uhr weiter. Wer: `Claude`.
- [ ] **Parken und Gebühren weiter recherchieren**: Schweiz-Rest (Etappe 3 erledigt; Wallis, Zentralschweiz, Jura, Waadt offen), Südtirol-Rest (Gröden, Ahrntal, Kronplatz, Eisacktal, Vinschgau; Etappe 2 erledigt), Tirol-Lücken (Etappe 4 erledigt; offen Kufsteinerland, Wilder Kaiser, Alpbachtal, Zillertal, St. Anton, Stubai, Kühtai, Imst, Kaunertal, Lechtal), Kärnten und Steiermark-Rest, Südostbayern-Lücken (Tegernsee, Berchtesgaden, Fischbachau, Siegsdorf). Stand und Lücken in [recherche-parken-gebuehren-2026-11-28.md](recherche-parken-gebuehren-2026-11-28.md). Wer: `Claude`.
- [ ] **„Infos nachtragen“ für Besucher** (fehlende Angaben zu Parken, Gebühr, Webcam, Verleih melden). Gibt es noch nicht als Anforderung. Wer: `Claude` macht einen kleinen Plan, `Stefan` gibt frei.
- [ ] **Mail-Abo und „Angabe falsch? Melden“ einschalten** (gebaut, aber aus): Postfach `abo@`, SMTP-Werte in die .env. Checkliste 10a. Wer: `Stefan`.
- [ ] **Push für Besucher einschalten**: `LOIPEN_PUSH_PRAEFIX` setzen, mit ntfy-App testen. Checkliste 10b. Wer: `Stefan`.
- [ ] **Spendenlink**: PayPal.Me anlegen, Adresse in die .env. Checkliste 14a. Wer: `Stefan`.
- [ ] **Besucherzähler einschalten**: Passwort in die .env, einmal am PC und Handy anmelden. Checkliste 14b. Wer: `Stefan`.
- [ ] **Rechnungsbeträge** in `config/kosten.yaml` (Nachricht an einen Thread genügt). Checkliste 17. Wer: `beide`.
- [ ] **Karte bedienbarer machen** (Stefan 05.12., Screenshot Handy): [#97](https://github.com/elron27/loipenblick/issues/97) Hinweis unten schließbar, [#98](https://github.com/elron27/loipenblick/issues/98) Legende als Filter nach Zustand, [#99](https://github.com/elron27/loipenblick/issues/99) Loipen-Auswahlfeld schließbar (Schließen-Button, Escape, Tippen auf die Karte). Wer: `Claude` baut. [Thread „Erstelle Karten-Issues auf GitHub“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyLbVkjyLiCBrzCn8t4RChAm)

### Priorität 3: offene Entscheidungen für dich

- [ ] **Allgäu-Rest** (Befund [recherche-allgaeu-restgebiete-2026-11-30.md](recherche-allgaeu-restgebiete-2026-11-30.md)): Kempten und Leutkirch sind `nur_test` angebunden; Oberstaufen, Alpsee-Grünten, Bad Hindelang, Scheidegg, Schwangau, Nesselwang liefern den Status nur über Browser-Widgets. Soll bei den Betreibern (OYA media, green-solutions, eberl online) nach einer Liste gefragt werden? Wer: `Stefan` entscheidet, `Claude` schreibt den Entwurf.
- [ ] **Allgäu: Kempten und Leutkirch** ReqSeq-Texte (P38/E-27) um die beiden Städte ergänzen und Kempten/Leutkirch bei der Erlaubnis-Runde mitfragen. Wer: `Stefan` mit ReqSeq am PC.
- [ ] **Design-Vorschläge** aus der Impeccable-Prüfung (Filter am Handy, Startseite schlanker, alte Daten ehrlich zeigen, …). Stefan gab am 28.11. Punkt 1 (Liste einklappen) und 2 (Kartenfarben) frei; Punkt 2 samt größeren Markern ist erledigt (U50). Liste im Projektordner `impeccable-pruefung/vorschlaege.md`. Wer: `Stefan` wählt, `Claude` baut.
- [ ] **Lungau/Kärnten-Rest**: nur über bergfex erreichbar, anbinden oder lassen? Wer: `Stefan`.
- [ ] **Zugspitz Arena**: nur über Intermaps (Bezahldienst), anbinden oder lassen? Wer: `Stefan`.
- [ ] **seefeld-tourinfra**: Soll Seefeld auch den Loipenmanager ausdrücklich freigeben? Dann kurze Rückfrage an region@seefeld.com. Wer: `Stefan` entscheidet, `Claude` schreibt den Entwurf.

---

## 2. Beim nächsten NAS-Neustart in die .env aufnehmen

> **Nur die Namen stehen hier, nie die Werte.** Passwörter und Schlüssel gehören nur in die `.env` auf dem NAS, nicht in Nachrichten, nicht ins Repo. Nach dem Eintragen den Container neu erstellen ([nas-update.md](nas-update.md)). Vorlage mit Erklärung: [`.env.example`](../.env.example).

Jetzt:

- [ ] `LOIPEN_OEFFENTLICHE_URL` – die spätere Hauptadresse (`https://loipen-blick.de`). Ohne sie keine Sitemap und keine Meldung an Bing.
- [ ] `LOIPEN_ZAEHLER_PASSWORT` – eigenes Passwort, mindestens 12 Zeichen (Besucherzähler).
- [ ] `LOIPEN_SMTP_HOST`, `LOIPEN_SMTP_PORT`, `LOIPEN_SMTP_BENUTZER`, `LOIPEN_SMTP_PASSWORT` – jetzt schon nötig für die Absturz-Mails des Workers (B34), später auch fürs Mail-Abo.
- [ ] `LOIPEN_FEHLER_MAIL` (optional) – Empfänger der Absturz- und Fehler-Mails; leer = `LOIPEN_WAECHTER_MAIL`, sonst Impressum-Adresse.
- [ ] `LOIPEN_FEHLER_MAIL_STUNDEN` (optional, Standard 6) – Fehler-Mails höchstens so oft, 0 = nur bei Absturz.
- [ ] `LOIPEN_USER_AGENT` – Kontaktadresse statt Platzhalter (z. B. `service@loipen-blick.de`), damit Quellbetreiber uns erreichen.
- [ ] `CDSAPI_KEY` und `CDSAPI_URL` – Copernicus-Schlüssel für die Schneekarte (laut Stand 24.11. schon eingetragen, beim Neustart nur prüfen).

Wenn gewünscht:

- [ ] `LOIPEN_SPENDEN_URL` – PayPal.Me-Link.
- [ ] `LOIPEN_PUSH_PRAEFIX` – z. B. `loipenblick-` plus drei bis fünf zufällige Zeichen.

Später (Mail-Abo, Livegang):

- [ ] `LOIPEN_ABO_SCHLUESSEL`, `LOIPEN_ABO_ABSENDER`, `LOIPEN_ABO_MELDUNGEN_AN` – Mail-Abo und Meldungen.
- [ ] `LOIPEN_MELDUNGEN_AKTIV`, `LOIPEN_MELDUNGEN_OEFFENTLICH`, `LOIPEN_MELDUNGEN_VORAB_FREIGABE`, `LOIPEN_MELDUNGEN_STUNDEN` – Langläufer-Meldungen (E-46). Für die Testseite nur `LOIPEN_MELDUNGEN_AKTIV=true`, `OEFFENTLICH` bleibt bis zu Stefans Freigabe `false`. Der Sofort-Push geht an das vorhandene `LOIPEN_NTFY_URL`.
- [ ] `LOIPEN_DATENSCHUTZ_DATEI` – nur wenn du einen eigenen Datenschutztext nimmst.
- [ ] `LOIPEN_OEFFENTLICH=true` und Upload-Pfad der Hauptadresse – **erst am Livegang-Tag**.

---

## 3. Kontaktanfragen (Status, Frist)

Erlaubnis-Mails verschickt am 19.11.2026. **Frist: 11.12.2026.** Bei Schweigen zeigen wir die Quelle mit Quellenhinweis (Regel aus der Livegang-Planung). Einzelheiten und Wortlaute je Stelle in [kontaktliste.md](kontaktliste.md). „Wer“ nennt, wer den nächsten Schritt tut. Neue Anfragen und Antworten werden hier sofort eingetragen, mit Datum und Thread.

### Läuft, Antwort steht aus

| Stelle | Stand | Nächster Schritt / Frist | Wer | Thread |
|---|---|---|---|---|
| Chiemgau GmbH (Tremel) | 08.12. Nutzung erlaubt, nur nicht kommerziell; Datenexport mit Greensolutions abstimmen statt bisheriger Abfrage (Beleg B31) | Quelle bleibt `nur_test`. Mail an Lampl am 09.12. von Stefan gesendet; Antwort einpflegen | warten | [Thread „Trage Chiemgau-Freigabe ein“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyH1oL8NZkMZWqckLf75Z4mJ) |
| Tourist Info Sachrang (K. Vordermayer) | 09.12. Antwort: „schauen uns die Website an, sobald sie in Betrieb geht“. **Keine Freigabe**, keine Ablehnung | Kein Nachfassen (Quellen-Regel 19.11.). Schaut die Tourist Info nach Livegang selbst und meldet sich oder beschwert sich, Gespräch führen und Antwort hier eintragen. Quelle `sachrang` bleibt aktiv (Stefan 09.12.: „sachrang kann auf bleiben“), Erlaubnis weiter `ausstehend`, nicht `liegt_vor` | warten | [Thread „Trage Sachrang-Antwort ein“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyGEjePUCyDDyLts1sdru9HX) |
| Tegernseer Tal, Bayrischzell, Fischbachau, Aschau (Gemeinde), Tannheimer Tal, Faistenau, Berchtesgaden, Lungau | angefragt 19.11., keine Antwort | **11.12.**, dann mit Quellenhinweis zeigen; Tirol Werbung und Kaiserwinkl haben schon geantwortet | `beide` | [Thread „Plane Livegang der Loipen-Website“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5MRCcyBmjyEh5uYXPNmoqA) |
| Kufsteinerland | angefragt 19.11., keine Antwort; Impressum verbietet Datenbank-Speicherung | nach **11.12.** entscheiden, ob gezeigt wird | `Stefan` | [Thread „Bereite Datenschutz und Quellen-Bedingungen vor“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyThzi3MudFDrWewttLRbQyh) |
| Kaiserwinkl | erlaubt 24.11. mit Vorbehalt | Verband meldet sich wegen eines Widgets; dann neu entscheiden | warten | [Thread „Trage Kaiserwinkl-Freigabe ein“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy8uFwnaDGyHUiG3xjRBYMn8) |
| Seefeld | seefeld.com erlaubt 27.11.; `seefeld-tourinfra` nicht erwähnt | kurze Rückfrage an region@seefeld.com (Entscheidung oben) | `Stefan` | [Thread „Trage Seefeld-Freigabe ein“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyJLdpNrdH1b2cBQuE8Z5g9k) |

### Noch zu verschicken

| Stelle | Stand | Nächster Schritt | Wer | Thread |
|---|---|---|---|---|
| Kitzbüheler Alpen | nie angefragt, Adresse fehlt | Adresse im Impressum suchen, Mail anpassen und senden | `Stefan` sucht, `Claude` passt an | [Thread „Bereite Datenschutz und Quellen-Bedingungen vor“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyThzi3MudFDrWewttLRbQyh) |
| Bayerischer Wald (Tourismusverband Ostbayern), Fichtelgebirge | Mail-Entwurf fertig (`erlaubnis-mails-p44.md` im Projektordner `livegang/vorbereitung/`), Quelle `nur_test` | Adressen aus den Impressen einsetzen, senden | `Stefan` | [Thread „Binde Bayerischer Wald und Fichtelgebirge an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy7eeqpY8jt4qnqvFKbvMWBM) |
| Elf nie angefragte Quellen: St. Anton, Dolomiti NordicSki, Engadin, Davos Klosters, Goms, Gastein, Ramsau, infosnow.ch/MySwitzerland, Nassfeld, Steiermark, Kitzbüheler Alpen | Entwürfe in `erlaubnis-mails.md` im Projektordner `livegang/vorbereitung/`; Engadin, Davos, MySwitzerland, Nassfeld verbieten öffentliche Nutzung in ihren Bedingungen | Entscheidung oben, dann `Claude` passt Mails und `sources.yaml` an, `Stefan` verschickt | `beide` | [Thread „Bereite Datenschutz und Quellen-Bedingungen vor“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyThzi3MudFDrWewttLRbQyh) |
| Fränkische Schweiz, BayernCloud Tourismus (Bayern Tourismus Marketing) | Mail-Entwürfe fertig (`erlaubnis-mails-p46.md` im Projektordner `livegang/vorbereitung/`), Fränkische Schweiz `nur_test`, BayernCloud heute nicht parsbar (Widget über Intermaps, API-Spezifikation per robots.txt gesperrt) | Adressen aus den Impressen einsetzen, senden; bei BayernCloud danach ein Benutzerkonto auf data.bayerncloud.digital anlegen (Zugangsdaten nie in den Chat) | `Stefan` | [Thread „Finde alle Loipen in Bayern“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyAD3XLANeNC7h1wvBJcCnma) |
| Regionalentwicklung Oberland (REO-Cloud, Landkreis Miesbach) | Mail-Entwurf fertig (`erlaubnis-mails-reo.md` im Projektordner `livegang/vorbereitung/`), Quelle `nur_test`; Spendenlink und „nicht kommerziell“ vorher abstimmen | Entwurf prüfen und an info@regionalentwicklung-oberland.de senden | `Stefan` | [Thread „Ergänze Oberland-Loipen, Mail vorbereiten“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyS6KcCC23PxN2yg77icXAba) |
| Zillertal Tourismus | nicht angefragt (Impressum untersagt Speichern ohne Einwilligung) | erst nach Vorführung der Seite | `Stefan` | [Thread „Recherchiere neue Loipen-Regionen“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy5nPYo64evvvjqEwMdNseSp) |
| Lawinenwarndienste (Euregio, LWD Bayern, Salzburg) | nicht angefragt | vor Livegang der Schneekarte; `Claude` Entwurf, `Stefan` verschickt | `beide` | [Thread „Schneekarte-Sammeljob aufbauen“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyMqVFsnLaDtaUucUszm8WUA) |
| Stiftung Sicherheit im Skisport (Loipenportal), info@stiftung.ski | Mail-Entwurf fertig (`erlaubnis-mails-sis.md` im Projektordner `livegang/vorbereitung/`), nicht verschickt; Anbindung als `nur_test` läuft | Entwurf prüfen und absenden; öffentlich zeigen wir Schliersee, Immenstadt, Oberstaufen erst nach Zustimmung | `Stefan` | [Thread „Finde Loipen-Lücken über loipe.it“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy59u2utZQ3rqCCamSzVboab) |
| Widget-Betreiber Allgäu (OYA media, green-solutions, eberl online) | nicht angefragt | Entscheidung oben; bei Ja schreibt `Claude` den Entwurf | `Stefan` | [Thread „Binde restliche Allgäu-Gebiete an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyGtSFWdn4mLvJmx1gsifUhA) |
| Neu angebundene Quellen, die noch `nur_test` sind: Kempten und Leutkirch (PR #76), Ammergauer Alpen, Alpenwelt Karwendel, Kochel/Walchensee (PR #77) | angebunden, nicht angefragt | vor dem öffentlichen Zeigen anfragen; Adressen stehen in der Kontaktliste | `beide` | [Thread „Binde restliche Allgäu-Gebiete an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyGtSFWdn4mLvJmx1gsifUhA), [Thread „Binde Loipen Oberland (Tölz, Garmisch) an“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy3EKyJARw7QDUyij2Rq4v3z) |

### Erledigt, keine Anfrage mehr offen

- Tirol Werbung: erlaubt 23.11. (E-37). Seefeld seefeld.com: erlaubt 27.11. (E-45). Kaiserwinkl: erlaubt 24.11. (E-41).
- Achensee: abgelehnt 20.11., Quelle abgeschaltet (B30).
- Ortsseiten der Querprüfung (Zillertal, Innsbruck, Allgäu u. a.): stehen als `nur_test`, siehe Kontaktliste.

---

## 4. Backlog (später)

- [ ] Neue Schneebericht-Seiten automatisch finden: `statusseiten` (Tegernsee, Bayrischzell, Fischbachau) ist eine feste Liste; neue Loipen bleiben „unbekannt“, bis jemand sie einträgt. Idee: je Tour der Langlaufen-Liste `<slug>-1` probieren und warnen. Wer: `Claude`.
- [ ] **Dezember: zweiter Satz Schnappschüsse** mit echtem Schnee und echten Saisonwörtern (P18 AK 2). Wer: `Claude`.
- [ ] **Nur am NAS prüfbar:** Hyper-Backup-Ordner, echte .env, Push in der Handy-App, Dauerbetrieb. Wer: `Stefan`.
- [ ] **Workflow „Live-Prüfung“** einmal von Hand starten; optional Repo-Variable `LOIPEN_USER_AGENT`. Wer: `Stefan` (ein Klick auf GitHub unter „Actions“).
- [ ] **Let's Encrypt für die Hauptadresse** prüfen und „HTTP auf HTTPS“ an. Für test. läuft es schon. Wer: `Stefan`.
- [ ] **kontakt@ / service@-Weiterleitung** endgültig prüfen. Wer: `Stefan`.
- [ ] **UptimeRobot und Healthchecks** beim Livegang auf die Hauptadresse umstellen (für test. eingerichtet). Wer: `Stefan`.
- [ ] **Testlauf weiter beschleunigen** (Rest von [Issue #93](https://github.com/elron27/loipenblick/issues/93)): `speichere_zustand` fragt je Loipe zweimal den letzten Zustand ab (auch im Betrieb langsamer als nötig), `pytest-xdist` mit eigener Testdatenbank je Worker. Nur, wenn der CI-Lauf nach dem Abzug noch zu lang ist. Wer: `Claude`.
- [ ] **Mehr Angaben je Loipe für den Google-Index** ([Issue #54](https://github.com/elron27/loipenblick/issues/54)), Start Januar 2027 nach den ersten Search-Console-Daten. Wer: `Claude`.
- [ ] **SEO Phasen 3–5** (Themenseiten, Outreach beim ersten großen Schneefall, Messen). Noch nicht freigegeben. Wer: `Stefan` gibt frei.
- [ ] **Schneekarte:** 7 Tage Sammeln beobachten, Archive nachladen, danach vier Designs zur Auswahl. Wer: `Claude`, Auswahl `Stefan`.
- [ ] **Cookies mit Banner** nur, falls der Besucherzähler nicht reicht (E-14, B18). Wer: `Stefan` entscheidet.
- [ ] **Endziel: ganzer deutschsprachiger Raum** (DE, AT, CH, LI, Südtirol; Stefan 27.11.). Gesamtkarte in [recherche-neue-regionen-2026-11-27.md](recherche-neue-regionen-2026-11-27.md).
- [ ] **Etappe Mittelgebirge:** 1) Bayerischer Wald und 2) Fichtelgebirge erledigt (PR #59/#65, nur Testseite; tourinfra-Stammdaten für 328 Loipen und OSM-Auszug mit 48 Haltestellen, 48 Parkplätzen und 5 Verleihen gesammelt), 3) Folgerecherche ThüCAT/Thüringer Wald, Vorarlberg, Salzkammergut/Oberösterreich, Erzgebirge, 4) Outdooractive-Partnerzugang klären (Schwarzwald, Thüringer Wald), 5) Harz, Sauerland, Augsburg als Handangabe, Rhön und Alb zuletzt. Wer: `Claude`, Freigabe `Stefan`.
- [ ] **Januar nachprüfen (Bayern):** tourinfra-Kürzel `traunstein`, `waging`, `spessart`, `murnau` lieferten auch am 09.12. bei Schneefall eine leere Tabelle (Runde 36); nach Saisonstart im Januar noch einmal abfragen, sonst streichen. Wer: `Claude`. [Thread „Finde alle Loipen in Bayern“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyAD3XLANeNC7h1wvBJcCnma).
- [ ] **Bayern weiter schließen:** Lenggries/Tölzer Land (146 km in OSM), Oberallgäu, Westallgäu und Ostallgäu laufen in eigenen Threads; Inventur: [inventur-loipen.md](inventur-loipen.md), Wiederholung per `scripts/inventur.txt`. Stand 02.12.: Rhön, Frankenwald, Oberpfälzer Wald, Samerberg, frankenjura.com ohne parsbare Statusquelle (Bestandsaufnahme Abschnitt 3), nur OSM-Lage.  Wer: `Claude`, versenden `Stefan`. [Thread „Finde alle Loipen in Bayern“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGyAD3XLANeNC7h1wvBJcCnma).
- [ ] **Augsburg (im Hinterkopf):** Gemeint sind die Loipen der Stadt Augsburg ([augsburg.de/freizeit/sport/wintersport/langlaufen](https://www.augsburg.de/freizeit/sport/wintersport/langlaufen)), Stefan 29.11. Kein Online-Status, daher als Gebiet mit Handangaben und Hinweis „wird nur bei ausreichend Schnee gespurt“. Anzeigen erst, wenn die Schneehöhe in Augsburg über 15 cm liegt (DWD-Station Augsburg); sonst nur als Info. Braucht eine kleine Anforderung (Gebiet nur ab Schneehöhe zeigen). Wer: `Claude`, Freigabe `Stefan`.
- [ ] **Erlaubnis-Mails** an Bayerischer Wald und Fichtelgebirge vor dem öffentlichen Zeigen. Entwurf fertig (Projektdateien `livegang/vorbereitung/erlaubnis-mails-p44.md`, nennt den tourinfra-Weg wegen der Chiemgau-Rückfrage), Adressen aus dem Impressum einsetzen. Wer: `Stefan` versendet.
- [ ] **Oberland, Rest** (Lenggries, Bad Tölz/Tölzer Land, Garmisch-Partenkirchen, Jachenau, Murnau/Staffelsee, Weilheim/Schongau; Holzkirchen seit 09.12. über die REO-Cloud, P52): kein eigener Online-Status gefunden (Einzelheiten in [recherche-oberland-2026-11-30.md](recherche-oberland-2026-11-30.md)). Nächster Schritt: die Gebiete mit Loipenlage aus OpenStreetMap/Waymarked Trails und ohne Status aufnehmen, sobald Stefan das will; Tourismusstellen fragen, ob es einen Loipenmanager gibt. Wer: `Stefan` entscheidet, `Claude`.
- [ ] **Erlaubnis-Mails** an Ammergauer Alpen, Alpenwelt Karwendel und Tourist Information Kochel vor dem öffentlichen Zeigen (Adressen aus den Impressen einsetzen, Entwurf nach Vorbild `erlaubnis-mails-p44.md`). Wer: `Stefan` versendet, `Claude` bereitet vor.
- [ ] **Hosts `www.loipenportal.de`, `www.freudenstadt-loipen.de`, `www.biosphaere-alb.com`, `www.hochschwarzwald.de`** in der Cloud-Umgebung „loipenblick“ ergänzen (Schnappschüsse laufen sonst nur über den Workflow). Wer: `Stefan`. [Thread „Finde alle Loipen in Baden-Württemberg“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy3ctfsyXrSeUwnHV9XEyUkQ)
- [ ] **Hosts `www.alpenwelt-karwendel.de` und `www.zwei-seen-land.de`** in der Cloud-Umgebung „loipenblick“ ergänzen (Schnappschüsse laufen sonst nur über den Workflow). Wer: `Stefan`.
- [x] **Baden-Württemberg anbinden** (07.12., PR #85 gemergt) (Stefan 2.12.: alles anbinden, was geht, auch mit Status; erst Machbarkeit prüfen, dann fragen). Angebunden als `nur_test` (P49–P51, PR #85): Nordschwarzwald (Verein Freudenstadt 12 Loipen, Loipenportal 39 Loipen), Schwäbische Alb (Sphäre-Online, 42 Loipen in 11 Gebieten) und Hochschwarzwald (140 Loipen, nur Stammdaten, Zustand erst nach Zustimmung). Offen: Zustand Hochschwarzwald/Feldberg/Belchen/Baiersbronn (toubiz, Intermaps, Outdooractive), Odenwald/Hohenlohe/Bodensee-Hinterland nach der OSM-Inventur des Bayern-Threads; zweiter Schnappschuss im Januar mit echten Zuständen. Recherche: [recherche-baden-wuerttemberg-2026-12-02.md](recherche-baden-wuerttemberg-2026-12-02.md). Wer: `Claude`. [Thread „Finde alle Loipen in Baden-Württemberg“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy3ctfsyXrSeUwnHV9XEyUkQ)
- [ ] **Erlaubnis-Mails BW versenden** (Stiftung Sicherheit im Skisport/loipenportal.de, Loipenförderverein Freudenstadt, Sphäre-Online, Hochschwarzwald Tourismus): Entwürfe fertig in [erlaubnis-mails-bw-2026-12-02.md](erlaubnis-mails-bw-2026-12-02.md) (Projektdatei `livegang/vorbereitung/erlaubnis-mails-bw.md`), Adressen aus den Impressen eingesetzt. Wer: `Stefan` versendet. [Thread „Finde alle Loipen in Baden-Württemberg“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy3ctfsyXrSeUwnHV9XEyUkQ)
- [ ] **Loipendaten ohne „unbekannt“, Baden-Württemberg** (Ziel Stefan 09.12.: Parkplatz überall, dazu Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht gefüllt; abgeleitete Werte gekennzeichnet, sonst ehrlicher Hinweis). Prüfskript `scripts/pflichtfelder.py` (D28, Tirol-Thread) gilt für alle Regionen. Stand 09.12. abends (Fixture-Seite): Baden-Württemberg 260 Loipen; offen Parkplatz 108 (vorher 260), Parkgebühr 225, Länge 20, Schwierigkeit 57, Technik 4, Rundkurs 106, Flutlicht 100. Hochschwarzwald (140) hat Parkplatz, Technik, Rundkurs, Flutlicht, Startpunkt; dort fehlt nur die Gebühr (117) und 2× Technik. Nächste Etappen: (1) Nordschwarzwald, Alb und Allgäu-BW brauchen Startpunkte (Handrecherche, `config/stammdaten/hand.yaml`), dann Parkplätze aus OSM (Auftrag `osm --region …`); (2) Parkgebühren je Gebiet von Hand (Gemeinde-/Tourismusseiten); (3) ehrliche Hinweise für alles, was nicht zu finden ist. Läuft täglich 7, 12 und 17 Uhr. Wer: `Claude`. [Thread „Fülle Loipendaten: Baden-Württemberg“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy47L9958yQmJHhagrY6UYTE)
- [ ] **Ausbau weiterer Regionen** (Südtirol-Rest, Kärnten, Schweiz) nach dem Livegang.
- [ ] **Langläufer-Meldungen** (Stufe 1, in Arbeit seit 05.12.: Anforderungen M1–M10, dann Designs, dann Bau nur für die Testseite) und **Betreiber-Seite** (Stufe 2) laut [Plan](https://claude.ai/artifact/GwLAg49otjcm44W16PKBJb); später Englisch/Italienisch und Hinweis „Langläufer melden anders“. Nicht übernommen von loipe.it: Konto, Fotos, native App, weltweiter OSM-Import. Am 05.12. komplett gebaut, abgeschaltet (Design B eingeklappt, von Stefan gewählt). Nächster Schritt Stefan: auf der Testseite `LOIPEN_MELDUNGEN_AKTIV=true` setzen und ausprobieren; öffentlich erst nach eigener Freigabe. `.env`-Namen siehe Abschnitt 2. Wer: `Claude`, Freigabe `Stefan`. [Thread „Plane Nutzerkommentare zum Loipenzustand“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=cmsg_01DKFdFAarXDXNkyNmJP3vGy3PsUWwVHUjAd3jRaM3vcS1).

---

## 5. Erledigt
- [x] 10.12. Offene PRs zusammengeführt (#108, #109, #110, #113, #117, #119, #123, Konflikte gelöst) und `.gitattributes` mit `merge=union` für `schnappschuss-protokoll.txt`, damit das Protokoll nicht mehr bei jedem PR kollidiert – Thread „Merge offene PRs und Konflikte lösen“
- [x] 09.12. Antwort der Tourist Info Sachrang eingetragen: schaut die Website nach Livegang an, keine Freigabe, kein Nachfassen; Kontaktliste und Abschnitt 3 ergänzt
- [x] 09.12. Rote Tests auf main repariert: U32-Startseite brauchte mit inzwischen 2596 Loipen unter 4-facher CPU-Drosselung 3,3 s (Grenze 3,0 s, kein Flackern); Ursache Unschärfe und Einblend-Animation je Listenzeile, jetzt flach (ca. 0,9 s). Issue-99-Tippfläche 43,99 px: Einblend-Animation der Kartenauswahl entfernt. Grenzwerte unverändert.
- [x] 09.12. Dezember-Nachprüfung Bayern (Runde 36): Passauer Land mit Büchlberg und Geiersberg als `nur_test`-Quelle angebunden (2 Loipen, übrige 50 schon über Bayerischer Wald); Traunstein, Waging, Spessart, Murnau weiter leer; alle angebundenen Bayern-Loipen am Morgen noch „geschlossen“ – PR #112
- [x] 09.12. Mail an Greensolutions (Lampl) wegen Chiemgau-Datenexport von Stefan gesendet; Spendenlink bleibt, Abruf läuft weiter – PR #106
- [x] 08.12. Chiemgau GmbH erlaubt Loipendaten nur nicht kommerziell, Beleg `docs/erlaubnisse/chiemgau-2026-12-08.md`, B31 AK 7, Quelle bleibt `nur_test`, Mailentwurf an Greensolutions (Lampl) vorbereitet – PR #106
- [x] 02.12. Loipenportal (SIS) als `nur_test`-Quelle angebunden (P48, Schliersee + Allgäu: Immenstadt, Sonthofen, Blaichach, Oberstaufen), ReqSeq-Anforderung SR-e05530 angelegt – PR #82
- [x] 09.12. Karte: unbekannter Status ohne Strichelung (Marker, Bündel, Strecken durchgezogen, Legende), Vorher/Nachher in `karte-ungestrichelt/` – PR folgt

Neueste oben. Vor dem 19.11. nur die großen Schritte.

- [x] 09.12. Regionalentwicklung Oberland (REO-Cloud, Landkreis Miesbach) als `nur_test`-Quelle angebunden (P52): 75 Loipen mit Status, neu Holzkirchen (10), Waakirchen, Valley, Warngau, Otterfing, Weyarn; Fetcher kann jetzt POST; Recherche [recherche-reo-oberland-2026-12-09.md](recherche-reo-oberland-2026-12-09.md) – dieser PR
- [x] 09.12. Live-Pruefung: HTTP 403 einer Quelle (kleinwalsertal.com sperrt den Runner) ist nur noch eine Warnung im Bericht, der Lauf bleibt grün; Test in `test_testumgebung.py` – PR (dieser)
- [x] 30.11. Allgäu-Restgebiete geprüft (Liste von loipen-allgaeu.de, 46 Seiten per Schnappschuss) und Kempten sowie Leutkirch als Ortsseiten `nur_test` angebunden – dieser PR
- [x] 05.12. Langläufer-Meldungen Anzeige nach Design B (eingeklappt, von Stefan gewählt): Zeitleiste, Formular „Ich war heute da“, beanstanden, auf Loipen- und Gebietsseite; 6 Browser-Tests – PR #101
- [x] 05.12. Stefan wählte Design B für die Langläufer-Meldungen, Wunsch: eingeklappt
- [x] 05.12. Langläufer-Meldungen Webspace- und NAS-Teil gebaut (abgeschaltet): meldung/meldungen/beanstanden/moderation.php, Übernahme fester Felder, Migration 0014, Datenschutz und Regeln; 55 neue Tests grün – PR #101
- [x] 05.12. Anforderungen Langläufer-Meldungen angelegt und von Stefan freigegeben: E-46, N-45, N-46, M1–M10, Umfang und Filter `meldungen` – PR #101
- [x] 05.12. Plan „Langläufer-Meldungen und Abgleich mit loipe.it“ erstellt (Blindspot-Pass, Abgrenzung zu U17, Architektur über `abo/`, Funktionsvergleich, verbesserter Prompt); von Stefan als Auftrag übernommen – PR #101
- [x] 05.12. Karte: Hinweis unten schließbar ([Issue #97](https://github.com/elron27/loipenblick/issues/97)), Legende als Zustandsfilter ([#98](https://github.com/elron27/loipenblick/issues/98)), Loipen-Auswahlfeld schließbar per Knopf, Escape und Tippen auf die freie Karte ([#99](https://github.com/elron27/loipenblick/issues/99)); U50 AK 4–6, 19 Playwright-Tests grün. Stefan gibt Vorher/Nachher (Projektordner `karte-issues-97-99/`) vor dem Merge frei – PR (diese)
- [x] 09.12. Talprofil: Verbindungslinien und Querstriche sind weg, die senkrechten Stiele der Stecknadeln bleiben (Stefan 09.12.: wichtiges Designelement). Namen stehen mittig über ihrer Nadel, lange Namen brechen um oder werden gekürzt (voller Name im Tooltip), nie seitlich verschoben (U33 AK 2). Vorher/Nachher in `talsicht-striche-2/`; Freigabe von Stefan steht aus – PR #107
- [x] 07.12. Talprofil: Namen rücken zuerst nach oben statt zur Seite, damit die feine Verbindungslinie ("Streifen" bei Schönau a. Königssee) nicht mehr entsteht (U33); Vorher/Nachher im Projektordner `talsicht-streifen/`, Freigabe von Stefan steht aus – PR (diese)
- [x] 03.12. Talprofil: kleine Striche unter den Ortsnamen entfernt ([Issue #94](https://github.com/elron27/loipenblick/issues/94)). Die Verbindungslinie zur Nadel gibt es nur noch, wenn der Name sonst einer anderen Nadel näher stünde (U33 AK 2); Stefan hat Vorher/Nachher am 03.12. freigegeben – PR (diese)
- [x] 03.12. Testlauf beschleunigt ([Issue #93](https://github.com/elron27/loipenblick/issues/93)): die Beispieldaten werden einmal geladen und danach als Abzug zurückgespielt (21 s → 0,15 s je Test). Weitere Wege aus dem Issue (schnelleres `speichere_zustand`, `pytest-xdist`) bleiben offen, falls der CI-Lauf noch zu lang ist – PR (diese)
- [x] 30.11. Frühstart verworfen (Stefan): kein Schalter für einen Livegang vor dem 11.12., PR #83 geschlossen. Livegang bleibt wie geplant nach der Antwortfrist – PR (diese)
- [x] 30.11. Aufgabenseite für Stefan (abhakbar, nach Dauer, mit Abhängigkeiten und kritischem Pfad zum Livegang): https://claude.ai/artifact/De32XcMwwvhvkXQMtFxqia; Befund: die elf nie angefragten Quellen stehen auf `ausstehend` und wären beim Livegang öffentlich – PR (diese)
- [x] 02.12. Bayern-Bestandsaufnahme und Inventur: OSM-Inventur Bayern/Baden-Württemberg (Workflow `Inventur`), tourinfra-Probe mit 84 Kürzeln (neu: Fränkische Schweiz, 7 Loipen, nur Testseite), 43 OSM-Lage-Gebiete ohne Status (P46, P47, nur Testseite) – PR #87
- [x] 07.12. Baden-Württemberg angebunden (PR #85, `nur_test`, P49–P51): Nordschwarzwald 51 Loipen mit Status, Schwäbische Alb 42, Hochschwarzwald 140 ohne Status. Offene Restpunkte stehen in der Aufgabe „Baden-Württemberg anbinden“ und in den BW-Mails.
- [x] 30.11. Oberland angebunden (P45, nur Testseite): Ammergauer Alpen (27 Loipen, tourinfra), Alpenwelt Karwendel (15 Loipen Mittenwald/Krün/Wallgau, neuer Adapter), Kochel am See und Walchensee (2 Loipen); sieben neue Gebiete, drei Regionen; Recherche aller Orte zwischen Tegernsee und Allgäu in [recherche-oberland-2026-11-30.md](recherche-oberland-2026-11-30.md) – PR #77
- [x] 30.11. Oberaudorf und Kiefersfelden ergänzt (zwei neue Gebiete, Region Bayerisches Inntal): 6 Loipen Oberaudorf (zus. 10,5 km), Mühlau/Dörfl (8,2 km, am Café Dörfl) und Laiming (3 km) Kiefersfelden, von Hand aus den Tourismusseiten; kein Loipenbericht vorhanden, Status „unbekannt“, Mühlau und Laiming laut Betreiber „geschlossen bis Saison 2026/27“; nur Testseite (Adapter `handloipen`) – PR folgt
- [x] 30.11. Projektplan: Abschnitte „Offen bei Stefan“ und „Kontaktanfragen (Status, Frist)“ mit Thread-Links angelegt, Regel in AGENT.md Abschnitt 7 und CLAUDE.md 13a – PR (diese)
- [x] 29.11. Fischbachau „Kleine Runde Hundham“ zeigte „unbekannt“ statt „geschlossen“: ihre Schneebericht-Seite (`a-kleine-runde-hundham-1`) stand nicht in `statusseiten`. Eingetragen, Regressionstest mit echtem Schnappschuss; Bayrischzell und Tegernsee geprüft, dort fehlt keine Seite – PR (diese)
- [x] 29.11. Modellwahl je Aufgabentyp ausgewertet (PRs #2–#72, alles lief auf Opus 5.5) und in AGENT.md festgehalten, CLAUDE.md Regel 2a; Stefan wählt Sonnet 5.5 als Standard, Koordinator hat die Projekteinstellung umgestellt – PR #73
- [x] 29.11. Parkinfo je Gebiet ohne festen Parkplatz (D26, Stefans Ja vom 29.11.): neues Feld `parken_gebiet`, Anzeige unter Anreise auf Gebiets- und Loipenseite, Saisonprüfung; eingetragen Tannheimer Tal (Tannheimer Tal Ticket) und Oberstdorf (Mautstraße Rohrmoos) – PR #71
- [x] 28.11. Karte und Talprofil: geschlossen auf der Karte rot mit Kreuz, im Talprofil sanft im Eis-Ton (Stefan 29.11.), ohne Angabe hell gestrichelt, Legende, Marker mit 44-px-Tippfläche (U50) – PR #63
- [x] 28.11. Loipengebühren Tirol-Lücken und Kärnten (Etappe 4): Kitzbühel jetzt kostenlos, Wipptal kostenlos, Paznaun 9 €, Hall-Wattens (Rinn kostenlos), Weissensee 9 € – PR #69
- [x] 28.11. Recherche neue Regionen; Bayerischer Wald (253 Loipen) und Fichtelgebirge (75 Loipen) angebunden, zuerst nur auf der Testseite (P44); Anbindung von Stefan am 28.11. freigegeben – PR #59, #65
- [x] 28.11. Loipen-Recherche: Link-Prüfung aller 53 Webcam-/Verleih-Links (4 korrigiert, feratel-Player durch Ansichtsseiten ersetzt), Etappe 6 (Silberregion Karwendel, Hinterriß) und Etappe 7 (Pontresina, Samedan, Zernez, Davos, Klosters, Obergoms, Toblach) – PR #66
- [x] 30.11. Bergerfeld (Sachrang) lag auf der Karte am Berg: alte Stammdaten-Koordinaten (2,6 km neben der OSM-Strecke) auf den Start der Strecke im Tal gesetzt, Regressionstest prüft alle Stammdaten-Koordinaten gegen OSM-Strecken – PR #78
- [x] 28.11. Loipen-Recherche Etappe 5: acht Sachrang-Webcams (terra-hd, u. a. Blick über die Loipe), Webcams Ruhpolding und Bad Wiessee; Gebietsseite zeigt alle von Hand gepflegten Webcams; Verleih-Lücken Tegernsee bis Kufsteinerland weiter offen – PR #66
- [x] 28.11. Loipengebühren Schweiz (Etappe 3): 21 Gebiete (Engadin, Davos-Klosters, Goms, Saastal, Adelboden, Kandersteg, Lenk, Jaunpass, Gstaad, Lenzerheide), Preise in CHF im Text – PR #68
- [x] 28.11. Loipengebühren Südtirol (Etappe 2): Antholz, Gsies, Toblach, Niederdorf, Sexten, Seiser Alm – PR #67
- [x] 28.11. Parken und Loipengebühren recherchiert: 26 Gebiete neu mit Loipengebühr (jetzt 40), u. a. Seefeld/Leutasch, Ötztal, Pitztal, Osttirol, Zugspitz Arena, Tannheimer Tal, Gastein, Ramsau, Tauplitz, Inzell, Chieming; Parkplatz Aschauerweiher; Saisonprüfung liest „Euro 12,00“ – PR #64
- [x] 28.11. Nutzungsbedingungen aller öffentlich gezeigten Quellen geprüft (Tabelle mit Risiko und Empfehlung), Datenschutz-Vorlage mit dem Code abgeglichen: Online-Ortssuche (Photon) ergänzt und in der CSP freigegeben, Standort und Browser-Speicher präzisiert – [datenschutz-und-quellen.md](datenschutz-und-quellen.md), PR #62
- [x] 27.11. Loipen-Recherche Etappe 4: St. Johann, Seefeld, Leutasch, Tux, Gerlos, Verleih Ruhpolding/Berchtesgaden, Webcams Pillerseetal – PR #61
- [x] 27.11. Worker-Absturz behoben (Loipenseite scheiterte an OSM-Parkplätzen ohne Gebühr, Absturz bei jedem Start; kaputte Einzelseiten stoppen den Lauf nicht mehr). Log zusätzlich in `logs/worker.log` (rotierend), Mail mit Traceback und Log bei Absturz, hartem Abbruch und gesammelten Fehlern, Geheimnisse geschwärzt; ein Fehler im ersten Lauf beendet den Container nicht mehr (B34) – PR #60
- [x] 27.11. Loipen näher recherchiert, Etappen 1–3 (Tegernsee bis Fuschlsee, Berchtesgaden, Kitzbüheler Alpen, Wilder Kaiser, Pillerseetal, Alpbachtal, Wildschönau): 36 Webcams, 10 Verleihe, Gebühren, Merkmale Einkehr/Familie; neue Felder Hunderegel und beleuchtete Loipen (D25) – PR #57
- [x] 27.11. Besucherzähler zeigt Herkunft und Gerät – PR #52
- [x] 27.11. Seefeld erlaubt Loipenstatus von seefeld.com – PR #55
- [x] 26.11. Eigene Seiten je Gebiet und Loipe, Sitemap, robots.txt, IndexNow (SEO Phase 1+2) – PR #53
- [x] 25.11. Achensee endgültig abgelehnt, nur noch auf der Testseite – PR #51
- [x] 25.11. Besucherzähler ohne Cookies – PR #50
- [x] 25.11. Design-Prüfung: Kontrast, Tippflächen, Feldränder – PR #49
- [x] 24.11. Kaiserwinkl erlaubt – PR #48
- [x] 24.11. Mehr Daten je Loipe: tourinfra-Stammdaten, OSM-Routen, Webcams Bayrischzell, Saisonprüfung – PR #47
- [x] 23.11. Schneekarte: Sammel-Job, Datenmodell, ERA5-Land – PR #43, #45
- [x] 23.11. Tirol Werbung erlaubt tirol.at – PR #44
- [x] 21.11. Antwort an Chiemgau GmbH verschickt – PR #42
- [x] 20.11. Worker robuster (Wiederholungen, tote Seiten) – PR #40
- [x] 20.11. Achensee abgeschaltet nach Absage – PR #41
- [x] 20.11. Chiemgau nur Testseite – PR #39
- [x] 20.11. Benachrichtigung je Loipe, Push ohne Konto – PR #38
- [x] 20.11. Allgäu über Ortsseiten – PR #37
- [x] 20.11. Strecken und Parkplätze aus OpenStreetMap – PR #35
- [x] 20.11. Spendenlink eingebaut – PR #34
- [x] 19.11. Testseite test.loipen-blick.de läuft (FTPS-Upload, Let's Encrypt für test., UptimeRobot, Healthchecks)
- [x] 19.11. 15 Erlaubnis-Mails verschickt
- [x] 19.11. netcup Webhosting 1000 bestellt, Domain loipen-blick.de, AVV abgeschlossen – PR #24
- [x] 19.11. Plausibilitätsprüfung und Erlaubnis-Status je Quelle – PR #26, #27
- [x] 19.–20.11. Ortsseiten Tirol zur Querprüfung – PR #28, #29, #31, #32
- [x] 14.11. Schweiz, Liechtenstein, St. Anton, Kärnten, Steiermark – PR #20, #22, #23
- [x] 13.11. Livegang Teil 1: Upload, Impressum, Datenschutz, Hinweise – PR #13, #14
- [x] 13.11. Mail-Abo, Statistik, Handy-App, Südtirol, Standort und Talprofil – PR #11, #15–#18
- [x] 12.11. Ausbaustufe 1: Tirol, Kitzbühel, Salzburger Umland, Berchtesgaden – PR #8, #10
- [x] 11.–12.11. Zusammenarbeitsregeln, Tests für alle V1-Anforderungen, Testumgebung ohne NAS – PR #5, #6, #7
- [x] 9.11. Gerüst, Anforderungen als ReqSeq, erste Seite – PR #1–#4
