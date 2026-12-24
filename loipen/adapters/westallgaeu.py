"""Scheidegg (Lkr. Lindau) und der Bregenzerwald-Loipenbericht fuer Hittisau und Sulzberg (P71, 24.12.2026, nur Test).

Befund der Schnappschuesse vom 24.12.2026:
- scheidegg.de/schneebericht (tests/fixtures/scheidegg/2026-12-24): reines HTML, Tabelle "Loipen / Langlauftechnik / Zustand /
  Parkmoeglichkeiten" mit drei Loipen (Oberstein, Hochberg, Hagspiel), darunter "Aktualisierung am 24.12.2026 um 09:00 Uhr". Der
  fruehere Befund "nur Browser-Widget" (20.11.) gilt fuer diese Seite nicht mehr. robots.txt gibt es nicht (404).
- bregenzerwald.at/berichte/loipenbericht (tests/fixtures/bregenzerwald-loipenbericht/2026-12-24): je Ort ein article.blog-overview__item
  mit h4 (Ortsname) und div.ReportItem (label + span): "Loipen gespurt" und "Loipen (skating) gespurt" in km oder "Keine Meldung",
  "Zustand Loipen" und "Zustand Loipen (skating)". Die Einzelloipen kommen nur ueber ein bergfex-Skript (nicht gelesen, bergfex ist
  ein Sammeldienst), ein Stand steht nicht im HTML. Je Ort gibt es deshalb nur einen Eintrag fuer das Loipennetz.
"""

import re

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher, LoipenDaten
from loipen.adapters.normalisierung import normiere_zustand, parse_datum, parse_zahl, slugify
from loipen.models import Status, Technik


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall()).replace("\xa0", " ")).strip()


def _technik(text: str) -> Technik:
    t = text.lower()
    kl, sk = "klassisch" in t, "skating" in t
    return Technik.BEIDES if kl and sk else Technik.KLASSISCH if kl else Technik.SKATING if sk else Technik.UNBEKANNT


# Zusaetze zu normalisierung.ZUSTAND: so nennt Scheidegg einen Winter ohne Schnee
_SCHEIDEGG_ZUSATZ = {"kein schnee": Status.GESCHLOSSEN, "nicht gespurt": Status.GESCHLOSSEN}


class ScheideggAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        tabelle = next((t for t in sel.xpath("//table") if "Langlauftechnik" in _text(t)), None)
        if tabelle is None:
            ergebnis.warnungen.append("Keine Loipentabelle im Schneebericht von Scheidegg gefunden, Seitenaufbau geaendert?")
            return ergebnis
        stand = parse_datum(_text(tabelle.xpath("ancestor::figure[1]/following-sibling::p[1]")))
        for tr in tabelle.xpath(".//tr"):
            tds = tr.xpath("./td")
            if len(tds) < 3 or tds[0].xpath("./strong"):
                continue
            name, technik, zustand = _text(tds[0]), _text(tds[1]), _text(tds[2])
            parken = _text(tds[3]) if len(tds) > 3 else ""
            d = LoipenDaten(source_key=slugify(name), name=name, source_url=url, gebiet_slug=config["default_gebiet"])
            d.technik = _technik(technik)
            d.status_rohtext = zustand or None
            if zustand.lower() in _SCHEIDEGG_ZUSATZ:
                d.status = _SCHEIDEGG_ZUSATZ[zustand.lower()]
            else:
                d.status, bekannt = normiere_zustand(zustand)
                if zustand and not bekannt:
                    d.unbekannte_begriffe.append(("status", zustand))
            d.quelle_aktualisiert_at = stand
            # kein d.hinweis: ablauf.py setzt dort bei Offen ohne Beleg die Begruendung (OFFEN_OHNE_BELEG); Parken steht im Rohtext
            d.rohtext = f"{name}; {technik}; {zustand}; {parken}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen im Schneebericht von Scheidegg gefunden, Seitenaufbau geaendert?")
        return ergebnis


def _km(text: str) -> float | None:
    """'5.8 km' -> 5.8, 'Keine Meldung' -> None."""
    m = re.search(r"([\d.,]+)\s*km", text)
    return parse_zahl(m.group(1)) if m else None


def _status_km(km: float | None) -> Status | None:
    return None if km is None else Status.OFFEN if km > 0 else Status.GESCHLOSSEN


