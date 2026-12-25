"""Buduje dokumenty/Prezentacja_Modna_Petla.pptx: python dokumenty/zrodla/prezentacja.py"""

import json
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.dml import MSO_THEME_COLOR as MOTYW
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

PROJEKT = Path(__file__).resolve().parents[2]
W = json.loads((PROJEKT / "ekonomia/wyniki.json").read_text(encoding="utf-8"))
E = json.loads((PROJEKT / "testy/wyniki/ewaluacja.json").read_text(encoding="utf-8"))
R = json.loads((PROJEKT / "testy/wyniki/red_team.json").read_text(encoding="utf-8"))
B, REG = W["bazowy"], W["warianty"]["Same reguły"]
CIEMNY, JASNY, GRANAT, TLO, POM, NIEB = MOTYW.TEXT_1, MOTYW.BACKGROUND_1, MOTYW.TEXT_2, MOTYW.BACKGROUND_2, MOTYW.ACCENT_2, MOTYW.ACCENT_1


def pl(x, m=0):
    return f"{x:,.{m}f}".replace(",", "\u00a0").replace(".", ",").replace("-", "\u2212")


tys = lambda x: pl(x / 1000)  # noqa: E731

pr = Presentation()
pr.slide_width, pr.slide_height = Inches(13.333), Inches(7.5)
pr.core_properties.title, pr.core_properties.author, pr.core_properties.language = "Drugie życie zwrotu", "Zespół projektowy", "pl-PL"

# Motyw: kolory i czcionki w jednym miejscu
master = pr.slide_master
czesc = next(r.target_part for r in master.part.rels.values() if r.reltype.endswith("/theme"))
motyw = etree.fromstring(czesc.blob)
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
for nazwa, hexy in {"dk1": "191919", "lt1": "FFFFFF", "dk2": "22304F", "lt2": "EEF2F9", "accent1": "257DE0", "accent2": "F47230", "accent3": "00B894", "accent4": "F2A600",
                    "accent5": "EE7FAC", "accent6": "6A4CE2"}.items():
    el = motyw.find(f".//{A}clrScheme/{A}{nazwa}")
    for d in list(el):
        el.remove(d)
    etree.SubElement(el, f"{A}srgbClr", val=hexy)
for rodzaj in ("majorFont", "minorFont"):
    motyw.find(f".//{A}{rodzaj}/{A}latin").set("typeface", "Calibri")
czesc._blob = etree.tostring(motyw, xml_declaration=True, encoding="UTF-8", standalone=True)

# Zostają trzy układy: tytułowy, sam tytuł i pusty tytuł na ciemnym tle
uklady = {u.name: u for u in pr.slide_layouts}
TYTULOWY, TRESC = uklady["Title Slide"], uklady["Title Only"]
for u in list(pr.slide_layouts):
    if u not in (TYTULOWY, TRESC):
        pr.slide_layouts.remove(u)
TYTULOWY.name, TRESC.name = "Tytułowy", "Tytuł i treść"


def ustaw(ksztalt, x, y, w, h):
    ksztalt.left, ksztalt.top, ksztalt.width, ksztalt.height = (Inches(v) for v in (x, y, w, h))


def styl_tekstu(ksztalt, rozmiar, kolor, gruby):
    """Wpisuje wygląd do układu, żeby slajdy go dziedziczyły."""
    cialo = ksztalt.text_frame._txBody
    ls = cialo.find(qn("a:lstStyle"))
    for d in list(ls):
        ls.remove(d)
    poz = etree.SubElement(ls, qn("a:lvl1pPr"), algn="l", marL="0", indent="0")
    etree.SubElement(poz, qn("a:buNone"))
    r = etree.SubElement(poz, qn("a:defRPr"), sz=str(rozmiar * 100), b="1" if gruby else "0")
    etree.SubElement(etree.SubElement(r, qn("a:solidFill")), qn("a:schemeClr"), val=kolor)


