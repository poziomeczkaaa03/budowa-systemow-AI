# Modna Pętla: agent dyspozycji zwrotów

Serwer MCP, który pomaga kierownikowi centrum zwrotów zdecydować, co zrobić ze zwróconą odzieżą. Ocenia stan, porównuje marżę sześciu ścieżek i sprawdza, czy towar wolno zniszczyć (rozporządzenie ESPR). Decyzję zawsze zatwierdza człowiek.

Projekt na przedmiot 224390, SGH. Firma i dane są fikcyjne.

## Szybki start

Potrzebujesz [uv](https://docs.astral.sh/uv/getting-started/installation/) oraz, do rozmowy z agentem, aplikacji [Claude Desktop](https://claude.ai/download). Python 3.12 pobierze uv. Polecenia uruchamiaj w katalogu projektu.

1. Jeśli projekt leży w iCloud lub OneDrive, trzymaj środowisko poza tym folderem (macOS, Linux):

   ```bash
   export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/modna-petla"
   ```

2. Zainstaluj biblioteki i uruchom testy:

   ```bash
   uv sync
   uv run pytest
   ```

3. Obejrzyj demo, które nie potrzebuje modelu językowego. Pracuje na kopii bazy:

   ```bash
   uv run python skrypty/demo.py
   ```

4. Podłącz serwer do Claude Desktop. Skrypt robi kopię konfiguracji i dopisuje jeden wpis:

   ```bash
   uv run python skrypty/podlacz_claude.py
   ```

5. Zamknij Claude Desktop całkowicie i uruchom go ponownie. Zapytaj: „Co zrobić ze zwrotem ZW-2026-00001?”

Bez uv: `python -m venv .venv`, aktywuj środowisko, `pip install -r requirements.txt`. Ręczną konfigurację pokazuje `konfiguracja/claude_desktop_config.przyklad.json`.

## Narzędzia, zasoby, prompty

| Narzędzie | Działanie |
|---|---|
| `lista_zwrotow` | kolejka zwrotów do decyzji |
| `ocen_stan_zwrotu` | klasa A–D i ostrzeżenia |
| `policz_marze_sciezek` | marża sześciu ścieżek i rekomendacja |
| `sprawdz_zgodnosc_espr` | czy wolno zniszczyć i jakie dokumenty są potrzebne |
| `wyznacz_cene_outlet` | rabat o najwyższej oczekiwanej marży |
| `zaproponuj_dyspozycje` | propozycja do akceptacji |
| `generuj_raport_utylizacji` | projekt raportu rocznego, PDF lub CSV |

Zasoby: `modnapetla://regulamin/zwroty`, `modnapetla://procedura/dyspozycja`, `modnapetla://prawo/espr-wyjatki`, `modnapetla://parametry/koszty`, `modnapetla://partnerzy/darowizny`, `modnapetla://produkt/{sku}`.

Prompty: `decyzja_dla_zwrotu`, `przeglad_partii`, `kontrola_utylizacji`, `raport_dla_zarzadu`.

## Skrypty

```bash
uv run python skrypty/zatwierdz.py lista                        # propozycje do decyzji
uv run python skrypty/zatwierdz.py zatwierdz 1 --osoba anna.k   # utylizacja wymaga drugiej osoby
uv run python skrypty/dane_klienta.py usun KL-00007             # prawo do usunięcia danych
uv run python skrypty/sprawdz_dziennik.py                       # ciągłość dziennika audytu
uv run python testy/ewaluacja.py                                # zbiór walidacyjny
uv run python testy/red_team.py                                 # testy odporności
uv run python ekonomia/model.py                                 # TCO, NPV, wrażliwość
uv run python dane/generuj_dane.py                              # przywraca bazę do stanu początkowego
```

Dokumenty buduje się z `dokumenty/zrodla/` po `uv sync --group dokumenty`, w kolejności: `wykresy.py`, `raport.py`, `prezentacja.py`.

## Struktura

```
modna_petla/   serwer.py, logika.py (marża i popyt), espr.py (wyjątki), bezpieczenstwo.py, raporty.py, baza.py
dane/          schemat.sql, generuj_dane.py, modna_petla.db, csv/, zasoby/
skrypty/       akceptacja, RODO, dziennik, demo, podłączenie Claude Desktop
testy/         testy, zbiór walidacyjny, red teaming, scenariusze dla modelu, wyniki/
ekonomia/      zalozenia.json, model.py, wyniki.json
dokumenty/     raport, prezentacja, wykresy, zrodla/
```

## Zmienne środowiskowe

| Zmienna | Znaczenie |
|---|---|
| `MODNA_PETLA_BAZA` | inna ścieżka bazy |
| `MODNA_PETLA_WYJSCIE` | katalog raportów |
| `MODNA_PETLA_STOP` | plik wyłącznika; domyślnie `STOP` w katalogu projektu |
| `MODNA_PETLA_LIMIT` | wywołania na minutę, domyślnie 60 |
| `MODNA_PETLA_KLUCZ` | klucz pseudonimów w CSV |

## Gdy coś nie działa

- **Serwera nie widać w Claude Desktop:** zamknij aplikację całkowicie (Cmd+Q), a nie tylko okno. Dziennik na macOS: `~/Library/Logs/Claude/mcp-server-modna_petla.log`.
- **„Baza lub dysk są chwilowo niedostępne”:** uruchom `dane/generuj_dane.py`.
- **„PR-02”:** działa wyłącznik. Usuń plik `STOP`.
- **Zwrot ma status W_AKCEPTACJI:** odrzuć propozycję skryptem `zatwierdz.py` albo odtwórz bazę.

## Ograniczenia

Testy automatyczne obejmują serwer. Testy z żywym modelem (`testy/scenariusze_llm.md`) nie zostały jeszcze wykonane.

Tryb HTTP (`--http`) działa tylko lokalnie i nie ma logowania. Nie wystawiaj go do sieci. Moduł prawny wskazuje przesłanki, ale nie zastępuje prawnika. Pełna lista jest w rozdziale 12 raportu.

Czcionki DejaVu w `dane/zasoby/czcionki` mają własną licencję, dołączoną w tym katalogu.
