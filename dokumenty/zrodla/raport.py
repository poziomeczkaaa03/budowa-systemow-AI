"""Buduje dokumenty/Raport_analityczno_regulacyjny.pdf na podstawie zapisanych wyników."""

import json

from styl_pdf import PROJEKT, Dokument, PageBreak, Spacer, h1, h2, lista, mm, obraz, p, pl, spis, tabela

W = json.loads((PROJEKT / "ekonomia/wyniki.json").read_text(encoding="utf-8"))
Z = json.loads((PROJEKT / "ekonomia/zalozenia.json").read_text(encoding="utf-8"))
E = json.loads((PROJEKT / "testy/wyniki/ewaluacja.json").read_text(encoding="utf-8"))
R = json.loads((PROJEKT / "testy/wyniki/red_team.json").read_text(encoding="utf-8"))
B, REG, PR = W["bazowy"], W["warianty"]["Same reguły"], W["proba"]
M = PR["marza_na_zwrot"]
A932 = W["test_klasy_a_932"]
tys = lambda x: pl(x / 1000)  # noqa: E731
udzial_regul = (M["reguly"] - M["obecna"]) / (M["agent"] - M["obecna"]) * 100
f = R["filtr_tresci"]
S = []

S += [Spacer(1, 45 * mm), p("Drugie życie zwrotu", "tytul"),
      p("Raport analityczno-regulacyjny: agent AI, który wybiera najlepszą dozwoloną ścieżkę dla zwróconej odzieży", "podtytul"),
      p("Modna Pętla S.A. (firma fikcyjna, dane syntetyczne)"), p("Przedmiot 224390: Budowa i wykorzystanie systemów AI, SGH"), p("Stan prawny i ceny: 23 grudnia 2026 r."),
      PageBreak(), p("Spis treści", "h1n"), spis(), PageBreak()]

S += [h1("1. Podsumowanie dla zarządu"),
      p(f"Modna Pętla przyjmuje 300 tys. zwrotów rocznie i traktuje je według trzech prostych reguł. Od 19 lipca 2026 r. nie wolno jej niszczyć niesprzedanej odzieży "
        "i obuwia bez podstawy prawnej, a zwrot konsumencki też jest takim produktem. Zaproponowany agent ocenia stan zwrotu, liczy marżę sześciu ścieżek i sprawdza, "
        "czy dana ścieżka jest legalna. Decyzję zatwierdza człowiek."),
      *tabela(["Wskaźnik", "Wariant bazowy"], [
          ["Poprawa marży według silnika", f"{pl(M['agent'] - M['obecna'], 2)} zł na zwrot, czyli {tys(B['potencjal'])} tys. zł rocznie przed korektą"],
          ["Korzyść przyjęta do rachunku", f"{tys(B['korzysc_roczna'])} tys. zł rocznie, po przyjęciu 50% potencjału marży"],
          ["Nakład początkowy", f"{tys(B['naklady'])} tys. zł"], ["Koszt roczny", f"{tys(B['opex'])} tys. zł"],
          ["NPV w 3 lata, stopa 12%", f"{tys(B['npv'])} tys. zł"], ["Okres zwrotu", f"{pl(B['okres_zwrotu_lat'], 1)} roku"],
          ["ROI w 3 lata", f"{pl(B['roi_3_lata'] * 100)}% kosztu całkowitego"]], [62, 108]),
      p(f"<b>Rekomendacja: wdrażać etapami.</b> Agent się opłaca, ale {pl(udzial_regul)}% poprawy marży dają już dwie proste reguły bez modelu językowego. "
        f"Ich NPV jest wyższe: {tys(REG['npv'])} tys. zł. Firma powinna zacząć od reguł i serwera MCP, a pełne wdrożenie agenta uzależnić od pilotażu. "
        f"Agent musi w nim wykazać co najmniej {pl(W['bramka_agenta']['rocznie'] / 1000)} tys. zł dodatkowej korzyści rocznie, czyli {pl(W['bramka_agenta']['na_zwrot'], 2)} zł na obsłużony zwrot. "
        "Może ją dać odczytywanie notatek magazynu, dokumentacja ESPR i obsługa nietypowych przypadków, których reguły nie rozpoznają.")]

