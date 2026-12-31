"""Loipen, die zwei Quellen unter verschiedenen Namen fuehren (P91, config/gleiche-loipen.yaml).

Die Dublettenregel (dubletten.py) vergleicht Namen und Lage. Wo beides nicht reicht, steht die Zuordnung von Hand in der Datei:
"gleich" fuer dieselbe Loipe, "teile" fuer eine Loipe, die eine zweite Quelle nur in Teilstuecken meldet.
"""

import logging
from collections.abc import Iterable
from pathlib import Path

from loipen.konfig import lade_yaml
from loipen.models import Loipe, Status

log = logging.getLogger(__name__)
DATEI = "gleiche-loipen.yaml"
KEINE_QUELLE = {"gebiet", "beleg"}
OFFEN, ZU, UNBEKANNT = Status.OFFEN.value, Status.GESCHLOSSEN.value, Status.UNBEKANNT.value


def lade(config_dir: Path) -> dict:
    pfad = config_dir / DATEI
    daten = lade_yaml(pfad) if pfad.exists() else {}
    return {"gleich": daten.get("gleich") or [], "teile": daten.get("teile") or []}


def seiten(regel: dict) -> list[tuple[str, str, str]]:
    """(Quelle, Gebiet, Name) je Eintrag einer gleich-Regel; {gebiet, name} statt des Namens, wenn die Quelle ein anderes Gebiet nennt."""
    return [(quelle, wert["gebiet"], wert["name"]) if isinstance(wert, dict) else (quelle, regel["gebiet"], wert)
            for quelle, wert in regel.items() if quelle not in KEINE_QUELLE]


class Zuordnung:
    """Die Regeln der Datei, bezogen auf die gerade gezeigten Loipen."""

    def __init__(self, regeln: dict, loipen: Iterable[Loipe]):
        self._nach_name: dict[tuple[str, str, str], list[Loipe]] = {}
        self._gebiete: set[tuple[str, str]] = set()  # (Quelle, Gebiet), damit nur dort fehlende Namen auffallen
        for l in loipen:
            self._nach_name.setdefault((l.quelle.key, l.gebiet.slug, l.name), []).append(l)
            self._gebiete.add((l.quelle.key, l.gebiet.slug))
        self.paare: dict[int, set[int]] = {}
        for regel in regeln["gleich"]:
            gefunden = [l for seite in seiten(regel) for l in self._finde(*seite)]
            for a in gefunden:
                for b in gefunden:
                    if a.quelle_id != b.quelle_id:
                        self.paare.setdefault(a.id, set()).add(b.id)
        self.teile: dict[int, list[Loipe]] = {}
        for regel in regeln["teile"]:
            stuecke = [self._finde(regel["teile_quelle"], regel["gebiet"], n) for n in regel["teile"]]
            if all(stuecke):  # fehlt ein Teilstueck, ist der Zustand der ganzen Loipe nicht bekannt
                for l in self._finde(regel["ganz"]["quelle"], regel["gebiet"], regel["ganz"]["name"]):
                    self.teile[l.id] = [s[0] for s in stuecke]

    def _finde(self, quelle: str, gebiet: str, name: str) -> list[Loipe]:
        treffer = self._nach_name.get((quelle, gebiet, name), [])
        if not treffer and (quelle, gebiet) in self._gebiete:
            log.warning("%s: %s fuehrt in %s keine Loipe \"%s\" (umbenannt?)", DATEI, quelle, gebiet, name)
        return treffer


def zustand_aus_teilen(status: list[str]) -> str:
    """Alle offen = offen, alle geschlossen = geschlossen, gemischt = eingeschraenkt; ein unbekanntes Teil = unbekannt."""
    werte = set(status)
    if not werte or UNBEKANNT in werte:
        return UNBEKANNT
    return werte.pop() if len(werte) == 1 else Status.EINGESCHRAENKT.value
