---
name: sci-12-journal-selection
description: Evaluates about six candidate target journals for the finished draft - scope fit, whether the journal accepts unsolicited reviews, predatory-journal screening, quartile, impact factor, APC, acceptance likelihood, rejection risk - with every metric sourced or marked UNKNOWN. Use after the draft is written and before style alignment.
---

# 12 - Target Journal Selection

Shared rules: `../_shared/conventions.md` (section 11 first; rule 3 of section 5 applies).

## Purpose
Match the draft to the best-fit journals and give the researcher what is needed to pick one.

## Prerequisites
Complete draft, references and checklist (`11` PASS); `project.md` target tier.

## Venue-open mode
If the researcher says they have **not decided on a journal**, do not guess one and do not write a recommendation. Write
`submission/journal-matrix.md` as a checklist of what to verify once a venue exists, set `state.json -> open_venue: true`,
and record gate 12 with `result: N/A` (reason: no venue chosen) on `venue-chosen` and
`unsolicited-review-and-legitimacy`, verdict `OPEN_VENUE`. `N/A` is never a pass, and the project cannot reach module 15 or
`DONE` while `open_venue` is true.

## Procedure
1. Shortlist ~6 journals by scope fit and tier. Evidence of fit: where the closest surveys and the
   most-cited corpus papers were published (OpenAlex `primary_location.source`), plus the journal's
   aims-and-scope page.
2. For each candidate record, **with a source for every value**:
   scope fit; **accepts unsolicited reviews?** (many are invite-only - check the author guidelines);
   **legitimacy screen** (indexed in DOAJ / Scopus / Web of Science? on a predatory-journal watchlist?
   publisher reputation; flag any doubt); quartile and impact factor (JCR / Scimago - name which and
   the year); APC and open-access model (publisher page); typical review length and format
   requirements; median time to first decision if published.
2b. Read the journal's own pages (`webfetch`): many publisher sites return 403/404 or a bot challenge. Fill a
   cell only from a page that loaded; a candidate whose pages cannot be read is listed with every field
   `UNKNOWN`, not dropped silently. Name the URL and the date for every value. Impact factors shown without a
   year or named source are `unverified`. Check the journal's **article types**: a narrative or tertiary study
   may not fit "Review", and a "Systematic Review" type demands PRISMA.
3. "Acceptance likelihood" and "rejection risk" are **judgments**: label them `Estimate`, give the
   reasons (scope fit, novelty vs existing surveys in that journal, length), never a made-up
   percentage.
4. Anything you cannot verify is `UNKNOWN - needs verification` and goes in the checklist.
5. Recommend a primary and a backup with rationale. Write `submission/journal-matrix.md`.

## Deliverables
`submission/journal-matrix.md`.

## Evidence rules
Each metric cell: value + source + year, or `UNKNOWN`. No guessed IF/APC/acceptance rates.

## Quality gate
- `venue-chosen` (venue-open mode: `N/A`) and `six-candidates`: ~6 listed (not required in venue-open mode).
- `fields-complete`: each candidate has every field or `UNKNOWN`.
- `sources-named`: every numeric value has a named source and year.
- `legitimacy-checked`: invite-only status and legitimacy screen recorded for each. A screen means a lookup in
  a list (DOAJ, Scopus/WoS coverage, a predatory-journal list) in addition to the journal's own claims; if no
  list lookup was possible the check is FAIL.
- `recommendation`: primary + backup with rationale.

## Decisions
Selection `journal=<name>`. `RECOMMENDED` primary; `REGENERATE` new shortlist; `CUSTOM` your journal
(it is screened the same way).

## Handoff
Chosen journal - fixed input for `13`.

## Prompt template
```
Run sci-12 (Journal Selection). Shortlist ~6 journals using where the closest surveys were published
and their scope pages. For each: scope fit, unsolicited-review policy, legitimacy screen, quartile/IF
(named source+year), APC, format limits; label acceptance/rejection as Estimate with reasons; mark
unverifiable values UNKNOWN. Recommend primary+backup. Write submission/journal-matrix.md.
Append gate+handoff; ask for a decision verb and journal selection.
```
