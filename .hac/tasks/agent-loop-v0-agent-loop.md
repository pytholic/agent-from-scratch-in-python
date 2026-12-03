# agent-loop-v0 — Agent loop v0

**Owner:** @pytholic · **Created:** 2026-12-01 · **Ticket:** none
**Learning plan:** [Agent from scratch (Python)](https://app.notion.com/p/4283f9662ff981ef9ebafd73a5a6c56b) (Notion card)
**Build plan:** `.claude/plans/agent-loop-v0.html` (local, not in git)

## Goal

A working agent that answers a business question over a small set of public documents,
cites its sources, and writes one JSONL trace per run. No agent framework.
Done when the agent has made about 50 traces. The traces can have bugs. The bugs are the input for Evals I.

## Plan

The build steps and their tests are in the local plan. The one-page spec (domain, tools, retrieval, stop rule, 10 questions) is written in the README as plan step 0.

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
- How is `calculate` made safe (no `eval`)? Plan: `ast` walker for arithmetic only.
- What is a "step"? Plan: one LLM call, limit 5.
- How does the final answer arrive as `{answer, sources}`? Plan: structured output; fallback a `final_answer` tool. Step 1 quick check decides.
- Where do token counts live? Plan: on `LLMCall`, left out of the trace event dump, summed into `usage`.
- What is `final_answer` in the trace for `step_limit` and `error`? Plan: `null`.

## Session log

- **2026-12-01:** Scaffolded the project from the template. Read the old repo for ideas. Next: define the event models.
- **2026-12-03:** Wrote the local build plan (`.claude/plans/agent-loop-v0.html`, steps 0 to 10). Removed the duplicate spec checklist from this file. Next: quick LLM check (plan step 1), then the loop.
- **2026-12-03 (later):** Added `scripts/check_model.py` (Responses API, `OpenAI()` reads `.env`). Plain call works. Still to check: tool call, structured output, and which endpoint served it (`client.base_url`, `response.model`).