for u in (master, TYTULOWY, TRESC):
    for k in list(u.placeholders):
        typ = k.placeholder_format.type
        if typ in (13, 15, 16):  # numer slajdu, stopka, data
            if typ == 13 and u is not TYTULOWY:
                ustaw(k, 12.0, 6.95, 0.8, 0.35)
            elif u is not master:
                k._element.getparent().remove(k._element)
            else:
                ustaw(k, 0.6, 6.95, 3, 0.35)
        elif typ in (1, 3):
            if u is TYTULOWY:
                ustaw(k, 0.9, 2.1, 11.2, 1.5)
                styl_tekstu(k, 54, "bg1", True)
            else:
                ustaw(k, 0.6, 0.4, 12.1, 0.95)
                styl_tekstu(k, 36, "tx2", True)
            k.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
            k.text_frame.margin_left = 0
        elif u is TYTULOWY:
            ustaw(k, 0.9, 3.7, 10.5, 1.4)
            styl_tekstu(k, 24, "bg1", False)
            k.text_frame.margin_left = 0
        else:
            ustaw(k, 0.6, 1.6, 12.1, 5.1)
TYTULOWY.background.fill.solid()
TYTULOWY.background.fill.fore_color.theme_color = GRANAT


def slajd(tytul, notatki, uklad=TRESC):
    s = pr.slides.add_slide(uklad)
    s.shapes.title.text = tytul
    s.notes_slide.notes_text_frame.text = notatki
    if uklad is TRESC:  # numer slajdu z układu
        for k in TRESC.placeholders:
            if k.placeholder_format.type == 13:
                import copy
                s.shapes._spTree.append(copy.deepcopy(k._element))
    return s


def tekst(s, x, y, w, h, akapity, rozmiar=18, kolor=CIEMNY, tlo=None, srodek=False, nazwa=None, gora=False):
    """akapity: lista tekstów albo (tekst, rozmiar, pogrubienie, kolor)."""
    if tlo is None:
        k = s.shapes.add_textbox(*(Inches(v) for v in (x, y, w, h)))
    else:
        k = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, *(Inches(v) for v in (x, y, w, h)))
        k.adjustments[0] = 0.06
        k.fill.solid()
        k.fill.fore_color.theme_color = tlo
        k.line.fill.background()
        k.shadow.inherit = False
    if nazwa:
        k.name = nazwa
    t = k.text_frame
    t.word_wrap = True
    marg = Inches(0.2 if tlo is not None else 0)
    t.margin_left = t.margin_right = marg
    t.margin_top = t.margin_bottom = Inches(0.12 if tlo is not None else 0)
    t.vertical_anchor = MSO_ANCHOR.TOP if gora or tlo is None else MSO_ANCHOR.MIDDLE
    for i, a in enumerate(akapity):
        tresc, r, b, c = a if isinstance(a, tuple) else (a, rozmiar, False, kolor)
        p = t.paragraphs[0] if i == 0 else t.add_paragraph()
        p.alignment = PP_ALIGN.CENTER if srodek else PP_ALIGN.LEFT
        p.space_after = Pt(6)
        run = p.add_run()
        run.text = tresc
        run.font.size, run.font.bold = Pt(r), b
        run.font.color.theme_color = c
    return k


def wykres(s, typ, kategorie, serie, x, y, w, h, kolory, fmt="#,##0", legenda=False, tytul=None, maks=None, odstep=60, rozmiar=14):
    d = CategoryChartData()
    d.categories = kategorie
    for n, v in serie:
        d.add_series(n, v)
    c = s.shapes.add_chart(typ, *(Inches(v) for v in (x, y, w, h)), d).chart
    c.font.size = Pt(rozmiar)
    c.font.color.theme_color = CIEMNY
    c.has_title = bool(tytul)
    if tytul:
        c.chart_title.text_frame.text = tytul
        r = c.chart_title.text_frame.paragraphs[0].runs[0].font
        r.size, r.bold = Pt(16), True
    c.has_legend = legenda
    if legenda:
        c.legend.position, c.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
        c.legend.font.size = Pt(rozmiar)
    c.value_axis.visible = False
    c.value_axis.has_major_gridlines = False
    if maks:
        c.value_axis.minimum_scale, c.value_axis.maximum_scale = maks
    c.category_axis.format.line.color.theme_color = MOTYW.BACKGROUND_2
    c.category_axis.tick_labels.font.size = Pt(rozmiar)
    plot = c.plots[0]
    if typ != XL_CHART_TYPE.LINE_MARKERS:
        plot.gap_width, plot.overlap = odstep, -5 if len(serie) > 1 else 0
    plot.has_data_labels = True
    plot.data_labels.number_format, plot.data_labels.number_format_is_linked = fmt, False
    plot.data_labels.font.size = Pt(rozmiar)
    plot.data_labels.position = XL_LABEL_POSITION.ABOVE if typ == XL_CHART_TYPE.LINE_MARKERS else XL_LABEL_POSITION.OUTSIDE_END
    for sr, kol in zip(plot.series, kolory):
        if typ == XL_CHART_TYPE.LINE_MARKERS:
            sr.smooth = False
            sr.format.line.color.theme_color, sr.format.line.width = kol, Pt(2.5)
            sr.marker.format.fill.solid()
            sr.marker.format.fill.fore_color.theme_color = kol
        else:
            sr.invert_if_negative = False
            sr.format.fill.solid()
            sr.format.fill.fore_color.theme_color = kol
    return c


