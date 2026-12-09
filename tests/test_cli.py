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
