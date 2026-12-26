"""Tasks: add, get, list, edit, reprioritise, complete, reopen and remove them."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, date, datetime

PRIORITIES = ("low", "medium", "high")


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    done: bool
    created_at: str
    priority: str
    due: str | None = None


class TaskError(Exception):
    """A request that can't be carried out, such as an empty title."""


def _task(row: sqlite3.Row) -> Task:
    return Task(
        row["id"], row["title"], bool(row["done"]), row["created_at"], row["priority"], row["due"]
    )


def _title(title: str) -> str:
    """The title trimmed; refused if nothing is left."""
    title = title.strip()
    if not title:
        raise TaskError("a task needs a title")
    return title


def _check_priority(priority: str) -> None:
    if priority not in PRIORITIES:
        raise TaskError(f"priority must be one of {', '.join(PRIORITIES)}")


def _check_due(due: str) -> None:
    """Refuse anything but a real date written exactly as YYYY-MM-DD."""
    try:
        valid = date.fromisoformat(due).isoformat() == due
    except ValueError:
        valid = False
    if not valid:
        raise TaskError("due date must be a real date in the form YYYY-MM-DD")


def add(
    conn: sqlite3.Connection, title: str, priority: str = "medium", due: str | None = None
) -> Task:
    title = _title(title)
    _check_priority(priority)
    if due is not None:
        _check_due(due)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, created_at, priority, due) VALUES (?, ?, ?, ?)",
            (title, now, priority, due),
        )
    return Task(cur.lastrowid, title, False, now, priority, due)


def get(conn: sqlite3.Connection, task_id: int) -> Task:
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise TaskError(f"no task #{task_id}")
    return _task(row)


def tasks(
    conn: sqlite3.Connection, *, include_done: bool = False, priority: str | None = None
) -> list[Task]:
    """Open tasks, oldest first; with include_done, finished ones too; with priority, only those."""
    where, params = [], []
    if not include_done:
        where.append("done = 0")
    if priority is not None:
        where.append("priority = ?")
        params.append(priority)
    query = "SELECT * FROM tasks" + (" WHERE " + " AND ".join(where) if where else "")
    return [_task(row) for row in conn.execute(query + " ORDER BY id", params)]


def edit(conn: sqlite3.Connection, task_id: int, title: str) -> Task:
    """Give a task a new title, keeping its id, priority, age and done state."""
    title = _title(title)
    with conn:
        conn.execute("UPDATE tasks SET title = ? WHERE id = ?", (title, task_id))
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise TaskError(f"no task #{task_id}")
    return _task(row)


def set_priority(conn: sqlite3.Connection, task_id: int, priority: str) -> Task:
    """Give a task a new priority, keeping its id, title, age and done state."""
    _check_priority(priority)
    with conn:
        conn.execute("UPDATE tasks SET priority = ? WHERE id = ?", (priority, task_id))
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise TaskError(f"no task #{task_id}")
    return _task(row)


def _set_done(conn: sqlite3.Connection, task_id: int, done: bool) -> None:
    with conn:
        cur = conn.execute("UPDATE tasks SET done = ? WHERE id = ?", (done, task_id))
    if cur.rowcount == 0:
        raise TaskError(f"no task #{task_id}")


def complete(conn: sqlite3.Connection, task_id: int) -> None:
    _set_done(conn, task_id, True)


def reopen(conn: sqlite3.Connection, task_id: int) -> None:
    """Mark a task open again, keeping its id, title, priority and age."""
    _set_done(conn, task_id, False)


def remove(conn: sqlite3.Connection, task_id: int) -> None:
    with conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    if cur.rowcount == 0:
        raise TaskError(f"no task #{task_id}")
