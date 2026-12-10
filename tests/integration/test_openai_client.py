import os

import pytest
from dotenv import load_dotenv

from agent_from_scratch.clients import (
    AssistantToolRequest,
    HistoryItem,
    OpenAICompatibleClient,
    ToolOutput,
    ToolSpec,
    UserMessage,
)

load_dotenv()

DEFAULT_BASE_URL = "https://api.openai.com/v1"
HOROSCOPE_TOOL = ToolSpec(
    name="get_horoscope",
    description="Get today's horoscope for an astrological sign.",
    parameters={
        "type": "object",
        "properties": {"sign": {"type": "string", "description": "A sign like Taurus."}},
        "required": ["sign"],
        "additionalProperties": False,
    },
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not (os.environ.get("OPENAI_API_KEY") and os.environ.get("MODEL")),
        reason="OPENAI_API_KEY and MODEL are not set",
    ),
]


async def test_generate_tool_round_trip_with_reasoning_items_dropped() -> None:
    client = OpenAICompatibleClient(
        base_url=os.environ.get("OPENAI_BASE_URL", DEFAULT_BASE_URL),
        api_key=os.environ["OPENAI_API_KEY"],
        model=os.environ["MODEL"],
    )
    history: list[HistoryItem] = [
        UserMessage("What is today's horoscope for Aquarius? Use the tool.")
    ]

    first = await client.generate(history, [HOROSCOPE_TOOL])

    assert first.tool_calls, "the model did not call the tool"
    request: AssistantToolRequest = first.tool_calls[0]
    assert request.name == HOROSCOPE_TOOL.name
    history += [request, ToolOutput(request.call_id, "Aquarius: a lucky day. Lucky number 7.")]

    second = await client.generate(history, [HOROSCOPE_TOOL])

    assert second.final_answer is not None
