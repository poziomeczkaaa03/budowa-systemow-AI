-- Schemat bazy Modna Pętla (SQLite). Wszystkie dane są syntetyczne.
PRAGMA foreign_keys = ON;

CREATE TABLE produkty (
    sku                 TEXT PRIMARY KEY,
    nazwa               TEXT NOT NULL,
    kategoria           TEXT NOT NULL,
    kod_cn              TEXT NOT NULL,              -- 4 cyfry Nomenklatury Scalonej
    objety_zakazem      INTEGER NOT NULL CHECK (objety_zakazem IN (0, 1)), -- załącznik VII ESPR
    sklad               TEXT NOT NULL,
    waga_g              INTEGER NOT NULL CHECK (waga_g > 0),
    cena_brutto         REAL NOT NULL CHECK (cena_brutto > 0),
    najnizsza_cena_30d  REAL NOT NULL CHECK (najnizsza_cena_30d > 0),
    koszt_zakupu        REAL NOT NULL CHECK (koszt_zakupu > 0),
    sezon               TEXT NOT NULL CHECK (sezon IN ('BIEZACY', 'POPRZEDNI')),
    licencja_do         TEXT                        -- NULL = produkt bez licencji
);

CREATE TABLE klienci (                              -- dane osobowe: nigdy nie trafiają do LLM
    klient_id    TEXT PRIMARY KEY,
    imie         TEXT,
    nazwisko     TEXT,
    email        TEXT,
    telefon      TEXT,
    miasto       TEXT,
    usunieto     TEXT                               -- data realizacji prawa do usunięcia
);

CREATE TABLE zwroty (
    zwrot_id            TEXT PRIMARY KEY,
    sku                 TEXT NOT NULL REFERENCES produkty (sku),
    klient_id           TEXT NOT NULL REFERENCES klienci (klient_id),
    data_zwrotu         TEXT NOT NULL,
    powod               TEXT NOT NULL,
    komentarz_klienta   TEXT,                       -- tekst niezaufany
    metki               INTEGER NOT NULL CHECK (metki IN (0, 1)),
    slady_noszenia      INTEGER NOT NULL CHECK (slady_noszenia BETWEEN 0 AND 3),
    zabrudzenie         INTEGER NOT NULL CHECK (zabrudzenie BETWEEN 0 AND 3),
    uszkodzenie         INTEGER NOT NULL CHECK (uszkodzenie BETWEEN 0 AND 3),
    zapach              INTEGER NOT NULL CHECK (zapach IN (0, 1)),
    higiena_naruszona   INTEGER NOT NULL CHECK (higiena_naruszona IN (0, 1)),
    wada_fabryczna      INTEGER NOT NULL CHECK (wada_fabryczna IN (0, 1)),
    podrobka            INTEGER NOT NULL CHECK (podrobka IN (0, 1)),
    naprawa             TEXT NOT NULL CHECK (naprawa IN
                        ('BRAK', 'PRANIE', 'PLAMA', 'SZYCIE', 'ZAMEK', 'NIENAPRAWIALNE')),
    nota_magazynu       TEXT,                       -- tekst niezaufany
    inspektor           TEXT NOT NULL,              -- nie jest udostępniany agentowi
    status              TEXT NOT NULL DEFAULT 'NOWY' CHECK (status IN ('NOWY', 'W_AKCEPTACJI', 'ZAMKNIETY'))
);
CREATE INDEX idx_zwroty_status ON zwroty (status, data_zwrotu);

CREATE TABLE historia_outletu (
    id            INTEGER PRIMARY KEY,
    kategoria     TEXT NOT NULL,
    klasa         TEXT NOT NULL CHECK (klasa IN ('A', 'B', 'C')),
    rabat_pct     INTEGER NOT NULL CHECK (rabat_pct BETWEEN 10 AND 70),
    sprzedano     INTEGER NOT NULL CHECK (sprzedano IN (0, 1))  -- w ciągu 60 dni
);
CREATE INDEX idx_outlet ON historia_outletu (kategoria, klasa, rabat_pct);

