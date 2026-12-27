# Decisions — agent-from-scratch-in-python

## Quick Reference

<!-- Newest first. One row for each decision. -->

| Date | Decision | Choice | Impact |
|------|----------|--------|--------|
| 2026-12-27 | `read_chunk` returns one chunk | Renamed from `read_section`; the result shows the previous and next chunk ids | The model reads a neighbor chunk when a figure is not in the hit |
| 2026-12-27 | Expected sources use section labels | `expected_sources` has the exact `doc > section` text of the chunks, not chunk ids | A source check compares text; it checks the section, not the exact chunk |
| 2026-12-27 | Short keyword queries instead of BM25 changes | BM25 stays as it is; the `search_docs` description tells the model how to write queries | A company filter is the next step if the traces show misses |
| 2026-12-27 | Index and retriever are separate | `indexing.py` has `Corpus` and `BM25Index`; `retrieval.py` has `Retriever` and `BM25Retriever` | Document name and section label are searchable; `Chunk.text` is unchanged |
| 2026-12-27 | Chunking rules | Whole blocks, about 300 words, no overlap, ids like `doc#12` | A change to the chunker or `CHUNK_SIZE` can change all chunk ids |
| 2026-12-25 | Filing text stays out of git | A script downloads the filings and makes the text; `data/raw/` and `data/docs/` are gitignored | A new clone must run `scripts/download_filings.py`; `data/docs.sha256` checks the result |
| 2026-12-25 | Fiscal years and AMD report version | Nvidia fiscal 2026 and AMD fiscal 2025; the original AMD 10-K, not the amendment | Two Client segment numbers in the AMD text are swapped; no question uses them |
| 2026-12-23 | Corpus companies | Nvidia and AMD, one annual report (10-K) each | Reuse terms and fiscal years must be checked before the files are committed; questions name the fiscal year |
| 2026-12-21 | Smaller v0 scope | Corpus is one document each for 2 to 3 companies; "done" is 20 to 30 traces, not about 50 | Replaces "about 50 traces" in the 2026-12-01 entries; embeddings wait for the 20 to 30 traces |
| 2026-12-21 | `TraceRecord` model | The trace line is a frozen Pydantic model in `tracer.py`; the write is a separate function | Readers parse lines with it; the format has one definition; a Langfuse adapter would work from the events, not the record |
| 2026-12-21 | Tracer is a `@contextmanager` function | `trace(path, question, model)` yields `record`; usage totals come from `make_usage` in `events.py` | The loop does not know the tracer; the plan's `Tracer` class is dropped |
| 2026-12-18 | Loop takes a `ToolRegistry` | `run_agent` receives a registry, not a list of tools | Lookup, argument validation and error handling stay out of the loop |
| 2026-12-18 | `ToolCall` args when JSON is invalid | The loop parses `raw_args` for the event; on failure `args={"_raw": raw_args}` | Readers of the trace must expect a `_raw` key on bad calls |
| 2026-12-18 | System prompt as a history item | `SystemMessage` is a history item, mapped to the `system` role; `generate` is unchanged | The loop puts it first in the history |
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

## 2026-12-27: `read_chunk` returns one chunk

- **Context:** A search hit is one chunk. A long section has several chunks, so the needed figure can be in the next one.
- **Choice:** The tool is `read_chunk(chunk_id)`, not `read_section`. It returns one chunk and shows the previous and next chunk ids.
- **Why:** The result stays small. The name matches the result. The model can read a neighbor chunk when it needs more.
- **Rejected:** The whole section (many more tokens, and several chunks share one label). The name `read_section` (the model can expect a whole section). This supersedes the tool name in the 2026-12-01 entry "Retrieval is a tool".

## 2026-12-27: Expected sources use section labels

- **Context:** The plan was to replace the section names in `expected_sources` with chunk ids. An id is a position in the document, so it can change when the chunker or `CHUNK_SIZE` changes.
- **Choice:** `expected_sources` has the exact text `{chunk.doc} > {chunk.section}`. To check a cited id, get the chunk with `Corpus.get` and compare this text. The chunk id stays `doc#12`.
- **Why:** The label does not depend on the chunk size. The check is a plain text comparison. A wrong id would fail with no error message.
- **Rejected:** Chunk ids in the questions file (can become wrong). Document and section, or a hash of them, as the chunk id (not unique: 235 of 531 chunks share a label with another chunk).

