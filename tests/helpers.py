"""Hilfen fuer Tests mit gespeicherten Seiten. Kein Test ruft echte Quellen ab."""

from pathlib import Path

from loipen.fetcher import HttpFehler

FIXTURES = Path(__file__).resolve().parent / "fixtures"


# Quellen mit Schnappschuss-Ordner nach Datum (B19, CLAUDE.md Regel 10)
STAND_QUELLEN = {"kufsteinerland": "2026-12-17", "regionalentwicklung-oberland": "2026-12-09", "tirol": "2026-11-12", "kitzbueheler-alpen": "2026-11-12", "langlaufdorf": "2026-11-12",
                 "berchtesgaden": "2026-11-12", "myswitzerland": "2026-11-13", "myswitzerland-zweitweg": "2026-12-19",
                 "toelzerland": "2026-12-19",
                 # P34 (E-24)
                 "alpbachtal": "2026-11-19", "wildschoenau": "2026-11-19", "wilderkaiser": "2026-11-19",
                 "hall-wattens": "2026-11-19", "silberregion-karwendel": "2026-11-19",  # P32
                 # P38 (Allgaeu)
                 "oberstdorf": "2026-11-20", "wertach": "2026-11-20", "pfronten": "2026-11-20",
                 "kleinwalsertal": "2026-11-20", "fuessen": "2026-11-20", "isny": "2026-11-20",
                 "hoernerdoerfer": "2026-11-20",
                 # Allgaeu-Nachtrag 30.11.2026
                 "kempten": "2026-11-30", "leutkirch": "2026-11-30",
                 # P80-P84 (24.12.2026): Salzburger Land, Oberoesterreich (gekuerzte Seiten), Klostertal und Brandnertal
                 "wildkogel": "2026-12-24", "lammertal": "2026-12-24", "raurisertal": "2026-12-24", "oberoesterreich": "2026-12-24",
                 "alpenregion-klostertal": "2026-12-24", "alpenregion-brandnertal": "2026-12-24",
                 # P71 (24.12.2026)
                 "scheidegg": "2026-12-24", "bregenzerwald-loipenbericht": "2026-12-24",
                 "oberreute": "2026-12-24",
                 # P86-P90 (24.12.2026): Gemeinde- und Vereinsseiten (gekuerzt: ohne Skripte, Bilder und Kontaktdaten)
                 **dict.fromkeys(("oberharz", "loipenpark-rhoen", "hoher-meissner", "johanngeorgenstadt", "muldenhammer", "seiffen", "schoeneck",
                                  "marienberg", "koenigsfeld", "lossburg", "heuberg", "argenbuehl", "traunstein", "saalachtal", "lungau",
                                  "zell-am-see-kaprun", "gais"), "2026-12-24"),
                 # Martell (27.12.2026): Biathlonzentrum, Loipenseite (gekuerzt)
                 "biathlon-martell": "2026-12-27",
                 # P92-P94 (25.12.2026): Zustand je Loipennetz (Ausschnitte der Seiten vom 24.12.)
                 **dict.fromkeys(("trentino-bollettino", "malosco", "ahrntal", "bedretto", "campra", "vallee-de-joux", "gonten", "le-cret",
                                  "finsterwald", "evolene", "grimmialp", "taesch", "lech", "gnadenalm"), "2026-12-24"),
                 # P95-P97 (25.12.2026): Loipenberichte im Allgaeu (Ausschnitte der Seiten)
                 **dict.fromkeys(("kaufbeuren", "stoettwang", "oberguenzburg", "eggenthal", "nesselwang", "wildpoldsried", "dietmannsried",
                                  "oy-mittelberg", "immenstadt-stadt", "westallgaeu", "wintersportbericht-oberallgaeu"), "2026-12-25"),
                 # P100-P102 (25.12.2026): weisse Flecken in Bayern und Baden-Wuerttemberg (Ausschnitte ohne Kontaktdaten)
                 **dict.fromkeys(("silberhuette", "letzau", "steinwald", "kaltenbronn", "nusplingen", "tieringen", "bitz", "gerstetten",
                                  "landkreis-esslingen", "grainau", "farchant"), "2026-12-25"),
                 # P107, P108, P110 (31.12.2026): Vereine und Gemeinden ausserhalb des Allgaeus (Ausschnitte ohne Kontaktdaten)
                 **dict.fromkeys(("gibswil", "heiden", "urnerboden", "vaettis", "menzingen", "alpthal", "sigriswil-ski", "rossberg", "safiental",
                                  "saentisloipe", "speicher", "schauenberg", "rickenbach-lu", "roemerswil", "wiliberg", "wasen",
                                  "vorderpraettigau", "schwedentritt", "gutenbrunn", "falkert", "zoebern", "baierbrunn",
                                  "hohenfurch-skiclub", "peiting-markt", "osterzgebirge", "gruenbach-vogtland"), "2026-12-31"),
                 # P109 (31.12.2026): Vereins- und Liftseiten im Allgaeu (Ausschnitte ohne Kontaktdaten)
                 **dict.fromkeys(("unteregg", "thalhofen", "bidingen", "berger-hoehe", "vogt"), "2026-12-31")}