CREATE TABLE parametry (
    klucz      TEXT PRIMARY KEY,
    wartosc    REAL NOT NULL,
    jednostka  TEXT NOT NULL,
    opis       TEXT NOT NULL
);

CREATE TABLE zgloszenia_bezpieczenstwa (
    sku            TEXT PRIMARY KEY REFERENCES produkty (sku),
    nr_raportu     TEXT NOT NULL,
    opis           TEXT NOT NULL,
    data           TEXT NOT NULL
);

CREATE TABLE partnerzy_darowizn (
    partner_id   TEXT PRIMARY KEY,
    nazwa        TEXT NOT NULL,
    kraj_ue      INTEGER NOT NULL CHECK (kraj_ue IN (0, 1)),
    ekonomia_spoleczna INTEGER NOT NULL CHECK (ekonomia_spoleczna IN (0, 1)),
    przyjmuje    TEXT NOT NULL                      -- kategorie rozdzielone przecinkami
);

CREATE TABLE oferty_darowizn (
    id           INTEGER PRIMARY KEY,
    zwrot_id     TEXT NOT NULL REFERENCES zwroty (zwrot_id),
    kanal        TEXT NOT NULL CHECK (kanal IN ('BEZPOSREDNI', 'STRONA_WWW')),
    partner_id   TEXT REFERENCES partnerzy_darowizn (partner_id),
    data_od      TEXT NOT NULL,
    data_do      TEXT,
    przyjeto     INTEGER NOT NULL CHECK (przyjeto IN (0, 1))
);

CREATE TABLE dyspozycje (
    dyspozycja_id   INTEGER PRIMARY KEY,
    zwrot_id        TEXT NOT NULL REFERENCES zwroty (zwrot_id),
    sciezka         TEXT NOT NULL,
    klasa           TEXT NOT NULL,
    marza           REAL NOT NULL,
    podstawa_espr   TEXT,
    uzasadnienie    TEXT NOT NULL,
    poziom          TEXT NOT NULL CHECK (poziom IN ('KIEROWNIK', 'KIEROWNIK_I_COMPLIANCE')),
    status          TEXT NOT NULL DEFAULT 'OCZEKUJE' CHECK (status IN ('OCZEKUJE', 'ZATWIERDZONA', 'ODRZUCONA')),
    utworzono       TEXT NOT NULL,
    zatwierdzil     TEXT,
    zatwierdzil_2   TEXT,
    rozstrzygnieto  TEXT
);
-- Jeden zwrot może mieć najwyżej jedną oczekującą dyspozycję.
CREATE UNIQUE INDEX idx_jedna_oczekujaca ON dyspozycje (zwrot_id) WHERE status = 'OCZEKUJE';

CREATE TABLE rejestr_wycofan (                      -- źródło raportu z art. 24 ESPR
    id            INTEGER PRIMARY KEY,
    data          TEXT NOT NULL,
    kod_cn        TEXT NOT NULL,
    sztuk         INTEGER NOT NULL CHECK (sztuk > 0),
    waga_kg       REAL NOT NULL CHECK (waga_kg > 0),
    powod         TEXT NOT NULL,                    -- litera wyjątku albo opis
    ponowne_uzycie_pct  REAL NOT NULL,
    recykling_pct       REAL NOT NULL,
    inny_odzysk_pct     REAL NOT NULL,
    unieszkodliwienie_pct REAL NOT NULL,
    nieznane_pct        REAL NOT NULL,
    CHECK (abs(ponowne_uzycie_pct + recykling_pct + inny_odzysk_pct
               + unieszkodliwienie_pct + nieznane_pct - 100) < 0.01)
);

CREATE TABLE dziennik_audytu (
    id               INTEGER PRIMARY KEY,
    czas             TEXT NOT NULL,
    narzedzie        TEXT NOT NULL,
    parametry        TEXT NOT NULL,
    status           TEXT NOT NULL,
    czas_ms          REAL NOT NULL,
    skrot_poprzedni  TEXT NOT NULL,
    skrot            TEXT NOT NULL
);
