---
name: sci-01-project-initialization
description: First content step of the SCI review pipeline. Records the survey topic, keywords, arXiv categories, date range, venue tier and OpenAlex citation thresholds, and live-checks that arXiv and OpenAlex are reachable. WoS/PubMed institutional login is an optional add-on. Use when starting a new literature survey or review article project.
---

# 01 - Project Initialization (arXiv-first)

Shared rules: `../_shared/conventions.md` (read section 11, "Common protocol", first).

## Purpose
Fix the survey's frame and verify the tooling the next modules depend on: arXiv (search + PDFs) and
OpenAlex (citation counts). WoS/PubMed is opt-in.

## Prerequisites
None (this is the entry module). Researcher available to answer the brief.

## Minimum input
The researcher must give only: **topic** (research field), **keywords**, **arXiv categories**, **date range**, **output style**
(`harvard` | `ieee` | `numeric`: the generic style until a journal is chosen). `examples/minimal-input/project.md` is the template. If
`project.md` already has these, **confirm them in one line and do not re-ask**; ask only for what is missing. Record `output_style`
in `project.md` and `state.json -> style`. Everything else is optional or defaulted (OpenAlex rule 20 citations or 12 months;
WoS/PubMed off; author facts: asked once, stand-in defaults if skipped).

## Procedure
1. Ask for, and record, one or two sentences of **topic and scope**, plus the review type
   (narrative survey by default) and any exclusions.
2. Ask for **keywords**: core terms, synonyms, abbreviations, and terms to exclude.
3. Ask for **arXiv categories** (e.g. `cs.CL`, `cs.LG`) and the **date range**.
4. Ask for the **target venue tier** (e.g. Q1/Q2) and any named target journal (final choice is `12`).
5. Record the **OpenAlex candidate rule** (defaults shown, ask to confirm or change):
   `min_citations: 20`, `recent_months: 12` (a paper is kept if citations >= min OR it is newer than
   `recent_months`; unmatched papers have citations UNKNOWN, never 0).
6. **Live checks** (record result and timestamp):
   - arXiv: `python tools/arxiv_fetch.py --query 'all:test' --max 1 --out /tmp/_probe.json`
   - OpenAlex: `GET https://api.openalex.org/works/doi:10.48550/arXiv.1706.03762?select=cited_by_count`
   - Report whether `OPENALEX_API_KEY` and `SCI_CONTACT_EMAIL` are set. If no key, warn about the
     small shared quota and point to `https://openalex.org/settings/api` (the researcher creates it;
     never ask them to paste secrets into the chat - they export it in their shell).
7. Ask: "Also search Web of Science / PubMed?" Default **no**. If yes: record `wos_pubmed: true` and
   ask the researcher to log in to their institution in their own browser and confirm access to
   records/abstracts/full text. Never handle credentials. If they cannot confirm, set
   `wos_pubmed: false` and continue; this never blocks.
8. **Collect the front matter once, now, in one question** so no later module has to stop and ask. Run
   `python tools/front_matter.py --fields` to see the fields and ask the researcher for them together: author names,
   affiliations, corresponding author and e-mail, ORCID (optional), funding, conflicts of interest, prior presentation,
   prior publication / concurrent submission, AI tool name and version, data/code repository and DOI, journal name
   (empty is fine while no venue is chosen), people to thank (optional). Write the answers with
   `python tools/front_matter.py <P> --set key="value"` (after `--init`). **Rules:** use only the researcher's own
   words; never invent an author, funder, DOI or tool version. **One exception, set by the researcher:** if `authors` and
   `corresponding_email` are left empty the tools print the **stand-in defaults `John Smith` and `John_Smith@nowhere.com`**
   (`DEFAULTS` in `tools/front_matter.py`; `corresponding_author` falls back to the first listed author, but is never guessed from
   an ambiguous comma string). Tell the researcher this when asking, and say it is a stand-in, not a real person. Every tool then
   prints `DEFAULT IN USE`, and `python tools/list_placeholders.py <P> --strict` fails until real values replace them. Separate
   several authors with `;` or ` and `; "None" and "The authors received no specific funding."
   are valid answers when the researcher says so; if the researcher wants to answer later, leave the field empty and
   continue: nothing downstream stops, the manuscript shows a visible `[PLACEHOLDER: ... (set front.<key> in project.md)]`
   and `python tools/list_placeholders.py <P>` lists what is still owed.
9. Create the folder skeleton from conventions section 1, `_logs/state.json` if absent, and write
   `project.md` with a front-matter block:

```
---
topic: ...
review_type: narrative-survey
keywords: [...]
exclude_terms: [...]
arxiv_categories: [cs.CL, ...]
date_from: YYYY-MM-DD
date_to: YYYY-MM-DD
target_tier: Q1
target_journal: ""
output_style: harvard          # harvard | ieee | numeric
openalex_rule: {min_citations: 20, recent_months: 12}
wos_pubmed: false
language: en
checks: {arxiv: OK|FAIL, openalex: OK|FAIL, openalex_key: set|unset, checked: <ISO>}
front:                       # written by tools/front_matter.py; empty string = not answered yet
  authors: ""
  affiliations: ""
  corresponding_author: ""
  corresponding_email: ""
  orcid: ""
  funding: ""
  conflicts_of_interest: ""
  prior_presentation: ""
  prior_publication: ""
  ai_tool_version: ""
  data_url: ""
  journal_name: ""
  acknowledgments_extra: ""
  publication_dates: ""
  date: ""
---
```

## Deliverables
`project.md`, folder skeleton, `_logs/state.json`.

## Quality gate
- `topic-specific`: topic recorded and specific enough to write a query from.
- `keywords-complete`: core terms plus synonyms/abbreviations present.
- `categories-dates`: arXiv categories and date range recorded.
- `rule-recorded`: OpenAlex thresholds recorded (defaults accepted counts).
- `arxiv-reachable`: arXiv probe succeeded. `openalex-reachable`: OpenAlex probe succeeded.
  Either failing -> `BLOCKED` with the error shown.
- `front-matter-asked`: the front-matter question was put to the researcher (answers may be empty; asking is what is checked). Run `python tools/front_matter.py <P>`: it shows what is answered.
- `wos-optional`: if `wos_pubmed: true`, researcher confirmed access; otherwise not evaluated.

## Decisions
`ACCEPT` keep - `RECOMMENDED` apply suggested keyword/scope refinement - `REGENERATE` redo brief with
an alternate scope - `CUSTOM` correct any field.

## Handoff
Final topic, keywords, categories, dates, thresholds, tooling status, wos_pubmed flag.

## Prompt template
```
Run sci-01 (Project Initialization). Collect topic/scope, keywords+synonyms, arXiv categories,
date range, target tier, and the OpenAlex rule (default 20 citations OR 12 months). Live-check arXiv
and OpenAlex. Ask whether to include WoS/PubMed (default no; optional, never blocking). Ask the front-matter
fields once (author names, affiliations, corresponding author and e-mail, funding, conflicts of interest, prior publication,
AI tool version, data repository/DOI, journal name if known) and record them with tools/front_matter.py; never invent any. Write
project.md, create the folder skeleton and _logs, append gate+handoff, then ask for a decision verb.
```
