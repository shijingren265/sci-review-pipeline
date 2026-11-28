---
name: sci-10-figures-tables-draft
description: Builds the figure and table system - source figures extracted from read PDFs with provenance and license/permission status, original synthesis figures, and Word-formatted three-line tables with every value sourced. Use after the outline and before section drafting.
---

# 10 - Figures, Three-Line Tables & Visual System

Shared rules: `../_shared/conventions.md` (section 11 first; section 5 applies).

## Purpose
Assemble a defensible, legally reusable visual system before writing prose.

## Prerequisites
`draft/outline.md` with figure/table needs (`09` PASS), `literature/evidence/` and `notes/`.

## Procedure
1. For each need, choose one of: (a) **original figure** you generate from evidence data (preferred:
   taxonomy tree, timeline, comparison chart - no permission needed); (b) **adapted figure** redrawn
   from a source (still cite, may need permission); (c) **reproduced figure** extracted from a PDF.
2. For (b)/(c), check the **license at selection time**, before building on it: arXiv license
   (shown on the abs page), publisher open-access license (CC BY allows reuse with attribution),
   otherwise "all rights reserved -> permission needed". Prefer CC-licensed figures.
3. Save `draft/figures/<NN>_<slug>.<ext>` and sidecar `<NN>_<slug>.provenance.md` containing: source
   paper key, figure number, page, type (a/b/c), license, permission status
   (`not-needed|obtained|required|pending`), and caption draft with attribution.
4. Build **three-line tables (三线表)** (top rule, header rule, bottom rule; no vertical rules) under
   `draft/tables/`. Without Word tooling write them as Markdown pipe tables; `tools/render_manuscript.py`
   renders pipe tables with exactly those three rules in HTML (paste into Word if the journal needs `.docx`). Every value traces to an evidence row (paper_id + page). Add a source
   column or footnote; mark values read from charts "approx.".
5. Write `draft/figure-table-index.md` mapping each item to an outline section.
6. Never use a figure without a sidecar; never use a table value without a source row.

## Deliverables
`draft/figures/*` + sidecars, `draft/tables/*` (`.md`, or `.docx` where Word tooling exists), `draft/figure-table-index.md`.
For original figures use `python tools/make_figures.py <P>` (pure-stdlib SVG from the data files; every plotted
number is computed, none typed). **Draw at the venue's column widths** (IEEE: one column 88.9 mm, two columns 182 mm; `make_figures.py` draws in points so text is its true size, >= 8 pt, colour-blind-safe palette, counts printed on the marks). Export with `python tools/export_figures.py <P>`: exact-width PNG and TIFF at 300 dpi RGB (alpha removed, dpi tag written) plus vector PDF, measured and reported in `draft/figures/export/export-report.md` (needs a Chromium-based browser and macOS `sips`). **Inspect every exported figure visually before the gate** (render to PNG, e.g.
`qlmanage -t -s 900 -o <dir> fig.svg` on macOS): the first renders of two figures had overlapping legends and
clipped labels that no script check detected.

## Evidence rules
Figure: paper key + figure number + page + license. Table cell: evidence row (paper_id, page).

## Quality gate
- `figures-provenanced`: every asset has a sidecar (lint `figure-provenance`).
- `licenses-recorded`: every adapted/reproduced figure has license + permission status.
- `tables-sourced`: every table cell attributable to an evidence row.
- `three-line-format`: tables use only the three horizontal rules.
- `index-complete`: every figure/table mapped to a section.

## Decisions
`RECOMMENDED` replace a restricted-license figure with an original one; `REGENERATE` alternate table
design; `CUSTOM`.

## Handoff
Inventory, provenance coverage, and figures with permission still required (feeds `14`).

## Prompt template
```
Run sci-10 (Figures & Tables). From the outline needs and the evidence rows: prefer original figures;
for reused ones record source key, figure number, page, license and permission status in a
.provenance.md sidecar. Build Word three-line tables with every value traced to paper_id + page.
Write draft/figure-table-index.md. Run tools/lint_project.py, append gate+handoff, wait.
```
