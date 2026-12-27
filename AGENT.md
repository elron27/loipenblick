# AGENT.md – Welches Modell für welche Aufgabe

> Erstellt am 29.11.2026 aus der Auswertung der PRs #2–#72. **Entscheidung Stefan 29.11.2026: Projekt-Standard wird Sonnet 5.5** (Weg A in Abschnitt 6).
> Ergänzt [CLAUDE.md](CLAUDE.md). Die Regeln dort (Checkliste, Fixture-Tests, Projektplan pflegen) gelten für jedes Modell gleich.

## 1. Ausgangslage

Bis zum 29.11.2026 gab es **kein Konzept zur Modellwahl**, weder in CLAUDE.md, `docs/` noch in der Projekt-Memory. In den Projekteinstellungen war Opus 5.5 als Standard für neue Threads eingetragen, darum lief praktisch alles auf Opus 5.5.

Belege aus der Git-Historie (`Co-Authored-By`-Zeilen in `main`, Stand 29.11.):

| Angabe im Commit | Commits | Bedeutung |
|---|---|---|
| `Claude Opus 5.5` | 105 | eindeutig Opus 5.5 |
| `Claude` ohne Modell | 26 | Squash-Merges, GitHub hat den Modellnamen verloren; liefen mit demselben Projekt-Standard |
| ohne Zeile | 59 | Merge-Commits und Bot-Commits (Schnappschuss, Stammdaten) |

Kein Commit nennt Sonnet, Haiku oder Fable.

## 2. Was bisher umgesetzt wurde (nach Aufgabentyp)

Rund 70 PRs, grob eingeteilt. Die Zahl hinter dem Typ ist die ungefähre Anzahl PRs.

| Typ | ca. PRs | Beispiele | Wie schwer war es wirklich? |
|---|---|---|---|
| **Neue Quellen-Adapter** (Parser, neue Formate) | 14 | #10 tirol.at, #11 lokale Berichte, #18 Südtirol, #20 Schweiz, #23 Steiermark, #28–#32 Ortsseiten, #37 Allgäu, #65 Bayerischer Wald | Erste Anbindung eines neuen Formats: schwer (robots.txt, Dubletten, Konfliktregeln). Weitere Region im **schon bekannten** Format (tourinfra, Intermaps, Tourenportal): Routine. |
| **Neue Funktionen und Datenmodell** | 7 | #3 V1, #15 Mail-Abo, #35 OSM-Strecken, #38 Benachrichtigung, #45 Schneekarte/ERA5, #47 Stammdaten, #50/#52 Besucherzähler | schwer: Architektur, Migrationen, viele Dateien |
| **Handrecherche Daten** (Parken, Gebühren, Webcams, Verleih) | 9 | #57, #61, #64, #66, #67, #68, #69, #71 | mittel: viel Lesen im Netz, Werte in YAML, Belege, wenig Code |
| **Recherche und Doku** | 10 | #12 Südtirol/Schweiz, #13 Livegang, #25 Quellen-Abruf, #30/#33 Kontaktliste, #62 Datenschutz/Nutzungsbedingungen, #72 | mittel bis schwer: rechtliche Einschätzung und Empfehlung brauchen Urteilsvermögen, reine Kontaktlisten nicht |
| **Anforderungen und Tests** (ReqSeq) | 5 | #2, #6, #8, #43 Schneekarte-Reqs | mittel: Struktur ist fest, Inhalte müssen stimmen |
| **UI und Design** | 9 | #4, #14, #16 Statistik, #21, #34, #36, #49 Prüfung, #53 SEO, #63 Kartenstatus | Entwürfe und Gestaltung: schwer. Kleine Korrekturen (Abstand, Kontrast, Text): leicht |
| **Freigaben umsetzen** (Quelle `liegt_vor`/`abgelehnt`, Beleg, Test) | 5 | #39, #41, #44, #48, #55 | leicht bis mittel: festes Muster (B31), 100–350 Zeilen |
| **Bugfix und Robustheit** | 4 | #9 pg_dump, #40 Worker, #60 Absturz | mit klarer Fehlermeldung: mittel. Unbekannte Ursache im Dauerbetrieb: schwer |
| **Infrastruktur und Betrieb** | 4 | #7 Testumgebung, #17 Handy-App/Wächter, #19 Version, #24 Hosting | mittel bis schwer |
| **Pflege** (Projektplan, Merge, Schnappschuss-Liste, CLAUDE.md) | 5 | #5, #42, #56, #58, #70 | leicht: kleine Textänderungen |