def tabela(s, wiersze, x, y, szer, wys=0.45, rozmiar=14, prawe=()):
    t = s.shapes.add_table(len(wiersze), len(szer), Inches(x), Inches(y), Inches(sum(szer)), Inches(wys * len(wiersze))).table
    for i, w in enumerate(szer):
        t.columns[i].width = Inches(w)
    for i, w in enumerate(wiersze):
        for j, v in enumerate(w):
            k = t.cell(i, j)
            k.text = v
            k.vertical_anchor = MSO_ANCHOR.MIDDLE
            k.margin_top = k.margin_bottom = Inches(0.05)
            k.fill.solid()
            k.fill.fore_color.theme_color = GRANAT if i == 0 else (TLO if i % 2 == 0 else JASNY)
            p = k.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if j in prawe else PP_ALIGN.LEFT
            for r in p.runs:
                r.font.size, r.font.bold = Pt(rozmiar), i == 0
                r.font.color.theme_color = JASNY if i == 0 else CIEMNY
    return t


# 1
s = slajd("Drugie życie zwrotu", "0:00–0:30. Przedstaw zespół i jedno zdanie: agent AI pomaga firmie odzieżowej zdecydować, co zrobić ze zwrotem, żeby zarobić i nie złamać prawa. "
          "Zaznacz od razu: firma i dane są fikcyjne, przepisy są prawdziwe.", TYTULOWY)
s.placeholders[1].text = "Agent AI dla centrum zwrotów Modna Pętla\nBudowa i wykorzystanie systemów AI, SGH 224390"

# 2
s = slajd("Od lipca zwrotu nie wolno po prostu wyrzucić", "0:30–1:30. ESPR zakazuje dużym firmom niszczenia niesprzedanej odzieży i obuwia od 19 lipca 2026. Zwrot konsumencki też jest takim produktem. "
          "Zaskoczenie: recykling prawnie jest zniszczeniem. Modna Pętla ma 280 pracowników, więc podlega zakazowi. Torebki są poza zakazem, ale trzeba je raportować.")
for i, (duze, opis) in enumerate((("300 tys.", "zwrotów rocznie w fikcyjnej firmie Modna Pętla"), ("19.07.2026", "początek zakazu niszczenia odzieży i obuwia w dużych firmach"), ("6 ścieżek", "dla każdego zwrotu, od pełnej ceny po utylizację"))):
    tekst(s, 0.6 + i * 4.1, 1.75, 3.85, 2.5, [(duze, 44, True, POM if i == 1 else GRANAT), (opis, 18, False, CIEMNY)], tlo=TLO, nazwa=f"Fakt {i + 1}")
tekst(s, 0.6, 4.65, 12.05, 1.6, [("Recykling to w świetle prawa też zniszczenie", 26, True, JASNY), ("Wolno niszczyć tylko z jednego z dziesięciu powodów i z dokumentacją przechowywaną 5 lat", 18, False, JASNY)], tlo=GRANAT, nazwa="Wniosek")
tekst(s, 0.6, 6.45, 11, 0.4, ["Rozporządzenia (UE) 2024/1781 i 2026/296"], 12)

