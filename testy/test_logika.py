"""Testy reguł: klasa stanu, próg naprawy, darowizna, popyt i marża."""

from datetime import date

import pytest

from modna_petla import baza, espr, logika

BAZOWY = dict(podrobka=0, higiena_naruszona=0, uszkodzenie=0, zabrudzenie=0, slady_noszenia=0, zapach=0, metki=1)


@pytest.mark.parametrize("zmiana, klasa", [
    ({}, "A"), ({"metki": 0}, "B"), ({"slady_noszenia": 2}, "B"), ({"zabrudzenie": 1}, "B"), ({"uszkodzenie": 1}, "B"),
    ({"slady_noszenia": 3}, "C"), ({"zapach": 1}, "C"), ({"uszkodzenie": 2}, "C"), ({"zabrudzenie": 2}, "C"),
    ({"uszkodzenie": 3}, "D"), ({"zabrudzenie": 3}, "D"), ({"higiena_naruszona": 1}, "D"), ({"podrobka": 1}, "D"),
    ({"metki": 0, "zapach": 1, "uszkodzenie": 3}, "D"),
])
def test_klasa(zmiana, klasa):
    assert logika.klasa_z_inspekcji(BAZOWY | zmiana)[0] == klasa


def test_agent_moze_tylko_obnizyc_klase():
    z = BAZOWY | {"metki": 0}
    assert logika.ustal_klase(z, "C")[0] == "C"
    klasa, uwaga = logika.ustal_klase(z, "A")
    assert klasa == "B" and "Odrzucono" in uwaga


def test_prog_naprawy_to_nie_marza():
    # Naprawa za 13 zł przy koszcie odtworzenia 20,50 i zniszczenia 2,68 jest prawnie opłacalna.
    assert espr.naprawa_oplacalna_kosztowo(13, 2.68, 20.5)
    assert espr.naprawa_oplacalna_kosztowo(23.18, 2.68, 20.5)
    assert not espr.naprawa_oplacalna_kosztowo(23.19, 2.68, 20.5)


def _oferta(partner="PD-01", **zmiany):
    return dict(partner_id=partner, kanal="BEZPOSREDNI", data_od="2026-11-01", data_do="2026-11-02", przyjeto=0,
                kraj_ue=1, ekonomia_spoleczna=1, przyjmuje="sweter,kurtka") | zmiany


DZIS = date(2026, 11, 30)


@pytest.mark.parametrize("oferty, wynik", [
    ([], False),
    ([_oferta("1"), _oferta("2")], False),
    ([_oferta("1"), _oferta("1"), _oferta("1")], False),
    ([_oferta("1"), _oferta("2"), _oferta("3")], True),
    ([_oferta("1"), _oferta("2"), _oferta("3", ekonomia_spoleczna=0)], False),
    ([_oferta("1"), _oferta("2"), _oferta("3", kraj_ue=0)], False),
    ([_oferta("1"), _oferta("2"), _oferta("3", przyjmuje="torebka")], False),
    ([_oferta("1"), _oferta("2"), _oferta("3", data_do=None)], False),
    ([_oferta("1"), _oferta("2"), _oferta("3"), _oferta("4", przyjeto=1)], False),
    ([_oferta(None, kanal="STRONA_WWW", data_od="2026-10-05", data_do=None)], True),   # 56 dni
    ([_oferta(None, kanal="STRONA_WWW", data_od="2026-10-06", data_do=None)], False),  # 55 dni
])
def test_oferta_darowizny(oferty, wynik):
    assert espr.oferta_darowizny_spelniona(oferty, "sweter", DZIS)[0] is wynik


def _podstawy(**zmiany):
    domyslne = dict(niebezpieczny=False, podrobka=False, licencja_wygasla=False, uszkodzony=False, wada_fabryczna=False,
                    naprawialny=True, naprawa_oplacalna=True, darowizna_odrzucona=False)
    return espr.podstawy_zniszczenia(**(domyslne | zmiany))


@pytest.mark.parametrize("zmiany, litery", [
    ({}, []),
    ({"niebezpieczny": True}, ["a"]), ({"podrobka": True}, ["c"]), ({"licencja_wygasla": True}, ["d"]),
    ({"uszkodzony": True}, []),
    ({"uszkodzony": True, "naprawa_oplacalna": False}, ["f"]),
    ({"uszkodzony": True, "naprawialny": False, "naprawa_oplacalna": False}, ["f"]),
    ({"uszkodzony": True, "wada_fabryczna": True, "naprawialny": False}, ["g"]),
    # Dla wady fabrycznej liczy się tylko brak możliwości technicznych, a nie koszt.
    ({"uszkodzony": True, "wada_fabryczna": True, "naprawa_oplacalna": False}, []),
    ({"darowizna_odrzucona": True}, ["h"]),
    ({"darowizna_odrzucona": True, "niebezpieczny": True}, ["a"]),  # h tylko, gdy a-g nie zachodzą
])
def test_podstawy_zniszczenia(zmiany, litery):
    assert _podstawy(**zmiany) == litery


def test_popyt_rosnie_z_rabatem():
    with baza.odczyt() as b:
        for kategoria in ("koszulka", "kurtka", "torebka"):
            for klasa in "ABC":
                szanse = [s for s, _ in logika.krzywa_popytu(b, kategoria, klasa).values()]
                assert len(szanse) == 7
                assert szanse == sorted(szanse)


def test_marza_policzona_recznie():
    """Sukienka klasy A, 139 zł, bieżąca kolekcja: wynik porównany z rachunkiem na kartce."""
    with baza.odczyt() as b:
        z = logika.pobierz_zwrot(b, "ZW-2026-00006")
        wynik = logika.porownaj_sciezki(b, z, "A", logika.parametry(b))
    netto = 139 / 1.23
    sprzedaz = 0.70 * netto * 0.985 - 11.50 - 0.30 * 9
    reszta = 1.20 * z["waga_g"] / 1000 - 0.90
    oczekiwana = 0.86 * sprzedaz + 0.14 * reszta - 2.40 - 0.06 * 60 * (1 - 0.86 / 2)
    assert wynik["rekomendacja"]["sciezka"] == "PELNA_CENA"
    assert wynik["rekomendacja"]["marza"] == pytest.approx(oczekiwana, abs=0.01)


def test_kazdy_zwrot_ma_rekomendacje_a_utylizacja_jest_ostatecznoscia():
    with baza.odczyt() as b:
        p = logika.parametry(b)
        for (zwrot_id,) in b.execute("SELECT zwrot_id FROM zwroty").fetchall():
            z = logika.pobierz_zwrot(b, zwrot_id)
            w = logika.porownaj_sciezki(b, z, logika.klasa_z_inspekcji(z)[0], p)
            assert w["rekomendacja"] is not None, zwrot_id
            if w["rekomendacja"]["sciezka"] == "UTYLIZACJA":
                assert w["zgodnosc"]["zniszczenie_dopuszczalne"], zwrot_id
                assert not any(s["dozwolona"] for s in w["sciezki"] if s["sciezka"] != "UTYLIZACJA"), zwrot_id
