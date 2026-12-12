# Hochschwarzwald Tourismus GmbH: Erlaubnis für die Loipenliste (11.12.2026)

- **Quelle:** `hochschwarzwald` in `config/sources.yaml`, Loipenliste auf hochschwarzwald.de
  (Name, Länge, Schwierigkeit, 140 Loipen)
- **Anfrage:** Mail von Stefan vom 10.12.2026 an info@hochschwarzwald.de: Loipenliste mit Quelle und Link zeigen;
  den Zustand aus dem Schneebericht (toubiz-Schnittstelle) bewusst nicht abgerufen, Frage nach einem bevorzugten Weg
- **Antwort:** 11.12.2026, Bereich Rad & Winter, Team Produktentwicklung, Hochschwarzwald Tourismus GmbH
- **Ergebnis:** Loipenliste erlaubt, `erlaubnis: liegt_vor` (B31); **Schnittstelle zum Schneebericht ausdrücklich
  nicht freigegeben**
- **Bedingung:** Quelle nennen (und verlinken)
- **Grenze:** Kein Zustand aus dem Schneebericht/der toubiz-Schnittstelle abrufen. Die Seite zeigt „Quelle meldet
  keinen Zustand“ (P51 AK 4, D32).

## Wortlaut (ohne Signatur und Telefonnummern)

> Sie dürfen gerne die bei uns auf der Website aufgeführten Loipen auf Ihrer Seite aufführen und auch verlinken.
> Allerdings bitten wir Sie darum, uns als Quelle zu nennen.
> Von der Freigabe einer Schnittstelle zu unserem Schneebericht möchten wir absehen.

## Wie Loipenblick die Bedingung erfüllt

- Jede Loipe nennt „Hochschwarzwald Tourismus (Loipenliste)“ als Quelle mit Link auf die Tourenseite.
- Der Adapter liest nur die Loipenliste und die Detailseiten des Tourenportals, nie mein.toubiz.de oder den
  Schneebericht (`loipen/adapters/hochschwarzwald.py`, Test in `tests/test_erlaubnis.py`).
