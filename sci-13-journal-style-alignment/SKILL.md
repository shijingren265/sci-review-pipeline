---
name: sci-13-journal-style-alignment
description: Benchmarks about five recent reviews from the chosen target journal, extracts its conventions (title, abstract, structure, figures/tables, length, reference style), produces a prioritized style-gap report, applies the journal's citation style, and polishes the draft section by section. Use after a target journal is chosen.
---

# 13 - Target-Journal Style Learning & Polish

Shared rules: `../_shared/conventions.md` (section 11 first; sections 5-8 apply).

## Purpose
Align the draft to the specific journal by comparing it with what that journal actually publishes.

## Prerequisites
Chosen journal (`12`, decision logged), complete draft (`11` PASS).

## Venue-open mode
With no venue (`open_venue: true`) pick a **generic style** with the researcher and say which: `harvard` (generic
author-year, defined by this pipeline: there is no single Harvard standard) or `ieee` if IEEE-style was asked for. Render
the same neutral source (author names, funding, AI tool version etc. come from `project.md` through `{{p:key}}`; if
they are still empty the output shows visible placeholders and the stage continues) with `--style harvard|ieee`; check with `tools/check_harvard.py` or `tools/check_ieee.py`; record
`state.json -> style`. Venue benchmarking (`benchmarks-from-target`) and template checks are `N/A` (reason: no venue
chosen), verdict `OPEN_VENUE` if nothing else fails. Source text stays venue-neutral (write tables as `Table n`, avoid
naming a publisher outside the AI-disclosure sentence) so the renderer, not the author, adapts it.

## Procedure
1. Find ~5 recent (last 2-3 years) high-quality **review** articles of the **same article type** in the journal.
   OpenAlex may be quota-blocked: Crossref works without a key (`api.crossref.org/journals/<ISSN>/works?
   query=review&filter=from-pub-date:YYYY-MM-DD&sort=is-referenced-by-count`). State how many of the five are
   really the target type. Obtain them only
   legally (open access, the researcher's own access, or files supplied). If fewer than 5 are
   available, say so and use what exists.
2. Extract conventions: title pattern/length; abstract structure and word limit; section skeleton;
   word/page length; figure/table count and style; reference count, style and CSL; author-guideline
   requirements (keywords, highlights, statements, structured abstract).
3. Compare with the draft; write `submission/style-gap-report.md` with gaps ranked **must-fix** ->
   **should-fix** -> **nice-to-have**.
3b. IEEE journals: `python tools/render_manuscript.py <P> --in draft/manuscript.v3.md --style ieee --pdf` renders the
   two-column PDF; `python tools/check_ieee.py <P>` checks abstract (<= 250 words, single paragraph, no abbreviations),
   3-5 keywords, title, sections, reference format, one source per bracket, no sentence starting with a numeral, AI
   disclosure and figure export. **Look at every page of the PDF** (a stranded table caption was found only this way).
   Manuscript source conventions for `--style ieee`: lines `AUTH:`, `ABS:`, `IDX:`, `FN:` for the title block;
   captions `*TABLE n. ...*` and `*Fig. n. ...*`; `[@id]` one source per bracket.
4. Apply the journal's **reference style** from the `[@paper-id]` placeholders; citations are never retyped:
   `python tools/render_manuscript.py <P> --in draft/manuscript.v2.md --style author-year --refs draft/references.v2.md`
   (or pandoc + the journal CSL where available). Confirm from the journal's own instructions whether it uses
   author-year or numbered references; if that page cannot be read, say so and fail `style-applied`.
5. Polish section by section to close gaps, preserving every citation key and claim support. Write the
   result as `draft/manuscript.v2.md` and set `state.json -> artifacts.manuscript` and `artifacts.references`
   to the v2 files (conventions section 7); `tools/lint_project.py` follows those paths.
6. Run `tools/lint_project.py` and compare the citation-key sets of v1 and v2 with a script.

## Deliverables
`submission/style-gap-report.md`, `draft/manuscript.v2.md` (+ `.html`), `draft/references.v2.md`.

## Evidence rules
Polish may change wording and structure but not drop or alter a citation or its support. Any new
claim must trace to an evidence row.

## Quality gate
- `benchmarks-from-target`: ~5 recent reviews from the target journal analyzed (or the shortfall stated). With no venue chosen this is FAIL, not skipped.
- `gaps-prioritized`: gap report ranked.
- `sections-aligned`: each section addressed.
- `citation-keys-preserved`: key set of v2 equals v1 (script comparison), or differences are explained.
- `sections-aligned` is FAIL while any must-fix gap is open (e.g. article-type mismatch, figure format).
- `style-applied`: reference style rendered with the journal CSL.
- `limits-met`: abstract and length within the journal's limits.

## Decisions
`RECOMMENDED` apply must-fix only; `REGENERATE` different benchmark set; `CUSTOM`.

## Handoff
Closed vs deferred gaps; citation integrity.

## Prompt template
```
Run sci-13 (Journal Style Alignment) for the chosen journal. Find ~5 recent reviews from it (legal
access only), extract title/abstract/structure/length/figure/reference conventions, write
submission/style-gap-report.md ranked must-fix > should-fix > nice-to-have, apply the journal CSL via
pandoc, polish into draft/manuscript.v2.md preserving all citation keys. Run tools/lint_project.py,
append gate+handoff, wait.
```
