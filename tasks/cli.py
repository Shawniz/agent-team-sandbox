"""The `tasks` command."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime

from tasks import db, store


def _now() -> datetime:
    """The time `list` measures ages from."""
    return datetime.now(UTC)


def _age(created_at: str, now: datetime) -> str:
    """How long ago created_at was, in the largest whole unit: 45d, 2h or 59m (never below 0m)."""
    minutes = max(0, int((now - datetime.fromisoformat(created_at)).total_seconds()) // 60)
    if minutes >= 24 * 60:
        return f"{minutes // (24 * 60)}d"
    if minutes >= 60:
        return f"{minutes // 60}h"
    return f"{minutes}m"


def _added(created_at: str) -> str:
    """created_at as a UTC date and time to the minute: 2026-12-13 18:52 UTC."""
    return datetime.fromisoformat(created_at).astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tasks", description="a small to-do list")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="add a task")
    add.add_argument("title", nargs="+")
    add.add_argument("--priority", choices=store.PRIORITIES, default="medium")
    edit = sub.add_parser("edit", help="change a task's title")
    edit.add_argument("id", type=int)
    edit.add_argument("title", nargs="+")
    prio = sub.add_parser("priority", help="change a task's priority")
    prio.add_argument("id", type=int)
    prio.add_argument("priority", choices=store.PRIORITIES)
    ls = sub.add_parser("list", help="list open tasks")
    ls.add_argument("--all", action="store_true", help="include finished tasks")
    ls.add_argument("--priority", choices=store.PRIORITIES, help="only tasks of this priority")
    ls.add_argument("--sort", choices=store.SORTS, help="order by this instead of age")
    ls.add_argument("--search", metavar="TEXT", help="only tasks whose title contains TEXT")
    for name, text in [
        ("show", "show one task"),
        ("done", "mark a task finished"),
        ("reopen", "mark a finished task open again"),
        ("rm", "remove a task"),
    ]:
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("id", type=int)
    args = parser.parse_args(argv)

    conn = db.connect(db.default_path())
    try:
        if args.command == "add":
            task = store.add(conn, " ".join(args.title), args.priority)
            print(f"Added #{task.id}: {task.title}")
        elif args.command == "list":
            now = _now()
            for task in store.tasks(
                conn,
                include_done=args.all,
                priority=args.priority,
                search=args.search,
                sort=args.sort,
            ):
                mark = "x" if task.done else " "
                age = _age(task.created_at, now)
                print(f"[{mark}] #{task.id} ({task.priority}, {age}) {task.title}")
        elif args.command == "show":
            task = store.get(conn, args.id)
            print(f"#{task.id}: {task.title}")
            print(f"Priority: {task.priority}")
            print(f"Status: {'done' if task.done else 'open'}")
            print(f"Added: {_added(task.created_at)}")
        elif args.command == "edit":
            task = store.edit(conn, args.id, " ".join(args.title))
            print(f"Edited #{task.id}: {task.title}")
        elif args.command == "priority":
            task = store.set_priority(conn, args.id, args.priority)
            print(f"Priority of #{task.id}: {task.priority}")
        elif args.command == "done":
            store.complete(conn, args.id)
            print(f"Completed #{args.id}")
        elif args.command == "reopen":
            store.reopen(conn, args.id)
            print(f"Reopened #{args.id}")
        elif args.command == "rm":
            store.remove(conn, args.id)
            print(f"Removed #{args.id}")
    except store.TaskError as e:
        print(f"tasks: {e}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0
