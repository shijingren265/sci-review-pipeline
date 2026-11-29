#!/usr/bin/env python3
"""selftest.py - offline check that the pre-literature skill is defined and executable.

    python scripts/selftest.py

Runs the deterministic pipeline on a tiny local fixture (no network), builds a valid 5-category
grouping, and asserts every gate check passes. Also checks the params parser and query builder.
Exit 0 only if all checks pass.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
results = []


def rec(group, name, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    results.append(ok)
    print(f"{tag} [{group}] {name}" + (f" - {detail}" if detail else ""))


def run(args, **kw):
    return subprocess.run([PY] + args, capture_output=True, text=True, **kw)


def fixture_pool():
    base = [
        ("2101.00001", "Simulation of Autonomous Driving in Heterogeneous Traffic", 2021, 120),
        ("2102.00002", "Driver Behavior Modeling for Autonomous Driving", 2021, 80),
        ("2103.00003", "Heterogeneity in Autonomous Driving Simulation", 2022, 40),
        ("2104.00004", "Driving Mode Selection for Autonomous Driving", 2022, 15),
        ("2105.00005", "A Survey of Autonomous Driving Simulation Methods", 2023, 200),
        ("2106.00006", "Autonomous Driving with Learned Driver Behavior Models", 2023, 60),
        ("2107.00007", "Benchmarks for Autonomous Driving Simulation", 2024, 25),
        ("2108.00008", "Heterogeneous Agents in Autonomous Driving Simulation", 2024, 12),
        ("2109.00009", "Mode Switching in Autonomous Driving", 2025, 8),
        ("2110.00010", "Open Data for Autonomous Driving Simulation", 2025, 5),
    ]
    recs = []
    for aid, title, year, cites in base:
        recs.append({
            "arxiv_id": aid, "version": "", "title": title,
            "authors": ["Ada Lovelace", "Alan Turing"], "published": f"{year}-03-01",
            "year": year,
            "abstract": f"{title}. We study {('simulation' if 'Simulation' in title else 'driver behavior')} "
                        f"and heterogeneity and mode for autonomous driving.",
            "categories": ["cs.RO"], "citations": cites,
            "doi": "10.1000/journal." + aid if aid.endswith("5") else "",
        })
    return recs


def write_params(path, n=6):
    open(path, "w", encoding="utf-8").write(
        "topic: Autonomous Driving\n"
        "keywords: [simulation, driver behavior, heterogeneity, mode]\n"
        f"n: {n}\n"
        "years_back: 10\n"
        "n_categories: 5\n"
        "arxiv_categories: []\n"
        "exclude_terms: []\n"
        "query_mode: focused\n"
        "weights: {relevance: 0.5, impact: 0.5}\n")


def build_categories(out, cats):
    import csv as _csv
    rows = list(_csv.DictReader(open(os.path.join(out, "results.csv"), encoding="utf-8")))
    ids = [r["arxiv_id"] for r in rows]
    assign = {aid: cats[i % len(cats)] for i, aid in enumerate(ids)}
    with open(os.path.join(out, "categories.csv"), "w", newline="", encoding="utf-8") as f:
        w = _csv.writer(f)
        w.writerow(["arxiv_id", "category", "confidence"])
        for aid in ids:
            w.writerow([aid, assign[aid], "high"])
    counts = {c: 0 for c in cats}
    for c in assign.values():
        counts[c] += 1
    with open(os.path.join(out, "categories.md"), "w", encoding="utf-8") as f:
        f.write("# Categories\n\n")
        for c in cats:
            members = [a for a in ids if assign[a] == c]
            f.write(f"## {c}\n")
            f.write(f"Definition: papers about {c.lower()}.\n")
            f.write(f"Members: {counts[c]}\n")
            f.write("Synthesis: this group shares a common focus on autonomous driving; it differs from "
                    "the others in its emphasis, and the thread that remains open is evaluation.\n")
            f.write(f"Exemplars: {', '.join(members[:2])}\n\n")


def main():
    sys.path.insert(0, HERE)
    import _common  # noqa: E402
    import prelit  # noqa: E402

    # A. definition
    for f in ("SKILL.md", "README.md", "params.example.yml"):
        rec("A", f"present: {f}", os.path.exists(os.path.join(ROOT, f)))
    for s in ("prelit.py", "check_categories.py", "validate_outputs.py", "report_html.py", "_common.py"):
        rec("A", f"script present: {s}", os.path.exists(os.path.join(HERE, s)))

    # B. params parser + query builder
    tmp = tempfile.mkdtemp(prefix="prelit_self_")
    try:
        pp = os.path.join(tmp, "params.yml")
        write_params(pp, n=6)
        p = prelit.norm_params(_common.load_params(pp))
        rec("B", "params defaults load (n, years_back, n_categories)",
            p["n"] == 6 and p["years_back"] == 10 and p["n_categories"] == 5)
        q = prelit.build_query(p)
        rec("B", "focused query = topic AND (kw OR kw ...)",
            'abs:"Autonomous Driving"' in q and q.count(" OR ") == len(p["keywords"]) - 1, q[:70])
        p_syn = dict(p, topic_synonyms=["Autonomous Vehicle", "Self-Driving Car"])
        qs = prelit.build_query(p_syn)
        rec("B", "topic_synonyms widen the anchor: (topic OR synonym ...) AND keywords",
            qs.startswith('(abs:"Autonomous Driving" OR abs:"Autonomous Vehicle" OR abs:"Self-Driving Car")'), qs[:80])
        p_strict = dict(p, query_mode="strict")
        rec("B", "strict query ANDs every keyword", prelit.build_query(p_strict).count(" AND ") == len(p["keywords"]),
            )
        d = prelit.years_ago(__import__("datetime").date(2026, 11, 28), 10).isoformat()
        rec("B", "years_back computes date_from", d == "2016-11-28", d)

        # C. deterministic run on a local fixture (no network)
        pool = os.path.join(tmp, "pool.json")
        json.dump({"query": "test", "total_hits": 10, "duplicates_removed": 0, "records": fixture_pool()},
                  open(pool, "w", encoding="utf-8"))
        out = os.path.join(tmp, "out")
        r = run([os.path.join(HERE, "prelit.py"), "--params", pp, "--out", out,
                 "--pool-json", pool, "--offline", "--no-download", "--today", "2026-11-28"])
        rec("C", "prelit.py runs offline on the fixture", r.returncode == 0, (r.stderr or r.stdout).strip()[-140:])
        rec("C", "results.md, results.csv, candidates.csv written",
            all(os.path.exists(os.path.join(out, f))
                for f in ("results.md", "results.csv", "candidates.csv", "abstracts.json", "run.json", "corpus-summary.md")))
        run_json = json.load(open(os.path.join(out, "run.json"), encoding="utf-8"))
        rec("C", "selected n papers", run_json["selected"] == 6, str(run_json["selected"]))
        import csv as _csv
        sel = list(_csv.DictReader(open(os.path.join(out, "results.csv"), encoding="utf-8")))
        rec("C", "results.csv has 9+ columns and 6 rows",
            len(sel) == 6 and "relevance" in sel[0] and "score" in sel[0])
        rec("C", "ranked by score descending",
            all(float(sel[i]["score"]) >= float(sel[i + 1]["score"]) for i in range(len(sel) - 1)))
        head = open(os.path.join(out, "results.md"), encoding="utf-8").read().splitlines()
        want = ("| Index | arXiv ID | Full title | Authors | Year | Citations | PDF link | DOI | "
                "DOI/publisher link |")
        rec("C", "results.md header is the exact 9 columns", want in head)

        # D. categories + gate
        build_categories(out, ["Simulation", "Driver behavior", "Heterogeneity", "Modes", "Benchmarks"])
        r = run([os.path.join(HERE, "check_categories.py"), "--results", os.path.join(out, "results.csv"),
                 "--csv", os.path.join(out, "categories.csv"), "--md", os.path.join(out, "categories.md"),
                 "--n-categories", "5"])
        rec("D", "check_categories.py passes a valid 5-category grouping", r.returncode == 0,
            "; ".join(l for l in r.stdout.splitlines() if l.startswith("FAIL"))[:140])
        r = run([os.path.join(HERE, "validate_outputs.py"), "--out", out, "--params", pp])
        rec("D", "validate_outputs.py (the gate) passes", r.returncode == 0,
            "; ".join(l for l in r.stdout.splitlines() if l.startswith("FAIL"))[:160])
        r = run([os.path.join(HERE, "report_html.py"), "--out", out])
        rec("D", "report_html.py writes report.html", r.returncode == 0 and os.path.exists(os.path.join(out, "report.html")),
            (r.stderr or "").strip()[-120:])

        # E. negative: 4 categories must fail
        open(os.path.join(out, "categories.md"), "w", encoding="utf-8").write(
            "# Categories\n\n## Simulation\nDefinition: x\nMembers: 6\nSynthesis: x\nExemplars: x\n")
        r = run([os.path.join(HERE, "check_categories.py"), "--results", os.path.join(out, "results.csv"),
                 "--csv", os.path.join(out, "categories.csv"), "--md", os.path.join(out, "categories.md"),
                 "--n-categories", "4"])
        rec("E", "check_categories.py rejects a count mismatch", r.returncode != 0)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(os.path.join(HERE, "__pycache__"), ignore_errors=True)

    n_pass = sum(1 for x in results if x)
    n_fail = len(results) - n_pass
    print(f"\n{n_pass} passed, {n_fail} failed")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
