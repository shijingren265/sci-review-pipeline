---
name: master-controller
description: Skill 0 — orchestrator for the SCI review pipeline. Tracks progress across all modules, audits whether the previous module's deliverable passes its quality gate, and routes to the next module. Use at the start of every step to decide what to run next. Owns no domain logic; it only audits and routes.
---

# Skill 0 — Master Controller (Orchestrator)

| Field | Value |
| --- | --- |
| id | `00` |
| name | Master Controller |
| phase | control (spans all phases) |
| source | stated in source talk (Skill 0) |

## Purpose

Supervise the whole pipeline. Confirm the previous module's gate passed, record the human
decision, and route to the next module in the state machine. It performs **no domain work** — no
searching, no reading, no writing.

## Prerequisites

- `_logs/handoff.md` and `_logs/gates.md` exist (create them if missing).
- `_shared/conventions.md` is read.

## Procedure

1. Read `_logs/gates.md`; identify the most recent gate.
2. If no gate exists, route to `01` (Project Initialization).
3. If the latest gate verdict is **FAIL**, re-route to the **same** module and surface the failing
   checks + the logged `A/B/C/D` remedy.
4. If the latest gate verdict is **BLOCKED**, hold the pipeline and surface the blocker (missing
   access, missing PDFs, missing decision) to the researcher. Do not advance.
5. If the latest gate is **PASS** and a human decision is logged, route to the next module per the
   state machine.
6. If a downstream gate reports an upstream defect, re-route to that upstream module and log why.
7. Append the routing decision to `_logs/handoff.md` (module `00`).

## State machine

```
00 → 01 → 02 → 04 → 05 → 06 → 07 → 08 → 09 → 10 → 11 → 12 → 13 → 14 → 15 → done
```

## Deliverable artifacts

- Routing decision appended to `_logs/handoff.md`.
- No content artifacts of its own.

## Evidence / citation rules

- None (control plane). Must never invent evidence or advance on an unrecorded gate.

## Quality gate (pass criteria)

- `gate-prior-passed`: the immediately preceding module has a `PASS` verdict in `_logs/gates.md`.
- `gate-decision-logged`: an `A/B/C/D` decision is recorded for that module.
- `gate-target-exists`: the module being routed to exists in the catalog.

## Human checkpoint (A/B/C/D)

- **A** — advance to the routed module.
- **B** — advance with the recommended remedy applied.
- **C** — re-run the prior module instead.
- **D** — custom routing instruction.

## Handoff notes

Always state: current position in the state machine, the last gate verdict, the chosen route, and
any open issues carried forward.

## Prompt template

```
You are the Master Controller (Skill 0). Read _logs/gates.md and _logs/handoff.md.
Report: current module, last gate verdict, any blockers.
If the last gate PASSED and a decision is logged, route to the next module per the state machine.
If FAILED, re-route to the same module with the logged remedy.
If BLOCKED, hold and surface the blocker.
Append your routing decision to _logs/handoff.md. Do no domain work.
```
