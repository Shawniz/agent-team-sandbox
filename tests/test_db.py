from tasks import db


def test_connect_applies_the_migrations(conn):
    names = {row[0] for row in conn.execute("SELECT name FROM migrations")}
    assert names == {"001_tasks.sql", "002_task_priority.sql", "003_task_due.sql"}
    conn.execute("SELECT id, title, done, created_at, priority, due FROM tasks")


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


def test_upgrading_an_old_database_keeps_its_tasks_as_medium(tmp_path, old_db):
    path = tmp_path / "old.db"
    old_db(path)
    conn = db.connect(path)
    rows = conn.execute("SELECT id, title, priority FROM tasks").fetchall()
    assert [tuple(r) for r in rows] == [(1, "buy milk", "medium")]


def test_upgrading_an_old_database_leaves_its_tasks_without_a_due_date(tmp_path, old_db):
    path = tmp_path / "old.db"
    old_db(path)
    conn = db.connect(path)
    assert [tuple(r) for r in conn.execute("SELECT id, due FROM tasks")] == [(1, None)]
