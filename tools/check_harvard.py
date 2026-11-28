#!/usr/bin/env python3
"""Mechanical check of a manuscript against the GENERIC author-year ("Harvard") rules of this pipeline.

IMPORTANT: there is no single Harvard standard. These rules are defined by this tool (see render_manuscript.py
--style harvard) so that a paper with no chosen venue is internally consistent. They are NOT a journal's rules.
When a venue is chosen, re-render and re-check against that venue instead.

Usage: check_harvard.py <project-dir> [--md draft/manuscript.v4.md] [--refs draft/references.v4.harvard.md]
Rules (PASS / FAIL / NOTE; exit 1 on any FAIL):
  abstract        present (line 'ABS:'), single paragraph, <= 300 words, no citations
  keywords        3-8
  sections        Introduction, Methodology (or Methods), Discussion, Conclusion present
  neutral wording no venue-specific wording in the body ("IEEE", "Frontiers", "Elsevier", "Springer", "ACM")
                  except where the sentence names venues generically (allowed: the Acknowledgment sentence)
  references      every cited id has an entry, every entry is cited, alphabetical, year in brackets after authors,
                  preprints carry arXiv number, URL and access date
  citations       in text only as (Surname et al., Year) / (Surname and Surname, Year); no "[n]" left over
  numbers         no unresolved {{n:key}} and no key missing from synthesis/numbers.json
  ai disclosure   Acknowledgment names the system and the extent of use
  figures         exported rasters 300 dpi RGB with vector PDF present (export-report.md all OK)
  placeholders    counted (NOTE): must be zero before submission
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
    refs_rel = opt("--refs", None)
    if not refs_rel:
        import glob
        c = sorted(glob.glob(os.path.join(root, "draft", "references*harvard*.md")))
        refs_rel = os.path.relpath(c[-1], root) if c else "draft/references.md"
    raw = open(os.path.join(root, md_rel), encoding="utf-8").read()
    N = {}
    npath = os.path.join(root, "synthesis", "numbers.json")
    if os.path.exists(npath):
        N = json.load(open(npath))
    missing_keys = sorted({k for k in re.findall(r"\{\{n:([A-Za-z0-9_]+)\}\}", raw) if k not in N})
    md = re.sub(r"\{\{n:([A-Za-z0-9_]+)\}\}", lambda m: str(N.get(m.group(1), "0")), raw)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import front_matter as _fm
    md, _ = _fm.substitute(md, root)
    out = []

    def r(res, name, detail=""):
        out.append(res); print(f"{res:4} {name}" + (f" - {detail}" if detail else ""))

    ab = re.search(r"(?m)^ABS:\s*(.*)$", md)
    if ab:
        w = len(ab.group(1).split())
        r("PASS" if w <= 300 and "[@" not in ab.group(1) else "FAIL", "abstract: one paragraph <= 300 words, no citations", f"{w} words")
    else:
        r("FAIL", "abstract present")
    ix = re.search(r"(?m)^IDX:\s*(.*)$", md)
    k = [x for x in (ix.group(1).split(",") if ix else []) if x.strip()]
    r("PASS" if 3 <= len(k) <= 8 else "FAIL", "keywords 3-8", f"{len(k)}")
    heads = [h.lower() for h in re.findall(r"(?m)^## (.*)$", md)]
    miss = [n for n in ("introduction", "method", "discussion", "conclusion") if not any(h.startswith(n) for h in heads)]
    r("PASS" if not miss else "FAIL", "sections: Introduction, Method(ology), Discussion, Conclusion", f"missing {miss}" if miss else "")
    body = re.sub(r"(?ms)^## Acknowledg\w*\n.*?(?=^## |\Z)", "", md)
    venue = re.findall(r"\b(IEEE|Frontiers|Elsevier|Springer|ACM|MDPI|PLOS)\b", body)
    r("PASS" if not venue else "FAIL", "venue-neutral wording outside the Acknowledgment", f"found {sorted(set(venue))}" if venue else "")
    r("PASS" if not missing_keys else "FAIL", "numbers: every {{n:key}} exists in synthesis/numbers.json", f"unknown {missing_keys}" if missing_keys else "")
    cited = []
    for g in re.findall(r"\[@([^\]]+)\]", md):
        cited += [x.strip().lstrip("@") for x in re.split(r"[;,]\s*@?", g) if x.strip()]
    rp = os.path.join(root, refs_rel)
    if os.path.exists(rp):
        t = open(rp, encoding="utf-8").read()
        ent = re.findall(r"(?m)^(.+?) <!-- @(\S+) -->$", t)
        ids = [e[1] for e in ent]
        r("PASS" if set(ids) == set(cited) else "FAIL", "references: every cited source has an entry and every entry is cited", f"cited {len(set(cited))}, entries {len(set(ids))}")
        keys = [e[0].lower() for e in ent]
        r("PASS" if keys == sorted(keys) else "FAIL", "references: alphabetical by first author")
        bad = [i for e, i in ent if not re.search(r"\((\d{4})\) '.+', arXiv preprint arXiv:\d{4}\.\d{4,5}v\d+\. Available at: https://arxiv\.org/abs/\S+ \(Accessed: .+\)\.", e)]
        r("PASS" if not bad else "FAIL", "references: (Year) 'Title', arXiv preprint arXiv:ID. Available at: URL (Accessed: date).", f"bad {bad}" if bad else f"{len(ent)} entries")
        pub = [i for e, i in ent if "Published version" in e]
        r("NOTE", "entries that also have a published version (a venue may require citing it instead)", f"{pub}" if pub else "none")
    else:
        r("FAIL", "references file present", refs_rel)
    left = re.findall(r"\[\d+\]", re.sub(r"\[@[^\]]+\]", "", body))
    r("PASS" if not left else "FAIL", "no numeric [n] citations in text", f"{left[:3]}" if left else "")
    ack = re.search(r"(?ms)^## Acknowledg\w*\n(.*?)(?=^## |\Z)", md)
    ok = bool(ack) and "System:" in ack.group(1) and "Extent:" in ack.group(1)
    r("PASS" if ok else "FAIL", "AI disclosure names the system and the extent of use")
    ex = os.path.join(root, "draft", "figures", "export", "export-report.md")
    if os.path.exists(ex):
        rows = [l for l in open(ex, encoding="utf-8").read().splitlines() if l.startswith("| 0")]
        bad = [l.split("|")[1].strip() for l in rows if not l.rstrip().endswith("OK |")]
        r("PASS" if rows and not bad else "FAIL", "figures exported 300 dpi RGB + vector PDF", f"{len(rows)} files" + (f"; bad {bad}" if bad else ""))
    else:
        r("FAIL", "figures exported")
    try:
        _du = _fm.defaults_in_use(root)
    except Exception:  # noqa: BLE001
        _du = []
    if _du:
        r("NOTE", "DEFAULT IN USE (stand-in identity, replace before a real submission)", ", ".join(f"{k}={v}" for k, v in _du))
    r("NOTE", "PLACEHOLDER strings remaining (must be 0 before submission)", str(md.count("PLACEHOLDER")))
    sys.exit(1 if "FAIL" in out else 0)


if __name__ == "__main__":
    main()
