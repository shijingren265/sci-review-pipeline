#!/usr/bin/env python3
"""Generate original figures (SVG, drawn in points at the final printed width) and tables (Markdown) for the tertiary-study manuscript from data.

Usage: make_figures.py <project-dir>

Inputs : synthesis/survey-matrix.csv, synthesis/theme-coverage.json
Outputs: draft/figures/01_surveys-by-quarter.svg      + .provenance.md
         draft/figures/02_reporting-practices.svg     + .provenance.md
         draft/figures/03_recurring-open-problems.svg + .provenance.md
         draft/tables/table1-corpus.md, table2-axes.md, table3-search-reporting.md, table4-practice-counts.md
         draft/figure-table-index.md
Every plotted number is computed here from the input files; nothing is typed in by hand. Figure 1 and 2 are 182 mm (IEEE two-column width, 7.16 in) and Figure 3 is 88.9 mm (one column, 3.5 in) wide, with
all text >= 8 pt at that size, a colour-blind-safe palette and counts printed on every segment.
See export_figures.py for the 300-dpi RGB rasters. The figures
are original works (no figure is copied from any survey), so provenance sidecars state
"original, derived from <files>; license: authors' own; permission: not needed".
Pure standard library (no matplotlib).
"""
import collections
import csv
import datetime as dt
import html
import json
import os
import sys

# Okabe-Ito colour-blind-safe palette (no red/green pair); text colour chosen by contrast
PAL = ["#0072B2", "#E69F00", "#56B4E9", "#CC79A7", "#7F7F7F", "#009E73"]
LEAF_NAME = {"01": "General / domain / language", "02": "Multimodal", "03": "Agents", "04": "Trustworthiness", "05": "Efficiency / hardware"}
# Figures are drawn in POINTS (1 SVG unit = 1 pt at final size) so text sizes are the real printed sizes.
W_DOUBLE, W_SINGLE = 516, 252          # IEEE two-column (7.16 in = 182 mm) and one-column (3.5 in = 88.9 mm) widths, in points
FS = 8.1                                # body font size in points (journal rule: >= 8 pt at final size; 0.1 margin for rounding)


def tw(s, size=FS):
    """Estimated text width in points (Helvetica average ~0.52 em; deliberately a little generous)."""
    return len(str(s)) * size * 0.52


def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def txt_on(hexc):
    """Black or white text, whichever has the higher contrast ratio on this fill."""
    l = lum(hexc)
    return "#000000" if (l + 0.05) / 0.05 >= 1.05 / (l + 0.05) else "#FFFFFF"


def svg_open(w, h, width_mm):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" data-width-mm="{width_mm}" '
            f'font-family="Helvetica,Arial,sans-serif" font-size="{FS}">\n<rect width="{w}" height="{h}" fill="white"/>\n')


def text(x, y, s, size=FS, anchor="start", weight="normal", fill="#111", rot=None):
    t = f' transform="rotate({rot} {x} {y})"' if rot else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}"{t}>{html.escape(str(s))}</text>\n'


def wrap(s, width_pt, size=FS):
    out, line = [], ""
    for w in s.split():
        if tw((line + " " + w).strip(), size) <= width_pt:
            line = (line + " " + w).strip()
        else:
            out.append(line); line = w
    return out + ([line] if line else [])


def quarter(date_str):
    """Quarter of FIRST posting on arXiv (YYYY-MM-DD from the arXiv API `published` field)."""
    d = dt.datetime.strptime(date_str, "%Y-%m-%d")
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def fig_by_quarter(rows):
    """180 mm wide. Stacked bars; every segment carries its count so colour is not the only cue."""
    qs = sorted({quarter(r["first_posted"]) for r in rows})
    themes = sorted({r["primary_leaf"].split(".")[0] for r in rows})
    cnt = collections.Counter((quarter(r["first_posted"]), r["primary_leaf"].split(".")[0]) for r in rows)
    W, L, R, T, B = W_DOUBLE, 40, 8, 10, 52
    H = 250
    mx = max(sum(cnt[(q, t)] for t in themes) for q in qs)
    ph = H - T - B
    bw = (W - L - R) / len(qs)
    s = svg_open(W, H, 182)
    for v in range(0, mx + 1):
        y = T + ph - ph * v / mx
        s += f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#d0d0d0" stroke-width="0.5"/>' + text(L - 5, y + 3, v, anchor="end")
    for i, q in enumerate(qs):
        x = L + i * bw + bw * 0.15
        base = T + ph
        for j, t in enumerate(themes):
            n = cnt[(q, t)]
            if not n:
                continue
            hh = ph * n / mx
            s += f'<rect x="{x:.1f}" y="{base-hh:.1f}" width="{bw*0.7:.1f}" height="{hh:.1f}" fill="{PAL[j]}" stroke="white" stroke-width="0.75"/>\n'
            s += text(x + bw * 0.35, base - hh / 2 + 3, n, anchor="middle", weight="bold", fill=txt_on(PAL[j]))
            base -= hh
        s += text(x + bw * 0.35, T + ph + 12, q, anchor="middle")
    s += f'<line x1="{L}" y1="{T}" x2="{L}" y2="{T+ph}" stroke="#000" stroke-width="0.75"/><line x1="{L}" y1="{T+ph}" x2="{W-R}" y2="{T+ph}" stroke="#000" stroke-width="0.75"/>\n'
    s += text(11, T + ph / 2, "number of surveys", anchor="middle", rot=-90)
    lx, ly = L, H - 14
    for j, t in enumerate(themes):
        s += f'<rect x="{lx}" y="{ly-8}" width="9" height="9" fill="{PAL[j]}"/>' + text(lx + 13, ly, LEAF_NAME[t])
        lx += 13 + tw(LEAF_NAME[t]) + 14
    assert lx - 14 <= W, "legend too wide"
    return s + "</svg>\n"


