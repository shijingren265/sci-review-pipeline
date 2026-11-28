---
name: sci-09-outline-framework
description: Builds the full survey outline - working title, core positioning, evidence base, and a complete section structure (including Abstract, Methods/search strategy, body chapters, Discussion, Limitations, Future Outlook, Conclusion) mapped to taxonomy leaves and evidence shards. Use after deep reading and before figures and drafting.
---

# 09 - Outline / Framework

Shared rules: `../_shared/conventions.md` (section 11 first).

## Purpose
Turn the evidence and benchmark conventions into a section-by-section blueprint that `11` executes.

## Prerequisites
`literature/evidence/` complete (`08` PASS), `deep-learning-report.md` (`05`), `taxonomy.md` (`06`),
chosen angle (`04`), `search-log.md` (for the Methods section).

## Procedure
1. Draft the **working title** (EN, plus CN if `project.md` asks) and **core positioning**: what this
   survey adds over the closest existing surveys from `04`.
2. State the **evidence base**: number of papers, taxonomy leaves covered, year span.
3. Build the **section structure**, adapted from the recommended structure in `05`. Required parts:
   Abstract, Keywords, Introduction, **Survey methodology** (databases, queries from
   `search-log.md`, citation rule, screening flow from `06`), body chapters (one per top-level
   taxonomy node; the count is whatever the taxonomy dictates, not fixed), Discussion, Limitations,
   Future Outlook, Conclusion. For each section: purpose, target word count, taxonomy leaves, evidence
   shard files and paper keys, and the key claims it will make.
4. List **figure/table needs** (type, purpose, candidate source papers) for `10`.
5. Use `[@paper-id]` placeholders for planned citations (the lint reads every `[@...]`: never write a
   placeholder like `[@<id>]` in prose). Write `draft/outline.md`.
6. If the corpus is itself a set of reviews, the outline is for a **tertiary study**: research questions
   instead of topic chapters, and every statistic planned in it must be computable from a data file
   (`synthesis/survey-matrix.csv`, see `tools/make_figures.py`).

## Deliverables
`draft/outline.md`.

## Evidence rules
Every section maps to leaves and evidence shards; a section with no evidence basis is removed or
becomes an explicit `BACKGROUND`-only section (e.g. definitions).

## Quality gate
- `title-positioning`: title + positioning (vs named existing surveys) present.
- `sections-complete`: all required parts present; body chapters correspond to taxonomy top level.
- `evidence-mapped`: every section lists leaves + shard/paper keys (lint `citations-resolve` on the outline).
- `placeholders-listed`: figure/table needs identified.
- `length-budget`: word counts sum to the target within +/-15% (state the target).

## Decisions
`RECOMMENDED` structural adjustment; `REGENERATE` alternate section order/depth; `CUSTOM`.

## Handoff
Approved structure and the figure/table needs for `10`.

## Prompt template
```
Run sci-09 (Outline). Using literature/evidence/*, taxonomy.md, the benchmark report, gap-analysis.md
and search-log.md, write draft/outline.md: title, positioning vs closest surveys, evidence base,
sections (incl. Abstract, Methods, body chapters from the taxonomy, Discussion, Limitations, Future
Outlook, Conclusion) with word targets, leaves, evidence shards and [@id] placeholders, plus
figure/table needs. Run tools/lint_project.py, append gate+handoff, wait.
```
