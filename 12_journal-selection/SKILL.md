---
name: journal-selection
description: Skill 12 (provisional id) — evaluates ~6 candidate target journals with impact factor, APC, review acceptance likelihood, and rejection risk, so the researcher can choose a target. Use after the draft is written and before style alignment.
---

# Skill 12 — Target Journal Selection

| Field | Value |
| --- | --- |
| id | `12` *(provisional — capability described in source talk; numeric id not stated)* |
| name | Journal Selection |
| phase | 4 — Submission & Revision |
| source | capability described in source talk |

## Purpose

Match the completed draft to the best-fit journals and give the researcher the information needed
to pick one target.

## Prerequisites

- Complete draft + references + verification checklist (`11` PASSED).
- `project.md` target tier/quartile (`01`).

## Procedure

1. Shortlist ~6 candidate journals whose scope fits the review's topic and tier.
2. For each candidate record: scope fit, quartile, impact factor, APC, review-type acceptance
   likelihood, and rejection risk.
3. Mark any value you cannot verify as `UNKNOWN — needs verification` (never guess).
4. Recommend one primary target and one backup with rationale.
5. Write `submission/journal-matrix.md`.

## Deliverable artifacts

- `submission/journal-matrix.md`: comparison table + recommendation.

## Evidence / citation rules

- IF/APC/acceptance/risk values must be sourced; unverifiable values flagged `UNKNOWN`.

## Quality gate (pass criteria)

- `gate-six-candidates`: ~6 candidates listed.
- `gate-fields-complete`: every candidate has all comparison fields (or `UNKNOWN`).
- `gate-recommendation`: primary + backup recommended.

## Human checkpoint (A/B/C/D)

- **A** — choose the recommended primary target.
- **B** — choose the recommended backup.
- **C** — choose another listed candidate.
- **D** — custom target journal.

## Handoff notes

Record the chosen target journal — it is the fixed input for `13`.

## Prompt template

```
Run Skill 12 (Journal Selection).
Shortlist ~6 fitting journals; for each record scope fit, quartile, IF, APC, review acceptance
likelihood, rejection risk. Flag unverifiable values UNKNOWN. Recommend primary + backup.
Write submission/journal-matrix.md. Present A/B/C/D and record my chosen target.
```
