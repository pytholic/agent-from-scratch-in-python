"""Defines tools: plain functions turned into schemas the model can read and calls the agent can run.

Created by @pytholic on 2026.12.13
"""

import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, create_model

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
