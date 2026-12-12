# Hauptseite einer Region übersteuert alle anderen Quellen (12.12.2026)

Auslöser (Stefan): Die Loipe „Klo-Ascher-Runde“ steht auf bayrischzell.de als offen, bei uns zeigte sie „geschlossen“. Die Seite des Ortes ist für Bayrischzell die einzig maßgebliche Quelle.

## Regel
In `config/sources.yaml` nennt eine Quelle mit `hauptseite: [gebiet-slug, …]` die Gebiete, für die sie die Hauptseite ist. Für Loipen dieser Quelle in diesen Gebieten gilt:

1. **Dubletten (D15):** Sie führt immer (Rang 0), egal welchen `rang` andere Quellen haben. Die anderen Einträge stehen als „auch bei“ darunter, ihre Abweichung bleibt als Hinweis sichtbar.
2. **Plausibilitätsprüfung (D19, E-23):** Es gibt keine Prüfung gegen Schneestation, Alter der Meldung, örtliche Berichte (Rang 1/2, P22) oder Ortsseiten zur Querprüfung (E-24). Ihre Angabe zählt, wie sie ist.
3. Die Regel gilt nur im genannten Gebiet. Eine Quelle ohne `hauptseite` wird wie bisher behandelt.

Umsetzung: `loipen/konfig.py` (Feld und Prüfung auf bekannte Gebiete), `loipen/generator/daten.py` (`hauptseite()`), Tests in `tests/test_plausibel.py`.

## Aktuell eingetragen
- `bayrischzell` (bayrischzell.de) für das Gebiet `bayrischzell`.

Weitere Hauptseiten (z. B. fischbachau.de, tegernsee.com für ihre Orte) werden nach Stefans Wunsch mit einer Zeile in `sources.yaml` ergänzt.
