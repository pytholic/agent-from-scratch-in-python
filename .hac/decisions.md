# Decisions — agent-from-scratch-in-python

## Quick Reference

<!-- Newest first. One row for each decision. -->

| Date | Decision | Choice | Impact |
|------|----------|--------|--------|
| 2026-12-13 | `ToolExecution` name | The registry's return type is `ToolExecution(status, content)`, not `ToolOutcome` | Replaces the name in the entry below; the fields are the same |
| 2026-12-13 | Tool result `status` | `tool_result.ok: bool` becomes `status: "success" \| "error"`; `ToolRegistry.execute` returns `ToolOutcome(status, content)` | Evals and Rust readers use `status`; the trace spec in Notion changes with it |
| 2026-12-10 | Model client details | Method `generate`; boundary types are frozen dataclasses; `raw_args` string; no `strict` on tools | Registry (step 4) parses `raw_args` and checks the schema against strict-mode rules before `strict` is turned on |
| 2026-12-07 | Model client boundary | Protocol plus our own history and response types; one OpenAI adapter | No registry, factory, facade class or second adapter until a second real provider exists |
| 2026-12-07 | Trace spec additions | `call_id`, per-call `model`, `duration_ms` and tokens on events, top-level `error`, usage on `Stop` | Evals and Rust readers must accept the extra keys |
| 2026-12-03 | Final answer format | One call per turn with `tools` and `text_format` | Loop stops on a response with no `function_call`; no `final_answer` tool |
| 2026-12-01 | Retrieval ranking in v0 | BM25 | No embeddings until after about 50 traces |
| 2026-12-01 | How retrieval is used | A tool the agent calls | Agent decides when to search; no RAG framework, no vector DB |
| 2026-12-01 | Agent framework | None; only an OpenAI-compatible client | Loop, tools and tracing are written by hand |

---

<!-- Append new decisions below this line, newest first.

## YYYY-MM-DD: Decision title
- **Context:** What situation or constraint caused this decision?
- **Choice:** What did we decide?
- **Why:** Why this option?
- **Rejected:** Which alternatives did we reject, and why?
-->

## 2026-12-13: The registry returns `ToolExecution`

- **Context:** The entry below named the registry's return type `ToolOutcome`. That name is two letters from `ToolOutput`, and `ToolResult` is also in use.
- **Choice:** `ToolExecution(status, content)` in `tools.py`. The fields are unchanged.
- **Why:** The second word differs enough from `output` and `result` to tell the types apart, and `execute` returns a `ToolExecution`.
- **Rejected:** `Execution` (could mean a whole agent run). Adding `status` to `ToolOutput` and dropping the type (would make `execute` take `call_id`).

## 2026-12-13: Tool result `status` replaces `ok`

- **Context:** Step 4 needs a result type for `ToolRegistry.execute`. Anthropic (`is_error`), MCP (`isError`) and LangChain (`status`) all return content plus a success or error flag. The trace spec used `ok: bool`. No trace exists yet.
- **Choice:** `ToolResult.status` is `"success"` or `"error"` in the event and the trace. `execute(name, raw_args)` returns `ToolOutcome(status, content)`; the loop adds `call_id`, `name` and `duration_ms` to build the `ToolResult` event. This supersedes `ok` in the 2026-12-07 trace spec entry.
- **Why:** One word in the tool layer, the event and the trace. A string can grow (for example `"timeout"`) without a new field. Changing it now costs one field; after the first traces it would cost every reader.
- **Rejected:** Keep `ok` in the trace and map from `status` in the loop (two words for one idea). `execute` returning the `ToolResult` event (it would need `call_id` and the clock, which only the loop has).

## 2026-12-10: Model client details

- **Context:** Writing `clients.py` (plan step 3) needed names and shapes the plan left open.
- **Choice:** The method is `generate(history, tools)`. History items (`UserMessage`, `AssistantToolRequest`, `ToolOutput`), `ToolSpec` and `ModelResponse` are frozen dataclasses. `AssistantToolRequest.raw_args` is the raw argument string; the registry parses it into `args`. `ModelResponse.tool_calls` reuses `AssistantToolRequest`. Tools are sent without `strict`. An unknown history type raises `AssertionError` (`assert_never`).
- **Why:** `generate` says what happens; `create` suggests a stored resource. Dataclasses need no validation for data that never leaves the process; Pydantic stays where it validates or serializes (events, `FinalAnswer`, tool arguments). `raw_args` next to `args` shows the stage. Without `strict`, Responses normalizes the schema when it can, and a strict schema that does not meet the rules is rejected with a 400. A wrong history type once reached the API as `null`; it now fails in our code.
- **Rejected:** `create` (copies one SDK; misleading). Pydantic for history items (no need to validate or serialize them). Reusing the `ToolCall` and `ToolResult` events as history items (they carry parsed `args`, `ok` and `duration_ms`, and there is no user event). `strict: True` for now (Pydantic schemas do not meet its rules by default).

