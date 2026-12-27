from agent_from_scratch.indexing import BM25Index, Chunk
from agent_from_scratch.retrieval import BM25Retriever


def make_retriever(*texts: str) -> BM25Retriever:
    chunks = [
        Chunk(id=f"acme#{number}", doc="acme", section="", text=text)
        for number, text in enumerate(texts, start=1)
    ]
    return BM25Retriever(BM25Index(chunks))


def search_ids(retriever: BM25Retriever, query: str, k: int = 10) -> list[str]:
    return [chunk.id for chunk, _ in retriever.search(query, k)]


def test_search_ranks_chunk_with_rare_word_first() -> None:
    retriever = make_retriever("revenue grew", "revenue fell", "instinct grew", "revenue rose")

    assert search_ids(retriever, "Instinct revenue")[0] == "acme#3"


def test_search_ranks_shorter_chunk_first_when_matches_are_equal() -> None:
    long_text = "revenue " + "the " * 50
    retriever = make_retriever(long_text, "revenue grew")

    assert search_ids(retriever, "revenue") == ["acme#2", "acme#1"]


def test_search_returns_only_matching_chunks() -> None:
    retriever = make_retriever("revenue grew", "costs fell")

    assert search_ids(retriever, "revenue") == ["acme#1"]
    assert search_ids(retriever, "dividend") == []


def test_search_returns_at_most_k_chunks() -> None:
    retriever = make_retriever("revenue grew", "revenue fell", "revenue rose")

    assert len(search_ids(retriever, "revenue", k=2)) == 2


def test_search_with_empty_index_returns_nothing() -> None:
    assert search_ids(make_retriever(), "revenue") == []
