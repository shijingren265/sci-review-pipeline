#!/usr/bin/env python3
"""Mechanical checks for a sci-review-pipeline project. Stage-tolerant: a check whose input
files do not exist yet is reported as SKIP, not FAIL.

Usage: lint_project.py <project-dir> [--json]
Exit code: 0 = no FAIL, 1 = at least one FAIL.

Checks
  state-valid          _logs/state.json parses and has a legal status
  gates-wellformed     every gate block in _logs/gates.md has a verdict; verdict PASS => no FAIL check
  results-columns      search/results.md header is exactly: Index | arXiv ID | Full title | Authors | Year | Citations
  results-consistent   results.md rows == INCLUDE rows of results.csv (same ids, same order)
  results-unknown      no row shows Citations = 0 where results.csv says UNKNOWN
  pdfs-present         every INCLUDE paper has a valid-looking PDF (or is MISSING in paper-status.csv)
  notes-present        every KEPT paper (screening.csv; else every OBTAINED paper) has literature/notes/<id>.md
  read-depth           WARN if a note is not marked `read_depth: full` in its front matter
  evidence-verified    every evidence row's quote is verbatim in the PDF on the stated page (verify_evidence.py)
  citations-resolve    every [@key] in the outline and the CURRENT manuscript (state.json artifacts.manuscript) is CORPUS (has a note) or BACKGROUND
  references-match     references.md keys == cited keys
  figure-provenance    every draft/figures/* asset has a .provenance.md sidecar
  unverified-markers   manuscript has no UNVERIFIED markers (gate for module 11)
"""
import csv
import json
import os
import re
import sys

LEGAL_STATUS = {"IN_PROGRESS", "PASS", "FAIL", "BLOCKED", "WAITING_EXTERNAL", "DONE"}
HEADER = ["Index", "arXiv ID", "Full title", "Authors", "Year", "Citations"]
CITE = re.compile(r"\[@([^\]]+)\]")


def split_md_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [c.strip().replace("\\|", "|") for c in cells]


def read(p):
    return open(p, encoding="utf-8").read()


