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


def test_sort_by_priority_orders_high_to_low_keeping_id_order_within(conn):
    ids = [
        store.add(conn, t, p).id
        for t, p in [("a", "low"), ("b", "high"), ("c", "medium"), ("d", "high")]
    ]
    assert [t.id for t in store.tasks(conn, sort="priority")] == [ids[1], ids[3], ids[2], ids[0]]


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


def test_reopen_makes_a_task_open_and_refuses_a_missing_id(conn):
    task = store.add(conn, "a", priority="high")
    store.complete(conn, task.id)
    store.reopen(conn, task.id)
    assert store.tasks(conn) == [task]
    store.reopen(conn, task.id)
    assert store.tasks(conn, include_done=True) == [task]
    with pytest.raises(store.TaskError, match="no task #99"):
        store.reopen(conn, 99)
    assert store.tasks(conn, include_done=True) == [task]


def test_add_records_the_priority_and_defaults_to_medium(conn):
    assert store.add(conn, "a", priority="high").priority == "high"
    assert store.add(conn, "b").priority == "medium"
    assert [t.priority for t in store.tasks(conn)] == ["high", "medium"]


def test_an_unknown_priority_is_refused_and_adds_nothing(conn):
    with pytest.raises(store.TaskError, match="low, medium, high"):
        store.add(conn, "a", priority="urgent")
    assert store.tasks(conn, include_done=True) == []


def test_edit_strips_the_new_title_and_keeps_everything_else(conn):
    task = store.add(conn, "buy mlik", "high")
    store.complete(conn, task.id)
    edited = store.edit(conn, task.id, "  buy milk ")
    assert edited.title == "buy milk"
    assert store.tasks(conn, include_done=True) == [edited]
    assert (edited.id, edited.done, edited.created_at, edited.priority) == (
        task.id,
        True,
        task.created_at,
        "high",
    )


def test_editing_a_missing_task_or_to_an_empty_title_is_refused(conn):
    task = store.add(conn, "a")
    with pytest.raises(store.TaskError, match="no task #99"):
        store.edit(conn, 99, "b")
    with pytest.raises(store.TaskError, match="needs a title"):
        store.edit(conn, task.id, "   ")
    assert store.tasks(conn) == [task]


def test_get_returns_one_task_and_refuses_a_missing_id(conn):
    store.add(conn, "buy milk", "high")
    task = store.get(conn, 1)
    assert (task.id, task.title, task.priority, task.done) == (1, "buy milk", "high", False)
    with pytest.raises(store.TaskError, match="no task #9"):
        store.get(conn, 9)


def test_tasks_filters_by_priority_with_and_without_include_done(conn):
    a = store.add(conn, "a", "high")
    store.add(conn, "b", "low")
    c = store.add(conn, "c", "high")
    store.complete(conn, a.id)
    assert [t.id for t in store.tasks(conn, priority="high")] == [c.id]
    assert [t.id for t in store.tasks(conn, include_done=True, priority="high")] == [a.id, c.id]
    assert store.tasks(conn, priority="medium") == []


def test_tasks_search_matches_a_case_insensitive_substring_of_the_title(conn):
    a = store.add(conn, "pay rent", "high")
    store.add(conn, "buy milk")
    c = store.add(conn, "Rent receipt", "low")
    d = store.add(conn, "parent meeting")
    store.complete(conn, d.id)
    assert [t.id for t in store.tasks(conn, search="RENT")] == [a.id, c.id]
    assert [t.id for t in store.tasks(conn, include_done=True, search="rent")] == [a.id, c.id, d.id]
    assert [t.id for t in store.tasks(conn, priority="high", search="rent")] == [a.id]
    assert store.tasks(conn, search="r%t") == []


def test_set_priority_changes_only_the_priority(conn):
    task = store.add(conn, "a")
    store.complete(conn, task.id)
    changed = store.set_priority(conn, task.id, "high")
    assert changed == store.Task(task.id, "a", True, task.created_at, "high")
    assert store.tasks(conn, include_done=True) == [changed]


def test_set_priority_on_a_missing_task_or_to_an_unknown_one_is_refused(conn):
    task = store.add(conn, "a")
    with pytest.raises(store.TaskError, match="no task #99"):
        store.set_priority(conn, 99, "high")
    with pytest.raises(store.TaskError, match="low, medium, high"):
        store.set_priority(conn, task.id, "urgent")
    assert store.tasks(conn) == [task]
