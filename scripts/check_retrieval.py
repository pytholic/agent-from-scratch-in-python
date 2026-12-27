"""Prints the best chunks for each example question, next to the expected sources.

Created by @pytholic on 2026.12.27
"""

import json
from pathlib import Path

from agent_from_scratch.indexing import BM25Index, Corpus
from agent_from_scratch.retrieval import BM25Retriever

DATA_DIR = Path(__file__).parent.parent / "data"
TOP_K = 5


def main() -> None:
    corpus = Corpus(DATA_DIR / "docs")
    retriever = BM25Retriever(BM25Index(corpus.chunks))

    for line in (DATA_DIR / "questions.jsonl").read_text(encoding="utf-8").splitlines():
        question = json.loads(line)
        print(f"\n{question['id']}: {question['question']}")
        for source in question["expected_sources"]:
            print(f"  expected: {source}")
        for chunk, score in retriever.search(question["question"], TOP_K):
            print(f"  {score:5.2f}  {chunk.id}  {chunk.section}")


if __name__ == "__main__":
    main()
