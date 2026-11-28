#!/usr/bin/env python3
"""Render a Markdown manuscript with [@paper-id] citations into numbered-citation HTML.

Usage:
  render_manuscript.py <project-dir> --in draft/manuscript.md --out draft/manuscript.html
                       [--refs draft/references.md] [--title "..."] [--check-online]

What it does (stdlib only; replaces the pandoc step):
  1. Finds every [@id] / [@id1; @id2] citation; numbers sources in order of first appearance.
  2. Writes the reference list to --refs (default draft/references.md). Each entry is
     "[n] @<id> - Authors. Title. <venue-or-arXiv>, <year>." built ONLY from project metadata
     (search/raw.json, search/results.csv). Never invents a field: missing metadata -> UNKNOWN.
  3. Replaces a line `{{include: path/relative/to/project}}` with that file's content (used for the
     generated tables), then converts Markdown to HTML: headings, paragraphs, bullet/numbered lists, bold/italic/code,
     links, images, blockquotes, and pipe tables (rendered as three-line tables: top rule, header
     rule, bottom rule, no vertical rules).
  4. --check-online: HEAD-checks https://arxiv.org/abs/<id> for every cited arXiv id (1 request / 3 s)
     and reports ids that do not resolve; also looks up every published-version DOI in Crossref and
     compares titles. A failure exits 3.
Exit codes: 0 ok, 1 an [@id] has no metadata, 2 usage/IO error, 3 online check failed.
"""
import csv
import html
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CITE = re.compile(r"\[@([^\]]+)\]")
CSS = """
body{font-family:Georgia,'Times New Roman',serif;max-width:46em;margin:2em auto;padding:0 1em;line-height:1.5;color:#111}
h1{font-size:1.6em;line-height:1.2}h2{font-size:1.25em;margin-top:1.6em}h3{font-size:1.05em}
table{border-collapse:collapse;margin:1em 0;width:100%;font-size:.88em}
table{border-top:2px solid #000;border-bottom:2px solid #000}
th{border-bottom:1px solid #000;text-align:left;padding:.3em .5em}td{padding:.25em .5em;vertical-align:top}
figure{margin:1.2em 0}figcaption{font-size:.9em}img{max-width:100%}
sup.c a{text-decoration:none}.refs li{margin:.3em 0}.note{border-left:3px solid #999;padding-left:.8em;color:#333}
code{background:#f3f3f3;padding:0 .2em}
"""


RETRIEVED = ["(date not recorded)"]


def load_meta(root):
    meta = {}
    raw = os.path.join(root, "search", "raw.json")
    if os.path.exists(raw):
        _d = json.load(open(raw, encoding="utf-8"))
        try:
            import datetime as _dt
            _t = _dt.datetime.fromisoformat(_d["retrieved"])
            RETRIEVED[0] = f"{_t.day} {_t.strftime('%B %Y')}"
        except Exception:  # noqa: BLE001
            pass
        for r in _d["records"]:
            meta[r["arxiv_id"]] = {"authors": r["authors"], "title": r["title"], "year": r["year"],
                                   "doi": r.get("doi_published")}
    res = os.path.join(root, "search", "results.csv")
    if os.path.exists(res):
        for r in csv.DictReader(open(res, encoding="utf-8")):
            m = meta.setdefault(r["arxiv_id"], {"authors": r["authors_full"].split("; "), "title": r["title"],
                                                "year": r["year"], "doi": None})
            m["citations"] = r["citations"]
    return meta


