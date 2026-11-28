#!/usr/bin/env python3
"""Merge reader-agent part files into one note per paper and one evidence shard per taxonomy leaf.

Usage: merge_notes.py <project-dir> [--allow-partial]

Reads   literature/notes/parts/<id>[.partN].md      (front matter: paper_id, part, read_pages, read_depth)
        literature/evidence/parts/<id>[.partN].csv  (header: claim,value_or_detail,paper_id,page,locator,quote,confidence,leaf)
        literature/screening.csv                    (KEEP rows give primary_leaf and secondary_tags)
        search/results.csv                          (title, year, citations)
Writes  literature/notes/<id>.md                    (front matter + the parts concatenated, in page order)
        literature/evidence/<leaf>.csv              (all rows of the papers whose primary_leaf is <leaf>)
Rules   * every KEPT paper must have at least one note part, and every part must say `read_depth: full`
          (unless --allow-partial, which writes the real depth into the merged note);
        * a part whose paper is not KEPT is refused;
        * existing merged evidence shards (literature/evidence/<leaf>.csv) are replaced. THE PARTS ARE THE
          SOURCE OF TRUTH: corrections must be made in the parts, never in the merged shards.
Run verify_evidence.py afterwards.
"""
import collections
import csv
import glob
import os
import re
import sys

COLS = ["claim", "value_or_detail", "paper_id", "page", "locator", "quote", "confidence", "leaf"]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if args else 2)
    root = args[0]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)
    partial_ok = "--allow-partial" in sys.argv
    L = lambda *p: os.path.join(root, *p)  # noqa: E731
    scr = {r["paper_id"]: r for r in csv.DictReader(open(L("literature", "screening.csv"), encoding="utf-8")) if r["decision"] == "KEEP"}
    res = {r["arxiv_id"]: r for r in csv.DictReader(open(L("search", "results.csv"), encoding="utf-8"))}

    byp = collections.defaultdict(list)
    for f in sorted(glob.glob(L("literature", "notes", "parts", "*.md"))):
        byp[os.path.basename(f)[:-3].split(".part")[0]].append(f)
    missing = sorted(set(scr) - set(byp))
    extra = sorted(set(byp) - set(scr))
    if missing or extra:
        print(f"ERROR: KEPT papers without a note part: {missing}; parts for papers that are not KEPT: {extra}", file=sys.stderr)
        sys.exit(1)

    for pid, files in byp.items():
        ranges, depths, bodies = [], [], []
        for f in files:
            m = re.match(r"---\n(.*?)\n---\n(.*)", open(f, encoding="utf-8").read(), re.S)
            if not m:
                print(f"ERROR: {f}: no front matter", file=sys.stderr); sys.exit(1)
            meta, body = m.group(1), m.group(2)
            d = re.search(r"read_depth:\s*(.+)", meta)
            depth = d.group(1).strip() if d else "UNKNOWN"
            if not depth.lower().startswith("full") and not partial_ok:
                print(f"ERROR: {os.path.basename(f)}: read_depth is {depth!r}, not full (use --allow-partial to merge anyway)", file=sys.stderr); sys.exit(1)
            rp = re.search(r"read_pages:\s*(.+)", meta)
            ranges.append(rp.group(1).strip() if rp else "?")
            depths.append(depth)
            bodies.append(body.strip() if len(files) == 1 else f"<!-- from {os.path.basename(f)} (pages {ranges[-1]}) -->\n" + body.strip())
        x, s = res[pid], scr[pid]
        depth = "full" if all(d.lower().startswith("full") for d in depths) else "; ".join(sorted(set(depths)))
        head = (f'---\npaper_id: {pid}\ntitle: "{x["title"]}"\nyear: {x["year"]}\ncitations: {x["citations"]}   # OpenAlex\n'
                f'primary_leaf: "{s["primary_leaf"]}"\ntags: [{s["secondary_tags"].replace(";", ", ")}]\n'
                f'read_pages: {"; ".join(ranges)}\nread_depth: {depth}\nparts: {len(files)}\n---\n')
        open(L("literature", "notes", pid + ".md"), "w", encoding="utf-8").write(head + "\n\n".join(bodies) + "\n")

    for f in glob.glob(L("literature", "evidence", "[0-9]*.csv")):
        os.remove(f)
    shards = collections.defaultdict(list)
    for f in sorted(glob.glob(L("literature", "evidence", "parts", "*.csv"))):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["paper_id"] not in scr:
                print(f"ERROR: {f}: row for paper not KEPT: {r['paper_id']}", file=sys.stderr); sys.exit(1)
            r["leaf"] = scr[r["paper_id"]]["primary_leaf"]
            shards[r["leaf"]].append(r)
    for leaf, rows in shards.items():
        with open(L("literature", "evidence", f"{leaf}.csv"), "w", newline="", encoding="utf-8") as o:
            w = csv.DictWriter(o, fieldnames=COLS)
            w.writeheader(); w.writerows(rows)
    print(f"merged {len(byp)} papers; {sum(len(v) for v in shards.values())} evidence rows in {len(shards)} shards")


if __name__ == "__main__":
    main()
