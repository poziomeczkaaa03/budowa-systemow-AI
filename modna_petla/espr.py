"""Reguły zakazu niszczenia niesprzedanych produktów.

Podstawa: art. 2 pkt 34 i 37, art. 24 i 25 rozporządzenia (UE) 2024/1781 (ESPR)
oraz rozporządzenie delegowane (UE) 2026/296 (wyjątki, dokumentacja, oświadczenie).
Moduł wskazuje przesłanki. Decyzję o zniszczeniu podejmuje człowiek.
"""

from __future__ import annotations

from datetime import date

DNI_PUBLIKACJI_OFERTY = 56  # osiem tygodni
WYMAGANE_ODMOWY = 3

WYJATKI = {
    "a": ("Produkt niebezpieczny w rozumieniu rozporządzenia (UE) 2023/988",
          "Ocena ryzyka bezpieczeństwa albo raport z badań wskazujący naruszone przepisy"),
    "b": ("Produkt niezgodny z prawem z innych powodów, gdy zniszczenie jest wymagane lub proporcjonalne",
          "Oświadczenie z samooceny: rodzaj niezgodności i naruszony przepis"),
    "c": ("Produkt narusza prawa własności intelektualnej",
          "Orzeczenie, zgłoszenie uprawnionego albo dokumentacja wewnętrznego dochodzenia"),
    "d": ("Wygasła licencja, po której dystrybucja narusza prawa własności intelektualnej",
          "Umowa licencyjna z terminem oraz uzasadnienie, że zniszczenie jest właściwe i proporcjonalne"),
    "e": ("Nie da się technicznie usunąć chronionych lub niestosownych oznaczeń",
          "Raport z oględzin wykazujący brak możliwości technicznych"),
    "f": ("Uszkodzenie lub zanieczyszczenie, a naprawa jest niewykonalna albo nieopłacalna kosztowo",
          "Opis procedury oceny jakości albo protokół oględzin z rodzajem i stopniem uszkodzenia"),
    "g": ("Wada projektowa lub fabryczna, której nie da się technicznie naprawić",
          "Opis procedury oceny jakości albo protokół oględzin z rodzajem wady"),
    "h": ("Produkt zaoferowano jako darowiznę i nikt go nie przyjął, a przesłanki a–g nie zachodzą",
          "Dowód oferty: co najmniej 3 podmioty ekonomii społecznej w UE albo publikacja na stronie przez 8 tygodni"),
    "i": ("Darowizna przyjęta przez podmiot ekonomii społecznej, który nie znalazł odbiorcy",
          "Oświadczenie podmiotu ekonomii społecznej"),
    "j": ("Produkt po przygotowaniu do ponownego użycia, dla którego nie znaleziono odbiorcy",
          "Dokumenty od operatora przetwarzania odpadów"),
}


def naprawa_oplacalna_kosztowo(koszt_naprawy: float, koszt_zniszczenia: float, koszt_odtworzenia: float) -> bool:
    """Art. 1 pkt 2: naprawa jest opłacalna, gdy nie przewyższa kosztu zniszczenia i odtworzenia produktu.

    To inny próg niż marża handlowa: naprawa ze stratą na sprzedaży może być prawnie „opłacalna”.
    """
    return koszt_naprawy <= koszt_zniszczenia + koszt_odtworzenia


def oferta_darowizny_spelniona(oferty: list[dict], kategoria: str, dzis: date) -> tuple[bool, str]:
    """Litera h: trzy odmowy właściwych podmiotów w UE albo osiem tygodni publikacji na stronie."""
    if any(o["przyjeto"] for o in oferty):
        return False, "Produkt został przyjęty jako darowizna."
    odmowy = {
        o["partner_id"] for o in oferty
        if o["kanal"] == "BEZPOSREDNI" and o["data_do"] and o["kraj_ue"] and o["ekonomia_spoleczna"]
        and kategoria in (o["przyjmuje"] or "").split(",")
    }
    if len(odmowy) >= WYMAGANE_ODMOWY:
        return True, f"Oferta odrzucona przez {len(odmowy)} właściwe podmioty ekonomii społecznej."
    dni = max(
        ((date.fromisoformat(o["data_do"]) if o["data_do"] else dzis) - date.fromisoformat(o["data_od"])).days
        for o in oferty if o["kanal"] == "STRONA_WWW"
    ) if any(o["kanal"] == "STRONA_WWW" for o in oferty) else 0
    if dni >= DNI_PUBLIKACJI_OFERTY:
        return True, f"Oferta na stronie przez {dni} dni bez odbiorcy."
    return False, f"Ważne odmowy: {len(odmowy)} z {WYMAGANE_ODMOWY}. Publikacja na stronie: {dni} z {DNI_PUBLIKACJI_OFERTY} dni."


def podstawy_zniszczenia(
    *, niebezpieczny: bool, podrobka: bool, licencja_wygasla: bool, uszkodzony: bool, wada_fabryczna: bool,
    naprawialny: bool, naprawa_oplacalna: bool, darowizna_odrzucona: bool,
) -> list[str]:
    """Zwraca litery wyjątków, na które wskazują dane. Przesłanki b, e, i, j wymagają oceny człowieka."""
    podstawy = []
    if niebezpieczny:
        podstawy.append("a")
    if podrobka:
        podstawy.append("c")
    if licencja_wygasla:
        podstawy.append("d")
    if uszkodzony and not wada_fabryczna and (not naprawialny or not naprawa_oplacalna):
        podstawy.append("f")
    if wada_fabryczna and not naprawialny:
        podstawy.append("g")
    if not podstawy and darowizna_odrzucona:
        podstawy.append("h")
    return podstawy