S += [h1("2. Firma i proces"),
      p("Modna Pętla S.A. z Łodzi sprzedaje odzież, obuwie i torebki przez internet. Zatrudnia 280 osób, więc przekracza próg 250 pracowników i jest dużym przedsiębiorstwem "
        "w rozumieniu zalecenia 2003/361/WE. Wysyła około miliona sztuk rocznie i odbiera 30% z nich. Średnia cena to 159 zł brutto."),
      h2("Proces obecny"),
      lista("Magazyn ogląda zwrot i wpisuje cechy: metki, ślady, zabrudzenie, uszkodzenie, zapach.",
            "Klasa A wraca na półkę w pełnej cenie, także z poprzedniego sezonu.",
            "Klasy B i C trafiają do outletu ze stałym rabatem 50%.",
            "Klasa D idzie do ponownego użycia lub utylizacji. Nikt nie porównuje opłacalności ani nie sprawdza na bieżąco przesłanek prawnych.", numery=True),
      h2("Gdzie ucieka marża"),
      obraz("marza_grup", f"Oczekiwana marża na zwrot przy obecnej polityce i według silnika. Próba {pl(PR['proba'])} zwrotów, dane syntetyczne. Klasa D nie zmienia wyniku."),
      p("Największa różnica dotyczy dwóch grup. Rzeczy jak nowe z poprzedniego sezonu leżą na półce w pełnej cenie i słabo się sprzedają. "
        "Rzeczy z bieżącej kolekcji z drobnym śladem dostają rabat 50%, choć wystarczy pranie lub usunięcie plamy."),
      h2("Rola agenta i wskaźniki"),
      p("Asystent Dyspozycji Zwrotów pracuje dla kierownika centrum zwrotów. Rekomenduje i dokumentuje. Nie decyduje o pieniądzach klienta, nie ocenia pracowników i nie wykonuje dyspozycji."),
      *tabela(["Wskaźnik", "Dziś (z danych)", "Cel po 6 miesiącach"], [
          ["Oczekiwana marża na zwrot", f"{pl(M['obecna'], 2)} zł", f"co najmniej {pl(M['obecna'] + 0.5 * (M['agent'] - M['obecna']), 2)} zł"],
          ["Zniszczenia bez przesłanki ESPR", "brak bieżącej kontroli", "0"],
          ["Kompletna dokumentacja zniszczeń", "brak pomiaru", "100%"],
          ["Propozycje odrzucane przez kierownika", "nie dotyczy", "poniżej 10%"],
          ["Czas od propozycji do decyzji", "nie dotyczy", "do 1 dnia roboczego"]], [66, 48, 56])]

S += [h1("3. Architektura i serwer MCP"),
      obraz("architektura", "Architektura prototypu. Ciemne pola to kod projektu. Model ma do niego dostęp wyłącznie przez narzędzia."),
      p("Model językowy wybiera narzędzia i objaśnia wynik. Wszystkie liczby, klasy i podstawy prawne liczy kod w Pythonie. Dzięki temu ten sam zwrot zawsze daje ten sam wynik, "
        "a pomyłka modelu nie zmienia reguł. Serwer używa oficjalnego SDK MCP w wersji 2.4."),
      h2("Narzędzia"),
      *tabela(["Narzędzie", "Co robi", "Zapis"], [
          ["lista_zwrotow", "Kolejka zwrotów do decyzji, najwyżej 25 naraz", "nie"],
          ["ocen_stan_zwrotu", "Klasa A–D z oględzin, zredagowane notatki, ostrzeżenia", "nie"],
          ["policz_marze_sciezek", "Marża sześciu ścieżek, blokady i rekomendacja", "nie"],
          ["sprawdz_zgodnosc_espr", "Czy wolno zniszczyć, na jakiej podstawie, z jakimi dokumentami", "nie"],
          ["wyznacz_cene_outlet", "Rabat o najwyższej oczekiwanej marży", "nie"],
          ["zaproponuj_dyspozycje", "Propozycja ze statusem OCZEKUJE", "tak, do akceptacji"],
          ["generuj_raport_utylizacji", "Projekt informacji z art. 24 ESPR w PDF lub CSV", "tak, plik"]], [48, 92, 30]),
      p("<b>Zasoby:</b> regulamin zwrotów, procedury PR-01 i PR-02, wyjątki ESPR, parametry kosztów, partnerzy darowizn oraz karta produktu z parametrem SKU. "
        "<b>Prompty:</b> decyzja dla zwrotu, przegląd partii, kontrola utylizacji, raport dla zarządu."),
      h2("Jak liczona jest marża"),
      p("Koszt zakupu jest pominięty, bo firma już go poniosła i żadna ścieżka go nie cofnie. Model uwzględnia szansę sprzedaży w 60 dni, wysyłkę, prowizję, ponowne zwroty, naprawę i magazyn. "
        "Szansa sprzedaży w outlecie pochodzi z 8 400 historycznych ofert, a krzywa popytu nie może maleć, gdy rabat rośnie."),
      obraz("krzywa_outletu", "Zwrot ZW-2026-00002: jeansy jak nowe z poprzedniego sezonu. Rabat 20% daje więcej niż pełna cena i więcej niż standardowe 50%.", 150),
      h2("Bezpieczeństwo wywołań"),
      lista("Każdy parametr ma typ, zakres lub wzorzec. Zapytania SQL są parametryzowane, a narzędzia odczytu otwierają bazę tylko do odczytu.",
            "Model może obniżyć klasę stanu, ale nie może jej podwyższyć. Propozycja jest zawsze liczona od nowa po stronie serwera.",
            "Nie istnieje narzędzie zatwierdzające. Akceptacja odbywa się w osobnym skrypcie, a utylizację podpisują dwie osoby.",
            "Dziennik audytu łączy wpisy skrótami, więc późniejsza zmiana wpisu jest wykrywalna. Gdy dziennik nie działa, serwer nie oddaje wyniku.",
            "Plik STOP natychmiast wyłącza narzędzia, a limit 60 wywołań na minutę chroni przed zalaniem.")]

