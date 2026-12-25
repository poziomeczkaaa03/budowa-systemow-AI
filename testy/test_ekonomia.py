"""Model finansowy sprawdzony na małych liczbach, które da się policzyć ręcznie."""

import importlib.util
import json
from pathlib import Path

import pytest

KATALOG = Path(__file__).resolve().parent.parent / "ekonomia"
_opis = importlib.util.spec_from_file_location("model", KATALOG / "model.py")
model = importlib.util.module_from_spec(_opis)
_opis.loader.exec_module(model)

Z = {
    "zwroty_rocznie": 1000, "wspolczynnik_realizacji": 0.5, "rozruch_rok_1": 0.5, "stopa_dyskontowa": 0.1, "kurs_usd_pln": 4.0,
    "naklady": {"x": 1000}, "rezerwa": 0.1, "koszty_stale_roczne": {"y": 100},
    "akceptacja": {"sekund_na_propozycje": 36, "stawka_godzinowa": 50},
    "dokumentacja": {"minut_oszczednosci_na_sztuke": 6, "stawka_godzinowa": 50},
    "llm": {"model": "m", "bufor": 1.0, "tokeny_na_zwrot": {"wejscie": 10000}, "cennik_usd_za_mln": {"m": {"wejscie": 5.0}}},
    "wariant_reguly": {"udzial_nakladow": 0.5, "udzial_kosztow_stalych": 0.5},
}
PROBA = {"marza_na_zwrot": {"obecna": 10.0, "reguly": 13.0, "agent": 14.0}, "udzial_do_agenta": 0.4, "udzial_zniszczonych": 0.02}


def test_rachunek_reczny():
    w = model.policz(Z, PROBA)
    assert w["naklady"] == pytest.approx(1100)
    assert w["korzysc_marza"] == pytest.approx(2000)          # 1000 x 4 x 0,5
    assert w["korzysc_dokumentacja"] == pytest.approx(100)    # 20 sztuk x 0,1 h x 50
    assert w["koszty_roczne"]["Model językowy"] == pytest.approx(80)          # 400 x 0,05 USD x 4
    assert w["koszty_roczne"]["Akceptacja przez ludzi"] == pytest.approx(200)  # 400 x 0,01 h x 50
    assert w["przeplywy"] == pytest.approx([-1100, 670, 1720, 1720])
    assert w["npv"] == pytest.approx(-1100 + 670 / 1.1 + 1720 / 1.21 + 1720 / 1.331)
    assert w["okres_zwrotu_lat"] == pytest.approx(1 + 430 / 1720)
    assert w["roi_3_lata"] == pytest.approx((2100 * 2.5 - 2240) / 2240)


def test_zapisane_wyniki_sa_aktualne():
    zapisane = json.loads((KATALOG / "wyniki.json").read_text(encoding="utf-8"))
    zalozenia = json.loads((KATALOG / "zalozenia.json").read_text(encoding="utf-8"))
    assert model.policz(zalozenia, model.policz_probe())["npv"] == pytest.approx(zapisane["bazowy"]["npv"], abs=1)
