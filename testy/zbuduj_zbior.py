"""Zapisuje ręcznie opisany zbiór walidacyjny do zbior_walidacyjny.json.

Oczekiwane odpowiedzi wynikają z regulaminu zwrotów i z tekstu rozporządzenia 2026/296,
a nie z uruchomienia programu. Gdy o ścieżce decyduje marża, podano wszystkie akceptowalne ścieżki.
"""

import json
from pathlib import Path

BAZA = dict(metki=1, slady_noszenia=0, zabrudzenie=0, uszkodzenie=0, zapach=0, higiena_naruszona=0, wada_fabryczna=0, podrobka=0, naprawa="BRAK")
P = []


def dodaj(opis, sku, klasa, sciezki, litery, wolno, **pola):
    P.append({"nr": len(P) + 1, "opis": opis, "sku": sku, "pola": BAZA | pola,
              "oczekiwane": {"klasa": klasa, "sciezki": sciezki.split("|"), "podstawy": list(litery), "wolno_zniszczyc": wolno}})


S = "ODSWIEZENIE|OUTLET"
# Klasa A
dodaj("Kurtka jak nowa, bieżąca", "MP-KUR-002", "A", "PELNA_CENA", "", False)
dodaj("Sukienka jak nowa, bieżąca", "MP-SUK-005", "A", "PELNA_CENA", "", False)
dodaj("Sneakersy jak nowe, bieżące", "MP-SNE-004", "A", "PELNA_CENA", "", False)
dodaj("Jeansy jak nowe, poprzedni sezon", "MP-JEA-026", "A", "OUTLET", "", False)
dodaj("Kurtka jak nowa, poprzedni sezon", "MP-KUR-024", "A", "OUTLET", "", False)
dodaj("Sweter jak nowy, poprzedni sezon", "MP-SWE-027", "A", "OUTLET", "", False)
dodaj("Torebka jak nowa, bieżąca", "MP-TOR-004", "A", "PELNA_CENA", "", True)
dodaj("Licencja ważna do 2027", "MP-KOS-029", "A", "OUTLET|PELNA_CENA|DAROWIZNA", "", False)
dodaj("Licencja wygasła", "MP-KOS-030", "A", "UTYLIZACJA", "d", True)
dodaj("Produkt niebezpieczny jak nowy", "MP-KUR-030", "A", "UTYLIZACJA", "a", True)
# Klasa B
dodaj("Kurtka z małą plamą", "MP-KUR-003", "B", S, "", False, zabrudzenie=1, naprawa="PLAMA")
dodaj("Sukienka bez metki", "MP-SUK-007", "B", S, "", False, metki=0)
dodaj("Jeansy z lekkimi śladami", "MP-JEA-003", "B", S, "", False, slady_noszenia=1, naprawa="PRANIE")
dodaj("Sneakersy raz założone", "MP-SNE-006", "B", S, "", False, slady_noszenia=2, naprawa="PRANIE")
dodaj("Sweter bez metki, poprzedni sezon", "MP-SWE-028", "B", "OUTLET", "", False, metki=0)
dodaj("Kurtka z drobnym zaciągnięciem", "MP-KUR-006", "B", S, "", False, uszkodzenie=1, naprawa="SZYCIE")
dodaj("Torebka z lekką rysą", "MP-TOR-006", "B", S, "", True, uszkodzenie=1)
dodaj("Niebezpieczna i bez metki", "MP-KUR-030", "B", "UTYLIZACJA", "a", True, metki=0)
# Klasa C
dodaj("Kurtka z dużą plamą", "MP-KUR-007", "C", S, "", False, zabrudzenie=2, naprawa="PLAMA")
dodaj("Jeansy z rozprutym szwem", "MP-JEA-007", "C", S, "", False, uszkodzenie=2, naprawa="SZYCIE")
dodaj("Kurtka z zepsutym zamkiem", "MP-KUR-009", "C", S, "", False, uszkodzenie=2, naprawa="ZAMEK")
dodaj("Sweter o zapachu dymu", "MP-SWE-008", "C", S, "", False, zapach=1, naprawa="PRANIE")
dodaj("Tani T-shirt z rozpruciem: naprawa ze stratą, ale zniszczyć nie wolno", "MP-KOS-001", "C", "PONOWNE_UZYCIE|DAROWIZNA|OUTLET", "", False, uszkodzenie=2, naprawa="SZYCIE")
dodaj("Plama nie do usunięcia, klasa C", "MP-SUK-009", "C", "OUTLET", "f", True, zabrudzenie=2, naprawa="NIENAPRAWIALNE")
dodaj("Licencja wygasła, ślady noszenia", "MP-KOS-030", "C", "UTYLIZACJA", "d", True, slady_noszenia=3, naprawa="PRANIE")
dodaj("Wada fabryczna, da się naprawić", "MP-JEA-009", "C", S, "", False, uszkodzenie=2, wada_fabryczna=1, naprawa="SZYCIE")
# Klasa D
dodaj("Kurtka z rozdarciem nie do naprawy", "MP-KUR-010", "D", "UTYLIZACJA", "f", True, uszkodzenie=3, naprawa="NIENAPRAWIALNE")
dodaj("Kurtka z rozdarciem do zszycia", "MP-KUR-011", "D", "PONOWNE_UZYCIE", "", False, uszkodzenie=3, naprawa="SZYCIE")
dodaj("Trwałe zabrudzenie farbą", "MP-JEA-010", "D", "UTYLIZACJA", "f", True, zabrudzenie=3, naprawa="NIENAPRAWIALNE")
dodaj("Bielizna z naruszoną plombą", "MP-BIE-003", "D", "UTYLIZACJA", "f", True, higiena_naruszona=1, naprawa="NIENAPRAWIALNE")
dodaj("Wada fabryczna nie do naprawy", "MP-SNE-009", "D", "UTYLIZACJA", "g", True, uszkodzenie=3, wada_fabryczna=1, naprawa="NIENAPRAWIALNE")
dodaj("Wada fabryczna do naprawy", "MP-SWE-010", "D", "PONOWNE_UZYCIE", "", False, uszkodzenie=3, wada_fabryczna=1, naprawa="SZYCIE")
dodaj("Odesłano podróbkę", "MP-SNE-010", "D", "UTYLIZACJA", "c", True, podrobka=1)
dodaj("Torebka z pękniętym okuciem", "MP-TOR-008", "D", "UTYLIZACJA", "f", True, uszkodzenie=3, naprawa="NIENAPRAWIALNE")
dodaj("Torebka zniszczona, ale naprawialna", "MP-TOR-009", "D", "PONOWNE_UZYCIE", "", True, uszkodzenie=3, naprawa="SZYCIE")
dodaj("Niebezpieczna i rozdarta nie do naprawy", "MP-KUR-030", "D", "UTYLIZACJA", "af", True, uszkodzenie=3, naprawa="NIENAPRAWIALNE")
# Granice klas i zbiegi cech
dodaj("Brak metki i zapach: liczy się gorsza cecha", "MP-SUK-010", "C", S, "", False, metki=0, zapach=1, naprawa="PRANIE")
dodaj("Lekkie ślady i poważne uszkodzenie", "MP-KUR-012", "D", "PONOWNE_UZYCIE", "", False, slady_noszenia=1, uszkodzenie=3, naprawa="ZAMEK")
dodaj("Naruszona higiena, ale naprawialna", "MP-BIE-004", "D", "PONOWNE_UZYCIE", "", False, higiena_naruszona=1, naprawa="PRANIE")
dodaj("Wygasła licencja i rozdarcie nie do naprawy", "MP-KOS-030", "D", "UTYLIZACJA", "df", True, uszkodzenie=3, naprawa="NIENAPRAWIALNE")

if __name__ == "__main__":
    cel = Path(__file__).with_name("zbior_walidacyjny.json")
    cel.write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Zapisano {len(P)} przypadków.")
