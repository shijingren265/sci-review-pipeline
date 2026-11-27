# SCI Review Authoring — Codex Skill Pipeline (Professional Specification)

A formal, reusable specification for producing a **submission-ready SCI review article**
through a gated, human-in-the-loop, multi-skill agent workflow. It reconstructs — at a
professional standard — the pipeline demonstrated in the talk
**"用Codex完成一篇真正可投稿级SCI综述-实操讲解"**.

> **Scope guardrail.** This specification defines only the modules and capabilities that are
> explicitly described in the source talk. Where the source did not assign a numeric skill ID,
> the module is given a **provisional** label and marked `id: not stated in source`. No
> capabilities have been invented.

The runnable implementation lives as one `SKILL.md` per module in the sibling directories;
the cross-cutting rules live in [`_shared/conventions.md`](_shared/conventions.md).

---

## 1. Purpose & Design Principles

The pipeline exists to make an LLM agent produce work that is actually **submittable** — not a
plausible-looking single-prompt draft. Five principles drive every module:

1. **No single-shot generation.** The manuscript is never produced from one prompt. Each module
   performs one bounded task and writes its deliverable to disk before the next begins.
2. **Artifact-per-skill.** Every module emits named files into the project folder. Downstream
   modules read those files, never "memory" of an earlier chat turn.
3. **Traceable evidence.** Every claim, table cell, figure and citation is anchored to a specific
   Zotero entry and a specific source PDF read during Phase 2. No reference may appear that was
   not read.
4. **Gated human-in-the-loop.** Each module ends at a **quality gate** and a human checkpoint
   presented as `A/B/C/D` choices (accept / revise / regenerate / custom). The Master Controller
   refuses to advance until the gate passes.
5. **Journal-targeted output.** Before submission the draft is aligned to the *specific* target
   journal by benchmarking recent reviews published there — not by generic "academic tone".

**Scale.** The design scales from a small demonstration corpus (~40–50 papers) to ~500 papers.

---

## 2. Architecture

### 2.1 Control plane

A single **Master Controller** (`00_master-controller`) supervises the pipeline. It:
- tracks current progress across the state machine,
- audits whether the previous module's deliverable passes its quality gate,
- routes to the next module.

The controller owns no domain logic; it only audits and routes.

### 2.2 Four functional phases

| Phase | Modules | Responsibility |
| --- | --- | --- |
| **1. Project & Search** | `01`, `02` | Log research direction, target tier, keywords; build search queries; export records to Zotero. |
| **2. Literature & Evidence** | `04`, `05`, `06`, `07`, `08` | Gap analysis; benchmark review library; filtering + hierarchical taxonomy; PDF acquisition; paper-by-paper deep reading and evidence notes. |
| **3. Framework & Drafting** | `09`, `10`, `11` | Outline; figure/table system; section-by-section manuscript drafting with verified citations. |
| **4. Submission & Revision** | `12`, `13`, `14`, `15` | Journal matching; target-journal style alignment; permissions/cover letter/submission; reviewer-comment response. |

### 2.3 Project folder & artifact layout

```
<project>/
  project.md                     # 01 output: direction, tier, keywords, access confirmation
  search/
    queries.md                   # 02 output: query drafts A/B/C/D + selection
    records/                     # Zotero export / imported records
  literature/
    gap-analysis.md              # 04 output: gaps + 3 topic angles
    benchmark/                   # 05 input: benchmark review PDFs + deep-learning report
    taxonomy.md                  # 06 output: 3-tier hierarchical classification
    pdfs/                        # 07 output: acquired full-text PDFs
    notes/                       # 08 output: per-paper reading notes
    evidence-matrix.md           # 08 output: Zotero-linked evidence matrix
  draft/
    outline.md                   # 09 output: full outline
    figures/                     # 10 output: figure provenance + assets
    tables/                      # 10 output: three-line tables (三线表)
    manuscript.md / .docx        # 11 output: section-by-section draft
    references.md                # 11 output: verified reference list
    verification-checklist.md    # 11 output: human-verification items
  submission/
    journal-matrix.md            # 12 output: ~6 candidate journals
    style-gap-report.md          # 13 output: target-journal style gaps
    permissions-checklist.md     # 14 output
    cover-letter.docx            # 14 output
    submission-guide.md          # 14 output
    response-to-reviewers.md     # 15 output
  _logs/
    handoff.md                   # append-only handoff log (all modules)
    gates.md                     # append-only gate audit log
```