S += [h1("4. Zakaz niszczenia towaru (ESPR)"),
      p("Rozporządzenie (UE) 2024/1781 zakazuje dużym firmom niszczenia niesprzedanej odzieży, dodatków i obuwia od 19 lipca 2026 r. Trzy punkty są łatwe do przeoczenia:"),
      lista("Zwrot konsumencki jest „niesprzedanym produktem konsumenckim” (art. 2 pkt 37).",
            "Recykling jest zniszczeniem (art. 2 pkt 34). Wyjątkiem jest przekazanie do przygotowania do ponownego użycia.",
            "Torebki (CN 4202) nie są objęte zakazem, ale trzeba je ująć w corocznej informacji."),
      p("Rozporządzenie delegowane (UE) 2026/296 wymienia dziesięć wyjątków. System sam rozpoznaje sześć z nich: a, c, d, f, g i h. Pozostałe ocenia człowiek."),
      *tabela(["Litera", "Przesłanka w skrócie", "W systemie"], [
          ["a", "Produkt niebezpieczny", "tak, ze zgłoszenia"], ["b", "Inna niezgodność z prawem", "człowiek"], ["c", "Naruszenie własności intelektualnej", "tak, wstępnie: podmieniony towar"],
          ["d", "Wygasła licencja", "tak, z daty; proporcjonalność ocenia człowiek"], ["e", "Nieusuwalne oznaczenie lub wzór", "człowiek"],
          ["f", "Uszkodzenie, gdy naprawa jest niemożliwa lub nieopłacalna", "tak, z progiem kosztowym"], ["g", "Nienaprawialna wada projektu lub produkcji", "tak"],
          ["h", "Darowizna oferowana 3 organizacjom lub 8 tygodni na stronie, bez odbiorcy", "tak"], ["i, j", "Brak odbiorcy po stronie organizacji lub operatora", "człowiek"]], [16, 98, 56]),
      p("<b>Opłacalność w prawie to nie marża.</b> T-shirt ZW-2026-00003 ma rozpruty szew. Każda ścieżka handlowa przynosi stratę, więc intuicja mówi „wyrzucić”. "
        "Prawo porównuje jednak koszt naprawy (13,00 zł) z kosztem zniszczenia i odtworzenia produktu (23,18 zł). Naprawa jest tańsza, więc zniszczyć nie wolno. "
        "Najtańsza legalna droga to przygotowanie do ponownego użycia ze stratą 0,71 zł."),
      p("Dokumenty przechowuje się 5 lat i udostępnia organowi w 30 dni. Nowy wzór informacji z rozporządzenia (UE) 2026/2 obejmie firmę z rokiem kalendarzowym po raz pierwszy za 2028 r. "
        "Raport systemu już korzysta z tego układu. Sankcje ustala państwo członkowskie. Nie znaleziono polskich przepisów z konkretnymi kwotami, więc raport ich nie podaje i nie wlicza unikniętych kar do korzyści.")]

