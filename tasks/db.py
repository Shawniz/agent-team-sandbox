"""The database: one SQLite file, its schema built from migrations/*.sql in order."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


def default_path() -> Path:
    """$TASKS_DB, else ~/.tasks.db."""
    return Path(os.environ.get("TASKS_DB") or Path.home() / ".tasks.db")


def connect(path: Path) -> sqlite3.Connection:
    """Open the database and apply any migrations it hasn't had yet."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    migrate(conn)
    return conn


def migrate(conn: sqlite3.Connection, folder: Path = MIGRATIONS) -> list[str]:
    """Apply each migration not yet applied, in file-name order. Returns their names."""
    conn.execute("CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY)")
    done = {row[0] for row in conn.execute("SELECT name FROM migrations")}
    applied = []
    for file in sorted(folder.glob("*.sql")):
        if file.name in done:
            continue
        # executescript runs each statement in autocommit, so wrap the script and its
        # ledger entry in one explicit transaction: a failure leaves neither behind.
        name = file.name.replace("'", "''")
        try:
            conn.executescript(
                f"BEGIN;\n{file.read_text()}\n"
                f"INSERT INTO migrations (name) VALUES ('{name}');\nCOMMIT;"
            )
        except sqlite3.Error:
            if conn.in_transaction:
                conn.rollback()
            raise
        applied.append(file.name)
    return applied
