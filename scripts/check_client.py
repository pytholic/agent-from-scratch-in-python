"""Quick check that `OpenAICompatibleClient` works against the configured model.

Mirrors `check_model.py` but goes through our client and boundary types: a plain question,
a tool call, the tool round trip, and the final answer.
Reads OPENAI_API_KEY, OPENAI_BASE_URL and MODEL from the environment or `.env`.

Created by @pytholic on 2026.12.13
"""

import asyncio
import json
import os

from dotenv import load_dotenv

from agent_from_scratch.clients import (
    HistoryItem,
    OpenAICompatibleClient,
    ToolOutput,
    ToolSpec,
    UserMessage,
)


def get_horoscope(sign: str) -> str:
    """Get today's horoscope for an astrological sign."""
    # In a real application, you might call an external API here.
    return f"Today's horoscope for {sign}: You will have a great day!"


async def main() -> None:
    # 1. Load `.env` and build the client from OPENAI_BASE_URL, OPENAI_API_KEY and MODEL.
    load_dotenv()
    #    Print the endpoint and the model name.
    print(f"endpoint: {os.environ['OPENAI_BASE_URL']}  model: {os.environ['MODEL']}")

    # 2. Define a `ToolSpec` (for example `get_horoscope` with a `sign` parameter).
    horoscope_tool = ToolSpec(
        name="get_horoscope",
        description="Get today's horoscope for an astrological sign.",
        parameters={
            "type": "object",
            "properties": {
                "sign": {
                    "type": "string",
                    "description": "An astrological sign like Taurus or Aquarius",
                },
            },
            "required": ["sign"],
            "additionalProperties": False,
        },
    )

    # 3. Plain question, no tools: call `client.generate`.
    #    Print `final_answer`, `tool_requests`, `model`, `input_tokens` and `output_tokens`.
    client = OpenAICompatibleClient(
        base_url=os.environ["OPENAI_BASE_URL"],
        api_key=os.environ["OPENAI_API_KEY"],
        model=os.environ["MODEL"],
    )
    history: list[HistoryItem] = [UserMessage("What is my horoscope? I am an Aquarius.")]
    response = await client.generate(history, [])
    print(f"final_answer: {response.final_answer}")

    # 4. Tool call: send a question that needs the tool, with the `ToolSpec`.
    #    Print the `tool_requests` (call_id, name, raw_args). Expect `final_answer` to be None.
    history = [UserMessage("What is my horoscope? I am an Aquarius. Use the tool.")]
    response = await client.generate(history, [horoscope_tool])
    print(f"final_answer: {response.final_answer}")
    for request in response.tool_requests:
        print(f"tool_call: {request.call_id} {request.name} {request.raw_args}")

    # 5. Tool round trip: append the `ToolRequest` and a `ToolOutput`
    #    (fake result, same `call_id`) to the history, then call `client.generate` again.
    #    Print the `final_answer`. Expect `tool_requests` to be empty.
    for request in response.tool_requests:
        sign = json.loads(request.raw_args)["sign"]
        history += [request, ToolOutput(request.call_id, get_horoscope(sign))]
    response = await client.generate(history, [horoscope_tool])
    print(f"final_answer: {response.final_answer}")
    print(f"tool_requests: {response.tool_requests}")

    # 6. Full conversation in order: question, tool request, tool output, final answer.
    print("\n--- full conversation ---")
    for item in history:
        print(item)
    print(response.final_answer)


if __name__ == "__main__":
    asyncio.run(main())
