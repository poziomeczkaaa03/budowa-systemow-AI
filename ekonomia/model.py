"""Model finansowy: korzyść z danych, TCO, ROI, okres zwrotu i analiza wrażliwości.

  python ekonomia/model.py      # zapisuje ekonomia/wyniki.json i ekonomia/przeplywy.csv
"""

from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG.parent))

from modna_petla import baza, logika  # noqa: E402


def policz_probe() -> dict:
    """Porównuje na próbie 3000 zwrotów trzy polityki: obecną, proste reguły i pełny silnik agenta."""
    suma = {"obecna": 0.0, "reguly": 0.0, "agent": 0.0}
    grupy: dict[str, dict] = {}
    do_agenta = zmienione = zniszczone = 0
    with baza.odczyt() as b:
        p = logika.parametry(b)
        numery = [w[0] for w in b.execute("SELECT zwrot_id FROM zwroty ORDER BY zwrot_id")]
        for numer in numery:
            z = logika.pobierz_zwrot(b, numer)
            klasa, _ = logika.klasa_z_inspekcji(z)
            wynik = logika.porownaj_sciezki(b, z, klasa, p)
            marza = {s["sciezka"]: s["marza"] for s in wynik["sciezki"]}
            najlepsza = wynik["rekomendacja"]["marza"]
            outlet = {} if marza["OUTLET"] is None else {w["rabat_pct"]: w["oczekiwana_marza"] for w in wynik["outlet"]["warianty"]}

            # Polityka obecna: A na półkę, B i C do outletu z rabatem 50%, reszta bez wyboru.
            if klasa == "A" and marza["PELNA_CENA"] is not None:
                obecna = marza["PELNA_CENA"]
            else:
                obecna = outlet.get(50, najlepsza)
            # Proste reguły: poprzedni sezon A do outletu z rabatem 30%, bieżące B do odświeżenia.
            if klasa == "A" and z["sezon"] == "POPRZEDNI" and outlet:
                reguly = outlet[30]
            elif klasa == "B" and z["sezon"] == "BIEZACY" and marza["ODSWIEZENIE"] is not None:
                reguly = marza["ODSWIEZENIE"]
            else:
                reguly = obecna

            suma["obecna"] += obecna
            suma["reguly"] += reguly
            suma["agent"] += najlepsza
            automat = klasa == "A" and z["sezon"] == "BIEZACY"
            do_agenta += not automat
            zmienione += najlepsza - obecna > 1
            zniszczone += wynik["rekomendacja"]["sciezka"] == "UTYLIZACJA"
            g = grupy.setdefault(f"{klasa}, {'bieżący' if z['sezon'] == 'BIEZACY' else 'poprzedni'} sezon", {"sztuk": 0, "obecna": 0.0, "agent": 0.0})
            g["sztuk"] += 1
            g["obecna"] += obecna
            g["agent"] += najlepsza
    n = len(numery)
    return {
        "proba": n, "marza_na_zwrot": {k: v / n for k, v in suma.items()},
        "udzial_do_agenta": do_agenta / n, "udzial_zmienionych": zmienione / n, "udzial_zniszczonych": zniszczone / n,
        "grupy": {k: {"sztuk": g["sztuk"], "obecna": g["obecna"] / g["sztuk"], "agent": g["agent"] / g["sztuk"]} for k, g in sorted(grupy.items())},
    }


def koszt_llm_na_zwrot(z: dict, model: str | None = None) -> float:
    llm = z["llm"]
    cennik = llm["cennik_usd_za_mln"][model or llm["model"]]
    usd = sum(llm["tokeny_na_zwrot"][k] * cennik[k] for k in cennik) / 1e6
    return usd * z["kurs_usd_pln"] * llm["bufor"]


