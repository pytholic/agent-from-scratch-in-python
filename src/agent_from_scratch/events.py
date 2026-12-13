"""Defines the events an agent run produces and the final answer it returns.

Created by @pytholic on 2026.12.04
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field


class LLMCall(BaseModel, frozen=True):
    """An event representing a call to the LLM."""

    type: Literal["llm_call"] = "llm_call"
    model: str
    duration_ms: float
    input_tokens: int
    output_tokens: int


class ToolCall(BaseModel, frozen=True):
    """An event representing a call to a tool."""

    type: Literal["tool_call"] = "tool_call"
    call_id: str
    name: str
    args: dict[str, Any]


class ToolResult(BaseModel, frozen=True):
    """An event representing the result of a tool call."""

    type: Literal["tool_result"] = "tool_result"
    call_id: str
    name: str
    status: Literal["success", "error"]
    content: str
    duration_ms: float


class FinalAnswer(BaseModel):
    """The final answer returned by the agent."""

    answer: str
    sources: list[str]


class Usage(BaseModel):
    """Totals for one run."""

    llm_calls: int
    tool_calls: int
    input_tokens: int
    output_tokens: int


class Stop(BaseModel, frozen=True):
    """An event representing the agent stopping."""

    type: Literal["stop"] = "stop"
    reason: Literal["final_answer", "step_limit", "error"]
    final_answer: FinalAnswer | None = None
    usage: Usage | None = None
    error: str | None = None


Event = Annotated[LLMCall | ToolCall | ToolResult | Stop, Field(discriminator="type")]
