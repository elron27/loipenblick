# Sicherheitsprüfung 15.12.2026: Grün (zwei niedrige Hinweise)

Zweiter Lauf (monatlich), Modell Opus 5.5 laut Auftrag. Umfang: Änderungen seit dem Bericht vom 13.12.
(`sicherheit-2026-12.md`) an PHP, Generator-Vorlagen, Parsern, Upload, Workflows; dazu `pip-audit` beider Dateien
und Mustersuche nach Geheimnissen im Verlauf. Kein Angriff auf die Live-Seite.

## Befunde

| Schwere | Befund | Ort | Vorschlag |
| --- | --- | --- | --- |
| niedrig | `tests.yml` (und `spec.yml`) ohne `permissions`-Block, nutzen die Standardrechte des Tokens | `.github/workflows/tests.yml` | `permissions: contents: read` setzen |
| niedrig | `l.quelle.url` / `a.url` / `u` landen als `href` in der Seite; Jinja maskiert Anführungszeichen, ein Schema (`javascript:`) wird nirgends zentral abgewiesen. Die URLs entstehen derzeit aus festen Basisadressen der Adapter, es ist kein Ausnutzen bekannt | `loipen/generator/vorlagen/loipe.html.j2`, `loipen/generator/ansicht.py` | zentraler Filter „nur http/https“ im Generator und in `app.js`, dazu Test |

Kein Befund ab „mittel“, daher kein Issue und kein neuer Stefan-Punkt.

## Geprüft und in Ordnung

- **Abhängigkeiten:** `pip-audit -r requirements.txt` und `-r requirements-dev.txt`: keine bekannten Lücken.
- **Mitmach-API (`mithilfe/api.php`):** neue Aktion `ziele` liegt hinter der Token-Prüfung (`m_token_ok`), Anmelden mit Ratenbegrenzung und Wartezeit; nur POST, Größenlimit.
- **Erzeugte Seite:** Autoescape für `.j2` aktiv; einziges `|safe` ist `symbol` aus der festen Tabelle `SYMBOL` in `ansicht.py` (keine Fremdwerte). Neue gemeinsame Ansicht (`ansicht.py`) gibt Texte ungefiltert an Jinja, die maskiert. `app.js` nutzt `esc()` für Fremdtexte, auch für den neuen `hinweis_titel`.
- **Parser:** `ats.py` setzt `source_url` aus `base_url` und Slug (fest, keine Fremdwerte); keine abgeschaltete TLS-Prüfung (`verify=False`, `CERT_NONE`, `AutoAddPolicy`: keine Treffer).
- **Workflows:** Eingaben (`inputs.*`, `workflow_run.id`) gehen über `env:`, nicht direkt in `run:`-Zeilen; kein Issue-/Branch-Name in Shell.
- **Geheimnisse:** Verlauf seit 13.12. durchsucht (Passwort=, token=, Private-Key-Kopf): nur Variablennamen (`LOIPEN_MITHILFE_PASSWORT`) und Umgebungslesen, keine Werte.

## Nicht geprüft

Vollständiger Durchgang über die ganze Angriffsfläche (Aufwand high) steht je Quartal an, nächster im Januar.
