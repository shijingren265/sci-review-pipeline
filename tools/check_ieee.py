#!/usr/bin/env python3
"""Mechanical check of a manuscript against the IEEE journal rules read from the IEEE Author Center on
2026-11-28 ("Structure Your Article", "Resolution and Size", IEEE Reference Guide, AI policy).

Usage: check_ieee.py <project-dir> [--md draft/manuscript.v3.md] [--refs draft/references.v3.md]
Each rule prints PASS / FAIL / NOTE; exit 1 if any FAIL. Rules (source: IEEE Author Center):
  abstract       single paragraph, <= 250 words; no abbreviations, footnotes, references or equations
  index terms    3-5 keywords/phrases
  title          avoids "new" / "novel"; no maths symbols
  sections       Introduction, Methodology, Discussion, Conclusion present
  references     every cited id has a numbered entry; at most six authors listed (else "et al.");
                 arXiv preprints in "J. K. Author, "Title," year, arXiv:number." form; every entry is cited
  citations      in text as separate brackets: "[1], [2]" (never ranges "[1]-[4]" or "[1,2]")
  sentences      no sentence starts with a numeral (style manual practice)
  ai disclosure  Acknowledgment names the AI system and the extent of use (IEEE AI policy)
  figures        every exported figure raster is >= 300 dpi RGB at 88.9 mm or 182 mm; vector PDF present
  placeholders   counted (NOTE): must be zero before submission
"""
import json
import os
import re
import sys


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if args else 2)
    root = args[0]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)

    def opt(n, d):
        return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
    md_rel = opt("--md", None)
    if not md_rel:
        try:
            md_rel = json.load(open(os.path.join(root, "_logs", "state.json")))["artifacts"]["manuscript"]
        except Exception:  # noqa: BLE001
            md_rel = "draft/manuscript.md"
    refs_rel = opt("--refs", md_rel.replace("manuscript", "references").replace(".md", ".md"))
    md = open(os.path.join(root, md_rel), encoding="utf-8").read()
    nums = os.path.join(root, "synthesis", "numbers.json")
    N = json.load(open(nums)) if os.path.exists(nums) else {}
    md = re.sub(r"\{\{n:([A-Za-z0-9_]+)\}\}", lambda m: str(N.get(m.group(1), "0")), md)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import front_matter as _fm
    md, _ = _fm.substitute(md, root)
    out = []

    def r(res, name, detail=""):
        out.append((res, name, detail)); print(f"{res:4} {name}" + (f" - {detail}" if detail else ""))

    ab = re.search(r"(?m)^ABS:\s*(.*)$", md)
    if ab:
        t = ab.group(1)
        w = len(t.split())
        bad = []
        if "[" in t or "@" in t: bad.append("citation/bracket")
        if re.search(r"[=\u2211\u221a\\^]", t): bad.append("equation symbol")
        abbr = sorted(set(re.findall(r"\b[A-Z]{2,}\b", t)))
        if abbr: bad.append(f"abbreviations {abbr}")
        r("PASS" if w <= 250 and not bad else "FAIL", "abstract: single paragraph <= 250 words, self-contained", f"{w} words" + (f"; {bad}" if bad else ""))
    else:
        r("FAIL", "abstract present (line starting 'ABS:')")
    ix = re.search(r"(?m)^IDX:\s*(.*)$", md)
    k = [x for x in re.split(r",", ix.group(1)) if x.strip()] if ix else []
    r("PASS" if 3 <= len(k) <= 5 else "FAIL", "index terms: 3-5", f"{len(k)} terms")
    title = re.search(r"(?m)^#\s+(.*)$", md).group(1)
    r("PASS" if not re.search(r"\b(new|novel)\b", title, re.I) and not re.search(r"[=\u2211\\^]", title) else "FAIL", "title avoids 'new'/'novel' and maths", title[:70])
    heads = [h.lower() for h in re.findall(r"(?m)^## (.*)$", md)]
    need = ["introduction", "methodology", "discussion", "conclusion"]
    miss = [n for n in need if not any(h.startswith(n) for h in heads)]
    r("PASS" if not miss else "FAIL", "sections: Introduction, Methodology, Discussion, Conclusion", f"missing {miss}" if miss else "")
    cited = []
    for g in re.findall(r"\[@([^\]]+)\]", md):
        cited += [x.strip().lstrip("@") for x in re.split(r"[;,]\s*@?", g) if x.strip()]
    multi = [g for g in re.findall(r"\[@([^\]]+)\]", md) if re.search(r"[;,]", g)]
    r("PASS" if not multi else "FAIL", "citations: one source per bracket (renders as [1], [2], never [1,2] or a range)", f"{len(multi)} multi-source brackets" if multi else "")
    rp = os.path.join(root, refs_rel)
    if os.path.exists(rp):
        refs = open(rp, encoding="utf-8").read()
        ent = re.findall(r"(?m)^\[(\d+)\] (.*?) <!-- @(\S+) -->", refs)
        ids = {e[2] for e in ent}
        r("PASS" if ids == set(cited) else "FAIL", "references: every cited source has an entry and every entry is cited", f"cited {len(set(cited))}, entries {len(ids)}")
        over = []
        for n, text, k2 in ent:
            au = text.split("\u201c")[0]
            count = len(re.findall(r"\b[A-Z]\.(?:\s[A-Z]\.)*\s[A-Z][A-Za-z\-\u2019']+", au))
            if count > 6 and "et al." not in au: over.append(n)
        r("PASS" if not over else "FAIL", "references: <= 6 authors listed, else 'et al.'", f"too many: {over}" if over else "")
        badfmt = [n for n, text, _ in ent if not re.search(r"\u201c.+,\u201d \d{4}, arXiv:\d{4}\.\d{4,5}v\d+\.", text)]
        r("PASS" if not badfmt else "FAIL", "references: arXiv format J. K. Author, \"Title,\" year, arXiv:number.", f"bad: {badfmt}" if badfmt else f"{len(ent)} entries")
        pub = [n for n, text, _ in ent if "Published version" in text]
        r("NOTE", "references with a published version of record (IEEE says cite that, not arXiv): verify by hand", f"entries {pub}" if pub else "none")
    else:
        r("FAIL", "references file present", refs_rel)
    starts = []
    body = re.sub(r"(?m)^(ABS|IDX|AUTH|FN):.*$", "", md)
    body = re.sub(r"(?m)^\|.*$", "", body)
    for para in re.split(r"\n\s*\n", body):
        para = para.strip()
        if para.startswith(("#", "{{", "!", "*TABLE", "*Fig", "-", "```")) or not para:
            continue
        for s in re.split(r"(?<!Fig\.)(?<!No\.)(?<!Eq\.)(?<!al\.)(?<=[.!?])\s+", para):
            if re.match(r"\d", s.strip()): starts.append(s.strip()[:50])
    r("PASS" if not starts else "FAIL", "no sentence starts with a numeral", f"{starts[:3]}" if starts else "")
    ack = re.search(r"(?ms)^## Acknowledg\w*\n(.*?)(?=^## |\Z)", md)
    ok = bool(ack) and re.search(r"AI|language-model", ack.group(1)) and re.search(r"System:", ack.group(1)) and re.search(r"Extent:", ack.group(1))
    r("PASS" if ok else "FAIL", "AI disclosure in Acknowledgment names the system and the extent of use")
    ex = os.path.join(root, "draft", "figures", "export", "export-report.md")
    if os.path.exists(ex):
        t = open(ex, encoding="utf-8").read()
        rows = [l for l in t.splitlines() if l.startswith("| 0")]
        bad = [l.split("|")[1].strip() for l in rows if not l.rstrip().endswith("OK |")]
        r("PASS" if rows and not bad else "FAIL", "figures: exported rasters 300 dpi RGB at IEEE widths, text >= 8 pt, vector PDF", f"{len(rows)} files; bad: {bad}" if bad else f"{len(rows)} files")
    else:
        r("FAIL", "figures exported (run tools/export_figures.py)")
    ph = md.count("PLACEHOLDER")
    try:
        _du = _fm.defaults_in_use(root)
    except Exception:  # noqa: BLE001
        _du = []
    if _du:
        r("NOTE", "DEFAULT IN USE (stand-in identity, replace before a real submission)", ", ".join(f"{k}={v}" for k, v in _du))
    r("NOTE", "PLACEHOLDER strings remaining (must be 0 before submission)", str(ph))
    sys.exit(1 if any(o[0] == "FAIL" for o in out) else 0)


if __name__ == "__main__":
    main()
