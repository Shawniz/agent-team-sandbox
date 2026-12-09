"""The `tasks` command."""

from __future__ import annotations

import argparse
import sys

from tasks import db, store


def _attach_due_value(argv: list[str]) -> list[str]:
    """Rewrite `--due X` as `--due=X`, so a value starting with "-" reaches the date check.

    Only options before an end-of-options `--` are rewritten; after it, `--due` is title text.
    """
    out = list(argv)
    options = out[: out.index("--")] if "--" in out else out
    if "--due" in options[:-1]:
        i = out.index("--due")
        out[i : i + 2] = [f"--due={out[i + 1]}"]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tasks", description="a small to-do list")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="add a task")
    add.add_argument("title", nargs="+")
    add.add_argument("--due", metavar="YYYY-MM-DD", help="the date the task is due")
    ls = sub.add_parser("list", help="list open tasks")
    ls.add_argument("--all", action="store_true", help="include finished tasks")
    for name, text in [("done", "mark a task finished"), ("rm", "remove a task")]:
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("id", type=int)
    args = parser.parse_args(_attach_due_value(sys.argv[1:] if argv is None else argv))

    conn = db.connect(db.default_path())
    try:
        if args.command == "add":
            task = store.add(conn, " ".join(args.title), due=args.due)
            print(f"Added #{task.id}: {task.title}")
        elif args.command == "list":
            for task in store.tasks(conn, include_done=args.all):
                due = f" (due {task.due})" if task.due else ""
                print(f"[{'x' if task.done else ' '}] #{task.id} {task.title}{due}")
        elif args.command == "done":
            store.complete(conn, args.id)
            print(f"Completed #{args.id}")
        elif args.command == "rm":
            store.remove(conn, args.id)
            print(f"Removed #{args.id}")
    except store.TaskError as e:
        print(f"tasks: {e}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0
