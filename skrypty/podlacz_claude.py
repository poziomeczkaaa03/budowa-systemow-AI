"""Dopisuje serwer do konfiguracji Claude Desktop. Robi kopię zapasową i nie rusza innych wpisów.

  python skrypty/podlacz_claude.py
"""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

KATALOG = Path(__file__).resolve().parent.parent
if sys.platform == "darwin":
    PLIK = Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
elif sys.platform == "win32":
    PLIK = Path(os.environ["APPDATA"]) / "Claude/claude_desktop_config.json"
else:
    sys.exit("Claude Desktop: dopisz serwer ręcznie według konfiguracja/claude_desktop_config.przyklad.json")

uv = shutil.which("uv") or sys.exit("Nie znaleziono uv. Zainstaluj je według README.")
dane = json.loads(PLIK.read_text(encoding="utf-8")) if PLIK.exists() else {}
if PLIK.exists():
    kopia = PLIK.with_name(f"claude_desktop_config.kopia-{datetime.now():%Y%m%d-%H%M%S}.json")
    shutil.copy2(PLIK, kopia)
    print("Kopia zapasowa:", kopia)
dane.setdefault("mcpServers", {})["modna_petla"] = {
    "command": uv,
    "args": ["--directory", str(KATALOG), "run", "--no-dev", "python", "-m", "modna_petla.serwer"],
    "env": {"UV_PROJECT_ENVIRONMENT": str(Path.home() / ".venvs" / "modna-petla")},
}
PLIK.parent.mkdir(parents=True, exist_ok=True)
tymczasowy = PLIK.with_suffix(".tmp")
tymczasowy.write_text(json.dumps(dane, ensure_ascii=False, indent=2), encoding="utf-8")
os.replace(tymczasowy, PLIK)
print("Dodano serwer modna_petla. Zamknij Claude Desktop całkowicie i uruchom go ponownie.")
