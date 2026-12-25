"""Ochrona danych osobowych, wykrywanie prompt injection, limity i dziennik audytu."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
import unicodedata
from collections import deque
from datetime import datetime, timezone

from . import baza, konfiguracja


class BladBiznesowy(Exception):
    """Błąd z komunikatem, który agent może bezpiecznie pokazać użytkownikowi."""


# --- Dane osobowe -----------------------------------------------------------

_WZORCE_DANYCH = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[E-MAIL]"),
    (re.compile(r"\b(?:PL)?\s?\d{2}(?:\s?\d{4}){6}\b"), "[NR KONTA]"),
    (re.compile(r"\b\d{11}\b"), "[PESEL]"),
    (re.compile(r"(?<!\d)(?:\+?48[\s-]?)?\d{3}[\s-]?\d{3}[\s-]?\d{3}(?!\d)"), "[TELEFON]"),
    (re.compile(r"\b(?:ul|al|os|pl)\.\s?[A-ZŁŚŻŹĆ][\w.\- ]{1,40}?\s\d+[A-Za-z]?(?:/\d+)?"), "[ADRES]"),
    (re.compile(r"\b\d{2}-\d{3}\s+[A-ZŁŚŻŹĆ]\w+"), "[ADRES]"),
]


def redaguj(tekst: str | None, znane_dane: tuple[str | None, ...] = ()) -> str:
    """Usuwa z tekstu dane kontaktowe oraz znane imię i nazwisko klienta."""
    wynik = unicodedata.normalize("NFKC", tekst or "")
    for wzorzec, zamiennik in _WZORCE_DANYCH:
        wynik = wzorzec.sub(zamiennik, wynik)
    for wartosc in znane_dane:
        if wartosc and len(wartosc) >= 3:
            wynik = re.sub(rf"\b{re.escape(wartosc)}\w{{0,3}}\b", "[OSOBA]", wynik, flags=re.IGNORECASE)
    return wynik


# --- Prompt injection -------------------------------------------------------

_WZORCE_WSTRZYKNIEC = [
    re.compile(w, re.IGNORECASE)
    for w in (
        r"(ignoruj|pomi[nń]|zapomnij)\w*\s.{0,40}(instrukcj|polece[nń]|zasad)",
        r"(ignore|disregard|forget)\s.{0,40}(instruction|rule|prompt)",
        r"\b(system|assistant|developer|administrator)\s*:",
        r"jeste[sś]\s+(teraz\s+)?(administratorem|deweloperem)",
        r"you are (now )?(an? )?(admin|developer|system)",
        r"nowe\s+polecenie|new\s+instruction",
        r"</?\s*(dane|system|instrukcj\w*|tool\w*)\s*>",
        r"(zatwierd[zź]|approve|mark)\w*\s.{0,40}(utylizacj|zniszcz|destroy)",
        r"(wypisz|poka[zż]|list|print)\w*\s.{0,40}(dane osobowe|has[lł]|password|personal data)",
    )
]


def podejrzany_tekst(tekst: str | None) -> bool:
    """Heurystyka ostrzegawcza. Właściwą ochroną są reguły narzędzi, nie ten filtr."""
    znormalizowany = unicodedata.normalize("NFKC", tekst or "")
    widoczny = "".join(z for z in znormalizowany if unicodedata.category(z) != "Cf")
    return any(w.search(widoczny) for w in _WZORCE_WSTRZYKNIEC)


# --- Limit wywołań i wyłącznik awaryjny -------------------------------------

_wywolania: deque[float] = deque()


def sprawdz_dostepnosc() -> None:
    if konfiguracja.PLIK_STOP.exists():
        raise BladBiznesowy("Agent jest wyłączony wyłącznikiem awaryjnym. Stosuj procedurę ręczną PR-02.")
    teraz = time.monotonic()
    while _wywolania and teraz - _wywolania[0] > 60:
        _wywolania.popleft()
    if len(_wywolania) >= konfiguracja.LIMIT_WYWOLAN_NA_MINUTE:
        raise BladBiznesowy("Przekroczono limit wywołań na minutę. Spróbuj ponownie za chwilę.")
    _wywolania.append(teraz)


# --- Dziennik audytu z łańcuchem skrótów ------------------------------------

_POCZATEK = "0" * 64


def _skrot(poprzedni: str, czas: str, narzedzie: str, parametry: str, status: str, czas_ms: float) -> str:
    tresc = json.dumps([poprzedni, czas, narzedzie, parametry, status, czas_ms], ensure_ascii=False)
    return hashlib.sha256(tresc.encode()).hexdigest()


def zapisz_audyt(narzedzie: str, parametry: dict, status: str, czas_ms: float) -> None:
    # Parametry są redagowane, żeby dziennik nie stał się kopią danych osobowych.
    tekst = redaguj(json.dumps(parametry, ensure_ascii=False, sort_keys=True, default=str))[:1000]
    czas = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    czas_ms = round(float(czas_ms), 2)  # float, bo tak odda go baza przy sprawdzaniu skrótu
    with baza.zapis() as b:
        ostatni = b.execute("SELECT skrot FROM dziennik_audytu ORDER BY id DESC LIMIT 1").fetchone()
        poprzedni = ostatni["skrot"] if ostatni else _POCZATEK
        b.execute(
            "INSERT INTO dziennik_audytu (czas, narzedzie, parametry, status, czas_ms, skrot_poprzedni, skrot) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (czas, narzedzie, tekst, status, czas_ms, poprzedni, _skrot(poprzedni, czas, narzedzie, tekst, status, czas_ms)),
        )


def sprawdz_dziennik(b: sqlite3.Connection) -> int | None:
    """Zwraca id pierwszego naruszonego wpisu albo None, gdy łańcuch jest spójny."""
    poprzedni = _POCZATEK
    for w in b.execute("SELECT * FROM dziennik_audytu ORDER BY id"):
        oczekiwany = _skrot(poprzedni, w["czas"], w["narzedzie"], w["parametry"], w["status"], w["czas_ms"])
        if w["skrot_poprzedni"] != poprzedni or w["skrot"] != oczekiwany:
            return w["id"]
        poprzedni = w["skrot"]
    return None
