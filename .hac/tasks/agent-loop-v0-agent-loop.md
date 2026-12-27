# agent-loop-v0 — Agent loop v0

**Owner:** @pytholic · **Created:** 2026-12-01 · **Ticket:** none
**Learning plan:** [Agent from scratch (Python)](https://app.notion.com/p/4283f9662ff981ef9ebafd73a5a6c56b) (Notion card)
**Build plan:** `.claude/plans/agent-loop-v0.html` (local, not in git)

## Goal

A working agent that answers a business question over a small set of public documents,
cites its sources, and writes one JSONL trace per run. No agent framework.
Done when the agent has made 20 to 30 traces. The traces can have bugs. The bugs are the input for Evals I.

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
 "events": [{"type": "llm_call", "model": "...", "duration_ms": 0, "input_tokens": 0, "output_tokens": 0},
            {"type": "tool_call", "call_id": "...", "name": "...", "args": {}},
            {"type": "tool_result", "call_id": "...", "name": "...", "status": "success", "content": "...", "duration_ms": 0}],
 "stop_reason": "final_answer | step_limit | error",
 "error": null,
 "final_answer": {"answer": "...", "sources": []},
 "usage": {"llm_calls": 0, "tool_calls": 0, "input_tokens": 0, "output_tokens": 0},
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
- Do not add embeddings in v0. Add them after the 20 to 30 traces, or in Evals I to compare with BM25.
- Do not polish the agent.
- Use Claude Code for boilerplate. Spend your own time on the design.

## Findings

Model check (2026-12-03, `scripts/check_model.py`, Responses API, company gateway):

- Plain call, tool call (with `strict: True`) and the tool round trip work. A reply to a tool call has a `reasoning` item first, so never read `output[0]`.
- A schema alone (`text_format`, no `tools`) parses into `FinalAnswer`.
- `tools` plus `text_format` in one request after a tool result:
  - `l1-30b-a5b`: works. Returns a valid `FinalAnswer` in one call. About 20 s for the three calls in the script.
  - `glm-5.3-flash`: fails. Returns only a `function_call` (the same `get_horoscope` call again), no message, so `output_parsed` is `None`. Same with an instruction not to call tools. Its `reasoning` said it would answer. Two runs.
  - `gpt-6-luna` (OpenAI API, 2026-12-04): works with `scripts/check_model.py`. Chosen as the default model: $0.10 in / $0.50 out per 1M tokens, supports function calling and structured outputs. Use the Responses API (Chat Completions allows function calling only with `reasoning_effort` set to `none`).
- The failure depends on the model, not on the gateway (same gateway, assumed).
- Not tested: the first turn, where `tools` and `text_format` are sent before any tool result. The model might answer at once and skip the tool.
- The model invents `sources` text ("According to the source..."). The agent prompt must say to list chunk ids from tool results only.
- A call id like `chatcmpl-tool-...` means the gateway translates to Chat Completions.

Ideas worth keeping from the archived repo `pytholic/agents-from-scratch` (read only; no code copied):

- **Fake model client for tests:** a deterministic client that replays a list of canned responses. Makes loop tests fast and offline.
- **Model client as a Protocol:** one `create(messages, tools)` method returning a normalised result with usage. Fits the planned design.
- **Tools are provider-agnostic:** a tool describes itself (name, description, JSON Schema from the function signature). The model client converts it to the provider format. Decision from the old repo.
- **Chat Completions API, not Responses API:** superseded by the 2026-12-03 decision (Responses API, tested on the gateway and on `gpt-6-luna`). The old argument, that Chat Completions works on more OpenAI-compatible endpoints, is why the model client has its own boundary types: a Chat Completions adapter can be added later without touching the loop.
- **Tool errors go back to the LLM:** the old `_execute_tool` caught exceptions and returned the error text to the model, so the loop never crashed. Matches the `error` stop reason idea.
- **Step limit:** `max_iterations` (default 10) bounds LLM calls. Maps to `step_limit`.
- **Function-to-schema helper:** `inspect.signature` plus docstring gives the tool schema. Reuse the idea in `@tool`; consider Pydantic for richer types.
- **Pydantic usage model:** `duration_ms`, `llm_calls`, `tokens_input`, `tokens_output`, `tool_calls`. Similar to the planned trace `usage`.

Not worth keeping: the old multi-agent framing, `display.py`, v1/v2 files, and the tooling files.

## References

The links are in the README, section "References". Reading status:

- **Read:** Agents SDK Streaming, OpenAI Streaming responses, LangGraph Streaming, Fowler Event Sourcing.
- **Not read yet:** Agents SDK Tracing (step 6), Pydantic Unions and TypeAdapter (step 2), Anthropic "Building effective agents", Dibia `picoagents` code (events: step 2, tools: step 4, loop: step 5).

Corpus (method and limits are in `data/README.md`):

- The filings have no heading tags. A fully bold line is a heading. Risk factor headings can be longer than 300 characters, so a length limit loses them.
- Nvidia has its financial statements in Item 15. AMD has them in Item 8.
- The chunker must handle long tables and long sections. The two texts have about 115,000 words in total.

Retrieval check (2026-12-27, `scripts/check_retrieval.py`, 531 chunks, best 5 results, full question as the query):

- **q01, q02, q03:** the expected section is in the best 5 (rank 2, 4 and 1).
- **q04:** the expected section is rank 1, but the chunk with the figure `193,737` (`nvidia-10k-fy2026#235`) is rank 9.
- **q05:** miss. The expected chunk (`amd-10k-fy2025#174`, balance sheet) is rank 127. The first result is an Nvidia chunk that does not contain `inventories`. It wins with `percentage`, `fiscal` and `year`.
- **q06, q07, q08** (both companies): each misses one or more expected sections. One search is not enough.
- **q09, q10** (no answer in the reports): search returns chunks. The model must say that the answer is not there.
- **Short queries work better.** Rank of the first chunk with both AMD inventory values (`amd-10k-fy2025#204`): 20 for the full question, 3 for `AMD inventories`, 1 for `AMD inventories 2025 2024`.
- **Statement names work too.** `AMD consolidated balance sheets inventories` ranks the balance sheet first.
- **More than one section can hold the answer.** For q02, `amd-10k-fy2025#146` (Item 7) has the same figure as the expected Note 4. Evals must not count this as wrong.
- **Limits of the tokenizer:** `employee` and `employees` are different words. `R&D` becomes `r` and `d`, so it does not match "research and development".
- **For v1:** `all-MiniLM-L6-v2` (the model in rag-from-scratch) reads only the first 256 tokens. Many chunks are longer. Use smaller chunks or a model that reads longer texts.

## Dead ends

—

## Open questions

- What is a "step"? Plan: one LLM call, limit 5.
- What is `final_answer` in the trace for `step_limit` and `error`? Plan: `null`.

## Session log

- **2026-12-01:** Scaffolded the project from the template. Read the old repo for ideas. Next: define the event models.
- **2026-12-03:** Wrote the local build plan (`.claude/plans/agent-loop-v0.html`, steps 0 to 10). Removed the duplicate spec checklist from this file. Next: quick LLM check (plan step 1), then the loop.
- **2026-12-03 (later):** Added `scripts/check_model.py` (Responses API, `OpenAI()` reads `.env`). Plain call works. Still to check: tool call, structured output, and which endpoint served it (`client.base_url`, `response.model`).
- **2026-12-03 (model check done):** Plan step 1 done. Tools plus `text_format` works on `l1-30b-a5b`, fails on `glm-5.3-flash` (see Findings). Decision: one call per turn with both. Next: events (plan step 2).
- **2026-12-04:** Checked prices on the OpenAI pricing page. Tested `gpt-6-luna`: works. It is the default model now. Plan step 0 (spec and corpus) postponed. Next: events (plan step 2), written by the user.
- **2026-12-07:** Plan step 2 done: `events.py` and `tests/unit/test_events.py`. The trace spec grew by two additions: `call_id` on `tool_call` and `tool_result`, and a top-level `error` (text for `stop_reason: error`). Per-call facts moved onto the events: `model`, `duration_ms`, `input_tokens` and `output_tokens` on `llm_call`, and `duration_ms` on `tool_result`. `Stop.usage` stays as the run total (renamed `input_tokens` and `output_tokens`), built once from the events. Next: model client (plan step 3).
- **2026-12-07 (later):** Checked `src/` and `tests/` for OpenAI coupling: none. Revised plan steps 3 and 5 and recorded the decision: a Protocol plus our own boundary types now; registry, factory, facade class, second adapter and reasoning-items passthrough wait for a real need. Notion trace spec updated. Next: write `clients.py` (plan step 3).
- **2026-12-10:** Plan step 3 done: `clients.py` (boundary types, `ModelClient`, `OpenAICompatibleClient`), `tests/fakes.py`, unit tests with a mocked `AsyncOpenAI`, and one real-model integration test (passed on `gpt-6-luna`; reasoning items dropped is fine, so no passthrough field). Method renamed `create` to `generate`; `raw_args` for the raw argument string. Decision recorded. Tools are sent without `strict`.
- **2026-12-13:** Added `scripts/check_client.py` (plain question, tool call, tool round trip, full conversation). It works on `gpt-6-luna`. A wrong history type reached the API as `null`; `_to_input_item` now raises (`assert_never`). Removed `pytest-cov` and the `test-cov` make target. Renamed `AssistantToolRequest` to `ToolRequest` and `ModelResponse.tool_calls` to `tool_requests` (the 2026-12-10 decision entry still uses the old names). Next: tool registry (plan step 4). The registry must check its schemas against the strict-mode rules before `strict` is turned on. The loop (step 5) must stop with `error` when a response has no answer and no tool calls.
- **2026-12-13 (later):** Plan step 4 done: `tools.py` (`Tool`, `@tool`, `ToolExecution`, `ToolRegistry`) and `tests/unit/test_tools.py` (9 cases). `tool_result.ok` became `status`; the registry returns `ToolExecution(status, content)`; duplicate tool names raise `ValueError` when the registry is built. Decisions recorded. Next: agent loop (plan step 5). The loop turns a `ToolExecution` into a `ToolResult` event and a `ToolOutput` history item, and times each tool run.
- **2026-12-18:** Added `SystemMessage` to `clients.py` (history item, `system` role, one test case). Decisions recorded: loop takes a registry; `ToolCall.args` falls back to `{"_raw": raw_args}`; system prompt is a history item. Next: write `run_agent` (plan step 5).
- **2026-12-18 (later):** Plan step 5 done: `agent.py` (`run_agent`, `_run_tool`, `_make_usage`) and `tests/unit/test_agent.py` (9 tests, 12 cases). `agent.py` has a `_main` smoke run with a fake `_search_docs` tool. It worked on `gpt-6-luna`: tool call, result, then a final answer citing `chunk-1`, usage 2 model calls and 1 tool call. A response with no answer and no tool requests gives `Stop(error)`. Next: tracer (plan step 6). The system prompt text (cite only chunk ids from tool results) is still to write, with the entry points (plan step 9).
- **2026-12-21:** Moved the usage totals to `make_usage` in `events.py` (the loop imports it). Decision recorded: the tracer is a `@contextmanager` function `trace(...)`, not a class. Plan step 6 text updated. Next: write `trace` in `tracer.py` and its 5 tests.
- **2026-12-21 (later):** Added the `tracer.py` skeleton with the `TraceRecord` model, the `trace` signature with step comments, and an `_append_record` stub. Decision recorded. Langfuse: needs an adapter from our events (open a root span, a generation for each `LLMCall`, a span for each tool call); the open question is whether the SDK accepts a start time for an observation created after the fact. Check before writing it. Next: the user writes `trace` and `_append_record`, then the 6 tests.
- **2026-12-21 (tracer done):** Plan step 6 done: `tracer.py` (`TraceRecord`, `trace`, `_append_record`) and `tests/unit/test_tracer.py` (6 tests). The `_main` smoke run in `agent.py` now writes `traces/smoke.jsonl` (`traces/` is gitignored). A real run on `gpt-6-luna` gave one line with the nine spec keys, no `stop` in `events`, and usage that matches the events (2 model calls, 1 tool call, 357 input and 57 output tokens). Next: spec and corpus (plan step 0), because retrieval, domain tools and the runs depend on it.
- **2026-12-23:** Corpus chosen: one 10-K each for Nvidia and AMD (decision recorded). No files downloaded yet. Question mix for the 10 questions: single-fact lookups, calculations, comparisons between the two companies, and one or two that the documents cannot answer. `expected_sources` holds document and section names for now; convert them to chunk ids after plan step 7. Next: check the reuse terms and the fiscal years, save the text in `data/docs/`, write the questions from the real text, then the README spec.
- **2026-12-25:** Plan step 0 done. Added `scripts/download_filings.py` (download, HTML to text), `data/docs.sha256`, `data/questions.jsonl` (10 questions) and `data/README.md` (method). The README has the v0 spec and a diagram. Checks: all visible tagged figures are in the text, and each quote is in its named section. The converter has no unit tests. Decisions recorded. Next: retrieval (plan step 7). Then replace the section names in `expected_sources` with chunk ids.
- **2026-12-27:** Plan step 7 done: `indexing.py` (`Chunk`, `Corpus`, `BM25Index`, `chunk_document`, `tokenize`), `retrieval.py` (`Retriever`, `BM25Retriever`) and their unit tests. All 68 unit tests pass. Added `scripts/check_retrieval.py` and ran it on the 10 questions (see Findings): short queries work well, some full questions miss. Three decisions recorded. The agent does not use the retriever yet. Next: domain tools in `doc_tools.py` (plan step 8). The `search_docs` description must tell the model to use short keyword queries, one company at a time.
- **2026-12-27 (later):** Plan step 8 done: `doc_tools.py` (`make_doc_tools` with `search_docs`, `read_chunk`, `calculate`) and `tests/unit/test_doc_tools.py`. All 94 tests pass. `calculate` walks the `ast` tree (no `eval`) and limits integer powers to 10,000 bits. A search preview is 300 characters and ends with `...` when cut. `read_section` became `read_chunk` (decision recorded). The agent does not use these tools yet. Check in the traces: does the model skip a chunk because the figure is not in the preview? Next: entry points and the system prompt (plan step 9). The prompt must say to cite only chunk ids from tool results.