class FixtureFetcher:
    """Liefert Seiten aus tests/fixtures/<quelle>/ statt aus dem Netz.

    /langlaufen[/n]  -> langlaufen_<n>.html
    /<slug>          -> schneebericht/<slug>.html
    seiten: {Pfad: Datei} ordnet einzelne Pfade Dateien zu (z. B. schneebericht-sachrang).
    ersetze: {Pfad: Text} ueberschreibt einzelne Seiten (fuer abgeleitete Seiten).
    """

    def __init__(
        self,
        quelle: str,
        base_url: str,
        ersetze: dict[str, str] | None = None,
        seiten: dict[str, str] | None = None,
        stand: str | None = None,
    ):
        self.stand = stand or STAND_QUELLEN.get(quelle)
        self.seiten = seiten or {}
        self.verzeichnis = FIXTURES / quelle
        self.base_url = base_url.rstrip("/")
        self.ersetze = ersetze or {}
        self.abgerufen: list[str] = []

    def get(self, url: str) -> str:
        inhalt = self._lies(url)
        return inhalt if isinstance(inhalt, str) else inhalt.decode("utf-8")

    def post_json(self, url: str, body: dict) -> str:
        """Wie HoeflicherFetcher.post_json: die Antwort der Schnittstelle liegt als graphql-<name>.json im Schnappschuss.

        Es gibt nur die eine Abfrage des REO-Adapters (Kategorie Langlaufen, erste Seite); jede weitere Seite ist leer.
        """
        self.abgerufen.append(url + " POST " + body["query"])
        if "after:0," not in body["query"]:
            return '{"data":{"getActivityListing":{"totalCount":0,"edges":[]}}}'
        return (self.verzeichnis / self.stand / "graphql-langlaufen.json").read_text(encoding="utf-8")

    def get_bytes(self, url: str) -> bytes:
        """Wie HoeflicherFetcher.get_bytes, z. B. fuer PDF-Berichte (P28)."""
        inhalt = self._lies(url)
        return inhalt.encode("utf-8") if isinstance(inhalt, str) else inhalt

    def _lies(self, url: str) -> str | bytes:
        self.abgerufen.append(url)
        # http und https gleich behandeln (loipenportal.de und biosphaere-alb.com laufen ueber http, die Attrappe ruft https)
        pfad = url.split("://", 1)[-1][len(self.base_url.split("://", 1)[-1]):].strip("/")
        if "psmanaged.com/" in url:  # GPX-Dateien des Zwei-Seen-Lands liegen im Speicher des Seitenbetreibers
            pfad = url.split("psmanaged.com/", 1)[1]
        if url.startswith("https://mein.toubiz.de/"):  # GPX-Dateien von muensingen.com liegen beim toubiz-Dienst
            pfad = url.split("mein.toubiz.de/", 1)[1]
        if pfad in self.ersetze:
            return self.ersetze[pfad]
        if pfad in self.seiten:
            datei = self.verzeichnis / self.seiten[pfad]
        elif self.stand:
            # Schnappschuss mit Datum (tests/fixtures/<quelle>/<datum>/): letzter Pfadteil als Datei
            name = pfad.rsplit("/", 1)[-1] or "index"
            datei = self.verzeichnis / self.stand / (name if "." in name else f"{name}.html")
        elif pfad.startswith("langlaufen"):
            n = pfad.split("/")[1] if "/" in pfad else "0"
            datei = self.verzeichnis / f"langlaufen_{n}.html"
        else:
            datei = self.verzeichnis / "schneebericht" / f"{pfad}.html"
        if not datei.exists():
            raise HttpFehler(url, 404)
        return datei.read_bytes()

    def seite(self, relativ: str) -> str:
        return (self.verzeichnis / relativ).read_text(encoding="utf-8")