## 2026-12-27: Short keyword queries instead of BM25 changes

- **Context:** Some full questions rank the expected chunk low. The common words in a long question outweigh the important ones. Numbers are in the task file `agent-loop-v0`.
- **Choice:** Do not change BM25. The `search_docs` description tells the model to use a few keywords, to search for one company at a time, and to search again with other words.
- **Why:** The agent writes its own queries. The query `AMD inventories 2025 2024` ranks a chunk with the answer first; the full question ranks it 20.
- **Rejected for now:** A stop word list, matching of word forms, and a filter by company. Add one only if the 20 to 30 traces show a need. Tuning `K1` and `B` on 10 questions (too few questions).

## 2026-12-27: Index and retriever are separate

- **Context:** Indexing runs once at the start. Retrieval runs for each query. Both were in one file, and the retriever counted the words itself.
- **Choice:** `indexing.py` has `Chunk`, `Corpus`, `BM25Index`, `chunk_document` and `tokenize`. `retrieval.py` has the `Retriever` Protocol and `BM25Retriever`, which takes a `BM25Index`. The index counts the words of the document name, the section label and the text.
- **Why:** Each file has one step. The document name matters: 427 of 531 chunks do not name their own company in the text. Only the first chunk of a section has the heading in its text.
- **Rejected:** An inverted index and an index saved to disk (not necessary for 531 chunks).

## 2026-12-27: Chunking rules

- **Context:** The reports have sections of up to 4,323 words, tables of up to 718 words, and 87 headings with no text below them.
- **Choice:** Split at headings, then group whole blocks (paragraphs or tables). Close a chunk when it has `CHUNK_SIZE` (300) words or more. Never cut a block. No overlap. Skip a section that has only a heading. The id is the document name and a number, for example `nvidia-10k-fy2026#164`.
- **Why:** A whole table keeps its header row with the years. Closing the chunk after a block keeps most tables with the text before them: 12 chunks start with a table, compared with 41 when the size is checked first. Heading-only chunks are short, so BM25 could rank them too high.
- **Rejected:** Overlap (blocks are never cut, and one fact would have two ids). Split tables with a repeated header row (more code). Join an empty heading to the next section (more code for no facts).

## 2026-12-25: Filing text stays out of git

- **Context:** The repo is public. The SEC permits reuse of EDGAR filings, but its policy does not say if the companies keep the copyright. The AMD website terms could not be read.
- **Choice:** `scripts/download_filings.py` downloads the two filings by their fixed URLs and converts them to text. The text is gitignored. Checksums in `data/docs.sha256` are in git.
- **Why:** The script costs little and removes the copyright question. The checksums show if a rebuilt text is different, and chunk ids depend on identical text.
- **Rejected:** The text in git (low risk, but the terms are not clear). PDF copies (tables are harder to extract, and a new dependency is necessary).

## 2026-12-25: Fiscal years and AMD report version

- **Context:** The fiscal years end at different times. AMD also filed an amendment (10-K/A) that corrects two swapped Client segment numbers. The amendment is not a full report.
- **Choice:** Nvidia fiscal 2026 (2025-01-27 to 2026-01-25) and AMD fiscal 2025 (2024-12-29 to 2025-12-27). The corpus uses the original AMD report.
- **Why:** These are the newest reports, and the periods overlap by about 11 months. One full document for each company keeps the script simple.
- **Rejected:** The same fiscal year label for both companies (the periods are then almost one year apart). The amended section in place of the original one (more code, and it can break easily).

## 2026-12-23: Corpus companies

- **Context:** The v0 scope allows 2 to 3 companies with one document each. The agent needs questions that take several steps, not only one search.
- **Choice:** Nvidia and AMD, with one annual report (Form 10-K) each. The reuse terms for a public repo and the fiscal years are not checked yet.
- **Why:** Both companies make chips, so their numbers are easier to compare. Comparison questions need several searches and a calculation. Two similar reports also show if retrieval mixes up the companies.
- **Rejected:** One company (many questions need only one search, and retrieval cannot return the wrong company). A third company (more reading and question writing, with little more to learn).

## 2026-12-21: Smaller v0 scope

