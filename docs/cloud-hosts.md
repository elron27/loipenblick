# Hosts für die Cloud-Umgebung „loipenblick“ (Stand 09.12.2026)

Zweck: Stefan trägt die Hosts unter *Funktionen > Erlaubte Websites* ein (Modus „Nur Standard-Downloadseiten“, Eingabe als `example.com` oder `*.example.com`). Die Liste ist aus `config/sources.yaml`, `config/stammdaten/`, `config/gebiete.yaml`, `config/schnee.yaml`, `config/cloud-umgebung.yaml`, den Skripten in `scripts/`, den Adaptern in `loipen/` und den Workflows abgeleitet. Nur gelesen, nichts geändert.

Hinweise
- `*.domain` deckt Unterdomänen ab (www., module., …). Ob damit auch die Hauptdomain ohne Unterdomäne gemeint ist, ist nicht sicher; wo das Repo die Hauptdomain selbst verwendet, steht sie deshalb zusätzlich in der Liste (z. B. `kempten.de`, `oetztal.com`).
- Bei großen Domains (`gv.at`, `bz.it`, `bayern.de`, `salzburg.at`, `amazonaws.com`, `gwdg.de`) steht nur der genaue Host, nie ein Platzhalter für die ganze Domain.
- „nötig“ heißt: Threads brauchen den Host für Tests und Recherche in der Cloud. „verzichtbar“: Schnappschüsse im Repo reichen, oder der Runner auf GitHub holt es. Die Cloud-Umgebung erreicht laut früheren Threads tourinfra und Overpass teilweise auch mit Freigabe nicht zuverlässig; Geofabrik-Downloads scheitern oft.
- Reihenfolge: zuerst Block A, dann B, dann C. D ist optional.
- Eine Eintragung je Zeile, `config/cloud-umgebung.yaml` (Test `tests/test_ausbau.py`) bleibt die Quelle für die Quellen-Hosts; sie ist nicht deckungsgleich mit der Einstellung in claude.ai.

## A. Quellen und Stammdaten (nötig, Priorität 1)
Kopierbar, eine Zeile je Eintrag:

```
*.achensee.com
*.alpbachtal.at
*.alpenwelt-karwendel.de
*.aschau.de
*.bayrischzell.de
*.berchtesgaden.de
*.biosphaere-alb.com
*.brightsky.dev
*.dolomitinordicski.com
*.fischbachau.de
*.freudenstadt-loipen.de
*.fuessen.de
*.hall-wattens.at
*.hochschwarzwald.de
*.ischgl.com
*.isny.de
*.kaiserwinkl.com
*.kempten.de
*.kitzbueheler-alpen.com
*.kleinwalsertal.com
*.kufstein.com
*.langlaufdorf.at
*.leutkirch.de
*.loipenportal.de
*.mapservices.eu
*.myswitzerland.com
*.nauders.com
*.nlw.at
*.oberstdorf.de
*.oetztal.com
*.openstreetmap.org
*.osttirol.com
*.pfronten.de
*.pitztal.com
*.saalfelden-leogang.com
*.salzburgerland.com
*.seefeld.com
*.serfaus-fiss-ladis.at
*.silberregion-karwendel.com
*.stantonamarlberg.com
*.steiermark.com
*.tegernsee.com
*.tirol.at
*.tiroler-oberland.com
*.tourinfra.com
*.wertach.de
*.wilderkaiser.info
*.wildschoenau.com
*.zwei-seen-land.de
dataset.api.hub.geosphere.at
kempten.de
mapsaas.intermaps.com
opendata.dwd.de
sdds4.intermaps.com
tourism.api.opendatahub.com
```

## B. OSM, Strecken, Wetter, GitHub (nötig bzw. prüfen, Priorität 2)

```
*.geofabrik.de
*.openstreetmap.fr
*.overpass-api.de
*.regionalentwicklung-oberland.de
*.waymarkedtrails.org
api.github.com
datahub.tourismus-kompetenz.de
objects.githubusercontent.com
overpass-api.de
raw.githubusercontent.com
```

## C. Handrecherche Parken, Gebühren, Webcams (nötig für die Pflichtfelder, Priorität 3)
Die Pflichtfeld-Threads (Parkplatz, Gebühr, Webcam) lesen die Gebietsseiten der Tourismusverbände von Hand nach.

