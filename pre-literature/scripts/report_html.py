#!/usr/bin/env python3
"""report_html.py - render a self-contained HTML synthesis report from a pre-literature run.

    python scripts/report_html.py --out <project> [--title "..."] [--open]

Reads run.json, results.csv, categories.csv, categories.md, corpus-summary.md from <out> and writes
<out>/report.html (one file, inline CSS, no external assets). Links point to arXiv and DOI.
"""
import argparse
import csv
import html
import json
import os
import re
import webbrowser


def esc(s):
    return html.escape(str(s if s is not None else ""))


def parse_categories_md(path):
    """Return {name: {definition, synthesis, exemplars, body}} from '## Name' blocks."""
    blocks, name, buf = {}, None, []
    if not os.path.exists(path):
        return blocks
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            if name:
                blocks[name] = _fields(buf)
            name, buf = m.group(1).strip(), []
        elif name is not None:
            buf.append(line.rstrip("\n"))
    if name:
        blocks[name] = _fields(buf)
    return blocks


def _fields(lines):
    out = {"definition": "", "synthesis": "", "exemplars": "", "body": []}
    extra = []
    for ln in lines:
        if ln.strip().startswith("Definition:"):
            out["definition"] = ln.split(":", 1)[1].strip()
        elif ln.strip().startswith("Synthesis:"):
            out["synthesis"] = ln.split(":", 1)[1].strip()
        elif ln.strip().startswith("Exemplars:"):
            out["exemplars"] = ln.split(":", 1)[1].strip()
        elif ln.strip().startswith("Members:"):
            continue
        elif ln.strip():
            extra.append(ln.strip())
    out["synthesis"] = (out["synthesis"] + " " + " ".join(extra)).strip()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default=None)
    ap.add_argument("--open", action="store_true", help="open the report in a browser")
    a = ap.parse_args()
    out = a.out
    run = json.load(open(os.path.join(out, "run.json"), encoding="utf-8"))
    p = run.get("params", {})
    rows = list(csv.DictReader(open(os.path.join(out, "results.csv"), encoding="utf-8")))
    by_id = {r["arxiv_id"]: r for r in rows}

    cat_csv = os.path.join(out, "categories.csv")
    assign = {}
    cats_order = []
    if os.path.exists(cat_csv):
        for r in csv.DictReader(open(cat_csv, encoding="utf-8")):
            assign[r["arxiv_id"].strip()] = r["category"].strip()
            if r["category"].strip() not in cats_order:
                cats_order.append(r["category"].strip())
    blocks = parse_categories_md(os.path.join(out, "categories.md"))
    for c in blocks:
        if c not in cats_order:
            cats_order.append(c)

    title = a.title or f"Pre-literature synthesis: {p.get('topic', '')}"
    years = {}
    for r in rows:
        y = r.get("year")
        if y:
            years[y] = years.get(y, 0) + 1
    ymax = max(years.values()) if years else 1
    total_cites = sum(int(r["citations"]) for r in rows if str(r.get("citations", "")).isdigit())

    def arxiv_abs(aid):
        return f"https://arxiv.org/abs/{aid}"

    css = """
    :root{--ink:#1b1b1b;--muted:#5b6470;--line:#e3e6ea;--accent:#0b5fff;--bg:#fbfbfc;--card:#fff;}
    *{box-sizing:border-box}body{margin:0;font:15px/1.55 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
    color:var(--ink);background:var(--bg)}.wrap{max-width:1040px;margin:0 auto;padding:32px 20px 64px}
    h1{font-size:26px;margin:0 0 6px}h2{font-size:19px;margin:34px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
    h3{font-size:16px;margin:0 0 4px}.meta{color:var(--muted);font-size:13px}
    .cards{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}
    .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;min-width:120px}
    .card .n{font-size:22px;font-weight:650}.card .l{color:var(--muted);font-size:12px}
    .cat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:14px 0}
    .cat .def{color:var(--muted);margin:2px 0 8px}.cat .syn{margin:8px 0}
    .cat .ex{font-size:13px;color:var(--muted)}
    table{border-collapse:collapse;width:100%;font-size:13px;background:var(--card)}
    th,td{text-align:left;padding:7px 9px;border-bottom:1px solid var(--line);vertical-align:top}
    th{background:#f4f6f8;position:sticky;top:0;font-weight:600}
    tr:hover td{background:#fafcff}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
    .bars{display:grid;grid-template-columns:auto 1fr;gap:4px 10px;align-items:center;font-size:12px}
    .bar{height:12px;background:linear-gradient(90deg,#0b5fff,#7aa7ff);border-radius:3px}
    .pill{display:inline-block;font-size:11px;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:1px 8px}
    .foot{margin-top:40px;color:var(--muted);font-size:12px;border-top:1px solid var(--line);padding-top:12px}
    @media print{body{background:#fff}.card,.cat,table{box-shadow:none}}
    """

    parts = []
    parts.append(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>{css}</style></head><body><div class="wrap">
<h1>{esc(title)}</h1>
<div class="meta">Topic: <b>{esc(p.get('topic'))}</b> · keywords: {esc(', '.join(p.get('keywords', [])))} ·
window {esc(run.get('date_from'))} to {esc(run.get('date_to'))} · generated {esc(run.get('retrieved'))}</div>
<div class="cards">
  <div class="card"><div class="n">{esc(run.get('selected'))}</div><div class="l">papers selected (n={esc(run.get('requested_n'))})</div></div>
  <div class="card"><div class="n">{esc(run.get('pool'))}</div><div class="l">in candidate pool</div></div>
  <div class="card"><div class="n">{esc(run.get('total_hits'))}</div><div class="l">arXiv hits</div></div>
  <div class="card"><div class="n">{len(cats_order)}</div><div class="l">categories</div></div>
  <div class="card"><div class="n">{total_cites:,}</div><div class="l">total citations (OpenAlex)</div></div>
</div>""")

    if years:
        parts.append('<h2>Papers per year</h2><div class="bars">')
        for y in sorted(years):
            w = max(2, round(100 * years[y] / ymax))
            parts.append(f'<div>{esc(y)}</div><div class="bar" style="width:{w}%"></div>')
        parts.append("</div>")

    parts.append("<h2>Synthesis by category</h2>")
    for c in cats_order:
        v = blocks.get(c, {})
        members = [aid for aid, cc in assign.items() if cc == c]
        if not members and not v:
            continue
        rows_html = []
        for aid in members:
            r = by_id.get(aid, {})
            cites = r.get("citations", "UNKNOWN")
            doi = r.get("doi_url")
            cdoi = f' · <a href="{esc(doi)}">doi</a>' if doi else ""
            rows_html.append(
                f'<tr><td><a href="{arxiv_abs(aid)}">{esc(aid)}</a></td>'
                f'<td>{esc(r.get("title", ""))}</td><td>{esc(r.get("year", ""))}</td>'
                f'<td>{esc(cites)}</td><td><a href="{esc(r.get("pdf_url", ""))}">PDF</a>{cdoi}</td></tr>')
        parts.append(f"""<div class="cat"><h3>{esc(c)}</h3>
<div class="def">{esc(v.get('definition', ''))}</div>
<div class="syn">{esc(v.get('synthesis', ''))}</div>
<div class="ex">Exemplars: {esc(v.get('exemplars', ''))} · <span class="pill">{len(members)} papers</span></div>
<table style="margin-top:10px"><thead><tr><th>arXiv</th><th>Title</th><th>Year</th><th>Citations</th><th>Links</th></tr></thead>
<tbody>{''.join(rows_html)}</tbody></table></div>""")

    parts.append('<h2>All selected papers (ranked)</h2><table><thead><tr><th>#</th><th>arXiv</th><th>Title</th>'
                 '<th>Authors</th><th>Year</th><th>Citations</th><th>Links</th></tr></thead><tbody>')
    for r in rows:
        cites = r.get("citations")
        doi = r.get("doi_url")
        links = f'<a href="{esc(r.get("pdf_url", ""))}">PDF</a>'
        if doi:
            links += f' · <a href="{esc(doi)}">doi</a>'
        parts.append(f'<tr><td>{esc(r.get("index"))}</td><td><a href="{arxiv_abs(r["arxiv_id"])}">{esc(r["arxiv_id"])}</a></td>'
                     f'<td>{esc(r.get("title"))}</td><td>{esc(r.get("authors_full"))}</td>'
                     f'<td>{esc(r.get("year"))}</td><td>{esc(cites)}</td><td>{links}</td></tr>')
    parts.append("</tbody></table>")

    parts.append(f"""<div class="foot">Selection: hybrid relevance + age-normalised impact; citation counts
from OpenAlex on {esc(run.get('today'))}. <code>UNKNOWN</code> means no OpenAlex match (never 0). PDFs from
arXiv; DOIs resolve to the publisher. Generated by the <b>pre-literature</b> skill from
<code>results.csv</code>, <code>categories.csv</code> and <code>categories.md</code>.</div>
</div></body></html>""")

    path = os.path.join(out, "report.html")
    open(path, "w", encoding="utf-8").write("".join(parts))
    print(f"report -> {path}")
    if a.open:
        webbrowser.open("file://" + os.path.abspath(path))


if __name__ == "__main__":
    main()
