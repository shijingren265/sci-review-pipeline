# Shared Conventions — SCI Review Pipeline

Cross-cutting rules every `SKILL.md` module must follow. Read this before executing any module.

---

## 1. Artifact naming

- Paths are **project-relative** and match the layout in `../README.md` §2.3.
- Deliverables are markdown unless a format is required (Word `.docx` for cover letter, manuscript
  export, and 三线表).
- Never overwrite a prior deliverable in place; write a new revision as `<name>.v2.md` and record
  the change in the handoff log.
- Figures go under `draft/figures/<NN>_<slug>.<ext>`; each has a sidecar
  `draft/figures/<NN>_<slug>.provenance.md` naming the source paper (Zotero key) and figure number.

---

## 2. Handoff-log entry (append to `_logs/handoff.md`)

```
## <module-id> — <name> — <ISO-8601 timestamp>
- Status: PASS | FAIL | BLOCKED
- Inputs consumed: <paths>
- Artifacts produced: <paths>
- Gate result: <rubric id> → <pass/fail + which checks>
- Human decision: <A|B|C|D + note>
- Next module: <module-id or "hold">
- Open issues: <bullets>
```

## 3. Gate record (append to `_logs/gates.md`)

```
gate: <phase>.<module>
checks:
  - id: <kebab-id>
    criterion: <objective, checkable statement>
    result: PASS | FAIL
    evidence: <path or artifact reference>
verdict: PASS  # only if all checks PASS
```

---

## 4. `A/B/C/D` decision protocol

At the end of every module, present exactly four options:
- **A** — accept as-is and advance.
- **B** — apply the recommended option/revision and advance.
- **C** — regenerate using the alternate listed option.
- **D** — custom instruction.

Record the chosen option in the handoff log **before** routing. Do not advance without a decision.

---

## 5. Evidence & citation rules (global)

- A citation may only reference a Zotero entry whose PDF was read in `08`. Otherwise it is
  `UNVERIFIED` and must be removed or substantiated.
- Every figure/table cell that states a fact must point to a Zotero key (and figure number for
  figures).
- Never fabricate a reference, DOI, impact factor, APC, or acceptance rate. If a value is unknown,
  write `UNKNOWN — needs verification` and add it to the verification checklist.

---

## 6. Gate discipline

- A module may advance only when its gate verdict is `PASS` **and** the human decision is logged.
- On `FAIL`: re-route to the same module with the chosen remedy.
- On `BLOCKED`: hold the pipeline and surface the blocker (missing access, missing PDFs, etc.).
- A downstream gate may send the controller back to an upstream module; log the reason.

---

## 7. Scaling

- Designed for a ~40–50 paper demonstration corpus; supports up to ~500 papers.
- Above ~100 papers, process literature in batches and keep the evidence matrix the single index
  across batches.

---

## 8. Environment

- Databases: Web of Science, PubMed — **institutional login required** for full text.
- Reference manager: Zotero (stable keys are the traceability backbone).
- Mac: browser `computer-use` may automate retrieval end-to-end.
- Windows: researcher manually exports WoS records and imports into Zotero.
