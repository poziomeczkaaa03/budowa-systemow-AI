"""Każdy test dostaje świeżą kopię bazy, więc dane projektu pozostają nietknięte."""

import importlib.util
import shutil
from pathlib import Path

import pytest

from modna_petla import bezpieczenstwo, konfiguracja

KATALOG = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def wzorzec(tmp_path_factory):
    opis = importlib.util.spec_from_file_location("generuj_dane", KATALOG / "dane" / "generuj_dane.py")
    modul = importlib.util.module_from_spec(opis)
    opis.loader.exec_module(modul)
    sciezka = tmp_path_factory.mktemp("wzorzec") / "baza.db"
    modul.zbuduj(sciezka)
    return sciezka


@pytest.fixture(autouse=True)
def srodowisko(wzorzec, tmp_path, monkeypatch):
    baza = tmp_path / "baza.db"
    shutil.copy(wzorzec, baza)
    monkeypatch.setattr(konfiguracja, "BAZA", baza)
    monkeypatch.setattr(konfiguracja, "KATALOG_WYJSCIA", tmp_path / "wyjscie")
    monkeypatch.setattr(konfiguracja, "PLIK_STOP", tmp_path / "STOP")
    bezpieczenstwo._wywolania.clear()
    return tmp_path
