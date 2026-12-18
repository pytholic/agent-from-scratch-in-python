from typing import Any

import pytest
from fakes import FakeModelClient
from pytest_mock import MockerFixture

from agent_from_scratch.agent import run_agent
from agent_from_scratch.clients import (
    ModelResponse,
    SystemMessage,
    ToolOutput,
    ToolRequest,
    UserMessage,
)
from agent_from_scratch.events import (
    Event,
    FinalAnswer,
    LLMCall,
    Stop,
    ToolCall,
    ToolResult,
)
from agent_from_scratch.tools import ToolRegistry, tool

QUESTION = "What was revenue?"
SYSTEM_PROMPT = "Be brief."
MODEL = "gpt-test"
INPUT_TOKENS = 10
OUTPUT_TOKENS = 5
ANSWER = FinalAnswer(answer="42 million", sources=["chunk-1"])
FIRST_CALL_ID = "call-1"
SECOND_CALL_ID = "call-2"
ECHO_ARGS = '{"text": "hi"}'
INVALID_JSON = '{"text": '
TOOL_ERROR_TEXT = "kaput"
MAX_STEPS = 3


@tool
def echo(text: str) -> str:
    """Returns the text."""
    return f"echo: {text}"


@tool
def explode() -> str:
    """Always fails."""
    raise ValueError(TOOL_ERROR_TEXT)


@pytest.fixture
def registry() -> ToolRegistry:
    return ToolRegistry([echo, explode])


def make_response(
    final_answer: FinalAnswer | None = None, tool_requests: list[ToolRequest] | None = None
) -> ModelResponse:
    return ModelResponse(
        final_answer=final_answer,
        tool_requests=tool_requests or [],
        model=MODEL,
        input_tokens=INPUT_TOKENS,
        output_tokens=OUTPUT_TOKENS,
    )


def make_echo_request(call_id: str = FIRST_CALL_ID, raw_args: str = ECHO_ARGS) -> ToolRequest:
    return ToolRequest(call_id=call_id, name="echo", raw_args=raw_args)


async def collect(client: Any, registry: ToolRegistry, max_steps: int = 5) -> list[Event]:
    return [
        event
        async for event in run_agent(
            question=QUESTION,
            client=client,
            registry=registry,
            system_prompt=SYSTEM_PROMPT,
            max_steps=max_steps,
        )
    ]


def get_stop(events: list[Event]) -> Stop:
    stop = events[-1]
    assert isinstance(stop, Stop)
    return stop


async def test_run_agent_direct_answer_stops_with_final_answer(registry: ToolRegistry) -> None:
    client = FakeModelClient([make_response(final_answer=ANSWER)])

    events = await collect(client, registry)

    assert [type(event) for event in events] == [LLMCall, Stop]
    stop = get_stop(events)
    assert stop.reason == "final_answer"
    assert stop.final_answer == ANSWER
    assert stop.usage is not None
    assert stop.usage.model_dump() == {
        "llm_calls": 1,
        "tool_calls": 0,
        "input_tokens": INPUT_TOKENS,
        "output_tokens": OUTPUT_TOKENS,
    }
    first_history, first_tools = client.calls[0]
    assert first_history == [SystemMessage(SYSTEM_PROMPT), UserMessage(QUESTION)]
    assert [spec.name for spec in first_tools] == ["echo", "explode"]


async def test_run_agent_tool_then_answer_yields_events_in_order_and_feeds_result_back(
    registry: ToolRegistry,
) -> None:
    request = make_echo_request()
    client = FakeModelClient(
        [make_response(tool_requests=[request]), make_response(final_answer=ANSWER)]
    )

    events = await collect(client, registry)

    assert [type(event) for event in events] == [LLMCall, ToolCall, ToolResult, LLMCall, Stop]
    tool_call, tool_result = events[1], events[2]
    assert isinstance(tool_call, ToolCall)
    assert tool_call.args == {"text": "hi"}
    assert isinstance(tool_result, ToolResult)
    assert (tool_result.status, tool_result.content) == ("success", "echo: hi")
    second_history, _ = client.calls[1]
    assert second_history[-2:] == [request, ToolOutput(FIRST_CALL_ID, "echo: hi")]
    stop = get_stop(events)
    assert stop.usage is not None
    assert (stop.usage.llm_calls, stop.usage.tool_calls) == (2, 1)
    assert stop.usage.input_tokens == 2 * INPUT_TOKENS


