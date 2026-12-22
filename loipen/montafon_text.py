"""P62: Start, Parkhinweis, Beleuchtung und Technik aus den Detailseiten der Loipen auf montafon.at.

Befund vom 22.12.2026 (tests/fixtures/montafon/2026-12-22/): Die Detailseite nennt im Akkordeon den Ausgangspunkt und unter
"Mit dem Auto" die Parkplaetze samt "kostenfrei", falls das gilt. Im Einleitungstext stehen Beleuchtungszeiten. Der GPX-Link
(/de/gpx/<Nummer>, von robots.txt erlaubt) liefert die Strecke. Nur ausdrueckliche Aussagen zaehlen.
"""

import re

from parsel import Selector

from loipen.adapters.normalisierung import nennt_beleuchtung

_UNSICHTBAR = re.compile("[\u200b\u00ad]")
_PARKSATZ = re.compile(r"[^.]*\bpark(?:pl|m)[^.]*\.", re.I)


def _text(sel) -> str:
    return re.sub(r"\s+", " ", _UNSICHTBAR.sub("", " ".join(sel.xpath(".//text()").getall()))).strip()


def _absatz(sel: Selector, titel: str) -> str:
    """Text des Absatzes, der mit der fett gesetzten Ueberschrift `titel` beginnt, ohne die Ueberschrift."""
    return next((t[len(titel):].lstrip(" :") for t in map(_text, sel.xpath("//details//p[strong]")) if t.startswith(titel)), "")


def lies_detail(seite: str) -> dict:
    """{name, gpx, startpunkt, parken, nachtloipe, technik}; was die Seite nicht nennt, ist None."""
    sel = Selector(seite)
    name = _text(sel.xpath("(//h1)[1]"))
    text = _text(sel.xpath("//main"))
    # "Die Runde um das Rifabecken ist beleuchtet" steht auch auf der Seite der Nachbarloipe
    saetze = [s for s in re.split(r"(?<=[.!?])\s", text) if "rifabecken" not in s.lower() or "rifabecken" in name.lower()]
    stil = "hauptsächlich für den klassischen stil gespurt" in text.lower()
    parken = " ".join(s.strip() for s in _PARKSATZ.findall(_absatz(sel, "Mit dem Auto")))
    return {
        "name": name,
        "gpx": sel.xpath("//a[contains(@href, '/gpx/')]/@href").get(),
        "startpunkt": _absatz(sel, "Ausgangspunkt") or None,
        "parken": parken or None,
        "parken_kostenlos": True if re.search(r"kostenfrei|kostenlos", parken, re.I) else None,
        "nachtloipe": True if any(nennt_beleuchtung(s) for s in saetze) else None,
        "technik": "klassisch" if stil else None,
    }
