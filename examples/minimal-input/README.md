# Minimal input example

The only file you must write is `project.md` (5 lines of real content):

| Field | Meaning | Example |
|---|---|---|
| `topic` | your research field | Retrieval-augmented generation for large language models |
| `keywords` | search terms | `["retrieval-augmented generation", survey]` |
| `arxiv_categories` | where to search | `[cs.CL]` |
| `date_from`, `date_to` | time window | 2024-01-01 .. 2026-11-28 |
| `output_style` | how the paper is formatted until a journal is chosen | `harvard`, `ieee` or `numeric` |

## Run it
```bash
./install.sh opencode                  # or claude | codex | all   (once)
export OPENALEX_API_KEY=...            # free key, https://openalex.org/settings/api  (recommended)
export SCI_CONTACT_EMAIL=you@example.org
cp -R examples/minimal-input my-survey && cd my-survey
# tell your agent:  "Run sci-00 master controller on this folder"
```
The agent confirms these inputs (it does not re-ask what is already here), asks **once** for the author facts (or accepts
"use the defaults"), then walks 02 -> 14, stopping at each gate for one decision word:
`ACCEPT | RECOMMENDED | REGENERATE | CUSTOM`.

## What you get (only after the skills have run; nothing here is pre-made)
`search/results.md` (Index, arXiv ID, Full title, Authors, Year, Citations) and `literature/pdfs/`, a gap analysis, a taxonomy,
one note per paper with verified evidence rows, an outline, three figures, a manuscript in your `output_style`
(`draft/manuscript.*.pdf`), a cover letter, and `_logs/` with every gate decision.

## Check your setup
```bash
python tools/selftest.py               # offline: skills, tools, this example
python tools/selftest.py --online      # also probes arXiv / OpenAlex and runs your keywords on arXiv
```
