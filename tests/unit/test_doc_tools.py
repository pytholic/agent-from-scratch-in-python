"""Tests for the document tools."""

import json
from pathlib import Path

import pytest

from agent_from_scratch.doc_tools import calculate, make_doc_tools
from agent_from_scratch.indexing import BM25Index, Corpus
from agent_from_scratch.retrieval import BM25Retriever
from agent_from_scratch.tools import ToolRegistry

LONG_TAIL = "total inventories were 7920"
DOCUMENT = f"""## Revenue

Revenue grew.

## Inventories

Inventories {"rose " * 100}{LONG_TAIL}

## Risks

Supply risk.
"""


@pytest.fixture
def registry(tmp_path: Path) -> ToolRegistry:
    (tmp_path / "acme.txt").write_text(DOCUMENT, encoding="utf-8")
    corpus = Corpus(tmp_path)
    return ToolRegistry(make_doc_tools(corpus, BM25Retriever(BM25Index(corpus.chunks))))


async def test_search_docs_returns_best_hit_first_with_cut_preview(
    registry: ToolRegistry,
) -> None:
    result = await registry.execute("search_docs", json.dumps({"query": "inventories rose"}))

    assert result.status == "success"
    assert result.content.startswith("[acme#2] acme > Inventories")
    assert result.content.endswith("...")
    assert LONG_TAIL not in result.content


async def test_search_docs_keeps_short_chunk_whole(registry: ToolRegistry) -> None:
    result = await registry.execute("search_docs", json.dumps({"query": "supply"}))

    assert result.content.endswith("Supply risk.")


async def test_search_docs_without_hits_returns_text(registry: ToolRegistry) -> None:
    result = await registry.execute("search_docs", json.dumps({"query": "dividend"}))

    assert result.status == "success"
    assert result.content
    assert "[acme#" not in result.content


@pytest.mark.parametrize(
    ("chunk_id", "neighbors"),
    [
        pytest.param("acme#1", ["acme#2"], id="first"),
        pytest.param("acme#2", ["acme#1", "acme#3"], id="middle"),
        pytest.param("acme#3", ["acme#2"], id="last"),
    ],
)
async def test_read_chunk_lists_only_existing_neighbors(
    registry: ToolRegistry, chunk_id: str, neighbors: list[str]
) -> None:
    result = await registry.execute("read_chunk", json.dumps({"chunk_id": chunk_id}))

    listed = [line.split()[-1] for line in result.content.splitlines() if " chunk: " in line]
    assert listed == neighbors


async def test_read_chunk_returns_full_text_of_search_hit(registry: ToolRegistry) -> None:
    result = await registry.execute("read_chunk", json.dumps({"chunk_id": "acme#2"}))

    assert result.content.endswith(LONG_TAIL)


async def test_read_chunk_unknown_id_is_an_error(registry: ToolRegistry) -> None:
    result = await registry.execute("read_chunk", json.dumps({"chunk_id": "acme#99"}))

    assert result.status == "error"
    assert "acme#99" in result.content


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        pytest.param("2 + 3 * 4", 14, id="precedence"),
        pytest.param("(2 + 3) * 4", 20, id="parentheses"),
        pytest.param("10 - 4 / 2", 8.0, id="subtract-and-divide"),
        pytest.param("-(+5) + 2", -3, id="unary-signs"),
        pytest.param("2 ** (3 + 7)", 1024, id="computed-exponent"),
        pytest.param("(130497 - 60922) / 60922 * 100", 114.20341, id="growth-percentage"),
    ],
)
def test_calculate_valid_expression_returns_value(expression: str, expected: float) -> None:
    assert calculate(expression) == pytest.approx(expected)


@pytest.mark.parametrize(
    "expression",
    [
        pytest.param("__import__('os')", id="call"),
        pytest.param("revenue + 1", id="name"),
        pytest.param("(1).real", id="attribute"),
        pytest.param("7 % 2", id="unlisted-operator"),
        pytest.param("True + 1", id="boolean"),
        pytest.param("'a' * 3", id="string"),
        pytest.param("193,737", id="thousands-separator"),
        pytest.param("2 +", id="syntax-error"),
    ],
)
def test_calculate_unsupported_input_raises_value_error(expression: str) -> None:
    with pytest.raises(ValueError):
        calculate(expression)


@pytest.mark.parametrize(
    "expression",
    [
        pytest.param("9 ** 9 ** 9", id="huge-exponent"),
        pytest.param("((9 ** 99) ** 99) ** 99", id="nested-base"),
    ],
)
def test_calculate_huge_power_raises_value_error(expression: str) -> None:
    with pytest.raises(ValueError):
        calculate(expression)


def test_calculate_division_by_zero_raises() -> None:
    with pytest.raises(ZeroDivisionError):
        calculate("1 / 0")
