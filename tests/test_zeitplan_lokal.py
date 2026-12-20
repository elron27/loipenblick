"""P8: Lokale Ortsseiten mit Zustand und Praeparierdatum werden in der Saison alle 2 Stunden abgerufen."""
from datetime import date
from pathlib import Path

import yaml

from loipen.zeitplan import uhrzeiten

LOKAL = ["tegernsee", "bayrischzell", "fischbachau", "sachrang", "tannheimer", "seefeld", "kaiserwinkl", "kufsteinerland"]


def test_lokale_ortsseiten_alle_zwei_stunden_grosse_quellen_bleiben_bei_drei():
    d = yaml.safe_load(Path("config/sources.yaml").read_text(encoding="utf-8"))
    quellen = {q["key"]: q for q in d["quellen"]}
    tag = date(2026, 12, 20)
    for key in LOKAL:
        assert uhrzeiten(tag, {**d["zeitplan"], **quellen[key].get("zeitplan", {})}) == [7, 9, 11, 13, 15, 17], key
    assert uhrzeiten(tag, {**d["zeitplan"], **quellen["tirol"].get("zeitplan", {})}) == [7, 12, 17]
