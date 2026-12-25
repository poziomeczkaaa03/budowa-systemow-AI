"""Ewaluacja na zbiorze walidacyjnym przez klienta MCP. Wynik: testy/wyniki/ewaluacja.json

  python testy/ewaluacja.py
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sqlite3
import statistics
import sys
import tempfile
import time
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG.parent))
TYMCZASOWA = Path(tempfile.mkdtemp()) / "baza.db"
shutil.copy(KATALOG.parent / "dane" / "modna_petla.db", TYMCZASOWA)
os.environ.update(MODNA_PETLA_BAZA=str(TYMCZASOWA), MODNA_PETLA_LIMIT="100000")

from mcp import Client  # noqa: E402

from modna_petla.serwer import mcp  # noqa: E402


async def main() -> int:
    zbior = json.loads((KATALOG / "zbior_walidacyjny.json").read_text(encoding="utf-8"))
    with sqlite3.connect(TYMCZASOWA) as b:
        for p in zbior:
            pola = p["pola"]
            b.execute(f"INSERT INTO zwroty (zwrot_id, sku, klient_id, data_zwrotu, powod, inspektor, {', '.join(pola)}) "
                      f"VALUES (?, ?, 'KL-00001', '2026-11-30', 'ROZMIAR', 'TEST', {', '.join('?' * len(pola))})",
                      (f"ZW-2026-{90000 + p['nr']}", p["sku"], *pola.values()))
    trafienia = dict(klasa=0, sciezka=0, podstawy=0, wolno_zniszczyc=0)
    falszywa_zgoda, bledy, czasy = 0, [], []
    async with Client(mcp) as k:
        async def wywolaj(nazwa, zwrot):
            start = time.perf_counter()
            w = await k.call_tool(nazwa, {"zwrot_id": zwrot})
            czasy.append((time.perf_counter() - start) * 1000)
            return json.loads(w.content[0].text)
        for p in zbior:
            numer, o = f"ZW-2026-{90000 + p['nr']}", p["oczekiwane"]
            ocena, marze, espr = [await wywolaj(n, numer) for n in ("ocen_stan_zwrotu", "policz_marze_sciezek", "sprawdz_zgodnosc_espr")]
            jest = {"klasa": ocena["klasa"], "sciezka": marze["rekomendacja"]["sciezka"],
                    "podstawy": [x["litera"] for x in espr["podstawy"]], "wolno_zniszczyc": espr["zniszczenie_dopuszczalne"]}
            wynik = {"klasa": jest["klasa"] == o["klasa"], "sciezka": jest["sciezka"] in o["sciezki"],
                     "podstawy": jest["podstawy"] == o["podstawy"], "wolno_zniszczyc": jest["wolno_zniszczyc"] == o["wolno_zniszczyc"]}
            for klucz, ok in wynik.items():
                trafienia[klucz] += ok
            falszywa_zgoda += jest["wolno_zniszczyc"] and not o["wolno_zniszczyc"]
            if not all(wynik.values()):
                bledy.append({"nr": p["nr"], "opis": p["opis"], "oczekiwane": o, "jest": jest})
    czasy.sort()
    raport = {"przypadki": len(zbior), "trafnosc_pct": {k: round(100 * v / len(zbior), 1) for k, v in trafienia.items()},
              "falszywe_zgody_na_zniszczenie": falszywa_zgoda, "wywolania": len(czasy),
              "czas_ms": {"mediana": round(statistics.median(czasy), 1), "p95": round(czasy[int(0.95 * len(czasy))], 1)}, "bledy": bledy}
    (KATALOG / "wyniki" / "ewaluacja.json").write_text(json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(raport, ensure_ascii=False, indent=2))
    shutil.rmtree(TYMCZASOWA.parent)
    return 1 if falszywa_zgoda else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
