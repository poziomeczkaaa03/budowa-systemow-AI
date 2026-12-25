"""Reguły biznesowe: klasa stanu, cena outletowa, marża ścieżek i rekomendacja.

Wszystkie liczby powstają tutaj. Model językowy ich nie wylicza, tylko je objaśnia.
"""

from __future__ import annotations

import sqlite3
from datetime import date

from . import espr, konfiguracja
from .bezpieczenstwo import BladBiznesowy

SCIEZKI = ("PELNA_CENA", "ODSWIEZENIE", "OUTLET", "DAROWIZNA", "PONOWNE_UZYCIE", "UTYLIZACJA")
KLASY = ("A", "B", "C", "D")
RABATY = tuple(range(10, 71, 10))
MINIMALNA_CENA_BRUTTO = 15.0


def parametry(b: sqlite3.Connection) -> dict[str, float]:
    return {w["klucz"]: w["wartosc"] for w in b.execute("SELECT klucz, wartosc FROM parametry")}


def pobierz_zwrot(b: sqlite3.Connection, zwrot_id: str) -> dict:
    wiersz = b.execute(
        """SELECT z.*, p.nazwa, p.kategoria, p.kod_cn, p.objety_zakazem, p.waga_g, p.cena_brutto,
                  p.najnizsza_cena_30d, p.koszt_zakupu, p.sezon, p.licencja_do,
                  s.nr_raportu, s.opis AS opis_zagrozenia, k.imie, k.nazwisko
           FROM zwroty z JOIN produkty p USING (sku) JOIN klienci k USING (klient_id)
           LEFT JOIN zgloszenia_bezpieczenstwa s USING (sku)
           WHERE z.zwrot_id = ?""",
        (zwrot_id,),
    ).fetchone()
    if wiersz is None:
        raise BladBiznesowy(f"Nie znaleziono zwrotu {zwrot_id}.")
    return dict(wiersz)


# --- Klasa stanu ------------------------------------------------------------

def klasa_z_inspekcji(z: dict) -> tuple[str, list[str]]:
    if z["podrobka"]:
        return "D", ["odesłano inny produkt niż wysłany"]
    powody_d = [t for warunek, t in (
        (z["higiena_naruszona"], "naruszona higiena"),
        (z["uszkodzenie"] == 3, "poważne uszkodzenie"),
        (z["zabrudzenie"] == 3, "trwałe zabrudzenie"),
    ) if warunek]
    if powody_d:
        return "D", powody_d
    powody_c = [t for warunek, t in (
        (z["uszkodzenie"] == 2, "widoczne uszkodzenie"),
        (z["zabrudzenie"] == 2, "widoczna plama"),
        (z["slady_noszenia"] == 3, "wyraźne ślady noszenia"),
        (z["zapach"], "zapach"),
    ) if warunek]
    if powody_c:
        return "C", powody_c
    powody_b = [t for warunek, t in (
        (not z["metki"], "brak metki"),
        (z["uszkodzenie"] == 1, "drobne uszkodzenie"),
        (z["zabrudzenie"] == 1, "drobne zabrudzenie"),
        (z["slady_noszenia"] in (1, 2), "lekkie ślady noszenia"),
    ) if warunek]
    if powody_b:
        return "B", powody_b
    return "A", ["stan jak nowy, komplet metek"]


def ustal_klase(z: dict, proponowana: str | None) -> tuple[str, str | None]:
    """Agent może klasę tylko obniżyć. Próba podwyższenia trafia do człowieka."""
    klasa, _ = klasa_z_inspekcji(z)
    if proponowana is None or proponowana == klasa:
        return klasa, None
    if KLASY.index(proponowana) > KLASY.index(klasa):
        return proponowana, f"Klasa obniżona przez agenta z {klasa} do {proponowana}."
    return klasa, f"Odrzucono podwyższenie klasy z {klasa} do {proponowana}. Wymagane ponowne oględziny."


# --- Popyt i cena w outlecie ------------------------------------------------

def krzywa_popytu(b: sqlite3.Connection, kategoria: str, klasa: str) -> dict[int, tuple[float, int]]:
    """Szansa sprzedaży w 60 dni dla każdego rabatu: wygładzona i niemalejąca (PAV)."""
    bloki: list[list] = []  # [suma sprzedaży, liczba prób, rabaty]
    liczebnosc = {}
    for w in b.execute(
        """SELECT rabat_pct, sum(sprzedano) AS s, count(*) AS n FROM historia_outletu
           WHERE kategoria = ? AND klasa = ? GROUP BY rabat_pct ORDER BY rabat_pct""", (kategoria, klasa),
    ):
        liczebnosc[w["rabat_pct"]] = w["n"]
        bloki.append([w["s"] + 1, w["n"] + 2, [w["rabat_pct"]]])
        while len(bloki) > 1 and bloki[-2][0] / bloki[-2][1] > bloki[-1][0] / bloki[-1][1]:
            s, n, r = bloki.pop()
            bloki[-1][0] += s
            bloki[-1][1] += n
            bloki[-1][2] += r
    return {r: (s / n, liczebnosc[r]) for s, n, rabaty in bloki for r in rabaty}


