"""Sprawdza ciągłość dziennika audytu: python skrypty/sprawdz_dziennik.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modna_petla import baza, bezpieczenstwo  # noqa: E402

with baza.odczyt() as b:
    liczba = b.execute("SELECT count(*) FROM dziennik_audytu").fetchone()[0]
    zerwany = bezpieczenstwo.sprawdz_dziennik(b)
print(f"Wpisy: {liczba}. " + ("Łańcuch jest spójny." if zerwany is None else f"Łańcuch zerwany od wpisu {zerwany}."))
sys.exit(0 if zerwany is None else 1)
