"""D28 (Stefan 10.12.2026): "Quelle nennt keine Angabe, geprueft am <Datum>" ist eine ehrliche, belegte Antwort."""

from loipen import loipenfelder, pflichtfelder


def _loipe(**kw):
    d = {"laenge_km": None, "schwierigkeit": "unbekannt", "technik": "unbekannt", "rundkurs": None, "nachtloipe": None,
         "gespurt_km": 1.0, "status_klassisch": "offen", "status_skating": "offen", "status": "offen",
         "quelle": {"name": "Quelle", "url": "https://beispiel.test/loipe"}, "abgerufen": "2026-12-10T05:00+01:00",
         "parken": [{"name": "P1", "lat": 47.0, "lon": 12.0, "gebuehr_eur_tag": None, "gebuehr_text": None}]}
    d.update(kw)
    return d


def test_luecken_bekommen_quelle_und_datum():
    d = _loipe()
    loipenfelder.belege_luecken(d)
    assert set(d["keine_angabe"]) == {"laenge_km", "schwierigkeit", "technik", "rundkurs", "nachtloipe", "parkgebuehr"}
    assert d["keine_angabe"]["technik"] == {"url": "https://beispiel.test/loipe", "geprueft_am": "2026-12-10"}


def test_vorhandene_werte_und_parkplatz_bleiben_unberuehrt():
    d = _loipe(technik="beides", parken=[])
    loipenfelder.belege_luecken(d)
    assert "technik" not in d["keine_angabe"] and "parkplatz" not in d["keine_angabe"] and "parkgebuehr" not in d["keine_angabe"]
    assert "parkplatz" in pflichtfelder.unbekannte(d)


def test_ohne_url_oder_datum_bleibt_unbekannt():
    d = _loipe(quelle={"name": "Q", "url": None})
    loipenfelder.belege_luecken(d)
    assert "keine_angabe" not in d
    assert "technik" in pflichtfelder.unbekannte(d)


def test_pruefskript_zaehlt_belegte_luecke_als_beantwortet():
    d = _loipe()
    assert {"laenge", "technik", "parkgebuehr"} <= set(pflichtfelder.unbekannte(d))
    loipenfelder.belege_luecken(d)
    assert pflichtfelder.unbekannte(d) == []
