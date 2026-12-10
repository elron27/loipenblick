# Live-Seite mit vermindertem Datensatz (B35)

> Stand 10.12.2026. Zweck: Quellbetreiber sollen in einer Erlaubnis-Mail auf eine echte Seite schauen können. Stefan am 10.12.: Die Seite soll aussehen wie die Live-Seite, nur mit vermindertem Datensatz. Im Code und in der `.env` heißt sie weiter „Vorschau“. Stefan am 10.12. abends: „wir gehn live“, mit Google an (`LOIPEN_VORSCHAU_SUCHMASCHINEN=true` in der `.env`).

Nicht verwechseln: Der Container `vorschau` in `docker-compose.yml` ist die alte Heimnetz-Ansicht der Testseite (Port 8080). Die kleine öffentliche Vorschau liegt im Heimnetz auf Port 8081 (Container `vorschau-klein`).

## Was die Vorschau zeigt

| | Testseite (test.loipen-blick.de) | Vorschau | Öffentliche Seite (`LOIPEN_OEFFENTLICH=true`) |
|---|---|---|---|
| Quellen `liegt_vor` | ja | **ja** | ja |
| Quellen `ausstehend` (z. B. nach der Frist) | ja | **nein** | ja |
| Quellen `nur_test` (z. B. Chiemgau) | ja | nein | nein |
| Quellen `abgelehnt` | nein | nein | nein |
| Gebiete unter `nur_test` (Achensee) | ja | nein | nein |
| Suchmaschinen | gesperrt | **gesperrt**, mit `LOIPEN_VORSCHAU_SUCHMASCHINEN=true` erlaubt | erlaubt |
| Hinweis oben | „Testversion“ | keiner, mit `LOIPEN_VORSCHAU_HINWEIS=true` „Vorschau, nicht immer aktuell“ | keiner |
| Zähler, Push, Spendenlink | je nach `.env` | je nach `.env` | je nach `.env` |
| Abo und Meldungen | je nach `.env` | **aus** (der NAS gleicht sie nur mit einer Seite ab) | je nach `.env` |
| Mitmach-Seite | je nach `.env` | aus | aus |

Quellen mit Zustimmung am 10.12.2026 (Belege in [erlaubnisse/](erlaubnisse/)):

- Tirol Werbung (tirol.at), Freigabe 23.11.: Quellangabe und Link auf tirol.at.
- Olympiaregion Seefeld (Loipenbericht), Freigabe 27.11.: Quellangabe und Link auf seefeld.com.
- Tourismusverband Kaiserwinkl (Loipenbericht), Freigabe 24.11.: Quellangabe und Link, bis der Verband ein Widget geklärt hat.
- Open Data Hub Südtirol (LTS): Daten unter CC0.

**Nicht dabei:** Chiemgau (nur nicht kommerziell erlaubt, Abrufweg über Greensolutions noch offen, bleibt `nur_test`).

Die Bedingung „Quellangabe und Link“ ist erfüllt: Jede Loipe nennt ihre Quelle mit Link, die Seite „Hinweise und Betreiber“ listet nur diese Quellen mit Link und erklärt, dass nur Gebiete mit Zustimmung gezeigt werden. Mit den Fixtures vom November sind es 835 Loipen in 95 Gebieten (Tirol, Südtirol, dazu Bayrischzell, das tirol.at mitführt). Kommt eine neue Freigabe dazu (`erlaubnis: liegt_vor` mit Beleg), erscheint die Quelle beim nächsten Lauf von selbst in der Vorschau; der Test `test_b35_echte_fixtures_…` erinnert dann daran, diese Liste nachzuführen.

## Wie es technisch läuft

