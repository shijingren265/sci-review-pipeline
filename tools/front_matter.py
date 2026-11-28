#!/usr/bin/env python3
"""The front-matter facts only the researcher can supply, kept in ONE place: the `front:` block of project.md.

Usage:
  front_matter.py <project-dir>                      show every field: value / MISSING (and what is required)
  front_matter.py <project-dir> --init               add an empty `front:` block to project.md if absent
  front_matter.py <project-dir> --set key="value" [--set key2="value2" ...]
                                                     write answers into project.md (never touches anything else)
  front_matter.py <project-dir> --missing            print only missing REQUIRED fields; exit 1 if any
  front_matter.py --fields                           print the field table (also used by the skills)

Rules (the skills depend on them):
  * ONLY the researcher's own words go into these fields. An agent never invents an author, funder, DOI, tool
    version or journal. "None" / "The authors received no specific funding." are valid answers when the researcher
    says so.
  * The manuscript and cover letter write `{{p:key}}`; tools/render_manuscript.py replaces it with the value, or with
    a visible `[PLACEHOLDER: <what is needed> (set front.<key> in project.md)]` when the field is empty. So an
    unanswered field never stops the pipeline: it shows up in the output and in `tools/list_placeholders.py`.
  * `journal_name` is tolerated as empty while state.json has open_venue = true (no venue chosen yet).
  * DEFAULT IDENTITY (set by the researcher, 2026-11-29: "use default author as John Smith and email
    John_Smith@nowhere.com if nothing specified"): when `authors`, `corresponding_email` (and `corresponding_author`,
    which falls back to the first listed author) are empty, the documents print these defaults instead of a placeholder,
    so nothing hiccups. They are a STAND-IN, not a real person: every tool that reports (`front_matter.py`,
    `list_placeholders.py`, `render_manuscript.py`) says "DEFAULT IN USE", and `list_placeholders.py --strict` fails while
    any default is used. Replace them before any real submission. To change the defaults edit DEFAULTS below.
"""
import datetime as dt
import json
import os
import re
import sys

# key, label, required, description (what to ask), default text when empty and not required
FIELDS = [
    ("authors", "Author names", True, "Author names as they should appear, in order; separate authors with \";\" or \" and \" (a comma may belong to \"Surname, First\")", None),
    ("affiliations", "Affiliations", True, "Department, university or company, city, country for each author (keyed to the names)", None),
    ("corresponding_author", "Corresponding author", True, "Name of the corresponding author", None),
    ("corresponding_email", "Corresponding e-mail", True, "E-mail address of the corresponding author", None),
    ("orcid", "ORCID", False, "ORCID iD of the corresponding author (optional)", ""),
    ("funding", "Funding statement", True, "Full financial support for the work, or the statement that there was none", None),
    ("conflicts_of_interest", "Conflicts of interest", True, "Conflict-of-interest statement, or that there are none", None),
    ("prior_presentation", "Prior presentation", True, "Earlier presentation at a conference (name and DOI), or 'None'", None),
    ("prior_publication", "Prior publication / concurrent submission", True, "Whether the work is published or under review elsewhere, or 'None'", None),
    ("ai_tool_version", "AI tool name and version", True, "Exact name, version and model of the AI system(s) used (many publishers require this)", None),
    ("data_url", "Data / code repository and DOI", True, "Public repository URL and DOI for the data and scripts (deposit them first)", None),
    ("journal_name", "Journal name", "unless_open_venue", "Name of the journal (leave empty while no venue is chosen)", None),
    ("acknowledgments_extra", "People to thank", False, "People or funders to thank (optional)", ""),
    ("publication_dates", "Publication dates note", False, "Received/revised/accepted dates, if the venue asks (optional)", "Dates: not yet assigned."),
    ("date", "Date of the cover letter", False, "Date to print on the cover letter (default: the day the file is rendered)", None),
]
KEYS = [f[0] for f in FIELDS]

# Researcher-specified stand-ins (see docstring). Used ONLY when the field is empty.
DEFAULTS = {
    "authors": "John Smith",
    "corresponding_email": "John_Smith@nowhere.com",
}
# corresponding_author has no constant: it falls back to the first name in `authors` (which may itself be the default).


def first_author(front):
    a = str(front.get("authors", "")).strip() or DEFAULTS["authors"]
    # Authors are separated by ";" or " and " (a comma is NOT a separator: it may belong to "Surname, First").
    # A plain comma list "Ada Lovelace, Alan Turing" therefore yields the whole string: in that case the researcher must
    # set corresponding_author explicitly. We do not guess.
    first = re.split(r"\s*(?:;| and )\s*", a)[0].strip()
    if "," in first and len([t for t in first.split(",") if t.strip()]) > 2:
        return first.split(",")[0].strip()     # clearly a comma list of 3+ names
    return first


