"""D28: Technik, Rundkurs und Flutlicht aus der Beschreibung einer steiermark.com-Tourenseite.

Gelesen wird nur der Beschreibungsteil (zwischen "Tour in Zahlen" und "Karte & Downloads") plus der Name der Loipe.
Nur ausdrueckliche Woerter zaehlen; was nicht dasteht, bleibt offen (kein "nein" aus Schweigen).
"""

import html
import re

KLASSISCH = re.compile(r"klassisch|classic|diagonal", re.I)
SKATING = re.compile(r"skating|skater|skatingloipe", re.I)
RUND = re.compile(r"rundkurs|rundloipe|rundstrecke|talrunde|rundweg|rundtour", re.I)
LICHT = re.compile(r"flutlicht|nachtloipe|nachtlanglauf|abends beleuchtet|beleuchtete loipe|beleuchtet", re.I)


def beschreibung(seite: str) -> str:
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", seite, flags=re.S)
    s = re.sub(r'(alt|title|content)="[^"]*"', "", s)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))
    a = t.find("Tour in Zahlen")
    b = t.find("Karte & Downloads", a if a >= 0 else 0)
    return t[a:b] if a >= 0 and b > a else ""


def werte_aus_beschreibung(seite: str, name: str = "") -> dict:
    text = f"{name}. {beschreibung(seite)}"
    kl, sk = bool(KLASSISCH.search(text)), bool(SKATING.search(text))
    w: dict = {}
    if kl or sk:
        w["technik"] = "beides" if kl and sk else "klassisch" if kl else "skating"
    if RUND.search(text):
        w["rundkurs"] = True
    if LICHT.search(text):
        w["nachtloipe"] = True
    return w
