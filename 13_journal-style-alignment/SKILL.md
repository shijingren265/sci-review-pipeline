---
name: journal-style-alignment
description: Skill 13 (provisional id) — downloads ~5 recent high-quality reviews from the chosen target journal, extracts its conventions (title, abstract, body, figures/tables, submission preferences), produces a prioritized style-gap report, and polishes the draft section-by-section to match. Use after a target journal is chosen.
---

# Skill 13 — Target-Journal Style Learning & Polish

| Field | Value |
| --- | --- |
| id | `13` *(provisional — capability described in source talk; numeric id not stated)* |
| name | Target-Journal Style Learning & Polish |
| phase | 4 — Submission & Revision |
| source | capability described in source talk |

## Purpose

Align the draft to the *specific* target journal by benchmarking recent reviews published there,
rather than applying a generic academic tone.

## Prerequisites

- A chosen target journal (`12` gate PASSED, human choice logged).
- Complete draft (`11` PASSED).

## Procedure

1. Download ~5 recent high-quality **review** papers published in the chosen journal.
2. Extract that journal's conventions: title pattern, abstract structure/length, body organization,
   figure/table conventions, and submission preferences.
3. Compare the draft against these conventions; produce a **style-gap report** with prioritized
   revisions (must-fix → nice-to-have).
4. Polish the draft **section-by-section** to close the gaps, preserving all verified citations.
5. Write `submission/style-gap-report.md` and the polished draft back into `draft/`.

## Deliverable artifacts

- `submission/style-gap-report.md` (prioritized gaps + applied changes).
- Polished `draft/manuscript.*`.

## Evidence / citation rules

- Polishing may change wording/structure but must not alter or drop verified citations; any new
  claim must trace to the evidence matrix.

## Quality gate (pass criteria)

- `gate-benchmarks-from-target`: ≥5 recent reviews from the target journal analyzed.
- `gate-gaps-prioritized`: style-gap report is prioritized.
- `gate-sections-aligned`: each section polished against the journal conventions.
- `gate-citations-preserved`: verified citations intact.

## Human checkpoint (A/B/C/D)

- **A** — accept polished draft and advance.
- **B** — apply only the must-fix gaps.
- **C** — regenerate style analysis with a different benchmark set.
- **D** — custom polish instruction.

## Handoff notes

Record which gaps were closed and which were deferred, and confirm citation integrity.

## Prompt template

```
Run Skill 13 (Target-Journal Style Alignment).
Download ~5 recent high-quality reviews from the chosen journal. Extract title/abstract/body/
figure/table/submission conventions. Write submission/style-gap-report.md (prioritized).
Polish draft section-by-section to match, preserving verified citations. Present A/B/C/D.
```
