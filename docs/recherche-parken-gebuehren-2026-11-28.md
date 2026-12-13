# Handrecherche Parken und Loipengebühren, 28.11.2026

Auftrag: Parkplätze und Gebühren (Loipengebühr, Tageskarte, Parken) großflächig ergänzen, Südostbayern zuerst,
dann Tirol und Salzburg. Webcams und Verleih macht ein anderer Thread. Gelesen über Websuche und Web-Abruf (die
Cloud-Umgebung erreicht die Ortsseiten per curl nicht). Jede Angabe steht mit Quell-URL und `geprueft_am: 2026-11-28`
in `config/gebiete.yaml`. Übernommen sind nur Fakten (Beträge, „kostenlos“), keine Texte.

`eur` ist die Tageskarte für Erwachsene ohne Gästekarte. `eur: null` heißt: Betrag unbekannt oder freiwillig, der
Text sagt, was bekannt ist.

## Ergebnis

Gebiete mit Loipengebühr: **40 statt 14** (von 267). Neu:

| Gebiet | Loipengebühr | Quelle |
|---|---|---|
| Inzell | freiwillige Nutzungsgebühr, Kassen an den Einstiegen (kein Betrag) | inzell.de, Faltblatt Loipenpflege 12/2024 |
| Chieming | kostenlos (tourinfra-Merkmal „Kostenfrei“ bei beiden Loipen) | tourinfra details.php |
| Seefeld, Leutasch | Tageskarte 15 €, mit Gästekarte 11 €, Kinder bis 15 frei (2026/27) | seefeld.com, Trail tickets and prices |
| Brixental | kostenlos (Kitzbüheler Alpen, nur Pillerseetal kostet) | kitzbueheler-alpen.com |
| Kitzbühel | Sportloipe: Loipe und Parken kostenlos; übrige Loipen ohne Angabe | kitzbueheler-alpen.com |
| Gastein | Dorf-, Bad Hofgastein, Bad Gastein kostenlos; Sportgastein ab 9 € | gastein.com |
| Bad Mitterndorf (Tauplitz) | 17 €, mit Auffahrt 25 €, Kinder bis 15 frei (2026/27) | steiermark.com/loipengebuehren |
| Ramsau am Dachstein | 21,50 €, mit WinterCard 18,50 €, Kinder bis 15 frei (2026/27) | schladming-dachstein.at |
| Ötztal, Sölden, Obergurgl, Vent | kostenlos | oetztal.com |
| Pitztal, Pitztaler Gletscher | Tageskarte 12 €, Saison 70 €, mit Guest Card inklusive, Kinder unter 10 frei | pitztal.com/de/loipentickets |
| Zugspitz Arena, Berwang, Namlos | kostenlos | Pressetext Tiroler Zugspitz Arena Winter 26/27 |
| Serfaus-Fiss-Ladis | kostenlos (Bergbahn zu Höhenloipen kostet) | serfaus-fiss-ladis.at |
| Tannheimer Tal | **korrigiert 12.12.2026:** Loipenticket 10 €/Tag, Saison 120 € (vorher fälschlich „kostenlos“ nach tirol.at) | tannheimertal.com/…/loipenticket-preise |
| Lienz, Hochpustertal, Defereggental, Matrei, Kals | Tageskarte 12 € (beim Kontrolleur 17 €), Kinder bis 13 frei (2026/27) | osttirol.com |

Parkplätze: Bischofswiesen neu mit **Parkplatz Aschauerweiher, kostenlos** (berchtesgaden.de; Koordinate vom
gleichnamigen Parkplatz im OSM-Auszug).

Nebenbei: Die Saisonprüfung (B32) erkennt jetzt auch Beträge der Form „Euro 12,00“ (Pitztal), sonst hätte sie
die Gebühr jedes Jahr als „nicht mehr gefunden“ gemeldet.

## Gefunden, aber nicht eingetragen

- **Tannheimer Tal Parken**: Parkgebühren je nach Ort 1–8 € (Schmieden 7 €, Vilsalpsee 8 €), „Tannheimer Tal Ticket“
  5 € für 24 h nur per App Parkster; im Winter Nachtparkverbot (tannheimertal.com, FAQ Parken). Ohne Zuordnung zu
  einzelnen Loipenparkplätzen, deshalb kein Eintrag. Ein Feld „Parken im Gebiet“ (Text ohne Koordinate) fehlt.
- **Lungau (Loipenfuchs)**: Tageskarte 6 €, nur für Loipen in Mauterndorf, Lignitz und St. Andrä; unser Gebiet
  Prebersee gehört nicht dazu.
- **Dolomiti NordicSki (Südtirol)**: Wochenkarte 65 €, Saison 145 €, Kinder bis 13,9 frei (2026/27), aber keine
  Tageskarte auf der Seite; regionale Tageskarten stehen nur in den Shops der Regionen. Südtirol bleibt offen.
