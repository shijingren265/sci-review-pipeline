# SCI Review Pipeline - Agent Skills for writing a submission-ready survey

A gated, human-in-the-loop, multi-skill workflow for producing a **submission-ready SCI-style survey
article** with an AI coding agent. Works with **Claude Code, opencode and Codex** (standard Agent
Skills format: folder name = skill `name`).

It started as a reconstruction of a Codex workflow demo and has since been generalized: it is now an
**arXiv-first** pipeline with OpenAlex-based candidate selection, a reproducible search log, and
mechanical citation checks. Full rules live in [`_shared/conventions.md`](_shared/conventions.md)
(single source of truth; if this README disagrees, the conventions win).

## Principles
1. **No single-shot generation.** Each module does one bounded task and writes files.
2. **Artifacts, not memory.** Downstream modules read files, never earlier chat turns.
3. **Traceable evidence.** Every claim maps to an evidence row (paper ID, page, verbatim quote).
   `CORPUS` sources are read in full; `BACKGROUND` sources may support context only.
4. **Gated, human decides.** Every module ends at a gate and one decision verb:
   `ACCEPT | RECOMMENDED | REGENERATE | CUSTOM`. A FAIL never advances; max 3 attempts.
5. **Reproducible search.** Exact queries, dates and hit counts are logged.
6. **Legal sources only.** arXiv, open access, your own institutional access. No shadow libraries,
   no credentials handled by the agent.

## Modules
| ID | Skill folder | What it does | Main output |
| --- | --- | --- | --- |
| 00 | `sci-00-master-controller` | Audit last gate, route / hold / loop back | `_logs/state.json` |
| 01 | `sci-01-project-initialization` | Topic, keywords, arXiv categories, dates, OpenAlex rule; live-check arXiv + OpenAlex; WoS/PubMed optional | `project.md` |
| 02 | `sci-02-search-query-generator` | Concept table; arXiv query drafts A/B/C/D with hit counts | `search/queries.md` |
| **03** | `sci-03-search-enrich-select` | Run search, de-duplicate, add OpenAlex citations, apply selection rule, write results table, download PDFs | `search/results.md`, `literature/pdfs/` |
| 04 | `sci-04-topic-selection-gap` | Landscape, existing-survey overlap check, evidence-labelled gaps, 3 angles | `literature/gap-analysis.md` |
| 05 | `sci-05-benchmark-review-library` | Learn structure from strong surveys | `literature/benchmark/deep-learning-report.md` |
| 06 | `sci-06-literature-filtering-taxonomy` | Screen with PRISMA-style flow; hierarchy, primary leaf + tags | `literature/taxonomy.md` |
| 07 | `sci-07-pdf-acquisition` | Close PDF gaps from legal sources only | `literature/paper-status.csv` |
| 08 | `sci-08-deep-reading-evidence-notes` | Notes per paper, sharded evidence matrix with page + quote, 10% spot-check | `literature/notes/`, `literature/evidence/` |
| 09 | `sci-09-outline-framework` | Title, positioning, sections incl. Methods, evidence mapping | `draft/outline.md` |
| 10 | `sci-10-figures-tables-draft` | Figures with provenance + license, three-line tables | `draft/figures/`, `draft/tables/` |
| 11 | `sci-11-section-by-section-drafting` | Draft with `[@id]` citations, Abstract last, verification list | `draft/manuscript.md` |
| 12 | `sci-12-journal-selection` | ~6 journals; scope, invite-only, legitimacy, sourced metrics | `submission/journal-matrix.md` |
| 13 | `sci-13-journal-style-alignment` | Benchmark the journal, style-gap report, apply its CSL, polish | `submission/style-gap-report.md` |
| 14 | `sci-14-permissions-coverletter-submission` | Permissions, cover letter, statements incl. AI disclosure, portal steps | `submission/*` |
| 15 | `sci-15-reviewer-response` | Point-by-point response, multi-round | `submission/response-to-reviewers.round<N>.md` |

Order: `01 -> 02 -> 03 -> ... -> 14 -> (waiting for reviews) -> 15`. Journal selection stays at `12`
(after drafting) by design; `01` records only a target tier.

