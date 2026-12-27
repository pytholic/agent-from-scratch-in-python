# CLAUDE.md

Guidance for Claude Code in this repository.

## Project

agent-from-scratch-in-python: a framework-free agent in Python, built from scratch to learn how agents work. It answers business questions over a small set of public documents and cites its sources. No LangChain, no LangGraph, no agent SDK. Only an OpenAI-compatible client. Package code is in `src/agent_from_scratch/`. Tests are in `tests/`.

## Commands

```bash
make setup        # Install dependencies and git hooks
make check        # Lint, type check and tests (same as CI)
make test         # All tests
make lint         # All git hooks on all files (prek)
make format       # Format with ruff
make typecheck    # Pyright
uv run pytest tests/unit/test_x.py -xvs   # One test file
```

## Conventions

- Python 3.14+, type hints on all functions in `src/`, pyright standard mode.
- `src/` layout: one package in `src/agent_from_scratch/`, flat modules.
- Google-style docstrings where they help (not required). Ruff for lint and format, line length 100.
- uv for packages. Add packages with `uv add`, dev tools with `uv add --group dev`.
- Tests: pytest, with `tests/unit/` and `tests/integration/`.
- Writing or changing tests: always invoke the `write-tests` skill first, even when the request is short ("go ahead", "add tests"). Reviewing Python code or tests: invoke `python-code-review`.
- Git hooks: use `prek`, never `pre-commit`. The config file stays `.pre-commit-config.yaml`.
- Secrets go in `.env` (see `.env.sample`). Never commit `.env`.
- Git: commit and push directly to `main`. Do not create branches.

## Architecture

The agent loop, model client, tracer, `@tool` decorator, indexing, retrieval and the three tools are written. The entry points (`main.py`, the system prompt) are not written yet; see the HAC task "agent loop v0".

- **Agent loop:** an async generator that yields events (`LLMCall`, `ToolCall`, `ToolResult`, `Stop`). The events are a Pydantic discriminated union.
- **Tools:** `search_docs`, `read_chunk`, `calculate`. Registered with a `@tool` decorator.
- **Model client:** a `Protocol`. First implementation is OpenAI-compatible (OpenAI API, or the company GLM endpoint, which uses the same format).
- **Tracer:** a context manager that writes one JSONL trace per run: `run_id`, `question`, `model`, `events`, `stop_reason` (`final_answer` | `step_limit` | `error`), `error`, `final_answer` (`answer`, `sources`), `usage` (`llm_calls`, `tool_calls`, `input_tokens`, `output_tokens`) and `duration_ms`.
- Retrieval: v0 BM25 over chunked docs; v1 reuse chunker/embedder/NumPy store from https://github.com/pytholic/rag-from-scratch behind a Retriever Protocol.

Rules: no agent framework. Runtime deps are `openai`, `pydantic` and `python-dotenv`. Tests are async (`asyncio_mode = "auto"`).

## HAC — Human-Agent Context

This repo uses `.hac/` as shared working memory. It is tracked in git.
Use the `hac-init` skill for all HAC work (`/plugin install hac-init@pytholic-skills`).

- **Session start:** read `.hac/tasks.md`, then the task file of your task.
- **New non-trivial work:** add a task line to `.hac/tasks.md`. For multi-step work, also create a task file in `.hac/tasks/`.
- **Task done:** append a record to `.hac/log/YYYY-MM.md`, remove the task line and delete the task file.
- **Design decisions:** append to `.hac/decisions.md`.
