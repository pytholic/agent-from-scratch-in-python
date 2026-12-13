"""Defines tools: plain functions turned into schemas the model can read and calls the agent can run.

Created by @pytholic on 2026.12.13
"""

import asyncio
import inspect
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ValidationError, create_model

from agent_from_scratch.clients import ToolSpec


@dataclass(frozen=True, slots=True)
class Tool:
    """A function with its name, description and the Pydantic model of its arguments."""

    name: str
    description: str
    arguments_model: type[BaseModel]
    fn: Callable[..., Any]

    def spec(self) -> ToolSpec:
        """Returns the description of this tool for the model client."""
        return ToolSpec(
            name=self.name,
            description=self.description,
            parameters=self.arguments_model.model_json_schema(),
        )


@dataclass(frozen=True, slots=True)
class ToolExecution:
    """What running a tool returned: a status and the text for the model."""

    status: Literal["success", "error"]
    content: str


def tool(fn: Callable[..., Any]) -> Tool:
    """Converts a function to a Tool."""
    sig = inspect.signature(fn)
    fields: dict[str, Any] = {}
    for param in sig.parameters.values():
        default = ... if param.default is inspect.Parameter.empty else param.default
        fields[param.name] = (param.annotation, default)

    model = create_model(f"{fn.__name__}_args", **fields)

    return Tool(
        name=fn.__name__,
        description=inspect.getdoc(fn) or "",
        arguments_model=model,
        fn=fn,
    )


class ToolRegistry:
    """Holds tools by name, describes them to the model and runs them on request."""

    def __init__(self, tools: Sequence[Tool]) -> None:
        counts = Counter(tool.name for tool in tools)
        duplicates = [name for name, count in counts.items() if count > 1]
        if duplicates:
            raise ValueError(f"Duplicate tool names: {duplicates}")
        self._tools: dict[str, Tool] = {tool.name: tool for tool in tools}

    def schemas(self) -> list[ToolSpec]:
        """Returns the spec of every tool, for the model client."""
        return [tool.spec() for tool in self._tools.values()]

    async def execute(self, name: str, raw_args: str) -> ToolExecution:
        """Runs the named tool with the model's raw argument string. Never raises."""
        tool = self._tools.get(name)
        if tool is None:
            return ToolExecution(status="error", content=f"Unknown tool: {name}")

        try:
            args = tool.arguments_model.model_validate_json(raw_args)
        except ValidationError as e:
            return ToolExecution(status="error", content=f"Invalid arguments: {e}")

        try:
            if inspect.iscoroutinefunction(tool.fn):
                result = await tool.fn(**dict(args))
            else:
                result = await asyncio.to_thread(tool.fn, **dict(args))
        except Exception as e:
            return ToolExecution(status="error", content=f"Tool raised an exception: {e}")

        return ToolExecution(status="success", content=str(result))
