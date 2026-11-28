---
name: sci-05-benchmark-review-library
description: Builds a library of strong existing survey papers on the topic and writes a deep-learning report on how high-quality reviews are structured (title, abstract, sections, figures, evidence synthesis, gap framing) to guide the outline. Use after the topic angle is chosen.
---

# 05 - Benchmark Review Library & Structural Learning

Shared rules: `../_shared/conventions.md` (section 11 first).

## Purpose
Learn proven structural conventions before designing the framework. Learn from, never copy.

## Prerequisites
Chosen angle in `literature/gap-analysis.md` (`04` PASS).

## Procedure
1. **Pick benchmarks** (>= 3, ideally 5): propose from INCLUDE rows that are surveys, ranked by
   OpenAlex citations then recency, plus well-cited surveys from the overlap check in `04`. Show the
   list; the researcher approves/replaces (they may also supply PDFs). Prefer surveys from the
   target tier/journal.
2. Fetch any arXiv-hosted ones with `tools/download_pdfs.py` (or reuse `literature/pdfs/`) and copy or
   link them into `literature/benchmark/`. Non-arXiv PDFs must come from the researcher or legal
   open access (conventions section 8).
3. Analyze each benchmark (use `literature/text/<id>.txt` from `tools/pdf_to_text.py`). Measure; do not infer. Heading
   detection on PDF text is error-prone (small-caps headings, number and title on separate lines): when a count is a
   lower bound or a section was missed, say so. Venue and reference counts that cannot be read are `UNKNOWN`, not
   guessed from layout. Analyze each benchmark: title pattern; abstract structure and length; section skeleton with
   page/word allocation; figure and table strategy (count, types, placement); how evidence is
   synthesized (taxonomy, timeline, comparison tables); how gaps and future work are framed;
   reference count and recency profile.
4. Extract **shared conventions** (what >= 60% of benchmarks do) and **notable differences**.
5. Recommend a **structure to emulate** (not copy), tuned to the chosen angle.
6. Benchmarks used only for structure are `BACKGROUND` sources: add each to `literature/background.md`
   with "supports: structural convention of survey X".

## Deliverables
`literature/benchmark/` (PDFs), `literature/benchmark/deep-learning-report.md`, `literature/background.md` entries.

## Evidence rules
Every observation names its benchmark by key. Do not quote more than a short phrase.

## Quality gate
- `benchmarks-present`: >= 3 benchmark PDFs present.
- `conventions-extracted`: title, abstract, structure, figure/table conventions documented per benchmark.
- `structure-recommended`: a concrete section list with rough length shares.
- `background-registered`: each benchmark is in `literature/background.md`.

## Decisions
`RECOMMENDED` use the recommended structure; `REGENERATE` with a different benchmark set; `CUSTOM` structural guidance.

## Handoff
Conventions and recommended structure for `06` and `09`.

## Prompt template
```
Run sci-05 (Benchmark Review Library). Propose 3-5 benchmark surveys from the corpus (by citations
and recency), get my approval, fetch them into literature/benchmark/, analyze title/abstract/
sections/figures/synthesis/gap framing, consolidate conventions, recommend a structure to emulate,
register them as BACKGROUND in literature/background.md. Append gate+handoff and wait.
```