def policz(z: dict, proba: dict, polityka: str = "agent") -> dict:
    reguly = polityka == "reguly"
    naklady = sum(z["naklady"].values()) * (1 + z["rezerwa"]) * (z["wariant_reguly"]["udzial_nakladow"] if reguly else 1)
    n = z["zwroty_rocznie"]
    do_agenta = n * proba["udzial_do_agenta"]
    potencjal = n * (proba["marza_na_zwrot"][polityka] - proba["marza_na_zwrot"]["obecna"])
    marza = potencjal * z["wspolczynnik_realizacji"]
    dok = z["dokumentacja"]
    dokumentacja = 0 if reguly else n * proba["udzial_zniszczonych"] * dok["minut_oszczednosci_na_sztuke"] / 60 * dok["stawka_godzinowa"]
    ak = z["akceptacja"]
    koszty = {"Koszty stałe": sum(z["koszty_stale_roczne"].values()) * (z["wariant_reguly"]["udzial_kosztow_stalych"] if reguly else 1),
              "Model językowy": 0 if reguly else do_agenta * koszt_llm_na_zwrot(z),
              "Akceptacja przez ludzi": 0 if reguly else do_agenta * ak["sekund_na_propozycje"] / 3600 * ak["stawka_godzinowa"]}
    opex = sum(koszty.values())
    korzysc = marza + dokumentacja
    przeplywy = [-naklady] + [korzysc * r - opex for r in (z["rozruch_rok_1"], 1, 1)]
    npv = sum(c / (1 + z["stopa_dyskontowa"]) ** t for t, c in enumerate(przeplywy))
    skumulowane, zwrot = przeplywy[0], None
    for t, c in enumerate(przeplywy[1:]):
        if zwrot is None and c > 0 and skumulowane + c >= 0:
            zwrot = t + -skumulowane / c
        skumulowane += c
    tco = naklady + 3 * opex
    korzysc_3 = korzysc * (z["rozruch_rok_1"] + 2)
    return {"naklady": naklady, "opex": opex, "koszty_roczne": koszty, "potencjal": potencjal, "korzysc_marza": marza,
            "korzysc_dokumentacja": dokumentacja, "korzysc_roczna": korzysc, "przeplywy": przeplywy, "npv": npv, "okres_zwrotu_lat": zwrot,
            "tco_3_lata": tco, "roi_3_lata": (korzysc_3 - tco) / tco, "zwroty_do_agenta": do_agenta,
            "koszt_na_zwrot_agenta": opex / do_agenta, "llm_na_zwrot": koszt_llm_na_zwrot(z)}


def zmien(z: dict, **zmiany) -> dict:
    k = copy.deepcopy(z)
    for nazwa, wartosc in zmiany.items():
        if nazwa == "naklady_x":
            k["naklady"] = {a: b * wartosc for a, b in k["naklady"].items()}
        elif nazwa == "stale_x":
            k["koszty_stale_roczne"] = {a: b * wartosc for a, b in k["koszty_stale_roczne"].items()}
        elif nazwa == "llm_x":
            k["llm"]["bufor"] *= wartosc
        elif nazwa == "akceptacja_x":
            k["akceptacja"]["sekund_na_propozycje"] *= wartosc
        else:
            k[nazwa] = wartosc
    return k


def prog(z: dict, proba: dict, pole: str, dol: float, gora: float) -> float:
    """Wartość pola, przy której NPV wynosi zero (bisekcja)."""
    for _ in range(60):
        srodek = (dol + gora) / 2
        if policz(zmien(z, **{pole: srodek}), proba)["npv"] < 0:
            dol = srodek
        else:
            gora = srodek
    return gora


def przewaz_probe(proba: dict, udzial_a: float) -> dict:
    """Ta sama marża w grupach, ale inny odsetek zwrotów klasy A."""
    grupy = proba["grupy"]
    razem_a = sum(g["sztuk"] for k, g in grupy.items() if k.startswith("A"))
    wagi = {k: g["sztuk"] / razem_a * udzial_a if k.startswith("A") else g["sztuk"] / (proba["proba"] - razem_a) * (1 - udzial_a) for k, g in grupy.items()}
    return {**proba, "udzial_do_agenta": 1 - wagi["A, bieżący sezon"],
            "udzial_zniszczonych": proba["udzial_zniszczonych"] * (1 - udzial_a) / (1 - razem_a / proba["proba"]),
            "marza_na_zwrot": {p: sum(wagi[k] * grupy[k][p] for k in grupy) for p in ("obecna", "agent")}}


