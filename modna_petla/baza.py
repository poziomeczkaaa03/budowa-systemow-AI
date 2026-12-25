"""Dostęp do bazy. Odczyt działa na połączeniu tylko do odczytu."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from . import konfiguracja


@contextmanager
def odczyt() -> Iterator[sqlite3.Connection]:
    polaczenie = sqlite3.connect(f"{konfiguracja.BAZA.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
    polaczenie.row_factory = sqlite3.Row
    try:
        yield polaczenie
    finally:
        polaczenie.close()


@contextmanager
def zapis() -> Iterator[sqlite3.Connection]:
    """Transakcja zapisu: zatwierdza po sukcesie, wycofuje po błędzie."""
    polaczenie = sqlite3.connect(f"{konfiguracja.BAZA.resolve().as_uri()}?mode=rw", uri=True, timeout=5, isolation_level=None)
    polaczenie.row_factory = sqlite3.Row
    polaczenie.execute("PRAGMA foreign_keys = ON")
    try:
        polaczenie.execute("BEGIN IMMEDIATE")
        yield polaczenie
        polaczenie.execute("COMMIT")
    except BaseException:
        if polaczenie.in_transaction:
            polaczenie.execute("ROLLBACK")
        raise
    finally:
        polaczenie.close()
