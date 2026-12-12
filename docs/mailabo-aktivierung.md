# E-Mail-Abo auf loipen-blick.de einschalten (E-18)

Stand 11.12.2026. Der Code ist fertig und getestet (`tests/test_abo_php.py`, `test_mailabo.py`, `test_abo_ui.py`). Er bleibt aus, bis in der NAS-`.env` zwei Werte stehen: `LOIPEN_ABO_SCHLUESSEL` und `LOIPEN_ABO_ABSENDER` (dazu `LOIPEN_OEFFENTLICHE_URL`, die schon gesetzt ist). Erst dann entsteht der Ordner `abo/` und die Formulare „Per E-Mail benachrichtigen“ erscheinen bei jeder Loipe und jedem Gebiet.

## Wie es funktioniert (kurz)

1. Besucher trägt seine Adresse ein. Das PHP auf dem netcup-Webspace schickt per `mail()` einen Bestätigungslink (Double-Opt-In).
2. Nach Klick liegt das Abo in einer Warteschlange auf dem Webspace. Das NAS holt sie bei jedem Lauf (alle 60 Minuten) per HTTPS ab und speichert sie in der Datenbank.
3. Wenn eine Loipe öffnet, frisch gespurt wird oder schließt, verschickt das NAS die Mail über den SMTP-Zugang (`LOIPEN_SMTP_*`), höchstens eine pro Person und Lauf, mit Abmeldelink.

Ohne SMTP kommen Bestätigungsmails trotzdem an (die sendet der Webspace), aber keine Alarme. Deshalb gehört SMTP dazu.

## Schritte für Stefan (ein Schritt, dann melden)

1. **Postfach anlegen**: im netcup-CCP unter E-Mail ein Postfach `abo@loipen-blick.de` anlegen. Das Passwort nur dort und später in der NAS-`.env`, nie im Chat.
2. **Schlüssel erzeugen**: am NAS (SSH) oder PC `openssl rand -hex 32` ausführen. Das Ergebnis ist `LOIPEN_ABO_SCHLUESSEL`. Nirgends sonst ablegen.
3. **`.env` am NAS ergänzen** (Namen, Werte nur lokal):
   - `LOIPEN_ABO_SCHLUESSEL` (aus Schritt 2)
   - `LOIPEN_ABO_ABSENDER=abo@loipen-blick.de`
   - `LOIPEN_SMTP_HOST` (bei netcup meist `mx….netcup.net`, genau im CCP beim Postfach nachsehen), `LOIPEN_SMTP_PORT=465`, `LOIPEN_SMTP_BENUTZER=abo@loipen-blick.de`, `LOIPEN_SMTP_PASSWORT`, `LOIPEN_SMTP_STARTTLS=false` (bei Port 587: `true`)
   - optional `LOIPEN_ABO_MELDUNGEN_AN` (Standard `service@loipen-blick.de`; steht dort ein anderer Wert, ersetzt er den Standard; leer = Impressum-Adresse)
4. **Container neu erstellen** (Container Manager, Projekt neu erstellen; nicht nur neu starten, siehe nas-update.md). Nach dem nächsten Lauf (bis 60 Minuten, oder Lauf von Hand) liegt `abo/` auf dem Webspace.
5. **PHP prüfen**: im netcup-CCP für loipen-blick.de PHP ab 8.1 einstellen; `https://loipen-blick.de/abo/ziele.php` soll leer (nicht der Code) erscheinen.
6. **Selbsttest**: bei einer Loipe „Per E-Mail benachrichtigen“ mit eigener Adresse. Bestätigungsmail abwarten (Spam prüfen), Link anklicken, „Bestätigen“ drücken. Danach im NAS-Log nach dem nächsten Lauf: „Abgleich: 1 neu“.
7. **Abmelden testen**: Link in einer Mail klicken.

Erst nach Schritt 6 und 7 ist das Abo für Besucher verlässlich. Die Datenschutzerklärung enthält den Abschnitt „E-Mail-Benachrichtigung“ automatisch, sobald das Abo aktiv ist.

## Bekannte Grenzen

- Die Testseite (`test.loipen-blick.de`) hat kein Abo mehr; Links würden sonst auf die Hauptseite zeigen.
- `nur_test`- und abgelehnte Quellen lösen nie Abo-Mails aus (B30).
- Reicht der netcup-Tarif für viele Mails nicht, ist `mail()` auf dem Webspace das Nadelöhr (nur Bestätigungen, wenige Mails). Die Alarme laufen über das Postfach per SMTP und haben das Limit des Postfachs.