def cited_keys(text):
    keys = []
    for grp in CITE.findall(text):
        for k in re.split(r"[;,]\s*@?", grp):
            k = k.strip().lstrip("@")
            if k:
                keys.append(k)
    return keys


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(2)
    root = args[0]
    as_json = "--json" in sys.argv
    P = lambda *x: os.path.join(root, *x)  # noqa: E731
    out = []

    def rec(cid, res, msg=""):
        out.append((cid, res, msg))

    # state-valid
    if os.path.exists(P("_logs", "state.json")):
        try:
            st = json.load(open(P("_logs", "state.json")))
            okst = st.get("status") in LEGAL_STATUS
            msg = f"status={st.get('status')}"
            if st.get("open_venue") and (st.get("status") == "DONE" or st.get("current_module") == "15"):
                okst = False; msg += "; open_venue is true: the project cannot be DONE or in module 15"
            rec("state-valid", "PASS" if okst else "FAIL", msg + (f"; style={st['style']}" if st.get("style") else "") + ("; open_venue" if st.get("open_venue") else ""))
        except Exception as e:  # noqa: BLE001
            rec("state-valid", "FAIL", f"invalid JSON: {e}")
    else:
        rec("state-valid", "SKIP", "no _logs/state.json")

    # gates-wellformed
    if os.path.exists(P("_logs", "gates.md")):
        blocks = re.split(r"(?m)^gate:", read(P("_logs", "gates.md")))[1:]
        bad = []
        for b in blocks:
            name = b.strip().splitlines()[0][:40]
            v = re.search(r"(?m)^verdict:\s*(PASS|FAIL|BLOCKED|OPEN_VENUE)", b)
            if not v:
                bad.append(f"{name}: no verdict")
            elif v.group(1) == "PASS" and re.search(r"result:\s*(FAIL|N/A)", b):
                bad.append(f"{name}: PASS verdict with a FAIL or N/A check")
            elif v.group(1) == "OPEN_VENUE":
                if re.search(r"result:\s*FAIL", b):
                    bad.append(f"{name}: OPEN_VENUE verdict but a check is FAIL (use FAIL)")
                if not re.search(r"result:\s*N/A", b):
                    bad.append(f"{name}: OPEN_VENUE verdict without any N/A check")
                for na in re.finditer(r"result:\s*N/A\s*\n\s*evidence:\s*(.*)", b):
                    if len(na.group(1).strip()) < 8:
                        bad.append(f"{name}: N/A check without a reason")
        rec("gates-wellformed", "FAIL" if bad else "PASS", "; ".join(bad) or f"{len(blocks)} gate(s)")
    else:
        rec("gates-wellformed", "SKIP", "no gates.md")

    # results table
    inc = []
    if os.path.exists(P("search", "results.md")):
        lines = [ln for ln in read(P("search", "results.md")).splitlines() if ln.startswith("|")]
        hdr = split_md_row(lines[0]) if lines else []
        rec("results-columns", "PASS" if hdr == HEADER else "FAIL", f"header={hdr}")
        md_rows = [split_md_row(ln) for ln in lines[2:]]
        if os.path.exists(P("search", "results.csv")):
            csv_rows = list(csv.DictReader(open(P("search", "results.csv"), encoding="utf-8")))
            inc = [r for r in csv_rows if r["decision"] == "INCLUDE"]
            same = [r[1] for r in md_rows] == [r["arxiv_id"] for r in inc]
            rec("results-consistent", "PASS" if same else "FAIL",
                f"md rows={len(md_rows)}, csv INCLUDE={len(inc)}")
            unk = {r["arxiv_id"] for r in csv_rows if r["citations"] == "UNKNOWN"}
            wrong = [r[1] for r in md_rows if r[1] in unk and r[5] != "UNKNOWN"]
            rec("results-unknown", "FAIL" if wrong else "PASS", f"UNKNOWN shown as number: {wrong}" if wrong else "")
        else:
            rec("results-consistent", "FAIL", "results.md exists but results.csv missing")
    else:
        for c in ("results-columns", "results-consistent", "results-unknown"):
            rec(c, "SKIP", "no search/results.md")

    # pdfs
    pdf_dir = P("literature", "pdfs")
    status = {}
    if os.path.exists(P("literature", "paper-status.csv")):
        status = {r["paper_id"]: r for r in csv.DictReader(open(P("literature", "paper-status.csv"), encoding="utf-8"))}
    if inc and os.path.isdir(pdf_dir):
        missing = []
        for r in inc:
            aid = r["arxiv_id"]
            f = os.path.join(pdf_dir, aid.replace("/", "_") + ".pdf")
            ok = os.path.exists(f) and os.path.getsize(f) > 10_000 and open(f, "rb").read(4) == b"%PDF"
            if not ok and status.get(aid, {}).get("status") != "MISSING":
                missing.append(aid)
        rec("pdfs-present", "FAIL" if missing else "PASS",
            f"no PDF and not marked MISSING: {missing[:8]}" if missing else f"{len(inc)} paper(s) checked")
    else:
        rec("pdfs-present", "SKIP", "no INCLUDE rows or no literature/pdfs")

    # notes (required only for KEPT papers when screening.csv exists, else for all OBTAINED)
    notes_dir = P("literature", "notes")
    notes = set()
    if os.path.isdir(notes_dir):
        notes = {f[:-3] for f in os.listdir(notes_dir) if f.endswith(".md")}
        obtained = [k for k, v in status.items() if v["status"] == "OBTAINED"]
        if os.path.exists(P("literature", "screening.csv")):
            kept = {r["paper_id"] for r in csv.DictReader(open(P("literature", "screening.csv"), encoding="utf-8"))
                    if r["decision"] == "KEEP"}
            obtained = [k for k in obtained if k in kept]
        miss = [k for k in obtained if k.replace("/", "_") not in notes and k not in notes]
        rec("notes-present", "FAIL" if miss else "PASS", f"no note: {miss[:8]}" if miss else f"{len(notes)} note(s)")
        partial = []
        for k in notes:
            head = read(os.path.join(notes_dir, k + ".md"))[:600]
            m = re.search(r"(?m)^read_depth:\s*(.+)$", head)
            if not m or not m.group(1).strip().lower().startswith("full"):
                partial.append(k)
        rec("read-depth", "WARN" if partial else "PASS",
            f"{len(partial)} note(s) not marked read_depth: full" if partial else "all notes marked full read")
    else:
        rec("notes-present", "SKIP", "literature/notes not started")
        rec("read-depth", "SKIP", "literature/notes not started")

    # evidence rows verified against PDFs
    if os.path.isdir(P("literature", "evidence")) and any(
            f.endswith(".csv") for f in os.listdir(P("literature", "evidence"))):
        import subprocess
        v = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_evidence.py"), root],
                           capture_output=True, text=True)
        last = (v.stdout.strip().splitlines() or ["no output"])[-1]
        rec("evidence-verified", "PASS" if v.returncode == 0 else "FAIL", last)
    else:
        rec("evidence-verified", "SKIP", "no evidence shards")

    # background keys
    bg = set()
    if os.path.exists(P("literature", "background.md")):
        bg = set(CITE.findall(read(P("literature", "background.md")))) | set(
            re.findall(r"(?m)^\s*[-*|]\s*`?([A-Za-z0-9_.\-]+)`?\s*[|:]", read(P("literature", "background.md"))))
        bg |= {k for k in re.findall(r"@([A-Za-z0-9_.\-]+)", read(P("literature", "background.md")))}

    # citations in draft: use the CURRENT manuscript/references named in state.json artifacts
    # (conventions section 7: versioned files; the pipeline must never lint a stale file)
    cur = {}
    try:
        cur = json.load(open(P("_logs", "state.json"))).get("artifacts", {})
    except Exception:  # noqa: BLE001
        pass
    ms_rel = cur.get("manuscript", "draft/manuscript.md")
    refs_rel = cur.get("references", "draft/references.md")
    cited = []
    if os.path.exists(P("draft", "outline.md")):
        cited += cited_keys(read(P("draft", "outline.md")))
    if os.path.exists(P(ms_rel)):
        cited += cited_keys(read(P(ms_rel)))
    if cited:
        unresolved = sorted({k for k in cited if k.replace("/", "_") not in notes and k not in notes and k not in bg})
        rec("citations-resolve", "FAIL" if unresolved else "PASS",
            f"UNVERIFIED keys: {unresolved[:10]}" if unresolved else f"{len(set(cited))} distinct key(s)")
        if os.path.exists(P(refs_rel)):
            ref_keys = set(re.findall(r"@([A-Za-z0-9_.\-/]+)", read(P(refs_rel))))
            cited_ms = set(cited_keys(read(P(ms_rel)))) if os.path.exists(P(ms_rel)) else set(cited)
            diff = sorted(cited_ms ^ ref_keys)
            rec("references-match", "FAIL" if diff else "PASS", f"mismatch: {diff[:10]}" if diff else "")
        else:
            rec("references-match", "SKIP", "no references.md yet")
    else:
        rec("citations-resolve", "SKIP", "no citations in draft yet")
        rec("references-match", "SKIP", "no citations in draft yet")

    # figure provenance
    fig_dir = P("draft", "figures")
    if os.path.isdir(fig_dir):
        files = [f for f in os.listdir(fig_dir) if os.path.isfile(os.path.join(fig_dir, f))]   # not sub-folders (export/)
        assets = [f for f in files if not f.endswith(".provenance.md")]
        miss = [f for f in assets if os.path.splitext(f)[0] + ".provenance.md" not in files]
        # exported rasters/PDFs in export/ are derived from a source figure: each must trace to one that has a sidecar
        exp = os.path.join(fig_dir, "export")
        orphan = []
        if os.path.isdir(exp):
            for f in os.listdir(exp):
                if f.endswith((".png", ".tif", ".jpg", ".pdf")):
                    base = re.sub(r"_[\d.]+mm$", "", os.path.splitext(f)[0])
                    if base + ".provenance.md" not in files:
                        orphan.append(f)
        bad = miss + orphan
        rec("figure-provenance", "FAIL" if bad else "PASS",
            f"no sidecar: {bad}" if bad else f"{len(assets)} figure(s), exports traced to a sidecar")
    else:
        rec("figure-provenance", "SKIP", "no draft/figures")

    if os.path.exists(P(ms_rel)):
        n = read(P(ms_rel)).count("UNVERIFIED")
        rec("unverified-markers", "FAIL" if n else "PASS", f"{n} UNVERIFIED marker(s)" if n else "")
    else:
        rec("unverified-markers", "SKIP", "no manuscript yet")

    if as_json:
        print(json.dumps([{"check": c, "result": r, "detail": m} for c, r, m in out], indent=1))
    else:
        for c, r, m in out:
            print(f"{r:5} {c:20} {m}")
    sys.exit(1 if any(r == "FAIL" for _, r, _ in out) else 0)


if __name__ == "__main__":
    main()
