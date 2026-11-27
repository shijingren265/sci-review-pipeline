---
name: benchmark-review-library
description: Skill 05 — ingests PDFs of strong existing review papers as a benchmark library and produces a deep-learning report on how high-quality reviews are structured, to guide framework design. Use after the topic angle is chosen.
---

# Skill 05 — Benchmark Review Library & Structural Deep Learning

| Field | Value |
| --- | --- |
| id | `05` |
| name | Benchmark Review Library & Deep Learning (建立综述对标库并深度学习) |
| phase | 2 — Literature & Evidence |
| source | stated in source talk (Skill 05) |

## Purpose

Learn from exemplary reviews *before* designing the framework, so the structure follows proven
conventions rather than improvisation.

## Prerequisites

- A chosen topic angle (`04` gate PASSED).
- A set of strong, recent review PDFs on the topic available.

## Procedure

1. Collect PDFs of high-quality existing reviews into `literature/benchmark/`.
2. For each benchmark, analyze: title pattern, abstract structure, section skeleton, figure/table
   strategy, how evidence is synthesized, and how gaps are framed.
3. Extract the **shared structural conventions** across the benchmarks.
4. Produce a **deep-learning report** describing the conventions and a recommended structure to
   emulate (not copy).
5. Write the report into `literature/benchmark/` (e.g. `deep-learning-report.md`).

## Deliverable artifacts

- `literature/benchmark/` (benchmark PDFs).
- `literature/benchmark/deep-learning-report.md`: per-paper analysis + consolidated conventions +
  recommended structure.

## Evidence / citation rules

- Report observations must name the benchmark paper (Zotero key) they came from.

## Quality gate (pass criteria)

- `gate-benchmarks-present`: ≥3 benchmark reviews ingested.
- `gate-conventions-extracted`: title/abstract/structure/figure conventions documented.
- `gate-structure-recommended`: a concrete recommended structure is proposed.

## Human checkpoint (A/B/C/D)

- **A** — accept conventions and structure.
- **B** — accept with the recommended structure.
- **C** — regenerate against a different benchmark set.
- **D** — custom structural guidance.

## Handoff notes

Carry the consolidated conventions + recommended structure into `06` (taxonomy) and `09` (outline).

## Prompt template

```
Run Skill 05 (Benchmark Review Library).
Ingest the benchmark review PDFs in literature/benchmark/.
Analyze title, abstract, section skeleton, figure/table strategy, synthesis and gap-framing.
Write literature/benchmark/deep-learning-report.md with consolidated conventions and a
recommended structure. Present A/B/C/D.
```