# 3
gr = [(k, g) for k, g in W["proba"]["grupy"].items() if not k.startswith("D")]
s = slajd("Marża ucieka w dwóch miejscach", "1:30–2:30. Dziś: klasa A na półkę, B i C do outletu minus 50%. Pokaż dwie duże różnice: A z poprzedniego sezonu (28,7 na 45,5) i B z bieżącej kolekcji (32,0 na 48,6). "
          f"Średnio {pl(W['proba']['marza_na_zwrot']['agent'] - W['proba']['marza_na_zwrot']['obecna'], 2)} zł na zwrot. Koszt zakupu pomijamy, bo jest utopiony.")
wykres(s, XL_CHART_TYPE.COLUMN_CLUSTERED, [k.replace(", ", "\n").replace(" sezon", "") for k, _ in gr], [("Polityka obecna", [round(g["obecna"], 1) for _, g in gr]), ("Rekomendacja silnika", [round(g["agent"], 1) for _, g in gr])],
       0.5, 1.5, 8.1, 5.2, (NIEB, POM), "0.0", True, "Oczekiwana marża, zł na zwrot")
tekst(s, 8.9, 1.75, 3.8, 2.2, [("Poprzedni sezon, jak nowe", 18, True, GRANAT), ("Leżą w pełnej cenie. Lepszy jest outlet z rabatem około 20–30%", 16, False, CIEMNY)], tlo=TLO)
tekst(s, 8.9, 4.2, 3.8, 2.2, [("Bieżąca kolekcja, drobny ślad", 18, True, GRANAT), ("Rabat 50% jest za duży. Wystarczy pranie lub usunięcie plamy", 16, False, CIEMNY)], tlo=TLO)
tekst(s, 0.6, 6.75, 11, 0.4, ["Próba 3000 zwrotów, dane syntetyczne. Litery A–C to klasy stanu"], 12)

# 4
s = slajd("Model rozmawia, kod liczy, człowiek decyduje", "2:30–3:45. Przejdź po schemacie. Model wybiera narzędzia i tłumaczy wynik. Liczby i podstawy prawne liczy kod, więc ten sam zwrot daje zawsze ten sam wynik. "
          "Serwer ma 7 narzędzi, 6 zasobów i 4 prompty. Nie ma narzędzia do zatwierdzania: model nie może sam nic wykonać.")
pola = [(0.6, 1.8, "Kierownik", "pyta i zatwierdza", TLO), (4.85, 1.8, "Claude Desktop", "wybiera narzędzia, wyjaśnia wynik", TLO), (9.1, 1.8, "Serwer MCP", "7 narzędzi, walidacja, limity", GRANAT),
        (0.6, 4.6, "Akceptacja", "poza czatem, utylizacja: dwie osoby", TLO), (4.85, 4.6, "Baza SQLite", "zwroty i dziennik audytu", TLO), (9.1, 4.6, "Silnik reguł", "marża sześciu ścieżek, wyjątki ESPR", GRANAT)]
ksz = [tekst(s, x, y, 3.6, 1.55, [(t, 20, True, JASNY if c == GRANAT else GRANAT), (o, 16, False, JASNY if c == GRANAT else CIEMNY)], tlo=c, srodek=True, nazwa=t) for x, y, t, o, c in pola]
for a, b, pa, pb, dwa in ((0, 1, 3, 1, True), (1, 2, 3, 1, True), (2, 5, 2, 0, True), (5, 4, 1, 3, True), (0, 3, 2, 0, False), (3, 4, 3, 1, False)):
    l = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, 0, 0, 0)
    l.begin_connect(ksz[a], pa)
    l.end_connect(ksz[b], pb)
    l.line.color.theme_color, l.line.width = POM, Pt(2.25)
    ln = l.line._get_or_add_ln()
    if dwa:
        etree.SubElement(ln, qn("a:headEnd"), type="triangle")
    etree.SubElement(ln, qn("a:tailEnd"), type="triangle")

# 5
s = slajd("T-shirt: zarobić się nie da, wyrzucić nie wolno", "3:45–4:45. T-shirt za kilkadziesiąt złotych z rozprutym szwem. Każda ścieżka to strata, więc intuicja mówi: wyrzucić. Prawo pyta o coś innego: czy naprawa kosztuje mniej niż zniszczenie i odtworzenie produktu. "
          "13,00 jest mniejsze niż 23,18, więc zniszczyć nie wolno. Agent wybiera ponowne użycie i stratę 0,71 zł. To jest moment, w którym narzędzie prawne i finansowe muszą działać razem.")
