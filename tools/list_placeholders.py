#!/usr/bin/env python3
"""List what the researcher still has to supply, field by field.

Usage: list_placeholders.py <project-dir> [--json] [--raw] [--strict]
Looks at the current manuscript and cover letter (state.json -> artifacts.manuscript / cover_letter):
  * {{p:key}} fields whose answer is missing in project.md `front:`  -> "set front.<key>: <what to give>"
  * any leftover literal [PLACEHOLDER ...] text typed into the files (--raw lists them with file:line)
Stand-in defaults (author "John Smith", e-mail "John_Smith@nowhere.com", set by the researcher) are NOT outstanding
fields, because the documents print them; they are listed as "DEFAULT IN USE" and make `--strict` exit 1.
Exit 0 if nothing is outstanding (open-venue tolerates an empty journal_name), 1 otherwise;
with --strict also 1 while any stand-in default is in use (use this before a real submission).
To answer: python tools/front_matter.py <project-dir> --set key="value"   (see: front_matter.py --fields)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_matter as FM  # noqa: E402


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if args else 2)
    root = args[0]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)
    try:
        art = json.load(open(os.path.join(root, "_logs", "state.json"))).get("artifacts", {})
    except Exception:  # noqa: BLE001
        art = {}
    files = [art.get("manuscript", "draft/manuscript.md"), art.get("cover_letter", "submission/cover-letter.md")]
    front = FM.read_front(root)
    ov = FM.open_venue(root)
    used, literal = {}, []
    for f in files:
        p = os.path.join(root, f)
        if not os.path.exists(p):
            continue
        for i, ln in enumerate(open(p, encoding="utf-8"), 1):
            for m in re.finditer(r"\{\{p:([A-Za-z0-9_]+)\}\}", ln):
                used.setdefault(m.group(1), []).append(f"{f}:{i}")
            for m in re.finditer(r"\[PLACEHOLDER[^\]]*\]", ln):
                literal.append({"file": f, "line": i, "text": m.group(0)})
    need = []
    for key, label, req, desc, _ in FM.FIELDS:
        if key not in used:
            continue
        if str(front.get(key, "")).strip():
            continue
        if req is False or (req == "unless_open_venue" and ov) or key == "date":
            continue
        if FM.default_for(key, front):
            continue                       # a researcher-specified stand-in is printed instead
        need.append({"field": key, "give": desc, "used_in": used[key]})
    unknown = sorted(set(used) - set(FM.KEYS))
    dflt = [{"field": k, "value": v, "used_in": used[k]} for k, v in FM.defaults_in_use(root) if k in used]
    if "--json" in sys.argv:
        print(json.dumps({"missing_fields": need, "defaults_in_use": dflt, "unknown_fields": unknown, "literal_placeholders": literal}, indent=1))
    else:
        if need:
            print("Fields only you can supply (answer with: python tools/front_matter.py <project> --set key=\"value\"):")
            for n in need:
                print(f"  {n['field']:22} {n['give']}   [used at {', '.join(n['used_in'][:3])}]")
        if dflt:
            print("DEFAULT IN USE (stand-in identity, not a real person; replace before a real submission):")
            for d in dflt:
                print(f"  {d['field']:22} {d['value']}   [used at {', '.join(d['used_in'][:3])}]")
        if unknown:
            print("Unknown {{p:...}} names (typo?):", unknown)
        if literal and "--raw" in sys.argv:
            for x in literal:
                print(f"{x['file']}:{x['line']}: {x['text']}")
        if literal and "--raw" not in sys.argv:
            print(f"{len(literal)} literal [PLACEHOLDER] text(s) typed into the files; use {{{{p:key}}}} fields instead (see --raw)")
        print(f"{len(need)} field(s) outstanding, {len(dflt)} stand-in default(s) in use, {len(literal)} literal placeholder(s)")
    strict = "--strict" in sys.argv
    sys.exit(1 if (need or unknown or literal or (strict and dflt)) else 0)


if __name__ == "__main__":
    main()
