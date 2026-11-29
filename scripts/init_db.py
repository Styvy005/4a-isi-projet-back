# Construit la base
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "Pol-eat-heck.db"
fichiers = ["schema.sql", "triggers.sql"] + (["seed.sql"] if "--seed" in sys.argv else [])

DB.parent.mkdir(exist_ok=True)
with sqlite3.connect(DB) as connexion:
    for nom in fichiers:
        connexion.executescript(
            (ROOT / "db" / nom).read_text(encoding="utf-8")
            )
        print(f"Base prete : {DB}")