async def test_run_agent_several_tool_requests_runs_all_and_orders_history(
    registry: ToolRegistry,
) -> None:
    requests = [make_echo_request(FIRST_CALL_ID), make_echo_request(SECOND_CALL_ID)]
    client = FakeModelClient(
        [make_response(tool_requests=requests), make_response(final_answer=ANSWER)]
    )

    events = await collect(client, registry)

    results = [event for event in events if isinstance(event, ToolResult)]
    assert [result.call_id for result in results] == [FIRST_CALL_ID, SECOND_CALL_ID]
    second_history, _ = client.calls[1]
    assert second_history[2:] == [
        *requests,
        ToolOutput(FIRST_CALL_ID, "echo: hi"),
        ToolOutput(SECOND_CALL_ID, "echo: hi"),
    ]


async def test_run_agent_tool_requests_and_final_answer_together_runs_tools_first(
    registry: ToolRegistry,
) -> None:
    client = FakeModelClient(
        [
            make_response(final_answer=ANSWER, tool_requests=[make_echo_request()]),
            make_response(final_answer=ANSWER),
        ]
    )

    events = await collect(client, registry)

    assert [type(event) for event in events] == [LLMCall, ToolCall, ToolResult, LLMCall, Stop]


async def test_run_agent_model_never_answers_stops_with_step_limit(
    registry: ToolRegistry,
) -> None:
    client = FakeModelClient([make_response(tool_requests=[make_echo_request()])] * MAX_STEPS)

    events = await collect(client, registry, max_steps=MAX_STEPS)

    stop = get_stop(events)
    assert stop.reason == "step_limit"
    assert stop.final_answer is None
    assert len(client.calls) == MAX_STEPS
    assert stop.usage is not None
    assert (stop.usage.llm_calls, stop.usage.tool_calls) == (MAX_STEPS, MAX_STEPS)


@pytest.mark.parametrize(
    ("name", "raw_args"),
    [
        pytest.param("explode", "{}", id="tool_raises"),
        pytest.param("echo", "{}", id="missing_argument"),
        pytest.param("echo", INVALID_JSON, id="invalid_json"),
        pytest.param("missing_tool", "{}", id="unknown_tool"),
    ],
)
async def test_run_agent_failing_tool_call_sends_error_to_model_and_continues(
    registry: ToolRegistry, name: str, raw_args: str
) -> None:
    request = ToolRequest(call_id=FIRST_CALL_ID, name=name, raw_args=raw_args)
    client = FakeModelClient(
        [make_response(tool_requests=[request]), make_response(final_answer=ANSWER)]
    )

    events = await collect(client, registry)

    tool_result = events[2]
    assert isinstance(tool_result, ToolResult)
    assert tool_result.status == "error"
    second_history, _ = client.calls[1]
    assert second_history[-1] == ToolOutput(FIRST_CALL_ID, tool_result.content)
    assert get_stop(events).reason == "final_answer"


async def test_run_agent_invalid_json_arguments_keeps_raw_text_in_tool_call_event(
    registry: ToolRegistry,
) -> None:
    request = make_echo_request(raw_args=INVALID_JSON)
    client = FakeModelClient(
        [make_response(tool_requests=[request]), make_response(final_answer=ANSWER)]
    )

    events = await collect(client, registry)

    tool_call = events[1]
    assert isinstance(tool_call, ToolCall)
    assert tool_call.args == {"_raw": INVALID_JSON}


async def test_run_agent_client_raises_stops_with_error(
    registry: ToolRegistry, mocker: MockerFixture
) -> None:
    client = mocker.Mock()
    client.generate = mocker.AsyncMock(side_effect=RuntimeError("boom"))

    events = await collect(client, registry)

    assert [type(event) for event in events] == [Stop]
    stop = get_stop(events)
    assert (stop.reason, stop.error) == ("error", "boom")
    assert stop.usage is not None
    assert stop.usage.llm_calls == 0


async def test_run_agent_no_answer_and_no_tool_requests_stops_with_error(
    registry: ToolRegistry,
) -> None:
    client = FakeModelClient([make_response()])

    events = await collect(client, registry)

    stop = get_stop(events)
    assert stop.reason == "error"
    assert stop.error
    assert stop.final_answer is None