class BregenzerwaldBerichtAdapter:
    """config['berichtsorte']: {Ortsname im Bericht: {gebiet, name}}; je Ort ein Eintrag fuer das Loipennetz."""

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        berichte = {}
        for art in sel.xpath("//article[contains(@class,'blog-overview__item--report')]"):
            ort = _text(art.xpath(".//h4[contains(@class,'blog-overview__title')]")[:1])
            berichte[ort] = {_text(r.xpath("./label")): _text(r.xpath("./span")) for r in art.xpath(".//div[contains(@class,'ReportItem')]")}
        for ort, cfg in config["berichtsorte"].items():
            werte = berichte.get(ort)
            if werte is None:
                ergebnis.warnungen.append(f"Ort {ort} fehlt im Loipenbericht des Bregenzerwalds, Seitenaufbau geaendert?")
                continue
            fehlt = [e for e in ("Loipen gespurt:", "Loipen (skating) gespurt:") if e not in werte]
            if fehlt:
                ergebnis.warnungen.append(f"Ort {ort}: Feld {', '.join(fehlt)} fehlt im Loipenbericht des Bregenzerwalds, Seitenaufbau geaendert?")
                continue
            roh_k, roh_s = werte["Loipen gespurt:"], werte["Loipen (skating) gespurt:"]
            klassisch, skating = _km(roh_k), _km(roh_s)
            for roh in (roh_k, roh_s):
                if roh.lower() != "keine meldung" and _km(roh) is None:
                    ergebnis.warnungen.append(f"Ort {ort}: Wert '{roh}' im Loipenbericht des Bregenzerwalds nicht lesbar")
            zustaende = [werte.get(k, "") for k in ("Zustand Loipen:", "Zustand Loipen (skating):")]
            d = LoipenDaten(source_key=slugify(cfg["name"]), name=cfg["name"], source_url=url, gebiet_slug=cfg["gebiet"])
            d.gespurt_klassisch_km, d.gespurt_skating_km = klassisch, skating
            d.status_klassisch, d.status_skating = _status_km(klassisch), _status_km(skating)
            km = [k for k in (klassisch, skating) if k is not None]
            d.gespurt_gesamt_km = max(km) if km else None
            if (klassisch or 0) > 0 and (skating or 0) > 0:
                d.technik = Technik.BEIDES
            elif (klassisch or 0) > 0:
                d.technik = Technik.KLASSISCH
            elif (skating or 0) > 0:
                d.technik = Technik.SKATING
            if (klassisch or 0) > 0 or (skating or 0) > 0:
                d.status = Status.OFFEN
            elif klassisch is not None and skating is not None:
                d.status = Status.GESCHLOSSEN
            else:
                d.status = Status.UNBEKANNT  # "Keine Meldung" bei einer Technik: nicht als geschlossen raten
            gespurt = [z for z in zustaende if z and z.lower() != "keine meldung"]
            d.status_rohtext = f"gespurt {roh_k}, skating {roh_s}"
            if gespurt:
                d.status_rohtext += f"; Zustand {', '.join(dict.fromkeys(gespurt))}"
            # kein d.hinweis: ablauf.py setzt dort bei Offen ohne Beleg die Begruendung (OFFEN_OHNE_BELEG)
            d.rohtext = "; ".join(f"{k} {v}" for k, v in werte.items())
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Kein Ort im Loipenbericht des Bregenzerwalds gefunden, Seitenaufbau geaendert?")
        return ergebnis


class OberreuteAdapter:
    """oberreute.de/langlauf: Abschnitt "Aktueller Loipenbericht Oberreute" (P72, 24.12.2026).

    HTML mit "Stand: 23.02.2026 10:30 Uhr" und je Loipe einem li mit fettem Namen, Laenge, Stil und Status
    ("nicht gespurt"). Die Gemeinde pflegt den Bericht von Hand; der Schnappschuss vom 24.12.2026 zeigt noch den
    Stand vom 23.02.2026 (letzter Winter).
    """

    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = AdapterErgebnis()
        url = base_url.rstrip("/") + config["pfad"]
        sel = Selector(fetcher.get(url))
        rahmen = next((f for f in sel.xpath("//div[contains(@class,'frame-accordion')]")
                       if "Aktueller Loipenbericht" in _text(f.xpath(".//h2[contains(@class,'frame-title')]"))), None)
        if rahmen is None:
            ergebnis.warnungen.append("Kein Abschnitt 'Aktueller Loipenbericht' auf oberreute.de gefunden, Seitenaufbau geaendert?")
            return ergebnis
        stand = parse_datum(_text(rahmen.xpath(".//p[contains(.,'Stand')]")[:1]))
        if stand is None:
            ergebnis.warnungen.append("Kein Stand im Loipenbericht von Oberreute gefunden")
        for li in rahmen.xpath(".//ul/li"):
            # ganzer Text des li, an den Feldnamen geteilt: unabhaengig davon, wie die Gemeinde das Markup setzt
            text = re.sub(r"\s+", " ", " ".join(li.xpath(".//text()").getall()).replace("\xa0", " "))
            teile = re.split(r"\b(Name|L\u00e4nge|Stil|Status)\s*:", text)
            felder = {teile[i]: teile[i + 1].strip() for i in range(1, len(teile) - 1, 2)}
            name = felder.get("Name", "")
            if not name:
                continue
            d = LoipenDaten(source_key=slugify(name), name=name, source_url=url, gebiet_slug=config["default_gebiet"])
            laenge = re.search(r"([\d.,]+)\s*km", felder.get("L\u00e4nge", ""))
            d.laenge_km = parse_zahl(laenge.group(1)) if laenge else None
            d.technik = _technik(felder.get("Stil", ""))
            roh = felder.get("Status", "")
            if not roh:
                ergebnis.warnungen.append(f"Kein Status bei der Loipe {name} im Loipenbericht von Oberreute, Seitenaufbau geaendert?")
            d.status_rohtext = roh or None
            if roh.lower() == "nicht gespurt":
                d.status = Status.GESCHLOSSEN
            else:
                d.status, bekannt = normiere_zustand(roh)
                if roh and not bekannt:
                    d.unbekannte_begriffe.append(("status", roh))
            d.quelle_aktualisiert_at = stand
            d.rohtext = "; ".join(f"{k} {v}" for k, v in felder.items())
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen im Loipenbericht von Oberreute gefunden, Seitenaufbau geaendert?")
        return ergebnis