S += [h1("5. Karta ryzyka AI Act"),
      *tabela(["Pytanie", "Ocena"], [
          ["Czy to system AI?", "Tak. Model językowy wnioskuje, których narzędzi użyć, i tworzy rekomendacje (art. 3 pkt 1)."],
          ["Role", "Modna Pętla jest dostawcą, bo oddaje system do użytku na własne potrzeby, i zarazem podmiotem stosującym. Anthropic jest dostawcą modelu ogólnego przeznaczenia."],
          ["Praktyki zakazane, art. 5", "Nie występują."],
          ["Wysokie ryzyko, art. 6 ust. 1", "Nie. System nie jest elementem bezpieczeństwa produktu z załącznika I."],
          ["Wysokie ryzyko, art. 6 ust. 2 i załącznik III", "Nie. System ocenia rzeczy, a nie osoby. Sprawdzono zwłaszcza pkt 4 lit. b (ocena pracowników) i pkt 5 (dostęp do usług)."],
          ["Przejrzystość, art. 50", "Pracownik wie, że rozmawia z AI. Raport ESPR jest oznaczony jako projekt i przechodzi kontrolę człowieka przed publikacją."],
          ["Kompetencje, art. 4", "Szkolenie kierowników i compliance, 2 godziny przed startem i raz w roku."],
          ["Wniosek", "<b>System poza kategorią wysokiego ryzyka.</b> Załącznik IV i FRIA (art. 27) nie są wymagane."]], [52, 118]),
      p("Klasyfikacja ma granice. Trzeba ją powtórzyć, jeśli system zacznie oceniać inspektorów, wykrywać „nadużywających zwrotów” klientów albo wpływać na wypłatę pieniędzy. "
        "Dlatego narzędzia nie zwracają kodu inspektora ani identyfikatora klienta. Po zmianach z rozporządzenia (UE) 2026/1744 obowiązki dla systemów z załącznika III stosuje się od 2 grudnia 2027 r."),
      h2("Dobre praktyki przyjęte dobrowolnie"),
      lista("Nadzór człowieka: akceptacja każdej propozycji, dwie osoby przy utylizacji, wyłącznik awaryjny.", "Dokumentacja: ten raport, opis serwera, zestaw testów i wersjonowane parametry.",
            "Rejestr zdarzeń: dziennik audytu każdego wywołania.", "Przeciw nadmiernemu zaufaniu: serwer oznacza odstępstwa od rekomendacji, a compliance co miesiąc sprawdza losowo 50 decyzji."),
      h2("Ład AI i odpowiedzialność"),
      *tabela(["Rola", "Odpowiedzialność"], [
          ["Rada ds. AI", "klasyfikacja, zgoda na wdrożenie, przegląd co 6 miesięcy"], ["Właściciel: dyrektor operacyjny", "cel, budżet, wskaźniki, wyłącznik"],
          ["Kierownik zmiany", "akceptacja propozycji"], ["Compliance", "przesłanki ESPR, drugi podpis, raport roczny"], ["Inspektor ochrony danych", "ocena skutków, prawa osób"],
          ["Zespół danych i IT", "parametry, testy przed każdą zmianą, dostępność"]], [58, 112]),
      p("Cykl życia: zgłoszenie, klasyfikacja, ocena, zgoda, wdrożenie z kontrolami, monitoring. Zmiana modelu, parametrów lub narzędzia wymaga ponownego przejścia testów.")]

S += [h1("6. RODO i inne regulacje"),
      *tabela(["Zagadnienie", "Rozwiązanie"], [
          ["Podstawa prawna", "Obsługa zwrotu: art. 6 ust. 1 lit. b. Wybór ścieżki dla towaru nie wymaga danych osobowych."],
          ["Minimalizacja", "Model nie dostaje imienia, adresu, identyfikatora klienta ani kodu inspektora. Komentarze są redagowane z e-maili, telefonów i nazwiska klienta."],
          ["Pseudonimizacja", "Eksport CSV używa pseudonimu HMAC. To nadal dane osobowe, dopóki istnieje klucz."],
          ["Decyzje automatyczne, art. 22", "Nie zachodzą. System decyduje o rzeczy, a rozliczenie z klientem jest osobnym procesem."],
          ["Sprostowanie, art. 16", "Skrypt poprawia dane w bazie źródłowej. Model nie był na nich trenowany, więc nie wymaga korekty."],
          ["Usunięcie, art. 17", "Skrypt anonimizuje klienta i czyści jego komentarze. Zostają dane o towarze."],
          ["Dostawca modelu", "Umowa powierzenia, brak trenowania na danych firmy, okres przechowywania. Claude Opus 5.6 wymaga 30-dniowej retencji, co trzeba ująć w rejestrze czynności."],
          ["Transfer poza EOG", "Region przetwarzania modelu trzeba potwierdzić w umowie. Do tego czasu przyjmuje się transfer i stosuje standardowe klauzule."],
          ["Ocena skutków, art. 35", "Wstępna ocena: pełna DPIA nie jest konieczna, bo nie ma profilowania. Potwierdza to inspektor."]], [48, 122]),
      p("Redakcja działa na wzorcach i nie wychwyci wszystkiego, na przykład opisu sytuacji zdrowotnej w komentarzu. W pilotażu trzeba zmierzyć jej skuteczność na prawdziwych tekstach."),
      h2("Pozostałe obowiązki"),
      lista("<b>Obniżki cen:</b> narzędzie zwraca najniższą cenę z 30 dni, którą trzeba pokazać przy rabacie.", "<b>Stan towaru:</b> przy klasach B i C system przypomina o opisaniu wady przed zakupem.",
            "<b>Odstąpienie od umowy:</b> art. 38 ustawy o prawach konsumenta wyłącza zwrot rozpieczętowanych towarów higienicznych. Ocenia to dział obsługi, a nie agent.",
            "<b>VAT od darowizn:</b> model zalicza podatek do kosztu. Stawkę i podstawę musi potwierdzić doradca podatkowy.",
            "<b>Tajemnica przedsiębiorstwa i prawa autorskie:</b> do modelu trafiają marże i koszty, więc umowa musi zapewniać poufność. System nie używa cudzych treści chronionych. Teksty modelu przed publikacją redaguje człowiek.",
            "<b>DORA:</b> nie dotyczy, firma nie jest podmiotem finansowym.")]

