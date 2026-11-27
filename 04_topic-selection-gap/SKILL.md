---
name: topic-selection-gap
description: Skill 04 — analyzes the retrieved literature to identify research gaps and proposes three topic angles (Conservative, Balanced, High-Impact) plus a custom option. Use after search records are exported.
---

# Skill 04 — Topic Selection & Research Gap Identification

| Field | Value |
| --- | --- |
| id | `04` |
| name | Topic Selection & Research Gap Identification (选题与研究空白识别) |
| phase | 2 — Literature & Evidence |
| source | stated in source talk (Skill 04) |

## Purpose

Convert the raw record set into a defensible research gap and a set of concrete topic angles the
review can occupy.

## Prerequisites

- `search/records/` populated and mirrored in Zotero (gate of `02` PASSED).
- `project.md` for direction and target tier.

## Procedure

1. Scan records/abstracts to map the current landscape (what is covered, what is crowded).
2. Identify **research gaps** — unaddressed links, missing syntheses, or unfilled integration
   (e.g. connecting sub-field advances to a unified system-level framework).
3. Propose **three topic angles**:
   - **Conservative (稳妥型)** — low risk, incremental, clearly defensible.
   - **Balanced (平衡型)** — recommended trade-off of novelty and feasibility.
   - **High-Impact (高冲击型)** — high novelty, higher risk of rejection.
   - Plus a **custom** option.
4. For each angle, state the gap it fills, the evidence that supports the gap, and the risk.
5. Write `literature/gap-analysis.md`.

## Deliverable artifacts

- `literature/gap-analysis.md`: landscape map, gaps (each with supporting records), 3 angles +
  custom, recommended angle.

## Evidence / citation rules

- Each claimed gap must cite at least one Zotero key showing the omission or the promising seam.

## Quality gate (pass criteria)

- `gate-gaps-evidenced`: every gap has ≥1 supporting record.
- `gate-three-angles`: Conservative, Balanced, High-Impact each defined and distinct.
- `gate-recommendation`: one angle recommended with rationale.

## Human checkpoint (A/B/C/D)

- **A** — accept Conservative.
- **B** — accept the recommended Balanced angle.
- **C** — accept High-Impact.
- **D** — custom angle.

## Handoff notes

Record the chosen angle, the gap it fills, and the evidence base to carry into benchmarking and
classification.

## Prompt template

```
Run Skill 04 (Topic Selection & Gap).
From search records, map the landscape, identify evidence-backed research gaps, and propose
three topic angles (Conservative, Balanced, High-Impact) + custom.
For each, state the gap, supporting Zotero keys, and risk. Write literature/gap-analysis.md.
Present A/B/C/D.
```
