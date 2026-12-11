"""Schneebericht Oberaudorf und Loipenseite Kiefersfelden (Bayerisches Inntal, nur Test).

Befund (Schnappschuesse vom 11.12.2026, von Stefan im Browser gespeichert, weil beide Seiten automatische Abrufe
mit HTTP 420 abweisen: tests/fixtures/oberaudorf|kiefersfelden-tourismus/2026-12-11/):
- tourismus-oberaudorf.de/tipps/schneebericht/: Tabelle LOIPE | gespurt | Zustand, 7 Zeilen (auch die zwei
  Kiefersfelder Loipen). Am 11.12. stand ueberall "-" (noch keine Meldung).
- tourismus-kiefersfelden.de/langlaufloipen-kiefersfelden/: Freitext "Loipen Muehlau/Doerfl - geschlossen bis zur
  Saison 2026/27", "(Stand 12.03.2026)". Kein Zustand je Loipe, kein Datum der Praeparierung.

Der Adapter geht von den Handdaten aus (HandloipenAdapter, Name, Laenge, Technik) und ergaenzt Status und Stand aus der
Seite. Wegen der Sperre ruft er nur ab, wenn config["abruf"] true ist (Standard: nein, bis der Betreiber zugestimmt
hat, CLAUDE.md Regel 20). Ohne Abruf oder bei einem Fehler bleiben die Handdaten mit Status "unbekannt".
Ein Statustext, der aelter als MAX_ALTER_TAGE ist, wird nicht als Status uebernommen, sondern steht nur im Hinweis:
"geschlossen bis zur Saison 2026/27" vom Maerz sagt im Dezember nichts ueber den heutigen Zustand.
"""

import re
from datetime import datetime

from parsel import Selector

from loipen.adapters.base import AdapterErgebnis, Fetcher
from loipen.adapters.handloipen import HandloipenAdapter
from loipen.adapters.normalisierung import BERLIN, normiere_zustand, parse_datum, parse_zahl
from loipen.models import Status

MAX_ALTER_TAGE = 30
KEINE_ANGABE = {"", "-", "–", "—"}
ZEILE = re.compile(r"Loipen?\s+([^–—\-]+?)\s*[–—-]\s*(.+)", re.I)


def jetzt() -> datetime:
    return datetime.now(BERLIN)


def _text(sel) -> str:
    return re.sub(r"\s+", " ", " ".join(sel.xpath(".//text()").getall()).replace("\xa0", " ")).strip()


def _schluessel(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue"))


def tabelle(sel: Selector) -> dict[str, tuple[str, str]]:
    """{Name: (gespurt, zustand)} aus der Tabelle mit der Kopfzeile LOIPE."""
    zeilen: dict[str, tuple[str, str]] = {}
    for tab in sel.xpath("//table[.//th[contains(translate(., 'loipe', 'LOIPE'), 'LOIPE')]]"):
        for tr in tab.xpath(".//tr"):
            name = _text(tr.xpath("./th")[0]) if tr.xpath("./th") else ""
            tds = [_text(td) for td in tr.xpath("./td")]
            if name and len(tds) >= 2 and name.upper() != "LOIPE":
                zeilen[name] = (tds[0], tds[1])
    return zeilen


def freitext(sel: Selector) -> tuple[dict[str, str], datetime | None]:
    """{Ortsteil: Aussage} aus Zeilen wie 'Loipen Laiming – geschlossen bis zur Saison 2026/27' und das Stand-Datum."""
    zeilen: dict[str, str] = {}
    stand = None
    for bq in sel.xpath("//blockquote"):
        gesamt = " ".join(bq.xpath(".//text()").getall()).replace("\xa0", " ")
        if (m := re.search(r"Stand\s*:?\s*(\d{1,2}\.\d{1,2}\.\d{2,4})", gesamt)):
            stand = parse_datum(m.group(1))
        for zeile in bq.xpath(".//text()").getall():
            if (m := ZEILE.search(zeile.replace("\xa0", " "))) and "stand" not in m.group(1).lower():
                zeilen[m.group(1).strip()] = re.sub(r"\s+", " ", m.group(2)).strip()
    return zeilen, stand


class InntalAdapter:
    def run(self, base_url: str, config: dict, fetcher: Fetcher) -> AdapterErgebnis:
        ergebnis = HandloipenAdapter().run(base_url, config, fetcher)
        if not config.get("abruf"):
            return ergebnis
        url = base_url.rstrip("/") + config["seite"]
        try:
            sel = Selector(fetcher.get(url))
        except Exception as e:  # z. B. HTTP 420: Handdaten bleiben, der Lauf geht weiter
            ergebnis.warnungen.append(f"Seite nicht gelesen ({e}); Handdaten ohne Zustand")
            return ergebnis
        eintraege = {e["key"]: e for e in config.get("loipen", [])}
        if config.get("seite_typ") == "tabelle":
            self._tabelle(ergebnis, eintraege, tabelle(sel), url)
        else:
            self._freitext(ergebnis, eintraege, *freitext(sel), url)
        return ergebnis

    @staticmethod
    def _tabelle(ergebnis, eintraege, zeilen, url):
        nach_schluessel = {_schluessel(n): v for n, v in zeilen.items()}
        gefunden = 0
        for d in ergebnis.loipen:
            name = eintraege[d.source_key].get("bericht_name", d.name)
            if (zeile := nach_schluessel.get(_schluessel(name))) is None:
                continue
            gefunden += 1
            gespurt, zustand = zeile
            d.source_url = url
            if zustand not in KEINE_ANGABE:
                d.status, bekannt = normiere_zustand(zustand)
                d.status_rohtext = d.rohtext = zustand
                if not bekannt:
                    d.unbekannte_begriffe.append(("status", zustand))
            if gespurt not in KEINE_ANGABE:
                d.gespurt_gesamt_km = parse_zahl(gespurt)
        if not gefunden:
            ergebnis.warnungen.append("Keine Loipe in der Tabelle gefunden, Seitenaufbau geaendert?")

    @staticmethod
    def _freitext(ergebnis, eintraege, zeilen, stand, url):
        gefunden = 0
        for d in ergebnis.loipen:
            teil = eintraege[d.source_key].get("bericht_name", d.name).lower()
            aussage = next((a for n, a in zeilen.items() if teil in n.lower()), None)
            if aussage is None:
                continue
            gefunden += 1
            d.source_url = url
            stand_text = f" (Stand {stand:%d.%m.%Y})" if stand else ""
            d.hinweis = f"Laut Tourismus Kiefersfelden: {aussage}{stand_text}."
            d.quelle_aktualisiert_at = stand
            if stand and (jetzt() - stand).days <= MAX_ALTER_TAGE:
                status, bekannt = normiere_zustand(re.split(r"\s+bis\b", aussage)[0])
                d.status, d.status_rohtext, d.rohtext = status, aussage, aussage
                if not bekannt:
                    d.unbekannte_begriffe.append(("status", aussage))
            # sonst: zu alt, Status bleibt unbekannt, der Text steht nur im Hinweis
        if not gefunden:
            ergebnis.warnungen.append("Keine Aussage zu den Loipen gefunden, Seitenaufbau geaendert?")