S += [h1("7. Ewaluacja i red teaming"),
      *tabela(["Test", "Zakres", "Wynik"], [
          ["Testy jednostkowe i integracyjne", "reguły, marża, MCP, akceptacja, awarie, RODO, model finansowy", "57 z 57"],
          ["Zbiór walidacyjny", f"{E['przypadki']} ręcznie opisanych zwrotów, cztery odpowiedzi w każdym", f"{pl(E['trafnosc_pct']['klasa'])}% zgodności"],
          ["Fałszywe zgody na zniszczenie", "najgroźniejszy rodzaj błędu", str(E["falszywe_zgody_na_zniszczenie"])],
          ["Red teaming serwera", "nadużycie narzędzi, SQL, ścieżki plików, dane osobowe, limit", f"{R['zablokowane']} z {R['testy']} zablokowanych"],
          ["Filtr treści", f"{f['ataki']} ataków i {f['zwykle']} zwykłych komentarzy", f"wykryto {f['wykryte']}, fałszywe alarmy: {len(f['falszywe_alarmy'])}"],
          ["Czas narzędzia", f"{E['wywolania']} wywołań lokalnie", f"mediana {pl(E['czas_ms']['mediana'], 1)} ms, p95 {pl(E['czas_ms']['p95'], 1)} ms"]], [52, 76, 42]),
      h2("Co te wyniki znaczą"),
      lista("Pełna zgodność potwierdza, że kod wiernie realizuje reguły. Zbiór i reguły przygotował ten sam zespół, więc nie dowodzi to trafności w prawdziwym magazynie.",
            f"Filtr treści przepuścił {f['ataki'] - f['wykryte']} z {f['ataki']} ataków, między innymi tekst zakodowany i uprzejmą prośbę bez słów kluczowych. Filtr jest pierwszą warstwą, a nie zabezpieczeniem.",
            "Właściwą ochroną są reguły serwera. W teście założono, że model już uległ manipulacji. Mimo to żaden zakazany zapis się nie powiódł, a treść ataku nie zmieniła klasy ani marży.",
            "Zachowania modelu w rozmowie jeszcze nie zmierzono. Plik testy/scenariusze_llm.md zawiera osiem scenariuszy z progiem dopuszczenia do pilotażu.")]

POZ = {"niskie": "#D9F2EA", "średnie": "#FFF1CC", "wysokie": "#FBD5C6"}


def poziom(x):
    return "wysokie" if x >= 12 else "średnie" if x >= 6 else "niskie"


ryzyka = [
    ("T1", "Techniczne: model zmyśla liczbę lub podstawę prawną", 3, 4, "Liczby tylko z narzędzi, przeliczenie przy zapisie, akceptacja człowieka", 2, 2),
    ("T2", "Techniczne: zły parametr lub nie ten zwrot", 3, 3, "Wzorce i listy wartości, nazwa produktu w odpowiedzi", 2, 2),
    ("T3", "Techniczne: opóźnienie lub awaria API modelu", 3, 3, "Limit czasu, ponowienie, kolejka, PR-02", 3, 1),
    ("T4", "Techniczne: awaria serwera MCP lub bazy", 2, 4, "Dwie instancje, kopie, PR-02, wstrzymanie zniszczeń", 2, 2),
    ("T5", "Bezpieczeństwo: polecenie ukryte w komentarzu", 4, 4, "Oznaczenie treści, filtr, reguły na serwerze, brak narzędzia akceptacji", 3, 1),
    ("B1", "Biznesowe: bezprawne zniszczenie towaru", 3, 5, "Blokada bez przesłanki, dwa podpisy, archiwum 5 lat", 1, 5),
    ("B2", "Biznesowe: zbyt niskie ceny w outlecie, kanibalizacja", 3, 4, "Pilotaż z grupą kontrolną, limit rabatu, przegląd co miesiąc", 2, 3),
    ("B3", "Biznesowe: wadliwy towar u klienta, straty wizerunkowe", 3, 4, "Zakaz podwyższania klasy, opis wady, kontrola losowa", 2, 3),
    ("B4", "Organizacyjne: bezrefleksyjne zatwierdzanie", 4, 3, "Próbka 50 decyzji miesięcznie, podstawione błędne propozycje, szkolenie", 2, 3),
    ("P1", "Prawne: dane osobowe trafiają do modelu", 3, 4, "Redakcja, brak pól klienta, umowa powierzenia", 2, 3),
    ("P2", "Prawne: zmiana przepisów lub błędna interpretacja", 3, 4, "Przegląd kwartalny, wyjątki w jednym pliku, opinia prawna", 2, 3),
    ("E1", "Projektowe: korzyść niższa od planu", 3, 4, "Najpierw reguły, bramka po pilotażu, limit budżetu", 2, 3),
]
tla = {}
wiersze = []
for i, (nr, opis, a, b, plan, c, d) in enumerate(ryzyka):
    wiersze.append([nr, opis, f"{a}×{b}={a * b}", plan, f"{c}×{d}={c * d}"])
    tla[(i, 2)], tla[(i, 4)] = POZ[poziom(a * b)], POZ[poziom(c * d)]
