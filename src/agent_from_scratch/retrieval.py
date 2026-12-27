"""Finds the best chunks for a query.

Created by @pytholic on 2026.12.27
"""

from typing import Protocol

from agent_from_scratch.indexing import BM25Index, Chunk


class Retriever(Protocol):
    """Finds the chunks that best match a query."""

    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        """Returns at most `k` chunks with their scores, best first, or an empty list."""
        ...


class BM25Retriever:
    """Ranks chunks by the BM25 keyword score."""

    def __init__(self, index: BM25Index) -> None:
        self._index = index