MCO_LISTE = "Micado.Tourism.Web/Micado.Tourism.Web.IO.Api.TourApi/List.api?pagesize=100&page=1&lang=de&categories="
TIROL_LISTE = "aktivitaeten/sport/langlaufen/loipen"
STEIERMARK_LISTE = "de/Urlaub-planen/Tourenportal?tourCategory=46459526"
PAZNAUN_ANLAGEN = "de/winter/silvretta-arena/geoeffnete-anlagen?type=cross-country"
# Oetztal: 6 der 22 Loipen-Detailseiten liegen als Schnappschuss vor (Pfad laut Sitemap, Outdooractive-ID)
KAUNERTAL_TOUREN = [f"Loipe-{n}-Kaunertal_t-{i}" for n, i in (
    ("Loch-Runde", 18031), ("Kaser-Runde", 18032), ("Feld-Runde", 18033), ("Anger-Runde", 18034), ("Hoelle-Runde", 18054),
    ("Kaunertal-Runde", 18055), ("Grasse-Runde", 18056), ("Moos-Runde", 18057), ("Winkel-Runde", 18058))]
OETZTAL_TOUREN = [("lehen-loipe-umhausen-niederthai.r-23683688", "23683688"),
                  ("4-1-nachtloipe-variante-laengenfeld.r-801776311", "801776311"),
                  ("langlaufloipe-zwieselstein-soelden.r-7230466", "7230466"),
                  ("uebungsloipe-obergurgl-nr-3.r-6925433", "6925433"),
                  ("uebungsloipe-bergsteigerdorf-vent.r-7100318", "7100318"),
                  ("loipe-ochsengarten.r-7120810", "7120810")]
EGGENTHAL_TABELLE = ("spreadsheets/d/e/2PACX-1vQsLtuO3BDLOzoG7TK1gRg7cPIiNFfHGlSw3rLzmL84kBVWxKWTMKIqQEsSuxEdQow-u8tema-98XkB/pubhtml/"
                     "sheet?headers=false&gid=1474673446")
SAALACHTAL_LISTE = "de/aktivitaeten/abseits-der-piste/langlaufen?page="
LUNGAU_LISTE = "de/winter/abseits-der-piste/langlaufen/loipenuebersicht"
ZELL_TOUREN = ["1-schlossloipe~11073", "2-brunnwiesenloipe~11074", "3-nachtloipe~11070", "4-golfplatzloipe~10377", "5-schuettdorf-loipe~10380",
               "6-tauern-spa-loipe~11086", "hoehenloipe-plettsaukopf~10371", "loipe-bruck~10379", "loipen-piesendorf-und-niedernsill~10375"]
