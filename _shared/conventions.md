# Shared Conventions - SCI Review Pipeline (v2)

Single source of truth for every module. The README only summarizes; if the two disagree, this
file wins. Each `SKILL.md` embeds the short "Common protocol" below so it works standalone; the
detail lives here.

---

## 1. Project layout

Paths in every skill are **project-relative**. `<project>` is the folder the researcher is working in.

```
<project>/
  project.md                      01  topic, keywords, categories, dates, thresholds, tooling status, `front:` author-supplied facts
  search/
    queries.md                    02  concept table + query drafts + chosen query
    search-log.md                 02/03  append-only: date, database, exact query, hits (reproducibility)
    raw.json                      03  de-duplicated arXiv records (machine)
    results.csv                   03  ALL records: decision, reason, full authors, OpenAlex id
    results.md                    03  SELECTED records: Index | arXiv ID | Full title | Authors | Year | Citations
  literature/
    pdfs/                         03/07  <paper-id>.pdf (arXiv id; old-style '/' -> '_')
    paper-status.csv              03/07  one row per paper: OBTAINED | MISSING, source, sha256, pages
    gap-analysis.md               04
    benchmark/                    05  benchmark PDFs + deep-learning-report.md
    taxonomy.md                   06  screening flow, hierarchy, paper -> leaf mapping
    notes/<paper-id>.md           08  one structured note per paper
    evidence/                     08  evidence-matrix shards: <leaf>.csv (+ evidence-index.md)
    background.md                 08/11  BACKGROUND-class sources (see section 5)
  draft/
    outline.md                    09
    figures/<NN>_<slug>.<ext>     10  + <NN>_<slug>.provenance.md
    tables/                       10
    manuscript.md  (+ .html)      11  uses [@paper-id] placeholders; revisions manuscript.v2.md (state.json names the current one)
    references.md                 11  rendered from placeholders
    verification-checklist.md     11
  submission/
    journal-matrix.md             12
    style-gap-report.md           13
    permissions-checklist.md      14
    cover-letter.md (+ .html)     14
    submission-guide.md           14
    response-to-reviewers.round<N>.md   15
  _logs/
    state.json                    controller state (section 3)
    handoff.md                    append-only
    gates.md                      append-only
```

Language: converse in the researcher's language; write all manuscript-facing artifacts in English
unless `project.md` says otherwise.

## 2. Paper keys and traceability

- **Primary key = arXiv ID** (no version, e.g. `2306.13549`). Notes, evidence rows, figure sidecars
  and `[@2306.13549]` citations all use it.
- Secondary key: OpenAlex work id (in `results.csv`). Non-arXiv papers (added in `07`) use
  `doi-<doi with / replaced by _>` as their key.
- Zotero is **optional**: if the researcher uses it, export CSL-JSON/BibTeX and keep the same keys.
  Never require Zotero for a gate.

## 3. Controller state - `_logs/state.json`

```json
{
  "project": "<name>",
  "current_module": "03",
  "attempt": 1,
  "status": "IN_PROGRESS",
  "optional_modules": {"wos_pubmed": false},
  "artifacts": {"results": "search/results.md"},
  "updated": "2026-01-01T12:00:00Z"
}
```

`status` is one of `IN_PROGRESS | PASS | FAIL | BLOCKED | WAITING_EXTERNAL | DONE`.
Optional fields: `open_venue` (bool: true while no target venue is chosen; see Gates), `style` (`ieee` | `harvard` | `numeric` | a venue name: the citation/layout style the current manuscript is rendered in), `waivers` (list of strings: one per FAIL/BLOCKED gate the researcher ordered the pipeline to
continue past - a waiver is never a pass) and `awaiting` (what the researcher must do while `WAITING_EXTERNAL`).
`artifacts` maps a logical name to the **current** file (so versioning, section 6, never leaves
the pipeline pointing at a stale file). Update `state.json` on every module start and end.

## 4. Gates and handoffs

Gate record (append to `_logs/gates.md`; every check must be objectively evaluable):

