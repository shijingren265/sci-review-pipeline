---
name: sci-03-search-enrich-select
description: Runs the chosen arXiv query, de-duplicates, enriches every record with OpenAlex citation counts, applies the citation/recency selection rule, writes the results table (Index, arXiv ID, Full title, Authors, Year, Citations), and downloads the selected PDFs into literature/pdfs. Use after the query is chosen.
---

# 03 - Search Execution, OpenAlex Enrichment & Candidate Selection

Shared rules: `../_shared/conventions.md` (section 11 first; sections 5 and 8 apply).

## Purpose
Produce the candidate paper set with an auditable selection rule, a human-readable results table,
and the downloaded full texts.

## Prerequisites
`search/queries.md` has a chosen query (`02` PASS); `project.md` has categories, dates and the
OpenAlex rule.

## Procedure
Run from the pipeline repo; `<P>` is the project folder.
1. **Search**
   `python tools/arxiv_fetch.py --query "<chosen>" --cat <c1> --cat <c2> --from <date_from> --to <date_to> --max 500 --out <P>/search/raw.json --log <P>/search/search-log.md`
   De-duplicates by arXiv ID and normalized title; appends the exact query and hit counts to
   `search-log.md`. If the script exits non-zero (arXiv down), fall back to OpenAlex search
   (`/works?search=...&filter=primary_location.source.id:S4306400194`), keep only records with an
   arXiv ID, and note the fallback in the log.
2. **Enrich + select**
   `OPENALEX_API_KEY=... python tools/openalex_enrich.py --raw <P>/search/raw.json --out-dir <P>/search --min-citations <N> --recent-months <R>`
   Rule: INCLUDE if citations >= N, or published within R months; otherwise EXCLUDE. Records with
   no OpenAlex match have `Citations = UNKNOWN` (never 0) and are kept only by the recency rule.
   Matching uses every arXiv id an OpenAlex work carries (`ids.arxiv`, locations), because OpenAlex merges a
   preprint into its published version and then the arXiv DOI no longer matches (this bug once turned 3 of 30
   cited surveys into UNKNOWN). **If OpenAlex answers HTTP 429 the tool stops with a clear message instead
   of waiting** (the keyless quota is shared per IP and can be empty for hours): set `OPENALEX_API_KEY`
   (free) and re-run; do not invent citation counts.
   Present the UNKNOWN and borderline-excluded rows to the researcher. Record any manual decision in
   `search/overrides.csv` (`arxiv_id,decision,reason`) and re-run step 2 with
   `--overrides <P>/search/overrides.csv`; overrides are applied after the rule and survive re-runs.
3. **Results table** `search/results.md` is generated with exactly:
   `| Index | arXiv ID | Full title | Authors | Year | Citations |`. Authors = first author + "et al."
   Full author list, OpenAlex id, decision and reason are in `search/results.csv`.
4. **Download**
   `python tools/download_pdfs.py --results <P>/search/results.csv --out <P>/literature/pdfs`
   Saves `<arXiv-ID>.pdf`, validates (header, trailer, size, SHA-256, pages), rate-limited to one
   request per 3 s, resumable. Writes `literature/paper-status.csv`. For > 100 papers, use
   `--limit 25` per batch and repeat.
5. **Report**: counts (retrieved, duplicates removed, matched in OpenAlex, selected, UNKNOWN,
   downloaded, missing). Run `python tools/lint_project.py <P>`.

## Deliverables
`search/raw.json`, `search/results.csv`, `search/results.md`, `search/search-log.md` (appended),
`literature/pdfs/*.pdf`, `literature/paper-status.csv`.

## Evidence rules
Citation counts come only from OpenAlex and are dated in `results.md`. UNKNOWN is never shown as 0.
No PDF source other than arXiv here (conventions section 8).

## Quality gate
- `table-columns`: `results.md` header exactly Index | arXiv ID | Full title | Authors | Year | Citations (lint `results-columns`).
- `table-consistent`: table rows equal the INCLUDE rows in `results.csv` (lint `results-consistent`).
- `every-row-decided`: every record has INCLUDE/EXCLUDE and a reason.
- `unknown-honest`: no UNKNOWN shown as a number (lint `results-unknown`).
- `pdfs-valid`: every INCLUDE paper has a valid PDF or is `MISSING` with a note (lint `pdfs-present`).
- `search-logged`: query, date, hits are in `search-log.md`.
Missing PDFs for a critical paper -> `BLOCKED`; otherwise they pass to `07`.

## Decisions
`ACCEPT` - `RECOMMENDED` (tighten/loosen N or R by the module's suggestion, re-run steps 2-4) -
`REGENERATE` (re-run with a different query from `02` or different thresholds) - `CUSTOM`.

## Handoff
Counts above, thresholds used, manual overrides, missing PDFs, fallback used (if any).

## Prompt template
```
Run sci-03 (Search, OpenAlex enrich, select, download). Use the chosen query in search/queries.md
and the thresholds in project.md. Run tools/arxiv_fetch.py, tools/openalex_enrich.py, then
tools/download_pdfs.py. Show me search/results.md (Index | arXiv ID | Full title | Authors | Year |
Citations) and the UNKNOWN/borderline rows. Run tools/lint_project.py, append gate+handoff, and wait
for my decision.
```