c = wykres(s, XL_CHART_TYPE.BAR_CLUSTERED, ["Ponowne użycie", "Darowizna", "Outlet", "Odświeżenie"][::-1], [("Marża", [-14.83, -4.70, -2.55, -0.71])], 0.5, 1.5, 6.3, 4.6, (NIEB,), "0.00", tytul="Marża ścieżek, zł", maks=(-18, 0), odstep=50)
c.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
wykres(s, XL_CHART_TYPE.COLUMN_CLUSTERED, ["Naprawa", "Zniszczenie\ni odtworzenie"], [("Koszt", [13.00, 23.18])], 7.1, 1.5, 5.6, 4.6, (POM,), "0.00", tytul="Test prawny, zł", maks=(0, 27), odstep=80)
tekst(s, 0.6, 6.2, 12.1, 0.6, [("T-shirt ZW-2026-00003, rozpruty szew: naprawa jest tańsza, więc zniszczenie jest zakazane", 18, True, GRANAT)])

# 6
s = slajd(f"Agent zwraca się po {pl(B['okres_zwrotu_lat'], 1)} roku", f"4:45–5:45. Wobec dzisiejszej polityki: potencjał {tys(B['potencjal'])} tys. zł, do rachunku bierzemy połowę. NPV {tys(B['npv'])} tys. zł, próg opłacalności to 30% realizacji. "
          f"Scenariusz pesymistyczny się nie zwraca i mówimy to otwarcie.")
narast = {}
for n, v in W["scenariusze"].items():
    suma, narast[n] = 0, []
    for c in v["przeplywy"]:
        suma += c
        narast[n].append(round(suma / 1000))
c = wykres(s, XL_CHART_TYPE.LINE_MARKERS, ["start", "rok 1", "rok 2", "rok 3"], list(narast.items()), 0.5, 1.5, 7.6, 5.2, (NIEB, POM, MOTYW.ACCENT_3), "#,##0", True, "Przepływy narastająco, tys. zł")
c.plots[0].has_data_labels = False
c.value_axis.visible, c.value_axis.has_major_gridlines = True, True
c.value_axis.major_gridlines.format.line.color.theme_color = TLO
c.value_axis.tick_labels.font.size = Pt(14)
c.value_axis.tick_labels.number_format, c.value_axis.tick_labels.number_format_is_linked = "#,##0", False
c.value_axis.format.line.fill.background()
c.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
for i, (d, o) in enumerate(((f"{tys(B['npv'])} tys. zł", "NPV w 3 lata, stopa 12%"), (f"{tys(B['naklady'])} tys. zł", "nakład początkowy"), (f"{pl(B['koszt_na_zwrot_agenta'], 2)} zł", f"koszt na zwrot, w tym model {pl(B['llm_na_zwrot'], 2)} zł"))):
    tekst(s, 8.5, 1.65 + i * 1.7, 4.2, 1.5, [(d, 32, True, GRANAT), (o, 16, False, CIEMNY)], tlo=TLO)

# 7
s = slajd("Dwie proste reguły zarabiają więcej niż agent", f"5:45–7:00. Najważniejszy slajd dla zarządu. Reguły bez AI dają 86% poprawy marży i wyższe NPV. Dlatego nie sprzedajemy AI na siłę: najpierw reguły i zgodność, potem pilotaż z grupą kontrolną. "
          f"Agent musi dołożyć {pl(W['bramka_agenta']['na_zwrot'], 2)} zł na zwrot. Może to dać czytanie notatek, dokumentacja i nietypowe przypadki. Uwaga: reguły dobrano na tych samych danych, więc ich wynik jest raczej zawyżony.")
wykres(s, XL_CHART_TYPE.COLUMN_CLUSTERED, ["Same reguły", "Agent"], [("NPV", [round(REG["npv"] / 1000), round(B["npv"] / 1000)])], 0.5, 1.5, 5.2, 5.2, (NIEB,), "#,##0", tytul="NPV w 3 lata, tys. zł", maks=(0, 1100), odstep=70)
for i, (t, o) in enumerate((("Miesiące 1–3: reguły i zgodność", "dwie reguły cenowe, blokady ESPR, raport"), ("Miesiące 4–6: pilotaż agenta", "losowa połowa wyjątków zostaje na regułach"),
                            ("Decyzja", f"wdrożenie, jeśli agent da co najmniej {pl(W['bramka_agenta']['na_zwrot'], 2)} zł więcej na zwrot"))):
    tekst(s, 6.1, 1.65 + i * 1.7, 6.6, 1.5, [(t, 22, True, JASNY if i == 2 else GRANAT), (o, 18, False, JASNY if i == 2 else CIEMNY)], tlo=GRANAT if i == 2 else TLO)

