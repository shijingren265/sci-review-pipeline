---
name: outline-framework
description: Skill 09 (provisional id) — builds the full review outline: working title (EN/CN), core positioning, evidence base, and the complete section structure, grounded in the evidence matrix and benchmark conventions. Use after deep reading and before drafting.
---

# Skill 09 — Overall Review Outline / Framework

| Field | Value |
| --- | --- |
| id | `09` *(provisional — capability described in source talk; numeric id not stated)* |
| name | Outline / Overall Framework |
| phase | 3 — Framework & Drafting |
| source | capability described in source talk |

## Purpose

Turn the evidence matrix and benchmark conventions into a concrete, section-by-section blueprint
that the drafting module will execute.

## Prerequisites

- `literature/evidence-matrix.md` complete (`08` PASSED).
- Benchmark conventions (`05` PASSED).
- `literature/taxonomy.md` hierarchy (`06` PASSED).

## Procedure

1. Draft the **working title** (English + Chinese) and **core positioning** (what this review adds
   over existing reviews).
2. State the **evidence base** (papers and the taxonomy leaves they cover).
3. Build the **full section structure** (Introduction, body chapters, Discussion, Limitations,
   Future Outlook, Conclusion), mapping each section to taxonomy leaves and evidence rows.
4. Note where figures/tables will be needed (to feed `10`).
5. Write `draft/outline.md`.

## Deliverable artifacts

- `draft/outline.md`: working title (EN/CN), core positioning, evidence base, full section
  structure with evidence mapping, figure/table placeholders.

## Evidence / citation rules

- Each section's outline must reference the taxonomy leaves and evidence-matrix rows it will draw
  from; no section without an evidence basis.

## Quality gate (pass criteria)

- `gate-title-positioning`: working title (EN/CN) + core positioning present.
- `gate-sections-complete`: all required sections present.
- `gate-evidence-mapped`: each section maps to taxonomy leaves/evidence rows.
- `gate-figure-placeholders`: figure/table needs identified.

## Human checkpoint (A/B/C/D)

- **A** — accept outline and advance.
- **B** — advance with recommended structural adjustment.
- **C** — regenerate with the alternate section order/depth.
- **D** — custom structural change.

## Handoff notes

Record the approved structure and the figure/table needs to carry into `10`.

## Prompt template

```
Run Skill 09 (Outline / Framework).
Using literature/evidence-matrix.md and benchmark conventions, write draft/outline.md with:
working title (EN/CN), core positioning, evidence base, full section structure
(Intro, body, Discussion, Limitations, Future Outlook, Conclusion) mapped to taxonomy leaves and
evidence rows, plus figure/table placeholders. Present A/B/C/D.
```
