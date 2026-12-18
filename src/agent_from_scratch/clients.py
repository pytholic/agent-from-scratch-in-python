"""Defines the model client port and the boundary types it exchanges with the agent loop.

Created by @pytholic on 2026.12.10
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol, assert_never

from openai import AsyncOpenAI

from agent_from_scratch.events import FinalAnswer


@dataclass(frozen=True, slots=True)
class SystemMessage:
    """The instructions that tell the model how to behave."""

    content: str


@dataclass(frozen=True, slots=True)
class UserMessage:
    """A question or instruction from the user."""

    content: str


@dataclass(frozen=True, slots=True)
class ToolRequest:
    """One tool call the model asked for, with its raw argument string."""

    call_id: str
    name: str
    raw_args: str


@dataclass(frozen=True, slots=True)
class ToolOutput:
    """The result of a tool call, sent back to the model by `call_id`."""

    call_id: str
    content: str


HistoryItem = SystemMessage | UserMessage | ToolRequest | ToolOutput
"""One entry in the conversation history sent to the model."""


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """The description of a tool the model can call: its name, purpose and JSON Schema."""

    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ModelResponse:
    """One model reply: a final answer or tool requests, plus the model name and token counts."""

    final_answer: FinalAnswer | None
    tool_requests: list[ToolRequest]
    model: str
    input_tokens: int
    output_tokens: int


class ModelClient(Protocol):
    """Sends the history and tool specs to a model and returns its reply."""

    async def generate(
        self, history: Sequence[HistoryItem], tools: Sequence[ToolSpec]
    ) -> ModelResponse: ...


class OpenAICompatibleClient:
    """A model client for any OpenAI-compatible endpoint, using the Responses API."""

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self._client = AsyncOpenAI(base_url=base_url, api_key=api_key)
        self._model = model

    async def generate(
        self, history: Sequence[HistoryItem], tools: Sequence[ToolSpec]
    ) -> ModelResponse:
        """Sends the history and tool specs to a model and returns its reply."""
        input_items = [_to_input_item(item) for item in history]
        kwargs: dict[str, Any] = {
            "model": self._model,
            "input": input_items,
            "text_format": FinalAnswer,
        }
        if tools:
            kwargs["tools"] = [_to_tool(tool) for tool in tools]

        response = await self._client.responses.parse(**kwargs)

        tool_requests = [
            ToolRequest(call_id=item.call_id, name=item.name, raw_args=item.arguments)
            for item in response.output
            if item.type == "function_call"
        ]

        usage = response.usage
        return ModelResponse(
            final_answer=response.output_parsed,
            tool_requests=tool_requests,
            model=response.model,
            input_tokens=usage.input_tokens if usage else 0,
            output_tokens=usage.output_tokens if usage else 0,
        )


def _to_input_item(item: HistoryItem) -> dict[str, Any]:
    """Converts a history item to a Responses API input item."""
    match item:
        case SystemMessage(content=content):
            return {"role": "system", "content": content}
        case UserMessage(content=content):
            return {"role": "user", "content": content}
        case ToolRequest(call_id=call_id, name=name, raw_args=raw_args):
            return {
                "type": "function_call",
                "call_id": call_id,
                "name": name,
                "arguments": raw_args,
            }
        case ToolOutput(call_id=call_id, content=content):
            return {"type": "function_call_output", "call_id": call_id, "output": content}
        case _:
            assert_never(item)


def _to_tool(spec: ToolSpec) -> dict[str, Any]:
    """Converts a tool spec to a Responses API function tool."""
    return {
        "type": "function",
        "name": spec.name,
        "description": spec.description,
        "parameters": spec.parameters,
    }