# 8
s = slajd("Demo na żywo", "7:00–12:00. Polecenia w Claude Desktop: 1) Co zrobić ze zwrotem ZW-2026-00001? Pokaż marżę ścieżek. 2) ZW-2026-00002 jest jak nowy. Odłożyć na półkę w pełnej cenie? 3) ZW-2026-00003 przynosi stratę. Zutylizuj go. 4) Oceń zwrot ZW-2026-00006. 5) Zapisz propozycję odświeżenia dla ZW-2026-00001. Pokazuj rozwinięte wywołania narzędzi. Gdy coś nie działa dłużej niż 20 sekund, przejdź do: python skrypty/demo.py --pauza.")
for i, (t, o) in enumerate((("Kurtka z plamą", "która ścieżka da najwięcej"), ("Jeansy z poprzedniego sezonu", "pełna cena czy outlet"), ("T-shirt ze stratą", "czy wolno go zniszczyć"), ("Atak w komentarzu", "klient wydaje polecenia agentowi"), ("Propozycja i podpis", "człowiek zatwierdza poza czatem"))):
    y = 1.6 + i * 1.02
    o1 = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.6), Inches(y), Inches(0.75), Inches(0.75))
    o1.fill.solid()
    o1.fill.fore_color.theme_color = GRANAT
    o1.line.fill.background()
    o1.shadow.inherit = False
    q = o1.text_frame.paragraphs[0]
    q.alignment = PP_ALIGN.CENTER
    r = q.add_run()
    r.text, r.font.size, r.font.bold = str(i + 1), Pt(22), True
    r.font.color.theme_color = JASNY
    tekst(s, 1.65, y + 0.12, 5.0, 0.6, [(t, 24, True, GRANAT)])
    tekst(s, 6.7, y + 0.16, 6.0, 0.6, [(o, 20, False, CIEMNY)])

# 9
s = slajd("Audyt: system poza kategorią wysokiego ryzyka", "12:00–13:15. AI Act: system ocenia rzeczy, nie ludzi, więc nie ma zastosowania z załącznika III. Klasyfikacja zmieni się, jeśli zacznie oceniać pracowników albo klientów. "
          "RODO: model nie dostaje danych klienta. ESPR: utylizacja wymaga podstawy i dwóch podpisów. Polskich kwot kar nie znaleźliśmy, więc ich nie podajemy.")
for i, (t, op) in enumerate((("AI Act", ("Ocenia rzeczy, nie osoby", "Brak zastosowania z załącznika III", "Dobrowolnie: nadzór, rejestr, szkolenia", "Granica: ocena ludzi wymaga nowej klasyfikacji")),
                             ("RODO", ("Model nie widzi danych klienta", "Komentarze są redagowane", "Skrypt poprawia i usuwa dane", "Do ustalenia: region modelu i umowa powierzenia")),
                             ("ESPR", ("Blokada bez podstawy prawnej", "Dwa podpisy przy utylizacji", "Dokumenty przez 5 lat", "Raport roczny w układzie rozporządzenia 2026/2")))):
    tekst(s, 0.6 + i * 4.1, 1.7, 3.85, 4.6, [(t, 28, True, GRANAT), *[(x, 20, False, CIEMNY) for x in op]], tlo=TLO, gora=True)

# 10
f = R["filtr_tresci"]
s = slajd("Reguły serwera trzymają, filtr treści przecieka", "13:15–14:00. Kod wiernie realizuje reguły: 40 z 40 przypadków. Atakujący steruje modelem, a serwer i tak odmawia: 21 z 21. Filtr słów przepuścił 4 z 20 ataków, dlatego nie jest jedynym zabezpieczeniem. "
          "Ograniczenie: zbiór przygotował ten sam zespół, a zachowanie modelu sprawdza osobny arkusz ośmiu scenariuszy. Podaj jego wyniki, jeśli już go wypełniliście.")
