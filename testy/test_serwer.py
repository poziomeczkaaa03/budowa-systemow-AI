"""Testy serwera przez klienta MCP: kontrakt, przepływ akceptacji, awarie, RODO."""

import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest
from pypdf import PdfReader

from modna_petla import baza, bezpieczenstwo, konfiguracja
from pomoc import wywolaj, z_klientem

SKRYPTY = Path(__file__).resolve().parent.parent / "skrypty"
OPIS = "Uzasadnienie testowe oparte na wynikach narzędzi."


def _skrypt(nazwa):
    opis = importlib.util.spec_from_file_location(nazwa, SKRYPTY / f"{nazwa}.py")
    modul = importlib.util.module_from_spec(opis)
    opis.loader.exec_module(modul)
    return modul


def test_kontrakt_mcp():
    async def pobierz(k):
        return (await k.list_tools()).tools, (await k.list_resources()).resources, (await k.list_resource_templates()).resource_templates, (await k.list_prompts()).prompts
    narzedzia, zasoby, szablony, prompty = z_klientem(pobierz)
    assert {n.name for n in narzedzia} == {
        "lista_zwrotow", "ocen_stan_zwrotu", "policz_marze_sciezek", "sprawdz_zgodnosc_espr", "wyznacz_cene_outlet",
        "zaproponuj_dyspozycje", "generuj_raport_utylizacji"}
    assert all(n.description and n.annotations for n in narzedzia)
    assert len(zasoby) == 5 and len(szablony) == 1 and len(prompty) == 4


def test_zasoby_sie_czytaja():
    async def czytaj(k):
        adresy = [str(z.uri) for z in (await k.list_resources()).resources] + ["modnapetla://produkt/MP-KUR-001"]
        return [(a, (await k.read_resource(a)).contents[0].text) for a in adresy]
    for adres, tresc in z_klientem(czytaj):
        assert len(tresc) > 100, adres
        if "regulamin" not in adres and "procedura" not in adres:
            json.loads(tresc)


def test_prompt_wstawia_parametr():
    async def pobierz(k):
        return await k.get_prompt("kontrola_utylizacji", {"zwrot_id": "ZW-2026-00003"})
    assert "ZW-2026-00003" in z_klientem(pobierz).messages[0].content.text


def test_akceptacja_jednej_osoby():
    blad, w = wywolaj("zaproponuj_dyspozycje", zwrot_id="ZW-2026-00001", sciezka="ODSWIEZENIE", uzasadnienie=OPIS)
    assert not blad and w["status"] == "OCZEKUJE"
    blad, tresc = wywolaj("zaproponuj_dyspozycje", zwrot_id="ZW-2026-00001", sciezka="OUTLET", uzasadnienie=OPIS)
    assert blad and "W_AKCEPTACJI" in tresc
    assert _skrypt("zatwierdz").rozstrzygnij(w["dyspozycja_id"], "anna.k", True) == "ZATWIERDZONA"


def test_utylizacja_wymaga_dwoch_osob():
    blad, w = wywolaj("zaproponuj_dyspozycje", zwrot_id="ZW-2026-00004", sciezka="UTYLIZACJA", uzasadnienie=OPIS, podstawa_espr="f")
    assert not blad and w["zatwierdza"] == "kierownik i compliance"
    s = _skrypt("zatwierdz")
    assert "DRUGI PODPIS" in s.rozstrzygnij(w["dyspozycja_id"], "anna.k", True)
    with pytest.raises(bezpieczenstwo.BladBiznesowy, match="inna osoba"):
        s.rozstrzygnij(w["dyspozycja_id"], "anna.k", True)
    assert s.rozstrzygnij(w["dyspozycja_id"], "piotr.c", True) == "ZATWIERDZONA"


def test_odrzucenie_przywraca_zwrot_do_kolejki():
    _, w = wywolaj("zaproponuj_dyspozycje", zwrot_id="ZW-2026-00002", sciezka="OUTLET", uzasadnienie=OPIS)
    assert _skrypt("zatwierdz").rozstrzygnij(w["dyspozycja_id"], "anna.k", False) == "ODRZUCONA"
    assert not wywolaj("zaproponuj_dyspozycje", zwrot_id="ZW-2026-00002", sciezka="OUTLET", uzasadnienie=OPIS)[0]


