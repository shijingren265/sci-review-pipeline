# Retrospective — building and running the SCI review pipeline

_Scope: this thread only. Covers the rewrite of `sci-review-pipeline` into skills `sci-00..15` + `tools/`, the end-to-end run on
`examples/llm-survey-demo` (23 surveys, 1,748 evidence rows), the publish refactor, the push (commit `57950df`), and making the
repo private. Written 2026-11-28._

## What the run produced (baseline)

| Item | Value |
|---|---|
| Skills | 16 (`sci-00-master-controller` … `sci-15-reviewer-response`), one shared rules file |
| Tools | ~20 stdlib-Python scripts, each with `--help` and a selftest |
| Corpus | 692 arXiv hits → 30 screened → 24 selected → **23 read in full** |
| Evidence | **1,748 verbatim rows**, all re-verified offline |
| Audit | 100-row sample → **18 partly-overstated claims, 21 rows corrected**; one flagged reader error → full 67-row re-audit, **13 more corrected** |
| Manuscript | `manuscript.v5.md` → Harvard 13 pp, IEEE 8 pp (PDF) |
| Self-check | `selftest.py`: 88 → **95 checks**, 0 fail (offline and on a fresh clone) |
| Published | `examples/minimal-input/` only, 0.27 MB |

---

## Good — what worked and should be kept

1. **One source of truth.** `_shared/conventions.md` held layout, gates, decisions, front-matter and tool rules. Every skill pointed
   at it, so 16 skills did not drift apart. Cheapest, highest-leverage decision of the whole build.

2. **Gates as data, not prose.** `PASS | FAIL | SKIP | N/A | WARN` with the rule "PASS may not contain a FAIL or N/A", plus the separate
   `OPEN_VENUE` verdict, removed the dishonest "PASS with a caveat" pattern. `lint_project.py` + negative tests enforced it
   (open_venue+DONE, PASS-with-N/A, OPEN_VENUE-without-N/A, N/A-without-reason — all rejected).

3. **Numbers and identities are never typed.** `{{n:key}}` is computed into `synthesis/numbers.json`; `{{p:key}}` comes from the
   `front:` block. Unknown key → build fails. A typo cannot become a fabricated statistic.

4. **Verbatim evidence, machine-checked.** Every claim carries paper + page + sentence; `verify_evidence.py` re-reads the PDF. 1,748
   rows verified means the manuscript's claims are traceable to a location a human can open.

5. **Human spot-check was the best bug-finder.** One ERROR mark on row 2 (`2508.15361` p16) led to a full re-audit of that survey and
   13 corrections a sampling audit would have missed. Cheap for the researcher, expensive for the agent.

6. **selftest as an executable spec.** Offline replay (regenerate numbers, render both styles, re-verify all rows, byte-identical
   figures/tables) proved the flow is *defined*, not just described — and could run without the network.

7. **Fail fast on rate limits.** Once OpenAlex returned `Retry-After` in hours, the tool aborted instead of sleeping. Silent retry
   loops are worse than a clear failure.

8. **Decision protocol that matches how a researcher works.** `ACCEPT | RECOMMENDED | REGENERATE | CUSTOM`, one decision recorded per
   stop in `state.json`. No open-ended "does this look OK?".

9. **Publish discipline (after a false start).** Shipping only `examples/minimal-input/` and gitignoring the full run is right: the
   demo is large and contains extracted third-party text.

---

## Bad — what hurt, and the root cause

| Problem | Root cause | Cost |
|---|---|---|
| Wrong OpenAlex citation counts, stale `enriched.csv` | matched works by search, not by `ids.arxiv` / locations | counts used downstream before caught |
| Keyless quota exhausted; full 692-hit enrichment never finished | no key, no `Retry-After` handling at first | retries wasted, half-done artifact |
| Reading protocol shipped with absolute `/Users/<me>/...` paths | written as a local runbook, then reused verbatim | would leak environment on publish; caught only by pre-commit scan |
| Demo directory nearly published (PDFs, extracted text, audits) | publish scope never decided up front | late gitignore + restructure |
| Reader error (PATHSEEKER row) reached the evidence set | single-pass read, no per-claim confidence | needed a full re-audit |
| Stand-in identity risk (`John Smith`) | empty field defaulted silently | visible today, but one flag away from a real manuscript |
| PAT pasted in plaintext chat, used twice, not revoked | convenience over process | token exposure; still outstanding |
| Commits authored `placeholder <placeholder>` | no git identity configured | cosmetic but unprofessional history |
| PDF is an HTML approximation of IEEE/Harvard | no Word/LaTeX engine available | venue Word templates not met |
| arXiv-vs-version-of-record left unresolved | citation policy not decided in module 01 | 3 DOIs verified but unused |
| Module 01 had too many optional knobs | WoS/PubMed optional, style target, etc. | decision fatigue |