```
*.achental.com
*.adelboden-lenk-kandersteg.ch
*.ahrntal.com
*.altabadia.org
*.ammergauer-alpen.de
*.antholz.com
*.antholzertal.com
*.arosalenzerheide.swiss
*.ausseerland.at
*.bayerischer-wald.de
*.bergen-chiemgau.de
*.bodenmais.de
*.chiemsee-chiemgau.info
*.davos.ch
*.dolomiti.org
*.drei-zinnen.info
*.dreizinnen.com
*.eggental.com
*.engadin.ch
*.fichtelgebirge.bayern
*.fraenkische-schweiz.com
*.gastein.com
*.gesaeuse.at
*.gitschberg-jochtal.com
*.goms.ch
*.graubuenden.ch
*.gsieser-tal.com
*.gstaad.ch
*.hoernerdoerfer.de
*.innsbruck.info
*.inzell.de
*.karwendel-urlaub.de
*.kitzbuehel.com
*.kronplatz.com
*.lungau.at
*.nassfeld.at
*.nationalpark-ferienland-bayerischer-wald.de
*.passauer-land.de
*.passeiertal.it
*.ramsau.com
*.ratschings.info
*.reitimwinkl.de
*.ritten.com
*.ruhpolding.de
*.saas-fee.ch
*.sarntal.com
*.schladming-dachstein.at
*.schnalstal.com
*.seiseralm.it
*.siegsdorf.de
*.sterzing.com
*.suedtirol.com
*.suedtirolssueden.info
*.tannheimertal.com
*.turracherhoehe.at
*.tux.at
*.ultental.it
*.valais.ch
*.valgardena.it
*.villnoess.com
*.vinschgau.net
*.weissensee.com
*.wipptal.at
adelboden-lenk-kandersteg.ch
antholzertal.com
engadin.ch
fuschlsee.salzkammergut.at
saas-fee.ch
```

## D. Verzichtbar (Priorität 4)
Schnappschüsse im Repo reichen, der Runner holt es oder es wird nur als Link angezeigt (Webcam-Anbieter, Skiverleihe, Schnee/Lawinen-Quellen der Schneekarte, Push/Healthcheck).

```
*.avalanche.report
*.bayerncloud.digital
*.consisto.net
*.engadin-skimarathon.ch
*.ettal.de
*.feratel.com
*.foto-webcam.eu
*.foto-webcam.org
*.frankenjura.com
*.frankenwald-tourismus.de
*.intersport-huber.de
*.lawinen-warnung.eu
*.oberpfaelzerwald.de
*.panomax.com
*.rhoen.de
*.rhoen.info
*.rundumwebcam.de
*.samerberg.de
*.schuler-sports.at
*.skischule-sachrang.de
*.skylinewebcams.com
*.slf.ch
*.sportauer.com
*.sportplenk.com
*.storyblok.com
*.suedtirol.info
*.terra-hd.com
*.tourismus-kiefersfelden.de
*.tourismus-oberaudorf.de
*.wetter.com
api-la-dok.bayern.de
api.indexnow.org
avalanche.report
bayerncloud.digital
bollettini.aineva.it
cds.climate.copernicus.eu
copernicus-dem-30m.s3.amazonaws.com
data.civis.bz.it
engadin-skimarathon.ch
ftp5.gwdg.de
geoservices.buergernetz.bz.it
gitlab.com
hc-ping.com
lawine.salzburg.at
lawinen-warnung.eu
lawinenwarndienst.bayern.de
lawinenwarndienst.ktn.gv.at
meteofrance.com
ntfy.sh
overpass.kumi.systems
overpass.private.coffee
regions.avalanches.org
terra-hd.com
www.aineva.it
www.salzburg.gv.at
www.tirol.gv.at
```

