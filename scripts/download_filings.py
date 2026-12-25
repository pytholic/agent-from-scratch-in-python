"""Downloads the annual reports used as the agent's corpus and saves them as text.

Downloading reads SEC_USER_AGENT from the environment or `.env`.

Created by @pytholic on 2026.12.25
"""

import os
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

from dotenv import load_dotenv

ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data"
FILING_URLS = {
    "nvidia-10k-fy2026": f"{ARCHIVE_URL}/1045810/000104581026000021/nvda-20260125.htm",
    "amd-10k-fy2025": f"{ARCHIVE_URL}/2488/000000248826000018/amd-20251227.htm",
}
DATA_DIR = Path(__file__).parents[1] / "data"
XHTML = "{http://www.w3.org/1999/xhtml}"


def main() -> None:
    """Downloads any missing filing, then writes each one to `data/docs/` as text."""
    (DATA_DIR / "raw").mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "docs").mkdir(exist_ok=True)
    for name, url in FILING_URLS.items():
        raw_path = DATA_DIR / "raw" / f"{name}.htm"
        if not raw_path.exists():
            download(url, raw_path)
        body = ET.parse(raw_path).getroot().find(f"{XHTML}body")
        assert body is not None, f"{raw_path} has no body"
        text_path = DATA_DIR / "docs" / f"{name}.txt"
        text_path.write_text("\n\n".join(iter_blocks(body)) + "\n", encoding="utf-8")
        print(f"{text_path}: {text_path.stat().st_size:,} bytes")


def download(url: str, path: Path) -> None:
    """Saves the file at `url` to `path`."""
    load_dotenv()
    request = urllib.request.Request(url, headers={"User-Agent": os.environ["SEC_USER_AGENT"]})
    with urllib.request.urlopen(request, timeout=60) as response:
        path.write_bytes(response.read())


def iter_blocks(element: ET.Element) -> Iterator[str]:
    """Yields the headings, paragraphs and tables under `element` in reading order."""
    for child in element:
        style = child.get("style", "")
        # Hidden XBRL data, and the running header and footer of each page.
        if "display:none" in style or "min-height" in style:
            continue
        if child.tag == f"{XHTML}table":
            # Tables that link only to other parts of the page are tables of contents.
            links = [a.get("href", "") for a in child.iter(f"{XHTML}a")]
            is_contents = links and all(link.startswith("#") for link in links)
            if not is_contents and (table := format_table(child)):
                yield table
        elif any(node.tag in (f"{XHTML}div", f"{XHTML}table") for node in child.iterfind(".//*")):
            yield from iter_blocks(child)
        elif (text := normalize_text(child)) and not text.isdigit():  # Skips page numbers.
            yield f"{heading_marker(child, text)}{text}"


def heading_marker(element: ET.Element, text: str) -> str:
    """Returns the `#` prefix for an all-bold block, else an empty string."""
    spans = [span for span in element.iter(f"{XHTML}span") if normalize_text(span)]
    is_bold = spans and all("font-weight:700" in span.get("style", "") for span in spans)
    if not is_bold or text.startswith("("):
        return ""
    if text.upper().startswith("PART "):
        return "# "
    return "## " if text.upper().startswith("ITEM ") else "### "


def format_table(table: ET.Element) -> str:
    """Returns the table as `|`-separated rows with aligned columns."""
    rows = [read_cells(row) for row in table.iter(f"{XHTML}tr")]
    rows = [row for row in rows if row]
    columns = sorted({column for row in rows for column in row})
    return "\n".join("| " + " | ".join(row.get(c, "") for c in columns) + " |" for row in rows)


def read_cells(row: ET.Element) -> dict[int, str]:
    """Maps grid column to text, joining `$`, `%` and `)` cells to their numbers."""
    cells: dict[int, str] = {}
    column = 0
    currency_column = None
    for cell in row.iterfind(f"{XHTML}td"):
        text = normalize_text(cell)
        if text == "$":
            currency_column = column
        elif text.startswith((")", "%")) and cells:
            cells[max(cells)] += text
        elif text:
            if currency_column is None:
                cells[column] = text
            else:
                cells[currency_column] = f"${text}"
                currency_column = None
        column += int(cell.get("colspan", "1"))
    return cells


def normalize_text(element: ET.Element) -> str:
    """Returns the element's text with runs of whitespace collapsed."""
    return " ".join("".join(element.itertext()).split())


if __name__ == "__main__":
    main()
