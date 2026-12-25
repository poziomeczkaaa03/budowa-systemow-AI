"""Rysuje wykresy i schematy do raportu: python dokumenty/zrodla/wykresy.py"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

PROJEKT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJEKT))
from modna_petla import baza, logika  # noqa: E402

CEL = PROJEKT / "dokumenty" / "wykresy"
W = json.loads((PROJEKT / "ekonomia" / "wyniki.json").read_text(encoding="utf-8"))
NIEBIESKI, POMARANCZ, ZIELONY, GRANAT = "#257de0", "#f47230", "#00b894", "#22304F"
TEKST, SZARY, SIATKA = "#191919", "#666666", "#E3E5EA"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "text.color": TEKST, "axes.labelcolor": SZARY, "xtick.color": SZARY,
                     "ytick.color": SZARY, "axes.edgecolor": "#B9BDC7", "axes.spines.top": False, "axes.spines.right": False})


def pl(x, miejsca=0):
    return f"{x:,.{miejsca}f}".replace(",", "\u00a0").replace(".", ",").replace("-", "\u2212")


def zapisz(fig, nazwa):
    fig.savefig(CEL / f"{nazwa}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def marza_grup():
    grupy = [(k, g) for k, g in W["proba"]["grupy"].items() if not k.startswith("D")]
    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    for i, (_, g) in enumerate(grupy):
        for przes, klucz, kolor in ((-0.2, "obecna", NIEBIESKI), (0.2, "agent", POMARANCZ)):
            ax.bar(i + przes, g[klucz], 0.37, color=kolor)
            ax.text(i + przes, g[klucz] + 1.2, pl(g[klucz], 1), ha="center", fontsize=9)
    ax.set_xticks(range(len(grupy)), [f"klasa {k[0]}\n{k[3:].replace(' sezon', '')}" for k, _ in grupy])
    ax.set_ylabel("zł na zwrot")
    ax.set_ylim(0, 88)
    ax.yaxis.grid(True, color=SIATKA)
    ax.set_axisbelow(True)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=NIEBIESKI), plt.Rectangle((0, 0), 1, 1, color=POMARANCZ)],
              labels=["Polityka obecna", "Rekomendacja silnika"], frameon=False, loc="upper right", ncols=2)
    zapisz(fig, "marza_grup")


def krzywa_outletu():
    with baza.odczyt() as b:
        z = logika.pobierz_zwrot(b, "ZW-2026-00002")
        w = logika.porownaj_sciezki(b, z, "A", logika.parametry(b))
    v = w["outlet"]["warianty"]
    pelna = next(s["marza"] for s in w["sciezki"] if s["sciezka"] == "PELNA_CENA")
    x, y = [i["rabat_pct"] for i in v], [i["oczekiwana_marza"] for i in v]
    fig, ax = plt.subplots(figsize=(7.4, 2.9))
    ax.plot(x, y, color=NIEBIESKI, lw=2, marker="o", ms=6)
    ax.axhline(pelna, color=SZARY, lw=1, ls=(0, (4, 3)))
    ax.text(min(x), pelna - 1.0, f"pełna cena: {pl(pelna, 1)} zł", va="top", ha="left", color=SZARY)
    n = max(range(len(y)), key=y.__getitem__)
    ax.plot(x[n], y[n], "o", color=POMARANCZ, ms=10)
    ax.text(x[n], y[n] + 1.5, f"rabat {x[n]}%: {pl(y[n], 1)} zł", ha="center", weight="bold")
    ax.set_xlabel("rabat w outlecie (%)")
    ax.set_ylabel("oczekiwana marża (zł)")
    ax.set_xticks(x)
    ax.set_ylim(min(y + [pelna]) - 6, max(y) + 6)
    ax.yaxis.grid(True, color=SIATKA)
    zapisz(fig, "krzywa_outletu")


def przeplywy():
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    for (nazwa, s), kolor in zip(W["scenariusze"].items(), (NIEBIESKI, POMARANCZ, ZIELONY)):
        y, suma = [], 0
        for c in s["przeplywy"]:
            suma += c
            y.append(suma / 1000)
        ax.plot(range(4), y, color=kolor, lw=2, marker="o", ms=6)
        ax.text(3.06, y[-1], f"{nazwa}\n{pl(y[-1])} tys. zł", va="center")
    ax.axhline(0, color="#8A8F9C", lw=1)
    ax.set_xticks(range(4), ["start", "rok 1", "rok 2", "rok 3"])
    ax.set_xlim(-0.1, 3.75)
    ax.set_ylabel("tys. zł, narastająco")
    ax.yaxis.grid(True, color=SIATKA)
    ax.yaxis.set_major_formatter(lambda v, _: pl(v))
    zapisz(fig, "przeplywy")


def tornado():
    w = W["wrazliwosc"][::-1]
    baza_npv = W["bazowy"]["npv"] / 1000
    fig, ax = plt.subplots(figsize=(7.4, 3.5))
    for i, x in enumerate(w):
        zle, dobrze = x["npv_gorzej"] / 1000, x["npv_lepiej"] / 1000
        ax.barh(i, zle - baza_npv, left=baza_npv, height=0.6, color=NIEBIESKI)
        ax.barh(i, dobrze - baza_npv, left=baza_npv, height=0.6, color=POMARANCZ)
        ax.text(zle - 18, i, pl(zle), ha="right", va="center", fontsize=9)
        ax.text(dobrze + 18, i, pl(dobrze), ha="left", va="center", fontsize=9)
    ax.set_yticks(range(len(w)), [x["czynnik"] for x in w], color=TEKST)
    ax.axvline(baza_npv, color=TEKST, lw=1)
    ax.set_xlim(-220, 1650)
    ax.set_xlabel(f"NPV w tys. zł (wariant bazowy: {pl(baza_npv)})")
    ax.xaxis.set_major_formatter(lambda v, _: pl(v))
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=NIEBIESKI), plt.Rectangle((0, 0), 1, 1, color=POMARANCZ)],
              labels=["wartość gorsza", "wartość lepsza"], frameon=False, loc="lower right")
    zapisz(fig, "tornado")


def schemat(nazwa, rozmiar, pola, strzalki, granice=(10, 6)):
    fig, ax = plt.subplots(figsize=rozmiar)
    ax.set_xlim(0, granice[0])
    ax.set_ylim(0.75, granice[1])
    ax.axis("off")
    for x, y, szer, wys, tytul, opis, wyrozniony in pola:
        ax.add_patch(FancyBboxPatch((x, y), szer, wys, boxstyle="round,pad=0,rounding_size=0.12", lw=1.2,
                                    edgecolor=GRANAT, facecolor=GRANAT if wyrozniony else "#F1F4FA"))
        kolor = "white" if wyrozniony else TEKST
        ax.text(x + szer / 2, y + wys - 0.33, tytul, ha="center", va="center", weight="bold", fontsize=9.5, color=kolor)
        ax.text(x + szer / 2, y + (wys - 0.5) / 2, opis, ha="center", va="center", fontsize=8.2, color=kolor, linespacing=1.35)
    for (x1, y1), (x2, y2), podpis, (px, py) in strzalki:
        ax.annotate("", (x2, y2), (x1, y1), arrowprops={"arrowstyle": "<|-|>" if podpis.startswith("↔") else "-|>", "color": POMARANCZ, "lw": 1.6, "shrinkA": 2, "shrinkB": 2})
        ax.text(px, py, podpis.lstrip("↔"), ha="center", va="center", fontsize=8, color=SZARY)
    zapisz(fig, nazwa)


marza_grup()
krzywa_outletu()
przeplywy()
tornado()
schemat("architektura", (7.6, 4.0), [
    (0.1, 3.9, 2.3, 1.9, "Kierownik zwrotów", "zadaje pytania\nzatwierdza lub odrzuca", False),
    (3.75, 3.9, 2.5, 1.9, "Claude Desktop", "klient MCP i model\nwybiera narzędzia\nwyjaśnia wynik", False),
    (7.5, 3.9, 2.4, 1.9, "Serwer MCP (Python)", "7 narzędzi, 6 zasobów\n4 prompty\nwalidacja i limity", True),
    (7.5, 0.9, 2.4, 1.9, "Silnik reguł i marży", "klasa stanu, popyt\nmarża ścieżek\nwyjątki ESPR", True),
    (3.75, 0.9, 2.5, 1.9, "SQLite", "zwroty, produkty\nhistoria outletu\ndziennik audytu", False),
    (0.1, 0.9, 2.3, 1.9, "Skrypt akceptacji", "poza zasięgiem modelu\nutylizacja: dwie osoby", False),
], [((2.4, 4.85), (3.75, 4.85), "↔rozmowa", (3.07, 5.1)), ((6.25, 4.85), (7.5, 4.85), "↔MCP, stdio", (6.87, 5.1)),
    ((8.7, 3.9), (8.7, 2.8), "↔", (8.7, 3.3)), ((7.5, 1.85), (6.25, 1.85), "↔SQL", (6.87, 2.1)),
    ((1.25, 3.9), (1.25, 2.8), "decyzja", (1.75, 3.35)), ((2.4, 1.85), (3.75, 1.85), "zapis", (3.07, 2.1))])
schemat("chmura", (7.6, 4.0), [
    (0.1, 3.9, 2.3, 1.9, "Aplikacja kierownika", "logowanie firmowe\nekran akceptacji", False),
    (3.75, 3.9, 2.5, 1.9, "Orkiestrator agenta", "klient MCP\nbudżet tokenów\npowtórzenia i limity czasu", True),
    (7.5, 3.9, 2.4, 1.9, "Model Claude", "umowa powierzenia\nregion do potwierdzenia\nbez danych osobowych", False),
    (3.75, 0.9, 2.5, 1.9, "Serwer MCP", "kontenery, HTTPS\nOAuth 2.1, role\nmin. 2 instancje", True),
    (7.5, 0.9, 2.4, 1.9, "PostgreSQL w UE", "kopie i szyfrowanie\ndziennik audytu\nbez możliwości edycji", False),
    (0.1, 0.9, 2.3, 1.9, "System magazynowy", "oględziny i dyspozycje\nprzez kolejkę zdarzeń", False),
], [((2.4, 4.85), (3.75, 4.85), "↔HTTPS", (3.07, 5.1)), ((6.25, 4.85), (7.5, 4.85), "↔API", (6.87, 5.1)),
    ((5, 3.9), (5, 2.8), "↔Streamable HTTP", (5.95, 3.35)), ((6.25, 1.85), (7.5, 1.85), "↔SQL", (6.87, 2.1)),
    ((2.4, 1.85), (3.75, 1.85), "↔kolejka", (3.07, 2.1))])
