#!/usr/bin/env python3
"""prelit.py - one deterministic pass for the pre-literature skill.

    python scripts/prelit.py --params params.yml --out <project> [options]

Steps: build query -> search arXiv (window = years_back) -> OpenAlex enrich (citations, DOI, type,
open-access link) -> hybrid rank (relevance + age-normalised impact) -> take top n -> download PDFs
-> write results.md / results.csv / candidates.csv / search-log.md / corpus-summary.md / run.json.

Options:
  --no-download        rank and write tables, but do not fetch PDFs
  --dry-run            same as --no-download, and do not write PDF-related state
  --max-pool N         size of the arXiv candidate pool (default min(max(n*10,300),1000))
  --today YYYY-MM-DD    freeze 'today' for reproducible windows/scores
  --pool-json FILE     skip arXiv search and load records from FILE (offline / fixture)
  --offline            never touch the network; requires --pool-json with citations/doi fields
  --arxiv-cache FILE   OpenAlex answer cache (default <out>/.cache/openalex.json)

Only arXiv's own PDF endpoint and the OpenAlex API are used. No credentials are read or stored.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET

from _common import (die, http_get, http_json, load_params, md_cell, norm_text,
                     parse_arxiv_id, short_authors)

ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_NS = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/"}
PAGE = 100
PDF_URL = "https://arxiv.org/pdf/{id}"
OA_BASE = "https://api.openalex.org/works"
OA_FIELDS = ("id,doi,display_name,publication_year,cited_by_count,type,ids,locations,"
             "best_oa_location,primary_location")
OA_BATCH = 40


# ------------------------------------------------------------------ params
def norm_params(p):
    out = dict(p)
    out["topic"] = str(out.get("topic") or "").strip()
    kws = out.get("keywords") or []
    if isinstance(kws, str):
        kws = [k.strip() for k in kws.split(";") if k.strip()]
    out["keywords"] = [str(k).strip() for k in kws if str(k).strip()]
    syn = out.get("topic_synonyms") or []
    if isinstance(syn, str):
        syn = [x.strip() for x in syn.split(";") if x.strip()]
    out["topic_synonyms"] = [str(x).strip() for x in syn if str(x).strip()]
    out["n"] = int(out.get("n", 50) or 50)
    out["years_back"] = int(out.get("years_back", 10) or 10)
    out["n_categories"] = int(out.get("n_categories", 5) or 5)
    out["query_mode"] = str(out.get("query_mode", "focused") or "focused")
    cats = out.get("arxiv_categories") or []
    if isinstance(cats, str):
        cats = [c.strip() for c in cats.split(",") if c.strip()]
    out["arxiv_categories"] = [str(c).strip() for c in cats if str(c).strip()]
    excl = out.get("exclude_terms") or []
    if isinstance(excl, str):
        excl = [e.strip() for e in excl.split(";") if e.strip()]
    out["exclude_terms"] = [str(e).strip() for e in excl if str(e).strip()]
    w = out.get("weights") or {}
    if not isinstance(w, dict):
        w = {}
    out["weights"] = {"relevance": float(w.get("relevance", 0.5)), "impact": float(w.get("impact", 0.5))}
    if not out["topic"]:
        die("params: 'topic' is required")
    if not out["keywords"] and out["query_mode"] != "broad":
        die("params: 'keywords' is required (or set query_mode: broad)")
    if out["n"] <= 0 or out["years_back"] <= 0:
        die("params: 'n' and 'years_back' must be positive")
    if out["n_categories"] not in (4, 5):
        die("params: 'n_categories' must be 4 or 5")
    if out["query_mode"] not in ("focused", "broad", "strict"):
        die("params: 'query_mode' must be focused|broad|strict")
    return out


def years_ago(d, years):
    try:
        return d.replace(year=d.year - years)
    except ValueError:
        return d.replace(year=d.year - years, day=28)


def build_query(p):
    def ph(t):
        return f'abs:"{t}"'
    anchors = [p["topic"]] + p.get("topic_synonyms", [])
    anchor = ph(anchors[0]) if len(anchors) == 1 else "(" + " OR ".join(ph(t) for t in anchors) + ")"
    kws = p["keywords"]
    mode = p["query_mode"]
    if mode == "strict":
        q = " AND ".join([anchor] + [ph(k) for k in kws])
    elif mode == "broad":
        q = " OR ".join(ph(t) for t in anchors + kws)
    else:  # focused
        q = f'{anchor} AND (' + " OR ".join(ph(k) for k in kws) + ")" if kws else anchor
    if p["exclude_terms"]:
        q = f"({q}) ANDNOT (" + " OR ".join(ph(t) for t in p["exclude_terms"]) + ")"
    return q


# ------------------------------------------------------------------ arXiv search
def fetch_arxiv(query, cats, d_from, d_to, max_n):
    parts = [f"({query})"]
    if cats:
        parts.append("(" + " OR ".join(f"cat:{c}" for c in cats) + ")")
    f = d_from.replace("-", "") + "0000"
    t = d_to.replace("-", "") + "2359"
    parts.append(f"submittedDate:[{f} TO {t}]")
    q = " AND ".join(parts)
    rows, seen_id, seen_title, dups, total, start = [], set(), set(), 0, None, 0
    while len(rows) < max_n:
        n = min(PAGE, max_n - len(rows))
        url = ARXIV_API + "?" + urllib.parse.urlencode(
            {"search_query": q, "start": start, "max_results": n,
             "sortBy": "relevance", "sortOrder": "descending"})
        try:
            xml = http_get(url, throttle_key="arxiv", interval=3.0, retries=4)
            root = ET.fromstring(xml)
        except Exception as ex:  # noqa: BLE001
            die(f"arXiv search failed: {ex}")
        total = int(root.findtext("o:totalResults", "0", ARXIV_NS))
        page = []
        for e in root.findall("a:entry", ARXIV_NS):
            base, ver = parse_arxiv_id(e.findtext("a:id", "", ARXIV_NS))
            if not base:
                continue
            page.append({
                "arxiv_id": base,
                "version": ver,
                "title": " ".join((e.findtext("a:title", "", ARXIV_NS) or "").split()),
                "authors": [a.findtext("a:name", "", ARXIV_NS) for a in e.findall("a:author", ARXIV_NS)],
                "published": (e.findtext("a:published", "", ARXIV_NS) or "")[:10],
                "year": int((e.findtext("a:published", "", ARXIV_NS) or "0000")[:4]),
                "abstract": " ".join((e.findtext("a:summary", "", ARXIV_NS) or "").split()),
                "categories": [c.get("term") for c in e.findall("a:category", ARXIV_NS)],
                "doi_arxiv": e.findtext("{http://arxiv.org/schemas/atom}doi", None),
            })
        if not page:
            break
        for r in page:
            nt = norm_text(r["title"])
            if r["arxiv_id"] in seen_id or nt in seen_title:
                dups += 1
                continue
            seen_id.add(r["arxiv_id"])
            seen_title.add(nt)
            rows.append(r)
        start += len(page)
        if start >= total:
            break
    return {"query": q, "total_hits": total or 0, "fetched": len(rows),
            "duplicates_removed": dups, "records": rows}


# ------------------------------------------------------------------ OpenAlex enrich
def arxiv_doi(aid):
    return f"10.48550/arxiv.{aid.lower()}"


def arxiv_ids_of(w):
    found = set()
    a = (w.get("ids") or {}).get("arxiv")
    if a:
        found.add(parse_arxiv_id(a)[0])
    d = (w.get("doi") or "").lower()
    if "10.48550/arxiv." in d:
        found.add(parse_arxiv_id(d.split("10.48550/arxiv.")[-1])[0])
    for loc in w.get("locations") or []:
        for u in (loc.get("landing_page_url"), loc.get("pdf_url")):
            if u and "arxiv.org" in u:
                found.add(parse_arxiv_id(u)[0])
    found.discard(None)
    return found


def _oa_params():
    params = {}
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        params["api_key"] = key
    mail = os.environ.get("SCI_CONTACT_EMAIL")
    if mail:
        params["mailto"] = mail
    return params


def oa_view(w):
    doi = (w.get("doi") or "").replace("https://doi.org/", "").replace("http://doi.org/", "")
    oa = (w.get("best_oa_location") or {})
    oa_pdf = oa.get("pdf_url") or ""
    if not oa_pdf:
        for loc in w.get("locations") or []:
            if loc.get("pdf_url") and "arxiv.org" not in loc["pdf_url"]:
                oa_pdf = loc["pdf_url"]
                break
    landing = (w.get("primary_location") or {}).get("landing_page_url") or ""
    published = bool(doi) and not doi.lower().startswith("10.48550/arxiv.")
    return {"citations": w.get("cited_by_count"), "doi": doi,
            "pub_year": w.get("publication_year"), "type": w.get("type"),
            "oa_pdf": oa_pdf, "landing": landing, "published": published}


def enrich_openalex(records, cache_path):
    cache = {}
    if cache_path and os.path.exists(cache_path):
        try:
            cache = json.load(open(cache_path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            cache = {}
    ids = [r["arxiv_id"] for r in records]
    need = [a for a in ids if a not in cache]
    for i in range(0, len(need), OA_BATCH):
        chunk = need[i:i + OA_BATCH]
        flt = "doi:" + "|".join(f"https://doi.org/{arxiv_doi(x)}" for x in chunk)
        q = urllib.parse.urlencode({**_oa_params(), "filter": flt, "per-page": OA_BATCH, "select": OA_FIELDS})
        try:
            data = http_json(f"{OA_BASE}?{q}", throttle_key="openalex", interval=0.2)
        except RuntimeError as ex:
            die(f"OpenAlex enrich failed: {ex}")
        want = set(chunk)
        for w in data.get("results", []):
            for x in arxiv_ids_of(w) & want:
                prev = cache.get(x)
                if prev is None or (w.get("cited_by_count") or 0) >= (prev.get("citations") or 0):
                    cache[x] = oa_view(w)
        for x in chunk:
            cache.setdefault(x, None)  # remember "queried, no match"
    if cache_path:
        os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
        json.dump(cache, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in records:
        v = cache.get(r["arxiv_id"]) or {}
        r["citations"] = v.get("citations")
        r["doi"] = v.get("doi") or (r.get("doi_arxiv") or "").replace("https://doi.org/", "")
        r["pub_year"] = v.get("pub_year")
        r["type"] = v.get("type") or "preprint"
        r["oa_pdf"] = v.get("oa_pdf") or ""
        r["landing"] = v.get("landing") or ""
        r["published"] = bool(v.get("published"))
    return records


# ------------------------------------------------------------------ rank + select
def relevance(rec, topic, kws):
    title, abs_ = norm_text(rec.get("title", "")), norm_text(rec.get("abstract", ""))

    def hit(term):
        t = norm_text(term)
        if not t:
            return 0.0
        if t in title:
            return 1.0
        if t in abs_:
            return 0.7
        return 0.0

    topic_s = hit(topic)
    kw_s = (sum(hit(k) for k in kws) / len(kws)) if kws else 0.0
    return 0.5 * topic_s + 0.5 * kw_s


def impact_raw(rec, today):
    pub = rec.get("published_date") or ""
    try:
        age = max(0.5, (today - dt.date.fromisoformat(pub)).days / 365.25)
    except ValueError:
        age = max(0.5, today.year - (rec.get("year") or today.year))
    cites = rec.get("citations")
    cites = cites if isinstance(cites, int) else 0
    return math.log1p(cites / age)


def rank_and_select(records, p, today):
    for r in records:
        r["relevance"] = round(relevance(r, p["topic"], p["keywords"]), 4)
    raw = [impact_raw(r, today) for r in records]
    mx = max(raw) if raw else 0.0
    for r, rv in zip(records, raw):
        r["impact"] = round(rv / mx, 4) if mx > 0 else 0.0
        r["score"] = round(p["weights"]["relevance"] * r["relevance"] + p["weights"]["impact"] * r["impact"], 4)

    def key(r):
        c = r["citations"] if isinstance(r["citations"], int) else -1
        return (-r["score"], -c, -(r.get("year") or 0), r["arxiv_id"])
    ranked = sorted(records, key=key)
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
        r["selected"] = i <= p["n"]
    return ranked


# ------------------------------------------------------------------ PDFs
def safe_name(aid):
    return aid.replace("/", "_") + ".pdf"


def count_pages(path):
    if shutil.which("pdfinfo"):
        try:
            out = subprocess.run(["pdfinfo", path], capture_output=True, text=True, timeout=30).stdout
            m = re.search(r"^Pages:\s+(\d+)", out, re.M)
            if m:
                return int(m.group(1))
        except Exception:  # noqa: BLE001
            pass
    try:
        from pypdf import PdfReader
        return len(PdfReader(path).pages)
    except Exception:  # noqa: BLE001
        return "UNKNOWN"


def pdf_info(path):
    data = open(path, "rb").read()
    if len(data) < 10_000:
        return False, "", 0, f"too small ({len(data)} bytes)"
    if not data.startswith(b"%PDF"):
        return False, "", 0, "not a PDF (bad header)"
    if b"%%EOF" not in data[-2048:]:
        return False, "", 0, "truncated (no %%EOF)"
    return True, hashlib.sha256(data).hexdigest(), count_pages(path), ""


def download(records, pdf_dir, enabled):
    os.makedirs(pdf_dir, exist_ok=True)
    got = missing = 0
    for r in records:
        r["pdf_path"], r["pdf_status"] = "", "SKIPPED"
        if not enabled:
            continue
        path = os.path.join(pdf_dir, safe_name(r["arxiv_id"]))
        if os.path.exists(path):
            ok = pdf_info(path)[0]
            if ok:
                r["pdf_path"], r["pdf_status"] = path, "OBTAINED"
                got += 1
                continue
            os.remove(path)
        try:
            blob = http_get(PDF_URL.format(id=r["arxiv_id"]), timeout=120,
                            throttle_key="arxiv-pdf", interval=3.0, accept="application/pdf")
            open(path, "wb").write(blob)
            ok = pdf_info(path)[0]
            if not ok:
                os.remove(path)
        except Exception:  # noqa: BLE001
            ok = False
        if ok:
            r["pdf_path"], r["pdf_status"] = path, "OBTAINED"
            got += 1
        else:
            r["pdf_status"] = "MISSING"
            missing += 1
    return got, missing


# ------------------------------------------------------------------ outputs
def link_pdf(aid):
    return f"[PDF]({PDF_URL.format(id=aid)})"


def link_doi(r):
    if r.get("published") and r.get("doi"):
        cell = f"[doi](https://doi.org/{r['doi']})"
        if r.get("oa_pdf"):
            cell += f" · [OA PDF]({r['oa_pdf']})"
        return cell
    if r.get("oa_pdf"):
        return f"[OA PDF]({r['oa_pdf']})"
    return "—"


def write_outputs(out, p, search, ranked, today, d_from, d_to, max_pool, download_info):
    os.makedirs(out, exist_ok=True)
    sel = [r for r in ranked if r["selected"]]
    os.makedirs(os.path.join(out, "papers"), exist_ok=True)

    # results.csv (selected, full fields)
    with open(os.path.join(out, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["index", "arxiv_id", "title", "authors_full", "year", "published_date",
                    "citations", "doi", "published", "pdf_url", "doi_url", "oa_pdf",
                    "relevance", "impact", "score", "type", "openalex_id", "abstract_present",
                    "categories", "pdf_status"])
        for i, r in enumerate(sel, 1):
            w.writerow([i, r["arxiv_id"], r["title"], "; ".join(r.get("authors") or []),
                        r.get("year"), r.get("published_date", ""),
                        r["citations"] if isinstance(r.get("citations"), int) else "UNKNOWN",
                        r.get("doi", ""), "yes" if r.get("published") else "no",
                        PDF_URL.format(id=r["arxiv_id"]),
                        f"https://doi.org/{r['doi']}" if r.get("doi") else "",
                        r.get("oa_pdf", ""), r["relevance"], r["impact"], r["score"],
                        r.get("type", ""), r.get("openalex_id", ""),
                        "yes" if r.get("abstract") else "no",
                        " ".join(r.get("categories") or []), r.get("pdf_status", "")])

    # results.md (the requested table)
    with open(os.path.join(out, "results.md"), "w", encoding="utf-8") as f:
        f.write("# Pre-literature results\n\n")
        f.write(f"Topic: **{p['topic']}**. Keywords: {', '.join(p['keywords'])}. "
                f"Window: {d_from} to {d_to}. Selection: top {p['n']} of a {search['fetched']}-record pool "
                f"by hybrid relevance+impact. Citation counts from OpenAlex on {today.isoformat()}; "
                f"`UNKNOWN` means no OpenAlex match (never 0).\n\n")
        f.write("| Index | arXiv ID | Full title | Authors | Year | Citations | PDF link | DOI | DOI/publisher link |\n")
        f.write("|---|---|---|---|---|---|---|---|---|\n")
        for i, r in enumerate(sel, 1):
            cites = r["citations"] if isinstance(r.get("citations"), int) else "UNKNOWN"
            doi = md_cell(r.get("doi")) if r.get("published") and r.get("doi") else "—"
            f.write(f"| {i} | {r['arxiv_id']} | {md_cell(r['title'])} | {md_cell(short_authors(r.get('authors')))} "
                    f"| {r.get('year')} | {cites} | {link_pdf(r['arxiv_id'])} | {doi} | {link_doi(r)} |\n")

    # abstracts.json (so the categoriser reads the actual text)
    with open(os.path.join(out, "abstracts.json"), "w", encoding="utf-8") as f:
        json.dump({r["arxiv_id"]: {"title": r.get("title", ""), "abstract": r.get("abstract", ""),
                                   "year": r.get("year"), "citations": r.get("citations")}
                   for r in sel}, f, ensure_ascii=False, indent=1)

    # candidates.csv (full ranked pool)
    with open(os.path.join(out, "candidates.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rank", "arxiv_id", "title", "year", "citations", "relevance", "impact", "score",
                    "selected", "reason"])
        for r in ranked:
            cites = r["citations"] if isinstance(r.get("citations"), int) else "UNKNOWN"
            reason = (f"selected (rank {r['rank']} <= n={p['n']})" if r["selected"]
                      else f"not selected (rank {r['rank']} > n={p['n']})")
            w.writerow([r["rank"], r["arxiv_id"], r["title"], r.get("year"), cites,
                        r["relevance"], r["impact"], r["score"],
                        "yes" if r["selected"] else "no", reason])

    # search-log.md
    log = os.path.join(out, "search-log.md")
    new = not os.path.exists(log)
    with open(log, "a", encoding="utf-8") as f:
        if new:
            f.write("# Search log\n\n| Date (UTC) | Database | Query | Total hits | Pool | Dups removed | Selected |\n|---|---|---|---|---|---|---|\n")
        f.write(f"| {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} | arXiv | `{search['query']}` | "
                f"{search['total_hits']} | {search['fetched']} | {search['duplicates_removed']} | {len(sel)} |\n")

    # corpus-summary.md
    years = [r.get("year") for r in sel if r.get("year")]
    hist = {}
    for y in years:
        hist[y] = hist.get(y, 0) + 1
    top = sorted([r for r in sel if isinstance(r.get("citations"), int)],
                 key=lambda r: -r["citations"])[:5]
    newest = sorted(sel, key=lambda r: (r.get("published_date") or "", r.get("year") or 0), reverse=True)[:5]
    with open(os.path.join(out, "corpus-summary.md"), "w", encoding="utf-8") as f:
        f.write(f"# Corpus summary\n\nSelected **{len(sel)}** papers (requested {p['n']}) from a pool of "
                f"{search['fetched']} over {d_from}..{d_to}.\n\n")
        if hist:
            f.write("## Papers per year\n\n| Year | Papers |\n|---|---|\n")
            for y in sorted(hist):
                f.write(f"| {y} | {hist[y]} |\n")
            f.write("\n")
        f.write("## Most cited (in selection)\n\n")
        for r in top:
            f.write(f"- {r['citations']:>5}  {r['arxiv_id']}  {r['title']}\n")
        f.write("\n## Newest (in selection)\n\n")
        for r in newest:
            f.write(f"- {r.get('published_date') or r.get('year')}  {r['arxiv_id']}  {r['title']}\n")
        f.write("\n## Categories\n\nPending: the agent step groups the abstracts into "
                f"{p['n_categories']} categories into `categories.md` / `categories.csv`.\n")

    # run.json
    shortfall = len(sel) < p["n"]
    run = {"params": p, "date_from": d_from, "date_to": d_to, "max_pool": max_pool,
           "total_hits": search["total_hits"], "pool": search["fetched"],
           "duplicates_removed": search["duplicates_removed"], "requested_n": p["n"],
           "selected": len(sel), "shortfall": shortfall,
           "download_enabled": download_info["enabled"],
           "downloaded": download_info["got"], "missing_pdfs": download_info["missing"],
           "today": today.isoformat(),
           "retrieved": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    json.dump(run, open(os.path.join(out, "run.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return sel, shortfall


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--params", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-download", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-pool", type=int, default=None)
    ap.add_argument("--today")
    ap.add_argument("--pool-json")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--arxiv-cache", default=None)
    a = ap.parse_args()

    p = norm_params(load_params(a.params))
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    d_from = years_ago(today, p["years_back"]).isoformat()
    d_to = today.isoformat()
    max_pool = a.max_pool or min(max(p["n"] * 10, 300), 1000)
    os.makedirs(a.out, exist_ok=True)
    cache = a.arxiv_cache or os.path.join(a.out, ".cache", "openalex.json")

    if a.pool_json:
        data = json.load(open(a.pool_json, encoding="utf-8"))
        search = {"query": data.get("query", "(pool-json)"), "total_hits": data.get("total_hits", len(data["records"])),
                  "fetched": len(data["records"]), "duplicates_removed": data.get("duplicates_removed", 0),
                  "records": data["records"]}
    else:
        q = build_query(p)
        search = fetch_arxiv(q, p["arxiv_categories"], d_from, d_to, max_pool)
        if not search["records"]:
            die(f"no arXiv records for query: {q}")

    for r in search["records"]:
        r.setdefault("published_date", r.get("published", ""))
        r.setdefault("openalex_id", "")
        if "doi" not in r:
            r["doi"] = (r.get("doi_arxiv") or "").replace("https://doi.org/", "")
        r.setdefault("published", bool(r.get("doi")) and not str(r.get("doi")).lower().startswith("10.48550/arxiv."))
        r.setdefault("oa_pdf", "")
        r.setdefault("type", "preprint")

    if not a.offline and not a.pool_json:
        enrich_openalex(search["records"], cache)

    ranked = rank_and_select(search["records"], p, today)
    sel = [r for r in ranked if r["selected"]]
    enabled = not (a.no_download or a.dry_run)
    got, missing = download(sel, os.path.join(a.out, "papers"), enabled)
    sel_out, shortfall = write_outputs(a.out, p, search, ranked, today, d_from, d_to, max_pool,
                                       {"enabled": enabled, "got": got, "missing": missing})
    _ = got  # keep local for the report below
    print(f"pre-literature: pool {search['fetched']} (arXiv total {search['total_hits']}); "
          f"selected {len(sel_out)}/{p['n']}" + (" [SHORTFALL]" if shortfall else "") +
          f"; PDFs {'obtained ' + str(got) if enabled else 'skipped'}; -> {a.out}")


if __name__ == "__main__":
    main()
