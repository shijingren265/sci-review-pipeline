---
name: search-query-generator
description: Skill 02 — decomposes the research direction into concept/evidence tables and generates multiple search-query drafts (including a recommended B and a custom D option), then runs searches on Web of Science/PubMed and exports records into Zotero. Use after project initialization.
---

# Skill 02 — Search Query Generator & Record Export

| Field | Value |
| --- | --- |
| id | `02` |
| name | Search Query Generator (检索式生成器) |
| phase | 1 — Project & Search |
| source | stated in source talk (Skill 02) |

## Purpose

Turn the project brief into precise, reproducible search queries and bring the retrieved records
into Zotero for downstream screening.

## Prerequisites

- `project.md` exists with direction, keywords, tier, and confirmed access (gate of `01` PASSED).

## Procedure

1. Decompose the direction and keywords into a **concept table**: concept → terms/synonyms/MeSH/
   abbreviations → operator strategy.
2. Generate **three query drafts plus a custom option**:
   - `A` — broad/recall-oriented.
   - `B` — **recommended**, balanced for the timeline and main-topic focus.
   - `C` — narrow/precision-oriented.
   - `D` — custom query supplied by the researcher.
3. Write all drafts and the concept table to `search/queries.md`; ask the researcher to choose.
4. Run the chosen query on **PubMed** and **Web of Science**.
5. Export records to Zotero:
   - **Mac:** browser `computer-use` may automate retrieval and export end-to-end.
   - **Windows:** researcher manually exports WoS records and imports them into Zotero.
6. Save exported records under `search/records/` and confirm they are visible in Zotero.

## Deliverable artifacts

- `search/queries.md` (concept table + A/B/C/D drafts + chosen query).
- `search/records/` (exported records, mirrored in Zotero).

## Evidence / citation rules

- Every record must carry a stable Zotero key; do not proceed if records are not in Zotero.

## Quality gate (pass criteria)

- `gate-concepts-covered`: every core concept has terms and a strategy.
- `gate-query-selected`: one query (A/B/C/D) is explicitly chosen and logged.
- `gate-export-verified`: records exist in `search/records/` and in Zotero with keys.

## Human checkpoint (A/B/C/D)

- **A** — accept drafts and run `B`.
- **B** — run the recommended query and advance.
- **C** — run the alternate query (or third draft).
- **D** — run a custom query.

## Handoff notes

Record the chosen query, database(s) searched, record counts, and export method (Mac automation vs
Windows manual).

## Prompt template

```
Run Skill 02 (Search Query Generator).
From project.md, build a concept table and produce query drafts A (broad), B (recommended),
C (narrow), D (custom). Write to search/queries.md and ask me to choose.
Run the chosen query on PubMed and Web of Science.
Export records to Zotero (Mac: computer-use; Windows: manual WoS export → Zotero import).
Save under search/records/ and confirm Zotero keys. Then present A/B/C/D.
```
