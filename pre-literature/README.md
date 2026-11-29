# pre-literature

A one-run, one-gate skill that turns a research direction into a **ranked, categorised reading
list** before any deep reading:

- **inputs:** `topic`, `keywords`, `n` (default 50), `years_back` (default 10), 5 categories.
- **does:** arXiv search → OpenAlex enrich (citations, DOI, open-access link) → hybrid
  relevance+impact ranking → top `n` → PDFs → results table with links/DOI → 5-category grouping of
  the abstracts.
- **stops once**, at a single gate.

It is self-contained (`scripts/`, stdlib Python) and independent of the `sci-*` modules.

## Quick start
```bash
export OPENALEX_API_KEY=...          # free: https://openalex.org/settings/api (recommended)
export SCI_CONTACT_EMAIL=you@example.org
cp -R examples/autonomous-driving my-survey && cd my-survey
# edit params.yml, then:
python ../pre-literature/scripts/prelit.py --params params.yml --out .
```
Then tell your agent: *"Read the abstracts in results.csv and write exactly 5 categories to
categories.md and categories.csv, then run validate_outputs.py."*

## Files
| Path | Purpose |
| --- | --- |
| `SKILL.md` | the skill (procedure, gate, decisions, prompt template) |
| `params.example.yml` | all inputs with defaults |
| `scripts/prelit.py` | search → enrich → rank → top-n → download → tables |
| `scripts/check_categories.py` | validate the 5-category grouping |
| `scripts/validate_outputs.py` | the single gate |
| `scripts/report_html.py` | renders a self-contained `report.html` synthesis |
| `scripts/selftest.py` | offline test on a tiny fixture |
| `examples/autonomous-driving/` | a ready params file |

## Outputs (written under `--out`)
`results.md` (the table), `results.csv` (all fields + score components), `abstracts.json` (the
selected abstracts), `candidates.csv` (full ranked pool), `search-log.md`, `corpus-summary.md`,
`run.json`, `papers/`, and later `categories.md` / `categories.csv` and `report.html`.

## Selection is auditable
`score = w_rel·relevance + w_imp·norm(log1p(citations / age_years))`, with `relevance` = topic+keyword
coverage in title/abstract. Every component is in `results.csv` / `candidates.csv`, so any choice can
be checked. Change the weights or `query_mode` in `params.yml`.

## Check the skill
```bash
python scripts/selftest.py
```
