import pytest


def test_add_list_done(run):
    assert run("add", "buy", "milk") == (0, "Added #1: buy milk\n", "")
    run("add", "call", "mum")
    assert run("done", "1") == (0, "Completed #1\n", "")
    assert run("list")[1] == "[ ] #2 call mum\n"
    assert run("list", "--all")[1] == "[x] #1 buy milk\n[ ] #2 call mum\n"


def test_errors_go_to_stderr_with_exit_1(run):
    assert run("rm", "5") == (1, "", "tasks: no task #5\n")
    assert run("add", " ") == (1, "", "tasks: a task needs a title\n")


def test_done_on_a_missing_task_fails_like_rm_and_changes_nothing(run):
    run("add", "buy", "milk")
    assert run("done", "99") == (1, "", "tasks: no task #99\n")
    assert run("list", "--all")[1] == "[ ] #1 buy milk\n"


def test_add_with_due_shows_it_in_list(run):
    assert run("add", "buy", "milk", "--due", "2026-12-31") == (0, "Added #1: buy milk\n", "")
    assert run("list")[1] == "[ ] #1 buy milk (due 2026-12-31)\n"


def test_add_without_due_lists_as_before(run):
    run("add", "buy", "milk")
    assert run("list")[1] == "[ ] #1 buy milk\n"


def test_a_title_after_double_dash_is_kept_literally_even_if_it_looks_like_due(run):
    assert run("add", "--", "--due", "tomorrow") == (0, "Added #1: --due tomorrow\n", "")
    assert run("list")[1] == "[ ] #1 --due tomorrow\n"


@pytest.mark.parametrize("bad", ["31/12/2026", "2026-02-30", "2026-1-5", "20261231", "-0001-01-01"])
def test_an_invalid_due_date_is_refused_and_nothing_is_stored(run, bad):
    code, out, err = run("add", "buy", "milk", "--due", bad)
    assert (code, out) == (1, "")
    assert err.startswith("tasks: ") and "YYYY-MM-DD" in err
    assert run("list", "--all")[1] == ""


def test_a_finished_task_with_due_shows_it_in_list_all(run):
    run("add", "buy", "milk", "--due", "2026-12-31")
    run("done", "1")
    assert run("list", "--all")[1] == "[x] #1 buy milk (due 2026-12-31)\n"
