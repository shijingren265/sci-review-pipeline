---
name: project-initialization
description: Skill 01 — captures the research direction, keywords, and target journal tier/quartile, and confirms institutional login to Web of Science / PubMed so later modules can search and read records. Use as the first content step of the SCI review pipeline.
---

# Skill 01 — Project Initialization

| Field | Value |
| --- | --- |
| id | `01` |
| name | Project Initialization (项目初始化) |
| phase | 1 — Project & Search |
| source | stated in source talk (Skill 01) |

## Purpose

Establish the project's frame before any literature work: research direction, keywords, target
journal tier/quartile, and confirmation of database access.

## Prerequisites

- `00` routed here with a PASS.
- Researcher available to answer the brief.

## Procedure

1. Ask for and record the **research direction** in one or two sentences.
2. Ask for and record **keywords** (core terms + synonyms/abbreviations).
3. Ask for the **target journal tier/quartile** (e.g. Q1/Q2) and any named target journal.
4. Ask the researcher to complete **institutional login** to Web of Science (WoS) and PubMed, and
   confirm access to records/abstracts and full text.
5. Write `project.md` with these fields.
6. If access cannot be confirmed, mark the module `BLOCKED`.

## Deliverable artifacts

- `project.md` containing: direction, keywords, target tier/quartile, named target (if any),
  access-confirmation status.

## Evidence / citation rules

- None yet; this module collects intent, not evidence.

## Quality gate (pass criteria)

- `gate-direction-recorded`: direction present and specific enough to search.
- `gate-keywords-complete`: at least core term + synonyms recorded.
- `gate-tier-recorded`: target tier/quartile recorded.
- `gate-access-confirmed`: researcher confirmed WoS/PubMed institutional access.

## Human checkpoint (A/B/C/D)

- **A** — accept `project.md` and advance to `02`.
- **B** — advance with the recommended keyword refinement.
- **C** — regenerate the brief with the alternate scope.
- **D** — custom correction to any field.

## Handoff notes

State the finalized direction, keyword set, target tier, and access status; flag any unresolved
field.

## Prompt template

```
Run Skill 01 (Project Initialization).
Collect: research direction, keywords (with synonyms), target journal tier/quartile, named target.
Ask me to confirm institutional login to Web of Science and PubMed and confirm access.
Write project.md with these fields. If access is not confirmed, mark BLOCKED.
Then present A/B/C/D.
```
