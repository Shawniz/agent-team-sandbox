import re
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest


def add_aged(tmp_path, now, title, ago, done=False, priority="medium"):
    """Insert a task into the CLI's database created `ago` before `now`."""
    created = (now - ago).isoformat(timespec="seconds")
    with sqlite3.connect(tmp_path / "cli.db") as conn:
        conn.execute(
            "INSERT INTO tasks (title, created_at, done, priority) VALUES (?, ?, ?, ?)",
            (title, created, done, priority),
        )


def test_add_list_done(run):
    assert run("add", "buy", "milk") == (0, "Added #1: buy milk\n", "")
    run("add", "call", "mum")
    assert run("done", "1") == (0, "Completed #1\n", "")
    assert run("list")[1] == "[ ] #2 (medium, 0m) call mum\n"
    assert run("list", "--all")[1] == "[x] #1 (medium, 0m) buy milk\n[ ] #2 (medium, 0m) call mum\n"


def test_errors_go_to_stderr_with_exit_1(run):
    assert run("rm", "5") == (1, "", "tasks: no task #5\n")
    assert run("add", " ") == (1, "", "tasks: a task needs a title\n")


def test_done_on_a_missing_task_fails_like_rm_and_changes_nothing(run):
    run("add", "buy", "milk")
    assert run("done", "99") == (1, "", "tasks: no task #99\n")
    assert run("list", "--all")[1] == "[ ] #1 (medium, 0m) buy milk\n"


def test_add_with_a_priority_shows_it_in_the_list(run):
    assert run("add", "--priority", "high", "buy", "milk") == (0, "Added #1: buy milk\n", "")
    assert run("list")[1] == "[ ] #1 (high, 0m) buy milk\n"


def test_add_without_a_priority_is_medium(run):
    run("add", "buy", "milk")
    assert run("list")[1] == "[ ] #1 (medium, 0m) buy milk\n"


def test_an_unknown_priority_exits_2_names_the_choices_and_adds_nothing(run):
    with pytest.raises(SystemExit) as exc:
        run("add", "--priority", "urgent", "buy", "milk")
    assert exc.value.code == 2
    _, out, err = run("list", "--all")
    assert out == ""
    assert all(p in err for p in ("low", "medium", "high"))


def test_tasks_keep_id_order_each_with_its_own_priority(run):
    for p in ("low", "high", "medium"):
        run("add", "--priority", p, f"task {p}")
    expected = (
        "[ ] #1 (low, 0m) task low\n[ ] #2 (high, 0m) task high\n[ ] #3 (medium, 0m) task medium\n"
    )
    assert run("list")[1] == expected
    assert run("list", "--all")[1] == expected


def test_a_database_from_before_priorities_lists_its_tasks_as_medium(run, tmp_path, old_db):
    old_db(tmp_path / "cli.db")
    assert run("list")[1] == "[ ] #1 (medium, 0m) buy milk\n"


def test_a_task_over_a_day_old_shows_its_age_in_whole_days(run, tmp_path, now):
    run("list")  # creates the database
    add_aged(tmp_path, now, "old", timedelta(days=3, hours=5))
    add_aged(tmp_path, now, "older", timedelta(days=45))
    assert run("list")[1] == "[ ] #1 (medium, 3d) old\n[ ] #2 (medium, 45d) older\n"


def test_a_task_exactly_24_hours_old_shows_1d(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "a day", timedelta(hours=24))
    assert run("list")[1] == "[ ] #1 (medium, 1d) a day\n"


def test_ages_under_a_day_show_hours_or_minutes_rounded_down(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "a", timedelta(hours=2, minutes=59))
    add_aged(tmp_path, now, "b", timedelta(minutes=59))
    add_aged(tmp_path, now, "c", timedelta(hours=23, minutes=59))
    expected = "[ ] #1 (medium, 2h) a\n[ ] #2 (medium, 59m) b\n[ ] #3 (medium, 23h) c\n"
    assert run("list")[1] == expected


def test_a_brand_new_or_future_dated_task_shows_0m(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "new", timedelta(seconds=30))
    add_aged(tmp_path, now, "future", -timedelta(hours=2))
    assert run("list") == (0, "[ ] #1 (medium, 0m) new\n[ ] #2 (medium, 0m) future\n", "")


def test_finished_tasks_show_their_age_with_all(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "done one", timedelta(days=2), done=True)
    assert run("list")[1] == ""
    assert run("list", "--all")[1] == "[x] #1 (medium, 2d) done one\n"