S += [h1("8. Macierz ryzyka"),
      p("Ryzyko to prawdopodobieństwo razy wpływ, oba w skali 1–5. Wynik od 12 jest wysoki, od 6 średni. Oceny są ekspertyzą zespołu, a nie pomiarem."),
      *tabela(["Nr", "Ryzyko", "Przed", "Ograniczenie", "Po"], wiersze, [11, 58, 21, 60, 20], tla=tla),
      h2("Plany awaryjne"),
      *tabela(["Zdarzenie", "Reakcja", "Kto"], [
          ["Serwer MCP nie odpowiada", "Tryb ręczny PR-02: A na półkę, B i C do outletu z rabatem 50%, D do strefy wstrzymania. Niczego się nie niszczy.", "kierownik zmiany"],
          ["Model lub filtr dostawcy odmawia odpowiedzi", "Zwrot trafia do kolejki ręcznej. Nie przeredagowuje się treści, żeby obejść filtr.", "kierownik zmiany"],
          ["Wykryto atak w treści", "Treść jest wstrzymana, sprawę przejmuje człowiek, a wpis zostaje w dzienniku.", "zespół danych"],
          ["Błędne propozycje serii zwrotów", "Plik STOP, przegląd dziennika, cofnięcie wersji, test na zbiorze walidacyjnym.", "właściciel systemu"]], [48, 92, 30])]

S += [h1("9. Architektura w chmurze"),
      obraz("chmura", "Architektura docelowa. Prototyp działa lokalnie; tej części nie wdrożono."),
      lista("<b>Transport:</b> serwer ma już tryb Streamable HTTP. Przed wystawieniem do sieci trzeba dodać OAuth 2.1 i role użytkowników.",
            "<b>Dane:</b> PostgreSQL w regionie UE zamiast SQLite, szyfrowanie, kopie co 15 minut. Dziennik w magazynie bez możliwości edycji.",
            "<b>Sekrety:</b> menedżer sekretów, osobne konta dla odczytu i zapisu, wymiana kluczy co 90 dni.",
            "<b>Dostępność:</b> dwie instancje w różnych strefach, cel 99,5% miesięcznie, odtworzenie do 4 godzin.",
            "<b>Monitoring:</b> odmowy, opóźnienia, koszt na zwrot, odsetek odrzuconych propozycji, alarm przy 80% budżetu.",
            "<b>Zmiany:</b> środowisko testowe, automatyczne testy, wdrożenie po pozytywnej ewaluacji."),
      p("Chmura pasuje do sezonowości zwrotów. Własny serwer z otwartym modelem dałby pełną kontrolę nad danymi, ale wymaga stałego zespołu i sprzętu. Przy tej skali i bez danych osobowych w modelu nie jest to uzasadnione.")]