```
gate: <module-id> attempt=<n> ts=<ISO-8601>
checks:
  - id: <kebab-id>
    criterion: <objective statement>
    result: PASS | FAIL
    evidence: <path or tool output>
verdict: PASS | FAIL | BLOCKED | OPEN_VENUE     # PASS only if every check is PASS
```

`result` may also be `N/A`: a check that **cannot be evaluated yet** (today only: it needs a target venue that the
researcher has not chosen). Rules for `N/A`: it needs a one-line reason; it is **never counted as PASS**; a gate whose
only non-PASS results are `N/A` has verdict `OPEN_VENUE`; the pipeline may continue past `OPEN_VENUE` but
`state.json` must carry `"open_venue": true`, and with that flag the project can reach neither `DONE` nor module `15`.
A check that *could* be run but was not is FAIL, not N/A.

Handoff block (append to `_logs/handoff.md`):

```
## <module-id> <name> | attempt <n> | <ISO-8601>
- Status: PASS | FAIL | BLOCKED
- Inputs: <paths>
- Artifacts: <paths>
- Gate: <verdict and failing check ids>
- Decision: <ACCEPT|RECOMMENDED|REGENERATE|CUSTOM> + selection + note
- Next: <module-id | hold | done>
- Open issues: <bullets>
```

Prefer mechanical checks: run `python tools/lint_project.py <project>` and cite its output as
evidence wherever it covers a check.

## 5. Evidence and citation rules

Two source classes. Every inline citation is `[@<paper-id>]`.

| Class | Meaning | Allowed uses |
| --- | --- | --- |
| `CORPUS` | Full text read in `08`; has a note in `literature/notes/` and rows in `literature/evidence/` | Any factual claim, table cell, figure |
| `BACKGROUND` | Quick-read source (textbook definition, benchmark review, standard, dataset paper) listed in `literature/background.md` with a one-line "what it supports" | Introduction context, definitions, method descriptions - **never** a comparative or quantitative claim about the surveyed literature |

Rules:
1. A citation to a key that is neither `CORPUS` nor `BACKGROUND` is `UNVERIFIED` and blocks `11`.
2. Every figure/table value that states a fact points to a paper key (and figure/table/page).
3. Never fabricate a reference, DOI, impact factor, APC, acceptance rate, or quote. If unknown write
   `UNKNOWN - needs verification` and add it to the verification checklist.
4. A citation count of `UNKNOWN` is **not** 0.
5. DOIs in `references.md` are checked against Crossref (`GET https://api.crossref.org/works/<doi>`)
   or OpenAlex; a DOI that does not resolve is flagged.
6. Reference style is applied last: draft with placeholders, render with `tools/render_manuscript.py`
   (`--style numeric|author-year`) or pandoc + the journal's CSL file in `13`/`14`.

## 6. Decision protocol (replaces the old A/B/C/D)

At the end of every module present a gate summary and ask for exactly one **decision verb**:

| Verb | Meaning | Controller route |
| --- | --- | --- |
| `ACCEPT` | Take the deliverable as is | Advance if verdict = PASS, else refuse and re-run |
| `RECOMMENDED` | Apply the module's recommended revision/option, re-check the gate | Re-run the same module once with the recommendation, then advance if PASS |
| `REGENERATE` | Redo with the alternate option the module lists | Same module, `attempt + 1` |
| `CUSTOM` | Researcher gives free-text instructions | Same module, `attempt + 1`, instruction logged |

Module-specific choices (a query draft, a topic angle, a target journal) are a separate
**selection** field, e.g. `selection: angle=balanced`, `selection: query=B`, `selection: journal=<name>`.
Record verb + selection + note in the handoff **before** routing.

Rules: a FAIL verdict never advances, regardless of verb. After **3 attempts** on one module the
controller sets `BLOCKED` and asks the researcher how to proceed. Returning to an upstream module
is always allowed: log the reason and which downstream artifacts become stale.

## 7. Versioning

Never overwrite a deliverable that a later module has already consumed. Write `<name>.v2.md` and
update `state.json -> artifacts` to point at it. Record the change in the handoff.

## 8. Legal and ethical sources rule

