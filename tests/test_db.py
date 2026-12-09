import shutil
import sqlite3

import pytest

from tasks import db, store


def test_connect_applies_the_migrations(conn):
    names = {row[0] for row in conn.execute("SELECT name FROM migrations")}
    assert names == {"001_tasks.sql", "002_due_date.sql"}
    conn.execute("SELECT id, title, done, created_at, due FROM tasks")


def test_migrations_apply_once_in_name_order(tmp_path):
    folder = tmp_path / "m"
    folder.mkdir()
    (folder / "002_b.sql").write_text("ALTER TABLE t ADD COLUMN b TEXT;")
    (folder / "001_a.sql").write_text("CREATE TABLE t (a TEXT);")
    conn = db.connect(tmp_path / "x.db")
    assert db.migrate(conn, folder) == ["001_a.sql", "002_b.sql"]
    assert db.migrate(conn, folder) == []
    conn.execute("SELECT a, b FROM t")


def test_default_path_follows_tasks_db(monkeypatch, tmp_path):
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "mine.db"))
    assert db.default_path() == tmp_path / "mine.db"


def test_a_database_from_before_due_dates_keeps_its_tasks(tmp_path):
    before = tmp_path / "before"
    before.mkdir()
    shutil.copy(db.MIGRATIONS / "001_tasks.sql", before)
    path = tmp_path / "x.db"
    old = sqlite3.connect(path)
    db.migrate(old, before)
    with old:
        old.execute("INSERT INTO tasks (title, created_at) VALUES ('old', '2026-01-01')")
    old.close()

    conn = db.connect(path)
    new = store.add(conn, "new", due="2026-12-31")
    assert [(t.title, t.due) for t in store.tasks(conn)] == [("old", None), ("new", "2026-12-31")]
    assert new.due == "2026-12-31"


def test_a_failed_migration_leaves_nothing_behind_and_can_be_retried(tmp_path):
    folder = tmp_path / "m"
    folder.mkdir()
    (folder / "001_a.sql").write_text("CREATE TABLE t (a TEXT);")
    conn = db.connect(tmp_path / "x.db")
    db.migrate(conn, folder)
    broken = folder / "002_b.sql"
    broken.write_text("ALTER TABLE t ADD COLUMN b TEXT;\nSELECT * FROM missing;")
    with pytest.raises(sqlite3.OperationalError):
        db.migrate(conn, folder)
    assert [row[1] for row in conn.execute("PRAGMA table_info(t)")] == ["a"]

    broken.write_text("ALTER TABLE t ADD COLUMN b TEXT;")
    assert db.migrate(conn, folder) == ["002_b.sql"]
    conn.execute("SELECT a, b FROM t")