- **Isny**: Saisonpickerl 25 € laut schneehoehen.de (Fremdseite), auf isny.de noch nicht bestätigt.
- **Oberstdorf**: keine Loipengebühr genannt; Zufahrt Rohrmoos nur über private Mautstraße, ca. 5 € in Münzen.
- **Tiroler Zugspitz Arena**: Parkplätze Ponöfen, Hochmoosexpress, Egghof, Sonnbichllift, Hotel Fischer am See
  (Faltblatt 2019/20, ohne Gebühr, veraltet).
- **Kitzbühel**: Parkplatz Golfplatz Schwarzsee „Free car park“ (kitzbuehel.com), aber keine bestätigte Koordinate;
  steht deshalb nur im Gebührentext.
- **Wildschönau**: nur Bergbahn Markbachjoch (Erwachsene 23,50 €), keine Loipengebühr.
- **Ötztal**: Parkplätze ohne Beträge (Niederthai Sennhof, Längenfeld, Sölden Postplatz, Vent, Obergurgl
  Festkoglbahn frei, Ortsmitte kostenpflichtig) nur aus der Zusammenfassung des Web-Abrufs, nicht wörtlich geprüft.

## Gesucht, keine Angabe gefunden (Lücken)

- **Südostbayern**: Tegernseer Tal (tegernsee.com nennt weder Gebühr noch „kostenlos“), Fischbachau, Sachrang
  (Loipe), Siegsdorf, Berchtesgaden, Schönau, Ramsau, Marktschellenberg (berchtesgaden.de-Tourenseiten ohne
  Gebühr und ohne Parkplatz außer Aschauerweiher). Inzell: Parkgebühren unbekannt.
- **Tirol**: Kufsteinerland, Wilder Kaiser, Alpbachtal, Wildschönau, Zillertal (Fügen, Zell-Gerlos, Mayrhofen, Tux),
  St. Anton/Arlberg, Paznaun, Innsbruck und Umgebung (innsbruck.info nicht abrufbar), Stubai, Kühtai, Sellraintal,
  Wipptal, Hall-Wattens, Imst, Kaunertal, Landeck, Tiroler Oberland, Reutte, Lechtal, Jochberg, Obertilliach
  (Osttirol-Seite nennt Obertilliach nicht ausdrücklich), Silberregion Karwendel, Mieming.
- **Salzburg**: Prebersee (Lungau).
- **Allgäu**: Oberstdorf, Hörnerdörfer, Balderschwang, Wertach, Pfronten, Füssen, Kleinwalsertal (Seiten ohne Gebühr).
- Nicht angefangen: Schweiz (Loipenpass), Südtirol, Steiermark außer Ausseerland/Ramsau, Kärnten.
- Parkgebühren mit Betrag: auf fast keiner offiziellen Seite. Die meisten Ortsseiten nennen Parkplätze ohne Preis.
  Ergiebiger wären die Loipen-Detailseiten bei bergfex (z. B. „Parkplatz Blattlhof – kostenlos“), die wir aber als
  Quelle bisher nicht von Hand auswerten.

## Nächste Schritte

1. Schweiz: Loipenpass Schweiz (landesweit) und regionale Tageskarten, viele Gebiete auf einmal.
2. Südtirol: Tageskarten je Dolomiti-NordicSki-Region (Drei Zinnen, Antholz, Gsies, Ahrntal, Seiser Alm, Gröden).
3. Tirol-Lücken über tirol.at-Loipenseiten (dürfen wir nutzen, B31) nach Parkplatzangaben durchsuchen.
4. Entscheidung Stefan: Feld für Parkinfo je Gebiet ohne Koordinate anzeigen (z. B. Tannheimer Tal Ticket)?

## Etappe 2 (28.11.2026 abends): Südtirol

| Gebiet | Loipengebühr | Quelle |
|---|---|---|
| Antholz | Tageskarte 14 € (Kontrolleur 17 €), Woche 56 €, Saison 130 €, Kinder bis 14 frei (2026/27) | antholzertal.com |
| Gsies | Tageskarte 15 € (auf der Loipe 17 €), Woche 52 €, Saison 125 €, Kinder bis 13 frei (ohne Jahresangabe) | gsieser-tal.com |
| Toblach | Langlaufticket ab 16 € (2026/27, gilt Drei Zinnen und Cortina), Kinder bis 13 frei | dreizinnen.com |
| Niederdorf | Langlaufticket ab 16 € (2026/27) | dreizinnen.com |
| Sexten | Ticket nötig, Betrag nicht genannt, Kinder bis 13 frei (2026/27) | dreizinnen.com |
| Seiser Alm | kostenpflichtig, Betrag nicht genannt, Kinder unter 14 frei | seiseralm.it |

Dolomiti NordicSki (alle Netze): Woche 65 €, Saison 145 €, Kinder bis 13,9 frei (dolomitinordicski.com, 2026/27).