1. Der Worker ruft wie bisher alle Quellen ab und baut die Testseite.
2. Mit `LOIPEN_VORSCHAU=true` oder `LOIPEN_VORSCHAU_UPLOAD_URL` baut er im selben Lauf aus derselben Datenbank eine zweite Seite in `site-vorschau/` (neben der `docker-compose.yml`). Es gibt keinen zweiten Abruf bei den Quellen.
3. Steht `LOIPEN_VORSCHAU_UPLOAD_URL` in der `.env`, lädt er sie auf dieses eigene Ziel hoch. Vorher prüft er: Impressum (Name, Anschrift, E-Mail), Datenschutz (`LOIPEN_HOSTER` oder eigener Text) und eine `https://`-Adresse in `LOIPEN_VORSCHAU_URL`. Fehlt etwas, lädt er nichts hoch und schickt einen Push mit dem fehlenden Teil.

Neue `.env`-Namen (nur Namen, Werte nie ins Repo oder in den Chat): `LOIPEN_VORSCHAU`, `LOIPEN_VORSCHAU_UPLOAD_URL`, `LOIPEN_VORSCHAU_UPLOAD_PASSWORT`, `LOIPEN_VORSCHAU_URL`, `LOIPEN_VORSCHAU_SUCHMASCHINEN`, `LOIPEN_VORSCHAU_HINWEIS`.

## Was Stefan vor dem Hochladen tun muss

Der Thread führt Schritt für Schritt, je Nachricht ein Schritt. Reihenfolge:

| # | Schritt | Stand 10.12. laut Projektplan |
|---|---|---|
| 1 | Image-Update am NAS nach dem Merge ([nas-update.md](nas-update.md)), neue `docker-compose.yml` übernehmen | offen |
| 2 | `LOIPEN_VORSCHAU=true` in die `.env`, Container neu erstellen, nach dem nächsten Lauf `http://<NAS>:8081` im Heimnetz ansehen | offen |
| 3 | Impressum mit Adresse in der `.env` (`LOIPEN_IMPRESSUM_NAME`, `_ANSCHRIFT`, `_EMAIL`) | als erledigt markiert, am NAS kurz bestätigen |
| 4 | Datenschutzerklärung: `LOIPEN_HOSTER` gesetzt oder eigener Text (`LOIPEN_DATENSCHUTZ_DATEI`) | als erledigt markiert, am NAS kurz bestätigen |
| 5 | netcup: Let's Encrypt für `loipen-blick.de` (und `www.`) einschalten, „HTTP auf HTTPS umleiten“ an | offen |
| 6 | netcup: `kontakt@loipen-blick.de` als Weiterleitung auf dein Postfach, Testmail schicken | offen |
| 7 | netcup: eigenes FTP-Konto nur für den Web-Ordner der Hauptadresse anlegen (nicht `loipentest`) | offen |
| 8 | `.env`: `LOIPEN_VORSCHAU_UPLOAD_URL`, `LOIPEN_VORSCHAU_UPLOAD_PASSWORT`, `LOIPEN_VORSCHAU_URL=https://loipen-blick.de`, `LOIPEN_VORSCHAU_SUCHMASCHINEN=true`, Container neu erstellen | offen; Stefan am 10.12.: „wir gehn live“, Google sofort an |
| 9 | Nach dem ersten Upload: `https://loipen-blick.de` am Handy und PC prüfen (Impressum, Datenschutz, Quellen-Links), `https://loipen-blick.de/robots.txt` zeigt `Allow: /` und die Sitemap; dann Search Console (Sitemap senden), Bing, UptimeRobot | offen |

Spendenlink und „nicht kommerziell“: am 09.12. entschieden (Spendenlink bleibt, gilt als nicht kommerziell). Er erscheint, sobald `LOIPEN_SPENDEN_URL` in der `.env` steht, wie auf der Live-Seite.

## Später: Übergang zum Livegang

Zwei Wege, beide nur auf Stefans Wort: Entweder bleibt diese Seite die Hauptseite und bekommt `LOIPEN_VORSCHAU_SUCHMASCHINEN=true`; dann wächst sie mit jeder neuen Freigabe von selbst. Oder am Livegang-Tag lädt die Testseite mit `LOIPEN_OEFFENTLICH=true` auf die Hauptadresse (Checkliste Schritt 16); dann die `LOIPEN_VORSCHAU*`-Zeilen aus der `.env` nehmen, sonst überschreiben sich beide Seiten im selben Web-Ordner.