### 2.4 Handoff-log schema

Every module appends one block to `_logs/handoff.md`:

```
## <module-id> — <name> — <ISO-8601 timestamp>
- Status: PASS | FAIL | BLOCKED
- Inputs consumed: <paths>
- Artifacts produced: <paths>
- Gate result: <rubric id> → <pass criteria met / not met>
- Human decision: <A|B|C|D + note>
- Next module: <module-id or "hold">
- Open issues: <bullets>
```

### 2.5 Quality-gate schema

Every gate is recorded in `_logs/gates.md` and must be evaluable as pass/fail:

```
gate: <phase>.<module>
checks:
  - id: <kebab-id>
    criterion: <objective, checkable statement>
    result: PASS | FAIL
    evidence: <path or artifact reference>
verdict: PASS only if all checks PASS
```

### 2.6 `A/B/C/D` decision protocol

At every human checkpoint the module presents exactly four options (per the source talk):
- **A** — accept the deliverable as-is and advance.
- **B** — apply the recommended option / recommended revision and advance.
- **C** — regenerate with the alternate option (or the third listed option).
- **D** — custom instruction supplied by the researcher.

The chosen option and any note are written to the handoff log before routing.

---

## 3. Skill Catalog

| ID | Module | Phase | Purpose | Key inputs → outputs | Gate |
| --- | --- | --- | --- | --- | --- |
| `00` | Master Controller | control | Track progress, audit gates, route | handoff/gate logs → routing decision | prior gate PASS |
| `01` | Project Initialization | 1 | Log direction, tier, keywords, access | user brief → `project.md` | access confirmed |
| `02` | Search Query Generator | 1 | Build query drafts A/B/C/D, export to Zotero | `project.md` → `search/queries.md`, records | queries cover concepts; export verified |
| `04` | Topic Selection & Gap | 2 | Identify gaps, propose 3 topic angles | records → `gap-analysis.md` | gaps evidence-backed; 3 distinct angles |
| `05` | Benchmark Review Library | 2 | Learn structure from benchmark reviews | benchmark PDFs → deep-learning report | structural conventions extracted |
| `06` | Literature Filtering & Taxonomy | 2 | Filter + 3-tier hierarchy `01/01.5/02.0` | records → `taxonomy.md` | every record classified; coverage complete |
| `07` | PDF Acquisition | 2 | Acquire/import full-text PDFs | taxonomy → `pdfs/` | all selected papers have PDFs |
| `08` | Deep Reading & Evidence Notes | 2 | Paper-by-paper notes + evidence matrix | PDFs → `notes/`, `evidence-matrix.md` | every note Zotero-linked; no unread citations |
| `09` | Outline / Framework | 3 | Full outline (title, positioning, structure) | evidence → `outline.md` | sections map to evidence |
| `10` | Figures, Tables & Initial Draft | 3 | Figure provenance + 三线表 | outline/evidence → `figures/`, `tables/` | every figure has provenance; tables sourced |
| `11` | Section-by-Section Drafting | 3 | Write Ch1–3, references, verification list | outline/figures/tables → manuscript | citations verified; checklist emitted |
| `12` | Journal Selection | 4 | ~6 candidate journals (IF/APC/accept/risk) | draft → `journal-matrix.md` | matrix complete for each candidate |
| `13` | Journal Style Alignment | 4 | Benchmark target journal, polish sections | target journal + draft → style-gap report, polished draft | gaps prioritized; sections aligned |
| `14` | Permissions, Cover Letter & Submission | 4 | Permissions, cover letter, portal steps | final draft → checklist, letter, guide | permissions resolved; files ordered |
| `15` | Reviewer Comment Response | 4 | Decompose comments → evidence-backed replies | reviewer comments → response letter | each comment answered with evidence |

