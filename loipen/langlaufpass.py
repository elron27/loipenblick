"""D29: Langlaufpaesse, die in mehreren Gebieten gelten (z. B. Schweizer Langlaufpass), mit Link zur Quelle.

config/langlaufpaesse.yaml fuehrt je Pass Name, Geltungsbereich, optional Preis, Quell-URL und Pruefdatum sowie die
Gebiete, in denen er gilt. Nur Angaben der Anbieter selbst; ein Gebiet ohne Eintrag zeigt nichts. Die Auswertung
laeuft ohne Netzzugriff.
"""

from pathlib import Path

import yaml


def lade_liste(config_dir: Path) -> list[dict]:
    pfad = Path(config_dir) / "langlaufpaesse.yaml"
    if not pfad.exists():
        return []
    return (yaml.safe_load(pfad.read_text(encoding="utf-8")) or {}).get("paesse") or []


def lade(config_dir: Path) -> dict[str, list[dict]]:
    """Gebiets-Slug -> Paesse (in der Reihenfolge der Datei), je Pass nur die Felder, die die Seite zeigt."""
    je_gebiet: dict[str, list[dict]] = {}
    for p in lade_liste(config_dir):
        eintrag = {"id": p["id"], "name": p["name"], "gilt": p["gilt"], "preis": p.get("preis") or None,
                   "url": p["url"], "geprueft_am": str(p["geprueft_am"])}
        for slug in p.get("gebiete") or []:
            je_gebiet.setdefault(slug, []).append(eintrag)
    return je_gebiet


def pruefe(paesse: list[dict], gebiet_slugs: set[str]) -> list[str]:
    """Fehler in der Konfiguration: fehlende Pflichtfelder, unbekannte Gebiete, doppelte Ids, Quelle ohne https."""
    fehler, ids = [], set()
    for p in paesse:
        pid = p.get("id") or "?"
        for feld in ("id", "name", "gilt", "url", "geprueft_am", "gebiete"):
            if not p.get(feld):
                fehler.append(f"{pid}: Feld {feld} fehlt")
        if pid in ids:
            fehler.append(f"{pid}: Id doppelt")
        ids.add(pid)
        if p.get("url") and not str(p["url"]).startswith("https://"):
            fehler.append(f"{pid}: Quelle ist kein https-Link")
        for slug in p.get("gebiete") or []:
            if slug not in gebiet_slugs:
                fehler.append(f"{pid}: Gebiet {slug} gibt es nicht")
    return fehler
