import json
from pathlib import Path
from typing import Any

import pytest

from agent_from_scratch.events import (
    Event,
    FinalAnswer,
    LLMCall,
    Stop,
    ToolCall,
    ToolResult,
    Usage,
)
from agent_from_scratch.tracer import TraceRecord, trace

QUESTION = "What was revenue?"
MODEL = "gpt-test"
ANSWER = FinalAnswer(answer="42 million", sources=["chunk-1"])
INPUT_TOKENS = 10
OUTPUT_TOKENS = 5
ERROR_TEXT = "boom"
SPEC_KEYS = {
    "run_id",
    "question",
    "model",
    "events",
    "stop_reason",
    "error",
    "final_answer",
    "usage",
    "duration_ms",
}


def make_llm_call() -> LLMCall:
    return LLMCall(
        model=MODEL, duration_ms=1.0, input_tokens=INPUT_TOKENS, output_tokens=OUTPUT_TOKENS
    )


def make_tool_events() -> list[Event]:
    return [
        ToolCall(call_id="call-1", name="search", args={"query": "revenue"}),
        ToolResult(
            call_id="call-1",
            name="search",
            status="success",
            content="[chunk-1] 42 million",
            duration_ms=1.0,
        ),
    ]


def make_run_events(usage: Usage | None = None) -> list[Event]:
    return [
        make_llm_call(),
        *make_tool_events(),
        make_llm_call(),
        Stop(reason="final_answer", final_answer=ANSWER, usage=usage),
    ]


def record_all(path: Path, events: list[Event]) -> None:
    with trace(path, QUESTION, MODEL) as record:
        for event in events:
            record(event)


def read_lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def trace_path(tmp_path: Path) -> Path:
    return tmp_path / "traces" / "run.jsonl"


def test_trace_finished_run_writes_one_line_with_exactly_the_spec_keys(
    trace_path: Path,
) -> None:
    record_all(
        trace_path,
        make_run_events(usage=Usage(llm_calls=2, tool_calls=1, input_tokens=20, output_tokens=10)),
    )

    lines = read_lines(trace_path)

    assert len(lines) == 1
    line = lines[0]
    assert set(line) == SPEC_KEYS
    assert (line["question"], line["model"]) == (QUESTION, MODEL)
    assert (line["stop_reason"], line["error"]) == ("final_answer", None)
    assert line["final_answer"] == ANSWER.model_dump()


def test_trace_stop_is_lifted_to_the_top_level_and_not_in_events(trace_path: Path) -> None:
    record_all(trace_path, make_run_events())

    line = read_lines(trace_path)[0]

    assert [event["type"] for event in line["events"]] == [
        "llm_call",
        "tool_call",
        "tool_result",
        "llm_call",
    ]


def test_trace_stop_without_usage_sums_usage_over_the_events(trace_path: Path) -> None:
    record_all(trace_path, make_run_events(usage=None))

    line = read_lines(trace_path)[0]

    assert line["usage"] == {
        "llm_calls": 2,
        "tool_calls": 1,
        "input_tokens": 2 * INPUT_TOKENS,
        "output_tokens": 2 * OUTPUT_TOKENS,
    }


def test_trace_exception_in_block_writes_error_line_and_propagates(trace_path: Path) -> None:
    with (
        pytest.raises(RuntimeError, match=ERROR_TEXT),
        trace(trace_path, QUESTION, MODEL) as record,
    ):
        record(make_llm_call())
        raise RuntimeError(ERROR_TEXT)

    line = read_lines(trace_path)[0]

    assert (line["stop_reason"], line["error"]) == ("error", ERROR_TEXT)
    assert line["final_answer"] is None
    assert [event["type"] for event in line["events"]] == ["llm_call"]
    assert line["usage"]["llm_calls"] == 1


def test_trace_two_runs_append_two_lines_with_different_run_ids(trace_path: Path) -> None:
    record_all(trace_path, make_run_events())
    record_all(trace_path, make_run_events())

    lines = read_lines(trace_path)

    assert len(lines) == 2
    assert lines[0]["run_id"] != lines[1]["run_id"]


def test_trace_written_line_parses_back_into_the_same_events(trace_path: Path) -> None:
    events = make_run_events()
    record_all(trace_path, events)

    parsed = TraceRecord.model_validate_json(trace_path.read_text(encoding="utf-8"))

    assert parsed.events == events[:-1]
    assert parsed.final_answer == ANSWER
