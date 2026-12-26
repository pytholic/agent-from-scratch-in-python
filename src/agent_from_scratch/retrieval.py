"""Splits the documents into chunks and finds the best chunks for a query.

Created by @pytholic on 2026.12.26
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Chunk:
    """One piece of a document, with the id used to cite it."""

    id: str
    doc: str
    section: str
    text: str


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
