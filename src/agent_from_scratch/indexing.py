"""Splits the documents into chunks and builds the search index.

Created by @pytholic on 2026.12.26
"""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

CHUNK_SIZE = 300
"""Target size of a chunk, in words."""


@dataclass(frozen=True, slots=True)
class Chunk:
    """One piece of a document, with the id used to cite it."""

    id: str
    doc: str
    section: str
    text: str


class Corpus:
    """A collection of documents split into chunks."""

    def __init__(self, docs_dir: Path) -> None:
        """Loads the documents from `docs_dir` and splits them into chunks."""
        self.chunks: list[Chunk] = []
        files = list(docs_dir.glob("*.txt"))
        if not files:
            raise FileNotFoundError(f"No .txt files found in {docs_dir}")
        for doc_path in sorted(files):
            doc_name = doc_path.stem
            text = doc_path.read_text(encoding="utf-8")
            self.chunks.extend(chunk_document(doc_name, text))
        self._chunks_by_id = {chunk.id: chunk for chunk in self.chunks}

    def get(self, chunk_id: str) -> Chunk:
        """Returns the chunk with the given id, or raises KeyError."""
        if chunk_id not in self._chunks_by_id:
            raise KeyError(f"No chunk with id {chunk_id}")
        return self._chunks_by_id[chunk_id]


class BM25Index:
    """The word counts of all chunks, ready for keyword scoring."""

    def __init__(self, chunks: Sequence[Chunk]) -> None:
        self.chunks = chunks
        self.word_counts: list[Counter[str]] = []
        self.chunk_frequency: Counter[str] = Counter()  # number of chunks with each word
        for chunk in chunks:
            searchable_text = f"{chunk.doc} {chunk.section} {chunk.text}"
            word_counts = Counter(tokenize(searchable_text))
            self.word_counts.append(word_counts)
            self.chunk_frequency.update(word_counts.keys())

        total_words = sum(word_counts.total() for word_counts in self.word_counts)
        self.average_length = total_words / len(chunks) if chunks else 0.0


def chunk_document(doc: str, text: str) -> list[Chunk]:
    """Splits a document into chunks with ids numbered in document order."""
    chunks: list[Chunk] = []
    for section, section_text in _split_sections(text):
        # Skip a section that has only a heading and no text below it.
        stripped_text = section_text.strip()
        if stripped_text.startswith("#") and "\n" not in stripped_text:
            continue

        for chunk_text in _group_blocks(section_text):
            chunk_id = f"{doc}#{len(chunks) + 1}"
            chunks.append(Chunk(id=chunk_id, doc=doc, section=section, text=chunk_text))
    return chunks


def _split_sections(document: str) -> list[tuple[str, str]]:
    """Splits a document into sections at headings, returning a list of (section, text) tuples."""
    sections: list[tuple[str, str]] = []
    current_item = ""
    current_section = ""
    current_text: list[str] = []
    for line in document.splitlines(keepends=True):
        marker, _, title = line.partition(" ")
        if marker in ("#", "##", "###"):
            if current_text:
                sections.append((current_section, "".join(current_text)))
                current_text = []

            # "#" is a Part, "##" is an Item, "###" is a heading inside an Item.
            title = title.strip()
            if marker == "#":
                current_item = ""
                current_section = title
            elif marker == "##":
                current_item = title
                current_section = title
            elif current_item:
                current_section = f"{current_item} > {title}"
            else:
                current_section = title

        current_text.append(line)

    if current_text:
        sections.append((current_section, "".join(current_text)))
    return sections


def _group_blocks(text: str) -> list[str]:
    """Groups the paragraphs and tables of a text into pieces of about `CHUNK_SIZE` words."""
    blocks = [block.strip() for block in text.split("\n\n") if block.strip()]
    groups: list[str] = []
    current_blocks: list[str] = []
    word_count = 0

    for block in blocks:
        current_blocks.append(block)
        word_count += len(block.split())
        # Close the group only after a whole block, so no paragraph or table is cut.
        if word_count >= CHUNK_SIZE:
            groups.append("\n\n".join(current_blocks))
            current_blocks = []
            word_count = 0

    if current_blocks:
        groups.append("\n\n".join(current_blocks))

    return groups


def tokenize(text: str) -> list[str]:
    """Splits a text into lowercase words and numbers."""
    text = text.lower()
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)  # 34,639 -> 34639
    text = re.sub(r"['\u2019]s\b", "", text)  # nvidia's -> nvidia, straight or curly quote
    # A decimal number, or a run of letters and digits in any language.
    return re.findall(r"\d+\.\d+|[^\W_]+", text)
