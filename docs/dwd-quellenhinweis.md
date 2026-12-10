# DWD-Quellenhinweis

> Wortlaut von Stefan geliefert am 10.12.2026 (Quelle: Hinweise des Deutschen Wetterdienstes zur Namensnennung nach § 7 DWDG). Gilt für alle DWD-Daten auf Loipenblick (Klimadaten Tageswerte, MOSMIX-Vorhersage über Bright Sky).

## Regeln

- Daten und Dienste ohne Veränderung (auch Auszüge oder anderes Format): Quellenhinweis Pflicht. Das DWD-Logo gilt als Hinweis.
- Bei stärkerer Veränderung oder Weiterverarbeitung: mindestens Nennung in einer zentralen Quellenliste oder im Impressum. Mögliche Zusätze: „Auf Grundlage von Daten des Deutschen Wetterdienstes, Rasterdaten graphisch dargestellt“, „… über Einzelwerte gemittelt“, „… eigene Elemente ergänzt“.
- Amtliche Wetterwarnungen des DWD dürfen nicht verändert werden; wird eine verändert, muss der Quellenhinweis entfallen. Loipenblick zeigt keine DWD-Warnungen.
- Der Hinweis steht unmittelbar neben der genutzten Information. Textform: „Quelle: Deutscher Wetterdienst“, grafisch: DWD-Logo. Links auf DWD-Seiten sind erlaubt.

## Umsetzung auf der Seite (Stand 10.12.2026)

- Vorhersage: Hinweis direkt am Wetterblock, „Quelle Bright Sky mit Daten des Deutschen Wetterdienstes“ (`loipen/generator/static/app.js`).
- Messwerte (Schneehöhe, Neuschnee): Hinweis direkt am Block, jetzt als „Quelle Deutscher Wetterdienst, Klimadaten Tageswerte“ statt „DWD …“.
- Zentral: Fußzeile „Wetter: Deutscher Wetterdienst, Bright Sky, GeoSphere Austria“ und der Absatz „Alle Angaben ohne Gewähr“ in `index.html`.
- Die Daten werden aggregiert (Summen über 24/48/72 Stunden) und umgerechnet; die zentrale Nennung deckt das ab.