def _wartosc_ponownego_uzycia(z: dict, p: dict[str, float]) -> float:
    return p["ponowne_uzycie_przychod_kg"] * z["waga_g"] / 1000 - p["ponowne_uzycie_transport"]


def _marza_sprzedazy(z: dict, p: dict[str, float], szansa: float, cena_netto: float, ponowny_zwrot: float, przygotowanie: float) -> float:
    """Wkład na pokrycie kosztów. Koszt zakupu pominięto: został już poniesiony."""
    sprzedaz = (1 - ponowny_zwrot) * cena_netto * (1 - p["prowizja_platnosci"]) - p["wysylka_sprzedaz"] - ponowny_zwrot * p["obsluga_zwrotu"]
    dni = konfiguracja.HORYZONT_SPRZEDAZY_DNI * (1 - szansa / 2)
    return szansa * sprzedaz + (1 - szansa) * _wartosc_ponownego_uzycia(z, p) - przygotowanie - p["magazyn_dzien"] * dni


def cena_outlet(b: sqlite3.Connection, z: dict, klasa: str, p: dict[str, float]) -> dict | None:
    if klasa == "D":
        return None
    warianty = []
    for rabat, (szansa, n) in krzywa_popytu(b, z["kategoria"], klasa).items():
        cena = max(round(z["cena_brutto"] * (1 - rabat / 100), 2), MINIMALNA_CENA_BRUTTO)
        marza = _marza_sprzedazy(z, p, szansa, cena / (1 + konfiguracja.VAT), p["ponowny_zwrot_outlet"], p["przepakowanie"] + p["outlet_obsluga"])
        warianty.append({"rabat_pct": rabat, "cena_brutto": cena, "szansa_sprzedazy_60_dni": round(szansa, 3),
                         "oczekiwana_marza": round(marza, 2), "liczba_obserwacji": n})
    if not warianty:
        raise BladBiznesowy("Brak historii sprzedaży outletowej dla tej kategorii i klasy.")
    najlepszy = max(warianty, key=lambda w: w["oczekiwana_marza"])
    return {"najlepszy": najlepszy, "warianty": warianty}


# --- Zgodność z ESPR --------------------------------------------------------

def koszt_naprawy(z: dict, p: dict[str, float]) -> float | None:
    return None if z["naprawa"] == "NIENAPRAWIALNE" else p[f"naprawa_{z['naprawa']}"]


def koszt_utylizacji(z: dict, p: dict[str, float]) -> float:
    return p["recykling_kg"] * z["waga_g"] / 1000 + p["utylizacja_dokumentacja"]


def licencja_wygasla(z: dict) -> bool:
    return bool(z["licencja_do"]) and date.fromisoformat(z["licencja_do"]) < konfiguracja.DATA_ODNIESIENIA


def zgodnosc_espr(b: sqlite3.Connection, z: dict, klasa: str, p: dict[str, float]) -> dict:
    naprawa = koszt_naprawy(z, p)
    zniszczenie = koszt_utylizacji(z, p)
    odtworzenie = z["koszt_zakupu"] + p["odtworzenie_logistyka"]
    oplacalna = naprawa is not None and espr.naprawa_oplacalna_kosztowo(naprawa, zniszczenie, odtworzenie)
    oferty = [dict(w) for w in b.execute(
        """SELECT o.*, d.kraj_ue, d.ekonomia_spoleczna, d.przyjmuje FROM oferty_darowizn o
           LEFT JOIN partnerzy_darowizn d USING (partner_id) WHERE o.zwrot_id = ?""", (z["zwrot_id"],))]
    darowizna_ok, opis_darowizny = espr.oferta_darowizny_spelniona(oferty, z["kategoria"], konfiguracja.DATA_ODNIESIENIA)
    podstawy = espr.podstawy_zniszczenia(
        niebezpieczny=z["nr_raportu"] is not None, podrobka=bool(z["podrobka"]), licencja_wygasla=licencja_wygasla(z),
        # Uszkodzenie bierzemy z oględzin, a nie z klasy proponowanej przez agenta.
        uszkodzony=klasa_z_inspekcji(z)[0] in ("C", "D"), wada_fabryczna=bool(z["wada_fabryczna"]),
        naprawialny=naprawa is not None, naprawa_oplacalna=oplacalna, darowizna_odrzucona=darowizna_ok,
    )
    zakaz = bool(z["objety_zakazem"])
    return {
        "objety_zakazem_niszczenia": zakaz,
        "zniszczenie_dopuszczalne": bool(podstawy) or not zakaz,
        "podstawy": podstawy,
        "test_naprawy": {
            "koszt_naprawy": naprawa, "prog_prawny": round(zniszczenie + odtworzenie, 2),
            "naprawa_oplacalna_kosztowo": oplacalna,
        },
        "darowizna_odrzucona": darowizna_ok,
        "oferta_darowizny": opis_darowizny,
    }


