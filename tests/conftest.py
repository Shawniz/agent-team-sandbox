import pytest

from tasks import db


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "tasks.db")
    yield c
    c.close()


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    """Run the CLI against a temporary database; returns (exit code, stdout, stderr)."""
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "cli.db"))

    def run(*argv):
        from tasks import cli

        code = cli.main(list(argv))
        out, err = capsys.readouterr()
        return code, out, err

    return run