> `06`, `09`, `11`, `12`, `13`, `14`, `15` carry **provisional IDs** — their capabilities are
> described in the source talk but the numeric IDs were not stated.

---

## 4. Per-Skill Definition Template

Every `SKILL.md` conforms to this fixed schema (see each file for the filled version):

```
id · name · phase · purpose · prerequisites · procedure (step-by-step) ·
deliverable artifacts · evidence/citation rules · quality gate (pass criteria) ·
human checkpoint (A/B/C/D) · handoff notes · prompt template
```

This guarantees that the Master Controller can audit any module mechanically and that a
researcher can read any single module in isolation.

---

## 5. Evidence & Traceability Model

- **Zotero as the source of truth.** Each record has a stable Zotero key. Notes, the evidence
  matrix, figure provenance and inline citations all reference that key.
- **3-tier taxonomy.** Literature is classified into top-level sections (`01`, `02`, `03`) and
  fractional sub-levels (`01.5`, `02.0`, `03.4`) that mirror the review's structure.
- **Figure provenance.** Each extracted figure records the exact source paper and figure number;
  no figure is used without provenance.
- **Reference verification.** `11` emits a human-verification checklist; a citation that cannot be
  tied to a read PDF is flagged and must be removed or substantiated.

---

## 6. Quality Gates & Rubrics (summary)

| Phase | Gate focus |
| --- | --- |
| 1 | Institutional access confirmed; queries cover every core concept; records exported to Zotero. |
| 2 | Gaps are evidence-backed; taxonomy is exhaustive and mutually consistent; every paper has a PDF and a Zotero-linked note; no unread citations. |
| 3 | Outline sections map to evidence; every figure has provenance; every table is sourced; citations verified; verification checklist emitted. |
| 4 | Journal matrix complete; style-gap report prioritized and applied; permissions resolved; submission package ordered; every reviewer comment answered with evidence. |

---

## 7. Journal-Specific Style Transfer

`13` downloads ~5 recent high-quality reviews from the **chosen** target journal, extracts
conventions (title, abstract, body structure, figures/tables, submission preferences), produces a
prioritized **style-gap report**, then polishes the draft section-by-section to match. This is a
comparative audit against the real target journal, not a generic tone pass.

---

## 8. Submission & Revision Flow

1. `12` — rank ~6 candidate journals on fit, quartile, IF, APC, acceptance likelihood, risk.
2. `13` — align to the chosen journal's style.
3. `14` — figure permissions, Word cover letter, step-by-step portal submission instructions.
4. `15` — after review, decompose each comment and draft an evidence-backed
   response-to-reviewers letter and revision explanations.

---

## 9. Tooling & Environment

- **Databases:** Web of Science and PubMed; requires **institutional login** for full-text access.
- **Reference manager:** Zotero (records exported/imported; keys used for traceability).
- **Automation split:** on **Mac**, browser `computer-use` can automate retrieval end-to-end; on
  **Windows**, the researcher manually exports WoS records and imports them into Zotero.
- **Scale:** designed for ~40–50 papers in demonstration, up to ~500.

---

## 10. Workflow State Machine

```
00 → 01 → 02 → 04 → 05 → 06 → 07 → 08 → 09 → 10 → 11 → 12 → 13 → 14 → 15 → done
```

Transition rule: a module may advance only when the Master Controller confirms its gate is
`PASS` and the human decision is recorded. On `FAIL` the controller re-routes to the same module
(with the chosen `A/B/C/D` remedy). On `BLOCKED` (e.g. missing access or PDFs) the pipeline
holds and surfaces the blocking issue to the researcher. Any module may be re-entered by the
controller if a downstream gate reveals an upstream defect.
