from agent_from_scratch.retrieval import _split_sections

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