**Befund:** Etwa die Hälfte der PRs (Handrecherche, Freigaben, Pflege, Kontaktlisten, weitere Regionen im bekannten Format, kleine UI-Korrekturen) folgt einem festen Muster, das im Repo schon mehrfach vorliegt. Dafür ist Opus 5.5 stärker als nötig.

## 3. Die Modelle im Vergleich

Preise je 1 Mio. Token (Eingabe / Ausgabe), Stand November 2026. Im Abo zählen sie nicht als Euro, sondern gegen das Nutzungslimit; das Verhältnis bleibt ungefähr gleich.

| Modell | Preis | relativ zu Opus | Stärke |
|---|---|---|---|
| **Haiku 5.5** | 0,10 $ / 0,50 $ | ca. 1/40 | schnell, mechanische Aufgaben mit klarer Vorlage; schwächer bei langen Abläufen mit vielen Werkzeugen |
| **Sonnet 5.5** | 2 $ / 10 $ | ca. 1/2 | Alltags-Coding und Agentenarbeit, folgt bestehenden Mustern zuverlässig |
| **Opus 5.5** | 4 $ / 20 $ | 1 | schwierige Parser, Architektur, Urteil, Design |
| **Fable 5.2** | 8 $ / 40 $ | ca. 2 | stärkstes Modell für sehr lange, verzweigte Aufgaben; deutlich längere Laufzeit |

Ein billigeres Modell lohnt sich nur, wenn es die Aufgabe **ohne Nacharbeit** schafft. Ein Sonnet-Lauf, der danach von Opus repariert werden muss, ist teurer als gleich Opus. Darum steht unten bei jedem Typ, woran man merkt, dass hochgestuft werden muss.

## 4. Empfehlung je Aufgabentyp

| Aufgabentyp | Modell | Aufwand (effort) | Hochstufen auf Opus, wenn … |
|---|---|---|---|
| Projektplan abhaken, Schnappschuss-Liste ergänzen, Kontaktliste nachtragen, Links prüfen, Tippfehler | **Haiku 5.5** | low | mehr als eine Datei inhaltlich geändert werden muss oder Tests rot werden |
| Handrecherche Parken, Gebühren, Webcams, Verleih | **Sonnet 5.5** | medium | Quellen sich widersprechen und eine Regel (Konflikt, Plausibilität) neu nötig wird |
| Freigabe oder Absage einer Quelle umsetzen (`erlaubnis`, Beleg, Test, Req) | **Sonnet 5.5** | medium | die Freigabe Bedingungen hat, die neuen Code brauchen (z. B. Widget-Vorbehalt) |
| Weitere Region im **bekannten** Format (tourinfra, Intermaps, Tourenportal, tirol.at) | **Sonnet 5.5** | medium | die Quelle anders aussieht als die vorhandenen Fixtures |
| Kleine UI-Korrektur nach Vorgabe (Text, Abstand, Kontrast, Tippfläche) | **Sonnet 5.5** | medium | die Änderung Layout oder Design-Richtung berührt |
| Bugfix mit klarer Fehlermeldung und Reproduktion | **Sonnet 5.5** | medium | nach dem ersten Versuch die Ursache noch unklar ist |
| Doku nach Vorlage, ReqSeq-Einträge für fertig beschlossene Inhalte | **Sonnet 5.5** | medium | Anforderungen erst noch abgeleitet werden müssen |
| **Neuer Quell-Parser / neues Format**, robots.txt- und Nutzungsfragen | **Opus 5.5** | high (CLAUDE.md Regel 3) | – |
| Neue Funktion mit Datenmodell, Migration, Architektur | **Opus 5.5** | high | – |
| Recherche neuer Regionen mit Empfehlung, Datenschutz, Nutzungsbedingungen | **Opus 5.5** | medium | – |
| Blindspot-Pass, Plan, Anforderungen ableiten (CLAUDE.md Regel 18) | **Opus 5.5** | medium | – |
| UI-Entwürfe, vier Designs, Design-Prüfung | **Opus 5.5** | medium | – |
| Bug mit unklarer Ursache, Dauerbetrieb, NAS | **Opus 5.5** | high | – |
| Koordinator (Projekt-Chat, Aufträge schreiben) | **Opus 5.5** | medium | – |
| Großer Umbau über viele Module (z. B. Skalierung auf ganz DACH), oder Opus scheitert zweimal an derselben Aufgabe | **Fable 5.2** | high | nur auf Stefans Wort, da doppelt so teuer wie Opus |