SEITEN_QUELLEN = {
    "berger-hoehe": {"": "2026-12-31/index.html"},  # P109
    "toelzerland": {n: f"2026-12-25/{n}.html" for n in ("a-loipe-ellbach", "a-loipe-gaissach", "a-loipen-geretsried", "a-loipe-bad-heilbrunn")}
                    | {n: f"2027-01-01/{n}.html" for n in ("a-klassische-loipe-lenggries-schlegldorf-10km", "a-skating-loipe-lenggries-schlegldorf-8km", "a-klassische-loipe-lenggries-schlegldorf-arzbach-15km", "a-skating-loipe-lenggries-rundkurs-5km", "a-klassik-skating-loipe-rundkursnachtloipe-gilgenhoefe-2km", "a-skating-loipe-lenggries-schwarzenbachtal", "a-klassische-und-skating-loipe-vorderriss-wallgau-9-km", "a-klassische-loipe-hinterriss-eng-13-km")},  # P102, Lenggries 01.01.2027
    "eggenthal": {EGGENTHAL_TABELLE: "2026-12-25/sheet.html"},  # P95
    "wildpoldsried": {"index.php?plink=loipenstatus-und-plan": "2026-12-25/loipenstatus.html"},  # P96
    "innsbruck": {"innsbruck_new/lebensraum_innsbruck.aspx?lang=de": "2026-11-19/lebensraum_innsbruck.html"},  # P32
    "steiermark": {STEIERMARK_LISTE: "2026-11-14/tourenportal-langlauf-p1.html",
                   **{f"{STEIERMARK_LISTE}&page={n}": f"2026-11-14/tourenportal-langlauf-p{n}.html" for n in range(2, 8)}},
    "sachrang": {"schneebericht-sachrang": "schneebericht.html"},
    "chiemgau": {"inc/ajax.php?ajaxtype=getLoipenmanager": "loipenmanager.json"},
    "tannheimer": {"inc/ajax.php?ajaxtype=getLoipenmanager": "2026-11-13/loipenmanager.json"},
    **{k: {"inc/ajax.php?ajaxtype=getLoipenmanager": "2026-11-27/loipenmanager.json"}
       for k in ("bayerischer-wald", "fichtelgebirge")},  # P44
    "fraenkische-schweiz": {"inc/ajax.php?ajaxtype=getLoipenmanager": "2026-12-02/loipenmanager.json"},  # P46
    "passauer-land": {"inc/ajax.php?ajaxtype=getLoipenmanager": "2026-12-09/loipenmanager.json"},  # 09.12.
    "frankenwald-tourismus": {"inc/ajax.php?ajaxtype=getLoipenmanager": "2026-12-10/loipenmanager.json"},  # 10.12.
    "reitimwinkl": {"schneebericht": "2026-12-31/schneebericht.html"},  # P106
    "seefeld": {"de/loipenbericht.html": "2026-11-13/loipenbericht.html"},
    "achensee": {"de/live/schneebericht": "2026-11-13/schneebericht.html"},
    "st-anton": {"de/service/aktueller-loipenzustand": "2026-11-13/aktueller-loipenzustand.html"},
    "nassfeld-nlw": {"sportbericht/print/wintersportbericht-nps.pdf": "2026-11-13/wintersportbericht-nps.pdf"},
    "zugspitzarena": {"zugspitzarena/snowreport_zugspitzarena.aspx?lang=de": "2026-11-19/snowreport.html"},
    "berchtesgaden-schneebericht": {"Berchtesgaden/Berchtesgaden.aspx?lang=de": "2026-12-17/Berchtesgaden.html"},  # P58
    "osttirol": {"aktiv-outdoor/langlaufen-und-biathlon/alle-loipen": "2026-12-11/alle-loipen.html"},  # Umbau 10.12.
    "kaiserwinkl": {"de/langlaufen-tirol/geoeffnete-loipen.html": "2026-11-13/geoeffnete-loipen.html"},
    # Listen vom 13.11. (mit Laenge, Stil je Eintrag; 12 offene Loipen), Detailseiten vom 12.11.
    "tirol": {TIROL_LISTE: "2026-11-13/loipen.html",
              f"{TIROL_LISTE}?addressbaseOpened%5B209%5D%5B%5D=OPEN": "2026-11-13/loipen_offen.html",
              f"{TIROL_LISTE}?addressbaseOpened%5B209%5D%5B0%5D=OPEN&listpos=2": "2026-11-13/loipen_offen_listpos2.html",
              f"{TIROL_LISTE}?addressbaseOpened%5B209%5D%5B%5D=PARTIALLY_OPEN": "2026-11-13/loipen_teilweise_abgeleitet.html",
              f"{TIROL_LISTE}?addressbaseOpened%5B209%5D%5B%5D=CLOSED": "2026-11-13/loipen_geschlossen_abgeleitet.html"},
    "kitzbueheler-alpen": {"de/bri/aktuelles/loipen-status.html": "2026-11-12/bri.html"},
    "langlaufdorf": {"": "2026-11-12/index.html"},
    **{k: {"inc/ajax.php?ajaxtype=getLoipenmanager": "2026-11-13/loipenmanager.json"}
       for k in ("engadin", "davos-klosters", "goms", "gastein", "ramsau", "seefeld-tourinfra")},
    "dolomiti-nordicski": {"de/regionen/alta-badia/geoeffnete-loipen/2.html": "2026-11-13/loipen-de.html"},
    "opendatahub": {"v1/ODHActivityPoi?odhtagfilter=loipen&pagesize=400&language=de&removenullvalues=true":
                    "2026-11-13/loipen.json"},
    # P31 (19.11.2026): Tiroler Ortsseiten Oetztal bis Paznaun
    "oetztal": {"sitemap.xml": "2026-11-19/sitemap.xml", "sitemap.tours_6.xml?t=1795094140": "2026-11-19/sitemap-tours.xml",
                **{f"de/aktivitaeten/alle-routen-touren/{n}": f"2026-11-19/touren/{i}.html" for n, i in OETZTAL_TOUREN}},
    "pitztal": {"de/tourenportal-langlaufen.html": "2026-11-19/tourenportal-langlaufen.html",
                "de/tourenportal-langlaufen.html?page=2": "2026-11-19/tourenportal-langlaufen-page2.html"},
    "tiroler-oberland": {"de/Aktuelles/Geoeffnete-Einrichtungen": "2026-11-19/geoeffnete-einrichtungen.html"},
    "nauders": {"de/Aktuelles/Einrichtungen-Nauders": "2026-11-19/einrichtungen.html"},
    # 11.12.2026: Kaunertal, Liste und 9 Detailseiten (gekuerzt: ohne Skripte und Bilder)
    # 13.12.2026: Waldsportpark Ebersberg (Moder-Plan), gekuerzte Seite
    "waldsportpark-ebersberg": {"index.php/sportangebot/skilanglauf": "2026-12-13/skilanglauf.html"},
    # 13.12.2026: Pfaffenwinkel (Moder-Plan Oberland), Uebersicht und 12 Gemeindeseiten (gekuerzt)
    "pfaffenwinkel": {"winter/langlaufen": "2026-12-13/langlaufen.html", "winter/langlaufen/loipen-ingenried": "2026-12-13/loipen-ingenried.html", "winter/langlaufen/loipen-penzberg": "2026-12-13/loipen-penzberg.html", "winter/langlaufen/loipen-bernbeuren": "2026-12-13/loipen-bernbeuren.html", "winter/langlaufen/loipen-hohenfurch": "2026-12-13/loipen-hohenfurch.html", "winter/langlaufen/loipen-hohenpeissenberg": "2026-12-13/loipen-hohenpeissenberg.html", "winter/langlaufen/loipen-steingaden": "2026-12-13/loipen-steingaden.html", "winter/langlaufen/loipen-altenstadt": "2026-12-13/loipen-altenstadt.html", "winter/langlaufen/loipen-wildsteig": "2026-12-13/loipen-wildsteig.html", "winter/langlaufen/loipen-boebing": "2026-12-13/loipen-boebing.html", "winter/langlaufen/loipen-peiting": "2026-12-13/loipen-peiting.html", "winter/langlaufen/loipen-rottenbuch": "2026-12-13/loipen-rottenbuch.html", "winter/langlaufen/loipen-bad-bayersoien": "2026-12-13/loipen-bad-bayersoien.html"},
    "kaunertal": {"de/Ihr-Kaunertal/im-Winter/Langlaufen": "2026-12-11/loipen.html",
                  **{f"de/Ihr-Kaunertal/im-Winter/Langlaufen/{n}": f"2026-12-11/details/{n.rsplit('_t-', 1)[1]}.html"
                     for n in KAUNERTAL_TOUREN}},
    "serfaus-fiss-ladis": {"de/winterurlaub/skigebiet-und-winteraktivitaeten/langlaufen": "2026-11-19/langlaufen.html",
                           "de/winterurlaub/skigebietsstatus-und-pistenplan": "2026-11-19/status.html"},
    # P45 (30.11.2026): Oberland
    "ammergauer-alpen": {"inc/ajax.php?ajaxtype=getLoipenmanager": "2026-11-30/loipenmanager.json"},
    "alpenwelt-karwendel": {"loipen-pistenbericht-bayern": "2026-11-30/loipen-pistenbericht-bayern.html"},
    # 11.12.2026: Lenggries/Jachenau
    "lenggries": {"aktiv/winter/schneebericht": "2026-12-11/schneebericht.html"},
    "zwei-seen-land": {"a-loipe-kochel-a-see": "2026-11-30/a-loipe-kochel-a-see.html",
                       "a-loipe-walchensee": "2026-11-30/a-loipe-walchensee.html",
                          "media/gpx_addressbase_194.gpx": "2026-11-30/gpx_addressbase_194.gpx",
                          "media/gpx_addressbase_195.gpx": "2026-11-30/gpx_addressbase_195.gpx"},
    # P49 (2.12.2026): Nordschwarzwald; Kopien der Schnappschuesse aus recherche-2026-12-02/bw
    "freudenstadt-loipen": {"": "2026-12-02/index.html"},
    "loipenportal-nordschwarzwald": {"nordschwarzwald": "2026-12-02/nordschwarzwald.html",
                                    "data/nsw/loipen_data.js": "2026-12-15/nsw-loipen_data.js"},
    "hochschwarzwald": {"planen-buchen/touren-finden/langlauf-loipen": "2026-12-02/langlauf-loipen.html",  # P51
                        **{f"planen-buchen/touren-finden/langlauf-loipen?page={n}": f"2026-12-02/langlauf-loipen-p{n}.html"
                           for n in range(2, 13)}},
    "alb-sphaere": {"wordpress/?p=914": "2026-12-02/loipenbericht.html"},  # P50
    # P53 (10.12.2026): Muensingen, Liste (2 Seiten) und 22 Detailseiten (gekuerzt)
    "muensingen": {"aktivitaeten/winter/langlaufloipen-1": "2026-12-10/langlaufloipen.html",
                   "aktivitaeten/winter/langlaufloipen-1?page=2": "2026-12-10/langlaufloipen-p2.html",
                   **{f"tour/{f.stem}": f"2026-12-10/touren/{f.name}"
                      for f in sorted((Path(__file__).parent / "fixtures" / "muensingen" / "2026-12-10" / "touren").glob("*.html"))},
                    # 15.12.2026: GPX-Dateien der Detailseiten (Dateiname = Kennung__Pruefsumme)
                    **{f"api/v1/file/{f.stem.replace('__', '/')}/view": f"2026-12-15/gpx/{f.name}"
                       for f in sorted((Path(__file__).parent / "fixtures" / "muensingen" / "2026-12-15" / "gpx").glob("*.gpx"))}},
    # P57 (17.12.2026): Chiemgau Tourismus, 8 Listenseiten und 79 Detailseiten (gekuerzt)
    "chiemgau-web": {"alle-loipen": "2026-12-17/alle-loipen.html",
                     **{f"alle-loipen?page={n}": f"2026-12-17/alle-loipen-p{n}.html" for n in range(2, 9)},
                     **{f.stem: f"2026-12-17/touren/{f.name}"
                        for f in sorted((Path(__file__).parent / "fixtures" / "chiemgau-web" / "2026-12-17" / "touren").glob("*.html"))}},
    # P48 (02.12.2026): Loipenportal
    "loipenportal": {"tegernsee-schliersee": "2026-12-02/tegernsee-schliersee.html", "allgaeu": "2026-12-02/allgaeu.html",
                    "schwarzwald": "2026-12-12/schwarzwald.html",  # 12.12.2026 Suedschwarzwald
                    # 15.12.2026: Streckenskripte der Regionsseiten (Linienzuege, codiert)
                    "data/sch/loipen_data.js": "2026-12-15/sch-loipen_data.js", "data/alg/loipen_data.js": "2026-12-15/alg-loipen_data.js",
                    "data/ats/loipen_data.js": "2026-12-15/ats-loipen_data.js"},
    # P60 (17.12.2026): Loipenportal Thueringer Wald und Sauerland
    "loipenportal-mittelgebirge": {"thueringerwald": "2026-12-17/thueringerwald.html", "sauerland": "2026-12-17/sauerland.html",
                                   "data/thw/loipen_data.js": "2026-12-17/thw-loipen_data.js",
                                   "data/sau/loipen_data.js": "2026-12-17/sau-loipen_data.js"},
    "oberwiesenthal": {"langlauf": "2026-12-17/langlauf.html"},  # P61
    "wintersport-arena-sauerland": {"nordisch/loipengebiete-und-schneehoehen": "2026-12-23/loipengebiete.html"},  # P64
    "hohtann-belchen": {"": "2026-12-23/startseite.html"},  # P65
    "notschrei": {"": "2026-12-25/startseite.html"},  # P104
    **{k: {f"{MCO_LISTE}{n}": "2026-12-24/touren.json"} for k, n in (
        ("salzburger-sportwelt", 19), ("hochkoenig", 7), ("grossarltal", 10), ("mittersill", 14))},  # P80
    # P29 (24.12.2026): neun Orte, die in der ersten Runde fehlten
    "myswitzerland": {f"schneebericht/{f.stem}": f"2026-12-24/{f.name}"
                      for f in sorted((FIXTURES / "myswitzerland" / "2026-12-24").glob("*.html"))},
    "montafon": {"de/weitere-erlebnisse/langlaufen": "2026-12-17/langlaufen.html",
                 **{f"de/weitere-erlebnisse/langlaufen?page={n}": f"2026-12-17/langlaufen_page{n}.html" for n in range(2, 6)}},  # P62
    "damuels-mellau": {"reports/damuels/snowreport_damuels.aspx?lang=de": "2026-12-17/snowreport.html"},  # P63
    # P86-P90 (24.12.2026)
    "loipenpark-rhoen": {"": "2026-12-24/startseite.html"},
    "heuberg": {"": "2026-12-24/startseite.html"},
    "gais": {"": "2026-12-24/startseite.html"},
    "biathlon-martell": {"de/winter/loipen": "2026-12-27/loipen.html"},
    # P92-P94 (25.12.2026)
    **{k: {"": "2026-12-24/startseite.html"} for k in ("bedretto", "campra", "gonten")},
    "malosco": {"aree-sciistiche/sci-nordico/centro-fondo-regole-di-malosco_md_2171": "2026-12-24/malosco.html"},
    "vallee-de-joux": {"en/snow-report-and-trail-conditions": "2026-12-24/snow-report.html"},
    "finsterwald": {"cms5": "2026-12-24/startseite.html"},
    "grimmialp": {"~apgmontagne/?type=ajax&tab=web-wi-js&lang=de&id=214&saison=1": "2026-12-24/bericht.html"},
    "taesch": {"p/langlaufloipe-taesch-01tVj000005EvuqIAC": "2026-12-24/langlaufloipe.html"},
    "lech": {"crosscountry_report.aspx?lang=de": "2026-12-24/crosscountry_report.html"},
    "saalachtal": {f"{SAALACHTAL_LISTE}{n}": f"2026-12-24/langlaufen_page{n}.html" for n in range(1, 6)},
    "lungau": {LUNGAU_LISTE: "2026-12-24/loipenuebersicht.html", f"{LUNGAU_LISTE}?page_gs156=2": "2026-12-24/loipenuebersicht_page2.html"},
    "zell-am-see-kaprun": {f"de/tour/{n}": f"2026-12-24/{n.split('~')[0]}.html" for n in ZELL_TOUREN},
    "paznaun": {PAZNAUN_ANLAGEN: "2026-11-19/ischgl-anlagen.html",
                f"{PAZNAUN_ANLAGEN}&sorting=status-desc&ajax=1": "2026-11-19/ischgl-anlagen.json"},
}