PRACT = [
    ("search_method", "Search method stated", {"explicit": "explicit", "informal": "informal", "none": "none"}),
    ("prior_survey_comparison", "Comparison with prior surveys", {"table": "table", "text": "text only", "none": "none"}),
    ("novelty_claim_type", "Novelty claim", {"survey-first": "'first / no survey'", "topic-gap": "gap / 'novel'", "none": "none"}),
    ("states_own_limitations", "States limits of the survey", {"yes": "yes", "no": "no"}),
    ("states_cutoff", "States literature end date", {"yes": "yes", "no": "no"}),
    ("companion_resource", "Companion URL / repo", {"yes": "yes", "no": "no"}),
]


def fig_practices(rows):
    """180 mm wide. One bar per practice; counts inside the bar, category names in a legend line under it."""
    n = len(rows)
    W, L, R, T = W_DOUBLE, 150, 8, 8
    rh = 38
    H = T + rh * len(PRACT) + 16
    scale = (W - L - R) / n
    s = svg_open(W, H, 182)
    for i, (col, label, vals) in enumerate(PRACT):
        y = T + i * rh
        s += text(L - 8, y + 12, label, anchor="end")
        c = collections.Counter(r[col] for r in rows)
        x = L
        lx = L
        for j, (k, nm) in enumerate(vals.items()):
            w = c.get(k, 0) * scale
            if w:
                s += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="17" fill="{PAL[j]}" stroke="white" stroke-width="0.75"/>\n'
                s += text(x + w / 2, y + 12.5, c[k], anchor="middle", weight="bold", fill=txt_on(PAL[j]))
                x += w
            s += f'<rect x="{lx}" y="{y+22}" width="7" height="7" fill="{PAL[j]}"/>' + text(lx + 10, y + 29, f"{nm}: {c.get(k,0)}")
            lx += 10 + tw(f"{nm}: {c.get(k,0)}") + 12
    s += text(L, H - 4, "Each bar sums to %d surveys." % n)
    return s + "</svg>\n"


def fig_problems(cov, meta=None):
    """85 mm (single column) wide."""
    meta = meta or {}
    cov = {k: v for k, v in cov.items() if not k.startswith("_")}
    items = sorted(((len(v), k.replace(" / ", "/")) for k, v in cov.items()), reverse=True)
    W, L, R, T, rh = W_SINGLE, 122, 14, 6, 14
    mx = max(n for n, _ in items)
    note = wrap("Counted from verified evidence rows in challenge, future, limitation or discussion sections (%d surveys have such rows); lower bound." % meta.get("papers_with_rows", 0), W - 8)
    H = T + rh * len(items) + 10 + 11 * len(note)
    s = svg_open(W, H, 89)
    for i, (n, k) in enumerate(items):
        y = T + i * rh
        w = (W - L - R - 8) * n / mx
        s += text(L - 5, y + 9, k, anchor="end") + f'<rect x="{L}" y="{y+1}" width="{w:.1f}" height="10" fill="{PAL[0]}"/>' + text(L + w + 4, y + 9, n)
    for i, ln in enumerate(note):
        s += text(4, T + rh * len(items) + 14 + 11 * i, ln)
    return s + "</svg>\n"


