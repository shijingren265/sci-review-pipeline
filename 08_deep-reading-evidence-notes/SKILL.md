---
name: deep-reading-evidence-notes
description: Skill 08 — reads acquired PDFs one by one to produce structured reading notes and a Zotero-linked evidence matrix, so every later claim, table cell, figure and citation is traceable. Use after PDFs are acquired and before outlining.
---

# Skill 08 — Paper-by-Paper Deep Reading & Evidence Notes

| Field | Value |
| --- | --- |
| id | `08` |
| name | Deep Reading & Evidence Notes (逐篇精读与笔记) |
| phase | 2 — Literature & Evidence |
| source | stated in source talk (Skill 08) |

## Purpose

Build the evidence backbone: structured, per-paper notes and an evidence matrix keyed to Zotero,
so the draft can only assert what was actually read.

## Prerequisites

- `literature/pdfs/` populated and Zotero-attached (`07` gate PASSED).
- `literature/taxonomy.md` for category placement.

## Procedure

1. Read each PDF (not just the abstract) and write a structured note in `literature/notes/<zotero-key>.md`
   covering: objective, method, key findings (with data), limitations, and relevance to the angle.
2. Tag each note with its taxonomy leaf (`01`, `01.5`, …) and its Zotero key.
3. Populate `literature/evidence-matrix.md`: one row per usable claim/result, columns =
   claim · value/detail · source paper (Zotero key) · figure/table ref · taxonomy leaf.
4. Flag any paper that yields no usable evidence.
5. This matrix becomes the **only** allowed source for draft claims and figures.

## Deliverable artifacts

- `literature/notes/<zotero-key>.md` per paper.
- `literature/evidence-matrix.md`.

## Evidence / citation rules

- Every note and matrix row must carry the Zotero key.
- No claim may enter the draft unless it exists as a row in the evidence matrix.

## Quality gate (pass criteria)

- `gate-every-paper-noted`: each acquired paper has a note.
- `gate-notes-structured`: notes follow the fixed fields.
- `gate-matrix-linked`: every matrix row has a Zotero key and leaf.

## Human checkpoint (A/B/C/D)

- **A** — accept notes and matrix.
- **B** — advance with recommended note-depth increase on key papers.
- **C** — re-read a subset with a different extraction focus.
- **D** — custom extraction instruction.

## Handoff notes

Report papers read, usable-evidence rows, and any papers that produced nothing usable.

## Prompt template

```
Run Skill 08 (Deep Reading & Evidence Notes).
Read each PDF in literature/pdfs/ fully. Write literature/notes/<zotero-key>.md with objective,
method, key findings (with data), limitations, relevance, taxonomy leaf, Zotero key.
Build literature/evidence-matrix.md (claim · detail · Zotero key · figure/table · leaf).
Flag papers with no usable evidence. Present A/B/C/D.
```
