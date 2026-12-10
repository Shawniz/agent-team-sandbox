import shutil
import sqlite3
from datetime import UTC, datetime

import pytest

from tasks import db


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "tasks.db")
    yield c
    c.close()


@pytest.fixture
def now():
    """The fixed time the CLI's `list` measures ages from (see `run`)."""
    return datetime.now(UTC)


@pytest.fixture
def run(tmp_path, monkeypatch, capsys, now):
    """Run the CLI against a temporary database; returns (exit code, stdout, stderr).

    The CLI's clock is pinned to `now`, so ages don't drift however slowly a test runs;
    tasks added through the CLI are stamped at or after `now`, so they show 0m.
    """
    from tasks import cli

    monkeypatch.setenv("TASKS_DB", str(tmp_path / "cli.db"))
    monkeypatch.setattr(cli, "_now", lambda: now)

    def run(*argv):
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
