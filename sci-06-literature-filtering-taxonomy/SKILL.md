---
name: sci-06-literature-filtering-taxonomy
description: Screens the candidate papers for relevance to the chosen angle with a PRISMA-style flow count and organizes the included papers into a hierarchical taxonomy (primary leaf plus secondary tags) that mirrors the review structure. Use after benchmark conventions are known and before deep reading.
---

# 06 - Literature Filtering & Hierarchical Taxonomy

Shared rules: `../_shared/conventions.md` (section 11 first).

## Purpose
Reduce the candidates to the papers the review will actually use, in a structure the outline can follow.

## Prerequisites
`results.csv` (`03`), chosen angle (`04`), recommended structure (`05`), `paper-status.csv`.

## Procedure
1. **Screen** every INCLUDE record against the angle using title + abstract (and full text when
   unclear). Mark `KEEP` / `DROP` with a one-line reason from a fixed list (off-topic, wrong
   population/domain, superseded by newer version, not a primary contribution, duplicate of another
   record, other: say what). Do not silently drop anything. Label borderline calls `BORDERLINE` in the reason so
   the researcher can confirm them; a cheap signal is the density of topic terms in the body text.
2. **Flow counts** (PRISMA-style): identified -> after de-duplication -> selected by citation rule ->
   screened -> kept; with reasons for each drop. Write them as a small table.
3. **Hierarchy**: design 2-3 levels aligned to the review structure from `05`. Numbering: top level
   `01`, `02`, ...; sub-levels `01.1`, `01.2`, ... (decimal depth = tree depth). Avoid leaves with
   < 3 papers unless flagged.
4. Assign every KEPT paper a **primary leaf** (exactly one; used for section placement and the
   evidence shard) and optional **secondary tags** (other leaves it informs).
5. Flag **coverage**: thin leaves (< 3 papers), dominant leaves (> 30%), leaves with only
   old (> 3 years) papers. Suggest merge/split.
6. Write `literature/taxonomy.md` (flow table, tree, paper -> primary leaf + tags with key,
   year, citations, coverage notes). Also write `literature/screening.csv`
   (`paper_id,decision,reason,primary_leaf,secondary_tags`).

## Deliverables
`literature/taxonomy.md`, `literature/screening.csv`.

## Evidence rules
Every kept paper carries its arXiv ID. Citation counts shown are the OpenAlex values from `results.csv`.

## Quality gate
- `screening-complete`: every INCLUDE record has a KEEP/DROP and a reason.
- `flow-reconciles`: flow counts add up (identified - dropped = kept).
- `taxonomy-exhaustive`: every KEPT paper has exactly one primary leaf.
- `coverage-noted`: thin/dominant/old leaves flagged.

## Decisions
`RECOMMENDED` apply suggested merges/splits; `REGENERATE` alternate hierarchy scheme; `CUSTOM` your categories.

## Handoff
Final hierarchy and the KEPT list (input to `07` and `08`).

## Prompt template
```
Run sci-06 (Filtering & Taxonomy). Screen every INCLUDE paper in search/results.csv against the
chosen angle (KEEP/DROP + reason), produce PRISMA-style flow counts, design a 2-3 level hierarchy
(01, 01.1, ...), assign one primary leaf + secondary tags per kept paper, flag thin/dominant/old
leaves. Write literature/taxonomy.md and screening.csv. Append gate+handoff and wait.
```
