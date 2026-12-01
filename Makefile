SHELL := bash
PACKAGE := agent_from_scratch

.PHONY: help setup hooks test test-unit test-cov lint format typecheck check clean

help: ##- Show this help.
	@grep -E '^[a-zA-Z_-]+:.*##-' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*##- "}; {printf "  %-12s %s\n", $$1, $$2}'

setup: ##- Install dependencies and git hooks.
	uv sync --group dev
	uv run prek install
	@echo "Done. Activate with: source .venv/bin/activate"

hooks: ##- Install git hooks with prek.
	uv run prek install

test: ##- Run all tests.
	uv run pytest

test-unit: ##- Run unit tests only.
	uv run pytest tests/unit

test-cov: ##- Run tests with a coverage report.
	uv run pytest --cov=$(PACKAGE) --cov-report=term-missing

lint: ##- Run all hooks (ruff, format, markdown, spelling, YAML) on all files.
	uv run prek run --all-files

format: ##- Format code with ruff.
	uv run ruff format .
	uv run ruff check --fix .

typecheck: ##- Run pyright.
	uv run pyright

check: lint typecheck test ##- Run lint, typecheck and tests (same as CI).

clean: ##- Remove cache and build files.
	@find . -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".ruff_cache" \) -prune -exec rm -rf {} +
	@rm -rf .coverage htmlcov dist build
