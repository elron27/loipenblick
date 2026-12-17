# Anforderungsstand (ReqSeq `spec/`), Befund vom 17.12.2026

Ausgewertet mit ReqSeq 0.8.3 (`reqseq workspace check --fail-on warning`: 312 Elemente, keine Probleme) und einem Skript über die Testmarker (`@pytest.mark.req`). Stand: `main` bei PR #242. Den Status setzt nur Stefan; alles steht noch auf `draft`, außer den unten genannten.

## 1. Zahlen

| Typ | Anzahl | draft | approved | obsolete |
|---|---|---|---|---|
| Bedürfnisse (N-01…N-46) | 46 | 43 | 0 | 3 (N-05, N-24, N-32) |
| Entscheidungen (E-01…E-48) | 47 (E-47 neu) | 38 | 6 (E-10 bis E-15) | 2 (E-01, E-04) |
| Systemanforderungen | 213 | 210 | 0 | 3 (U9, B11, D14) |

Umfang der 213 SR: v1 52, ausbau1 45, livegang 38, spaeter 20, details 16, schnee0 11, schnee1 11, meldungen 10, ausbau3 8, ausbau2 2. Priorität: muss 94, soll 90, kann 29. Alle Bedürfnisse haben mindestens eine SR; alle SR außer dem obsoleten D14 leiten sich von einem Bedürfnis ab.

## 2. Tests je Akzeptanzkriterium (AK)

644 AK insgesamt, 531 mit mindestens einem Test (Marker `req("X", ak=n)`). Je Umfang (nur nicht obsolete):

| Umfang | SR | AK | AK mit Test | SR ganz ohne Test |
|---|---|---|---|---|
| v1 | 50 | 105 | 105 | 0 |
| ausbau1 | 45 | 132 | 129 | 0 |
| ausbau2 / ausbau3 | 10 | 32 | 32 | 0 |
| livegang | 38 | 158 | 146 | 1 (B10) |
| meldungen | 10 | 41 | 40 | 0 |
| details | 16 | 55 | 46 | 1 (D10) |
| schnee0 | 11 | 46 | 32 | 2 |
| schnee1 | 11 | 35 | 1 | 10 (geplant, noch nicht gebaut) |
| spaeter | 19 | 34 | 0 | 19 (geplant) |

Auffällig bei Funktionen, die schon laufen:
- **B10** (livegang) und **D10** (Skiverleih, details) haben keinen einzigen Test.
- Offene AK in gebauten Reqs: B6 (1), B8 (2), B13 (1), B16 (1), B20 (2), B22 (2), B31 (1), B32 (1), D22 (1), D24 (1), D28 (1), M1 (1), P18 (1, wartet auf Saisonwörter im Dezember), P50 (1), U43 (1).
- **U49**: Die Tests tragen den Marker ohne `ak=`, deshalb zählen die vier AK nicht als belegt.

## 3. Veraltetes und Widersprüche

- **E-43 (Achensee nur Testseite) ist durch E-48 abgelöst** (Stefan 17.12.), steht aber noch auf `draft` und ist von B30 und B31 weiter als Grundlage genannt. E-30 ist schon durch E-37 und E-43 überholt. Stefan hat am 17.12. erlaubt, den Status zu setzen: E-30 und E-43 stehen jetzt auf `obsolete`.
- **E-48 hatte keine Verknüpfung**; erledigt: `based-on` von B30 und B31.
- **E-39 und E-44** sind von keiner SR als Grundlage genannt (kein Nachweis, wo sie wirken). Offen.
- **P53 AK 3** sagt noch „Erlaubnis nur_test“, die Quelle ist seit 10.12. freigeschaltet. Der Test lässt beides durch. Text anpassen, sobald Stefan es bestätigt.
- B30 AK 5 und E-43 beschreiben `nur_test` für Achensee; das ist der Mechanismus und bleibt richtig, der Block ist seit E-48 leer.
- Obsolete Reqs sind sauber markiert (E-01, E-04, N-05, N-24, N-32, U9, B11, D14). B11 wurde durch E-42 ersetzt, N-05 durch N-09.
- `spec/README.md` nannte „P1–P56“ und „E-01 bis E-46“ sowie P46/P47 als Elemente. Beides stimmte nicht (siehe 4); korrigiert.

## 4. Nummern

Keine doppelten Kennungen. Lücken, die nie als Element angelegt wurden:
- **E-26**: nie vergeben.
- **E-47**: im Code, in Tests und in `docs/mithilfe-seite.md` seit PR #145 genannt, aber nie angelegt. **Jetzt angelegt** (Mitmach-Seite, verknüpft mit D28).
- **P35–P37** (u. a. Zillertal): nur in `docs/`, keine SR. **P46, P47**: nur Kommentare in Tests und Kontaktliste („Bayern-Bestandsaufnahme“); die Anforderung wurde als P48 bzw. D27 geführt.
- **U45, B35**: nie angelegt; B35 (Vorschau, PR #157) ist als Plan verworfen, der PR liegt noch offen.
- Heute parallel vergeben: E-46 (Meldungen, 05.12.), E-47 (nachgetragen), E-48 (PR #242), P57 (PR #240, offen). P58–P60 sind in keinem PR; wenn ein Thread sie in `docs/` oder Code nennt, aber nicht anlegt, entsteht dieselbe Lücke wie bei E-47.

Vorschlag zur Vermeidung: Wer eine Nummer nennt, legt das Element im selben PR an (CLAUDE.md 13a), und vor dem Vergeben `reqseq element search` auf die Nummer.

## 5. Fehlende Reqs zu den heutigen Änderungen

| Änderung | Stand in `spec/` | Lücke |
|---|---|---|
| Achensee öffentlich (PR #242) | E-48, B30/B31 jetzt verknüpft | E-43/E-30 noch `draft`, siehe 3 |
| Chiemgau-Web (PR #240) | P57 im PR | gut; E-Entscheidung zu „nicht kommerziell“ und Zustimmung 08.12. fehlt (Bedingung der Freigabe steht nur in Mails/Plan) |
| Kufsteinerland, Umbau kufstein.com (PR #237) | keine Änderung an `spec/` | Quelle gehört zu P-Req Ausbau 1; prüfen, ob dessen AK noch den alten Aufbau nennen |
| Berchtesgaden | keine Änderung an `spec/` | bestehende SR nennen Berchtesgaden nur im Ausbau-Text; keine Änderung nötig, wenn nur Parser angepasst |
| Thüringer Wald / Sauerland | keine SR, keine P58–P60 | Neue Regionen ohne P-Req; vor dem Anbinden anlegen (Regel „erst anlegen, dann vergeben“) |
| Externe Links in neuem Tab, Loipenansicht oben (PR #241) | keine Änderung | neue UI-Regel, passt zu U-Reqs für Oberfläche; als AK in U-Req der Loipenseite ergänzen |
| Stundenlauf beschleunigen (PR #236) | keine Änderung | bei Merge prüfen, ob eine B-Req eine Laufzeitgrenze nennt |

Die Zeilen zu PR #236/#237/#241 sind Hinweise aus den PR-Titeln; die Diffs sind nicht geprüft.

## 6. Was in diesem PR korrigiert wurde

- E-47 angelegt und mit D28 verknüpft.
- E-48 als Grundlage von B30 und B31 eingetragen.
- P53: AK 4 und 5 ergänzt (belegen die vorhandenen Tests zu Stand der Quelle und `offen_beleg`).
- `spec/README.md`: Zählung und Nummernlücken richtiggestellt.
