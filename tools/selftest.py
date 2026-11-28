#!/usr/bin/env python3
"""Self-test: is the pipeline defined consistently and does it run without error?

Usage: selftest.py [<project-dir>] [--online]
  <project-dir> default: examples/llm-survey-demo if it exists (a full local run, not published), otherwise only the
                A, B and M groups run (a fresh clone has just examples/minimal-input)
  group M (minimal input): the published example parses, has only the minimum fields, and a scratch copy can be taken
                through the offline set-up steps (front matter, state, lint); with --online its query runs on arXiv
  --online     also probe arXiv and OpenAlex (needs network; OpenAlex may report its quota)

Checks (each prints PASS / FAIL / SKIP; exit 1 if any FAIL):
  A. Definition   every skill folder has SKILL.md with name == folder, a description, a "Prompt template",
                  a "Quality gate" and a "Decisions" section; module ids 00-15 are all present;
                  every `tools/<script>.py` named in a skill or in README/conventions exists;
                  README module table and the controller's module list agree with the folders.
  B. Tools        every tools/*.py compiles and `--help`/no-arg usage runs without a traceback.
  C. Project      state.json is valid; the last gate's module matches state.current_module (or the
                  controller's WAITING state); every gate block is well-formed; every artifact path in
                  state.json exists; lint_project.py has no FAIL.
  D. Replay       copies the project to a temp dir and re-runs the OFFLINE steps (pdf text is reused):
                  theme_coverage.py, make_figures.py, verify_evidence.py, render_manuscript.py, lint;
                  then compares the regenerated figures/tables/theme file to the committed ones
                  (reproducibility). No network is used.
  E. Online       (--online) arXiv API probe and OpenAlex probe.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PY = sys.executable
results = []


def rec(group, name, ok, detail=""):
    res = "PASS" if ok is True else ("SKIP" if ok is None else "FAIL")
    results.append((group, name, res, detail))
    print(f"{res:4} [{group}] {name}" + (f" - {detail}" if detail else ""))


def run(cmd, cwd=None, timeout=300):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def section(text, title):
    m = re.search(r"(?ms)^## " + re.escape(title) + r".*?(?=^## |\Z)", text)
    return m.group(0) if m else ""


# ------------------------------------------------------------------ A. definition
def check_definition():
    skills = sorted(d for d in os.listdir(REPO) if re.match(r"sci-\d\d-", d) and os.path.isdir(os.path.join(REPO, d)))
    ids = [d[4:6] for d in skills]
    want = [f"{i:02d}" for i in range(16)]
    rec("A", "module ids 00-15 all present", ids == want, f"found {ids}" if ids != want else f"{len(ids)} skills")
    all_text = ""
    for d in skills:
        p = os.path.join(REPO, d, "SKILL.md")
        if not os.path.exists(p):
            rec("A", f"{d}: SKILL.md exists", False); continue
        t = open(p, encoding="utf-8").read()
        all_text += t
        fm = re.match(r"---\nname:\s*(\S+)\ndescription:\s*(.+?)\n---\n", t, re.S)
        rec("A", f"{d}: frontmatter name==folder and description", bool(fm) and fm.group(1) == d,
            "" if (fm and fm.group(1) == d) else "name/description missing or differs from folder")
        missing = [h for h in ("Prompt template", "Quality gate", "Decisions") if f"## {h}" not in t]
        rec("A", f"{d}: has Prompt template / Quality gate / Decisions", not missing, f"missing {missing}" if missing else "")
    docs = all_text + open(os.path.join(REPO, "README.md"), encoding="utf-8").read() + \
        open(os.path.join(REPO, "_shared", "conventions.md"), encoding="utf-8").read()
    named = sorted(set(re.findall(r"tools/([A-Za-z_]+\.py)", docs)))
    absent = [n for n in named if not os.path.exists(os.path.join(HERE, n))]
    rec("A", "every tools/<script>.py named in docs exists", not absent, f"missing {absent}" if absent else f"{len(named)} scripts named")
    controller = open(os.path.join(REPO, skills[0], "SKILL.md"), encoding="utf-8").read()
    miss_ctl = [d for d in skills[1:] if d not in controller]
    rec("A", "controller lists every module folder", not miss_ctl, f"missing {miss_ctl}" if miss_ctl else "")
    readme = open(os.path.join(REPO, "README.md"), encoding="utf-8").read()
    miss_rd = [d for d in skills if d not in readme]
    rec("A", "README module table lists every folder", not miss_rd, f"missing {miss_rd}" if miss_rd else "")
    sys.path.insert(0, HERE)
    import front_matter as FM
    used = set()
    for p2 in glob.glob(os.path.join(REPO, "examples", "*", "draft", "manuscript*.md")) + glob.glob(os.path.join(REPO, "examples", "*", "submission", "cover-letter*.md")):
        used |= set(re.findall(r"\{\{p:([A-Za-z0-9_]+)\}\}", open(p2, encoding="utf-8").read()))
    unk = sorted(used - set(FM.KEYS))
    rec("A", "every {{p:key}} used in the example documents is a defined front-matter field", not unk, f"unknown {unk}" if unk else f"{len(used)} fields used of {len(FM.KEYS)} defined")
    lack = [d for d in ("sci-00-master-controller", "sci-01-project-initialization", "sci-11-section-by-section-drafting", "sci-14-permissions-coverletter-submission")
            if "front_matter" not in open(os.path.join(REPO, d, "SKILL.md"), encoding="utf-8").read()]
    rec("A", "skills 00, 01, 11, 14 tell the agent how to handle front matter (tools/front_matter.py)", not lack, f"missing in {lack}" if lack else "")
    ex_proj = os.path.join(REPO, "examples", "llm-survey-demo", "project.md")
    if os.path.exists(ex_proj):
        fr = FM.read_front(os.path.dirname(ex_proj))
        rec("A", "example project.md has a front: block with every field", set(FM.KEYS) <= set(fr), f"absent {sorted(set(FM.KEYS) - set(fr))}" if not set(FM.KEYS) <= set(fr) else "")
    # skills must not reference removed ideas
    stale = [w for w in ("Zotero key", "A/B/C/D", "computer-use") if w in all_text]
    rec("A", "no stale concepts in skills (Zotero key, A/B/C/D, computer-use)", not stale, f"found {stale}" if stale else "")


# ------------------------------------------------------------------ B. tools
def check_tools():
    for p in sorted(glob.glob(os.path.join(HERE, "*.py"))):
        n = os.path.basename(p)
        if n in ("_common.py", "selftest.py"):
            r = run([PY, "-m", "py_compile", p]); rec("B", f"{n} compiles", r.returncode == 0, r.stderr.strip()[-120:]); continue
        r = run([PY, "-m", "py_compile", p])
        if r.returncode:
            rec("B", f"{n} compiles", False, r.stderr.strip()[-120:]); continue
        before = set(os.listdir(os.getcwd()))
        r = run([PY, p, "--help"], timeout=60)
        stray = sorted(set(os.listdir(os.getcwd())) - before)
        ok = "Traceback" not in (r.stderr + r.stdout) and not stray
        rec("B", f"{n} --help runs without traceback and creates no files", ok,
            (r.stderr.strip()[-150:] if "Traceback" in (r.stderr + r.stdout) else (f"created {stray}" if stray else "")))
    shutil.rmtree(os.path.join(HERE, "__pycache__"), ignore_errors=True)


# ------------------------------------------------------------------ C. project
def check_project(root):
    sp = os.path.join(root, "_logs", "state.json")
    if not os.path.exists(sp):
        rec("C", "project has _logs/state.json", False); return
    st = json.load(open(sp))
    legal = {"IN_PROGRESS", "PASS", "FAIL", "BLOCKED", "WAITING_EXTERNAL", "DONE"}
    rec("C", "state.json status legal", st.get("status") in legal, f"status={st.get('status')}")
    gp = os.path.join(root, "_logs", "gates.md")
    gtext = open(gp, encoding="utf-8").read() if os.path.exists(gp) else ""
    blocks = re.split(r"(?m)^gate:", gtext)[1:]
    bad = []
    for b in blocks:
        head = b.strip().splitlines()[0]
        v = re.search(r"(?m)^verdict:\s*(PASS|FAIL|BLOCKED|OPEN_VENUE)", b)
        if not v:
            bad.append(f"{head[:30]}: no verdict")
        elif v.group(1) == "PASS" and re.search(r"result:\s*(FAIL|N/A)", b):
            bad.append(f"{head[:30]}: PASS with a FAIL or N/A check")
        elif v.group(1) == "OPEN_VENUE" and (re.search(r"result:\s*FAIL", b) or not re.search(r"result:\s*N/A", b)):
            bad.append(f"{head[:30]}: OPEN_VENUE must have N/A checks and no FAIL")
        if not re.search(r"attempt=\d+", head):
            bad.append(f"{head[:30]}: no attempt")
    rec("C", "every gate block well-formed (verdict, attempt, no PASS-with-FAIL)", not bad, "; ".join(bad))
    mods = re.findall(r"(?m)^gate:\s*(\d\d)\b", gtext)
    last = mods[-1] if mods else None
    ok = (last == st.get("current_module")) or st.get("status") == "WAITING_EXTERNAL"
    rec("C", "last gate module matches state.current_module", ok, f"last gate {last}, state {st.get('current_module')}/{st.get('status')}")
    seen = []
    for m in mods:
        if m not in seen:
            seen.append(m)
    rec("C", "gates cover modules in pipeline order", seen == sorted(seen, key=int), f"order {seen}")
    gaps = [m for m in ("03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14") if m not in mods]
    rec("C", "a gate exists for every module that was run (03-14)", not gaps, f"no gate for {gaps}" if gaps else "")
    miss = []
    for k, v in (st.get("artifacts") or {}).items():
        if not os.path.exists(os.path.join(root, v)):
            miss.append(f"{k}={v}")
    rec("C", "every state.json artifact path exists", not miss, "; ".join(miss))
    ov = re.findall(r"(?m)^verdict:\s*OPEN_VENUE", gtext)
    if ov:
        rec("C", "OPEN_VENUE gates imply state.open_venue = true and the project is not DONE", bool(st.get("open_venue")) and st.get("status") != "DONE",
            f"{len(ov)} OPEN_VENUE gate(s); open_venue={st.get('open_venue')}")
    # waivers: judged on the CURRENT verdict of each module (the last gate block for it); earlier attempts are history
    last_verdict = {}
    for b in blocks:
        mod = re.match(r"\s*(\d\d)\b", b)
        v = re.search(r"(?m)^verdict:\s*(\w+)", b)
        if mod and v:
            last_verdict[mod.group(1)] = v.group(1)
    open_fail = sorted(m for m, v in last_verdict.items() if v in ("FAIL", "BLOCKED"))
    if open_fail:
        wv = st.get("waivers", [])
        unwaived = [m for m in open_fail if not any(w.startswith(m) or f"{m}/" in w or f"/{m}" in w for w in wv)]
        rec("C", "every module whose CURRENT gate is FAIL/BLOCKED has a waiver in state.json", not unwaived,
            f"open FAIL/BLOCKED: {open_fail}; no waiver for {unwaived}" if unwaived else f"{open_fail} waived")
    else:
        rec("C", "no module has a FAIL/BLOCKED current gate", True, f"current verdicts {last_verdict}")
    r = run([PY, os.path.join(HERE, "lint_project.py"), root])
    fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
    rec("C", "lint_project.py: no FAIL", not fails, "; ".join(f[:90] for f in fails))
    warns = [ln for ln in r.stdout.splitlines() if ln.startswith("WARN")]
    if warns:
        print("      note:", "; ".join(w[:100] for w in warns))
    ph = 0
    ms = os.path.join(root, (st.get("artifacts") or {}).get("manuscript", "draft/manuscript.md"))
    if os.path.exists(ms):
        ph = open(ms, encoding="utf-8").read().count("PLACEHOLDER")
    print(f"      note: {ph} PLACEHOLDER string(s) remain in the current manuscript (by design until the researcher fills them)")


# ------------------------------------------------------------------ D. replay
def tree_digest(base, rel):
    out = {}
    for p in sorted(glob.glob(os.path.join(base, rel, "**", "*"), recursive=True)):
        if os.path.isfile(p):
            out[os.path.relpath(p, base)] = open(p, "rb").read()
    return out


def check_replay(root):
    if not os.path.isdir(os.path.join(root, "literature", "evidence")):
        rec("D", "replay (needs evidence)", None, "no literature/evidence"); return
    tmp = tempfile.mkdtemp(prefix="sci_selftest_")
    dst = os.path.join(tmp, "proj")
    ignore = shutil.ignore_patterns("pdfs", "benchmark", "style-benchmarks", "v1_before_fix", "*_v1_shallow", "notes")   # audit/ and search_full/ stay: numbers.json depends on them
    shutil.copytree(root, dst, ignore=ignore)
    os.makedirs(os.path.join(dst, "literature", "notes"), exist_ok=True)
    steps = [("theme_coverage.py", [dst]), ("make_numbers.py", [dst]), ("make_figures.py", [dst]),
             ("render_manuscript.py", [dst, "--in", "draft/manuscript.md", "--out", "draft/_r1.html", "--refs", "draft/_r1.md"]),
             ("render_manuscript.py", [dst, "--in", "draft/manuscript.v2.md", "--out", "draft/_r2.html", "--refs", "draft/_r2.md", "--style", "author-year"]),
             ("render_manuscript.py", [dst, "--in", "submission/cover-letter.md", "--out", "submission/_c.html", "--refs", "draft/_c.md"])]
    for script, args in steps:
        if script == "render_manuscript.py" and not os.path.exists(os.path.join(dst, args[2] if args[1] == "--in" else "x")):
            rec("D", f"{script} {args[2]}", None, "input missing"); continue
        r = run([PY, os.path.join(HERE, script)] + args)
        rec("D", f"{script} {' '.join(a for a in args[1:3])}".strip(), r.returncode == 0, (r.stderr.strip()[-160:] if r.returncode else ""))
    # verify_evidence needs the PDFs: skip if not present in the source project
    if os.path.isdir(os.path.join(root, "literature", "pdfs")) and glob.glob(os.path.join(root, "literature", "pdfs", "*.pdf")):
        shutil.copytree(os.path.join(root, "literature", "pdfs"), os.path.join(dst, "literature", "pdfs"))
        r = run([PY, os.path.join(HERE, "verify_evidence.py"), dst], timeout=900)
        rec("D", "verify_evidence.py re-verifies all evidence rows against the PDFs", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-120:])
    else:
        rec("D", "verify_evidence.py", None, "PDFs not present (they are git-ignored)")
    # IEEE manuscript: render with numbers substituted, then the mechanical IEEE check on the replayed copy
    st = json.load(open(os.path.join(root, "_logs", "state.json")))
    ms = (st.get("artifacts") or {}).get("manuscript", "")
    if "v3" in ms or "ieee" in open(os.path.join(root, ms), encoding="utf-8").read(3000).lower():
        refs = (st["artifacts"].get("references") or "draft/references.v3.md")
        r = run([PY, os.path.join(HERE, "render_manuscript.py"), dst, "--in", ms, "--out", "draft/_ieee.html", "--refs", "draft/_ieee_refs.md", "--style", "ieee"])
        rec("D", "render_manuscript.py --style ieee (numbers substituted, unknown key would fail)", r.returncode == 0, r.stderr.strip()[-160:] if r.returncode else "")
        shutil.copy(os.path.join(root, "draft", "figures", "export", "export-report.md"), os.path.join(dst, "draft", "_x.md")) if False else None
        os.makedirs(os.path.join(dst, "draft", "figures", "export"), exist_ok=True)
        if os.path.exists(os.path.join(root, "draft", "figures", "export", "export-report.md")):
            shutil.copy(os.path.join(root, "draft", "figures", "export", "export-report.md"), os.path.join(dst, "draft", "figures", "export", "export-report.md"))
        r = run([PY, os.path.join(HERE, "check_ieee.py"), dst, "--md", ms, "--refs", "draft/_ieee_refs.md"])
        rec("D", "check_ieee.py: no FAIL on the replayed IEEE manuscript", r.returncode == 0, "; ".join(l for l in r.stdout.splitlines() if l.startswith("FAIL"))[:200])
    a = json.load(open(os.path.join(root, "synthesis", "numbers.json")))
    b = json.load(open(os.path.join(dst, "synthesis", "numbers.json")))
    rec("D", "regenerated numbers.json identical", a == b)
    # default-identity rule (researcher: "use default author as John Smith and email John_Smith@nowhere.com if nothing specified")
    if os.path.exists(os.path.join(dst, "project.md")):
        import front_matter as FM3
        e = os.path.join(tmp, "empty")
        os.makedirs(os.path.join(e, "_logs"), exist_ok=True)
        shutil.copy(os.path.join(dst, "project.md"), os.path.join(e, "project.md"))
        json.dump({"open_venue": True, "artifacts": st.get("artifacts", {})}, open(os.path.join(e, "_logs", "state.json"), "w"))
        run([PY, os.path.join(HERE, "front_matter.py"), e, "--set", "authors=", "--set", "corresponding_email=", "--set", "corresponding_author="])
        fr = FM3.read_front(e)
        v = (FM3.value_for("authors", fr, e), FM3.value_for("corresponding_author", fr, e), FM3.value_for("corresponding_email", fr, e))
        rec("D", "empty author fields print the researcher's defaults (John Smith / John_Smith@nowhere.com)", v == ("John Smith", "John Smith", "John_Smith@nowhere.com"), str(v))
        rec("D", "defaults are reported as in use (never as answered)", [k for k, _ in FM3.defaults_in_use(e)] == ["authors", "corresponding_author", "corresponding_email"], str(FM3.defaults_in_use(e)))
        fr2 = dict(fr, authors="Ada Lovelace, Alan Turing")
        rec("D", "an ambiguous 'A B, C D' author string is never guessed for the corresponding author", FM3.default_for("corresponding_author", fr2) is None)
        shutil.copy(os.path.join(HERE, "..", "examples", "llm-survey-demo", "synthesis", "numbers.json"), os.path.join(tmp, "n.json")) if False else None
    # "no hiccups" test: answer every front-matter field with TEST values in the scratch copy; the whole package must then
    # render with ZERO placeholders, list_placeholders must exit 0, and both style checks must pass
    if os.path.exists(os.path.join(dst, "project.md")):
        import front_matter as FM2
        sets = []
        for k in FM2.KEYS:
            sets += ["--set", f"{k}=TEST value for {k}"]
        r = run([PY, os.path.join(HERE, "front_matter.py"), dst] + sets)
        rec("D", "front_matter.py --set accepts every field", r.returncode == 0, r.stderr.strip()[-120:] if r.returncode else "")
        r = run([PY, os.path.join(HERE, "list_placeholders.py"), dst, "--strict"])
        rec("D", "with every field answered, list_placeholders.py --strict exits 0 (no stand-in default left)", r.returncode == 0, r.stdout.strip()[-200:] if r.returncode else "")
        cl = os.path.join(dst, "submission", "cover-letter.md")
        for style in ("harvard", "ieee"):
            r = run([PY, os.path.join(HERE, "render_manuscript.py"), dst, "--in", ms, "--out", f"draft/_t_{style}.html", "--refs", f"draft/_t_{style}.md", "--style", style])
            left = open(os.path.join(dst, "draft", f"_t_{style}.html"), encoding="utf-8").read().count("PLACEHOLDER") if r.returncode == 0 else -1
            rec("D", f"filled manuscript renders in --style {style} with zero PLACEHOLDER text", r.returncode == 0 and left == 0, f"left {left}; {r.stderr.strip()[-100:]}" if left else "")
        if os.path.exists(cl):
            r = run([PY, os.path.join(HERE, "render_manuscript.py"), dst, "--in", "submission/cover-letter.md", "--out", "submission/_t_cl.html", "--refs", "draft/_t_cl.md"])
            left = open(os.path.join(dst, "submission", "_t_cl.html"), encoding="utf-8").read().count("PLACEHOLDER") if r.returncode == 0 else -1
            rec("D", "filled cover letter renders with zero PLACEHOLDER text", r.returncode == 0 and left == 0, f"left {left}" if left else "")
        r = run([PY, os.path.join(HERE, "check_harvard.py"), dst, "--md", ms, "--refs", "draft/_t_harvard.md"])
        rec("D", "check_harvard.py passes on the filled copy and counts 0 placeholders", r.returncode == 0 and "remaining (must be 0 before submission) - 0" in r.stdout, "; ".join(l for l in r.stdout.splitlines() if l.startswith("FAIL") or "remaining" in l)[:200])
    for rel in ("draft/figures", "draft/tables"):
        a, b = tree_digest(root, rel), tree_digest(dst, rel)
        a = {k: v for k, v in a.items() if "/export/" not in k}
        b = {k: v for k, v in b.items() if "/export/" not in k}
        diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        rec("D", f"regenerated {rel} identical to committed", not diff, f"differs: {diff[:3]}" if diff else f"{len(a)} files")
    a = json.load(open(os.path.join(root, "synthesis", "theme-coverage.json")))
    b = json.load(open(os.path.join(dst, "synthesis", "theme-coverage.json")))
    rec("D", "regenerated theme-coverage.json identical", a == b)
    shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ E. online
def check_online():
    r = run([PY, os.path.join(HERE, "arxiv_fetch.py"), "--query", "all:test", "--max", "1", "--out", os.path.join(tempfile.gettempdir(), "_st_probe.json")], timeout=120)
    rec("E", "arXiv API reachable", r.returncode == 0, (r.stderr.strip()[-150:] if r.returncode else r.stdout.strip()[:90]))
    sys.path.insert(0, HERE)
    try:
        from _common import http_json
        # Probe the SAME endpoint the pipeline uses (batched filter), not the single-work endpoint:
        # the two have separate budgets, and a pass on the wrong one hides a blocked pipeline.
        import urllib.parse
        key = os.environ.get("OPENALEX_API_KEY")
        q = {"filter": "doi:https://doi.org/10.48550/arxiv.1706.03762", "per-page": 1, "select": "id,cited_by_count"}
        if key:
            q["api_key"] = key
        d = http_json("https://api.openalex.org/works?" + urllib.parse.urlencode(q))
        n = d["results"][0]["cited_by_count"] if d.get("results") else "no result"
        rec("E", "OpenAlex filter endpoint (used by openalex_enrich.py) reachable and within quota", True,
            f"cited_by_count={n}; API key {'set' if key else 'NOT set (shared free quota)'}")
    except Exception as e:  # noqa: BLE001
        rec("E", "OpenAlex filter endpoint (used by openalex_enrich.py) reachable and within quota", False, str(e)[:200])


# ------------------------------------------------------------------ M. minimal input example
def check_minimal():
    src = os.path.join(REPO, "examples", "minimal-input")
    pj = os.path.join(src, "project.md")
    if not os.path.exists(pj):
        rec("M", "examples/minimal-input/project.md exists", False); return
    t = open(pj, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---", t, re.S)
    head = m.group(1) if m else ""
    keys = set(re.findall(r"(?m)^([a-z_]+):", head))
    need = {"topic", "keywords", "arxiv_categories", "date_from", "date_to", "output_style"}
    rec("M", "minimal project.md has the minimum inputs (topic, keywords, categories, dates, output_style)", need <= keys, f"missing {sorted(need - keys)}" if need - keys else f"{len(keys)} keys")
    extra = sorted(keys - need - {"review_type"})
    rec("M", "minimal project.md asks for nothing else", not extra, f"extra {extra}" if extra else "")
    style = re.search(r"(?m)^output_style:\s*(\w+)", head)
    rec("M", "output_style is one the renderer supports", bool(style) and style.group(1) in ("harvard", "ieee", "numeric"), style.group(1) if style else "absent")
    leaked = [f for f in glob.glob(os.path.join(src, "**", "*"), recursive=True) if os.path.isfile(f) and "/Users/" in open(f, encoding="utf-8", errors="ignore").read()]
    rec("M", "no local paths in the published example", not leaked, str(leaked))
    tmp = tempfile.mkdtemp(prefix="sci_min_")
    dst = os.path.join(tmp, "my-survey")
    shutil.copytree(src, dst)
    os.makedirs(os.path.join(dst, "_logs"), exist_ok=True)
    json.dump({"project": "my-survey", "current_module": "01", "attempt": 1, "status": "IN_PROGRESS", "open_venue": True, "artifacts": {}},
              open(os.path.join(dst, "_logs", "state.json"), "w"))
    r = run([PY, os.path.join(HERE, "front_matter.py"), dst, "--init"])
    rec("M", "front_matter.py --init works on the minimal copy", r.returncode == 0, r.stderr.strip()[-100:] if r.returncode else "")
    r = run([PY, os.path.join(HERE, "front_matter.py"), dst, "--missing"])
    rec("M", "with nothing answered, only the non-defaultable author facts are missing (author/e-mail use the stand-ins)",
        "MISSING authors" not in r.stdout and "MISSING corresponding_email" not in r.stdout and "DEFAULT authors" in r.stdout, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")
    r = run([PY, os.path.join(HERE, "lint_project.py"), dst])
    rec("M", "lint_project.py on a brand-new project has no FAIL", "FAIL" not in r.stdout.replace("FAIL-", ""), "; ".join(l for l in r.stdout.splitlines() if l.startswith("FAIL"))[:160])
    if "--online" in sys.argv:
        q = re.search(r"keywords:\s*\[(.*?)\]", head).group(1)
        terms = [x.strip().strip('"').strip("'") for x in q.split(",") if x.strip()]
        cats = re.search(r"arxiv_categories:\s*\[(.*?)\]", head).group(1).replace(" ", "").split(",")
        ab = " AND ".join(f'abs:"{x}"' if " " in x else f"all:{x}" for x in terms)
        out = os.path.join(dst, "search", "raw.json")
        r = run([PY, os.path.join(HERE, "arxiv_fetch.py"), "--query", ab] + sum([["--cat", c] for c in cats], []) +
                ["--max", "3", "--out", out], timeout=180)
        n = json.load(open(out))["fetched"] if os.path.exists(out) else 0
        rec("M", "the minimal example's keywords find papers on arXiv (live)", r.returncode == 0 and n > 0, f"fetched {n}" if n else r.stderr.strip()[-120:])
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__); return
    default = os.path.join(REPO, "examples", "llm-survey-demo")
    root = os.path.abspath(args[0]) if args else (default if os.path.isdir(default) else None)
    print(f"repo: {REPO}\nproject: {root or '(none: fresh clone, full demo run not present)'}\n")
    check_definition(); check_tools(); check_minimal()
    if root:
        check_project(root); check_replay(root)
    else:
        rec("C", "full-project checks (state, gates, replay)", None, "no full project present; run the pipeline on your own folder, then: python tools/selftest.py <folder>")
    if "--online" in sys.argv:
        check_online()
    shutil.rmtree(os.path.join(HERE, "__pycache__"), ignore_errors=True)
    n_fail = sum(1 for r in results if r[2] == "FAIL"); n_pass = sum(1 for r in results if r[2] == "PASS"); n_skip = sum(1 for r in results if r[2] == "SKIP")
    print(f"\n{n_pass} passed, {n_fail} failed, {n_skip} skipped")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
