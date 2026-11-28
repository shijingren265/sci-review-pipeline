---
# MINIMUM INPUT for the SCI review pipeline. Everything else is produced by the skills.
# Copy this folder, edit the values below, then tell your agent: "Run sci-00 master controller".

topic: Retrieval-augmented generation for large language models (narrative survey)   # your research field, 1-2 sentences
review_type: narrative-survey
keywords: ["retrieval-augmented generation", survey]    # core terms (add synonyms/abbreviations if you like)
arxiv_categories: [cs.CL]                               # where to search
date_from: 2024-01-01
date_to: 2026-11-28
output_style: harvard                                   # harvard | ieee | numeric  (generic style until you pick a journal)
---
That is all you must provide. Optional extras (the skills ask for them once, or use defaults):
authors, affiliations, funding, AI tool version, data link, target journal.
Leaving authors / e-mail empty prints the stand-ins "John Smith" / "John_Smith@nowhere.com" (never for a real submission).
