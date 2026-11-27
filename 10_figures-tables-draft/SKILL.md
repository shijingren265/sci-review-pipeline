---
name: figures-tables-draft
description: Skill 10 — builds the figure and table system, extracting and arranging source figures with explicit source-paper/figure provenance and generating Word-formatted three-line tables (三线表) with attributions. Use after the outline, before section drafting.
---

# Skill 10 — Figures, Three-Line Tables & Initial Draft Support

| Field | Value |
| --- | --- |
| id | `10` |
| name | Figures, Three-Line Tables & Initial Draft (图表系统与初稿) |
| phase | 3 — Framework & Drafting |
| source | stated in source talk (Skill 10) |

## Purpose

Assemble a defensible visual system — figures with provenance and journal-style three-line tables —
before writing prose, so the text can reference real, sourced visuals.

## Prerequisites

- `draft/outline.md` with figure/table placeholders (`09` gate PASSED).
- `literature/evidence-matrix.md` for sourcing data.

## Procedure

1. For each needed figure, locate the best source figure in the read PDFs; extract it and record
   provenance in a sidecar (`source paper Zotero key + figure number`).
2. Arrange figures to serve the narrative; annotate each with its source label for layout polish.
3. Build **three-line tables (三线表)** in Word format: top rule, header rule, bottom rule only;
   every cell's data sourced to an evidence-matrix row (Zotero key).
4. Do not use any figure without provenance; do not use any table value without a source.
5. Write a short figure/table index linking each to its section in the outline.

## Deliverable artifacts

- `draft/figures/<NN>_<slug>.<ext>` + `.provenance.md` sidecar per figure.
- `draft/tables/` Word three-line tables.
- Figure/table index mapping each item to a section.

## Evidence / citation rules

- Every figure: source paper Zotero key + figure number (mandatory).
- Every table value: evidence-matrix row / Zotero key.

## Quality gate (pass criteria)

- `gate-figures-provenanced`: every figure has a provenance sidecar.
- `gate-tables-sourced`: every table cell is attributable.
- `gate-three-line-format`: tables use three-line format.
- `gate-index-complete`: every figure/table mapped to a section.

## Human checkpoint (A/B/C/D)

- **A** — accept figure/table system.
- **B** — advance with recommended figure replacement.
- **C** — regenerate the table set with an alternate design.
- **D** — custom figure/table instruction.

## Handoff notes

Record the figure/table inventory and confirm provenance coverage before drafting.

## Prompt template

```
Run Skill 10 (Figures, Tables & Initial Draft).
From draft/outline.md placeholders and the evidence matrix: extract source figures from read
PDFs with a provenance sidecar (Zotero key + figure number); build Word three-line tables
(三线表) with every value sourced; create a figure/table index mapped to sections.
No figure without provenance; no table value without a source. Present A/B/C/D.
```
