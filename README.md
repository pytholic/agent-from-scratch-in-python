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

## References

Read for ideas only. The code here is written from scratch.

- Dibia, *Designing Multi-Agent Systems*, Part 4 (the domain blueprint). Reference code: [victordibia/designing-multiagent-systems](https://github.com/victordibia/designing-multiagent-systems), package `picoagents/src/picoagents/`:
  - `types.py`, `messages.py`: event and message models.
  - `tools/_base.py`: tool base class and schema.
  - `agents/_base.py`: the agent loop.
- [OpenAI Agents SDK: Streaming](https://openai.github.io/openai-agents-python/streaming/) and [Tracing](https://openai.github.io/openai-agents-python/tracing/): run items, stream events and spans in a framework with a loop like ours.
- [OpenAI: Streaming responses](https://platform.openai.com/docs/guides/streaming-responses): the typed event stream of the Responses API.
- [LangGraph: Streaming](https://langchain-ai.github.io/langgraph/concepts/streaming/): stream modes instead of typed events.
- [Event Sourcing (Fowler)](https://martinfowler.com/eaaDev/EventSourcing.html): record what happened as a list of events. The trace works the same way.
- [Pydantic: Unions](https://docs.pydantic.dev/latest/concepts/unions/) and [TypeAdapter](https://docs.pydantic.dev/latest/concepts/type_adapter/): discriminated unions for the event types.
- [Building effective agents (Anthropic)](https://www.anthropic.com/engineering/building-effective-agents): the agent loop and tools.
- [OpenTelemetry GenAI conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/): standard names, if traces go to Langfuse later.

## License

MIT