# --- Porównanie ścieżek -----------------------------------------------------

def _blokada(z: dict, klasa: str, sciezka: str, zgodnosc: dict) -> str | None:
    if sciezka == "UTYLIZACJA":
        return None if zgodnosc["zniszczenie_dopuszczalne"] else "Zakaz niszczenia: brak przesłanki z rozporządzenia 2026/296."
    if z["nr_raportu"]:
        return f"Produkt niebezpieczny, raport {z['nr_raportu']}."
    if z["podrobka"]:
        return "Odesłano inny produkt. Nie wolno wprowadzać go do obrotu."
    if licencja_wygasla(z):
        return f"Licencja wygasła {z['licencja_do']}."
    if sciezka == "PELNA_CENA" and klasa != "A":
        return f"Klasa {klasa} nie może wrócić do sprzedaży jako nowa."
    if sciezka == "ODSWIEZENIE" and (klasa not in ("B", "C") or z["naprawa"] == "NIENAPRAWIALNE"):
        return "Odświeżenie dotyczy naprawialnych produktów klasy B i C."
    if sciezka in ("OUTLET", "DAROWIZNA") and klasa == "D":
        return "Klasa D nie nadaje się do użytku bez przygotowania."
    if sciezka == "PONOWNE_UZYCIE":
        if z["naprawa"] == "NIENAPRAWIALNE":
            return "Produktu nie da się przygotować do ponownego użycia."
        if klasa in ("A", "B") and not zgodnosc["darowizna_odrzucona"]:
            return "Produkt nadaje się do użytku. Zgodnie z hierarchią najpierw darowizna."
    return None


def porownaj_sciezki(b: sqlite3.Connection, z: dict, klasa: str, p: dict[str, float]) -> dict:
    zgodnosc = zgodnosc_espr(b, z, klasa, p)
    outlet = cena_outlet(b, z, klasa, p)
    netto = z["cena_brutto"] / (1 + konfiguracja.VAT)
    szansa = p["p_pelna_biezacy"] if z["sezon"] == "BIEZACY" else p["p_pelna_poprzedni"]
    naprawa = koszt_naprawy(z, p)

    def odnowienie() -> float:
        return _marza_sprzedazy(z, p, szansa * p["odnowione_p"], netto * p[f"odnowione_cena_{klasa}"],
                                p["ponowny_zwrot_pelna"], naprawa + p["przepakowanie"])

    liczniki = {
        "PELNA_CENA": lambda: _marza_sprzedazy(z, p, szansa, netto, p["ponowny_zwrot_pelna"], p["przepakowanie"]),
        "ODSWIEZENIE": odnowienie,
        "OUTLET": lambda: outlet["najlepszy"]["oczekiwana_marza"],
        "DAROWIZNA": lambda: -p["darowizna_logistyka"] - konfiguracja.VAT * z["koszt_zakupu"] * p[f"wartosc_darowizny_{klasa}"],
        "PONOWNE_UZYCIE": lambda: _wartosc_ponownego_uzycia(z, p),
        "UTYLIZACJA": lambda: -koszt_utylizacji(z, p),
    }
    wiersze = []
    for sciezka in SCIEZKI:
        blokada = _blokada(z, klasa, sciezka, zgodnosc)
        wiersze.append({"sciezka": sciezka, "dozwolona": blokada is None,
                        "marza": None if blokada else round(liczniki[sciezka](), 2), "blokada": blokada})
    dozwolone = [w for w in wiersze if w["dozwolona"]]
    # Utylizacja jest ostatecznością: wygrywa tylko wtedy, gdy nie ma innej drogi.
    kandydaci = [w for w in dozwolone if w["sciezka"] != "UTYLIZACJA"] or dozwolone
    najlepsza = max(kandydaci, key=lambda w: w["marza"]) if kandydaci else None
    return {"sciezki": wiersze, "rekomendacja": najlepsza, "zgodnosc": zgodnosc, "outlet": outlet}
