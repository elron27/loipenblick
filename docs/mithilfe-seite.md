# Mitmach-Seite für die Handrecherche (E-47)

Eine versteckte Seite auf der **Testseite**, auf der Stefan fehlende Pflichtfelder von Hand ergänzt, am Handy und mit Quelle.

## Aufruf und Schutz

- Adresse: `<Testseite>/mithilfe/` (nicht verlinkt, `noindex`, von `robots.txt` der Testseite ausgeschlossen).
- Passwort aus `LOIPEN_MITHILFE_PASSWORT` (mindestens 12 Zeichen, steht nur in der `.env` am NAS). Auf dem Webspace liegt nur ein PBKDF2-Wert. Nach der Anmeldung merkt sich das Handy ein signiertes Token (30 Tage); fünf falsche Passwörter je Stunde und Anschluss sperren die Anmeldung.
- Auf der öffentlichen Seite (`LOIPEN_OEFFENTLICH=true`) und ohne Passwort entsteht der Ordner `mithilfe/` nie, ein alter Ordner wird beim nächsten Lauf gelöscht.
- Die Eingaben liegen auf dem Webspace in `mithilfe/daten/` (gesperrt durch `.htaccess` und durch `<?php exit; ?>` in der Datei, Upload überträgt sie nie).

## Was die Seite zeigt

Gebiete mit offenen Pflichtfeldern (dieselben Regeln wie `scripts/pflichtfelder.py`), die meistbesuchten zuerst (`config/mithilfe.yaml`, dann nach Zahl der offenen Punkte). Je Gebiet:

- **Parkplätze**: Gebühr (kostenlos oder Text und Betrag je Tag) für Parkplätze ohne Gebühr; neuer Parkplatz mit Name und Koordinate, wenn Loipen noch keinen haben.
- **Loipen**: Schwierigkeit, Technik, Rundkurs, Flutlicht, Länge; je Feld auch „Quelle nennt nichts“ (nur mit Link als Quelle). „Gilt für alle Loipen im Gebiet“ setzt einen Wert einmal für alle.
- Gespurt, Klassisch und Skating sind Tageswerte der Quelle und werden nie abgefragt.

Jede Eingabe braucht eine **Quelle** (Link oder Freitext wie „Telefonat Tourist-Info“). Das Datum setzt die Seite selbst. Die Quelle wird je Wert gespeichert (`quelle`, `quelle_url`, `geprueft_am`).

## Von der Eingabe zur Seite

1. Stefan speichert auf der Seite. „Eingaben exportieren (JSON)“ lädt alle Eingaben herunter.
2. `python scripts/mithilfe_uebernehmen.py --datei <export.json>` oder `LOIPEN_MITHILFE_PASSWORT=… python scripts/mithilfe_uebernehmen.py --abholen https://test.loipen-blick.de` schreibt `config/loipenfelder/mithilfe-stefan.yaml`: Loipenwerte unter `quellen`, Gebietsvorgaben unter `gebiete`, Parkplätze unter `parkplaetze`, der Beleg je Feld unter `belege`. Die Handschicht füllt nur Lücken, Quellen gehen vor (`loipen/loipenfelder.py`, `loipen/konfig.py`).
3. PR mit der Datei, nach dem Merge zeigt der nächste Lauf die Werte (Herkunft „von Hand“ mit Quelle und Datum) und der Punkt verschwindet aus der Liste.

## Nachprüfung der Quellen

`scripts/mithilfe_nachpruefung.py` ruft jede Quell-URL der Handschicht erneut ab, vergleicht die Fundstellen (Zeilen mit Gebühren, Schwierigkeit, Technik, Längen; Menüs und Fußleisten zählen nicht) mit dem Stand in `config/mithilfe-pruefstand.json` und schreibt einen Bericht. Der Workflow „Mithilfe-Nachpruefung“ läuft montags und öffnet bei einem Befund ein GitHub-Issue; der Prüfstand liegt auf dem Branch `mithilfe-pruefstand`. Freitext-Quellen ohne Link (Telefonat) lassen sich nicht prüfen. Nach Sichtung: Werte anpassen und `--stand-aktualisieren` ausführen.

Getestet in `tests/test_mithilfe.py` (PHP-Schutz, Speichern, Export, Handschicht, Nachprüfung, Generator, Upload).

## Entwicklermodus auf der Loipenseite (E-47)

Wer sich unter `/mithilfe/` angemeldet hat (Token im Browser), sieht auf jeder Loipenseite der Testversion (`#/loipe/<id>`, ganz unten) das aufklappbare Feld „Mithilfe: Angabe zu dieser Loipe ergänzen“. Ohne Anmeldung erscheint nichts; auf der öffentlichen Seite nie (`daten.json` meldet `"mithilfe": true` nur auf der Testseite).

- Angaben: GPX-Datei (Upload, bis 1,5 MB), GPX-Link, Parkplatz mit Gebühr (bekannter oder neuer mit Koordinate), Schwierigkeit, Technik, Rundkurs, Flutlicht, Länge, freie Notiz (3 bis 500 Zeichen). Die **Quelle** ist immer Pflicht, das Datum setzt die Seite.
- Die Loipe muss nicht mehr „offen“ sein: `mithilfe/ziele.php` (vom Generator geschrieben) nennt alle Loipen und Gebiete.
- Der Export (`scripts/mithilfe_uebernehmen.py`) schreibt `gpx_url` (mit Beleg) und `notizen` (`text`, `geprueft_am`, `url`) in `config/loipenfelder/mithilfe-stefan.yaml`. GPX-Links und Notizen werden nicht automatisch angezeigt; Claude wertet sie danach aus.

- Die hochgeladene GPX-Datei steckt im Export (Base64); `scripts/mithilfe_uebernehmen.py` legt sie als `config/loipenfelder/gpx/<quelle>-<schluessel>.gpx` ab und trägt `gpx_datei` mit Beleg in die Handschicht ein. Listen der Seite enthalten nur Name und Größe.