---

## Ideas to improve the current skills

### High value, small change

1. **`tools/prepublish_scan.py` + pre-push hook.** Scan tracked/staged files for absolute paths, secret patterns (`ghp_`, `github_pat_`,
   `sk-`, `AKIA`, `BEGIN … PRIVATE KEY`, `Bearer …`), emails, files > 1 MB, and known third-party PDFs. `--fix-paths` rewrites
   `/Users/<me>/<repo>` to a placeholder. Wire it into `sci-14` and `.git/hooks/pre-push`. (This thread's only near-leak would have been
   caught automatically.)
2. **`tools/versions.py` — cite policy made explicit.** Query Crossref/OpenAlex for a version of record, propose the citation form, and
   diff title/authors. Add `citation_policy: arxiv | vor | both` to `front:`. Resolves the 3 pending DOIs mechanically.
3. **Identity mode must be chosen, not defaulted.** Add `identity_mode: real | standin` to `front:`. `submission/` export and gate 14
   **refuse** while any `DEFAULT IN USE` remains. Keep the friendly `John Smith` default for examples, but make it unshippable.
4. **Gate records as validated JSON.** `tools/gate.py` writing `_logs/gates.json` (result enum, per-check `N/A` reasons, artifact links),
   with `gates.md` rendered from it. Stops hand-written gate blocks from drifting.

### Medium

5. **Robust enrichment.** Batch/cache `openalex_enrich.py` per identifier (JSONL cache keyed by arXiv id/DOI), record `retrieved_at` and
   source (arXiv vs VoR) next to each count, and make re-runs deterministic. Then the 692-hit pass is resumable.
6. **Audit tooling.** `tools/sample_audit.py` — stratified sample by survey × claim type, emit a reviewer CSV; `tools/apply_audit.py` —
   apply corrections as diffs. Turns the 100-row audit from bespoke work into a repeatable step.
7. **Claim typing.** Tag each evidence row `finding | number | limitation | definition | claim-about-others`. Audits can then weight
   "claim-about-others" (where overstatement lives) instead of sampling uniformly.
8. **OCR / scanned-PDF path.** `pdf_to_text.py` should detect image-only PDFs and route to OCR, and `find_quote.py` should say "page not
   searchable" rather than fail silently.
9. **Determinism manifest.** Inputs→outputs checksums in `synthesis/manifest.json`; extend `selftest.py` to run every transform twice in
   clean temp dirs and diff hashes (figures/tables/numbers already pass byte-identical — codify it).
10. **`tools/journal_probe.py`.** On a chosen venue, pull scope/format signals and draft the 12→14 changes (word limit, reference style,
    template) instead of hand-filling `style-gap-report.md`.

### Larger / optional

11. **Real `.docx` (and LaTeX) export.** A minimal OOXML writer (stdlib `zipfile` + XML) for Word-template venues, or optional `pandoc`.
    Today's PDF is honest about being an HTML render; venues that demand a Word template cannot be served.
12. **Golden fixtures.** Commit 3 tiny CC/public-domain papers as test fixtures so evidence + render + audit run fully offline in CI,
    independent of arXiv.
13. **Run journal.** Log each tool invocation (timestamp, args, duration, bytes) to `_logs/run.jsonl` for reproducibility and to spot the
    slow steps.
14. **Module 01 simplification.** One `profile` block, one confirmation screen, `--yes-defaults` fast path; move WoS/PubMed and style
    target behind "advanced".

---

## Process lessons (non-code)

- **Decide publish scope on day one** (what ships vs what stays local). It shaped `.gitignore`, the example layout, and the path
  sanitisation — all done late.
- **A secret pasted in chat is spent.** The correct pattern (env-var `GIT_ASKPASS`, value never in URL/config/history) was used, but the
  value was already exposed; it must be revoked regardless of a clean push. Prefer a short-lived, minimal-scope token set locally.
- **Human spot-checks beat uniform sampling** for finding the one deep error; budget for "one flagged row → full re-audit of that source".
- **Make the dishonest state impossible**, not merely discouraged (PASS-with-N/A, shippable stand-ins). Lint + negative tests are the
  enforcement; prose is not.
- **Leave venue-dependent work as `N/A`/`OPEN_VENUE`,** never as a fake `PASS` — the pipeline stayed honest about what it cannot know.

## Prioritised backlog

1. `prepublish_scan.py` + pre-push hook
2. `identity_mode` gating submission export + gate 14
3. `versions.py` + `citation_policy`
4. `gate.py` (JSON gate records)
5. Resumable `openalex_enrich.py` (per-id cache, provenance, `retrieved_at`)
6. `sample_audit.py` / `apply_audit.py` + claim typing
7. Determinism manifest + CI offline fixtures
8. `.docx`/LaTeX export
9. Module 01 simplification + `journal_probe.py`
