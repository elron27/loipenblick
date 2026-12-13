# Rücksicherungsprobe 13.12.2026 (Prüfer-Plan Schritt 10)

**Ergebnis: bestanden, ein kleiner Fehler gefunden und behoben.**

## Ablauf

1. Leere Datenbank `loipen_probe`, `alembic upgrade head` (Stand Migration 0014).
2. Alle Fixture-Schnappschüsse geladen (`scripts/seite_aus_fixtures.py`): 74 Quellen, 79 Regionen,
   404 Gebiete, 3522 Loipen und Zustände, 30 Hand-Parkplätze. Seite A erzeugt (3380 Dateien).
3. Sicherung mit dem echten Code `loipen.sicherung.sichere()` (pg_dump 16, Custom-Format): 1,1 MB in 0,3 s.
4. `pg_restore --exit-on-error` in die frische Datenbank `loipen_rueck`: fehlerfrei in 0,3 s.
5. Zeilen aller Tabellen verglichen: identisch, `alembic_version` = 0014.
6. Seite B aus der zurückgespielten Datenbank erzeugt und mit Seite A verglichen.

## Fund

Seite B unterschied sich in einer Loipe (Seiser Alm, 23 Kastelruth): zwei gleich weit entfernte
Hand-Parkplätze standen in anderer Reihenfolge. Ursache: Bei gleichem Abstand blieb die Reihenfolge der
Datenbank, und die ist nach einem Restore nicht dieselbe. Die Daten selbst waren vollständig.
Behoben in `loipen/generator/daten.py` (Name als zweiter Sortierschlüssel), Regressionstest
`test_hand_parkplaetze_gleicher_abstand_stabil_sortiert`. Danach waren Seite A und B Datei für Datei gleich.

Nebenwirkung des Fehlers im Alltag: Solche Loipen konnten auch ohne Restore gelegentlich neue Hash-Dateien
und damit unnötige Uploads erzeugen.

## Was diese Probe nicht abdeckt (Stefan, am NAS)

- Ob die Dumps im Ordner `backup/` wirklich im Hyper-Backup landen und sich von dort zurückholen lassen.
- Ein Restore mit dem echten NAS-Dump. Vorschlag einmal im Winter: neuesten Dump aus Hyper-Backup holen und
  im Teststack (`docker-compose.test.yml`) wie im README zurückspielen; dauert etwa 10 Minuten.
