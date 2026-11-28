---
name: sci-04-topic-selection-gap
description: Maps the landscape of the selected candidate papers, checks for existing surveys on the same topic, identifies evidence-backed research gaps, and proposes three topic angles (Conservative, Balanced, High-Impact) plus a custom one. Use after sci-03 has produced the results table.
---

# 04 - Topic Selection & Research Gap

Shared rules: `../_shared/conventions.md` (section 11 first).

## Purpose
Turn the candidate set into a defensible gap and a concrete angle for the survey.

## Prerequisites
`search/results.md` + `results.csv` (`03` PASS); `project.md`.

## Procedure
1. Landscape map: group the INCLUDE records (titles + abstracts in `raw.json`) into themes; count
   papers per theme and per year.
2. **Overlap check (novelty):** list existing surveys/reviews on the same topic. Source: INCLUDE
   rows whose title contains survey/review/overview/taxonomy, plus one OpenAlex search
   (`/works?search=<topic> survey&filter=type:review|article`). For each: key, year, citations, scope,
   what it does *not* cover. State plainly if the topic is already well covered.
3. Identify **gaps**: unaddressed links, missing syntheses, outdated coverage, unfilled integration.
   Be honest about the evidence level: abstracts can show what *is* studied, but "nobody studies X"
   is only an inference from this corpus. Mark each gap `supported` (papers show the seam),
   `inferred-from-absence` (nothing in the corpus; list the searches that came up empty), or `weak`.
   If the corpus turns out to consist of reviews themselves (as with a query for "survey"), say so: the natural
   review type is then a tertiary study, and the angles should reflect it.
4. Propose three angles + custom, each with: gap filled, supporting paper keys, overlap with existing
   surveys, expected contribution, risk, and a rough fit with the target tier:
   - **Conservative**: low risk, incremental, clearly defensible.
   - **Balanced** (recommended): novelty vs feasibility.
   - **High-Impact**: high novelty, higher rejection risk.
5. Write `literature/gap-analysis.md` with a recommended angle and rationale.

## Deliverables
`literature/gap-analysis.md`.

## Evidence rules
Each gap cites >= 1 paper key (arXiv ID) from `results.csv`. `inferred-from-absence` gaps cite the
empty searches instead and are labelled so.

## Quality gate
- `gaps-evidenced`: each gap has >= 1 key or a recorded empty search, and an evidence label.
- `overlap-checked`: existing surveys listed, with what each omits.
- `three-angles`: the three angles are defined and differ in gap or scope (state how).
- `recommendation`: one angle recommended with rationale.

## Decisions
Selection `angle=conservative|balanced|high-impact|custom`. `RECOMMENDED` = balanced.
`REGENERATE` = redo the gap search with a different theme grouping. `CUSTOM` = your own angle.

## Handoff
Chosen angle, gap, key evidence, the closest competing surveys.

## Prompt template
```
Run sci-04 (Topic Selection & Gap). From search/results.csv and raw.json map the landscape, check
existing surveys on this topic (OpenAlex search), identify gaps labelled supported/inferred/weak,
propose Conservative/Balanced/High-Impact angles + custom with keys and risk. Write
literature/gap-analysis.md. Append gate+handoff; ask for a decision verb and angle selection.
```
