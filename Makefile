.PHONY: check lint fix

check:  ## everything CI runs
	uv run ruff format --check .
	uv run ruff check .
	uv run pytest -q

lint:
	uv run ruff check .

fix:
	uv run ruff format .
	uv run ruff check --fix .
