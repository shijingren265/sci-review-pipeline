---
name: sci-08-deep-reading-evidence-notes
description: Reads each acquired PDF in full and writes one structured note per paper plus a sharded evidence matrix with page locators and verbatim quotes, so every later claim, table cell, figure and citation is traceable. Includes a human spot-check. Use after PDFs are acquired and before outlining.
---

# 08 - Deep Reading & Evidence Notes

Shared rules: `../_shared/conventions.md` (section 11 first; sections 5 and 9 apply).

## Purpose
Build the evidence backbone. The draft may only assert what exists as a row here.

## Prerequisites
`literature/pdfs/` + `paper-status.csv` (`07` PASS), `literature/taxonomy.md` and `screening.csv`.

## Procedure
Process in batches of ~25 papers; track progress in `paper-status.csv` (add `read` column
`DONE|PENDING`). The module is resumable: skip papers already `DONE`.
0. Extract text once: `python tools/pdf_to_text.py <P>` (writes `literature/text/<id>.txt`, pages split by form
   feed; **reading order, never `-layout`**, which interleaves two-column papers). Check words/page: < 150 means
   scanned.
1. Read the **full PDF** (not only the abstract). If text extraction fails (scanned PDF), mark the
   paper `UNREADABLE` rather than inventing content. Set `read_depth: full` in the note's front matter **only**
   if you read the whole paper; otherwise write the real depth (e.g. `abstract + intro + conclusion`). Sections
   you did not extract must say `NOT EXTRACTED`, never be filled with plausible text.
2. Write `literature/notes/<paper-id>.md` with a front-matter block (`paper_id`, `title`, `year`,
   `citations`, `primary_leaf`, `tags`) and sections: Objective - Method - Key findings (with
   numbers) - Datasets/benchmarks - Limitations (author-stated and your own, labelled) - Relevance
   to the chosen angle - Notable figures/tables (number + page).
3. Add one row per usable claim to `literature/evidence/<primary-leaf>.csv`:
   `claim, value_or_detail, paper_id, page, locator (Fig./Table/Sec.), quote (<= 25 words, verbatim),
   confidence (high|medium|low), leaf`. `quote` must be copied from the PDF; leave it empty rather
   than paraphrase. `page` is the **PDF page index** (1-based, as in a PDF viewer), not the printed page label. Mark `confidence: low` for numbers read from a chart.
3b. Run `python tools/verify_evidence.py <P> --write-report`. It checks every quote is verbatim in the PDF on the
   stated page. Fix every failing row before the gate; this makes the spot-check a check of *meaning* only.
3c. Large corpora: give each reader agent one paper (or one page range of a long paper) and the protocol
   `sci-08-deep-reading-evidence-notes/READING-PROTOCOL.md` (generic paths; pass it to every reader agent); each writes `literature/notes/parts/<id>[.partN].md` and
   `literature/evidence/parts/<id>[.partN].csv`. Then run `python tools/merge_notes.py <P>` (merges parts
   into `notes/<id>.md` and `evidence/<leaf>.csv`; refuses a note whose `read_depth` is not `full`).
   **The parts are the source of truth: fix rows in the parts, never in the merged shards.**
3d. **Independent audit:** a different agent re-reads the cited page for a stratified sample (>= 5 rows per
   paper) and rates claim fidelity and value fidelity (`YES|PARTLY|NO`). Rewrite every non-YES row (usually a
   dropped hedge) in the parts, re-merge and re-verify. Report the observed error rate: it applies to the
   unaudited rows too.
4. Maintain `literature/evidence/evidence-index.md`: leaf -> shard file -> paper count -> row count.
5. Flag papers that yield no usable evidence (candidate for DROP via `06`).
6. **Spot-check:** select ~10% of rows (minimum 5, stratified by leaf) into
   `literature/evidence/spot-check.md` showing claim + quote + page. The researcher verifies them
   against the PDFs; any error means the whole batch is re-read.

## Deliverables
`literature/notes/<paper-id>.md`, `literature/evidence/*.csv`, `evidence-index.md`, `spot-check.md`.

## Evidence rules
Each note and row carries the arXiv ID. No claim enters the draft unless it is a row here. Papers
read become `CORPUS`.

## Quality gate
- `every-paper-noted`: each OBTAINED KEPT paper has a note or is `UNREADABLE` with a reason (lint `notes-present`).
- `full-read`: every note is `read_depth: full` (lint `read-depth`). If not, the verdict is **FAIL**, and the
  researcher may knowingly `ACCEPT` a shallower depth only by recording that choice in the handoff.
- `notes-structured`: all fixed sections are present.
- `independent-audit`: audit sample rated; every non-YES row corrected; the error rate is stated.
- `rows-verified`: every evidence row has paper_id, page, locator, confidence; `verify_evidence.py` passes (lint `evidence-verified`).
- `spot-check-passed`: the researcher reviewed the sample with zero errors, or errors were corrected and the batch re-read.
  The agent can never mark this PASS itself: until the researcher answers, the verdict is `BLOCKED`.

## Decisions
`RECOMMENDED` deepen notes on key papers; `REGENERATE` re-read a subset with a different extraction
focus; `CUSTOM` extraction instruction.

## Handoff
Papers read, evidence rows per leaf, no-evidence papers, spot-check result.

## Prompt template
```
Run sci-08 (Deep Reading). For each OBTAINED KEPT paper (batches of 25, resumable) read the full PDF,
write literature/notes/<id>.md with fixed sections, add evidence rows to
literature/evidence/<leaf>.csv (claim, value, paper_id, page, locator, verbatim quote, confidence),
update evidence-index.md, flag papers with no usable evidence, and build spot-check.md (~10% of
rows) for me to verify. Never paraphrase a quote. Append gate+handoff and wait.
```
