from pathlib import Path

import pytest

from agent_from_scratch.retrieval import (
    CHUNK_SIZE,
    Corpus,
    _split_sections,
    _tokenize,
    chunk_document,
)

DOC = "acme-10k"
DOCUMENT = """Cover text

### Form 10-K

# Part I

## Item 1. Business

We make chips.

### Products

| GPU | CPU |
| 1 | 2 |

# Part II

### Overview

Last line without a newline"""


def test_corpus_loads_files_in_name_order_and_gets_chunk_by_id(tmp_path: Path) -> None:
    (tmp_path / "beta.txt").write_text("Beta text", encoding="utf-8")
    (tmp_path / "alpha.txt").write_text("Alpha text", encoding="utf-8")

    corpus = Corpus(tmp_path)

    assert [chunk.id for chunk in corpus.chunks] == ["alpha#1", "beta#1"]
    assert corpus.get("beta#1").text == "Beta text"


def test_corpus_get_unknown_id_raises(tmp_path: Path) -> None:
    (tmp_path / "alpha.txt").write_text("Alpha text", encoding="utf-8")

    with pytest.raises(KeyError):
        Corpus(tmp_path).get("alpha#2")


def test_corpus_folder_without_documents_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Corpus(tmp_path)


def test_chunk_document_skips_empty_headings_and_numbers_chunks_in_order() -> None:
    chunks = chunk_document(DOC, DOCUMENT)

    assert [(chunk.id, chunk.section) for chunk in chunks] == [
        (f"{DOC}#1", ""),
        (f"{DOC}#2", "Item 1. Business"),
        (f"{DOC}#3", "Item 1. Business > Products"),
        (f"{DOC}#4", "Overview"),
    ]


def test_chunk_document_splits_long_text_and_keeps_every_paragraph() -> None:
    paragraphs = [f"p{number} " + "word " * (CHUNK_SIZE // 2) + "end" for number in range(5)]

    chunks = chunk_document(DOC, "\n\n".join(paragraphs))

    assert len(chunks) == 3
    assert "\n\n".join(chunk.text for chunk in chunks) == "\n\n".join(paragraphs)


def test_chunk_document_keeps_large_table_whole_with_its_units_line() -> None:
    units = "(In millions)"
    table = "\n".join(["| Year | Revenue |"] + ["| 2025 | 42 |"] * CHUNK_SIZE)

    chunks = chunk_document(DOC, f"{units}\n\n{table}\n\nNext paragraph.")

    assert [chunk.text for chunk in chunks] == [f"{units}\n\n{table}", "Next paragraph."]


def test__split_sections_keeps_all_text() -> None:
    sections = _split_sections(DOCUMENT)

    assert "".join(text for _, text in sections) == DOCUMENT


def test__split_sections_labels_each_section_with_its_item() -> None:
    labels = [label for label, _ in _split_sections(DOCUMENT)]

    assert labels == [
        "",
        "Form 10-K",
        "Part I",
        "Item 1. Business",
        "Item 1. Business > Products",
        "Part II",
        "Overview",
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Revenue, (REVENUE)!", ["revenue", "revenue"], id="case-and-punctuation"),
        pytest.param("$1,234,567", ["1234567"], id="thousands-separators"),
        pytest.param("January 27,2025", ["january", "27", "2025"], id="date-without-space"),
        pytest.param("up 3.5%.", ["up", "3.5"], id="decimal"),
        pytest.param("AMD's AMD\u2019s", ["amd", "amd"], id="straight-and-curly-possessive"),
        pytest.param("long-term MI350X", ["long", "term", "mi350x"], id="hyphen-and-model-name"),
        pytest.param("Nestlé", ["nestlé"], id="accented-letter"),
        pytest.param("| — |", [], id="no-words"),
    ],
)
def test__tokenize_returns_words_and_numbers(text: str, expected: list[str]) -> None:
    assert _tokenize(text) == expected
