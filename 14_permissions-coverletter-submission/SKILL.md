---
name: permissions-coverletter-submission
description: Skill 14 (provisional id) — handles figure copyright/permission steps, exports a Word cover letter, and provides step-by-step submission-portal instructions (login, create submission, metadata, ordered file upload, reviewer suggestions). Use after the draft is aligned to the target journal.
---

# Skill 14 — Permissions, Cover Letter & Submission Guide

| Field | Value |
| --- | --- |
| id | `14` *(provisional — capability described in source talk; numeric id not stated)* |
| name | Permissions, Cover Letter & Submission Guide |
| phase | 4 — Submission & Revision |
| source | capability described in source talk |

## Purpose

Assemble the submission package and the operational steps to submit through the target journal's
portal.

## Prerequisites

- Style-aligned draft (`13` PASSED).
- Chosen target journal (`12`).

## Procedure

1. Build a **figure permission checklist**: for each reused figure, record copyright status and
   whether permission/attribution is required; resolve or flag outstanding permissions.
2. Generate a Word **cover letter** tailored to the target journal and the review's contribution.
3. Write step-by-step **portal submission instructions**: log in, create submission, enter metadata
   (title, authors, abstract, keywords), upload files in the required order, and suggest reviewers.
4. Write `submission/permissions-checklist.md`, `submission/cover-letter.docx`, and
   `submission/submission-guide.md`.

## Deliverable artifacts

- `submission/permissions-checklist.md`
- `submission/cover-letter.docx`
- `submission/submission-guide.md`

## Evidence / citation rules

- Permission status must be per-figure and traceable to the figure's provenance sidecar.
- The cover letter must not overstate the contribution beyond the verified evidence.

## Quality gate (pass criteria)

- `gate-permissions-resolved`: every figure's permission status recorded; outstanding items flagged.
- `gate-coverletter-present`: Word cover letter exists and is journal-tailored.
- `gate-guide-complete`: portal steps include metadata and ordered upload.

## Human checkpoint (A/B/C/D)

- **A** — accept package and advance to submission.
- **B** — advance after resolving recommended permission items.
- **C** — regenerate cover letter with an alternate framing.
- **D** — custom instruction.

## Handoff notes

Record permission status summary and confirm the submission package is complete and ordered.

## Prompt template

```
Run Skill 14 (Permissions, Cover Letter & Submission).
Build submission/permissions-checklist.md (per-figure status from provenance sidecars).
Export submission/cover-letter.docx tailored to the journal.
Write submission/submission-guide.md with portal steps (login, create, metadata, ordered upload,
reviewer suggestions). Present A/B/C/D.
```
