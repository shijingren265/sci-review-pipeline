---
name: sci-11-section-by-section-drafting
description: Drafts the manuscript section by section following the outline (Abstract, Keywords, Introduction, Survey methodology, body chapters, Discussion, Limitations, Future Outlook, Conclusion) using only evidence-matrix rows, with [@paper-id] citation placeholders, a rendered reference list, and a human-verification checklist. Use after figures and tables are built.
---

# 11 - Section-by-Section Manuscript Drafting

Shared rules: `../_shared/conventions.md` (section 11 first; section 5 is critical).

## Purpose
Write the manuscript in controlled stages, grounded in evidence, with verifiable citations.

## Prerequisites
`draft/outline.md` (`09`), figures/tables with provenance (`10`), `literature/evidence/*`,
`literature/background.md`.

## Procedure
1. Draft in this order, **one section at a time, checkpointing after each body chapter**:
   Introduction -> Survey methodology -> body chapters (as many as the outline defines) ->
   Discussion -> Limitations -> Future Outlook -> Conclusion -> **Abstract** and **Keywords** last
   (they summarize the finished text).
2. Claims: every factual or comparative sentence about the literature comes from an evidence row
   and carries `[@paper-id]`. Introduction context may use `BACKGROUND` sources (never for
   quantitative or comparative claims about the surveyed work). Anything unsupported is written with
   an `UNVERIFIED` marker and added to the checklist; none may remain at the gate.
3. Survey methodology must reproduce what was actually done: databases, exact query (from
   `search-log.md`), dates, citation rule (N / R months), screening flow counts from `06`. No
   invented numbers.
4. Insert figures/tables by index; carry their attribution and license notes into captions.
5. Write `draft/manuscript.md` with `[@paper-id]` placeholders. Do **not** fix a reference style yet.
   **Front matter is never typed and never asked for here.** Write the title block, footnote, acknowledgment and
   data-availability sentences with `{{p:key}}` fields (`authors`, `affiliations`, `corresponding_author`,
   `corresponding_email`, `funding`, `conflicts_of_interest`, `prior_presentation`, `ai_tool_version`, `data_url`,
   `acknowledgments_extra`, `publication_dates`; see `python tools/front_matter.py --fields`). The values come from
   `project.md`; an empty field renders as a visible placeholder and **does not stop the draft**. Keep the source
   **venue-neutral**: tables are `Table n` (the IEEE renderer converts to Roman), no publisher named outside the
   AI-disclosure sentence, `AUTH:`/`ABS:`/`IDX:`/`FN:` lines for the title block.
   Compile `draft/references.md` listing each cited key once (`@paper-id`, authors, title, year,
   venue/arXiv, DOI). Verify each DOI resolves (Crossref/OpenAlex); flag failures.
6. After each chapter append to `draft/verification-checklist.md`: claims for human review,
   `UNVERIFIED` items, figures/tables to re-check, numbers to re-confirm.
7. Render with `python tools/render_manuscript.py <P> --in draft/manuscript.md --out draft/manuscript.html`
   (numbered citations by default; `--style author-year` for Harvard; `{{include: path}}` lines pull in
   generated tables). It writes `draft/references.md` from project metadata only and exits 1 if a cited id has
   no metadata. `--check-online` confirms every arXiv id (and published DOI, via Crossref) resolves. Use
   pandoc + the journal CSL instead where pandoc exists; a `.docx` is not required by the pipeline.
8. **Never type a number.** Compute them: `python tools/make_numbers.py <P>` writes `synthesis/numbers.json`, and the
   manuscript writes `{{n:key}}`; `render_manuscript.py` substitutes the value and **fails on an unknown key**. (The
   first demo draft typed its numbers and had 4 wrong ones plus one wrong abstract sentence.) Counts that are
   not in the data file must be added to `make_numbers.py`, not typed. Match every quoted phrase against the PDF text (`tools/verify_evidence.py`' normalization).
9. Run `python tools/lint_project.py <project>`; it follows `state.json -> artifacts.manuscript`, so after a
   revision update that path rather than overwriting the file.

## Deliverables
`draft/manuscript.md` (+ `.html`), `draft/references.md`, `draft/verification-checklist.md`.

## Evidence rules
Every `[@key]` is `CORPUS` (has a note) or `BACKGROUND`. `UNVERIFIED` items are resolved or removed
before the gate passes. Do not cite a paper whose PDF was not read for a claim about its results.

## Quality gate
- `all-sections-written`: every outline section drafted, incl. Abstract, Keywords, Methods.
- `citations-verified`: lint `citations-resolve` PASS and `unverified-markers` PASS.
- `references-compiled`: lint `references-match` PASS; DOIs checked.
- `front-matter-by-field`: no literal `[PLACEHOLDER` typed in the manuscript (`python tools/list_placeholders.py <P> --raw` shows none); every author-supplied fact is a `{{p:key}}`.
- `checklist-emitted`: verification checklist present and non-empty.
- `methods-faithful`: methods numbers match `search-log.md` and `taxonomy.md` flow table.

## Decisions
`RECOMMENDED` targeted revisions; `REGENERATE` rewrite a named chapter with a different emphasis;
`CUSTOM`. Checkpoint decisions per chapter are logged too.

## Handoff
Chapter status, unresolved checklist items, reference integrity.

## Prompt template
```
Run sci-11 (Drafting). Follow draft/outline.md. Write section by section (Intro, Methods, body
chapters, Discussion, Limitations, Outlook, Conclusion, then Abstract+Keywords) using ONLY rows in
literature/evidence/. Cite as [@paper-id]; BACKGROUND only for context. Mark unsupported claims
UNVERIFIED. Compile references.md (verify DOIs) and append to verification-checklist.md after each
chapter. Run tools/lint_project.py. Pause for my decision after each body chapter and at the end.
```
