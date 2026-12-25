"""Ścieżki, limity i stałe projektu."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

KATALOG_PROJEKTU = Path(__file__).resolve().parent.parent
KATALOG_DANYCH = KATALOG_PROJEKTU / "dane"
KATALOG_ZASOBOW = KATALOG_DANYCH / "zasoby"

# Ścieżki można nadpisać zmiennymi środowiskowymi (korzystają z tego testy).
BAZA = Path(os.environ.get("MODNA_PETLA_BAZA", KATALOG_DANYCH / "modna_petla.db"))
KATALOG_WYJSCIA = Path(os.environ.get("MODNA_PETLA_WYJSCIE", KATALOG_PROJEKTU / "wyjscie"))
PLIK_STOP = Path(os.environ.get("MODNA_PETLA_STOP", KATALOG_PROJEKTU / "STOP"))

# Dane są syntetyczne i zamknięte na ten dzień, dlatego wyniki są powtarzalne.
DATA_ODNIESIENIA = date(2026, 11, 30)

LIMIT_WYWOLAN_NA_MINUTE = int(os.environ.get("MODNA_PETLA_LIMIT", "60"))
MAKS_POZYCJI_LISTY = 25

VAT = 0.23
HORYZONT_SPRZEDAZY_DNI = 60