def ambiguous_authors(front):
    """True when `authors` is a two-part comma string such as "Ada Lovelace, Alan Turing": it could be two people or
    one "Surname, First". We do not guess: the caller must tell the researcher to set corresponding_author (or use ';')."""
    a = str(front.get("authors", "")).strip()
    if not a or ";" in a or " and " in a:
        return False
    parts = [t.strip() for t in a.split(",") if t.strip()]
    return len(parts) == 2 and all(" " in t for t in parts)


def default_for(key, front):
    """The stand-in value for an empty field, or None when the field has no default."""
    if key == "corresponding_author":
        if ambiguous_authors(front):
            return None            # never guess between two people and "Surname, First": the placeholder is shown instead
        return first_author(front)
    return DEFAULTS.get(key)


def defaults_in_use(root):
    """List of (key, value) for fields that are empty and therefore printed with a stand-in."""
    f = read_front(root)
    return [(k, default_for(k, f)) for k in ("authors", "corresponding_author", "corresponding_email")
            if not str(f.get(k, "")).strip() and default_for(k, f)]


def project_path(root):
    return os.path.join(root, "project.md")


def _split(text):
    m = re.match(r"(---\n)(.*?)(\n---\n?)(.*)", text, re.S)
    return (m.group(1), m.group(2), m.group(3), m.group(4)) if m else (None, None, None, text)


def _unquote(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        try:
            return json.loads(v)
        except Exception:  # noqa: BLE001
            return v[1:-1]
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1]
    return v


def read_front(root):
    """Return {key: value} from the `front:` block of project.md (missing file/block -> {})."""
    p = project_path(root)
    if not os.path.exists(p):
        return {}
    _, head, _, _ = _split(open(p, encoding="utf-8").read())
    if head is None:
        return {}
    out, inside = {}, False
    for ln in head.split("\n"):
        if re.match(r"^front:\s*$", ln):
            inside = True; continue
        if inside:
            m = re.match(r"^  ([A-Za-z0-9_]+):\s*(.*)$", ln)
            if m:
                out[m.group(1)] = _unquote(m.group(2))
            elif ln.strip() and not ln.startswith(" "):
                inside = False
    return out


def open_venue(root):
    try:
        return bool(json.load(open(os.path.join(root, "_logs", "state.json"))).get("open_venue"))
    except Exception:  # noqa: BLE001
        return False


def missing_required(root):
    f = read_front(root)
    ov = open_venue(root)
    out = []
    for key, label, req, desc, _ in FIELDS:
        if not str(f.get(key, "")).strip():
            if key == "corresponding_author" and ambiguous_authors(f):
                out.append(key); continue     # do not guess between "Ada Lovelace, Alan Turing" and one person
            if default_for(key, f):
                continue          # a researcher-specified default stands in: not missing, but reported as DEFAULT
            if req is True or (req == "unless_open_venue" and not ov):
                out.append(key)
    return out


def placeholder_text(key):
    for k, label, req, desc, d in FIELDS:
        if k == key:
            return f"[PLACEHOLDER: {desc} (set front.{key} in project.md)]"
    return f"[PLACEHOLDER: unknown field {key}]"


def value_for(key, front, root=None):
    """Value to print for {{p:key}}: researcher's value, else default, else a visible placeholder."""
    v = str(front.get(key, "")).strip()
    if v:
        return v
    spec = next((f for f in FIELDS if f[0] == key), None)
    if spec is None:
        return None
    dflt = default_for(key, front)
    if dflt:
        return dflt
    if key == "date":
        d = dt.date.today()
        return f"{d.day} {d.strftime('%B %Y')}"
    if key == "journal_name" and root is not None and open_venue(root):
        return "[journal name: not chosen yet]"
    if spec[2] is False:
        return spec[4]
    return placeholder_text(key)


def substitute(md, root):
    """Replace {{p:key}}; return (text, unknown_keys). Unknown keys are left in place (caller decides)."""
    front = read_front(root)
    unknown = []

    def r(m):
        k = m.group(1).strip()
        v = value_for(k, front, root)
        if v is None:
            unknown.append(k); return m.group(0)
        return v
    return re.sub(r"\{\{p:([A-Za-z0-9_]+)\}\}", r, md), sorted(set(unknown))