## Standalone: pre-literature
[`pre-literature/`](pre-literature/) is a separate, self-contained skill (independent of the modules
above) that turns a topic + keywords into a ranked, categorised reading list in **one run with one
gate**: `n` papers (default 50) over the last `years_back` years (default 10), with OpenAlex citations,
DOI/open-access links, downloaded PDFs, and the abstracts grouped into exactly 5 categories.
See [`pre-literature/README.md`](pre-literature/README.md).

## The 03 results table
`sci-03` writes `search/results.md` with exactly these columns:

| Index | arXiv ID | Full title | Authors | Year | Citations |
| --- | --- | --- | --- | --- | --- |

- **Selection rule (OpenAlex):** keep a paper if `citations >= 20` **or** it was published within the
  last `12` months (preprints have had no time to be cited). Both thresholds are set in `project.md`.
- Papers OpenAlex cannot match show `UNKNOWN` (never `0`).
- `search/results.csv` holds every record with decision, reason, full author list and OpenAlex ID;
  manual decisions go in `search/overrides.csv` and survive re-runs.
- PDFs are downloaded to `literature/pdfs/<arXiv-ID>.pdf` with a SHA-256 and page-count check.
- A full real run (23 surveys, all gates) exists locally but is **not published** (it contains extracted third-party text and is large); the repository ships only the minimal input.

## Quick start (minimum input)
Copy [`examples/minimal-input/`](examples/minimal-input/), edit its `project.md` (topic, keywords, arXiv categories, dates,
`output_style`), and tell your agent *"Run sci-00 master controller on this folder"*. See its README for the exact steps. Check the
set-up first with `python tools/selftest.py` (works on a fresh clone).

## Install
```bash
./install.sh all            # symlinks skills, _shared/ and tools/ into
                            # ~/.claude/skills, ~/.config/opencode/skills, ~/.codex/skills
./install.sh opencode       # or just one runtime; add --copy to copy instead of symlink
export OPENALEX_API_KEY=... # free key: https://openalex.org/settings/api (recommended)
export SCI_CONTACT_EMAIL=you@example.org
```
Requirements: Python 3.9+ (standard library only), `pdftotext`/`pdfinfo` from poppler (or `pypdf`) for PDFs,
optional `pandoc`. Network access to `export.arxiv.org`, `arxiv.org`, `api.openalex.org`, `api.crossref.org`.
Check the installation with `python tools/selftest.py` (offline) or `python tools/selftest.py --online`.

## Use
In your project folder, tell the agent: "Run sci-00 master controller", then follow the gates.
Each module prints a gate summary and waits for your decision verb.

```bash
python tools/lint_project.py <project>   # mechanical checks any time
```
Lint checks: state/gates well-formed, results table columns and consistency, UNKNOWN honesty, PDFs
present, notes present, every `[@key]` resolves to a read paper or registered background source,
references match citations, figure provenance sidecars, no `UNVERIFIED` markers.

## Tools
All stdlib Python 3.9+; `pdftotext`/`pdfinfo` (poppler) recommended for PDFs. Run any tool with `--help`.

| Script | Purpose |
| --- | --- |
| `tools/arxiv_fetch.py` | arXiv API search, categories + date range, de-dup, search log (1 request / 3 s) |
| `tools/openalex_enrich.py` | OpenAlex citations (matches every arXiv id a work carries), selection rule, results table, manual overrides. Stops with a clear message on HTTP 429 instead of waiting |
| `tools/download_pdfs.py` | Validated, resumable, rate-limited arXiv PDF download + `paper-status.csv` (paths relative to the project) |
| `tools/pdf_to_text.py` | Reading-order text per PDF plus `<id>.paged.txt` with `===== PDF PAGE n =====` markers |
| `tools/find_quote.py` | Find a phrase in a paper, print the PDF page and original wording |
| `tools/verify_evidence.py` | Check every evidence quote is verbatim in the PDF on the stated page |
| `tools/merge_notes.py` | Merge reader-agent part files into per-paper notes and per-leaf evidence shards |
| `tools/theme_coverage.py` | Count open-problem themes in challenge/future sections of verified evidence rows |
| `tools/make_numbers.py` | Computes every number the manuscript quotes -> `synthesis/numbers.json`; the text uses `{{n:key}}` so no number is typed |
| `tools/make_figures.py` | Original SVG figures (IEEE column widths, >= 8 pt, colour-blind-safe) + Markdown tables + provenance sidecars from the data files |
| `tools/export_figures.py` | Exact-width PNG/TIFF at 300 dpi RGB + vector PDF, measured, report |
| `tools/render_manuscript.py` | Markdown with `[@id]` -> HTML; `--style numeric|author-year|harvard|ieee` (IEEE: two-column PDF via Chrome with `--pdf`); references from metadata; `--check-online` also verifies published DOIs in Crossref |
| `tools/check_ieee.py` | Mechanical IEEE-rule check (abstract, keywords, references, citations, AI disclosure, figures) |
| `tools/check_harvard.py` | Same for the generic author-year ("Harvard") style this pipeline defines (there is no single Harvard standard) |
| `tools/front_matter.py` | Author names, funding, AI tool version, DOI etc. in **one** `front:` block of `project.md`; `--set`, `--missing`, `--fields` |
| `tools/list_placeholders.py` | Lists, field by field, what the researcher still has to supply (exit 1 until done); reports stand-in defaults (`John Smith`, `John_Smith@nowhere.com`) as DEFAULT IN USE; `--strict` also fails while one is used |
| `tools/lint_project.py` | Stage-tolerant project checks (follows `state.json` to the current manuscript) |
| `tools/selftest.py` | **Is the flow defined and executable?** 67 checks: skills, tools, project state, offline replay |

