# Pflichtfelder Tirol Nord und Ost (D28)

Ziel (Stefan, 09.12.2026): Bei keiner Loipe der Region steht „unbekannt“. Pflichtfelder: Parkplatz (Name, Koordinate, Gebühr oder kostenlos), Länge, Gespurt, Klassisch, Skating, Schwierigkeit, Technik, Rundkurs, Flutlicht.
Region: Achensee/Karwendel, Alpbachtal/Wildschönau, Außerfern, Innsbruck, Kaiserwinkl, Kitzbüheler Alpen, Kufsteinerland, Osttirol, Seefeld, Wilder Kaiser, Zillertal (613 Loipen).

Prüfung: `python scripts/pflichtfelder.py --seite <Seite> --gruppe tirol-nord-ost [--liste]` (Exit-Code 1, solange ein Feld fehlt).

## Wie die Felder gefüllt werden

| Feld | Quelle, in dieser Reihenfolge | Kennzeichnung auf der Seite |
| --- | --- | --- |
| Länge, Schwierigkeit, Technik, Beleuchtung | Quelle der Loipe; tirol.at-Detailseiten (`config/stammdaten/tirolat.yaml`, Runner-Lauf 09.12.); Angaben einer verdeckten Dublette | „laut …“ bei Dubletten |
| Länge, Rundkurs | sonst aus dem Streckenverlauf (GPX/OSM) berechnet | „aus dem Streckenverlauf berechnet“ |
| Rundkurs | tirol.at: Ausgangspunkt gleich Endpunkt | – |
| Klassisch, Skating, Gespurt | Quelle; sonst aus Gesamtstatus und Technik abgeleitet; geschlossen = 0 km; offen = ganze Länge als Schätzung | „abgeleitet“ bzw. „geschätzt“ |
| Parkplatz | von Hand recherchiert (`config/gebiete.yaml`), sonst OSM-Parkplatz bis 1 km am Loipenstart (`config/osm/`) | „laut OpenStreetMap“ |

Gespurt, Klassisch und Skating sind Tageswerte: Meldet die Quelle keinen Status, verlangt das Prüfskript sie nicht, die Seite zeigt „keine Angabe der Quelle“.

## Stand

Messung an der Seite aus den Schnappschüssen (613 Loipen), unbekannte Pflichtfelder:

| Feld | Ausgang | 09.12. nach tirol.at-Stammdaten | 09.12. nach OSM-Parkplätzen und osm-loipen |
| --- | ---: | ---: | ---: |
| Parkplatz | 613 | 373 | 2 |
| Parkplatz: Gebühr oder kostenlos | 613 | 467 | 207 |
| Länge | 332 | 67 | 52 |
| Schwierigkeit | 551 | 104 | 75 |
| Technik | 515 | 75 | 51 |
| Rundkurs | 556 | 234 | 204 |
| Flutlicht | 548 | 102 | 89 |
| Gespurt, Klassisch, Skating | – | 0 | 0 (nur bei bekanntem Status verlangt, 1 Loipe ohne Status) |

Größte Reste je Gebiet: Mieminger Plateau, Pillerseetal, Wildschönau, Kitzbühel, Sellraintal, Zell/Gerlos, Seefeld/Scharnitz, Obertilliach. Das sind meist Loipen aus Ortsquellen (Intermaps, TVB-Listen) ohne eigene Stammdaten; sie werden von Hand in `config/loipenfelder/tirol-nord-ost.yaml` ergänzt.

## Lücken mit Begründung

Wird mit jedem Lauf fortgeschrieben. Offen: Parkplatz-Gebühren (OSM nennt sie nur teilweise), Rundkurs ohne Streckenverlauf (tirol.at sperrt die GPX per robots.txt), Loipen, deren Detailseite bei tirol.at fehlt (404).

## Stand 10.12.2026 (Fortsetzung, Handrecherche mit Beleg)

Seit „Quelle nennt keine Angabe, geprüft am …“ zählt, ist die Prüfung bei 2 von 626 Loipen offen (Parkplatz). Echte Werte statt belegter Lücken (Ziel Stefan: Gebühr, Länge, Schwierigkeit, Technik, Flutlicht, Rundkurs):

| Feld | belegte Lücke Ausgang 10.12. | nach Handrecherche |
| --- | ---: | ---: |
| Parkgebühr | 211 | 211 |
<<<<<<< HEAD
| Rundkurs | 212 | 205 |
| Flutlicht | 94 | 70 |
| Schwierigkeit | 69 | 54 |
| Länge | 46 | 34 |
| Technik | 45 | 40 |

Erledigt: Pillerseetal und 17 Intermaps-/TVB-Einträge, die dieselbe Loipe wie ein tirol.at-Eintrag sind (Werte von dort, Hinweis „gleiche Loipe laut tirol.at: …“ mit Beleg-URL; Hall-Wattens, Sellraintal, Zugspitz Arena, Wildschönau, Alpbachtal, Kössen, Defereggental). Pillerseetal: Loipenliste des TVB bei kitzbueheler-alpen.com, Beleg-URL je Eintrag in `config/loipenfelder/tirol-nord-ost.yaml`; beleuchtet sind dort nur die Nachtloipen L6.2, L13.1 und L15 a; Parkplatz und Rundkurs nennt die Seite nicht, Loipen im Pillerseetal sind gebührenpflichtig (Loipengebühr, keine Parkgebühr).
Offen und Grund: Seit der Umstellung auf „Alle Domains“ sind die Tourismusseiten erreichbar (nur innsbruck.info liefert 403). Parkgebühren nennt keine der Seiten, nur die Loipengebühr; Rundkurs ließe sich aus GPX-Verläufen der TVB-Seiten berechnen (noch nicht umgesetzt). Größte Reste: Pillerseetal (47), Wildschönau (43), Hall-Wattens (35), Kitzbühel (35), Sellraintal (34).
=======
| Rundkurs | 212 | 212 |
| Flutlicht | 94 | 87 |
| Schwierigkeit | 69 | 66 |
| Länge | 46 | 46 |
| Technik | 45 | 45 |

Erledigt: Pillerseetal (Loipenliste des TVB bei kitzbueheler-alpen.com, Beleg-URL je Eintrag in `config/loipenfelder/tirol-nord-ost.yaml`). Dort ist nur L13.1 (Hochfilzen) als beleuchtet genannt; Parkplatz und Rundkurs nennt die Seite nicht, Loipen im Pillerseetal sind gebührenpflichtig (Loipengebühr, keine Parkgebühr).
Offen und Grund: Wildschönau, Alpbachtal, Seefeld (seefeld.com) und Osttirol brauchen die Seiten der Tourismusverbände; wildschoenau.com antwortete am 10.12. mit HTTP 500. Hall-Wattens, Zugspitz Arena, Hohe Salve, Mieming, Innsbruck (innsbruck.info) sind in der Cloud-Umgebung nicht freigegeben. Größte Reste: Pillerseetal (47), Wildschönau (43), Hall-Wattens (35), Kitzbühel (35), Sellraintal (34).
>>>>>>> origin/main
