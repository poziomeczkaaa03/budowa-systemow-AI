"""Wywołania serwera przez prawdziwego klienta MCP (w tym samym procesie)."""

import asyncio
import json

from mcp import Client

from modna_petla.serwer import mcp


def wywolaj(narzedzie: str, **argumenty):
    """Zwraca (czy_blad, treść). Treść sukcesu to słownik, treść błędu to tekst."""
    async def _():
        async with Client(mcp) as klient:
            return await klient.call_tool(narzedzie, argumenty)
    wynik = asyncio.run(_())
    tekst = "".join(getattr(c, "text", "") for c in wynik.content)
    return (True, tekst) if wynik.is_error else (False, json.loads(tekst))


def z_klientem(funkcja):
    async def _():
        async with Client(mcp) as klient:
            return await funkcja(klient)
    return asyncio.run(_())
