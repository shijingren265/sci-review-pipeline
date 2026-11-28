#!/usr/bin/env python3
"""Locate a phrase in a paper's PDF text and print the PDF page + exact surrounding text.

Usage: find_quote.py <project-dir> <paper-id> "<phrase or distinctive fragment>" [--context 200]

Matching is whitespace/hyphenation/ligature/quote-style insensitive (same normalization as
verify_evidence.py). Prints every hit as `p<N>: ...text...` using the paper's ORIGINAL text so you
can copy an exact verbatim quote. Use it before writing an evidence row's `quote`.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_evidence import norm  # noqa: E402


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 3:
        print(__doc__); sys.exit(2)
    root, pid, phrase = a[0], a[1], a[2]
    ctx = int(sys.argv[sys.argv.index("--context") + 1]) if "--context" in sys.argv else 200
    path = os.path.join(root, "literature", "text", pid.replace("/", "_") + ".txt")
    pages = open(path, encoding="utf-8", errors="ignore").read().split("\f")
    q = norm(phrase)
    hits = 0
    for n, pg in enumerate(pages, 1):
        # build a char map from normalized text back to the original so we can show original wording
        flat = re.sub(r"\s+", " ", pg)
        nf = norm(flat)
        i = nf.find(q)
        while i != -1:
            hits += 1
            # approximate original span: search the first 3 words of the phrase in the flat text
            w = re.escape(phrase.split()[0]) if phrase.split() else ""
            m = re.search(w, flat, re.I) if w else None
            start = max(0, (m.start() if m else 0) - 0)
            print(f"p{n}: ...{flat[max(0, start - ctx // 4): start + len(phrase) + ctx]}...")
            i = nf.find(q, i + 1)
    if not hits:
        print("NOT FOUND (try a shorter, distinctive fragment)")
        sys.exit(1)


if __name__ == "__main__":
    main()
