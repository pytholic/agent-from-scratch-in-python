import pytest
from pydantic import TypeAdapter, ValidationError

from agent_from_scratch.events import (
    Event,
    FinalAnswer,
    LLMCall,
    Stop,
    ToolCall,
    ToolResult,
    Usage,
)

CALL_ID = "call-1"
TOOL_NAME = "search_docs"
INPUT_TOKENS = 100
OUTPUT_TOKENS = 20

LLM_CALL = LLMCall(
    model="gpt-6-luna", duration_ms=850.0, input_tokens=INPUT_TOKENS, output_tokens=OUTPUT_TOKENS
)
TOOL_CALL = ToolCall(call_id=CALL_ID, name=TOOL_NAME, args={"query": "revenue"})
TOOL_RESULT = ToolResult(
    call_id=CALL_ID, name=TOOL_NAME, status="success", content="Revenue was 10.", duration_ms=12.5
)
STOP = Stop(
    reason="final_answer",
    final_answer=FinalAnswer(answer="10", sources=["doc-1"]),
    usage=Usage(llm_calls=1, tool_calls=1, input_tokens=INPUT_TOKENS, output_tokens=OUTPUT_TOKENS),
)


@pytest.mark.parametrize(
    "event",
    [
        pytest.param(LLM_CALL, id="llm_call"),
        pytest.param(TOOL_CALL, id="tool_call"),
        pytest.param(TOOL_RESULT, id="tool_result"),
        pytest.param(STOP, id="stop"),
    ],
)
def test_event_dump_validated_through_union_returns_same_event(event: Event) -> None:
    dumped = event.model_dump(mode="json")

    restored = TypeAdapter(Event).validate_python(dumped)

    assert restored == event


def test_event_union_unknown_type_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(Event).validate_python({"type": "unknown"})


def test_stop_unknown_reason_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        Stop(reason="max_steps")  # pyright: ignore[reportArgumentType]


@pytest.mark.parametrize(
    ("event", "expected_keys"),
    [
        pytest.param(
            LLM_CALL,
            {"type", "model", "duration_ms", "input_tokens", "output_tokens"},
            id="llm_call",
        ),
        pytest.param(TOOL_CALL, {"type", "call_id", "name", "args"}, id="tool_call"),
        pytest.param(
            TOOL_RESULT,
            {"type", "call_id", "name", "status", "content", "duration_ms"},
            id="tool_result",
        ),
    ],
)
def test_trace_event_dump_has_exactly_spec_keys(event: Event, expected_keys: set[str]) -> None:
    dumped = event.model_dump(mode="json")

    assert set(dumped) == expected_keys
