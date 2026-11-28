# Reading protocol (sci-08, full read)

You are a domain expert reading ONE paper completely, to support the review described in the project's
`literature/gap-analysis.md` (its chosen angle) and `literature/taxonomy.md` (where the paper sits). Work like a careful
human reviewer.

**Tertiary-study note (adapt the profile to the angle).** If the corpus is itself a set of surveys (a survey of surveys), the
"Survey profile" below is what matters: what the survey covers, how it is organized, how it was built, what it claims, what it
concedes. For a primary-literature review, replace the survey profile by: objective, method, data, key results with numbers,
limitations, relevance to the angle.

Project root: the researcher's project folder (`<P>`). Tools: the pipeline's `tools/` folder (`<T>`; installed next to the skills). Run them with `python3`.

## 1. Read everything in your assignment
- Source: `<P>/literature/text/<id>.paged.txt` - text of the PDF with `===== PDF PAGE n =====` markers. **Page numbers you cite are these PDF page indices.**
- Read **every page in your assigned range, in order, in chunks** (Read tool with offset/limit; ~400-600 lines per chunk). Do not sample, skip sections, or stop at the abstract. Skip only the bibliography itself (note the reference count if you can see it); DO read appendices that are inside your range.
- Text extraction is imperfect (figures/tables can be jumbled, two-column text may interleave in places). Treat numbers read out of tables as `confidence: low` unless the same number is stated in running text.
- You may use the PDF itself (`<P>/literature/pdfs/<id>.pdf`) only through the text file. Use **no outside knowledge** about the paper; everything you write must come from the text you read, or be explicitly labelled `AGENT ASSESSMENT`.

## 2. Output A - notes: `<P>/literature/notes/parts/<id>[.partN].md`
Exactly these sections (Markdown). If something is not stated in the paper write `NOT STATED`, never guess.
```
---
paper_id: <id>
part: <all | N of M, pages a-b>
read_pages: <a-b>            # the range you actually read
read_depth: full             # write "full" ONLY if you read every page of your range; otherwise state the truth
---
## 1. Bibliographic and positioning
(title, authors' affiliations if on p1, venue/template if stated, date/version, one-paragraph statement of aim)
## 2. Survey profile   (one line each; quote or number from the paper; NOT STATED if absent)
- literature_cutoff: ...             # latest literature date or "papers up to <month year>" if stated/evident
- papers_reviewed: ...               # number stated (e.g. ">350 papers") with page
- search_method: ...                 # databases, queries, inclusion criteria, dates - or NOT STATED
- organizing_taxonomy: ...           # the axes/levels the survey uses to organize literature
- prior_survey_comparison: none|text|table (+ which surveys, what it says they omit)
- novelty_claims: ...                # exact claims of "first", "novel", "distinctive" with page
- own_experiments: yes|no (+ what)
- quantitative_synthesis: ...        # comparison tables of reported results, counts, statistics it produces
- companion_resources: ...           # GitHub list, website, updates promised
- reference_count: ...               # number if visible
- limitations_stated: ...            # author-stated limitations
## 3. Structure and content, section by section
For EVERY section and subsection (with PDF page range): what it argues/covers, the specific methods,
models, datasets, benchmarks, definitions, and numbers it names. Be specific (names, figures), not generic.
This is the main body of the note; for a 20-page paper expect 800-2000 words, for 50+ pages 2000-4000 words.
## 4. Figures and tables inventory
Each figure/table: number, PDF page, caption (short), what it shows/contains.
## 5. Datasets, benchmarks and quantitative results named
Bullet list: name -> what it is -> where (page). Numbers only if clearly stated; `confidence` noted.
## 6. Challenges, open problems and future directions (as the authors state them)
Numbered list with pages.
## 7. Cross-survey hooks
Topics where this survey touches other surveys' themes (e.g. trustworthiness, efficiency, evaluation,
multimodality, agents, domain/language), and any claim that other surveys have omitted something.
## 8. AGENT ASSESSMENT (clearly labelled as your judgment)
Strengths, weaknesses, internal inconsistencies, anything overclaimed relative to what the text supports,
currency (what is likely out of date and why you think so - only from evidence in the text), and how well
the search/selection method can be audited.
```

## 3. Output B - evidence rows: `<P>/literature/evidence/parts/<id>[.partN].csv`
CSV header exactly: `claim,value_or_detail,paper_id,page,locator,quote,confidence,leaf`
- Roughly **one row per page read, minimum 15, up to ~60**, spread across ALL sections you read (scope, taxonomy, definitions, methods, quantitative statements, findings, challenges, limitations, future directions) - not just the abstract.
- `claim`: a short factual statement of what the paper says (not your opinion). `value_or_detail`: the specific number/name/list.
- `page`: **PDF page index** where the quote appears (from the `===== PDF PAGE n =====` marker).
- `locator`: section number/title or Fig./Table number.
- `quote`: **verbatim**, <= 25 words, copied from the text (same wording; line breaks/hyphenation ignored). Never paraphrase inside quote. Choose a distinctive stretch so it is easy to match. Avoid quotes that span a page break, figure/table text, or equations.
- `confidence`: `high` (clear sentence in running text), `medium` (inferred from a heading/list), `low` (number from a table/figure extraction).
- `leaf`: use the leaf given in your assignment.
- Use proper CSV quoting (the Python `csv` module is safest: write the rows with a short script).
- Locate quotes with `python3 <T>/find_quote.py <P> <id> "<fragment>"` (prints PDF page + original text).

## 4. Mandatory verification before you finish
Run: `python3 <T>/verify_evidence.py <P> --dir literature/evidence/parts --only <id>`
Every row of YOUR file must say verified (OK). The `--only` filter shows other agents' rows too if the
same paper has other parts; ignore rows that are not yours but make sure yours are all OK. Fix each
failing row (wrong page, non-verbatim quote, too long) and re-run until your rows pass.

## 5. Honesty rules
- Do not claim a section was read if you did not. Do not invent numbers, names, citations, or page numbers.
- Distinguish what the survey *claims* from what the text actually *shows*. Flag overclaims in section 8.
- Do not edit any file other than your two output files.

## 6. Final message (keep under 200 words)
State: pages read, number of evidence rows (all verified: yes/no), the 3-5 most important facts about
this survey for a tertiary comparison (scope, organizing axes, search method, key claims, notable limits),
and any problems (extraction damage, unreadable parts).
