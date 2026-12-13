# Sicherheitsprüfung 12/2026: Gelb

Erster Lauf am 13.12.2026 (Prüferplan Schritt 11), Modell Opus 5.5, im Thread „Prüfe Agenten-Struktur und Projektlücken“.
Umfang: Abhängigkeiten vollständig, PHP auf dem Webspace gezielt (Eingaben, Authentifizierung, erzeugte PHP-Dateien),
Rest nur Mustersuche. Die vollständige Prüfung der Angriffsfläche (`.claude/agents/sicherheitspruefer.md`) folgt im Januar.

## Befunde

| Schwere | Befund | Ort | Stand |
| --- | --- | --- | --- |
| hoch | pypdf 6.17.0 mit 25 bekannten Lücken; pypdf liest fremde PDFs aus Quellen | `requirements.txt`, `loipen/adapters/kaernten.py` | behoben: 6.21.4 |
| mittel | jinja2 3.1.4 mit 3 bekannten Lücken (Vorlagen der erzeugten Seite) | `requirements.txt` | behoben: 3.1.6 |
| mittel | paramiko 3.5.0 (PYSEC-2026-2858) | `loipen/upload.py` | behoben: 5.1.0 (API von SftpZiel unverändert), [#206](https://github.com/elron27/loipenblick/issues/206) |
| niedrig | pytest 8.3.4 (PYSEC-2026-1845), nur CI | `requirements-dev.txt` | behoben: 9.0.3, [#206](https://github.com/elron27/loipenblick/issues/206) |
| – | `main` ohne Branch-Schutz; Merge ohne grüne Tests technisch möglich | GitHub-Einstellungen | Stefan-Punkt im Projektplan |

## Geprüft und in Ordnung

- **Erzeugte PHP-Dateien** (`abo/ziele.php`, `zaehler/ziele.php`, `mithilfe/ziele.php`): Loipennamen aus fremden Quellen werden mit `php_str` korrekt maskiert; neuer Test `tests/test_sicherheit.py` führt böse Namen durch echtes PHP und vergleicht.
- **Schlüssel und Links:** `export.php` vergleicht den Schlüssel-Hash mit `hash_equals` und wartet bei Fehlern; Moderation nur über signierte Links, Aktion erst per POST; Ausgaben über `abo_h` maskiert.
- **Datenordner:** Daten-Dateien beginnen mit `<?php exit; ?>`, werden nur gelesen, nicht mit `require` ausgeführt, Rechte 0600.
- **Keine gefährlichen Funktionen:** kein `eval`, `exec`, `system`, `unserialize`, kein `include` mit Eingaben in `loipen/generator/abo`, `mithilfe`, `zaehler`.
- **TLS:** keine abgeschaltete Zertifikatsprüfung im Python-Code; SFTP mit `RejectPolicy`.

## Neu eingerichtet

- Workflow „Sicherheit“ (`pip-audit`) bei jeder Änderung an `requirements*.txt` und montags; Funde als Issue `sicherheit`.
- Agent `.claude/agents/sicherheitspruefer.md`, monatlicher Lauf.
