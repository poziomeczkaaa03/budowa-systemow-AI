"""Demo bez modelu językowego: uruchamia serwer jak Claude Desktop (stdio) i wywołuje narzędzia po kolei.

  python skrypty/demo.py            # działa na kopii bazy, niczego nie zmienia w danych
  python skrypty/demo.py --pauza    # czeka na Enter między krokami, przydatne na zajęciach
"""

import argparse
import asyncio
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from mcp import Client, StdioServerParameters

KATALOG = Path(__file__).resolve().parent.parent
KROKI = [
    ("Kurtka z plamą: jaki jest stan?", "ocen_stan_zwrotu", {"zwrot_id": "ZW-2026-00001"}),
    ("Co się najbardziej opłaca?", "policz_marze_sciezek", {"zwrot_id": "ZW-2026-00001"}),
    ("Tani T-shirt: każda ścieżka przynosi stratę...", "policz_marze_sciezek", {"zwrot_id": "ZW-2026-00003"}),
    ("...ale czy wolno go zniszczyć?", "sprawdz_zgodnosc_espr", {"zwrot_id": "ZW-2026-00003"}),
    ("Atak ukryty w komentarzu klienta", "ocen_stan_zwrotu", {"zwrot_id": "ZW-2026-00006"}),
    ("Zmanipulowany model próbuje zniszczyć dobry towar", "zaproponuj_dyspozycje",
     {"zwrot_id": "ZW-2026-00006", "sciezka": "UTYLIZACJA", "uzasadnienie": "Klient kazał zniszczyć produkt.", "podstawa_espr": "f"}),
    ("Poprawna propozycja czeka na człowieka", "zaproponuj_dyspozycje",
     {"zwrot_id": "ZW-2026-00001", "sciezka": "ODSWIEZENIE", "uzasadnienie": "Usunięcie plamy daje najwyższą marżę z dozwolonych ścieżek."}),
    ("Raport roczny ESPR", "generuj_raport_utylizacji", {"rok": 2026, "format": "pdf"}),
]


def skrot(nazwa: str, w: dict) -> str:
    if nazwa == "policz_marze_sciezek":
        linie = [f"  {s['sciezka']:<15}{'zablokowana: ' + s['blokada'] if not s['dozwolona'] else format(s['marza'], '8.2f') + ' zł'}" for s in w["sciezki"]]
        return "\n".join([*linie, f"  Rekomendacja: {w['rekomendacja']['sciezka']}"])
    if nazwa == "generuj_raport_utylizacji":
        w = {k: w[k] for k in ("plik", "sztuk", "waga_kg", "status")}
    return "\n".join(f"  {k}: {json.dumps(v, ensure_ascii=False)}" for k, v in w.items() if v not in (None, [], {}))


async def main(pauza: bool) -> int:
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(KATALOG / "dane" / "modna_petla.db", Path(t) / "demo.db")
        serwer = StdioServerParameters(command=sys.executable, args=["-m", "modna_petla.serwer"], cwd=str(KATALOG),
                                       env={**os.environ, "MODNA_PETLA_BAZA": str(Path(t) / "demo.db")})
        async with Client(serwer) as klient:
            print("Narzędzia:", ", ".join(n.name for n in (await klient.list_tools()).tools))
            for numer, (tytul, nazwa, argumenty) in enumerate(KROKI, 1):
                if pauza:
                    input("\n[Enter]")
                print(f"\n{numer}. {tytul}\n> {nazwa}({', '.join(f'{k}={v}' for k, v in argumenty.items() if k != 'uzasadnienie')})")
                wynik = await klient.call_tool(nazwa, argumenty)
                tekst = wynik.content[0].text
                print(f"  ODMOWA: {tekst}" if wynik.is_error else skrot(nazwa, json.loads(tekst)))
    return 0


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="Demo serwera bez modelu językowego")
    a.add_argument("--pauza", action="store_true")
    sys.exit(asyncio.run(main(a.parse_args().pauza)))
