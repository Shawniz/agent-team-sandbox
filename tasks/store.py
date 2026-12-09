"""Tasks: add, list, complete and remove them."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, date, datetime


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    done: bool
    created_at: str
    due: str | None = None


class TaskError(Exception):
    """A request that can't be carried out, such as an empty title."""


def _task(row: sqlite3.Row) -> Task:
    return Task(row["id"], row["title"], bool(row["done"]), row["created_at"], row["due"])


def _check_due(due: str) -> None:
    try:
        valid = date.fromisoformat(due).isoformat() == due
    except ValueError:
        valid = False
    if not valid:
        raise TaskError(f"due date {due!r} is not a valid YYYY-MM-DD date")


def add(conn: sqlite3.Connection, title: str, due: str | None = None) -> Task:
    """Add a task; due, if given, must be a calendar date written YYYY-MM-DD."""
    title = title.strip()
    if not title:
        raise TaskError("a task needs a title")
    if due is not None:
        _check_due(due)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, created_at, due) VALUES (?, ?, ?)", (title, now, due)
        )
    return Task(cur.lastrowid, title, False, now, due)


def tasks(conn: sqlite3.Connection, *, include_done: bool = False) -> list[Task]:
    """Open tasks, oldest first; with include_done, finished ones too."""
    query = "SELECT * FROM tasks"
    if not include_done:
        query += " WHERE done = 0"
    return [_task(row) for row in conn.execute(query + " ORDER BY id")]


def complete(conn: sqlite3.Connection, task_id: int) -> None:
    with conn:
        cur = conn.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
    if cur.rowcount == 0:
        raise TaskError(f"no task #{task_id}")


def remove(conn: sqlite3.Connection, task_id: int) -> None:
    with conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    if cur.rowcount == 0:
        raise TaskError(f"no task #{task_id}")
