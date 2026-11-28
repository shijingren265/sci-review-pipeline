---
name: sci-07-pdf-acquisition
description: Closes PDF gaps after sci-03 - obtains full texts still missing for KEPT papers (published versions, non-arXiv additions) only from legal sources, validates them, and maintains paper-status.csv. Use after the taxonomy selects the kept papers and before deep reading.
---

# 07 - PDF Acquisition (gap closing)

Shared rules: `../_shared/conventions.md` (section 11 first; **section 8, legal sources**, is binding).

## Purpose
`03` already downloaded arXiv PDFs. `07` makes sure **every KEPT paper** has a readable full text and
handles the leftovers, so deep reading never works from abstracts alone.

## Prerequisites
`literature/screening.csv` / `taxonomy.md` (`06` PASS), `literature/paper-status.csv`.

## Procedure
1. Compare KEPT paper ids with `paper-status.csv`. Re-run `tools/download_pdfs.py` for any KEPT paper
   that is not `OBTAINED` (it is resumable and skips valid files).
2. For still-missing papers, try in order: OpenAlex open-access location
   (`/works/<id>?select=open_access,best_oa_location`), the publisher's open-access page, the
   author's repository page. Download only if the link is explicitly open access.
3. Anything else: list for the researcher, who may supply the PDF themselves, use institutional
   access in their own logged-in browser, or request interlibrary loan. **Never** use shadow
   libraries; never ask for credentials; respect robots.txt and rate limits.
4. For non-arXiv additions: key = `doi-<doi with / replaced by _>`; add a row to `results.csv`-style
   metadata in `paper-status.csv` and to `screening.csv`.
5. Validate every file (header, trailer, size, SHA-256, page count). Update `paper-status.csv`
   (`paper_id,status,source,path,sha256,pages,note`; `path` is relative to the project root) with `OBTAINED` or
   `MISSING` + reason.
6. Report obtained/missing, and flag `BLOCKED` if a **critical** paper (a benchmark, or the only
   paper for a leaf) is missing.

## Deliverables
`literature/pdfs/` complete, `literature/paper-status.csv` current.

## Evidence rules
A paper without an OBTAINED PDF may not be deep-read or cited as `CORPUS`. It may be cited only as
`BACKGROUND` after a researcher-approved quick read of what is legally accessible.

## Quality gate
- `kept-have-pdfs`: every KEPT, non-critical-missing paper has a valid PDF (lint `pdfs-present`).
- `status-current`: `paper-status.csv` has a row for every KEPT paper.
- `missing-reported`: every MISSING paper has a reason and a proposed legal route.
- `no-illegal-sources`: sources column contains only allowed sources.

## Decisions
`ACCEPT` drop remaining missing papers; `RECOMMENDED` drop only non-critical missing ones;
`REGENERATE` retry other legal sources; `CUSTOM` e.g. "I will add PDFs manually".

## Handoff
Obtained vs missing counts; dropped papers; confirmation PDF set equals KEPT set.

## Prompt template
```
Run sci-07 (PDF Acquisition). Compare KEPT papers (literature/screening.csv) with
literature/paper-status.csv; retry arXiv via tools/download_pdfs.py; for the rest use only open-access
links (OpenAlex best_oa_location). Never use shadow libraries or ask for credentials. List what I must
supply myself. Validate files and update paper-status.csv. Run tools/lint_project.py, append
gate+handoff, wait.
```
