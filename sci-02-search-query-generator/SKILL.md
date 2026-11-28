---
name: sci-02-search-query-generator
description: Decomposes the survey topic into a concept table and writes four arXiv query drafts (broad, recommended, narrow, custom) with a reproducible search plan; optionally WoS/PubMed variants. Use after project initialization and before running the search.
---

# 02 - Search Query Generator

Shared rules: `../_shared/conventions.md` (section 11 first).

## Purpose
Turn `project.md` into precise, reproducible queries. This module **writes and selects** queries;
`03` executes them.

## Prerequisites
`project.md` exists, `01` gate PASS.

## Procedure
1. Build a **concept table**: concept -> terms, synonyms, abbreviations -> arXiv field
   (`ti:`, `abs:`, `all:`) -> operator strategy (OR within a concept, AND across concepts).
2. Write four drafts using arXiv syntax. Quote phrases; use `ANDNOT` for exclusions. Categories and
   date range are added by the tool from `project.md`, so do **not** repeat them in the string:
   - **A** broad / recall-oriented (`all:` fields).
   - **B** recommended: balanced (`ti:`/`abs:` for core concepts, `all:` for synonyms).
   - **C** narrow / precision-oriented (`ti:` for core concepts, review/survey terms required).
   - **D** custom, from the researcher.
3. Sanity-probe each draft: `python tools/arxiv_fetch.py --query "<draft>" --cat ... --max 1 --out /tmp/_p.json`
   and record the **total hits** per draft, to help the choice (aim for ~100-3000; too many means
   tighten, too few means loosen).
4. If `wos_pubmed: true`, also write WoS (`TS=`) and PubMed (`[tiab]`, MeSH) variants of the chosen
   concept table. Skip otherwise.
5. Write `search/queries.md` (concept table, drafts + hit counts, recommendation with reason).
   Ask the researcher to choose: this is the **selection** (`query=A|B|C|D`).
6. Record the chosen query verbatim in `search/queries.md` under `## Chosen`.

## Deliverables
`search/queries.md`.

## Quality gate
- `concepts-covered`: every core concept has terms and a strategy.
- `drafts-complete`: A, B, C present with hit counts; D present or marked "not requested".
- `query-selected`: exactly one query chosen and logged verbatim.
- `syntax-valid`: chosen query returned >= 1 hit in the probe.

## Decisions
Verb as usual; selection `query=A|B|C|D`. `RECOMMENDED` = use B.

## Handoff
Chosen query string, probe hit counts, whether WoS/PubMed variants exist.

## Prompt template
```
Run sci-02 (Search Query Generator). From project.md build the concept table and arXiv query drafts
A (broad), B (recommended), C (narrow), D (custom). Probe each for total hits using
tools/arxiv_fetch.py --max 1. Write search/queries.md, ask me to choose, record the chosen query.
Append gate+handoff and wait for my decision. Do not run the full search (that is sci-03).
```
