from typing import Annotated

import pytest
from pydantic import Field

from agent_from_scratch.tools import ToolExecution, ToolRegistry, tool

A_DESCRIPTION = "The first number."
DEFAULT_B = 1
ERROR_TEXT = "kaput"


@tool
def add(
    a: Annotated[int, Field(description=A_DESCRIPTION)],
    b: int = DEFAULT_B,
) -> int:
    """Add two numbers."""
    return a + b


@tool
async def add_async(a: int) -> int:
    """Add ten to a number."""
    return a + 10


@tool
def explode() -> str:
    """Always fails."""
    raise ValueError(ERROR_TEXT)


@pytest.fixture
def registry() -> ToolRegistry:
    return ToolRegistry([add, add_async, explode])


def test_spec_reports_types_descriptions_required_and_defaults() -> None:
    spec = add.spec()

    assert spec.name == "add"
    assert spec.description == "Add two numbers."
    assert spec.parameters["required"] == ["a"]
    assert spec.parameters["properties"]["a"]["description"] == A_DESCRIPTION
    assert spec.parameters["properties"]["a"]["type"] == "integer"
    assert spec.parameters["properties"]["b"]["default"] == DEFAULT_B


@pytest.mark.parametrize(
    ("name", "raw_args", "expected_content"),
    [
        pytest.param("add", '{"a": 2}', "3", id="sync_uses_default"),
        pytest.param("add_async", '{"a": 2}', "12", id="async"),
    ],
)
async def test_execute_valid_call_returns_success(
    registry: ToolRegistry, name: str, raw_args: str, expected_content: str
) -> None:
    result = await registry.execute(name, raw_args)

    assert result == ToolExecution(status="success", content=expected_content)


@pytest.mark.parametrize(
    ("name", "raw_args"),
    [
        pytest.param("missing_tool", '{"a": 1}', id="unknown_tool"),
        pytest.param("add", "not json", id="invalid_json"),
        pytest.param("add", '{"a": "x"}', id="wrong_type"),
        pytest.param("add", "{}", id="missing_required_argument"),
    ],
)
async def test_execute_bad_call_returns_error_without_raising(
    registry: ToolRegistry, name: str, raw_args: str
) -> None:
    result = await registry.execute(name, raw_args)

    assert result.status == "error"


async def test_execute_function_that_raises_returns_error_with_its_text(
    registry: ToolRegistry,
) -> None:
    result = await registry.execute("explode", "{}")

    assert result.status == "error"
    assert ERROR_TEXT in result.content


def test_registry_duplicate_tool_names_raises() -> None:
    with pytest.raises(ValueError, match="add"):
        ToolRegistry([add, add])
