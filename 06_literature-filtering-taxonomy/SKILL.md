---
name: literature-filtering-taxonomy
description: Skill 06 (provisional id) — filters exported references for topical relevance and organizes them into a 3-tier hierarchical taxonomy (e.g. 01, 01.5, 02.0, 03.4) that mirrors the review structure. Use after benchmark conventions are known and before PDF acquisition.
---

# Skill 06 — Literature Filtering & Hierarchical Classification

| Field | Value |
| --- | --- |
| id | `06` *(provisional — capability described in source talk; numeric id not stated)* |
| name | Literature Filtering & Hierarchical Classification |
| phase | 2 — Literature & Evidence |
| source | capability described in source talk |

## Purpose

Reduce the record set to the papers the review will actually use, and arrange them into a
structure that the outline and draft can follow directly.

## Prerequisites

- `search/records/` in Zotero (`02` PASSED).
- Benchmark structural conventions (`05` PASSED).
- Chosen topic angle (`04` PASSED).

## Procedure

1. Screen records for topical relevance against the chosen angle; mark include/exclude with a
   one-line reason.
2. Design a **3-tier hierarchy** aligned to the intended review structure: top-level sections
   (`01`, `02`, `03`) and fractional sub-levels (`01.5`, `02.0`, `03.4`).
3. Assign every included record to exactly one leaf category.
4. Note coverage gaps per category (categories with too few papers).
5. Write `literature/taxonomy.md` (tree + per-category record lists + coverage notes).

## Deliverable artifacts

- `literature/taxonomy.md`: inclusion decisions, hierarchy tree, per-leaf record mapping,
  coverage notes.

## Evidence / citation rules

- Every included record must carry its Zotero key in the taxonomy mapping.

## Quality gate (pass criteria)

- `gate-screening-complete`: every record has an include/exclude decision with a reason.
- `gate-taxonomy-exhaustive`: every included record maps to exactly one leaf.
- `gate-coverage-noted`: thin categories flagged.

## Human checkpoint (A/B/C/D)

- **A** — accept taxonomy and advance.
- **B** — advance with recommended merge/split of categories.
- **C** — regenerate hierarchy against an alternate scheme.
- **D** — custom category structure.

## Handoff notes

Record the final hierarchy and the list of included papers to acquire in `07`.

## Prompt template

```
Run Skill 06 (Literature Filtering & Taxonomy).
Screen records against the chosen angle (include/exclude + reason).
Build a 3-tier hierarchy (01, 01.5, 02.0, 03.4 …) aligned to the review structure.
Map every included record (by Zotero key) to one leaf; flag thin categories.
Write literature/taxonomy.md. Present A/B/C/D.
```
