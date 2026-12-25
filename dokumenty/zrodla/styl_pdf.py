"""Wspólny wygląd dokumentów PDF."""

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, ListFlowable, ListItem, PageBreak, PageTemplate, Paragraph,
                                Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

PROJEKT = Path(__file__).resolve().parents[2]
GRANAT, POMARANCZ = colors.HexColor("#22304F"), colors.HexColor("#C4501B")
_arial = Path("/System/Library/Fonts/Supplemental")
_dejavu = PROJEKT / "dane" / "zasoby" / "czcionki"
if (_arial / "Arial.ttf").exists():
    _pliki = (_arial / "Arial.ttf", _arial / "Arial Bold.ttf")
else:
    _pliki = (_dejavu / "DejaVuSans.ttf", _dejavu / "DejaVuSans-Bold.ttf")
pdfmetrics.registerFont(TTFont("Tekst", str(_pliki[0])))
pdfmetrics.registerFont(TTFont("Tekst-B", str(_pliki[1])))
pdfmetrics.registerFont(TTFont("Kod", str(_dejavu / "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("Tekst", normal="Tekst", bold="Tekst-B", italic="Tekst", boldItalic="Tekst-B")

_p = ParagraphStyle("p", fontName="Tekst", fontSize=10, leading=14.2, spaceAfter=6, alignment=TA_LEFT)
STYLE = {
    "p": _p,
    "h1": ParagraphStyle("h1", parent=_p, fontName="Tekst-B", fontSize=16, leading=20, spaceBefore=14, spaceAfter=8, textColor=GRANAT, keepWithNext=1),
    "h2": ParagraphStyle("h2", parent=_p, fontName="Tekst-B", fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4, textColor=GRANAT, keepWithNext=1),
    "k": ParagraphStyle("k", parent=_p, fontSize=8.5, leading=11, spaceAfter=0),
    "kn": ParagraphStyle("kn", parent=_p, fontName="Tekst-B", fontSize=8.5, leading=11, spaceAfter=0, textColor=colors.white),
    "podpis": ParagraphStyle("podpis", parent=_p, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"), spaceAfter=10),
    "tytul": ParagraphStyle("tytul", parent=_p, fontName="Tekst-B", fontSize=27, leading=33, textColor=GRANAT, spaceAfter=10),
    "podtytul": ParagraphStyle("podtytul", parent=_p, fontSize=13, leading=18, spaceAfter=16),
    "kod": ParagraphStyle("kod", parent=_p, fontName="Kod", fontSize=7.6, leading=10.5, backColor=colors.HexColor("#F1F4FA"), borderPadding=6, spaceBefore=6, spaceAfter=12),
}
STYLE["h1n"] = ParagraphStyle("h1n", parent=STYLE["h1"])  # nagłówek poza spisem treści


def _twarde(tekst):
    """Nie zostawia jednoliterowych słów na końcu wiersza ani „r.” na początku."""
    tekst = re.sub(r"(?<![\w<&/])([aiouwzAIOUWZ]) (?=\S)", "\\1\u00a0", tekst)
    return re.sub(r"(\d) (r\.|zł|tys\.|mln|lat|dni)", "\\1\u00a0\\2", tekst)


def p(tekst, styl="p"):
    return Paragraph(_twarde(tekst), STYLE[styl])


def h1(tekst):
    return p(tekst, "h1")


def h2(tekst):
    return p(tekst, "h2")


def lista(*pozycje, numery=False):
    return ListFlowable([ListItem(Paragraph(_twarde(t), ParagraphStyle("li", parent=_p, spaceAfter=3)), leftIndent=16) for t in pozycje],
                        bulletType="1" if numery else "bullet", bulletFontName="Tekst", bulletFontSize=9 if numery else 7, start=None if numery else "●",
                        leftIndent=16, spaceAfter=8)


def tabela(naglowki, wiersze, szer, do_prawej=(), tla=None):
    dane = [[p(str(n), "kn") for n in naglowki]] + [[p(str(k), "k") for k in w] for w in wiersze]
    for w in dane[1:]:
        for i in do_prawej:
            w[i] = Paragraph(w[i].text, ParagraphStyle("kr", parent=STYLE["k"], alignment=2))
    for i in do_prawej:
        dane[0][i] = Paragraph(str(naglowki[i]), ParagraphStyle("knr", parent=STYLE["kn"], alignment=2))
    t = Table(dane, colWidths=[s * mm for s in szer], repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GRANAT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#CDD2DC")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ] + ([("NOSPLIT", (0, 0), (-1, -1))] if len(wiersze) <= 13 else []) + [("BACKGROUND", (k, w + 1), (k, w + 1), colors.HexColor(b)) for (w, k), b in (tla or {}).items()]))
    return [t, Spacer(1, 9)]


def obraz(nazwa, podpis, szer=170):
    sciezka = PROJEKT / "dokumenty" / "wykresy" / f"{nazwa}.png"
    w, h = ImageReader(str(sciezka)).getSize()
    # Jedna komórka tabeli trzyma obraz, podpis i poprzedzający nagłówek na tej samej stronie.
    t = Table([[[Image(str(sciezka), width=szer * mm, height=szer * mm * h / w, hAlign="LEFT"), Spacer(1, 3), p(podpis, "podpis")]]], colWidths=[170 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return t


def kod(tekst):
    return Preformatted(tekst.strip("\n"), STYLE["kod"])


class Dokument(BaseDocTemplate):
    def __init__(self, plik, tytul, stopka):
        super().__init__(str(plik), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm, title=tytul, author="Zespół projektowy, SGH 224390", lang="pl")
        self.stopka = stopka
        self.addPageTemplates(PageTemplate("s", Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f", leftPadding=0, rightPadding=0), onPage=self._stopka))

    def multiBuild(self, tresc, **k):
        """Nagłówek przechodzi na nową stronę, gdy pod nim zostałoby mniej niż 40 mm."""
        wynik = []
        for f in tresc:
            if isinstance(f, Paragraph) and f.style.name in ("h1", "h2") and not (wynik and isinstance(wynik[-1], Paragraph) and wynik[-1].style.name == "h1"):
                wynik.append(CondPageBreak(40 * mm))
            wynik.append(f)
        super().multiBuild(wynik, **k)

    def _stopka(self, c, _):
        c.setFont("Tekst", 8)
        c.setFillColor(colors.HexColor("#555555"))
        c.drawString(20 * mm, 11 * mm, self.stopka)
        c.drawRightString(190 * mm, 11 * mm, str(c.getPageNumber()))

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "h1":
            klucz = f"r{self.seq.nextf('r')}"
            self.canv.bookmarkPage(klucz)
            self.canv.addOutlineEntry(f.getPlainText(), klucz, 0)
            self.notify("TOCEntry", (0, f.getPlainText(), self.page, klucz))


def spis():
    s = TableOfContents()
    s.levelStyles = [ParagraphStyle("s", parent=_p, spaceAfter=2)]
    return s


def pl(x, miejsca=0):
    return f"{x:,.{miejsca}f}".replace(",", "\u00a0").replace(".", ",").replace("-", "\u2212")