def md_table(head, rows):
    esc = lambda x: str(x).replace("|", "\\|")  # noqa: E731
    return "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + "\n".join("| " + " | ".join(esc(c) for c in r) + " |" for r in rows) + "\n"


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if len(sys.argv) >= 2 else 2)
    root = sys.argv[1]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)
    rows = list(csv.DictReader(open(os.path.join(root, "synthesis", "survey-matrix.csv"), encoding="utf-8")))
    cov = json.load(open(os.path.join(root, "synthesis", "theme-coverage.json"), encoding="utf-8"))
    fd, td = os.path.join(root, "draft", "figures"), os.path.join(root, "draft", "tables")
    os.makedirs(fd, exist_ok=True); os.makedirs(td, exist_ok=True)

    figs = [("01_surveys-by-quarter", fig_by_quarter(rows), "synthesis/survey-matrix.csv (columns first_posted, primary_leaf)"),
            ("02_reporting-practices", fig_practices(rows), "synthesis/survey-matrix.csv (reporting-practice columns)"),
            ("03_recurring-open-problems", fig_problems(cov, cov.get("_meta")), "synthesis/theme-coverage.json (from literature/evidence/*.csv)")]
    for name, svg, src in figs:
        open(os.path.join(fd, name + ".svg"), "w", encoding="utf-8").write(svg)
        open(os.path.join(fd, name + ".provenance.md"), "w", encoding="utf-8").write(
            f"# Provenance: {name}\n\n- source paper key: none (original figure, not taken from any survey)\n- figure number in source: n/a\n"
            f"- page: n/a\n- type: (a) original, generated by `tools/make_figures.py`\n- data: {src}\n"
            "- license: authors' own work\n- permission status: not-needed\n- caption draft: see manuscript\n")

    t1 = md_table(["#", "arXiv ID", "Title", "Year", "Citations", "Leaf", "First posted; stamp of text read"],
                  [(i, r["paper_id"], r["title"], r["year"], r["citations_openalex"], r["primary_leaf"], f"{r['first_posted']}; {r['arxiv_version']}, {r['arxiv_date']}")
                   for i, r in enumerate(sorted(rows, key=lambda r: (r["primary_leaf"], r["paper_id"])), 1)])
    t2 = md_table(["Leaf", "Theme", "n", "Organizing axes used by the surveys (arXiv ID: axes)"],
                  [(lf, LEAF_NAME[lf.split(".")[0]], len(g), "; ".join(f"{r['paper_id']}: {r['organizing_axes']}" for r in g))
                   for lf, g in sorted(((lf, [r for r in rows if r["primary_leaf"] == lf]) for lf in sorted({r['primary_leaf'] for r in rows})))])
    st = [r for r in rows if r["search_method"] != "none"]
    t3 = md_table(["arXiv ID", "Search method", "Cutoff (as stated or evident)"], [(r["paper_id"], r["search_method"], r["literature_cutoff"]) for r in st])
    n = len(rows)
    t4rows = []
    for col, label, vals in PRACT:
        c = collections.Counter(r[col] for r in rows)
        t4rows.append((label, "; ".join(f"{nm}: {c.get(k,0)}" for k, nm in vals.items()), f"{n}"))
    t4rows.append(("Own experiments", f"yes: {sum(r['own_experiments']=='yes' for r in rows)}; no: {sum(r['own_experiments']=='no' for r in rows)}", f"{n}"))
    t4 = md_table(["Practice", "Counts", "Total"], t4rows)
    for fn, body in [("table1-corpus.md", t1), ("table2-axes.md", t2), ("table3-search-reporting.md", t3), ("table4-practice-counts.md", t4)]:
        open(os.path.join(td, fn), "w", encoding="utf-8").write(body)

    idx = ("# Figure and table index (sci-10)\n\n| Item | File | Outline section | Data source |\n|---|---|---|---|\n"
           "| Fig. 1 | draft/figures/01_surveys-by-quarter.svg | 3 The corpus | synthesis/survey-matrix.csv |\n"
           "| Fig. 2 | draft/figures/02_reporting-practices.svg | 4-7 | synthesis/survey-matrix.csv |\n"
           "| Fig. 3 | draft/figures/03_recurring-open-problems.svg | 8 | synthesis/theme-coverage.json |\n"
           "| Table 1 | draft/tables/table1-corpus.md | 3 The corpus | search/results.csv, matrix |\n"
           "| Table 2 | draft/tables/table2-axes.md | 6 RQ3 | matrix `organizing_axes` (notes section 2) |\n"
           "| Table 3 | draft/tables/table3-search-reporting.md | 4 RQ1 | matrix |\n"
           "| Table 4 | draft/tables/table4-practice-counts.md | 5, 7 | matrix |\n"
           "\nIn the IEEE manuscript (v3) tables are numbered by order of appearance: table1-corpus = TABLE I, table3-search-reporting = TABLE II, table4-practice-counts = TABLE III, table2-axes = TABLE IV.\n")
    open(os.path.join(root, "draft", "figure-table-index.md"), "w", encoding="utf-8").write(idx)
    print(f"wrote 3 figures (+sidecars), 4 tables, index; {n} surveys")


if __name__ == "__main__":
    main()
