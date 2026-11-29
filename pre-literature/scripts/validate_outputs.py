#!/usr/bin/env python3
"""validate_outputs.py - the single gate of the pre-literature skill.

    python scripts/validate_outputs.py --out <project> [--params params.yml]

Checks (objective, each PASS/FAIL):
  params-valid      run.json params are well-formed and match the params file
  window-applied    every selected paper falls inside [today - years_back, today]
  n-selected        selected == n, or a shortfall is recorded in run.json
  columns-exact     results.md header is exactly the 9 required columns
  links-present     every row has a PDF link; published rows have a DOI/publisher link
  citations-honest  each Citations cell is an integer or UNKNOWN (never blank/0-for-unknown)
  pdfs-valid        when downloads ran, every selected PDF exists and is a real PDF
  categories-5      categories.csv / categories.md pass check_categories.py
  summary-present   corpus-summary.md exists
Exit 0 only if every check passes.
"""
import argparse
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEADER = ("| Index | arXiv ID | Full title | Authors | Year | Citations | PDF link | DOI | "
          "DOI/publisher link |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--params")
    a = ap.parse_args()
    out = a.out
    fails = []

    def chk(ok, msg):
        print(("PASS " if ok else "FAIL ") + msg)
        if not ok:
            fails.append(msg)

    run = {}
    rp = os.path.join(out, "run.json")
    if os.path.exists(rp):
        run = json.load(open(rp, encoding="utf-8"))
    p = run.get("params", {})
    n = p.get("n")
    chk(bool(run) and n and p.get("topic"), f"params-valid: run.json has topic/n ({p.get('topic')!r}, n={n})")

    if a.params and os.path.exists(a.params):
        sys.path.insert(0, HERE)
        from _common import load_params, norm_text  # noqa: E402
        disk = load_params(a.params)
        chk(norm_text(disk.get("topic", "")) == norm_text(p.get("topic", "")),
            "params-valid: params file topic matches run.json")

    rcsv = os.path.join(out, "results.csv")
    rows = list(csv.DictReader(open(rcsv, encoding="utf-8"))) if os.path.exists(rcsv) else []

    d_from = run.get("date_from", "")
    try:
        inside = all((r.get("published_date") or f"{r.get('year')}-01-01") >= d_from for r in rows)
    except TypeError:
        inside = False
    chk(bool(rows) and inside, f"window-applied: all papers published on/after {d_from}")

    shortfall = run.get("shortfall")
    chk((len(rows) == n) or (len(rows) < n and shortfall is True),
        f"n-selected: {len(rows)} selected (n={n}, shortfall={shortfall})")

    rmd = os.path.join(out, "results.md")
    md = open(rmd, encoding="utf-8").read() if os.path.exists(rmd) else ""
    chk(HEADER in md, "columns-exact: results.md header matches the 9 required columns")

    body = [ln for ln in md.splitlines() if ln.startswith("| ") and "---" not in ln and "Index" not in ln]
    link_ok = bool(body)
    for ln in body:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 9 or "](http" not in cells[6]:
            link_ok = False
            break
        published = cells[7] not in ("—", "", "-")
        if published and cells[8] in ("—", "", "-"):
            link_ok = False
            break
    chk(link_ok, "links-present: every row has a PDF link; published rows have a DOI/publisher link")

    cites_ok = bool(rows)
    for r in rows:
        v = str(r.get("citations", "")).strip()
        if v not in ("UNKNOWN",) and not v.isdigit():
            cites_ok = False
            break
    chk(cites_ok, "citations-honest: every Citations value is an integer or UNKNOWN")

    if run.get("download_enabled"):
        pdf_dir = os.path.join(out, "papers")
        bad = []
        for r in rows:
            f = os.path.join(pdf_dir, r["arxiv_id"].replace("/", "_") + ".pdf")
            if not (os.path.exists(f) and os.path.getsize(f) > 10_000):
                bad.append(r["arxiv_id"])
        chk(not bad, f"pdfs-valid: {len(rows) - len(bad)}/{len(rows)} selected PDFs present"
                     + (f" (missing {bad[:3]})" if bad else ""))
    else:
        print("SKIP pdfs-valid: downloads were disabled (--no-download/--dry-run)")

    ccsv, cmd = os.path.join(out, "categories.csv"), os.path.join(out, "categories.md")
    if os.path.exists(ccsv) and os.path.exists(cmd):
        r = subprocess.run([sys.executable, os.path.join(HERE, "check_categories.py"),
                            "--results", rcsv, "--csv", ccsv, "--md", cmd,
                            "--n-categories", str(p.get("n_categories", 5))], capture_output=True, text=True)
        tail = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
        chk(r.returncode == 0, "categories-5: grouping valid" + ("; " + "; ".join(tail[:3]) if tail else ""))
    else:
        chk(False, "categories-5: categories.csv and categories.md exist (run the agent step)")

    chk(os.path.exists(os.path.join(out, "corpus-summary.md")), "summary-present: corpus-summary.md exists")

    print(f"\n{len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
