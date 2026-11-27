---
name: pdf-acquisition
description: Skill 07 — acquires and imports full-text PDFs for the categorized candidate papers. Use after the taxonomy selects the included papers, and before paper-by-paper deep reading.
---

# Skill 07 — PDF Acquisition & Import

| Field | Value |
| --- | --- |
| id | `07` |
| name | PDF Acquisition (导入并获取 PDF) |
| phase | 2 — Literature & Evidence |
| source | stated in source talk (Skill 07) |

## Purpose

Ensure every paper selected in the taxonomy has a readable full-text PDF available locally and in
Zotero, so deep reading never works from abstracts alone.

## Prerequisites

- `literature/taxonomy.md` lists the included papers (`06` gate PASSED).
- Institutional access confirmed (`01`).

## Procedure

1. For each included paper, attempt full-text retrieval (institutional access, publisher, repository).
2. Import each PDF into Zotero and attach it to the matching record; store under `literature/pdfs/`.
3. For papers that cannot be obtained, mark them `MISSING` with the reason (paywall, no full text).
4. Build a short acquisition report: obtained / missing counts and the missing list.
5. If a critical paper is missing, flag `BLOCKED` for a decision.

## Deliverable artifacts

- `literature/pdfs/` populated.
- Acquisition status appended to the handoff log (obtained/missing list).

## Evidence / citation rules

- A paper without an obtained PDF may not be deep-read or cited in the draft.

## Quality gate (pass criteria)

- `gate-pdfs-obtained`: every critical paper has a PDF.
- `gate-zotero-attached`: PDFs attached to their Zotero records.
- `gate-missing-reported`: any missing papers are listed with reasons.

## Human checkpoint (A/B/C/D)

- **A** — accept and advance to `08` (missing papers dropped).
- **B** — advance and drop only non-critical missing papers.
- **C** — retry acquisition via alternate sources.
- **D** — custom instruction (e.g. supply PDFs manually).

## Handoff notes

State obtained vs missing counts and confirm the PDF set matches the taxonomy's included papers.

## Prompt template

```
Run Skill 07 (PDF Acquisition).
For each included paper in literature/taxonomy.md, retrieve full text, import into Zotero,
and store under literature/pdfs/.
Mark unattainable papers MISSING with a reason. Report obtained/missing counts.
Flag BLOCKED if a critical paper is missing. Present A/B/C/D.
```