Faustregel: **Gibt es im Repo schon ein Vorbild, das der Thread nachahmen kann, reicht Sonnet. Muss das Vorbild erst entstehen, Opus.**

## 5. So wird es angewendet

1. Der Koordinator nennt in jedem Auftrag eine Zeile **„Modell: … , Aufwand: …“** nach der Tabelle in Abschnitt 4 (zusätzlich zu Ziel, Fertig-Kriterium, Grenzen, Stopp-Punkt aus CLAUDE.md Regel 1).
2. Ein Thread, der mit einem anderen Modell startet, wechselt zu Beginn auf das genannte Modell, wenn sein Werkzeug das erlaubt; sonst arbeitet er weiter und vermerkt das Modell in der Checkliste.
3. **Hochstufen statt durchkämpfen:** Trifft eine der Bedingungen aus Spalte „Hochstufen“ zu, wechselt der Thread auf Opus und schreibt das in die Checkliste. Herunterstufen mitten in einer Aufgabe nicht.
4. Fable 5.2 nur, wenn Stefan es freigibt.
5. Die Prüfregeln sind für alle Modelle gleich: Tests laufen, Fixture-Test für jeden Parser, Screenshot bei UI. Bei Sonnet und Haiku wird das Fertig-Kriterium im Auftrag besonders genau genannt.
6. Nach etwa vier Wochen (Ende Dezember 2026) prüft ein Thread, ob Sonnet-PRs öfter nachgebessert werden mussten als Opus-PRs, und passt diese Tabelle an. Damit das messbar ist, nennt jeder PR-Text das Modell in einer Zeile „Modell: …“.

## 6. Projekt-Standardmodell

**Entschieden am 29.11.2026: Weg A.** Das Standardmodell für neue Threads steht seit dem 29.11.2026 in den Projekteinstellungen auf Sonnet 5.5 (vorher Opus 5.5, umgestellt vom Koordinator). Aufträge an Opus-Typen (Abschnitt 4) müssen darum ausdrücklich „Modell: Opus 5.5“ nennen.

Zur Wahl standen:

- **A (gewählt): Standard Sonnet 5.5**, Opus nur bei den Typen in Abschnitt 4. Spart grob ein Fünftel bis ein Viertel des Verbrauchs: Etwa die Hälfte der Aufgaben ist Routine und Sonnet kostet etwa die Hälfte; Routine-Aufgaben verbrauchen aber weniger Token als die schweren, darum eher am unteren Rand (Schätzung, nicht gemessen). Risiko: Ein vergessener Modell-Hinweis lässt eine schwere Aufgabe auf Sonnet laufen; Abschnitt 5 Punkt 3 fängt das ab.
- **B: Standard Opus 5.5 bleibt**, Routine-Aufträge werden ausdrücklich auf Sonnet oder Haiku gesetzt. Sicherer für die Qualität, spart weniger, weil das Herunterstufen leicht vergessen wird.