def load_versions(root):
    """{arxiv_id: (version, year_of_version)} from synthesis/survey-matrix.csv, if present."""
    out = {}
    p = os.path.join(root, "synthesis", "survey-matrix.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            m = re.search(r"(\d{4})\s*$", r.get("arxiv_date", ""))
            out[r["paper_id"]] = (r.get("arxiv_version", ""), m.group(1) if m else "")
    return out


def surname(name):
    t = name.replace(",", " ").split()
    return t[-1] if t else "UNKNOWN"


def initials(name):
    t = name.replace(",", " ").split()
    return "".join(g[0].upper() + "." for g in t[:-1] if g and g[0].isalpha())


def ay_cite(authors, year):
    a = [surname(x) for x in authors] or ["UNKNOWN"]
    if len(a) == 1:
        return f"{a[0]}, {year}"
    if len(a) == 2:
        return f"{a[0]} and {a[1]}, {year}"
    return f"{a[0]} et al., {year}"


def ay_reference(m, k, ver, year):
    au = m["authors"] or ["UNKNOWN"]
    names = [f"{surname(x)}, {initials(x)}".rstrip() for x in au[:6]]
    if len(au) > 6:
        astr = ", ".join(names) + ", et al."
    elif len(names) == 1:
        astr = names[0]
    else:
        astr = ", ".join(names[:-1]) + ", and " + names[-1]
    s = f"{astr} ({year}). {m['title']}. arXiv [Preprint]. arXiv:{k}{ver}. doi: 10.48550/arXiv.{k}"
    if m.get("doi"):
        s += f". Published version: doi: {m['doi']}"
    return s


def hv_names(authors):
    au = authors or ["UNKNOWN"]
    nm = [f"{surname(x)}, {initials(x)}".rstrip() for x in au[:3]]
    if len(au) > 3:
        return nm[0] + " et al."
    if len(nm) == 1:
        return nm[0]
    return ", ".join(nm[:-1]) + " and " + nm[-1]


def hv_reference(m, k, ver, year):
    e = (f"{hv_names(m['authors'])} ({year}) '{m['title']}', arXiv preprint arXiv:{k}{ver}. "
         f"Available at: https://arxiv.org/abs/{k}{ver} (Accessed: {RETRIEVED[0]}).")
    if m.get("doi"):
        e += f" Published version: https://doi.org/{m['doi']}."
    return e


def merge_adjacent_cites(md):
    """[@a], [@b]  and  [@a][@b]  ->  [@a; @b]  (needed for author-year styles)."""
    pat = re.compile(r"\[@[^\]]+\](?:(?:,|;|\s)\s*\[@[^\]]+\])+")

    def m(mo):
        ks = re.findall(r"@([A-Za-z0-9_.\-/]+)", mo.group(0))
        return "[" + "; ".join("@" + k for k in dict.fromkeys(ks)) + "]"
    return pat.sub(m, md)


def fmt_authors(a):
    if not a:
        return "UNKNOWN"
    if len(a) <= 3:
        return ", ".join(a)
    return f"{a[0]}, {a[1]}, {a[2]} et al."


def cited_ids(text):
    order = []
    for grp in CITE.findall(text):
        for k in re.split(r"[;,]\s*@?", grp):
            k = k.strip().lstrip("@")
            if k and k not in order:
                order.append(k)
    return order


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2">', s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+|[^)]+\.(?:html|md|svg|csv))\)", r'<a href="\2">\1</a>', s)
    return s


def split_row(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]



