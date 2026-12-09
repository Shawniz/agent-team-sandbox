import pytest

from tasks import store


def test_add_strips_the_title_and_lists_it(conn):
    task = store.add(conn, "  buy milk ")
    assert task.title == "buy milk"
    assert store.tasks(conn) == [task]


def test_an_empty_title_is_refused(conn):
    with pytest.raises(store.TaskError, match="needs a title"):
        store.add(conn, "   ")


def test_completed_tasks_are_listed_only_with_include_done(conn):
    a = store.add(conn, "a")
    b = store.add(conn, "b")
    store.complete(conn, a.id)
    assert [t.id for t in store.tasks(conn)] == [b.id]
    assert [(t.id, t.done) for t in store.tasks(conn, include_done=True)] == [
        (a.id, True),
        (b.id, False),
    ]


def test_remove(conn):
    task = store.add(conn, "a")
    store.remove(conn, task.id)
    assert store.tasks(conn, include_done=True) == []
    with pytest.raises(store.TaskError, match="no task #1"):
        store.remove(conn, task.id)


def test_completing_a_missing_task_is_refused_and_changes_nothing(conn):
    task = store.add(conn, "a")
    with pytest.raises(store.TaskError, match="no task #99"):
        store.complete(conn, 99)
    assert store.tasks(conn, include_done=True) == [task]


def test_add_stores_the_due_date(conn):
    task = store.add(conn, "a", due="2026-12-31")
    assert task.due == "2026-12-31"
    assert store.tasks(conn) == [task]
    assert store.add(conn, "b").due is None


def test_a_past_due_date_is_accepted(conn):
    assert store.add(conn, "a", due="2000-01-01").due == "2000-01-01"


def test_an_invalid_due_date_is_refused(conn):
    with pytest.raises(store.TaskError, match="YYYY-MM-DD"):
        store.add(conn, "a", due="2026-02-30")
    assert store.tasks(conn, include_done=True) == []