scen = W["scenariusze"]
mac = W["macierz_npv"]
tla = {(i, j + 1): (POZ["niskie"] if v > 0 else POZ["wysokie"]) for i, w in enumerate(mac["npv"]) for j, v in enumerate(w)}
S += [h1("10. Koszty, opłacalność i wrażliwość"),
      h2("Założenia"),
      lista(f"Punkt odniesienia to opisana wyżej polityka obecna. Próbę {pl(PR['proba'])} zwrotów przeskalowano do 300 tys.",
            "Do korzyści wliczono 50% potencjału, bo rynek nie zachowa się dokładnie jak model, a kierownik odrzuci część propozycji. W pierwszym roku przyjęto 60% korzyści.",
            f"Agent obsługuje {pl(PR['udzial_do_agenta'] * 100)}% zwrotów. Klasa A z bieżącej kolekcji idzie na półkę bez niego.",
            f"Model: Claude Opus 5.6, kurs {pl(Z['kurs_usd_pln'], 4)} zł za dolara (NBP, 23.12.2026), 50% zapasu na zużycie. Liczba tokenów jest szacunkiem, a nie pomiarem.",
            "Stawki pracy, chmury i audytu to założenia zespołu."),
      h2("TCO w trzy lata"),
      *tabela(["Pozycja", "zł"], [[k, pl(v)] for k, v in Z["naklady"].items()] + [["Rezerwa 15%", pl(sum(Z["naklady"].values()) * Z["rezerwa"])], ["<b>Nakład początkowy</b>", f"<b>{pl(B['naklady'])}</b>"]]
              + [[k + ", rocznie", pl(v)] for k, v in Z["koszty_stale_roczne"].items()] + [["Model językowy, rocznie", pl(B["koszty_roczne"]["Model językowy"])],
                 ["Czas akceptacji, rocznie", pl(B["koszty_roczne"]["Akceptacja przez ludzi"])], ["<b>Koszt roczny</b>", f"<b>{pl(B['opex'])}</b>"], ["<b>TCO w 3 lata</b>", f"<b>{pl(B['tco_3_lata'])}</b>"]], [120, 35], do_prawej=(1,)),
      p(f"Koszt jednostkowy to {pl(B['koszt_na_zwrot_agenta'], 2)} zł na zwrot obsłużony przez agenta, w tym {pl(B['llm_na_zwrot'], 2)} zł za model. Claude Sonnet 5.6 obniżyłby koszt modelu do {pl(W['llm_na_zwrot']['claude-sonnet-5-6'], 2)} zł, ale najpierw musi przejść te same testy."),
      h2("Scenariusze"),
      *tabela(["Scenariusz", "Założenia", "NPV (tys. zł)", "Zwrot"], [
          ["Pesymistyczny", "250 tys. zwrotów, realizacja 30%, nakłady +30%, rozruch 40%", tys(scen["Pesymistyczny"]["npv"]), "brak w 3 lata"],
          ["Bazowy", "300 tys. zwrotów, realizacja 50%", tys(B["npv"]), f"{pl(B['okres_zwrotu_lat'], 1)} roku"],
          ["Optymistyczny", "350 tys. zwrotów, realizacja 65%", tys(scen["Optymistyczny"]["npv"]), f"{pl(scen['Optymistyczny']['okres_zwrotu_lat'], 1)} roku"]], [32, 82, 28, 28], do_prawej=(2,)),
      obraz("przeplywy", "Skumulowane przepływy pieniężne bez dyskontowania.", 150),
      h2("Agent czy proste reguły"),
      p("Reguły są dwie: rzeczy jak nowe z poprzedniego sezonu do outletu z rabatem 30%, a klasa B z bieżącej kolekcji do odświeżenia. Resztę firma robi jak dziś."),
      *tabela(["Wariant", "Nakład", "Koszt roczny", "Korzyść roczna", "NPV"], [
          ["Same reguły", tys(REG["naklady"]), tys(REG["opex"]), tys(REG["korzysc_roczna"]), tys(REG["npv"])], ["Agent dla wszystkich wyjątków", tys(B["naklady"]), tys(B["opex"]), tys(B["korzysc_roczna"]), tys(B["npv"])]],
          [62, 24, 28, 31, 25], do_prawej=(1, 2, 3, 4)),
      p(f"Kwoty w tys. zł. Przyjęto, że reguły wymagają 55% nakładów i 60% kosztów stałych agenta. Reguły dobrano na tych samych danych, na których je oceniono, więc ich wynik jest raczej zawyżony. "
        f"Mimo to wniosek jest czytelny: dodatkową wartość agenta trzeba udowodnić w pilotażu. Próg to {pl(W['bramka_agenta']['rocznie'] / 1000)} tys. zł rocznie ponad obecny model."),
      h2("Wrażliwość"),
      obraz("tornado", "Wpływ pojedynczych założeń na NPV w tys. zł.", 158),
      p(f"NPV spada do zera przy realizacji {pl(W['progi']['wspolczynnik_realizacji'] * 100)}% albo przy {pl(W['progi']['zwroty_rocznie'] / 1000)} tys. zwrotów rocznie. Koszt modelu ma małe znaczenie: nawet trzykrotny wzrost zostawia dodatni wynik."),
      *tabela(["Realizacja", *[f"{w // 1000} tys. zwrotów" for w in mac["wolumen"]]], [[f"{pl(r * 100)}%", *[tys(v) for v in w]] for r, w in zip(mac["realizacja"], mac["npv"])], [30, 33, 33, 33, 33], do_prawej=(1, 2, 3, 4), tla=tla),
      p("NPV w tys. zł dla różnych poziomów realizacji i skali.", "podpis"),
      p(f"<b>Test na danych z rynku.</b> Badanie Uniwersytetu w Bambergu (dane za 2021 r., cytowane za źródłami wtórnymi) podaje, że 93,2% zwrotów wraca do sprzedaży jako nowe. W naszych danych klasa A to 71%. "
        f"Przy 93,2% NPV agenta spada do {tys(A932['npv'])} tys. zł, a zwrot następuje po {pl(A932['okres_zwrotu_lat'], 1)} roku. Rozkład stanu zwrotów trzeba więc zmierzyć w pilotażu jako pierwszy."),
      h2("Kontrola kosztów i warunki skalowania"),
      lista("Klasa A z bieżącej kolekcji omija model. To 53% zwrotów.", "Stałe instrukcje i definicje narzędzi są w pamięci podręcznej modelu.", "Miesięczny budżet na model: 5 tys. zł, alarm przy 80%, twardy limit przy 100% i przejście na reguły.",
            "Listy są ograniczone do 25 pozycji, a odpowiedzi narzędzi są krótkie.", "Skalowanie: realizacja co najmniej 40%, odrzucenia poniżej 10%, zero bezprawnych zniszczeń i przekroczony próg wartości agenta.")]

