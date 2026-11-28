---
name: sci-00-master-controller
description: Orchestrator for the SCI review pipeline. Reads the project state, audits the last gate, and routes to the next module (or back, or holds). Use at the start of every step and whenever the user asks "what's next" in an SCI/arXiv survey-writing project. Does no domain work.
---

# 00 - Master Controller

Owns no domain logic: it audits and routes. Rules and schemas: `../_shared/conventions.md`.

## Inputs
`_logs/state.json`, `_logs/gates.md`, `_logs/handoff.md` (create the `_logs/` files if missing).

## Module order
```
01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 07 -> 08 -> 09 -> 10 -> 11 -> 12 -> 13 -> 14 -> (WAITING_EXTERNAL) -> 15 -> done
```
Folders: `sci-01-project-initialization`, `sci-02-search-query-generator`,
`sci-03-search-enrich-select`, `sci-04-topic-selection-gap`, `sci-05-benchmark-review-library`,
`sci-06-literature-filtering-taxonomy`, `sci-07-pdf-acquisition`, `sci-08-deep-reading-evidence-notes`,
`sci-09-outline-framework`, `sci-10-figures-tables-draft`, `sci-11-section-by-section-drafting`,
`sci-12-journal-selection`, `sci-13-journal-style-alignment`, `sci-14-permissions-coverletter-submission`,
`sci-15-reviewer-response`.

## Procedure
1. No `state.json` and no project folder structure: create `_logs/` + `state.json`
   (`current_module: "01"`, `status: IN_PROGRESS`, `attempt: 1`) and route to `01`.
   (`01` has no prerequisite gate; this removes the old circular dependency.)
2. Read the last gate for `current_module` and the last handoff Decision.
3. Route with this table (first matching row wins):

| Condition | Action |
| --- | --- |
| No gate record for current module yet | Route to current module (it has not finished) |
| Verdict `BLOCKED` | Hold. State the blocker and what the researcher must do. |
| Verdict `FAIL` | Same module, `attempt + 1`, show failing check ids. Never advance. |
| `attempt` would exceed 3 | Set `BLOCKED`; ask the researcher how to proceed. |
| Verdict `PASS`, no Decision logged | Hold. Ask for a decision verb. |
| `PASS` + `ACCEPT` | Advance to next module. A decision the agent assumed (e.g. in an unattended demo run) must be logged as `ASSUMED BY AGENT` and is not a researcher decision. |
| `PASS` + `RECOMMENDED` | Same module once more with the recommendation applied; advance only if PASS again. |
| `PASS` + `REGENERATE` or `CUSTOM` | Same module, `attempt + 1`. |
| Module is `14` and `PASS` + `ACCEPT` | Set `WAITING_EXTERNAL` ("awaiting reviewer comments"). Resume at `15` when comments exist. |
| A downstream gate reports an upstream defect | Route to that upstream module; list downstream artifacts now stale; log why. |

3b. **Preflight, every time you route into 11-14:** run `python tools/front_matter.py <project> --missing`. If fields are
   missing, say so **once**, list them with what to give, and ask whether to supply them now; either answer is fine. If the
   researcher defers, continue: the missing fields are not a blocker for 11-13 (they render as visible placeholders) and make
   the 14 gate FAIL with the exact list. Never invent a value to avoid the question. The only values the tools may print without an answer are the researcher's own stand-in
   defaults (author `John Smith`, e-mail `John_Smith@nowhere.com`); `front_matter.py` shows them as `DEFAULT`, never as `OK`.
4. Run `python tools/lint_project.py <project>` and include any FAIL lines in the report.
   **Waivers:** if the researcher explicitly orders the pipeline to continue past a FAIL or BLOCKED gate, record a
   line in `state.json -> waivers` naming the module, the failing checks and the instruction, and log the
   decision as `CUSTOM`. A waiver is never a pass: every later artifact must carry the caveat, and
   `tools/selftest.py` fails if a FAIL gate has no waiver.
5. Update `state.json`; append a controller block (module `00`) to `handoff.md`.
6. Report: position in the module order, last verdict, chosen route, open issues. Ask the
   researcher to confirm, then tell them to run the routed skill.

## Quality gate
- `prior-gate-passed`: last gate for the previous module is PASS in `gates.md`.
- `decision-logged`: a decision verb is in the handoff for that module.
- `target-exists`: the routed module folder exists.
- `retry-cap`: attempt <= 3.

## Decisions
`ACCEPT` route as proposed - `RECOMMENDED` route + apply remedy - `REGENERATE` re-run prior module -
`CUSTOM` researcher-specified route.

## Prompt template
```
Run sci-00 (Master Controller) on this project. Read _logs/state.json, gates.md, handoff.md and run
tools/lint_project.py. Apply the routing table. Report position, last verdict, route, blockers.
Update state.json and handoff.md. Do no domain work. Wait for my decision.
```
