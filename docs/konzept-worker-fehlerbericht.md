# Konzept: lesbare Worker-Fehler für Agenten

Stand 18.12.2026 (von Stefan freigegeben, umgesetzt in PR #250), Thread „Prüfe lesbare Worker-Logs und Fehlerkonzept (Felix)“. **Freigabe: Stefan, 18.12.2026.**

## 1. Was ein Agent heute selbst lesen kann (geprüft am 18.12.)

| Quelle | Erreichbar | Inhalt | Reicht für |
|---|---|---|---|
| `https://loipen-blick.de/daten.json`, Feld `quellen[]` | ja, öffentlich | je Quelle `status`, `letzter_lauf`, `anzahl`, `dauer_s`, `fehler` (Text) | „welche Quelle ist gestört und warum“ |
| `https://loipen-blick.de/betrieb.json` | ja, öffentlich | Laufbeginn, Laufdauer, Anzahl Quellen mit Fehler, Upload des Vorlaufs (`ok`, Zeit, Dauer), Version, Zeiten harter Abbrüche | „wie lange dauerte es, gab es einen Absturz“ |
| Branch `pruefberichte` (Workflow „Betriebspruefung“, täglich) | ja, GitHub | Ampel, Bericht, `verlauf.csv` | Trend, Rot/Gelb-Erkennung |
| Workflow-Läufe (Live-Prüfung, CI, Schnappschuss) | ja, GitHub | Log der Action | Fehler der Actions, nicht des NAS-Workers |
| `worker.log` (rotierend), `mailstatus.json`, `neustarts.json` | **nein**, nur NAS (`logs/` neben `.env`) | alle Warnungen, Tracebacks | Ursachen |
| `upload-status.json` mit Fehlertext | **nein**, nur NAS (`backup/`) | Fehlertext des Uploads | Ursache von Upload-Fehlern |
| Absturz-/Fehler-Mail (B34) | **nein**, geht an Stefan; SMTP war laut Notiz vom 11.12. am NAS nicht eingerichtet | Traceback + letzte 200 Zeilen | Ursachen |

## 2. Lücke

Der Agent sieht **dass** etwas schlecht ist, aber nicht **warum**, sobald es nicht eine Quelle betrifft:

- Upload dauert 22 Minuten oder schlägt fehl: nur die Dauer, kein Grund (`betriebsstatus.py` lässt Fehlertexte absichtlich weg).
- Nach einem harten Abbruch: nur die Uhrzeit, kein Traceback.
- Fehler außerhalb der Quellen (Wetter, Generator, Datenbank, Seitenerzeugung, Push) tauchen nirgends auf; `quellen_mit_fehler` zählt nur Quellen.
- Keine Zeiten je Phase (Abruf, Wetter, Erzeugen, Upload), deshalb ist unklar, was einen 48-Minuten-Lauf langsam macht.
- Ohne SMTP am NAS gibt es keine Mail; dann hilft nur Stefans Blick in File Station.

## 3. Empfehlung

`betrieb.json` bekommt zwei neue Felder, **nach dem Prinzip „Whitelist statt Schwärzen“**, weil die Datei öffentlich ist:

1. `phasen_s`: Dauer je Phase des letzten Laufs (`abruf`, `wetter`, `erzeugen`, `upload`), nur Zahlen.
2. `fehler[]`, höchstens 20 Einträge je Lauf, je Eintrag nur feste Felder:
   `zeit`, `phase`, `quelle` (nur bekannter Schlüssel aus `config/`, sonst leer), `klasse` (Ausnahmetyp, z. B. `TimeoutError`, `SSLCertVerificationError`, `ftplib.error_perm`, `UndefinedError`), `code` (HTTP-/FTP-Statuscode, wenn vorhanden), `anzahl` (gleiche Meldungen zusammengefasst), `datei_zeile` (Modul:Zeile aus dem Traceback, z. B. `loipen/upload.py:231`).
   **Kein** Meldungstext, kein Host, kein Pfad, kein Benutzername. Das ist für die Ursache fast immer ausreichend (Klasse + Statuscode + Codestelle), und es kann nichts Geheimes durchrutschen. Der Upload-Fehler wird so als `{"phase":"upload","klasse":"error_perm","code":530}` sichtbar.
3. `letzter_absturz`: Zeit, `klasse`, `datei_zeile` (ohne Traceback-Text).

Der Betriebsprüfer (Markus) liest die Felder schon aus `betrieb.json`; er braucht nur eine Zeile mehr im Bericht („Fehler dieses Laufs: …“). Die vollständige Fassung bleibt wie heute in `worker.log` und in der B34-Mail.

Umsetzungsskizze (ca. 1 h, Sonnet 5.5, `medium`; Code-Review nach Regel 8a, da Upload/Betriebslog berührt):

- `loipen/betriebslog.py`: ein weiterer Log-Handler sammelt `WARNING`/`ERROR`-Records des Laufs (Ausnahmeklasse aus `record.exc_info`, Codestelle aus dem letzten Traceback-Frame) in einer Liste; Lauf-Ende gibt sie ab.
- `loipen/betriebsstatus.py`: `schreibe(...)` nimmt Phasen und Liste entgegen; Upload-Fehler kommt nicht aus `upload-status.json["fehler"]`, sondern aus der Ausnahmeklasse.
- Tests: Fehler mit Host/Passwort/Pfad im Text darf **nicht** in `betrieb.json` landen (Muster aus `tests/test_betriebsbericht.py`); Zusammenfassen gleicher Fehler; Obergrenze 20.
- Req-ID in `spec/` ergänzen (Vorschlag B37), Projektplan abhaken.

## 4. Alternativen (verworfen)

- **Gesamtes geschwärztes Log öffentlich ablegen:** Schwärzung erkennt nur Werte ab 8 Zeichen aus der `.env`; Hosts, Pfade und Ortsangaben im Text blieben. Zu riskant für eine öffentliche Datei.
- **Log nicht öffentlich auf den Webspace (Passwortschutz):** bräuchte zusätzlichen Zugang für die Agenten (neues Geheimnis in der Cloud). Nur als zweite Stufe sinnvoll.
- **Worker schreibt in einen GitHub-Branch:** bräuchte ein Schreib-Token auf dem NAS. Abgelehnt.
- **Nur SMTP einrichten:** hilft Stefan, nicht den Agenten, weil die Mail nicht lesbar für sie ist. Trotzdem nötig (Stefan-Aufgabe schon im Plan).

## 5. Entscheidung für Stefan

Freigabe der Empfehlung (Abschnitt 3)? Danach setzt ein Thread sie um; ein NAS-Image-Update ist dann nötig, kein neuer `.env`-Name.