## 2026-12-07: One boundary for the model client, no provider patterns yet

- **Context:** The agent must not depend on one provider's types. The step 5 loop tests need a `FakeModelClient`, so a second `ModelClient` implementation exists from day one. If `create()` took or returned OpenAI items, every fake and loop test would build OpenAI items.
- **Choice:** `ModelClient` is a Protocol. Its inputs and outputs are our own types: history items (user question, assistant tool requests, tool result with `call_id`), `ToolSpec`, and `ModelResponse` (`final_answer`, `tool_calls`, `model`, `input_tokens`, `output_tokens`). `OpenAICompatibleClient` is the only module that imports `openai`, and it uses the Responses API. The loop is the facade, as a function that takes the client as an argument.
- **Why:** The seam is expensive to add later, because the loop and all its tests depend on it. It costs a few small models now. The code so far has no OpenAI coupling (`events.py` uses neutral names).
- **Rejected until a second real provider exists:** a provider registry or factory (nothing to choose between), an `Agent` facade class (hides nothing the loop does not already hide; the Notion card says not to build a framework), a second adapter for Chat Completions or Anthropic (the fake is the second implementation), and a reasoning-items passthrough field. Trigger for the passthrough: the step 3 integration test fails after a tool round trip with the reasoning items dropped.

## 2026-12-07: Trace spec gets `call_id`, per-call facts and `error`

- **Context:** Writing `events.py` showed gaps in the Notion trace spec. A response can hold several `function_call` items, so results cannot be paired with calls by order. A run that ends with `error` has no message. Model, duration and tokens for each call were not recorded. The trace should hold what helps us understand a run, not only what Evals needs.
- **Choice:** Add `call_id` to `tool_call` and `tool_result`. Add `model`, `duration_ms`, `input_tokens` and `output_tokens` to `llm_call`, and `duration_ms` to `tool_result`. Add an optional top-level `error` (text for `stop_reason: error`, otherwise `null`). Keep `usage` on `Stop` as the run total, built once from the events. Rename usage fields to `input_tokens` and `output_tokens` (the names the OpenAI Responses and Anthropic APIs use). Use `duration_ms` for one call, the same word as the run duration.
- **Why:** The loop needs `call_id` for each `function_call_output`, and Dibia's `picoagents` events carry it too. Per-call numbers show which step was slow or costly. Building `usage` from the events keeps the totals equal to the per-call numbers.
- **Rejected:** Pairing by order (breaks with two calls to the same tool in one response). Token counts only on `Stop.usage` (loses per-call numbers). `prompt_tokens` and `completion_tokens` (Chat Completions names, tied to one API). `tokens_in` and `tokens_out` (used by no provider). The spec change is not yet copied to the Notion card.

## 2026-12-03: Final answer comes from `text_format` on every call

- **Context:** The agent must end with `{answer, sources}`, and the model also needs tools. Tested on the company gateway with the Responses API.
- **Choice:** Send `tools` and `text_format=FinalAnswer` on every call. If the response has a `function_call`, run it and call again. If not, read `output_parsed` and stop.
- **Why:** One call per turn, no extra tool, no extra call. This is the loop rule in the OpenAI Agents SDK docs. It works on `l1-30b-a5b`.
- **Rejected:** A `final_answer` tool and a last call without `tools`. Both work around a model that cannot mix tools and a schema (`glm-5.3-flash` failed). Use one of them only if a model needs it.

## 2026-12-01: v0 retrieval uses BM25

- **Context:** `search_docs` needs a ranking method. The corpus is a few public documents.
- **Choice:** BM25 over chunked documents, behind a `Retriever` Protocol with one method.
- **Why:** BM25 needs no model, no index service and no extra cost. It gives a baseline. The Protocol lets v1 swap in embeddings with the chunker, embedder and NumPy store from rag-from-scratch.
- **Rejected:** Embeddings in v0. They are added after about 50 traces, or in Evals I to compare with BM25.

## 2026-12-01: Retrieval is a tool

- **Context:** The agent answers questions over documents. Retrieval could run before every question (classic RAG) or on request.
- **Choice:** Retrieval is a tool (`search_docs`, `read_section`). The agent decides when to search and can search more than once. No RAG framework and no vector database.
- **Why:** This is what the project teaches: the model chooses its actions. A NumPy array is enough for a few documents.
- **Rejected:** Fixed retrieve-then-answer pipeline, RAG frameworks and vector databases. They hide the agent's decisions or add weight with no gain at this size.

## 2026-12-01: No agent framework

- **Context:** The project exists to learn how agents work. Frameworks hide the loop, tool dispatch and tracing.
- **Choice:** Write the agent loop, tool registry and tracer by hand. The only agent-related dependency is an OpenAI-compatible client (`openai`), plus `pydantic` and `python-dotenv`.
- **Why:** Writing each part shows how it works and what can go wrong.
- **Rejected:** LangChain, LangGraph and agent SDKs. They would give a faster result but hide what we want to learn.
