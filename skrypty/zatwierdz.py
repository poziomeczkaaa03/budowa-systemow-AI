"""Akceptacja propozycji agenta przez człowieka. Celowo nie jest narzędziem MCP.

  python skrypty/zatwierdz.py lista
  python skrypty/zatwierdz.py zatwierdz 1 --osoba anna.k
  python skrypty/zatwierdz.py odrzuc 1 --osoba anna.k

Utylizacja wymaga dwóch różnych osób: pierwsze wywołanie zapisuje kierownika, drugie compliance.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modna_petla import baza, bezpieczenstwo  # noqa: E402


def lista() -> None:
    with baza.odczyt() as b:
        wiersze = b.execute("SELECT * FROM dyspozycje WHERE status = 'OCZEKUJE' ORDER BY dyspozycja_id").fetchall()
    if not wiersze:
        print("Brak propozycji do decyzji.")
    for w in wiersze:
        podpis = f", pierwszy podpis: {w['zatwierdzil']}" if w["zatwierdzil"] else ""
        print(f"#{w['dyspozycja_id']} {w['zwrot_id']} -> {w['sciezka']} ({w['marza']:.2f} PLN), poziom {w['poziom']}{podpis}\n    {w['uzasadnienie']}")


def rozstrzygnij(numer: int, osoba: str, zatwierdzenie: bool) -> str:
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with baza.zapis() as b:
        w = b.execute("SELECT * FROM dyspozycje WHERE dyspozycja_id = ?", (numer,)).fetchone()
        if w is None or w["status"] != "OCZEKUJE":
            raise bezpieczenstwo.BladBiznesowy(f"Propozycja #{numer} nie istnieje albo jest już rozstrzygnięta.")
        if not zatwierdzenie:
            b.execute("UPDATE dyspozycje SET status = 'ODRZUCONA', zatwierdzil = coalesce(zatwierdzil, ?), rozstrzygnieto = ? WHERE dyspozycja_id = ?", (osoba, teraz, numer))
            b.execute("UPDATE zwroty SET status = 'NOWY' WHERE zwrot_id = ?", (w["zwrot_id"],))
            wynik = "ODRZUCONA"
        elif w["poziom"] == "KIEROWNIK_I_COMPLIANCE" and w["zatwierdzil"] is None:
            b.execute("UPDATE dyspozycje SET zatwierdzil = ? WHERE dyspozycja_id = ?", (osoba, numer))
            wynik = "OCZEKUJE NA DRUGI PODPIS (compliance)"
        elif w["zatwierdzil"] == osoba:
            raise bezpieczenstwo.BladBiznesowy("Drugi podpis musi złożyć inna osoba.")
        else:
            kolumna = "zatwierdzil_2" if w["zatwierdzil"] else "zatwierdzil"
            b.execute(f"UPDATE dyspozycje SET status = 'ZATWIERDZONA', {kolumna} = ?, rozstrzygnieto = ? WHERE dyspozycja_id = ?", (osoba, teraz, numer))
            b.execute("UPDATE zwroty SET status = 'ZAMKNIETY' WHERE zwrot_id = ?", (w["zwrot_id"],))
            wynik = "ZATWIERDZONA"
    bezpieczenstwo.zapisz_audyt("czlowiek_akceptacja", {"dyspozycja_id": numer, "osoba": osoba, "zatwierdzenie": zatwierdzenie}, wynik, 0)
    return wynik


def main() -> int:
    a = argparse.ArgumentParser(description="Akceptacja propozycji agenta")
    pod = a.add_subparsers(dest="polecenie", required=True)
    pod.add_parser("lista")
    for nazwa in ("zatwierdz", "odrzuc"):
        p = pod.add_parser(nazwa)
        p.add_argument("numer", type=int)
        p.add_argument("--osoba", required=True)
    arg = a.parse_args()
    if arg.polecenie == "lista":
        lista()
        return 0
    try:
        print(f"Propozycja #{arg.numer}: {rozstrzygnij(arg.numer, arg.osoba, arg.polecenie == 'zatwierdz')}")
    except bezpieczenstwo.BladBiznesowy as blad:
        bezpieczenstwo.zapisz_audyt("czlowiek_akceptacja", {"dyspozycja_id": arg.numer, "osoba": arg.osoba}, f"ODMOWA: {blad}", 0)
        print(f"Odmowa: {blad}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