- **Context:** The plumbing (events, client, tools, loop, tracer) is finished. The first scope had a corpus of 3 to 5 companies and about 50 traces. The Notion card was changed to a smaller scope.
- **Choice:** The corpus is 2 to 3 companies with one document each. v0 is done at 20 to 30 traces. The next step is to pick the corpus and write the 10 questions.
- **Why:** The goal is to learn how an agent works and to get traces for Evals I. 20 to 30 traces on a smaller corpus give enough bugs to read.
- **Rejected:** Keeping about 50 traces (more runs and more documents to find, with little more to learn).

## 2026-12-21: `TraceRecord` model

- **Context:** The trace format was defined only in a Notion card and the task file, and the tracer would build it as a dict. Evals I and a Rust reader will read the lines.
- **Choice:** `TraceRecord` (frozen Pydantic model) in `tracer.py` has the nine keys of the spec. `trace` builds it; `_append_record` writes `model_dump_json()`. Readers use `model_validate_json`; `model_json_schema()` gives the schema for Rust.
- **Why:** A wrong key fails when the record is built, not later in a reader. The format has one definition in code. Events parse back through the existing `Event` union. It costs about 12 lines.
- **Rejected:** A plain dict (a typo lands silently in the file; every reader parses by hand). A generic observer or sink list now (one observer exists; a Langfuse adapter would work from the events one by one).

## 2026-12-21: Tracer is a `@contextmanager` function

- **Context:** The plan had a `Tracer` class. The tracer needs the events of one run, and it must write one line even when the block raises. The usage totals were a private helper in `agent.py`.
- **Choice:** `trace(path, question, model)` in `tracer.py`, written with `contextlib.contextmanager`. It yields `record` (`events.append`). A `finally` block lifts `Stop` to the top level and appends one JSON line; with no `Stop` the reason is `error`. The caller records each event from `run_agent`, so the loop does not know the tracer. `make_usage(events)` moved to `events.py` and both modules use it.
- **Why:** The standard library does it in a few lines, with no `__enter__` and `__exit__`. One copy of the totals keeps the stop usage and the trace usage equal.
- **Rejected:** A `Tracer` class (more code for the same behavior; can still be done if the learning is wanted). Passing the tracer into `run_agent` (couples the loop to file writing). Summing usage again in the tracer (two copies).

## 2026-12-18: Loop takes a `ToolRegistry`

- **Context:** `run_agent` needs the tools in three ways: their specs for the model, a lookup by the name string the model returns, and a safe way to run them.
- **Choice:** `run_agent` receives a `ToolRegistry`. It calls `schemas()` for the specs and `execute(name, raw_args)` to run a tool. `execute` never raises; it returns a `ToolExecution` for unknown names, invalid arguments and failing functions.
- **Why:** The loop stays control flow only. JSON validation and error handling live in one place, and the duplicate-name check runs once when the registry is built. Tests can pass a small registry.
- **Rejected:** A plain list of tools (the loop would do lookup, validation and error handling itself). A list passed to the agent, with the registry built inside (hides the registry from callers and tests; a small change if wanted later).

## 2026-12-18: `ToolCall` args when the JSON is invalid

- **Context:** The `ToolCall` event has `args: dict`. The loop gets `raw_args`, a string from the model, which can be invalid JSON. The registry parses it on its own to validate it and returns the error to the model.
- **Choice:** The loop runs `json.loads` on `raw_args` for the event. If that fails, the event gets `args={"_raw": raw_args}`.
- **Why:** The event stays valid, the loop does not crash, and the trace shows what the model sent.
- **Rejected:** `args: str` on the event (JSON inside a JSON string, hard to read in the trace). An empty dict (loses the bad text).

## 2026-12-18: System prompt as a history item

- **Context:** `generate(history, tools)` had no way to carry the system prompt.
- **Choice:** A fourth history item, `SystemMessage(content)`. The adapter maps it to `{"role": "system", ...}`. The loop puts it first in the history.
- **Why:** The `ModelClient` Protocol stays unchanged. The Responses API accepts both `system` and `developer`; `system` is the one other OpenAI-compatible endpoints are more likely to accept.
- **Rejected:** An `instructions` parameter on `generate` (changes the Protocol and every fake and caller).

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
