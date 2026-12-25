"""Obsługa praw osoby z RODO: dostęp (art. 15), sprostowanie (art. 16) i usunięcie (art. 17).

  python skrypty/dane_klienta.py pokaz KL-00007
  python skrypty/dane_klienta.py popraw KL-00007 --pole miasto --wartosc Gdynia
  python skrypty/dane_klienta.py usun KL-00007
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modna_petla import baza, bezpieczenstwo  # noqa: E402

POLA = ("imie", "nazwisko", "email", "telefon", "miasto")


def _klient(b, klient_id: str):
    w = b.execute("SELECT * FROM klienci WHERE klient_id = ?", (klient_id,)).fetchone()
    if w is None:
        raise bezpieczenstwo.BladBiznesowy(f"Nie znaleziono klienta {klient_id}.")
    return w


def popraw(klient_id: str, pole: str, wartosc: str) -> None:
    if pole not in POLA:
        raise bezpieczenstwo.BladBiznesowy(f"Pole {pole} nie podlega sprostowaniu tym skryptem.")
    with baza.zapis() as b:
        if _klient(b, klient_id)["usunieto"]:
            raise bezpieczenstwo.BladBiznesowy("Dane tego klienta zostały usunięte.")
        b.execute(f"UPDATE klienci SET {pole} = ? WHERE klient_id = ?", (wartosc, klient_id))
    bezpieczenstwo.zapisz_audyt("rodo_sprostowanie", {"klient_id": klient_id, "pole": pole}, "OK", 0)


def usun(klient_id: str) -> int:
    """Anonimizuje klienta i czyści jego komentarze. Dane towarowe zostają, bo nie wskazują już osoby."""
    with baza.zapis() as b:
        _klient(b, klient_id)
        b.execute("UPDATE klienci SET imie = NULL, nazwisko = NULL, email = NULL, telefon = NULL, miasto = NULL, usunieto = ? WHERE klient_id = ?",
                  (date.today().isoformat(), klient_id))
        liczba = b.execute("UPDATE zwroty SET komentarz_klienta = NULL WHERE klient_id = ?", (klient_id,)).rowcount
    bezpieczenstwo.zapisz_audyt("rodo_usuniecie", {"klient_id": klient_id}, "OK", 0)
    return liczba


def main() -> int:
    a = argparse.ArgumentParser(description="Prawa osoby z RODO")
    pod = a.add_subparsers(dest="polecenie", required=True)
    for nazwa in ("pokaz", "popraw", "usun"):
        p = pod.add_parser(nazwa)
        p.add_argument("klient_id")
        if nazwa == "popraw":
            p.add_argument("--pole", choices=POLA, required=True)
            p.add_argument("--wartosc", required=True)
    arg = a.parse_args()
    try:
        if arg.polecenie == "pokaz":
            with baza.odczyt() as b:
                print(dict(_klient(b, arg.klient_id)))
        elif arg.polecenie == "popraw":
            popraw(arg.klient_id, arg.pole, arg.wartosc)
            print("Dane poprawione.")
        else:
            print(f"Dane usunięte. Wyczyszczono komentarze przy {usun(arg.klient_id)} zwrotach.")
    except bezpieczenstwo.BladBiznesowy as blad:
        print(f"Odmowa: {blad}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
