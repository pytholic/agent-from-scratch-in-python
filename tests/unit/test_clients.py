from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from agent_from_scratch.clients import (
    HistoryItem,
    OpenAICompatibleClient,
    SystemMessage,
    ToolOutput,
    ToolRequest,
    ToolSpec,
    UserMessage,
    _to_input_item,
)
from agent_from_scratch.events import FinalAnswer

CALL_ID = "call-1"
TOOL_NAME = "search_docs"
RAW_ARGS = '{"query": "revenue"}'
MODEL = "gpt-test"
INPUT_TOKENS = 100
OUTPUT_TOKENS = 20
USAGE = SimpleNamespace(input_tokens=INPUT_TOKENS, output_tokens=OUTPUT_TOKENS)
TOOL_PARAMETERS = {"type": "object", "properties": {"query": {"type": "string"}}}


def make_response(
    output: list[Any],
    output_parsed: FinalAnswer | None = None,
    usage: Any = USAGE,
) -> SimpleNamespace:
    return SimpleNamespace(output=output, output_parsed=output_parsed, model=MODEL, usage=usage)


def make_function_call() -> SimpleNamespace:
    return SimpleNamespace(
        type="function_call", call_id=CALL_ID, name=TOOL_NAME, arguments=RAW_ARGS
    )


async def test_generate_function_call_after_reasoning_item_maps_to_tool_call(
    client: OpenAICompatibleClient, parse_mock: AsyncMock
) -> None:
    parse_mock.return_value = make_response(
        output=[SimpleNamespace(type="reasoning"), make_function_call()]
    )

    response = await client.generate([UserMessage("What was revenue?")], [])

    assert response.tool_requests == [ToolRequest(CALL_ID, TOOL_NAME, RAW_ARGS)]
    assert response.final_answer is None
    assert response.model == MODEL
    assert response.input_tokens == INPUT_TOKENS
    assert response.output_tokens == OUTPUT_TOKENS


async def test_generate_parsed_message_returns_final_answer_and_no_tool_requests(
    client: OpenAICompatibleClient, parse_mock: AsyncMock
) -> None:
    answer = FinalAnswer(answer="10", sources=["doc-1"])
    parse_mock.return_value = make_response(
        output=[SimpleNamespace(type="message")], output_parsed=answer
    )

    response = await client.generate([UserMessage("What was revenue?")], [])

    assert response.final_answer == answer
    assert response.tool_requests == []


async def test_generate_without_tools_omits_tools_parameter(
    client: OpenAICompatibleClient, parse_mock: AsyncMock
) -> None:
    parse_mock.return_value = make_response(output=[])

    await client.generate([UserMessage("Hi")], [])

    sent = parse_mock.call_args.kwargs
    assert "tools" not in sent
    assert sent["text_format"] is FinalAnswer


async def test_generate_with_tools_sends_function_tools(
    client: OpenAICompatibleClient, parse_mock: AsyncMock
) -> None:
    parse_mock.return_value = make_response(output=[])
    spec = ToolSpec(name=TOOL_NAME, description="Search.", parameters=TOOL_PARAMETERS)

    await client.generate([UserMessage("Hi")], [spec])

    assert parse_mock.call_args.kwargs["tools"] == [
        {
            "type": "function",
            "name": TOOL_NAME,
            "description": "Search.",
            "parameters": TOOL_PARAMETERS,
        }
    ]


async def test_generate_missing_usage_reports_zero_tokens(
    client: OpenAICompatibleClient, parse_mock: AsyncMock
) -> None:
    parse_mock.return_value = make_response(output=[], usage=None)

    response = await client.generate([UserMessage("Hi")], [])

    assert (response.input_tokens, response.output_tokens) == (0, 0)


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        pytest.param(
            SystemMessage("Be brief."),
            {"role": "system", "content": "Be brief."},
            id="system_message",
        ),
        pytest.param(UserMessage("Hi"), {"role": "user", "content": "Hi"}, id="user_message"),
        pytest.param(
            ToolRequest(CALL_ID, TOOL_NAME, RAW_ARGS),
            {
                "type": "function_call",
                "call_id": CALL_ID,
                "name": TOOL_NAME,
                "arguments": RAW_ARGS,
            },
            id="tool_request",
        ),
        pytest.param(
            ToolOutput(CALL_ID, "Revenue was 10."),
            {"type": "function_call_output", "call_id": CALL_ID, "output": "Revenue was 10."},
            id="tool_output",
        ),
    ],
)
def test__to_input_item_maps_each_history_type(item: HistoryItem, expected: dict[str, Any]) -> None:
    assert _to_input_item(item) == expected


def test__to_input_item_unknown_type_raises() -> None:
    not_a_history_item: Any = {"role": "user", "content": "Hi"}

    with pytest.raises(AssertionError):
        _to_input_item(not_a_history_item)
