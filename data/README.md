# Corpus

This folder has the documents that the agent searches and the questions that test it.
This page records how they were made, so that the work can be repeated.

| Path              | Content                            | In git |
| ----------------- | ---------------------------------- | ------ |
| `raw/`            | The filings as downloaded (HTML)   | No     |
| `docs/`           | The filings as plain text          | No     |
| `docs.sha256`     | Checksums of the text files        | Yes    |
| `questions.jsonl` | 10 questions with expected answers | Yes    |

## Documents

Each document is a Form 10-K, the annual report that a US public company files with the SEC.

| File                | Fiscal year | Period                   | Filing ID            |
| ------------------- | ----------- | ------------------------ | -------------------- |
| `nvidia-10k-fy2026` | 2026        | 2025-01-27 to 2026-01-25 | 0001045810-26-000021 |
| `amd-10k-fy2025`    | 2025        | 2024-12-29 to 2025-12-27 | 0000002488-26-000018 |

The two periods overlap by about 11 months, so the numbers can be compared.

The filing text is not in git. The SEC [permits reuse](https://www.sec.gov/about/privacy-information),
but its policy does not say if the companies keep the copyright.

## Rebuild the text

1. Add `SEC_USER_AGENT` to `.env`. The SEC asks scripts for a name and a contact email.
2. Run `uv run python scripts/download_filings.py`.
3. Run `cd data && shasum -a 256 -c docs.sha256`. Both files must show `OK`.

If you change the script on purpose, update the checksums:
`cd data && shasum -a 256 docs/*.txt > docs.sha256`.

## How the HTML becomes text

- A line that is fully bold becomes a heading, because the filings have no heading tags.
  `#` is a Part, `##` is an Item and `###` is a smaller section.
- Each table row becomes one line with `|` between the cells. `$`, `%` and `)` join their number.
- Hidden data, page headers, page numbers and tables of contents are removed.

The HTML has a tag on each financial figure. We used the tags to check that all visible
figures are in the text.

## How the questions were made

1. Find facts in the saved text, not in other sources.
2. Write a mix: 3 lookups, 2 calculations, 3 comparisons and 2 questions with no answer.
3. Name the fiscal year in each question.
4. Check that each supporting quote is in the text, below the named section.
5. For a question with no answer, search the text to confirm that the answer is missing.

Claude Code found the facts and wrote the drafts. The project owner reviewed and approved the questions.

`expected_sources` holds the document name and the section label of the chunks, written exactly as
in `Chunk.doc` and `Chunk.section` and joined with `>`. An empty list means that the documents
cannot answer the question.

## Known limits

- The AMD text has an error from the original report. Two Client segment numbers are swapped.
  Unit shipments rose 15% and the average selling price rose 31%. AMD corrected this in an
  [amendment](https://www.sec.gov/Archives/edgar/data/2488/000000248826000021/amd-20251227.htm).
  No question uses these numbers.
- Some small headings are italic, not bold. They stay as plain text.
- Nvidia puts its financial statements in Item 15. AMD puts them in Item 8.