Nicht eingetragen: Gröden (Preise Monte Pana 12 € nur aus einer Zusammenfassung des Web-Abrufs, nicht wörtlich
geprüft), Ahrntal (nur suedtirol.com, ein privates Portal, ohne Betrag), Innichen und Prags (keine Seite, die das
Gebiet ausdrücklich nennt), Kronplatz, St. Vigil, Gitschberg, Eisacktal, Eggental, Vinschgau, Cortina, Comelico.

## Etappe 3 (28.11.2026 nachts): Schweiz

Preise in CHF, deshalb bleibt `eur` leer und der Betrag steht im Text. Der landesweite Schweizer Langlaufpass
kostet je nach Seite CHF 160 (Davos, Goms, Saastal, Engadin) oder CHF 140 (Adelboden-Lenk-Kandersteg, Gstaad,
vermutlich Vorverkauf); er ist deshalb nirgends eingetragen.

| Gebiete | Loipengebühr | Quelle |
|---|---|---|
| Oberengadin-Seen, St. Moritz, Pontresina, Samedan-Bever, Zuoz-S-chanf, Zernez, Scuol | Tagespass CHF 10, Woche CHF 30 (Maloja bis Martina), Saison Oberengadin CHF 80; Kinder bis 16 frei | engadin-skimarathon.ch |
| Davos, Klosters | Tageskarte CHF 10, mit Gästekarte CHF 9; Woche CHF 40; bis 16 frei | davos.ch |
| Obergoms, Goms-Münster | Tageskarte CHF 16 inkl. MGBahn Oberwald–Fiesch, Saison CHF 159; bis 16 frei | goms.ch |
| Saas-Fee, Saas-Grund, Saas-Almagell | Tageskarte CHF 14, mit SaastalCard CHF 7; bis 16 frei | saas-fee.ch |
| Adelboden | Tageskarte CHF 10, mit Gästekarte CHF 7 | adelboden-lenk-kandersteg.ch |
| Kandersteg | Tageskarte CHF 12, mit Gästekarte CHF 10; Sunnbüel und Läger kostenlos | adelboden-lenk-kandersteg.ch |
| Lenk im Simmental | Tageskarte CHF 12, mit Simmental Card CHF 10 | adelboden-lenk-kandersteg.ch |
| Jaunpass-Boltigen | Tageskarte CHF 10 | adelboden-lenk-kandersteg.ch |
| Gstaad, Zweisimmen-Sparenmoos | Tagespass Saanenmöser–Reusch CHF 10, Regionalpass Saison CHF 80 | gstaad.ch |
| Arosa Lenzerheide | Loipenpass Lenzerheide ab CHF 10 | arosalenzerheide.swiss |

Nicht eingetragen: Andermatt (nur Wochenpass Urserental ab CHF 50, Sedrun nicht genannt), Engelberg (keine Preise),
übrige Schweizer Gebiete nicht gesucht.

## Etappe 4 (29.11.2026 nachts): Tirol-Lücken und Kärnten

| Gebiet | Loipengebühr | Quelle |
|---|---|---|
| Kitzbühel | jetzt kostenlos (statt nur Sportloipe): „Langlaufen in Kitzbühel ist kostenlos“, 70 km | kitzbuehel.com (Schnappschuss 19.11. in tests/fixtures) |
| Wipptal | kostenlos (alle ausgewiesenen Loipen) | wipptal.at |
| Paznaun (Ischgl, Galtür) | 9 € pro Tag, ab 14 Uhr 3 €, Woche 36 €; 50 bis 70 kostenlose Parkplätze an der Galtürer Bergbahn | ischgl.com |
| Hall-Wattens | Panoramaloipe Rinn kostenlos, übrige ohne Angabe (`eur` leer) | innsbruck.info |
| Weissensee (Kärnten) | Tagesgäste ab 12 Jahren 9 € Unterstützungsbeitrag (Tagesarmband), PremiumCard-Gäste frei | weissensee.com |

Weissensee stammt aus einer Zusammenfassung des Web-Abrufs, die den Satz mit Betrag wörtlich zitiert; bei der
Saisonprüfung (B32) wird er automatisch gegengeprüft.

Nicht abrufbar oder ohne Angabe: kufstein.com, wilderkaiser.info, fuegen.at, zillertalarena.com (Abruf scheitert),
Schladming außer Ramsau (Pressetext 13.11. ohne Preise), Balderschwang und Hörnerdörfer (nur Links, kein Betrag).

Stand nach Etappe 4: 71 von 267 Gebieten haben eine Loipengebühr (Etappen 1–4, PR #64, #67, #68, #69).
Nächste sinnvolle Schritte: Tirol-Rest (Kufsteinerland, Wilder Kaiser, Zillertal, St. Anton, Stubai) über
tirol.at-Loipenseiten, Kärnten- und Steiermark-Rest, Schweiz-Rest (Wallis, Zentralschweiz, Jura), Südostbayern-Lücken.