## Optional: Web of Science / PubMed
Off by default and never blocking. If `wos_pubmed: true`, the **researcher** logs in to their
institution in their own browser; the agent never handles credentials. Without API/export access the
researcher exports records manually and the pipeline treats them as an extra source (key =
`doi-<doi>`).

## Status of the author's own test run (local, not published; 2026-11-28)
A pilot tertiary study ("How do LLM surveys document themselves?", 23 surveys) was taken through modules 03-14.

| Module | Gate | Note |
| --- | --- | --- |
| 03 search, enrich, select | PASS (attempt 2) | an OpenAlex matching bug found and fixed: 3 papers added |
| 04 gaps | PASS | |
| 05 benchmarks | PASS | |
| 06 taxonomy | PASS (attempt 2) | |
| 07 PDFs | PASS | |
| 08 deep reading | PASS (attempt 3) | 23 surveys read in full by agents, 1,748 evidence rows verbatim-verified, independent audit of 100 rows (18 claims had dropped a hedge; corrected). Human spot-check: 15 OK, 1 ERROR; that survey's 67 rows were re-audited and 13 corrected |
| 09 outline, 10 figures, 11 draft | PASS | 3 SVG figures inspected visually; 45 numbers in the text re-derived by script (4 were wrong and fixed) |
| 12 journal | **FAIL** | the researcher chose to keep the venue open; the earlier Frontiers assumption is withdrawn |
| 13 style | **FAIL** | IEEE journal style applied and checked (`check_ieee.py` 0 FAIL, 8-page PDF inspected, figures 300 dpi RGB at 88.9/182 mm); fails only on: no venue to benchmark, not on the IEEE template |
| 14 submission | **FAIL** | 10 `front:` fields unanswered (authors, affiliations, corresponding author/e-mail, funding, conflicts, prior presentation/publication, AI tool version, data DOI); no venue; 3 surveys have a version of record |
| 15 reviewer response | not run | needs real reviews; a dry run on a clearly-labelled MOCK in a scratch folder worked |

The pipeline state is `WAITING_EXTERNAL`; `submission/submission-guide.md` lists what only the researcher can do. FAIL gates were passed over on the researcher's instruction and recorded in `state.json -> waivers`: a waiver is not a pass.

## Known limits
- The demo corpus is the first 30 of 692 arXiv results (relevance order); the other 662 could not be enriched because the OpenAlex daily quota was exhausted. Get a free `OPENALEX_API_KEY`.
- Citation counts depend on OpenAlex coverage and lag for new preprints (hence the recency rule).
- Journal metrics (IF, APC) are not reliably retrievable; `12` marks anything unverified `UNKNOWN`. Several publisher sites return 403 or a bot challenge to automated fetching.
- Reading agents see text extracted from PDFs: tables and figures come out jumbled, so no table-derived number is used as a finding. The audit found about 18% of agent-written claims overstated what the text said; the audit and the human spot-check exist for that reason.
- No `.docx` is produced (no pandoc/python-docx assumed): tables and letters are Markdown + HTML.
- Matrix coding in the synthesis was done by one agent; a second coder is recommended.

## License
MIT - see [`LICENSE`](LICENSE).
