# tasks

A small to-do list for the terminal, stored in SQLite. This repo is the agent team's
sandbox: a real but tiny project for its dry runs.

```bash
uv run tasks add buy milk     # Added #1: buy milk
uv run tasks add --priority high pay rent  # --priority low|medium|high, default medium
uv run tasks list             # open tasks; --all includes finished ones
uv run tasks show 1           # #1: buy milk / Priority: medium / Status: open
uv run tasks list --priority high --all    # only high; combines with --all
uv run tasks list --sort priority          # high, then medium, then low; oldest first within
uv run tasks list --search <text>          # titles containing text, any case; combines
uv run tasks edit 1 oat milk  # Edited #1: oat milk
uv run tasks priority 1 high  # Priority of #1: high
uv run tasks done 1
uv run tasks reopen 1         # Reopened #1: marks a finished task open again
uv run tasks rm 1
```

The database is `~/.tasks.db`, or `$TASKS_DB`. Its schema is built from `migrations/*.sql`,
applied once each in name order.

Develop: `make check` runs everything CI runs; `make fix` formats and fixes lint.
