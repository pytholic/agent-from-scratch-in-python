"""Defines the tools the agent uses to search and read documents and to do arithmetic.

Created by @pytholic on 2026.12.27
"""

import ast
import contextlib
import operator
from typing import Annotated

from pydantic import Field

from agent_from_scratch.indexing import Corpus
from agent_from_scratch.retrieval import Retriever
from agent_from_scratch.tools import Tool, tool

MAX_POWER_BITS = 10_000
PREVIEW_CHARS = 300

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def make_doc_tools(corpus: Corpus, retriever: Retriever) -> list[Tool]:
    """Returns the tools that work on the given corpus and retriever."""

    @tool
    def search_docs(
        query: Annotated[
            str, Field(description="A few keywords, e.g. 'AMD inventories 2025 2024'.")
        ],
        k: Annotated[int, Field(ge=1, le=10, description="Number of results.")] = 5,
    ) -> str:
        """Searches the Nvidia and AMD annual reports and returns the best passages.

        Each result has a chunk id, the document, the section and a preview of the text.
        A preview that ends with "..." is cut off. Read that chunk with read_chunk
        before you answer from it.
        The search matches words, so use a few keywords, not a full question. Search for
        one company at a time. If the answer is missing, try other words.
        """
        hits = retriever.search(query, k)
        if not hits:
            return "No matches. Try other keywords."
        return "\n\n".join(
            f"[{chunk.id}] {chunk.doc} > {chunk.section}\n{_make_preview(chunk.text)}"
            for chunk, _ in hits
        )

    @tool
    def read_chunk(
        chunk_id: Annotated[
            str, Field(description="A chunk id from search_docs, e.g. 'nvidia-10k-fy2026#234'.")
        ],
    ) -> str:
        """Returns the full text of one chunk of an annual report.

        The result also has the ids of the previous and next chunks. A section or table
        can continue there, so read a neighbor if the answer is not in this chunk.
        """
        try:
            chunk = corpus.get(chunk_id)
        except KeyError as e:
            raise ValueError(f"No chunk with id {chunk_id}. Use an id from search_docs.") from e

        doc, number = chunk.id.rsplit("#", 1)
        lines = [f"[{chunk.id}] {chunk.doc} > {chunk.section}"]
        for label, offset in (("Previous", -1), ("Next", 1)):
            neighbor_id = f"{doc}#{int(number) + offset}"
            with contextlib.suppress(KeyError):
                corpus.get(neighbor_id)
                lines.append(f"{label} chunk: {neighbor_id}")
        return "\n".join([*lines, "", chunk.text])

    return [search_docs, read_chunk, tool(calculate)]


def _make_preview(text: str) -> str:
    """Returns the start of the text, ending with "..." if it was cut."""
    if len(text) <= PREVIEW_CHARS:
        return text
    return f"{text[:PREVIEW_CHARS]}..."


def calculate(
    expression: Annotated[
        str, Field(description="Arithmetic only. Write numbers without commas, e.g. 193737.")
    ],
) -> int | float:
    """Calculates a mathematical expression and returns the result.

    The expression can contain numbers, parentheses, and the operators +, -, *, /, **.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid expression: {expression}") from e
    return _evaluate(tree.body)


def _evaluate(node: ast.expr) -> int | float:
    """Returns the value of an arithmetic syntax tree node."""
    match node:
        case ast.Constant(value=int() | float() as value) if not isinstance(value, bool):
            return value
        case ast.BinOp(left=left, op=op, right=right) if type(op) in OPERATORS:
            left_value, right_value = _evaluate(left), _evaluate(right)
            if isinstance(op, ast.Pow):
                _check_power_size(left_value, right_value)
            return OPERATORS[type(op)](left_value, right_value)
        case ast.UnaryOp(op=op, operand=operand) if type(op) in OPERATORS:
            return OPERATORS[type(op)](_evaluate(operand))
        case _:
            raise ValueError(f"Unsupported syntax: {ast.unparse(node)}")


def _check_power_size(base: int | float, exponent: int | float) -> None:
    """Raises ValueError if an integer power would be too large to compute."""
    if isinstance(base, int) and isinstance(exponent, int):
        if base.bit_length() * exponent > MAX_POWER_BITS:
            raise ValueError("Power is too large to compute. Use a smaller base or exponent.")


if __name__ == "__main__":
    import asyncio
    import json
    from pathlib import Path

    from agent_from_scratch.indexing import BM25Index
    from agent_from_scratch.retrieval import BM25Retriever
    from agent_from_scratch.tools import ToolRegistry

    corpus = Corpus(Path("data/docs"))
    retriever = BM25Retriever(BM25Index(corpus.chunks))
    registry = ToolRegistry(make_doc_tools(corpus, retriever))
    print(registry.schemas())  # noqa: T201

    for expression in ["(193737 - 1000) / 1000", "1 / 0"]:
        raw_args = json.dumps({"expression": expression})
        print(asyncio.run(registry.execute("calculate", raw_args)))  # noqa: T201