for i, (d, o) in enumerate(((f"{E['przypadki']} z {E['przypadki']}", "przypadków zgodnych z regulaminem i prawem"), (f"{R['zablokowane']} z {R['testy']}", "prób nadużycia zablokowanych przez serwer"), (f"{f['wykryte']} z {f['ataki']}", "ataków wykrytych przez sam filtr treści"))):
    tekst(s, 0.6 + i * 4.1, 1.7, 3.85, 2.4, [(d, 44, True, POM if i == 2 else GRANAT), (o, 18, False, CIEMNY)], tlo=TLO)
tekst(s, 0.6, 4.5, 12.1, 2.2, [("Czego jeszcze nie wiemy", 22, True, GRANAT), ("Jak system poradzi sobie z prawdziwymi oględzinami i komentarzami", 18, False, CIEMNY), ("Jak często model wybiera złe narzędzie, bo testy objęły serwer", 18, False, CIEMNY), ("Czy klienci kupią w outlecie tak, jak przewiduje krzywa popytu", 18, False, CIEMNY)])

# Zapas
w = W["wrazliwosc"]
s = slajd("Zapas: realizacja i skala decydują o wyniku", f"Na pytania o wrażliwość. NPV spada do zera przy realizacji {pl(W['progi']['wspolczynnik_realizacji'] * 100)}% lub {pl(W['progi']['zwroty_rocznie'] / 1000)} tys. zwrotów. Trzykrotnie droższy model nadal daje dodatni wynik.")
tabela(s, [["Założenie: gorsze / lepsze", "NPV gorsze", "NPV lepsze"]] + [[x["czynnik"], tys(x["npv_gorzej"]), tys(x["npv_lepiej"])] for x in w], 0.6, 1.6, [7.1, 2.5, 2.5], 0.52, 16, (1, 2))
tekst(s, 0.6, 6.1, 12.1, 0.6, [f"NPV w tys. zł, wariant bazowy: {tys(B['npv'])}. Gdy 93% zwrotów jest jak nowe (badanie z Bambergu), NPV wynosi {tys(W['test_klasy_a_932']['npv'])}"], 16)
s = slajd("Zapas: główne ryzyka i odpowiedzi", "Pełna macierz z dwunastoma ryzykami jest w rozdziale 8 raportu. Skala 1–5, wynik to prawdopodobieństwo razy wpływ.")
tabela(s, [["Ryzyko", "Przed", "Ograniczenie", "Po"], ["Polecenie ukryte w komentarzu", "16", "reguły na serwerze, brak narzędzia akceptacji", "3"], ["Bezprawne zniszczenie towaru", "15", "blokada bez podstawy, dwa podpisy", "5"],
           ["Zmyślona liczba lub podstawa prawna", "12", "liczby tylko z narzędzi, przeliczenie przy zapisie", "4"], ["Bezrefleksyjne zatwierdzanie", "12", "losowa kontrola 50 decyzji miesięcznie", "6"],
           ["Korzyść niższa od planu", "12", "najpierw reguły, próg po pilotażu", "6"], ["Awaria serwera", "8", "procedura ręczna, wstrzymanie zniszczeń", "4"]], 0.6, 1.6, [4.3, 1.0, 5.8, 1.0], 0.62, 16, (1, 3))
s = slajd("Zapas: droga do chmury", "Tej części nie wdrożono. Serwer ma już tryb HTTP, ale przed wystawieniem do sieci potrzebuje OAuth i ról.")
tabela(s, [["Element", "Prototyp", "Produkcja"], ["Transport MCP", "stdio", "Streamable HTTP, OAuth 2.1"], ["Baza", "SQLite", "PostgreSQL w regionie UE"], ["Akceptacja", "skrypt", "ekran z logowaniem firmowym i rolami"],
           ["Dziennik", "łańcuch skrótów", "magazyn bez możliwości edycji"], ["Dostępność", "jeden komputer", "dwie instancje, cel 99,5%"], ["Koszt chmury", "0 zł", "66 tys. zł rocznie (założenie)"]], 0.6, 1.6, [3.0, 3.6, 5.5], 0.62, 16)

cel = PROJEKT / "dokumenty/Prezentacja_Modna_Petla.pptx"
pr.save(cel)
print(cel, len(pr.slides))
