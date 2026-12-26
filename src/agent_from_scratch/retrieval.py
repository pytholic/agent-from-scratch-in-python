"""Splits the documents into chunks and finds the best chunks for a query.

Created by @pytholic on 2026.12.26
"""

from dataclasses import dataclass

CHUNK_SIZE = 300
"""Target size of a chunk, in words."""


@dataclass(frozen=True, slots=True)
class Chunk:
    """One piece of a document, with the id used to cite it."""

    id: str
    doc: str
    section: str
    text: str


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
