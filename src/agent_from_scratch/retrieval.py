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
    """Ranks chunks by the BM25 keyword score.

    The score of a chunk is a sum over the query words:

        idf * f * (K1 + 1) / (f + K1 * (1 - B + B * length_ratio))

    Each part answers one question about a query word and the chunk:

    - Is the word rare? `idf` is high for a word in few chunks and close to 0 for a word
      in almost all chunks, like "the".
    - How often is the word in this chunk? `f` is the number of matches. Each repeat adds
      less: with `K1 = 1.5` and a chunk of average length, 1 match gives 1.0, 2 give 1.43
      and 10 give 2.17. The limit is `K1 + 1`.
    - Is the chunk long? `length_ratio` is its length divided by the average length. Long
      chunks match more words by chance, so each match counts less: with `B = 0.75`, one
      match gives 1.29 at half the average length and 0.69 at twice the average length.

    A chunk that matches more of the query words usually wins. Only exact words match, not
    synonyms, and the word order does not matter.
    """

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