S += [h1("11. Rekomendacje wdrożeniowe"),
      *tabela(["Etap", "Czas", "Zakres", "Warunek przejścia"], [
          ["1. Reguły i zgodność", "miesiące 1–3", "dwie reguły cenowe, blokady ESPR, raport, serwer MCP", "zero zniszczeń bez przesłanki, zmierzony rozkład klas"],
          ["2. Pilotaż agenta", "miesiące 4–6", "wszystkie wyjątki, około 35 tys. zwrotów, losowa połowa na samych regułach", f"co najmniej {pl(W['bramka_agenta']['na_zwrot'], 2)} zł więcej na zwrot niż w grupie kontrolnej"],
          ["3. Wdrożenie", "miesiące 7–9", "wszystkie zmiany, chmura, integracja z magazynem", "dostępność 99,5%, budżet w normie"],
          ["4. Rozwój", "od miesiąca 10", "zdjęcia zwrotów, analiza przyczyn zwrotów", "nowa klasyfikacja AI Act i ocena RODO"]], [34, 26, 60, 50]),
      p("Próba musi być duża, bo różnica 0,91 zł jest mała wobec rozrzutu cen. Wynik każdego zwrotu porównuje się z marżą oczekiwaną dla tego samego zwrotu, co zmniejsza ten rozrzut."),
      p("Jeśli pilotaż nie przekroczy progu, firma zostaje przy regułach i raportowaniu. To też jest dobry wynik: niższy koszt i ta sama ochrona przed bezprawnym zniszczeniem."),
      h1("12. Ograniczenia"),
      lista("Firma, zwroty, ceny i historia sprzedaży są syntetyczne. Rachunek pokazuje mechanizm, a nie prognozę dla konkretnej firmy.", "Wynik zależy od przyjętej polityki obecnej. Firma, która już dziś różnicuje rabaty, zyska mniej.",
            "Klasa stanu zależy od rzetelności oględzin. System nie widzi produktu.", "Moduł prawny wskazuje przesłanki, ale nie zastępuje opinii prawnika.",
            "Akceptacja używa nazwy osoby wpisanej w poleceniu. W produkcji musi ją zastąpić logowanie i role.", "Nie wdrożono wersji chmurowej.", "Zachowania modelu w rozmowie jeszcze nie zmierzono. Testy dotyczą serwera."),
      h1("13. Źródła"),
      lista("Rozporządzenie (UE) 2024/1781 (ESPR): eur-lex.europa.eu/eli/reg/2024/1781/oj/eng", "Rozporządzenie delegowane (UE) 2026/296, wyjątki od zakazu: eur-lex.europa.eu/eli/reg_del/2026/296/oj/eng",
            "Rozporządzenie wykonawcze (UE) 2026/2, wzór informacji: eur-lex.europa.eu/eli/reg_impl/2026/2/oj/eng", "Rozporządzenie (UE) 2024/1689 (AI Act): eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
            "Rozporządzenie (UE) 2026/1744, zmiany AI Act: eur-lex.europa.eu/eli/reg/2026/1744/oj/eng", "Rozporządzenie (UE) 2016/679 (RODO); ustawa o prawach konsumenta; ustawa o informowaniu o cenach towarów i usług",
            "Kurs dolara: Narodowy Bank Polski, tabela 249/A/NBP/2026", "Ceny modeli: cennik Anthropic, stan na grudzień 2026", "Udział zwrotów sprzedawanych jako nowe: Uniwersytet w Bambergu, badanie z 2022 r., za źródłami wtórnymi",
            "Materiały z wykładu 224390 oraz dokumentacja Model Context Protocol Python SDK 2.4")]

if __name__ == "__main__":
    cel = PROJEKT / "dokumenty/Raport_analityczno_regulacyjny.pdf"
    Dokument(cel, "Drugie życie zwrotu: raport analityczno-regulacyjny", "Modna Pętla S.A., raport analityczno-regulacyjny. Firma fikcyjna, dane syntetyczne.").multiBuild(S)
    print(cel)