def roman(n):
    out = ""
    for v, r in [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= v:
            out += r; n -= v
    return out


def ieee_name(name):
    t = name.replace(",", " ").split()
    if not t:
        return "UNKNOWN"
    ini = " ".join(g[0].upper() + "." for g in t[:-1] if g and g[0].isalpha())
    return (ini + " " + t[-1]).strip()


def ieee_reference(m, k, ver, year):
    au = m["authors"] or ["UNKNOWN"]
    names = [ieee_name(x) for x in au]
    if len(names) > 6:
        astr = names[0] + " et al."
    elif len(names) == 1:
        astr = names[0]
    elif len(names) == 2:
        astr = names[0] + " and " + names[1]
    else:
        astr = ", ".join(names[:-1]) + ", and " + names[-1]
    e = f'{astr}, \u201c{m["title"]},\u201d {year}, arXiv:{k}{ver}.'
    if m.get("doi"):
        e += f" Published version (cite this instead if it is the version of record): doi: {m['doi']}."
    return e


def subst_numbers(md, root):
    path = os.path.join(root, "synthesis", "numbers.json")
    N = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    missing = []

    def r(m):
        k = m.group(1).strip()
        if k not in N:
            missing.append(k); return m.group(0)
        v = N[k]
        return f"{v:,}" if isinstance(v, int) and abs(v) >= 1000 else str(v)
    out = re.sub(r"\{\{n:([A-Za-z0-9_]+)\}\}", r, md)
    if missing:
        print(f"ERROR: unknown number keys (run tools/make_numbers.py): {sorted(set(missing))}", file=sys.stderr); sys.exit(1)
    return out



HV_CSS = """
@page{size:A4;margin:25mm}
body{font-family:Georgia,'Times New Roman',serif;font-size:11pt;line-height:1.35;color:#000;max-width:none;margin:0}
.head{text-align:center;margin-bottom:10pt}.head h1{font-size:17pt;line-height:1.2;font-weight:bold;margin:0 0 8pt 0}
.head .au{font-size:11pt;margin:2pt 0}
.abs{font-size:10.5pt;text-align:justify;margin:8pt 0;text-indent:0}
h2{font-size:12.5pt;margin:16pt 0 4pt 0;break-after:avoid}h3{font-size:11pt;font-style:italic;margin:10pt 0 2pt 0;break-after:avoid}
p{margin:0 0 7pt 0;text-align:justify}
figure{margin:10pt 0;break-inside:avoid;text-align:center}figure img{max-width:100%}figcaption{font-size:9.5pt;text-align:left;margin-top:3pt}
table{border-collapse:collapse;width:100%;font-size:8.5pt;margin:6pt 0 10pt 0;border-top:1.5pt solid #000;border-bottom:1.5pt solid #000;break-inside:avoid-page}
caption{caption-side:top;font-size:9.5pt;text-align:left;padding:4pt 0 3pt 0;font-weight:bold}
th{border-bottom:0.75pt solid #000;text-align:left;padding:2pt 4pt}td{padding:2pt 4pt;vertical-align:top}tr{break-inside:avoid}
.refs p{text-indent:-0.35in;margin:0 0 5pt 0.35in;text-align:left;font-size:10pt}
.fn{font-size:9pt;border-top:0.5pt solid #000;margin-top:8pt;padding-top:3pt}
a{color:#000;text-decoration:none}
"""

ROOT = ["."]

IEEE_CSS = """
@page{size:8.5in 11in;margin:0.75in 0.67in}
body{font-family:'Times New Roman',Times,serif;font-size:9.5pt;line-height:1.22;color:#000;max-width:none;margin:0;padding:0}
.paper{column-count:2;column-gap:0.16in;text-align:justify;hyphens:auto}
.head{column-span:all;text-align:center;margin-bottom:8pt}
.head h1{font-size:20pt;line-height:1.15;font-weight:normal;margin:0 0 8pt 0}
.head .au{font-size:11pt;margin:2pt 0}
.abs{column-span:all;font-weight:bold;font-size:9pt;text-align:justify;margin:6pt 0 4pt 0}
.abs i{font-weight:bold}
h2{font-size:9.5pt;font-weight:normal;text-transform:uppercase;text-align:center;margin:10pt 0 4pt 0;break-after:avoid}
h3{font-size:9.5pt;font-weight:normal;font-style:italic;margin:6pt 0 2pt 0;break-after:avoid}
p{margin:0 0 4pt 0;text-indent:0.17in}
figure{margin:6pt 0;break-inside:avoid;text-align:center}figure img{max-width:100%}
figcaption{font-size:8pt;text-align:justify;margin-top:2pt}
.wide{column-span:all}
table{border-collapse:collapse;width:100%;font-size:8pt;margin:3pt 0 6pt 0;border-top:1pt solid #000;border-bottom:1pt solid #000}
th{border-bottom:0.5pt solid #000;text-align:left;padding:1pt 3pt}td{padding:1pt 3pt;vertical-align:top}
caption{caption-side:top;font-size:8pt;text-align:center;text-transform:uppercase;padding:4pt 0 2pt 0}
.wide{column-span:all;break-inside:avoid-page}
table{break-inside:avoid-page}
tr{break-inside:avoid}
.refs{font-size:8pt;text-align:left;hyphens:manual}.refs p{text-indent:-0.3in;margin-left:0.3in;margin-bottom:2pt}
.fn{font-size:8pt;border-top:0.5pt solid #000;margin-top:6pt;padding-top:3pt;column-span:all;text-indent:0}
sup.c{font-size:inherit;vertical-align:baseline}sup.c a{color:#000;text-decoration:none}
a{color:#000;text-decoration:none}
"""

def ieee_layout(h):
    """Post-pass on the generated HTML for IEEE layout: Roman-numeral level-1 headings, A./B. level-2,
    title block + abstract + index terms spanning both columns, TABLE/Fig. captions."""
    out, n1, n2 = [], 0, 0
    lines = h.split("\n")
    for ln in lines:
        m = re.match(r"<h1>(.*)</h1>$", ln)
        if m:
            out.append('<div class="head"><h1>' + m.group(1) + "</h1>@@AUTHORS@@</div>"); continue
        m = re.match(r"<h2>(.*)</h2>$", ln)
        if m:
            t = m.group(1)
            if t.lower() in ("abstract", "index terms"):
                out.append(f"<!--{t}-->"); continue
            if re.match(r"(acknowledg|funding|author contrib|conflict|generative ai|data availability)", t.lower()):
                out.append(f"<h2>{t}</h2>"); continue
            t = re.sub(r"^\d+\.\s*", "", t)
            n1 += 1; n2 = 0
            out.append(f"<h2>{roman(n1)}. {t}</h2>"); continue
        m = re.match(r"<h3>(.*)</h3>$", ln)
        if m:
            n2 += 1; out.append(f"<h3>{chr(64 + n2)}. {re.sub(r'^[0-9.]+ *', '', m.group(1))}</h3>"); continue
        out.append(ln)
    h = "\n".join(out)
    # abstract block: <p><strong>Abstract</strong>—text</p> is written by the manuscript itself as paragraphs marked ABS:/IDX:
    h = re.sub(r"<p>ABS: (.*?)</p>", "<p class=\"abs\"><i>Abstract</i>\u2014\\1</p>", h, flags=re.S)
    h = re.sub(r"<p>IDX: (.*?)</p>", "<p class=\"abs\"><i>Index Terms</i>\u2014\\1</p>", h, flags=re.S)
    h = re.sub(r"<p>AUTH: (.*?)</p>", r'<p class="au">\1</p>', h, flags=re.S)
    # collect AUTH paragraphs into the head block
    auths = "".join(re.findall(r'<p class="au">.*?</p>', h, flags=re.S))
    h = re.sub(r'<p class="au">.*?</p>', "", h, flags=re.S)
    h = h.replace("@@AUTHORS@@", auths)
    # captions: figure captions are written as *Fig. N. text*; table captions as *TABLE N. text*
    def tab(m):
        return f'<p class="cap">TABLE {roman(int(m.group(1)))}<br>{m.group(2)}</p>'
    h = re.sub(r"<p><em>TABLE (\d+)\. (.*?)</em></p>", tab, h, flags=re.S)
    h = re.sub(r"\bTable (\d+)\b", lambda m: f"TABLE {roman(int(m.group(1)))}" if False else f"Table {roman(int(m.group(1)))}", h)
    # caption becomes the table's own <caption> so the two can never be separated across a page break
    def cap_in(m):
        return f'<div class="wide"><table><caption>{m.group(1)}</caption>{m.group(2)}</table></div>'
    h = re.sub(r'<p class="cap">(.*?)</p>\s*<table>(.*?)</table>', cap_in, h, flags=re.S)
    h = re.sub(r"<p>FN: (.*?)</p>", r'<p class="fn">\1</p>', h, flags=re.S)

    def fig(m):
        src = m.group(2)
        wide = False
        try:
            head = open(os.path.join(ROOT[0], "draft", src), encoding="utf-8").read(400)
            w = re.search(r'data-width-mm="([\d.]+)"', head)
            wide = bool(w) and float(w.group(1)) > 120
        except Exception:  # noqa: BLE001
            pass
        return f'<figure{" class=\"wide\"" if wide else ""}><img alt="{m.group(1)}" src="{src}">'
    h = re.sub(r'<figure><img alt="([^"]*)" src="([^"]*)">', fig, h)
    return h


def harvard_layout(h, style_roman=False):
    """Generic layout post-pass: numbered headings 1., 1.1; title block; abstract/keywords; 'Table n' captions."""
    out, n1, n2 = [], 0, 0
    for ln in h.split("\n"):
        m = re.match(r"<h1>(.*)</h1>$", ln)
        if m:
            out.append('<div class="head"><h1>' + m.group(1) + "</h1>@@AUTHORS@@</div>"); continue
        m = re.match(r"<h2>(.*)</h2>$", ln)
        if m:
            t = m.group(1)
            if re.match(r"(acknowledg|funding|author contrib|conflict|generative ai|data availability)", t.lower()):
                out.append(f"<h2>{t}</h2>"); continue
            n1 += 1; n2 = 0; out.append(f"<h2>{n1}. {re.sub(r'^[0-9]+[.]\\s*', '', t)}</h2>"); continue
        m = re.match(r"<h3>(.*)</h3>$", ln)
        if m:
            n2 += 1; out.append(f"<h3>{n1}.{n2} {m.group(1)}</h3>"); continue
        out.append(ln)
    h = "\n".join(out)
    h = re.sub(r"<p>ABS: (.*?)</p>", "<p class=\"abs\"><b>Abstract.</b> \\1</p>", h, flags=re.S)
    h = re.sub(r"<p>IDX: (.*?)</p>", "<p class=\"abs\"><b>Keywords:</b> \\1</p>", h, flags=re.S)
    h = re.sub(r"<p>AUTH: (.*?)</p>", r'<p class="au">\1</p>', h, flags=re.S)
    auths = "".join(re.findall(r'<p class="au">.*?</p>', h, flags=re.S))
    h = re.sub(r'<p class="au">.*?</p>', "", h, flags=re.S)
    h = h.replace("@@AUTHORS@@", auths)

    def cap_in(m):
        return f"<table><caption>Table {m.group(1)}. {m.group(2)}</caption>{m.group(3)}</table>"
    h = re.sub(r"<p><em>TABLE (\d+)\. (.*?)</em></p>\s*<table>(.*?)</table>", cap_in, h, flags=re.S)
    h = re.sub(r"<p>FN: (.*?)</p>", r'<p class="fn">\1</p>', h, flags=re.S)
    return h


def md_to_html(md):
    out, lines, i = [], md.split("\n"), 0
    para = []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            flush(); i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            flush(); lvl = len(m.group(1)); out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>"); i += 1; continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?\s*$", lines[i + 1]):
            flush(); head = split_row(ln); i += 2; body = []
            while i < len(lines) and lines[i].startswith("|"):
                body.append(split_row(lines[i])); i += 1
            t = ["<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"]
            for r in body:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            out.append("".join(t) + "</tbody></table>"); continue
        m = re.match(r"^\s*!\[([^\]]*)\]\(([^)]+)\)\s*$", ln)
        if m:
            flush()
            cap = ""
            if i + 1 < len(lines) and lines[i + 1].startswith("*") and lines[i + 1].rstrip().endswith("*"):
                cap = inline(lines[i + 1].strip().strip("*")); i += 1
            out.append(f'<figure><img alt="{html.escape(m.group(1))}" src="{m.group(2)}"><figcaption>{cap}</figcaption></figure>')
            i += 1; continue
        if re.match(r"^\s*[-*]\s+", ln):
            flush(); items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i])); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>"); continue
        if re.match(r"^\s*\d+\.\s+", ln):
            flush(); items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i])); i += 1
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>"); continue
        if ln.startswith(">"):
            flush(); q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i].lstrip("> ")); i += 1
            out.append('<blockquote class="note">' + inline(" ".join(q)) + "</blockquote>"); continue
        if ln.startswith("<!--"):
            i += 1; continue
        para.append(ln.strip()); i += 1
    flush()
    return "\n".join(out)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a:
        print(__doc__); sys.exit(2)

    def opt(name, default=None):
        return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

    root = a[0]
    ROOT[0] = root
    src = os.path.join(root, opt("--in", "draft/manuscript.md"))
    dst = os.path.join(root, opt("--out", "draft/manuscript.html"))
    refs_path = os.path.join(root, opt("--refs", "draft/references.md"))
    title = opt("--title", None)
    if not os.path.exists(src):
        print(f"ERROR: {src} not found", file=sys.stderr); sys.exit(2)
    md = open(src, encoding="utf-8").read()

    def _inc(m):
        f = os.path.join(root, m.group(1).strip())
        if not os.path.exists(f):
            print(f"ERROR: include not found: {f}", file=sys.stderr); sys.exit(2)
        return open(f, encoding="utf-8").read().rstrip("\n")
    md = re.sub(r"(?m)^\{\{include:\s*([^}]+)\}\}\s*$", _inc, md)
    meta = load_meta(root)
    ids = cited_ids(md)
    missing = [k for k in ids if k not in meta]
    if missing:
        print(f"ERROR: no metadata for cited ids: {missing}", file=sys.stderr); sys.exit(1)
    num = {k: n for n, k in enumerate(ids, 1)}
    style = opt("--style", "numeric")
    vers = load_versions(root)
    md = subst_numbers(md, root)
    import front_matter as _fm
    md, _unk = _fm.substitute(md, root)
    _du = [k for k, _ in _fm.defaults_in_use(root) if re.search(r"\{\{p:" + k + r"\}\}", open(src, encoding="utf-8").read())]
    if _du:
        print(f"NOTE: DEFAULT IN USE for {', '.join(_du)} (stand-in identity: replace before a real submission; "
              f"python tools/front_matter.py {root} --set ...)", file=sys.stderr)
    if _unk:
        print(f"ERROR: unknown front-matter field(s) {_unk}; valid fields: {_fm.KEYS}", file=sys.stderr); sys.exit(1)
    entries, cite_text = [], {}
    if style in ("author-year", "harvard"):
        if style == "harvard":
            md = merge_adjacent_cites(md)
            ids = cited_ids(md); num = {k: n for n, k in enumerate(ids, 1)}
        yr = {k: (vers.get(k, ("", ""))[1] or str(meta[k]["year"])) for k in ids}
        base = {k: ay_cite(meta[k]["authors"], yr[k]) for k in ids}
        groups = {}
        for k in ids:
            groups.setdefault(base[k], []).append(k)
        for b, ks in groups.items():           # same first author(s)+year -> a, b, c
            for i, k in enumerate(sorted(ks)):
                cite_text[k] = b if len(ks) == 1 else b + "abcdefghij"[i]
        order = sorted(ids, key=lambda k: (surname(meta[k]["authors"][0]).lower() if meta[k]["authors"] else "", yr[k], k))
        for k in order:
            ref_fn = hv_reference if style == "harvard" else ay_reference
            entries.append((k, ref_fn(meta[k], k, vers.get(k, ("", ""))[0], yr[k])))

        def repl(m):
            ks = [k.strip().lstrip("@") for k in re.split(r"[;,]\s*@?", m.group(1)) if k.strip()]
            if style == "harvard":
                ks = sorted(ks, key=lambda k: (yr[k], surname(meta[k]["authors"][0]).lower() if meta[k]["authors"] else "", k))
            return "(" + "; ".join(cite_text[k] for k in ks) + ")"
        body_md = CITE.sub(repl, md)
    elif style == "ieee":
        def repl(m):
            ks = [k.strip().lstrip("@") for k in re.split(r"[;,]\s*@?", m.group(1)) if k.strip()]
            return "\x01" + "\x03".join(str(n) for n in sorted(num[k] for k in ks)) + "\x02"
        body_md = CITE.sub(repl, md)
        for k in ids:
            yv = (vers.get(k, ("", ""))[1] or str(meta[k]["year"]))
            entries.append((k, f"[{num[k]}] " + ieee_reference(meta[k], k, vers.get(k, ("", ""))[0], yv)))
    else:
        def repl(m):
            ks = [k.strip().lstrip("@") for k in re.split(r"[;,]\s*@?", m.group(1)) if k.strip()]
            ns = sorted(num[k] for k in ks)
            return "\x01" + ",".join(str(n) for n in ns) + "\x02"
        body_md = CITE.sub(repl, md)
        for k in ids:
            m = meta[k]
            entries.append((k, f"{num[k]}. @{k} - {fmt_authors(m['authors'])}. {m['title']}. arXiv:{k}, {m['year']}."
                            + (f" DOI (published version, per arXiv): {m['doi']}." if m.get("doi") else "")))
    os.makedirs(os.path.dirname(refs_path), exist_ok=True)
    if not ids:
        refs_path = os.devnull
    if style == "ieee":
        lines = "\n\n".join(f"{e} <!-- @{k} -->" for k, e in entries)
        head = ("# References\n\nRendered by tools/render_manuscript.py (--style ieee): numbered by first citation, IEEE Reference "
                "Guide format for arXiv preprints. Author-name initials are derived automatically and must be checked.\n\n")
    elif style == "harvard":
        lines = "\n\n".join(f"{e} <!-- @{k} -->" for k, e in entries)
        head = ("# References\n\nRendered by tools/render_manuscript.py (--style harvard). **There is no single Harvard standard**; "
                "this is the generic form defined in tools/render_manuscript.py: author-year in text, up to three authors then "
                "\"et al.\", alphabetical, preprints labelled with arXiv number, URL and access date. When a venue is chosen, "
                "re-render in that venue's style. Author-name initials are derived automatically and must be checked.\n\n")
    elif style == "author-year":
        lines = "\n".join(f"- {e} <!-- @{k} -->" for k, e in entries)
        head = ("# References\n\nRendered by tools/render_manuscript.py (--style author-year) from search/raw.json, "
                "search/results.csv and synthesis/survey-matrix.csv. Alphabetical. Preprints are labelled; the arXiv version "
                "and the year are those of the text that was read. Author-name formatting is automatic and must be checked.\n\n")
    else:
        lines = "\n".join(e for _, e in entries)
        head = ("# References\n\nRendered by tools/render_manuscript.py from search/raw.json and search/results.csv.\n"
                "Numbering = order of first citation. The key after the number is the arXiv identifier (the pipeline's paper key).\n\n")
    open(refs_path, "w", encoding="utf-8").write(head + lines + "\n")

    html_body = md_to_html(body_md)
    if style == "ieee":
        html_body = re.sub("\x01([0-9\x03]+)\x02", lambda m: "[" + "], [".join(
            f'<a href="#ref{n}">{n}</a>' for n in m.group(1).split("\x03")) + "]", html_body)
        refs_html = '<h2>References</h2><div class="refs">' + "".join(
            f'<p id="ref{i}">{html.escape(e)}</p>' for i, (k, e) in enumerate(entries, 1)) + "</div>"
    elif style == "harvard":
        refs_html = '<h2>References</h2><div class="refs">' + "".join(
            f'<p id="ref-{k}">{html.escape(e)}</p>' for k, e in entries) + "</div>"
    elif style == "author-year":
        refs_html = '<h2>References</h2><ul class="refs">' + "".join(
            f'<li id="ref-{k}">{html.escape(e)}</li>' for k, e in entries) + "</ul>"
    else:
        html_body = re.sub("\x01([0-9,]+)\x02", lambda m: '<sup class="c">[' + ",".join(
            f'<a href="#ref{n}">{n}</a>' for n in m.group(1).split(",")) + "]</sup>", html_body)
        refs_html = '<h2>References</h2><ol class="refs">' + "".join(
            f'<li id="ref{num[k]}">{html.escape(e.split(". ", 1)[1])}</li>' for k, e in entries) + "</ol>"
    h1 = re.search(r"(?m)^#\s+(.*)$", md)
    ttl = title or (h1.group(1) if h1 else "Manuscript")
    if not ids:                      # a document with no citations (e.g. a cover letter): no empty heading
        refs_html = ""
    if style == "harvard":
        html_body = harvard_layout(html_body)
        doc = (f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>{html.escape(ttl)}</title>"
               f"<style>{HV_CSS}</style></head><body>\n{html_body}\n{refs_html}\n</body></html>\n")
    elif style == "ieee":
        html_body = ieee_layout(html_body)
        doc = (f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>{html.escape(ttl)}</title>"
               f"<style>{IEEE_CSS}</style></head><body><div class=\"paper\">\n{html_body}\n{refs_html}\n</div></body></html>\n")
    else:
        doc = (f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>{html.escape(ttl)}</title>"
               f"<style>{CSS}</style></head><body>\n{html_body}\n{refs_html}\n</body></html>\n")
    open(dst, "w", encoding="utf-8").write(doc)
    print(f"rendered {src} -> {dst}; {len(ids)} cited sources; references -> {refs_path}")

    if "--pdf" in sys.argv:
        pdf = os.path.splitext(dst)[0] + ".pdf"
        br = None
        for b in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "google-chrome", "chromium", "chromium-browser"]:
            if os.path.exists(b) or shutil.which(b):
                br = b; break
        if not br:
            print("ERROR: --pdf needs a Chromium-based browser (set nothing; install Chrome)", file=sys.stderr); sys.exit(2)
        r = subprocess.run([br, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                            "file://" + os.path.abspath(dst)], capture_output=True, text=True, timeout=180)
        if not os.path.exists(pdf):
            print("ERROR: PDF not written: " + r.stderr[-200:], file=sys.stderr); sys.exit(2)
        print(f"pdf -> {pdf}")

    if "--check-online" in sys.argv:
        import urllib.error
        import urllib.request
        from _common import UA, throttle
        bad = []
        for k in ids:
            throttle("arxiv-head", 3.0)
            try:
                req = urllib.request.Request(f"https://arxiv.org/abs/{k}", method="HEAD", headers={"User-Agent": UA})
                urllib.request.urlopen(req, timeout=30).close()
            except Exception as e:  # noqa: BLE001
                bad.append((k, str(e)[:80]))
        if bad:
            print("ONLINE CHECK FAILED:", bad, file=sys.stderr); sys.exit(3)
        print(f"online check: {len(ids)}/{len(ids)} arXiv ids resolve")
        from _common import http_json, norm_title
        pubs = [(k, meta[k]["doi"]) for k in ids if meta[k].get("doi")]
        badd = []
        for k, d in pubs:
            try:
                r = http_json(f"https://api.crossref.org/works/{d}", throttle_key="crossref", interval=1.0)["message"]
                t = (r.get("title") or [""])[0]
                a, b = set(norm_title(t).split()), set(norm_title(meta[k]["title"]).split())
                ov = len(a & b) / max(1, len(a | b))
                print(f"  DOI {d}: Crossref title overlap {ov:.2f} | {t[:70]}")
                if ov < 0.5:
                    badd.append((k, d, f"title overlap {ov:.2f}"))
            except Exception as e:  # noqa: BLE001
                badd.append((k, d, str(e)[:70])); print(f"  DOI {d}: NOT FOUND in Crossref ({str(e)[:60]})")
        if badd:
            print("DOI CHECK PROBLEMS:", badd, file=sys.stderr); sys.exit(3)


if __name__ == "__main__":
    main()