def test_edit_changes_the_title_and_keeps_id_priority_and_age(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "buy mlik", timedelta(days=2), priority="high")
    assert run("edit", "1", "buy", "milk") == (0, "Edited #1: buy milk\n", "")
    assert run("list")[1] == "[ ] #1 (high, 2d) buy milk\n"


def test_edit_keeps_a_finished_task_finished(run):
    run("add", "old", "title")
    run("done", "1")
    run("edit", "1", "new", "title")
    assert run("list", "--all")[1] == "[x] #1 (medium, 0m) new title\n"


def test_edit_on_a_missing_task_fails_and_changes_nothing(run):
    run("add", "buy", "milk")
    assert run("edit", "9", "anything") == (1, "", "tasks: no task #9\n")
    assert run("list", "--all")[1] == "[ ] #1 (medium, 0m) buy milk\n"


def test_edit_to_a_blank_title_fails_and_keeps_the_old_title(run):
    run("add", "buy", "milk")
    assert run("edit", "1", "   ") == (1, "", "tasks: a task needs a title\n")
    assert run("list")[1] == "[ ] #1 (medium, 0m) buy milk\n"


def test_show_prints_an_open_tasks_id_title_priority_and_status(run):
    run("add", "first")
    run("add", "second")
    run("add", "--priority", "high", "buy", "milk")
    code, out, err = run("show", "3")
    assert (code, err) == (0, "")
    assert out.splitlines()[:3] == ["#3: buy milk", "Priority: high", "Status: open"]


def test_show_prints_when_the_task_was_added_after_its_status(run, tmp_path):
    run("list")  # creates the database
    added = datetime(2026, 12, 13, 18, 52, 41, tzinfo=UTC)
    for title, days_before in (("first", 2), ("second", 1), ("buy milk", 0)):
        add_aged(tmp_path, added, title, timedelta(days=days_before), priority="high")
    assert run("show", "3") == (
        0,
        "#3: buy milk\nPriority: high\nStatus: open\nAdded: 2026-12-13 18:52 UTC\n",
        "",
    )


def test_show_marks_a_finished_task_done(run):
    run("add", "buy", "milk")
    run("done", "1")
    assert run("show", "1")[1].splitlines()[2] == "Status: done"


def test_show_on_a_missing_task_fails_with_nothing_on_stdout(run):
    assert run("show", "99") == (1, "", "tasks: no task #99\n")


def test_list_priority_shows_only_open_tasks_of_that_priority_in_order(run):
    for title, p in [("a", "high"), ("b", "low"), ("c", "high"), ("d", "medium"), ("e", "high")]:
        run("add", "--priority", p, title)
    run("done", "3")
    assert run("list", "--priority", "high") == (
        0,
        "[ ] #1 (high, 0m) a\n[ ] #5 (high, 0m) e\n",
        "",
    )


def test_list_priority_with_all_includes_finished_tasks_of_that_priority_only(run):
    for title, p in [("a", "high"), ("b", "high"), ("c", "low"), ("d", "medium")]:
        run("add", "--priority", p, title)
    run("done", "1")
    run("done", "3")
    assert run("list", "--priority", "high", "--all")[1] == (
        "[x] #1 (high, 0m) a\n[ ] #2 (high, 0m) b\n"
    )


def test_list_priority_with_no_matching_tasks_prints_nothing_and_exits_0(run):
    run("add", "--priority", "high", "a")
    run("add", "--priority", "medium", "b")
    assert run("list", "--priority", "low") == (0, "", "")


def test_list_search_shows_open_tasks_whose_title_contains_the_text_in_id_order(run):
    for title in ["pay rent", "buy milk", "Rent receipt"]:
        run("add", title)
    assert run("list", "--search", "rent") == (
        0,
        "[ ] #1 (medium, 0m) pay rent\n[ ] #3 (medium, 0m) Rent receipt\n",
        "",
    )


def test_list_search_shows_finished_tasks_only_with_all(run):
    run("add", "pay rent")
    run("done", "1")
    assert run("list", "--search", "rent") == (0, "", "")
    assert run("list", "--search", "rent", "--all")[1] == "[x] #1 (medium, 0m) pay rent\n"


def test_list_search_combines_with_priority(run):
    run("add", "--priority", "high", "pay rent")
    run("add", "--priority", "low", "rent receipt")
    assert run("list", "--search", "rent", "--priority", "high")[1] == (
        "[ ] #1 (high, 0m) pay rent\n"
    )