Der Koordinator bleibt in beiden Fällen auf Opus 5.5.

## 7. Offene Stefan-Punkte und Kontaktanfragen sofort eintragen

*(Stefans Wunsch vom 30.11.2026; gilt für Koordinator und alle Threads, jedes Modell, auch Haiku.)*

1. **Wann:** Sobald ein Thread merkt, dass er Stefan braucht (Entscheidung, Schritt am NAS, PC oder im netcup-Panel, Freigabe, Zugangsdaten), oder dass eine Kontaktanfrage ansteht, läuft oder eine Antwort kam, trägt er es **in demselben PR** in [`docs/projektplan.md`](docs/projektplan.md) ein. Nicht erst im Abschlusstext.
2. **Wo:** Stefan-Bedarf unter „Offen bei Stefan“ (Entscheidungen, Am PC, Am NAS, netcup/Dienstleister). Kontaktanfragen in Abschnitt 3 „Kontaktanfragen (Status, Frist)“ mit Stand, nächstem Schritt, Frist und wer. Wortlaute und Adressen bleiben in `docs/kontaktliste.md`.
3. **Thread-Link:** Jeder Eintrag verweist auf den Thread, in dem Stefan nachfragen kann: `[Thread „Titel“](https://claude.ai/code/project/chan_01DKFdFAarXDXNkyNmJP3vGy?thread=<Thread-Id>)`. Die eigene Thread-Id steht in der PR-Attribution; Ids anderer Threads liefert `list_threads`. Ist keine Id bekannt, genügen Titel und PR-Link.
4. **Erledigt:** Wird ein Punkt erledigt, wird er abgehakt und, wenn nötig, mit Datum und PR unter „Erledigt“ eingetragen. Der Koordinator hakt ab, was ohne PR geschah (Stefans Schritte, Antworten Dritter).
5. **Der Koordinator** prüft beim Verteilen eines Auftrags, ob der Auftrag neuen Stefan-Bedarf erzeugt, und lässt ihn eintragen; im Auftrag steht dann die Zeile „Projektplan: Stefan-Punkte und Kontaktanfragen eintragen“.
6. Auch hier gilt: nur Namen von `.env`-Einträgen, nie Werte; keine Zugangsdaten.
7. **Seit 19.12.2026 (Stefan): Projektinternes steht als Claude Doc, nicht im Repo.** Ins Repo gehören nur Code, Tests und technische Doku. Neue Stefan-Punkte und Kontaktanfragen kommen in das Doc „Stefan-Punkte“ (https://claude.ai/artifact/WijxunV8fUK55H6gXGevYW), Kontakte, Wortlaute und Erlaubnisse in „Kontakte und Erlaubnisse“ (https://claude.ai/artifact/R3iZ8UVd4B87AHC7HgMMiJ), Mails und Entwürfe in „Loipenblick Mail-Ausgang“ (https://claude.ai/artifact/KLQYNS2j4ULWi6Jj8SkmTL), alles Weitere in der Übersicht „Loipenblick Ablage“ (https://claude.ai/artifact/VRomnr67DieE5ruV4tVJ74). In `docs/projektplan.md` steht dazu nur ein Eintrag ohne Namen, Mailadressen und Verhandlungsdetails, der das Doc verlinkt (Thread-Link bleibt). Erlaubnisbelege in `docs/erlaubnisse/` sind nur ein Kurzbeleg (Organisation, Datum, Kernaussage, Bedingung), damit der B31-Check läuft; der Volltext gehört ins Doc. Punkte 1 bis 6 gelten sinngemäß mit dem Doc als Ort. Der Altbestand im Repo bleibt bis zur Bereinigung (Greta, nach Stefans Entscheidungen) unverändert.

## 8. Neue Quellen: erst einbinden, dann fragen

*(Stefans Standardregel vom 02.12.2026; gilt für Koordinator und alle Threads.)*

1. Neue Quellen werden zuerst eingebunden, auch mit Status, wenn robots.txt und Nutzungsbedingungen den Abruf zulassen. Sie laufen auf `erlaubnis: nur_test`, also nur auf der Testseite, nicht öffentlich.
2. Danach werden die Betreiber um Erlaubnis gefragt. Der Thread bereitet die Erlaubnismail nur vor (Entwurf unter `/mnt/project-files/livegang/vorbereitung/`, Eintrag in `docs/kontaktliste.md` und im Projektplan); **Stefan versendet sie**.
3. Ausnahmen bleiben: bei robots-Sperre oder ausdrücklicher Ablehnung wird nicht eingebunden (dokumentieren), und öffentlich geschaltet wird nur mit `liegt_vor`.
4. **Mails als Entwurf im Postfach (Stefan 11.12.2026):** Jede Mail, die Stefan versenden soll (Erlaubnis-, Rückfrage-, Antwortmails), legt der Thread zusätzlich zur Datei als **Entwurf** im Postfach `service@loipen-blick.de` ab (Mail-Connector `create_draft`, Ordner Drafts), **nie senden**. Stefan prüft und sendet selbst. Fehlt eine Adresse, steht der Entwurf erst nach ihrer Klärung dort; im Projektplan steht dann „Adresse fehlt“. Nach dem Versand hakt der Koordinator ab.

## 9. Kein "offen" ohne Beleg (Münsingen, 11.12.2026)

*(Stefans Auftrag vom 11.12.2026: So etwas wie Münsingen darf nicht mehr vorkommen.)*

Münsingen zeigte Loipen grün, obwohl kein Schnee lag: Das toubiz-Feld `status` ist von Hand gesetzt und hat keinen Zeitstempel; `currentInformation` nannte „Schneehöhe: 0 cm, Stand: 07.01.2025“.

1. **Jede Quelle erklärt in `sources.yaml` unter `config.offen_beleg`, wie sie „offen“ belegt:** `pflicht` (offen ohne eigenen Stand der letzten 7 Tage, gespurte Kilometer oder Schneehöhe > 0 bleibt „offen“, trägt aber den Hinweis „Der Betreiber meldet offen, nennt aber keine Zeitangabe“; seit 27.12.2026, Stefan: Meldet der Betreiber „geöffnet“, zeigen wir „offen“, auch ohne Zeit. Den Schutz gegen grün ohne Beleg übernimmt die Schnee- und Wetterprüfung D19; `loipen/ablauf.py`) oder `quelle_belegt` (die Quelle nennt je Loipe Stand oder Messwert, durch Fixture-Test belegt).
2. **Neue Quellen starten mit `pflicht`.** `quelle_belegt` setzt man nur, wenn der Fixture-Test zeigt, dass Stand oder Messwert je Loipe mitkommt. Bewusste Ausnahmen ohne Stand: `chiemgau-web` (Stefan 20.12.2026) und `montafon` (23.12.2026: Betreiber pflegt die Liste nachweislich, 4 von 37 Loipen wechselten in zwei Wochen) und `oberwiesenthal` (23.12.2026: ebenso, 2 von 12 Loipen in sechs Tagen). Ebenso `salzburger-sportwelt`, `hochkoenig`, `saalachtal`, `lungau` und `zell-am-see-kaprun` (26.12.2026, Stefan: Betreiber meldet „Geöffnet“, wir zeigten „unbekannt“): Die Listen führen offen und zu gemischt (Sportwelt 17 offen und 29 zu, Zell 2 und 9, Lungau 3, 4 teilweise und 7), „zu“ steht also bewusst da. Die Schnee- und Wetterprüfung D19 gilt weiter. Klostertal bleibt `pflicht` (Betreiberseite lieferte am 26.12. HTTP 500).
3. **Automatische Prüfung:** `tests/test_offen_beleg.py` schlägt fehl, wenn eine Quelle die Angabe fehlt. Der Altbestand (`tests/offen_beleg_altbestand.txt`, 66 Quellen) ist noch ungeprüft; die Liste darf nur kleiner werden. Wer eine Quelle anfasst, prüft sie auf Beleg und streicht sie aus der Liste.
4. Der Stand der Quelle muss im Adapter gelesen werden (`quelle_aktualisiert_at`), sonst greift auch die Plausibilitätsprüfung (D19) nicht.

## 10. Unabhängige Prüfer (Prüferplan 13.12.2026)

*(Stefan hat am 13.12.2026 alle zehn Schritte des [Plan-Docs](https://claude.ai/artifact/SAqzgugAieC9F1WCV2268R) freigegeben, dazu Schritt 11 Sicherheit.)*

Prüfer lesen nur, ändern keinen Code und keine Daten, und verlassen sich nicht auf Aussagen von Threads. Sie melden über
eine feste Datei und GitHub-Issues; Reparaturen macht ein neuer Thread mit Modellzeile nach Abschnitt 4.

| Name | Prüfer | Definition | Werkzeug | Ergebnis | Rhythmus, Modell |
|---|---|---|---|---|---|
| Anna | Datenprüfer | `.claude/agents/datenpruefer.md` | `scripts/stichprobe.py` | `docs/pruefberichte/daten-<Datum>.md`, Issues `datenfehler` | Di und Fr, Sonnet 5.5 |
| Markus | Betriebsprüfer | `.claude/agents/betriebspruefer.md` | Workflow „Betriebspruefung“ (`scripts/betriebsbericht.py`, täglich 8 Uhr, ohne Token) | Branch `pruefberichte`, Sammel-Issue `betrieb` | Agent nur bei Gelb/Rot und montags, Haiku 5.5 |
| Lena | Rechte-Prüfer | `.claude/agents/rechtepruefer.md` | `scripts/rechtebericht.py` | `docs/pruefberichte/rechte-<Monat>.md` | monatlich, Opus 5.5 |
| Sabine | Retro | `.claude/agents/retro.md` | Prüfberichte, PR-Texte | Issues `idee`, Archiv Projektplan | monatlich, Opus 5.5 |
| Jonas | Sicherheitsprüfer | `.claude/agents/sicherheitspruefer.md` | `/security-review`, `pip-audit` in der CI | `docs/pruefberichte/sicherheit-<Monat>.md`, Issues `sicherheit` | monatlich, Opus 5.5 |

**Namensregel (Stefan, 17.12.2026):** Agenten haben menschliche Vornamen, je zur Hälfte weiblich und männlich. Der Koordinator heißt Klaus. Die wiederkehrenden Prüfer behalten ihren festen Vornamen (Tabelle oben, auch in `.claude/agents/*.md`) und unterschreiben Berichte damit. Neue Threads stellen sich mit einem Vornamen vor und behalten ihn; Thread-Titel bleiben beschreibend. Die geplanten Läufe (Trigger) heißen unverändert.

**Fehlalarm-Wächter D19 (19.12.2026):** Der Betriebsbericht wird gelb, wenn die Plausibilitätsregel mehr als 30 Loipen oder
mehr als 8 % der Offen-Meldungen geschlossen zeigt; jede Datenprüfer-Stichprobe enthält drei so geschlossene Loipen.

Ein Region-Thread gilt erst als fertig, wenn der Datenprüfer seine Region zweimal mit mindestens 95 % Trefferquote geprüft
hat. Die Live-Prüfung wird nur bei **neuen** Störungen rot; bekannte stehen mit Ablaufdatum in
`config/bekannte-stoerungen.yaml`.

