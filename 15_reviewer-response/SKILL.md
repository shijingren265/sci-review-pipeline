---
name: reviewer-response
description: Skill 15 (provisional id) — decomposes peer-review comments item by item after submission and drafts polite, specific, evidence-backed response-to-reviewers letters and revision explanations. Use after reviewer comments are received.
---

# Skill 15 — Reviewer Comment Response

| Field | Value |
| --- | --- |
| id | `15` *(provisional — capability described in source talk; numeric id not stated)* |
| name | Reviewer Comment Response (审稿人意见回复) |
| phase | 4 — Submission & Revision |
| source | capability described in source talk |

## Purpose

Turn reviewer comments into a structured, evidence-backed revision and a professional
response-to-reviewers letter.

## Prerequisites

- Submitted manuscript (`14` complete).
- Reviewer comments received.

## Procedure

1. Decompose each reviewer comment into discrete, individually answerable points (R1.1, R1.2, …).
2. For each point, decide the response type: accepted-change, clarification, or reasoned rebuttal.
3. Back each response with evidence: cite the revised text location, a new/edited figure/table, or
   an evidence-matrix row / Zotero key.
4. Draft the **response-to-reviewers** letter: polite, specific, point-by-point, quoting the
   original comment then the response and the change made.
5. Track a revision log: comment → action → location of change.
6. Write `submission/response-to-reviewers.md`.

## Deliverable artifacts

- `submission/response-to-reviewers.md` (point-by-point letter + revision log).

## Evidence / citation rules

- Every accepted change must point to its location in the revised manuscript.
- Every rebuttal must cite evidence (Zotero key or new data); no unsupported disagreement.

## Quality gate (pass criteria)

- `gate-all-comments-decomposed`: every comment split into answerable points.
- `gate-each-answered`: every point has a response + change location or cited rebuttal.
- `gate-letter-professional`: tone is polite and specific throughout.

## Human checkpoint (A/B/C/D)

- **A** — accept letter and revision log.
- **B** — advance with recommended wording changes.
- **C** — re-draft a specific rebuttal with stronger evidence.
- **D** — custom instruction.

## Handoff notes

Record the number of comments handled, accepted changes, and any rebuttals needing extra evidence.

## Prompt template

```
Run Skill 15 (Reviewer Response).
Decompose each reviewer comment into answerable points (R1.1 …).
For each: choose accepted-change / clarification / rebuttal; back with revised-text location or
Zotero-keyed evidence. Write submission/response-to-reviewers.md (polite, point-by-point) and a
revision log (comment → action → location). Present A/B/C/D.
```
