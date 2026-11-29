---
name: pre-literature
description: One-run pre-literature step. Given a research direction (topic), facet keywords, n (default 50) and years_back (default 10), it searches arXiv, enriches with OpenAlex (citation counts, DOI, open-access link), ranks papers by hybrid relevance + age-normalised impact, selects the top n, downloads the PDFs, writes a linkable results table, and groups the n abstracts into exactly 5 categories. Use when starting a literature survey and you want a trustworthy, ranked, categorised reading list before deep reading.
---

# pre-literature

A self-contained skill: **one run, one gate**. It does not chain the older `sci-*` modules and needs
none of them. Only arXiv and OpenAlex are used.

## Inputs - `params.yml`
```yaml
topic: Autonomous Driving
topic_synonyms: []    # optional; alternate phrasings of the topic (e.g. [large language model, LLM])
keywords: [simulation, driver behavior, heterogeneity, mode]
n: 50                 # papers to select (default 50)
years_back: 10        # window: today - 10 years (default 10)
n_categories: 5       # fixed
arxiv_categories: []  # optional; empty = no category filter
exclude_terms: []     # optional
query_mode: focused   # focused (topic AND any keyword) | broad | strict
weights: {relevance: 0.5, impact: 0.5}
```
Only `topic` and `keywords` are required; everything else has the default shown. When the topic is a concept
rather than a verbatim abstract phrase (e.g. "LLM development", or a model name such as "Gemini"), set
`topic_synonyms` so the query becomes `(topic OR synonym ...) AND (keywords)`.

## Run
1. Confirm the params (do not re-ask what the file already says).
2. Deterministic pass:
   ```
   python scripts/prelit.py --params params.yml --out <project>
   ```
   It builds `abs:"<topic>" AND (abs:"kw1" OR abs:"kw2" ...)`, searches arXiv inside the window
   (pool = `min(n*10, 1000)`), enriches with OpenAlex, scores each record
   `score = w_rel*relevance + w_imp*norm(log1p(citations / age_years))`, keeps the top `n`,
   downloads PDFs to `papers/`, and writes `results.md`, `results.csv`, `candidates.csv`,
   `search-log.md`, `corpus-summary.md`, `run.json`.
   (Set `OPENALEX_API_KEY` for the full quota; the tool stops with a clear message on HTTP 429.)
3. **Categorise** (agent step): read the `n` abstracts in `abstracts.json` and write **exactly 5**
   categories to `categories.md` and `categories.csv` (`arxiv_id,category,confidence`):
   ```
   ## <Name>
   Definition: <one line>
   Members: <count>  (indices ...)
   Synthesis: <as detailed as the abstracts support: what unites them, how they differ, the open thread>
   Exemplars: <1-2 arXiv ids>
   ```
   Every selected paper is assigned exactly once; counts sum to `n`.
4. Validate, then render the HTML synthesis report:
   ```
   python scripts/validate_outputs.py --out <project> --params params.yml
   python scripts/report_html.py --out <project> --title "<topic> - pre-literature synthesis"
   ```
   `report.html` is one self-contained file: summary cards, year histogram, the 5 category sections
   with their synthesis, and the full ranked table with links.
5. Stop for one decision.

## Output table (`results.md`) - exact columns
`| Index | arXiv ID | Full title | Authors | Year | Citations | PDF link | DOI | DOI/publisher link |`
- Authors = first author + "et al."; PDF link = `https://arxiv.org/pdf/<id>`.
- DOI and publisher link are filled only when a version of record exists; otherwise `—`.
- Citations come from OpenAlex and are dated; `UNKNOWN` means no match and is never shown as `0`.

## The single gate (`validate_outputs.py`)
`params-valid · window-applied · n-selected (or shortfall recorded) · columns-exact · links-present ·
citations-honest · pdfs-valid · categories-5 · summary-present`. Exit 0 only if all pass.

## Decisions
`ACCEPT` keep - `RECOMMENDED` apply the suggested tweak (e.g. loosen `query_mode`, change `n`) and
re-run - `REGENERATE` re-run with a different topic/keywords - `CUSTOM` researcher instructions.

## Rules
- Only arXiv's PDF endpoint and the OpenAlex API. No shadow libraries, no credentials handled.
- Never invent a citation count or a DOI. `UNKNOWN` is not `0`.
- Selection is auditable: `candidates.csv` lists the whole ranked pool with scores and the reason.

## Prompt template
```
Run the pre-literature skill. Read params.yml (topic, keywords, n, years_back, n_categories).
Run scripts/prelit.py --params params.yml --out <project>. Then read the selected abstracts in
results.csv and write exactly 5 categories to categories.md and categories.csv (name, definition,
members, a detailed synthesis from the abstracts, 1-2 exemplars each). Run
scripts/validate_outputs.py and show me results.md and the gate, then wait for my decision.
```
