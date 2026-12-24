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
from loipen.adapters.normalisierung import parse_datum, parse_zahl, slugify
from loipen.models import Status, Technik


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall()).replace("\xa0", " ")).strip()


def _technik(text: str) -> Technik:
    t = text.lower()
    kl, sk = "klassisch" in t, "skating" in t
    return Technik.BEIDES if kl and sk else Technik.KLASSISCH if kl else Technik.SKATING if sk else Technik.UNBEKANNT


_SCHEIDEGG_STATUS = {
    "kein schnee": Status.GESCHLOSSEN, "geschlossen": Status.GESCHLOSSEN, "gesperrt": Status.GESCHLOSSEN,
    "nicht gespurt": Status.GESCHLOSSEN,
    "geöffnet": Status.OFFEN, "offen": Status.OFFEN, "gespurt": Status.OFFEN, "präpariert": Status.OFFEN,
    "teilweise gespurt": Status.EINGESCHRAENKT, "eingeschränkt": Status.EINGESCHRAENKT,
}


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
            d.status = _SCHEIDEGG_STATUS.get(zustand.lower(), Status.UNBEKANNT)
            if zustand and zustand.lower() not in _SCHEIDEGG_STATUS:
                d.unbekannte_begriffe.append(("status", zustand))
            d.quelle_aktualisiert_at = stand
            d.hinweis = f"Parken: {parken}" if parken else None
            d.rohtext = f"{name}; {technik}; {zustand}; {parken}"
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Keine Loipen im Schneebericht von Scheidegg gefunden, Seitenaufbau geaendert?")
        return ergebnis


def _km(text: str) -> float | None:
    """'5.8 km' -> 5.8, 'Keine Meldung' -> None."""
    m = re.search(r"([\d.,]+)\s*km", text)
    return parse_zahl(m.group(1)) if m else None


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
            klassisch, skating = _km(werte.get("Loipen gespurt:", "")), _km(werte.get("Loipen (skating) gespurt:", ""))
            zustand = werte.get("Zustand Loipen:", "")
            zustand_skating = werte.get("Zustand Loipen (skating):", "")
            d = LoipenDaten(source_key=slugify(cfg["name"]), name=cfg["name"], source_url=url, gebiet_slug=cfg["gebiet"])
            d.gespurt_klassisch_km, d.gespurt_skating_km = klassisch, skating
            if klassisch is None and skating is None:
                d.status = Status.UNBEKANNT
            elif (klassisch or 0) > 0 or (skating or 0) > 0:
                d.status = Status.OFFEN
            else:
                d.status = Status.GESCHLOSSEN
            gespurt = [z for z in (zustand, zustand_skating) if z and z.lower() != "keine meldung"]
            d.status_rohtext = f"gespurt {werte.get('Loipen gespurt:', '')}, skating {werte.get('Loipen (skating) gespurt:', '')}"
            if gespurt:
                d.status_rohtext += f"; Zustand {', '.join(dict.fromkeys(gespurt))}"
            d.hinweis = cfg.get("hinweis")
            d.rohtext = "; ".join(f"{k} {v}" for k, v in werte.items())
            ergebnis.loipen.append(d)
        if not ergebnis.loipen:
            ergebnis.warnungen.append("Kein Ort im Loipenbericht des Bregenzerwalds gefunden, Seitenaufbau geaendert?")
        return ergebnis