# Issue #93: Das Laden aller Beispielseiten dauert etwa 22 Sekunden und lief bisher in jedem Test neu. Der
# geladene Stand wird deshalb nach dem ersten echten Laden als Abzug im Speicher gehalten und in allen
# weiteren Tests (leere Datenbank, gleiche Argumente) in Millisekunden zurueckgespielt.
_ABZUG: dict = {}


def _tabellen():
    from loipen.models import Base

    return Base.metadata.sorted_tables


def _rohverbindung(session):
    return session.connection().connection.driver_connection


def _datenbank_leer(session) -> bool:
    from sqlalchemy import text

    return all(session.execute(text(f'SELECT NOT EXISTS (SELECT 1 FROM "{t.name}")')).scalar() for t in _tabellen())


def _abzug_ziehen(session) -> list[tuple[str, bytes]]:
    from sqlalchemy import text

    session.flush()
    roh = _rohverbindung(session)
    abzug = []
    for t in _tabellen():
        if session.execute(text(f'SELECT NOT EXISTS (SELECT 1 FROM "{t.name}")')).scalar():
            continue
        spalten = ", ".join(f'"{c.name}"' for c in t.columns)
        with roh.cursor() as cur, cur.copy(f'COPY "{t.name}" ({spalten}) TO STDOUT') as kopie:
            abzug.append((t.name, b"".join(bytes(teil) for teil in kopie)))
    return abzug


