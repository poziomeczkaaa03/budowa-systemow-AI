"""Raport o wycofanych produktach w układzie załącznika I do rozporządzenia (UE) 2026/2."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from . import konfiguracja
from .bezpieczenstwo import BladBiznesowy

# Dział CN (2 cyfry), chyba że załącznik II wymaga 4 cyfr: tu dotyczy to 4202 i 4203.
CZTEROCYFROWE = {"4202", "4203"}
OPISY_CN = {
    "4202": "Walizki, torebki i podobne",
    "61": "Odzież i dodatki, z dzianin",
    "62": "Odzież i dodatki, inne niż z dzianin",
    "64": "Obuwie",
}
_CZCIONKI = konfiguracja.KATALOG_ZASOBOW / "czcionki"


def zestawienie(b: sqlite3.Connection, rok: int) -> list[dict]:
    grupy: dict[tuple[str, str], dict] = {}
    odzysk = ("ponowne_uzycie_pct", "recykling_pct", "inny_odzysk_pct", "unieszkodliwienie_pct", "nieznane_pct")
    for w in b.execute("SELECT * FROM rejestr_wycofan WHERE substr(data, 1, 4) = ?", (str(rok),)):
        kategoria = w["kod_cn"] if w["kod_cn"] in CZTEROCYFROWE else w["kod_cn"][:2]
        g = grupy.setdefault((kategoria, w["powod"]), {"kod_cn": kategoria, "opis": OPISY_CN[kategoria], "powod": w["powod"],
                                                      "sztuk": 0, "waga_kg": 0.0, **{o: 0.0 for o in odzysk}})
        g["sztuk"] += w["sztuk"]
        g["waga_kg"] += w["waga_kg"]
        for o in odzysk:  # procenty liczy się od wagi
            g[o] += w[o] * w["waga_kg"]
    wynik = []
    for g in sorted(grupy.values(), key=lambda x: (x["kod_cn"], x["powod"])):
        for o in odzysk:
            g[o] = round(g[o] / g["waga_kg"])
        g["zniszczenie_pct"] = g["recykling_pct"] + g["inny_odzysk_pct"] + g["unieszkodliwienie_pct"]
        g["waga_kg"] = round(g["waga_kg"])
        wynik.append(g)
    if not wynik:
        raise BladBiznesowy(f"Brak wycofanych produktów w rejestrze za rok {rok}.")
    return wynik


def zapisz_csv(wiersze: list[dict], rok: int) -> Path:
    konfiguracja.KATALOG_WYJSCIA.mkdir(parents=True, exist_ok=True)
    sciezka = konfiguracja.KATALOG_WYJSCIA / f"raport_espr_{rok}.csv"
    with open(sciezka, "w", newline="", encoding="utf-8-sig") as plik:
        zapis = csv.DictWriter(plik, fieldnames=list(wiersze[0]), delimiter=";")
        zapis.writeheader()
        zapis.writerows(wiersze)
    return sciezka


def zapisz_pdf(wiersze: list[dict], rok: int) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    for nazwa, plik in (("DejaVu", "DejaVuSans.ttf"), ("DejaVu-B", "DejaVuSans-Bold.ttf")):
        if nazwa not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(nazwa, str(_CZCIONKI / plik)))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-B", italic="DejaVu", boldItalic="DejaVu-B")
    zwykly = ParagraphStyle("z", fontName="DejaVu", fontSize=8, leading=11)
    komorka = ParagraphStyle("k", parent=zwykly, fontSize=7, leading=9)
    naglowek = ParagraphStyle("n", parent=komorka, fontName="DejaVu-B", textColor=colors.white)
    tytul = ParagraphStyle("t", parent=zwykly, fontName="DejaVu-B", fontSize=13, leading=18)

    konfiguracja.KATALOG_WYJSCIA.mkdir(parents=True, exist_ok=True)
    sciezka = konfiguracja.KATALOG_WYJSCIA / f"raport_espr_{rok}.pdf"
    kolumny = [("kod_cn", "Kod CN", 14), ("opis", "Opis", 45), ("sztuk", "Sztuk", 15), ("waga_kg", "Waga (kg)", 17),
               ("powod", "Powód wycofania", 45), ("ponowne_uzycie_pct", "Ponowne użycie %", 22), ("recykling_pct", "Recykling %", 21),
               ("inny_odzysk_pct", "Inny odzysk %", 19), ("unieszkodliwienie_pct", "Unieszk. %", 20),
               ("zniszczenie_pct", "Zniszczenie razem %", 24), ("nieznane_pct", "Nieznane %", 21)]
    tabela = Table(
        [[Paragraph(n, naglowek) for _, n, _ in kolumny]]
        + [[Paragraph(str(w[k]), komorka) for k, _, _ in kolumny] for w in wiersze],
        colWidths=[s * mm for _, _, s in kolumny], repeatRows=1,
    )
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#22304F")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9CED8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    koniec = min(konfiguracja.DATA_ODNIESIENIA.isoformat(), f"{rok}-12-31")
    SimpleDocTemplate(str(sciezka), pagesize=landscape(A4), leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm,
                      bottomMargin=15 * mm, title=f"Wycofane produkty {rok}", author="Modna Pętla S.A.").build([
        Paragraph(f"Informacja o wycofanych niesprzedanych produktach, {rok}", tytul),
        Paragraph("PROJEKT DO AKCEPTACJI COMPLIANCE. Dane syntetyczne, podmiot fikcyjny.", zwykly), Spacer(1, 4 * mm),
        Paragraph(f"Podmiot: Modna Pętla S.A. Identyfikator EUID: do uzupełnienia. Ujawnienie: samodzielne. Okres: {rok}-01-01 do {koniec}. Waga bez opakowań.", zwykly),
        Spacer(1, 4 * mm), tabela, Spacer(1, 5 * mm),
        Paragraph("<b>Działania podjęte:</b> klasyfikacja stanu zwrotów, naprawy, outlet, oferty darowizn dla organizacji społecznych.", zwykly),
        Paragraph("<b>Działania planowane:</b> rozszerzenie napraw krawieckich, lepsze tabele rozmiarów, stałe umowy darowizn.", zwykly),
        Spacer(1, 3 * mm),
        Paragraph("Układ według załącznika I do rozporządzenia wykonawczego (UE) 2026/2. Zniszczenie to suma recyklingu, innego odzysku "
                  "i unieszkodliwienia. Procenty liczone od wagi, "
                  "liczby zaokrąglone do całości.", zwykly),
    ])
    return sciezka
