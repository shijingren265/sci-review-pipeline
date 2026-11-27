---
name: section-by-section-drafting
description: Skill 11 (provisional id) — drafts the manuscript sequentially (Chapter 1 Introduction, Chapter 2, Chapter 3 body/discussion/limitations/future outlook/conclusion), inserting verified citations and reference lists and emitting a human-verification checklist. Use after figures/tables are built.
---

# Skill 11 — Section-by-Section Manuscript Drafting

| Field | Value |
| --- | --- |
| id | `11` *(provisional — capability described in source talk; numeric id not stated)* |
| name | Section-by-Section Manuscript Drafting |
| phase | 3 — Framework & Drafting |
| source | capability described in source talk |

## Purpose

Write the manuscript in controlled stages, each grounded in the evidence matrix and the
figure/table system, with verified citations and an explicit human-verification list.

## Prerequisites

- `draft/outline.md` approved (`09` PASSED).
- `draft/figures/` + `draft/tables/` built with provenance (`10` PASSED).
- `literature/evidence-matrix.md` as the only claim source (`08` PASSED).

## Procedure

1. **Chapter 1 — Introduction:** background, significance, research gap (from `04`), and review
   scope/objectives. Cite only evidence-matrix rows.
2. **Chapter 2:** bridge from Chapter 1 into the core taxonomy (from `06`).
3. **Chapter 3:** core body discussion, limitations, future outlook, conclusion.
4. Insert inline citations keyed to Zotero; compile `draft/references.md`.
5. After each chapter, append to `draft/verification-checklist.md`: claims needing human check,
   unverified citations, and any figure/table to re-check.
6. Write chapters to `draft/manuscript.md` (and export `.docx` if required).
7. Do not write any claim absent from the evidence matrix; mark unverifiable claims `UNVERIFIED`.

## Deliverable artifacts

- `draft/manuscript.md` (and `.docx`).
- `draft/references.md` (verified reference list).
- `draft/verification-checklist.md`.

## Evidence / citation rules

- Every citation maps to a Zotero key that was read in `08`.
- `UNVERIFIED` citations must be resolved or removed before the gate can pass.

## Quality gate (pass criteria)

- `gate-all-sections-written`: Ch1–3 incl. limitations/outlook/conclusion present.
- `gate-citations-verified`: no unresolved `UNVERIFIED` citations.
- `gate-references-compiled`: reference list matches inline citations.
- `gate-checklist-emitted`: verification checklist present.

## Human checkpoint (A/B/C/D)

- **A** — accept the draft and advance to `12`.
- **B** — advance with recommended targeted revisions.
- **C** — rewrite a specified chapter with a different emphasis.
- **D** — custom revision instruction.

## Handoff notes

Record chapter completion status, unresolved verification items, and reference-list integrity.

## Prompt template

```
Run Skill 11 (Section-by-Section Drafting).
Write Ch1 (Introduction), Ch2 (bridge), Ch3 (body, limitations, future outlook, conclusion)
into draft/manuscript.md, using only evidence-matrix rows. Insert Zotero-keyed citations and
compile draft/references.md. After each chapter append to draft/verification-checklist.md.
Mark unverifiable claims UNVERIFIED. Present A/B/C/D.
```