def _abzug_einspielen(session, abzug) -> None:
    from sqlalchemy import text

    roh = _rohverbindung(session)
    tabellen = {t.name: t for t in _tabellen()}
    for name, daten in abzug:
        t = tabellen[name]
        spalten = ", ".join(f'"{c.name}"' for c in t.columns)
        with roh.cursor() as cur, cur.copy(f'COPY "{name}" ({spalten}) FROM STDIN') as kopie:
            kopie.write(daten)
        for c in t.columns:  # Zaehler hinter die eingespielten Kennungen setzen
            if c.autoincrement is True or (c.primary_key and c.type.python_type is int):
                seq = session.execute(text("SELECT pg_get_serial_sequence(:t, :c)"), {"t": name, "c": c.name}).scalar()
                if seq:
                    session.execute(text(f'SELECT setval(:s, GREATEST((SELECT COALESCE(MAX("{c.name}"), 1) FROM "{name}"), '
                                         "(SELECT last_value FROM " + seq + ")))"), {"s": seq})


def lade_alle_fixtures(session, jetzt, mit_wetter: bool = True) -> None:
    """Alle Quellen aus den Beispielseiten abrufen, dazu (erfundenes) Wetter im DWD- und Bright-Sky-Format.

    Mit leerer Datenbank und schon einmal geladenen gleichen Argumenten wird der gemerkte Stand eingespielt."""
    schluessel = (jetzt, mit_wetter)
    if schluessel in _ABZUG and _datenbank_leer(session):
        _abzug_einspielen(session, _ABZUG[schluessel])
        session.expire_all()
        return
    leer = _datenbank_leer(session)
    _lade_alle_fixtures(session, jetzt, mit_wetter)
    if leer:
        _ABZUG[schluessel] = _abzug_ziehen(session)


def _lade_alle_fixtures(session, jetzt, mit_wetter: bool = True) -> None:
    from sqlalchemy import select

    from loipen.ablauf import rufe_quelle_ab
    from loipen.konfig import lade_und_abgleichen
    from loipen.models import Quelle

    lade_und_abgleichen(session)
    for q in session.scalars(select(Quelle).order_by(Quelle.key)).all():
        rufe_quelle_ab(session, q, FixtureFetcher(q.key, q.base_url, seiten=SEITEN_QUELLEN.get(q.key)), jetzt)
    if mit_wetter:
        from datetime import timedelta

        from loipen.wetter import aktualisiere_wetter
        from tests.test_wetter import WetterFetcher
        from tests.wetterformat import brightsky, dwd_zip

        heute = jetzt.date()
        zeilen = [(heute - timedelta(days=3 - i), 1.0, 20 + i, 2.0 * i) for i in range(4)]
        tage = {heute + timedelta(days=i): [(-6.0 + h * .4, 0.1 if h in (2, 3) else 0.0, "snow" if h in (2, 3) else "dry")
                                            for h in range(24)] for i in range(8)}
        aktualisiere_wetter(session, WetterFetcher(dwd_zip(zeilen), brightsky(tage)), jetzt)