- PDFs only from: arXiv, publisher open-access pages, Unpaywall/OpenAlex open-access links,
  institutional access the researcher is logged into themselves, interlibrary loan, or files the
  researcher supplies. **Never** shadow libraries (Sci-Hub, Anna's Archive, LibGen, ...).
- Respect robots.txt and terms of service; rate-limit (arXiv: 1 request / 3 s); send a descriptive
  User-Agent (`SCI_CONTACT_EMAIL`).
- Never ask for, read, store, or transmit credentials, cookies or tokens. Institutional login
  steps are performed by the researcher in their own browser session.
- AI assistance must be disclosed where the target journal requires it (`14`).

## 9. Scaling

Designed for ~40 papers up to ~500. Above ~100 papers: process in batches of ~25, track progress in
`paper-status.csv`, and shard the evidence matrix by taxonomy leaf (`literature/evidence/<leaf>.csv`)
with `evidence-index.md` as the index. Every long-running module must be resumable from its files.

## 10. Environment

| Item | Setting |
| --- | --- |
| `OPENALEX_API_KEY` | Free key from openalex.org/settings/api. Strongly recommended; the keyless quota is small and shared per IP. |
| `SCI_CONTACT_EMAIL` | Sent in the User-Agent / OpenAlex `mailto` (polite pool). |
| Python 3.9+ | Standard library only. `pypdf` optional (exact page counts). |
| pandoc (optional) | Final `.docx` and CSL citation rendering. Not required: `render_manuscript.py` renders Markdown to HTML itself. |
| poppler (`pdftotext`, `pdfinfo`) | PDF text and page counts (`brew install poppler`); `pypdf` is the fallback. |
| WoS / PubMed | **Optional, off by default.** Enabled only if `project.md` says `wos_pubmed: true`; needs the researcher's own institutional login. Never blocks the arXiv path. |

Tool scripts: `arxiv_fetch.py`, `openalex_enrich.py`, `download_pdfs.py`, `pdf_to_text.py`, `find_quote.py`, `verify_evidence.py`,
`merge_notes.py`, `theme_coverage.py`, `make_numbers.py`, `make_figures.py`, `export_figures.py`, `render_manuscript.py`,
`check_ieee.py`, `check_harvard.py`, `front_matter.py`, `list_placeholders.py`, `lint_project.py`, `selftest.py`.
PDF text extraction needs `pdftotext` (poppler: `brew install poppler`) or `pypdf`.
Skills write them as `tools/<script>`; that directory is the sibling of `_shared/` - i.e.
`../tools/` from any skill folder (`install.sh` links `_shared/` and `tools/` next to the skills so
this holds after installation). Run them with the **project** folder as `<P>`; they never write
outside the paths given.

## 10b. Researcher-supplied facts (front matter)
Author names, affiliations, corresponding author and e-mail, ORCID, funding, conflicts of interest, prior presentation,
prior publication or concurrent submission, AI tool name and version, data repository and DOI, journal name, people to thank,
date: **one place only**, the `front:` block of `project.md`, managed by `tools/front_matter.py` (`--fields` lists them,
`--set key="value"` writes them, `--missing` lists required gaps). Asked **once, in module 01**. Documents write `{{p:key}}`;
`render_manuscript.py` replaces it with the value, or with a visible `[PLACEHOLDER: ... (set front.key in project.md)]` when empty;
an unknown field name is an error. An empty field never stops a module. An agent never invents a value, with one researcher-set exception:
stand-in defaults `authors = John Smith` and `corresponding_email = John_Smith@nowhere.com` (`corresponding_author` = first author) are printed
when those fields are empty. They are always reported as `DEFAULT IN USE` and block a real submission (`list_placeholders.py --strict`).

## 11. Common protocol (embedded in every SKILL.md)

1. Read `project.md`, `_logs/state.json` and the last blocks of `_logs/handoff.md`.
2. Confirm prerequisites exist as files. If not: stop, set `BLOCKED`, say what is missing.
3. Do only this module's work; write artifacts to the paths named here.
4. Append a gate record to `_logs/gates.md`, then a handoff block to `_logs/handoff.md`; update `state.json`.
5. Present the gate summary and ask for one decision verb (`ACCEPT | RECOMMENDED | REGENERATE | CUSTOM`).
   **Stop and wait.** Do not start the next module.