def test_list_search_with_no_matching_title_prints_nothing_and_exits_0(run):
    run("add", "pay rent")
    assert run("list", "--search", "xyz") == (0, "", "")


def test_list_unknown_priority_fails_names_the_choices_and_prints_no_tasks(run, capsys):
    run("add", "--priority", "high", "a")
    with pytest.raises(SystemExit) as exc:
        run("list", "--priority", "urgent")
    out, err = capsys.readouterr()
    assert exc.value.code != 0
    assert out == ""
    assert all(p in err for p in ("low", "medium", "high"))


def add_mixed_priorities(run):
    """Open tasks #1 (low), #2 (high), #3 (medium) and #4 (high)."""
    for title, p in [("a", "low"), ("b", "high"), ("c", "medium"), ("d", "high")]:
        run("add", "--priority", p, title)


def test_list_sort_priority_shows_high_then_medium_then_low_oldest_first_within(run):
    add_mixed_priorities(run)
    assert run("list", "--sort", "priority") == (
        0,
        "[ ] #2 (high, 0m) b\n[ ] #4 (high, 0m) d\n[ ] #3 (medium, 0m) c\n[ ] #1 (low, 0m) a\n",
        "",
    )


def test_list_without_sort_keeps_id_order(run):
    add_mixed_priorities(run)
    assert [line.split()[2] for line in run("list")[1].splitlines()] == ["#1", "#2", "#3", "#4"]


def test_list_sort_priority_with_all_puts_finished_tasks_in_their_priority_position(run):
    add_mixed_priorities(run)
    run("done", "2")
    assert run("list", "--sort", "priority", "--all")[1] == (
        "[x] #2 (high, 0m) b\n[ ] #4 (high, 0m) d\n[ ] #3 (medium, 0m) c\n[ ] #1 (low, 0m) a\n"
    )


def test_list_unknown_sort_fails_names_priority_and_prints_no_tasks(run, capsys):
    add_mixed_priorities(run)
    with pytest.raises(SystemExit) as exc:
        run("list", "--sort", "size")
    out, err = capsys.readouterr()
    assert exc.value.code != 0
    assert out == ""
    assert re.search(r"--sort: invalid choice: .*choose from .*priority", err)


def test_priority_changes_it_and_keeps_id_title_and_age(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "file taxes", timedelta(days=2))
    assert run("priority", "1", "high") == (0, "Priority of #1: high\n", "")
    assert run("list")[1] == "[ ] #1 (high, 2d) file taxes\n"


def test_priority_keeps_a_finished_task_finished(run):
    run("add", "buy", "milk")
    run("done", "1")
    run("priority", "1", "low")
    assert run("list", "--all")[1] == "[x] #1 (low, 0m) buy milk\n"


def test_priority_on_a_missing_task_fails_and_changes_nothing(run):
    run("add", "buy", "milk")
    assert run("priority", "99", "high") == (1, "", "tasks: no task #99\n")
    assert run("list", "--all")[1] == "[ ] #1 (medium, 0m) buy milk\n"


def test_an_unknown_priority_is_refused_and_keeps_the_old_one(run):
    run("add", "buy", "milk")
    with pytest.raises(SystemExit) as exc:
        run("priority", "1", "urgent")
    assert exc.value.code != 0
    _, out, err = run("list")
    assert out == "[ ] #1 (medium, 0m) buy milk\n"
    assert all(p in err for p in ("low", "medium", "high"))


def test_reopen_makes_a_finished_task_open_keeping_id_title_priority_and_age(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "file taxes", timedelta(days=2), done=True, priority="high")
    assert run("reopen", "1") == (0, "Reopened #1\n", "")
    assert run("list")[1] == "[ ] #1 (high, 2d) file taxes\n"


def test_reopen_on_an_open_task_succeeds_and_changes_nothing(run, tmp_path, now):
    run("list")
    add_aged(tmp_path, now, "file taxes", timedelta(days=2), priority="low")
    assert run("reopen", "1")[0] == 0
    assert run("list", "--all")[1] == "[ ] #1 (low, 2d) file taxes\n"


def test_reopen_on_a_missing_task_fails_and_changes_nothing(run):
    run("add", "buy", "milk")
    run("done", "1")
    assert run("reopen", "99") == (1, "", "tasks: no task #99\n")
    assert run("list", "--all")[1] == "[x] #1 (medium, 0m) buy milk\n"
