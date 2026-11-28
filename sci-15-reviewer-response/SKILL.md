---
name: sci-15-reviewer-response
description: After peer-review comments arrive, decomposes each comment into answerable points, classifies the response (accept change, clarify, reasoned rebuttal), backs it with evidence, edits the manuscript with tracked locations, and drafts a point-by-point response letter. Supports multiple revision rounds. Use after reviewer comments are received.
---

# 15 - Reviewer Comment Response

Shared rules: `../_shared/conventions.md` (section 11 first; section 5 applies).

## Purpose
Turn reviews into an evidence-backed revision and a professional response letter, for each round.

## Prerequisites
Submitted manuscript (`14` ACCEPT; state `WAITING_EXTERNAL`), the reviewer comments as a file or text,
the round number `N`.

## Procedure
There is no way to test this module on real data before a manuscript has been reviewed. **Never fabricate reviewer
comments.** A dry run must use a file clearly labelled MOCK in a scratch folder, never in the project.

1. Set `state.json` to `IN_PROGRESS` for round `N`. Decompose every comment into points
   `R<reviewer>.<n>` in a table (the full original comment text is kept verbatim).
2. Classify each point: `ACCEPT-CHANGE` | `CLARIFY` | `REBUT`. Any new factual content needs evidence:
   a `CORPUS` paper (key + page from `literature/evidence/`) or **new reading** (add the paper through
   `07`/`08` first; never cite an unread paper). For requests for new experiments/data that the
   survey cannot provide, explain scope honestly.
3. Make the manuscript edits in `draft/manuscript.round<N>.md` (never overwrite the submitted version);
   produce a tracked-changes document if the journal wants one (Word compare where available; otherwise list every
   change with before/after text in the response letter).
4. Draft `submission/response-to-reviewers.round<N>.md`: per point - the original comment (quoted),
   the response (polite, specific, thanks without flattery), the change made, and its new location
   (section/page/line). Rebuttals are respectful and cite evidence.
5. Keep a revision log (comment -> action -> location). Lint citations again.
6. Highlight points that need a **researcher judgment** (disagreements, scope decisions) before the
   letter is final.

## Deliverables
`submission/response-to-reviewers.round<N>.md` (letter + revision log), `draft/manuscript.round<N>.md`.

## Quality gate
- `comments-decomposed`: every comment split, none skipped.
- `each-answered`: every point has a response and a location, or an evidence-cited rebuttal.
- `no-unread-citations`: lint `citations-resolve` PASS on the revised manuscript.
- `letter-professional`: polite, specific, no defensive tone.

## Decisions
`RECOMMENDED` apply suggested wording; `REGENERATE` redo a named rebuttal with stronger evidence;
`CUSTOM`. After submission of the revision, the controller returns to `WAITING_EXTERNAL` for round `N+1`
or `DONE` on acceptance.

## Handoff
Number of comments, accepted changes, rebuttals needing extra evidence, round number.

## Prompt template
```
Run sci-15 (Reviewer Response), round <N>. Decompose the reviewer comments (file: <path>) into points
R1.1, R1.2, ...; classify ACCEPT-CHANGE/CLARIFY/REBUT; back each with evidence rows or newly read
papers (via 07/08); edit draft/manuscript.round<N>.md; write
submission/response-to-reviewers.round<N>.md with quoted comments, responses, change locations and a
revision log. Flag points needing my judgment. Run tools/lint_project.py, append gate+handoff, wait.
```
