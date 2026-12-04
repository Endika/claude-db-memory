RUN := uv run --locked

.PHONY: install lint format format-check types test mutation check test-cov clean

install:
	uv sync --locked

lint:
	$(RUN) ruff check .

format:
	$(RUN) ruff check --fix .
	$(RUN) ruff format .

format-check:
	$(RUN) ruff format --check .

types:
	$(RUN) mypy

test:
	$(RUN) pytest -q

mutation:
	$(RUN) mutmut run
	test -z "$$($(RUN) mutmut results)"

check: lint format-check types test

test-cov:
	$(RUN) pytest --cov=claude_db_memory --cov-report=term-missing

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov dist build *.egg-info .venv mutants
	find . -type d -name __pycache__ -exec rm -rf {} +
