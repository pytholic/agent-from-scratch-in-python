"""Example that turns a plain Python function into a tool schema, without the decorator syntax.

Created by @pytholic on 2026.12.13
"""

import json
from typing import Annotated

from pydantic import Field

from agent_from_scratch.tools import tool


def search_docs(
    query: Annotated[str, Field(description="Words to search for in the documents.")],
    k: Annotated[int, Field(description="Maximum number of passages to return.")] = 5,
) -> str:
    """Find passages in the documents that match a query."""
    return f"Top {k} passages for: {query}"


if __name__ == "__main__":
    search_docs_tool = tool(search_docs)
    print(json.dumps(search_docs_tool.spec().parameters, indent=2))
    print(search_docs_tool.fn("revenue"))
