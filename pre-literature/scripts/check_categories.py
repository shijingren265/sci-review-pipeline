#!/usr/bin/env python3
"""check_categories.py - validate the agent-written 5-category grouping.

    python scripts/check_categories.py --results <out>/results.csv \
        --csv <out>/categories.csv --md <out>/categories.md [--n-categories 5]

Rules: exactly n_categories categories; every selected paper assigned exactly once; no unknown ids;
per-category counts in categories.md match categories.csv; each block has Definition/Members/
Synthesis/Exemplars. Exit 1 if any rule fails.
"""
import argparse
import csv
import os
import re
import sys

REQUIRED_LINES = ("Definition:", "Members:", "Synthesis:", "Exemplars:")


def read_ids(path):
    return [r["arxiv_id"].strip() for r in csv.DictReader(open(path, encoding="utf-8"))]


def parse_md(path):
    """Return {category: block_text} from '## Name' headings."""
    blocks, name, buf = {}, None, []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^#{1,3}\s+(.+?)\s*$", line)
        if m and not line.startswith("# "):
            if name:
                blocks[name] = "".join(buf)
            name, buf = m.group(1).strip(), []
        elif name:
            buf.append(line)
    if name:
        blocks[name] = "".join(buf)
    return blocks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--md", required=True)
    ap.add_argument("--n-categories", type=int, default=5)
    a = ap.parse_args()

    fails = []

    def chk(ok, msg):
        print(("PASS " if ok else "FAIL ") + msg)
        if not ok:
            fails.append(msg)

    for f in (a.results, a.csv, a.md):
        if not os.path.exists(f):
            chk(False, f"file exists: {f}")
    if fails:
        sys.exit(1)

    ids = read_ids(a.results)
    rows = list(csv.DictReader(open(a.csv, encoding="utf-8")))
    for col in ("arxiv_id", "category"):
        if rows and col not in rows[0]:
            chk(False, f"categories.csv has column '{col}'")
    assigned = {}
    for r in rows:
        assigned.setdefault(r["arxiv_id"].strip(), []).append(r["category"].strip())
    cats = sorted({r["category"].strip() for r in rows if r["category"].strip()})

    chk(len(cats) == a.n_categories, f"exactly {a.n_categories} categories (found {len(cats)}: {cats})")
    chk(len(assigned) == len(ids), f"every selected paper appears in categories.csv ({len(assigned)}/{len(ids)})")
    dup = [k for k, v in assigned.items() if len(v) > 1]
    chk(not dup, f"no paper assigned twice ({len(dup)} duplicated)")
    extra = [k for k in assigned if k not in set(ids)]
    chk(not extra, f"no unknown paper ids ({len(extra)} extra)")
    missing = [k for k in ids if k not in assigned]
    chk(not missing, f"every selected paper is assigned ({len(missing)} missing)")

    by_cat = {}
    for r in rows:
        by_cat[r["category"].strip()] = by_cat.get(r["category"].strip(), 0) + 1
    chk(sum(by_cat.values()) == len(ids), f"counts sum to n ({sum(by_cat.values())} vs {len(ids)})")

    blocks = parse_md(a.md)
    md_names = {k.strip() for k in blocks}
    chk(md_names == set(cats), f"categories.md headings match categories.csv ({sorted(md_names)} vs {cats})")
    for c in cats:
        block = blocks.get(c, "")
        miss = [k for k in REQUIRED_LINES if k not in block]
        chk(not miss, f"[{c}] has Definition/Members/Synthesis/Exemplars" + (f" (missing {miss})" if miss else ""))
        m = re.search(r"Members:\s*(\d+)", block)
        chk(bool(m) and int(m.group(1)) == by_cat.get(c, -1),
            f"[{c}] Members count matches csv ({m.group(1) if m else '?'} vs {by_cat.get(c, '?')})")

    print("\nPer-category counts:")
    for c in cats:
        print(f"  {by_cat.get(c, 0):>3}  {c}")
    print(f"\n{len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