def init_block(root):
    p = project_path(root)
    if not os.path.exists(p):
        print(f"ERROR: {p} not found (run module 01 first)", file=sys.stderr); sys.exit(2)
    t = open(p, encoding="utf-8").read()
    pre, head, post, body = _split(t)
    if head is None:
        print("ERROR: project.md has no front-matter block", file=sys.stderr); sys.exit(2)
    if re.search(r"(?m)^front:\s*$", head):
        print("front block already present"); return
    block = "front:\n" + "\n".join(f'  {k}: ""' for k in KEYS)
    open(p, "w", encoding="utf-8").write(pre + head.rstrip("\n") + "\n" + block + post + body)
    print("added an empty front: block with", len(KEYS), "fields to project.md")


def set_fields(root, pairs):
    bad = [k for k, _ in pairs if k not in KEYS]
    if bad:
        print(f"ERROR: unknown field(s) {bad}; valid: {KEYS}", file=sys.stderr); sys.exit(2)
    p = project_path(root)
    if not os.path.exists(p):
        print(f"ERROR: {p} not found", file=sys.stderr); sys.exit(2)
    t = open(p, encoding="utf-8").read()
    pre, head, post, body = _split(t)
    if head is None:
        print("ERROR: project.md has no front-matter block", file=sys.stderr); sys.exit(2)
    cur = read_front(root)
    cur.update({k: v for k, v in pairs})
    lines = head.split("\n")
    out, skip = [], False
    for ln in lines:
        if re.match(r"^front:\s*$", ln):
            skip = True; continue
        if skip and (ln.startswith("  ") or not ln.strip()):
            continue
        skip = False
        out.append(ln)
    block = "front:\n" + "\n".join(f"  {k}: {json.dumps(str(cur.get(k, '')), ensure_ascii=False)}" for k in KEYS)
    new = pre + "\n".join(out).rstrip("\n") + "\n" + block + post + body
    open(p, "w", encoding="utf-8").write(new)
    print("set:", ", ".join(k for k, _ in pairs))


def show(root):
    f = read_front(root)
    ov = open_venue(root)
    print(f"project: {root}   open_venue: {ov}\n")
    miss = 0
    for key, label, req, desc, d in FIELDS:
        v = str(f.get(key, "")).strip()
        need = req is True or (req == "unless_open_venue" and not ov)
        tag = "required" if need else ("optional" if req is False else "needed once a venue is chosen")
        if v:
            print(f"  OK       {key:22} {v[:70]}")
        elif default_for(key, f):
            print(f"  DEFAULT  {key:22} {default_for(key, f)}   <- stand-in in use; replace before a real submission")
        else:
            miss += 1 if need else 0
            print(f"  {'MISSING ' if need else 'empty   '} {key:22} ({tag}) {desc}")
    if ambiguous_authors(f) and not str(f.get("corresponding_author", "")).strip():
        print("\nWARNING: `authors` is a two-part comma string; the corresponding author cannot be derived safely. "
              "Separate authors with ';' or ' and ', or set corresponding_author explicitly.")
    du = defaults_in_use(root)
    print(f"\n{miss} required field(s) missing" + (f"; {len(du)} stand-in default(s) in use: {', '.join(k for k, _ in du)}" if du else ""))


def main():
    argv = sys.argv[1:]
    if "--fields" in argv:
        for key, label, req, desc, d in FIELDS:
            d = DEFAULTS.get(key) or ("first listed author" if key == "corresponding_author" else "")
            print(f"{key:22} {'required' if req is True else ('required once a venue is chosen' if req == 'unless_open_venue' else 'optional'):32} {desc}" + (f"  [default: {d}]" if d else ""))
        return
    args = [a for a in argv if not a.startswith("--") and "=" not in a]
    if not args or argv[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if args or argv else 2)
    root = args[0]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)
    pairs = []
    i = 0
    while i < len(argv):
        if argv[i] == "--set" and i + 1 < len(argv):
            k, _, v = argv[i + 1].partition("=")
            pairs.append((k.strip(), v)); i += 2
        else:
            i += 1
    if "--init" in argv:
        init_block(root)
    if pairs:
        set_fields(root, pairs)
    if "--missing" in argv:
        m = missing_required(root)
        for k in m:
            print(f"MISSING {k}: {next(f[3] for f in FIELDS if f[0] == k)}")
        for k, v in defaults_in_use(root):
            print(f"DEFAULT {k}: {v} (stand-in; replace before a real submission)")
        print(f"{len(m)} required field(s) missing")
        sys.exit(1 if m else 0)
    if not pairs and "--init" not in argv:
        show(root)


if __name__ == "__main__":
    main()