## Einzelnachweise
| Prio | Domain | Einträge | Einschätzung | Wofür |
|---|---|---|---|---|
| 1 | kitzbueheler-alpen.com | `*.kitzbueheler-alpen.com` | nötig |  |
| 1 | serfaus-fiss-ladis.at | `*.serfaus-fiss-ladis.at` | nötig |  |
| 1 | tirol.at | `*.tirol.at` | nötig | größte Quelle, Detailseiten |
| 1 | wertach.de | `*.wertach.de` | nötig |  |
| 1 | samerberg.de | `*.samerberg.de` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | achensee.com | `*.achensee.com` | nötig |  |
| 1 | dwd.de | `opendata.dwd.de` | nötig | opendata.dwd.de, Wetter/Schnee |
| 1 | wildschoenau.com | `*.wildschoenau.com` | nötig |  |
| 1 | freudenstadt-loipen.de | `*.freudenstadt-loipen.de` | nötig |  |
| 1 | dolomitinordicski.com | `*.dolomitinordicski.com` | nötig |  |
| 1 | rhoen.info | `*.rhoen.info` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | tegernsee.com | `*.tegernsee.com` | nötig |  |
| 1 | pitztal.com | `*.pitztal.com` | nötig |  |
| 1 | kempten.de | `*.kempten.de`, `kempten.de` | nötig | ohne www |
| 1 | leutkirch.de | `*.leutkirch.de` | nötig |  |
| 1 | ischgl.com | `*.ischgl.com` | nötig |  |
| 1 | biosphaere-alb.com | `*.biosphaere-alb.com` | nötig |  |
| 1 | brightsky.dev | `*.brightsky.dev` | nötig | Wetter |
| 1 | kufstein.com | `*.kufstein.com` | nötig |  |
| 1 | langlaufdorf.at | `*.langlaufdorf.at` | nötig |  |
| 1 | silberregion-karwendel.com | `*.silberregion-karwendel.com` | nötig |  |
| 1 | alpbachtal.at | `*.alpbachtal.at` | nötig |  |
| 1 | osttirol.com | `*.osttirol.com` | nötig |  |
| 1 | intermaps.com | `mapsaas.intermaps.com`, `sdds4.intermaps.com` | nötig | sdds4.intermaps.com, Innsbruck |
| 1 | kaiserwinkl.com | `*.kaiserwinkl.com` | nötig |  |
| 1 | stantonamarlberg.com | `*.stantonamarlberg.com` | nötig |  |
| 1 | nauders.com | `*.nauders.com` | nötig |  |
| 1 | alpenwelt-karwendel.de | `*.alpenwelt-karwendel.de` | nötig |  |
| 1 | salzburgerland.com | `*.salzburgerland.com` | nötig |  |
| 1 | frankenjura.com | `*.frankenjura.com` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | zwei-seen-land.de | `*.zwei-seen-land.de` | nötig |  |
| 1 | kleinwalsertal.com | `*.kleinwalsertal.com` | nötig |  |
| 1 | seefeld.com | `*.seefeld.com` | nötig |  |
| 1 | fuessen.de | `*.fuessen.de` | nötig |  |
| 1 | bayerncloud.digital | `*.bayerncloud.digital`, `bayerncloud.digital` | verzichtbar (Runner-Schnappschuss) | nicht parsbar, nur Schnappschuss/Beleg |
| 1 | myswitzerland.com | `*.myswitzerland.com` | nötig | snow.myswitzerland.com, Schweiz |
| 1 | hall-wattens.at | `*.hall-wattens.at` | nötig |  |
| 1 | wilderkaiser.info | `*.wilderkaiser.info` | nötig |  |
| 1 | nlw.at | `*.nlw.at` | nötig | tools.nlw.at, Kärnten (PDF) |
| 1 | tourismus-kiefersfelden.de | `*.tourismus-kiefersfelden.de` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | frankenwald-tourismus.de | `*.frankenwald-tourismus.de` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | suedtirol.info | `*.suedtirol.info` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | opendatahub.com | `tourism.api.opendatahub.com` | nötig | tourism.api.opendatahub.com, Südtirol |
| 1 | tourinfra.com | `*.tourinfra.com` | nötig | Chiemgau, Seefeld, Engadin u. a. (Loipenmanager-JSON, Stammdaten) |
| 1 | mapservices.eu | `*.mapservices.eu` | nötig | tirol.mapservices.eu, GPX per robots.txt gesperrt |
| 1 | openstreetmap.org | `*.openstreetmap.org` | nötig | Loipen-/Parkplatzdaten, Quellenhinweis |
| 1 | aschau.de | `*.aschau.de` | nötig |  |
| 1 | oberpfaelzerwald.de | `*.oberpfaelzerwald.de` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | tiroler-oberland.com | `*.tiroler-oberland.com` | nötig |  |
| 1 | isny.de | `*.isny.de` | nötig |  |
| 1 | loipenportal.de | `*.loipenportal.de` | nötig | Baden-Württemberg/Allgäu, viele Pflichtfeld-Angaben |
| 1 | geosphere.at | `dataset.api.hub.geosphere.at` | nötig | dataset.api.hub.geosphere.at und data.hub.geosphere.at |
| 1 | oetztal.com | `*.oetztal.com` | nötig | www und ohne www |
| 1 | saalfelden-leogang.com | `*.saalfelden-leogang.com` | nötig |  |
| 1 | steiermark.com | `*.steiermark.com` | nötig | Tourenportal, Stammdaten |
| 1 | fischbachau.de | `*.fischbachau.de` | nötig |  |
| 1 | berchtesgaden.de | `*.berchtesgaden.de` | nötig |  |
| 1 | hochschwarzwald.de | `*.hochschwarzwald.de` | nötig |  |
| 1 | oberstdorf.de | `*.oberstdorf.de` | nötig |  |
| 1 | bayrischzell.de | `*.bayrischzell.de` | nötig |  |
| 1 | tourismus-oberaudorf.de | `*.tourismus-oberaudorf.de` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | rhoen.de | `*.rhoen.de` | verzichtbar (Runner-Schnappschuss) |  |
| 1 | pfronten.de | `*.pfronten.de` | nötig |  |
| 2 | waymarkedtrails.org | `*.waymarkedtrails.org` | nötig | slopes.waymarkedtrails.org, Loipen-Geometrie |
| 2 | amazonaws.com | `copernicus-dem-30m.s3.amazonaws.com` | verzichtbar | copernicus-dem-30m.s3.amazonaws.com, Höhenmodell (Verzicht möglich, 30 % Abweichung, verworfen) |
| 2 | gwdg.de | `ftp5.gwdg.de` | verzichtbar | ftp5.gwdg.de, Geofabrik-Spiegel für die Inventur |
| 2 | kumi.systems | `overpass.kumi.systems` | verzichtbar | overpass.kumi.systems, Overpass-Spiegel |
| 2 | geofabrik.de | `*.geofabrik.de` | nötig | download.geofabrik.de, OSM-Auszüge (Bayern, BW, AT, CH, Südtirol) |
| 2 | openstreetmap.fr | `*.openstreetmap.fr` | nötig | download.openstreetmap.fr, Geofabrik-Ersatz |
| 2 | overpass-api.de | `*.overpass-api.de`, `overpass-api.de` | nötig | Parkplätze (Overpass) |
| 2 | private.coffee | `overpass.private.coffee` | verzichtbar | overpass.private.coffee, Overpass-Spiegel |
| 3 | slf.ch | `*.slf.ch` | verzichtbar |  |
| 3 | bz.it | `data.civis.bz.it`, `geoservices.buergernetz.bz.it` | verzichtbar |  |
| 3 | avalanche.report | `*.avalanche.report`, `avalanche.report` | verzichtbar |  |
| 3 | aineva.it | `bollettini.aineva.it`, `www.aineva.it` | verzichtbar |  |
| 3 | meteofrance.com | `meteofrance.com` | verzichtbar |  |
| 3 | gitlab.com | `gitlab.com` | verzichtbar |  |
| 3 | bayern.de | `api-la-dok.bayern.de`, `lawinenwarndienst.bayern.de` | verzichtbar |  |
| 3 | gv.at | `lawinenwarndienst.ktn.gv.at`, `www.salzburg.gv.at`, `www.tirol.gv.at` | verzichtbar |  |
| 3 | salzburg.at | `lawine.salzburg.at` | verzichtbar |  |
| 3 | lawinen-warnung.eu | `*.lawinen-warnung.eu`, `lawinen-warnung.eu` | verzichtbar |  |
| 3 | copernicus.eu | `cds.climate.copernicus.eu` | verzichtbar |  |
| 3 | avalanches.org | `regions.avalanches.org` | verzichtbar |  |
| 4 | ritten.com | `*.ritten.com` | nötig (Handrecherche) |  |
| 4 | bergen-chiemgau.de | `*.bergen-chiemgau.de` | nötig (Handrecherche) |  |
| 4 | passeiertal.it | `*.passeiertal.it` | nötig (Handrecherche) |  |
| 4 | gesaeuse.at | `*.gesaeuse.at` | nötig (Handrecherche) |  |
| 4 | ausseerland.at | `*.ausseerland.at` | nötig (Handrecherche) |  |
| 4 | schladming-dachstein.at | `*.schladming-dachstein.at` | nötig (Handrecherche) |  |
| 4 | turracherhoehe.at | `*.turracherhoehe.at` | nötig (Handrecherche) |  |
| 4 | innsbruck.info | `*.innsbruck.info` | nötig (Handrecherche) |  |
| 4 | antholz.com | `*.antholz.com` | nötig (Handrecherche) |  |
| 4 | engadin.ch | `*.engadin.ch`, `engadin.ch` | nötig (Handrecherche) |  |
| 4 | nassfeld.at | `*.nassfeld.at` | nötig (Handrecherche) |  |
| 4 | kitzbuehel.com | `*.kitzbuehel.com` | nötig (Handrecherche) |  |
| 4 | hoernerdoerfer.de | `*.hoernerdoerfer.de` | nötig (Handrecherche) |  |
| 4 | dolomiti.org | `*.dolomiti.org` | nötig (Handrecherche) |  |
| 4 | davos.ch | `*.davos.ch` | nötig (Handrecherche) |  |
| 4 | vinschgau.net | `*.vinschgau.net` | nötig (Handrecherche) |  |
| 4 | inzell.de | `*.inzell.de` | nötig (Handrecherche) |  |
| 4 | antholzertal.com | `*.antholzertal.com`, `antholzertal.com` | nötig (Handrecherche) |  |
| 4 | gastein.com | `*.gastein.com` | nötig (Handrecherche) |  |
| 4 | ahrntal.com | `*.ahrntal.com` | nötig (Handrecherche) |  |
| 4 | bodenmais.de | `*.bodenmais.de` | nötig (Handrecherche) |  |
| 4 | fraenkische-schweiz.com | `*.fraenkische-schweiz.com` | nötig (Handrecherche) |  |
| 4 | dreizinnen.com | `*.dreizinnen.com` | nötig (Handrecherche) |  |
| 4 | bayerischer-wald.de | `*.bayerischer-wald.de` | nötig (Handrecherche) |  |
| 4 | kronplatz.com | `*.kronplatz.com` | nötig (Handrecherche) |  |
| 4 | salzkammergut.at | `fuschlsee.salzkammergut.at` | nötig (Handrecherche) |  |
| 4 | gsieser-tal.com | `*.gsieser-tal.com` | nötig (Handrecherche) |  |
| 4 | valais.ch | `*.valais.ch` | nötig (Handrecherche) |  |
| 4 | graubuenden.ch | `*.graubuenden.ch` | nötig (Handrecherche) |  |
| 4 | suedtirolssueden.info | `*.suedtirolssueden.info` | nötig (Handrecherche) |  |
| 4 | fichtelgebirge.bayern | `*.fichtelgebirge.bayern` | nötig (Handrecherche) |  |
| 4 | reitimwinkl.de | `*.reitimwinkl.de` | nötig (Handrecherche) |  |
| 4 | schnalstal.com | `*.schnalstal.com` | nötig (Handrecherche) |  |
| 4 | sarntal.com | `*.sarntal.com` | nötig (Handrecherche) |  |
| 4 | karwendel-urlaub.de | `*.karwendel-urlaub.de` | nötig (Handrecherche) |  |
| 4 | altabadia.org | `*.altabadia.org` | nötig (Handrecherche) |  |
| 4 | arosalenzerheide.swiss | `*.arosalenzerheide.swiss` | nötig (Handrecherche) |  |
| 4 | passauer-land.de | `*.passauer-land.de` | nötig (Handrecherche) |  |
| 4 | gitschberg-jochtal.com | `*.gitschberg-jochtal.com` | nötig (Handrecherche) |  |
| 4 | goms.ch | `*.goms.ch` | nötig (Handrecherche) |  |
| 4 | saas-fee.ch | `*.saas-fee.ch`, `saas-fee.ch` | nötig (Handrecherche) |  |
| 4 | ammergauer-alpen.de | `*.ammergauer-alpen.de` | nötig (Handrecherche) |  |
| 4 | achental.com | `*.achental.com` | nötig (Handrecherche) |  |
| 4 | lungau.at | `*.lungau.at` | nötig (Handrecherche) |  |
| 4 | ultental.it | `*.ultental.it` | nötig (Handrecherche) |  |
| 4 | nationalpark-ferienland-bayerischer-wald.de | `*.nationalpark-ferienland-bayerischer-wald.de` | nötig (Handrecherche) |  |
| 4 | sterzing.com | `*.sterzing.com` | nötig (Handrecherche) |  |
| 4 | valgardena.it | `*.valgardena.it` | nötig (Handrecherche) |  |
| 4 | drei-zinnen.info | `*.drei-zinnen.info` | nötig (Handrecherche) |  |
| 4 | adelboden-lenk-kandersteg.ch | `*.adelboden-lenk-kandersteg.ch`, `adelboden-lenk-kandersteg.ch` | nötig (Handrecherche) |  |
| 4 | ratschings.info | `*.ratschings.info` | nötig (Handrecherche) |  |
| 4 | ramsau.com | `*.ramsau.com` | nötig (Handrecherche) |  |
| 4 | ruhpolding.de | `*.ruhpolding.de` | nötig (Handrecherche) |  |
| 4 | villnoess.com | `*.villnoess.com` | nötig (Handrecherche) |  |
| 4 | tannheimertal.com | `*.tannheimertal.com` | nötig (Handrecherche) |  |
| 4 | siegsdorf.de | `*.siegsdorf.de` | nötig (Handrecherche) |  |
| 4 | eggental.com | `*.eggental.com` | nötig (Handrecherche) |  |
| 4 | chiemsee-chiemgau.info | `*.chiemsee-chiemgau.info` | nötig (Handrecherche) |  |
| 4 | weissensee.com | `*.weissensee.com` | nötig (Handrecherche) |  |
| 4 | tux.at | `*.tux.at` | nötig (Handrecherche) |  |
| 4 | seiseralm.it | `*.seiseralm.it` | nötig (Handrecherche) |  |
| 4 | wipptal.at | `*.wipptal.at` | nötig (Handrecherche) |  |
| 4 | gstaad.ch | `*.gstaad.ch` | nötig (Handrecherche) |  |
| 4 | suedtirol.com | `*.suedtirol.com` | nötig (Handrecherche) |  |
| 5 | panomax.com | `*.panomax.com` | verzichtbar |  |
| 5 | rundumwebcam.de | `*.rundumwebcam.de` | verzichtbar |  |
| 5 | sportplenk.com | `*.sportplenk.com` | verzichtbar |  |
| 5 | wetter.com | `*.wetter.com` | verzichtbar |  |
| 5 | schuler-sports.at | `*.schuler-sports.at` | verzichtbar |  |
| 5 | foto-webcam.org | `*.foto-webcam.org` | verzichtbar |  |
| 5 | skylinewebcams.com | `*.skylinewebcams.com` | verzichtbar |  |
| 5 | sportauer.com | `*.sportauer.com` | verzichtbar |  |
| 5 | intersport-huber.de | `*.intersport-huber.de` | verzichtbar |  |
| 5 | feratel.com | `*.feratel.com` | verzichtbar |  |
| 5 | foto-webcam.eu | `*.foto-webcam.eu` | verzichtbar |  |
| 5 | engadin-skimarathon.ch | `*.engadin-skimarathon.ch`, `engadin-skimarathon.ch` | verzichtbar |  |
| 5 | terra-hd.com | `*.terra-hd.com`, `terra-hd.com` | verzichtbar |  |
| 5 | ettal.de | `*.ettal.de` | verzichtbar |  |
| 5 | skischule-sachrang.de | `*.skischule-sachrang.de` | verzichtbar |  |
| 5 | storyblok.com | `*.storyblok.com` | verzichtbar |  |
| 5 | consisto.net | `*.consisto.net` | verzichtbar |  |
| 2 | github.com | `api.github.com`, `raw.githubusercontent.com`, `objects.githubusercontent.com` | prüfen (wahrscheinlich in der Standardliste) | Repo, Workflow-Artefakte, Schnappschuss-Branches |
| 2 | regionalentwicklung-oberland.de | `*.regionalentwicklung-oberland.de` | nötig, falls Oberland-Recherche (Tölz/Garmisch/Holzkirchen) | nicht im Repo belegt, aus dem Auftrag; Thread Oberland nennt sie |
| 2 | tourismus-kompetenz.de | `datahub.tourismus-kompetenz.de` | nötig, falls Oberland/Bayern-Recherche | nicht im Repo belegt, aus dem Auftrag |
| 5 | ntfy.sh | `ntfy.sh`, `hc-ping.com`, `api.indexnow.org` | verzichtbar | nur Laufzeit auf dem NAS (Push, Healthcheck, IndexNow), nie Tests |

## Zählung
Block A: 55 Einträge, B: 10, C: 68, D: 56.

## Quellenhinweis
Hosts aus Konfiguration und Skripten gelesen; Webseiten wurden nicht abgerufen. Domains im Block C/D stammen aus den von Hand gepflegten Gebietsfeldern (Webcam-, Verleih-, Info-Links) und können sich bei Recherche ändern.
