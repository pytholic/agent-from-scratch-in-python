# agent-from-scratch-in-python

A framework-free agent in Python, built from scratch to learn how agents work.
It answers business questions over a small set of public documents and cites its sources.
No LangChain, no LangGraph, no agent SDK. Only an OpenAI-compatible client.

## Spec (v0)

**Domain.** The agent answers business questions about two chip companies, Nvidia and AMD.
The corpus is one annual report (Form 10-K) for each company:

| Company | Fiscal year | Period                   |
| ------- | ----------- | ------------------------ |
| Nvidia  | 2026        | 2025-01-27 to 2026-01-25 |
| AMD     | 2025        | 2024-12-29 to 2025-12-27 |

The filing text is not in git. [data/README.md](data/README.md) tells how to rebuild it, how the
questions were made, and which limits are known.

**Input and output.** The input is one question. The output is an answer and a list of sources.
If the reports do not have the answer, the agent must say so and must not guess.

**Tools.**

- `search_docs` finds the chunks that best match a query and returns their ids with short snippets.
- `read_section` returns the full text of one chunk, given its id.
- `calculate` evaluates an arithmetic expression, so that the model does not do the math itself.

**Retrieval.** Each report is split into chunks by heading and paragraph, up to a size limit.
BM25 ranks the chunks. It is a keyword score: a chunk ranks higher when it has more of the query
words, and rare words count more. v0 has no embeddings.

**Stop rule.** One step is one model call. A run stops for one of three reasons:

- `final_answer`: the model gives an answer and asks for no more tools.
- `step_limit`: the model has made 5 calls and has not answered.
- `error`: the model call fails, or the model returns no answer and no tool request.

A tool error does not stop the run. The error text goes back to the model.

**Test questions.** [data/questions.jsonl](data/questions.jsonl) has 10 questions with expected
answers: 3 lookups, 2 calculations, 3 comparisons and 2 that the reports cannot answer.

## Planned design

The agent loop, model client and tracer are done. Retrieval and the three tools are next.

```mermaid
flowchart TD
    Q[Question] --> L[Agent loop<br/>max 5 model calls]
    L -->|history + tool list| M[Model]
    M -->|tool request| T[Tools<br/>search_docs, read_section, calculate]
    T -->|result or error text| L
    M -->|final answer| A[Answer + sources]
    T -->|search and read| C[(10-K chunks<br/>BM25)]
    L -.->|events| R[Trace<br/>one JSONL line per run]
```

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
