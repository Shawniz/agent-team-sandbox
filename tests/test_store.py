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


def test_add_records_the_priority_and_defaults_to_medium(conn):
    assert store.add(conn, "a", priority="high").priority == "high"
    assert store.add(conn, "b").priority == "medium"
    assert [t.priority for t in store.tasks(conn)] == ["high", "medium"]


def test_an_unknown_priority_is_refused_and_adds_nothing(conn):
    with pytest.raises(store.TaskError, match="low, medium, high"):
        store.add(conn, "a", priority="urgent")
    assert store.tasks(conn, include_done=True) == []
