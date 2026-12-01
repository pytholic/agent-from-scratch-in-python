# agent-from-scratch-in-python

A framework-free agent in Python, built from scratch to learn how agents work.
It answers business questions over a small set of public documents and cites its sources.
No LangChain, no LangGraph, no agent SDK. Only an OpenAI-compatible client.

## Planned design

Nothing below is implemented yet.

- **Agent loop:** an async generator that yields events (`LLMCall`, `ToolCall`, `ToolResult`, `Stop`). The events are a Pydantic discriminated union.
- **Tools:** `search_docs`, `read_section`, `calculate`. Registered with a `@tool` decorator.
- **Model client:** a `Protocol`. The first implementation is OpenAI-compatible (OpenAI API, or any endpoint with the same format).
- **Tracer:** a context manager that writes one JSONL trace per run. It records the run id, question, model, events, stop reason, final answer with sources, usage and duration.
- Retrieval: v0 BM25 over chunked docs; v1 reuse chunker/embedder/NumPy store from https://github.com/pytholic/rag-from-scratch behind a Retriever Protocol.

## Setup

Install [uv](https://github.com/astral-sh/uv), then:

```bash
make setup
```

This installs the dependencies and the git hooks (with [prek](https://github.com/j178/prek)).
Copy `.env.sample` to `.env` and fill in the values. Never commit `.env`.

## Development

```bash
make check      # Lint, type check and tests (same as CI)
make help       # All commands
```

## License

MIT
