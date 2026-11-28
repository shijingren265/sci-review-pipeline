#!/usr/bin/env python3
"""Count which open-problem themes appear in the challenge/future/limitation/discussion sections.

Usage: theme_coverage.py <project-dir>
Reads  literature/evidence/<leaf>.csv (verified evidence rows)
Writes synthesis/theme-coverage.json  {theme: [paper ids]}   and prints a summary.
A row counts when its `locator` mentions challenge/future/open problem/limitation/frontier/outlook/
prospect/discussion AND claim+value+quote match the theme's keyword pattern. This is keyword
matching on verified rows: it shows a theme is MENTIONED in such a section, not how it is treated,
and it is a lower bound (surveys with no verified row in such a section contribute nothing).
"""
import collections
import csv
import glob
import json
import os
import re
import sys

LOC = re.compile(r"challeng|future|open (problem|issue)|limitation|frontier|outlook|prospect|discussion", re.I)
THEMES = {
    "evaluation / benchmarks": r"evaluat|benchmark",
    "hallucination": r"hallucinat",
    "bias / fairness": r"\bbias|fairness",
    "safety / security / robustness": r"safety|secur|attack|jailbreak|robust",
    "multilinguality": r"multilingual|low-resource|non-English|cross-lingual|language coverage",
    "multimodality": r"multimodal|modalit|video|audio",
    "efficiency / cost": r"efficien|computational cost|fine-tuning cost|training cost|\bcost\b|latency|compute|resource constraint",
    "data quality / contamination": r"contaminat|data quality|data leak|dataset quality",
    "explainability": r"explainab|interpretab",
    "privacy": r"privacy",
    "long context": r"long[- ]context|context length|context window",
    "knowledge / factuality": r"knowledge editing|factual|knowledge conflict",
    "reasoning / planning": r"reasoning|planning",
    "ethics / regulation": r"ethic|regulat|societal|copyright",
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if len(sys.argv) >= 2 else 2)
    root = sys.argv[1]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)
    rows = []
    for f in sorted(glob.glob(os.path.join(root, "literature", "evidence", "[0-9]*.csv"))):
        rows += list(csv.DictReader(open(f, encoding="utf-8")))
    sect = [r for r in rows if LOC.search(r["locator"])]
    cov = collections.defaultdict(set)
    for r in sect:
        t = r["claim"] + " " + r["value_or_detail"] + " " + r["quote"]
        for th, p in THEMES.items():
            if re.search(p, t, re.I):
                cov[th].add(r["paper_id"])
    out = {k: sorted(v) for k, v in cov.items()}
    os.makedirs(os.path.join(root, "synthesis"), exist_ok=True)
    json.dump({"_meta": {"rows_in_sections": len(sect), "papers_with_rows": len({r["paper_id"] for r in sect}),
                         "papers_matching_any_theme": len(set().union(*out.values())) if out else 0},
               **out}, open(os.path.join(root, "synthesis", "theme-coverage.json"), "w"), indent=1)
    print(f"{len(sect)} rows in challenge/future/limitation/discussion sections over {len({r['paper_id'] for r in sect})} papers")
    for th, v in sorted(out.items(), key=lambda x: -len(x[1])):
        print(f"{len(v):2} {th}")


if __name__ == "__main__":
    main()