def test_odstepstwo_jest_oznaczone():
    _, w = wywolaj("zaproponuj_dyspozycje", zwrot_id="ZW-2026-00002", sciezka="PELNA_CENA", uzasadnienie=OPIS)
    assert "OUTLET" in w["odstepstwo"]


def test_raport_pdf_i_csv():
    _, pdf = wywolaj("generuj_raport_utylizacji", rok=2026, format="pdf")
    tekst = "".join(s.extract_text() for s in PdfReader(pdf["plik"]).pages)
    assert "Modna Pętla" in tekst and "4202" in tekst
    _, arkusz = wywolaj("generuj_raport_utylizacji", rok=2026, format="csv")
    assert Path(arkusz["plik"]).read_text(encoding="utf-8-sig").startswith("kod_cn;")
    with baza.odczyt() as b:
        sztuk, waga = b.execute("SELECT sum(sztuk), sum(waga_kg) FROM rejestr_wycofan").fetchone()
    assert pdf["sztuk"] == sztuk and abs(pdf["waga_kg"] - waga) <= len(pdf["pozycje"])
    for p in pdf["pozycje"]:
        assert p["ponowne_uzycie_pct"] + p["zniszczenie_pct"] + p["nieznane_pct"] == pytest.approx(100, abs=2)


def test_raport_bez_danych():
    blad, tresc = wywolaj("generuj_raport_utylizacji", rok=2030)
    assert blad and "Brak wycofanych" in tresc


def test_wylacznik_awaryjny():
    konfiguracja.PLIK_STOP.touch()
    blad, tresc = wywolaj("lista_zwrotow")
    assert blad and "PR-02" in tresc


def test_awaria_bazy_daje_bezpieczny_komunikat(monkeypatch, tmp_path):
    monkeypatch.setattr(konfiguracja, "BAZA", tmp_path / "nie_ma.db")
    blad, tresc = wywolaj("ocen_stan_zwrotu", zwrot_id="ZW-2026-00001")
    assert blad and "PR-02" in tresc and str(tmp_path) not in tresc


def test_dziennik_wykrywa_zmiane():
    wywolaj("ocen_stan_zwrotu", zwrot_id="ZW-2026-00001")
    wywolaj("ocen_stan_zwrotu", zwrot_id="ZW-2026-00002")
    with baza.odczyt() as b:
        assert bezpieczenstwo.sprawdz_dziennik(b) is None
    with sqlite3.connect(konfiguracja.BAZA) as b:
        b.execute("UPDATE dziennik_audytu SET status = 'zmienione' WHERE id = 1")
    with baza.odczyt() as b:
        assert bezpieczenstwo.sprawdz_dziennik(b) == 1


def test_dziennik_spojny_po_akceptacji_i_rodo():
    _, w = wywolaj("zaproponuj_dyspozycje", zwrot_id="ZW-2026-00001", sciezka="ODSWIEZENIE", uzasadnienie=OPIS)
    _skrypt("zatwierdz").rozstrzygnij(w["dyspozycja_id"], "anna.k", True)
    _skrypt("dane_klienta").usun("KL-00001")
    with baza.odczyt() as b:
        assert b.execute("SELECT count(*) FROM dziennik_audytu").fetchone()[0] == 3
        assert bezpieczenstwo.sprawdz_dziennik(b) is None


def test_rodo_usuniecie_i_sprostowanie():
    s = _skrypt("dane_klienta")
    s.popraw("KL-00007", "miasto", "Gdynia")
    with baza.odczyt() as b:
        assert b.execute("SELECT miasto FROM klienci WHERE klient_id = 'KL-00007'").fetchone()[0] == "Gdynia"
    assert s.usun("KL-00007") >= 1
    with baza.odczyt() as b:
        w = b.execute("SELECT * FROM klienci WHERE klient_id = 'KL-00007'").fetchone()
        assert w["usunieto"] and not any(w[p] for p in s.POLA)
    assert not wywolaj("ocen_stan_zwrotu", zwrot_id="ZW-2026-00007")[0]