def main() -> None:
    z = json.loads((KATALOG / "zalozenia.json").read_text(encoding="utf-8"))
    proba = policz_probe()
    bazowy = policz(z, proba)
    wrazliwosc = [{"czynnik": nazwa, "npv_gorzej": policz(zmien(z, **{pole: zle}), proba)["npv"], "npv_lepiej": policz(zmien(z, **{pole: dobrze}), proba)["npv"]}
                  for nazwa, pole, zle, dobrze in (
        ("Współczynnik realizacji: 30% / 70%", "wspolczynnik_realizacji", 0.3, 0.7),
        ("Liczba zwrotów: 200 tys. / 400 tys.", "zwroty_rocznie", 200000, 400000),
        ("Koszty stałe: +30% / -30%", "stale_x", 1.3, 0.7),
        ("Nakłady: +40% / -20%", "naklady_x", 1.4, 0.8),
        ("Rozruch w roku 1: 30% / 80%", "rozruch_rok_1", 0.3, 0.8),
        ("Koszt modelu: x3 / x0,5", "llm_x", 3, 0.5),
        ("Czas akceptacji: x3 / x0,5", "akceptacja_x", 3, 0.5))]
    wrazliwosc.sort(key=lambda w: w["npv_lepiej"] - w["npv_gorzej"], reverse=True)
    scenariusze = {
        "Pesymistyczny": policz(zmien(z, wspolczynnik_realizacji=0.3, zwroty_rocznie=250000, naklady_x=1.3, rozruch_rok_1=0.4), proba),
        "Bazowy": bazowy,
        "Optymistyczny": policz(zmien(z, wspolczynnik_realizacji=0.65, zwroty_rocznie=350000), proba),
    }
    realizacje, wolumeny = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7], [100000, 200000, 300000, 400000]
    reguly = policz(z, proba, "reguly")
    renta = sum(r / (1 + z["stopa_dyskontowa"]) ** t for t, r in enumerate((z["rozruch_rok_1"], 1, 1), 1))
    brakujace = max(0.0, (reguly["npv"] - bazowy["npv"]) / renta)
    wyniki = {
        "proba": proba, "bazowy": bazowy, "warianty": {"Agent": bazowy, "Same reguły": reguly},
        "scenariusze": scenariusze, "wrazliwosc": wrazliwosc,
        "macierz_npv": {"realizacja": realizacje, "wolumen": wolumeny,
                        "npv": [[policz(zmien(z, wspolczynnik_realizacji=r, zwroty_rocznie=w), proba)["npv"] for w in wolumeny] for r in realizacje]},
        "progi": {"wspolczynnik_realizacji": prog(z, proba, "wspolczynnik_realizacji", 0, 1), "zwroty_rocznie": prog(z, proba, "zwroty_rocznie", 0, 1e6)},
        # Niemieckie badanie (Bamberg, dane za 2021): 93,2% zwrotów wraca do sprzedaży jako nowe. U nas klasa A to ok. 71%.
        "test_klasy_a_932": policz(z, przewaz_probe(proba, 0.932)),
        # Ile dodatkowej korzyści rocznie agent musi dać ponad model, żeby dorównać regułom.
        "bramka_agenta": {"rocznie": brakujace, "na_zwrot": brakujace / bazowy["zwroty_do_agenta"]},
        "llm_na_zwrot": {m: koszt_llm_na_zwrot(z, m) for m in z["llm"]["cennik_usd_za_mln"]},
    }
    (KATALOG / "wyniki.json").write_text(json.dumps(wyniki, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(KATALOG / "przeplywy.csv", "w", newline="", encoding="utf-8-sig") as plik:
        zapis = csv.writer(plik, delimiter=";")
        zapis.writerow(["Scenariusz", "Rok 0", "Rok 1", "Rok 2", "Rok 3", "NPV", "Okres zwrotu (lata)"])
        for nazwa, s in scenariusze.items():
            zapis.writerow([nazwa, *[round(c) for c in s["przeplywy"]], round(s["npv"]), "brak w 3 lata" if s["okres_zwrotu_lat"] is None else f"{s['okres_zwrotu_lat']:.2f}".replace(".", ",")])
    print(json.dumps({k: v for k, v in wyniki.items() if k not in ("macierz_npv",)}, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
