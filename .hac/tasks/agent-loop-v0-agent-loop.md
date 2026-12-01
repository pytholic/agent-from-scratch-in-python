# agent-loop-v0 — Agent loop v0

**Owner:** @pytholic · **Created:** 2026-12-01 · **Ticket:** none
**Learning plan:** [Agent from scratch (Python)](https://app.notion.com/p/4283f9662ff981ef9ebafd73a5a6c56b) (Notion card)

## Goal

A working agent that answers a business question over a small set of public documents,
cites its sources, and writes one JSONL trace per run. No agent framework.

## Plan

Spec (from the Notion card, Step 2). Write it as a one-page spec in the README:

- [ ] Domain: business questions over unstructured documents (Dibia, Part 4). Choose a small public corpus, for example the annual reports or earnings-call transcripts of 3 to 5 companies. Make sure that the book's example fits a 2-week build. If it does not, make it smaller.
- [ ] Tools: start with `search_docs` (find passages), `read_section` (read one passage in full) and `calculate` (simple math). Write one sentence for each.
- [ ] Retrieval: retrieval is a tool. The agent decides when to search, and it can search more than one time. v0 uses BM25 over chunked documents. v1 adds embeddings behind the same `search_docs`.
- [ ] Stop rule. The agent stops when it gives a final answer or after 5 steps.
- [ ] 10 example questions. Write the expected answer for each. Use questions with exact answers, for example "What was company X's revenue in 2024?" or "Which company grew faster in 2024?"

### Build (in this order)

| # | Part | Design | Python idea to learn |
|---|---|---|---|
| 1 | Model access | OpenAI API, or the company GLM 5.3 deployment. Both use the OpenAI format. | — |
| 2 | Events | `LLMCall`, `ToolCall`, `ToolResult`, `Stop`. Pydantic discriminated union. | Data model |
| 3 | Model client | Protocol with one method. One OpenAI-format client; change only the base URL and model name. | Protocols |
| 4 | Tool registry | `@tool` decorator. It registers a function and builds its JSON schema. | Decorators |
| 5 | Agent loop | Async generator. It yields events. Step limit and stop reason. | Generators |
| 6 | Tracer | Context manager. It writes one JSONL record for each run. | Context managers |
| 7 | Retrieval | Chunk the documents one time at start. `Retriever` Protocol with one method. v0: BM25. v1: embeddings and a NumPy store from rag-from-scratch. | Protocols |
| 8 | Domain tools | `search_docs` and `read_section` use the retriever. `calculate` does simple math. | — |

Checklist:

- [ ] Quick check: one LLM call, one tool call and one structured output work on your chosen model. Do this before you write other code.
- [ ] Events
- [ ] Model client
- [ ] Tool registry
- [ ] Agent loop
- [ ] Tracer (optional mirror to Langfuse)
- [ ] Retrieval v0: chunker and BM25
- [ ] Domain tools
- [ ] Run the 10 example questions
- [ ] Run about 50 questions in total

### Input, output, behavior

**Input:** one question (text).

**Output:**

- A final answer: `{answer: str, sources: list[str]}`.
- One JSONL trace record for each run.

**Trace record (keep this format stable; Evals and Rust use it):**

```json
{"run_id": "...", "question": "...", "model": "...",
 "events": [{"type": "llm_call"}, {"type": "tool_call", "name": "...", "args": {}},
            {"type": "tool_result", "name": "...", "ok": true, "content": "..."}],
 "stop_reason": "final_answer | step_limit | error",
 "final_answer": {"answer": "...", "sources": []},
 "usage": {"llm_calls": 0, "tool_calls": 0, "tokens_in": 0, "tokens_out": 0},
 "duration_ms": 0}
```

**Behavior:**

- The agent calls tools until it can answer.
- It stops after 5 steps at most. It records the stop reason.
- If a tool fails, the agent sends the error text back to the model. The loop does not crash.
- If the model sends bad tool arguments, the agent sends the error back to the model.
- Usage is the total for the full run, not only the last call.

### Done when

The agent has made about 50 traces. The traces can have bugs. The bugs are the input for Evals I.

### Do not

- Do not build a framework. Build one agent.
- Do not add a UI, a config system or multi-agent features.
- Do not use a RAG framework or a vector database. A NumPy array is enough for a few documents.
- Do not add embeddings in v0. Add them after the 50 traces, or in Evals I to compare with BM25.
- Do not polish the agent.
- Use Claude Code for boilerplate. Spend your own time on the design.

## Findings

Ideas worth keeping from the archived repo `pytholic/agents-from-scratch` (read only; no code copied):

- **Fake model client for tests:** a deterministic client that replays a list of canned responses. Makes loop tests fast and offline.
- **Model client as a Protocol:** one `create(messages, tools)` method returning a normalised result with usage. Fits the planned design.
- **Tools are provider-agnostic:** a tool describes itself (name, description, JSON Schema from the function signature). The model client converts it to the provider format. Decision from the old repo.
- **Chat Completions API, not Responses API:** we manage our own history, and Chat Completions works with any OpenAI-compatible endpoint (important for the GLM endpoint).
- **Tool errors go back to the LLM:** the old `_execute_tool` caught exceptions and returned the error text to the model, so the loop never crashed. Matches the `error` stop reason idea.
- **Step limit:** `max_iterations` (default 10) bounds LLM calls. Maps to `step_limit`.
- **Function-to-schema helper:** `inspect.signature` plus docstring gives the tool schema. Reuse the idea in `@tool`; consider Pydantic for richer types.
- **Pydantic usage model:** `duration_ms`, `llm_calls`, `tokens_input`, `tokens_output`, `tool_calls`. Same fields as the planned trace `usage`.

Not worth keeping: the old multi-agent framing, `display.py`, v1/v2 files, and the tooling files.

## Dead ends

—

## Open questions

- Which public documents form the corpus?
- How is `calculate` made safe (no `eval`)?

## Session log

- **2026-12-01:** Scaffolded the project from the template. Read the old repo for ideas. Next: define the event models.
