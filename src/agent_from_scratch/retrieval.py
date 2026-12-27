"""Finds the best chunks for a query.

Created by @pytholic on 2026.12.27
"""

import math
from typing import Protocol

from agent_from_scratch.indexing import BM25Index, Chunk, tokenize

K1 = 1.5
"""How much repeated words add to the score."""

B = 0.75
"""How much long chunks are penalized, from 0 (not at all) to 1 (fully)."""


class Retriever(Protocol):
    """Finds the chunks that best match a query."""

    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        """Returns at most `k` chunks with their scores, best first, or an empty list."""
        ...


class BM25Retriever:
    """Ranks chunks by the BM25 keyword score."""

    def __init__(self, index: BM25Index) -> None:
        self._index = index

    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        """Returns at most `k` chunks with a score above 0, best first."""
        query_words = set(tokenize(query))
        scores: list[tuple[Chunk, float]] = []
        for chunk, word_counts in zip(self._index.chunks, self._index.word_counts, strict=True):
            score = 0.0
            length_ratio = word_counts.total() / self._index.average_length
            for word in query_words:
                if word not in word_counts:
                    continue
                f = word_counts[word]
                n = self._index.chunk_frequency[word]
                N = len(self._index.chunks)
                # The "1 +" keeps the weight of very common words above 0.
                idf = math.log(1 + (N - n + 0.5) / (n + 0.5))
                score += idf * f * (K1 + 1) / (f + K1 * (1 - B + B * length_ratio))
            if score > 0:
                scores.append((chunk, score))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:k]
