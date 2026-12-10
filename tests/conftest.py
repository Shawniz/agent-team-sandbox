import shutil
import sqlite3

import pytest

from tasks import db


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "tasks.db")
    yield c
    c.close()


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    """Run the CLI against a temporary database; returns (exit code, stdout, stderr)."""
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "cli.db"))

    def run(*argv):
        from tasks import cli

        code = cli.main(list(argv))
        out, err = capsys.readouterr()
        return code, out, err

    return run


@pytest.fixture
def old_db(tmp_path):
    """Build a database at `path` as it was before priorities: only 001_tasks.sql, one task."""

    def build(path):
        folder = tmp_path / "old_migrations"
        folder.mkdir(exist_ok=True)
        shutil.copy(db.MIGRATIONS / "001_tasks.sql", folder)
        conn = sqlite3.connect(path)
        db.migrate(conn, folder)
        conn.execute(
            "INSERT INTO tasks (title, created_at)"
            " VALUES ('buy milk', strftime('%Y-%m-%dT%H:%M:%S+00:00', 'now'))"
        )
        conn.commit()
        conn.close()

    return build
