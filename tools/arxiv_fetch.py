#!/usr/bin/env python3
"""Search arXiv and write de-duplicated raw candidates.

Usage:
  arxiv_fetch.py --query 'ti:survey AND abs:"large language model"' \
      [--cat cs.CL --cat cs.LG] [--from 2020-01-01] [--to 2026-12-31] \
      [--max 200] --out search/raw.json [--log search/search-log.md]

The query is passed to the arXiv API as-is (fields: ti: abs: au: cat: all:).
Categories and the date range are AND-ed on. Falls back to nothing silently:
if arXiv is unreachable the script exits non-zero (use OpenAlex search instead).
Rate limit: 1 request / 3 s, as arXiv asks.
"""
import argparse
import datetime as dt
import json
import os
import urllib.parse
import xml.etree.ElementTree as ET

from _common import die, http_get, norm_title, parse_arxiv_id

API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/"}
PAGE = 100


def build_query(query, cats, d_from, d_to):
    parts = [f"({query})"]
    if cats:
        parts.append("(" + " OR ".join(f"cat:{c}" for c in cats) + ")")
    if d_from or d_to:
        f = (d_from or "1991-01-01").replace("-", "") + "0000"
        t = (d_to or dt.date.today().isoformat()).replace("-", "") + "2359"
        parts.append(f"submittedDate:[{f} TO {t}]")
    return " AND ".join(parts)


def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    total = int(root.findtext("o:totalResults", "0", NS))
    out = []
    for e in root.findall("a:entry", NS):
        base, ver = parse_arxiv_id(e.findtext("a:id", "", NS))
        if not base:
            continue
        out.append({
            "arxiv_id": base,
            "version": ver,
            "title": " ".join((e.findtext("a:title", "", NS) or "").split()),
            "authors": [a.findtext("a:name", "", NS) for a in e.findall("a:author", NS)],
            "published": (e.findtext("a:published", "", NS) or "")[:10],
            "year": int((e.findtext("a:published", "", NS) or "0000")[:4]),
            "abstract": " ".join((e.findtext("a:summary", "", NS) or "").split()),
            "categories": [c.get("term") for c in e.findall("a:category", NS)],
            "doi_published": e.findtext("{http://arxiv.org/schemas/atom}doi", None),
        })
    return total, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", required=True)
    ap.add_argument("--cat", action="append", default=[])
    ap.add_argument("--from", dest="d_from")
    ap.add_argument("--to", dest="d_to")
    ap.add_argument("--max", type=int, default=200)
    ap.add_argument("--sort", default="relevance", choices=["relevance", "submittedDate", "lastUpdatedDate"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--log")
    a = ap.parse_args()

    q = build_query(a.query, a.cat, a.d_from, a.d_to)
    seen_id, seen_title, rows, total = set(), set(), [], None
    dups = 0
    start = 0
    while len(rows) < a.max:
        n = min(PAGE, a.max - len(rows))
        params = urllib.parse.urlencode({"search_query": q, "start": start, "max_results": n,
                                         "sortBy": a.sort, "sortOrder": "descending"})
        try:
            xml = http_get(f"{API}?{params}", throttle_key="arxiv", interval=3.0, retries=4)
            total, page = parse_feed(xml)
        except Exception as ex:  # noqa: BLE001
            die(f"arXiv API failed: {ex}. Fall back to OpenAlex search (see sci-03 skill).")
        if not page:
            break
        for r in page:
            nt = norm_title(r["title"])
            if r["arxiv_id"] in seen_id or nt in seen_title:
                dups += 1
                continue
            seen_id.add(r["arxiv_id"])
            seen_title.add(nt)
            rows.append(r)
        start += len(page)
        if start >= total:
            break

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"query": q, "total_hits": total, "fetched": len(rows), "duplicates_removed": dups,
                   "retrieved": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   "records": rows}, f, ensure_ascii=False, indent=1)
    if a.log:
        os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
        new = not os.path.exists(a.log)
        with open(a.log, "a", encoding="utf-8") as f:
            if new:
                f.write("# Search log\n\n| Date (UTC) | Database | Query string | Total hits | Fetched | Duplicates removed |\n|---|---|---|---|---|---|\n")
            f.write(f"| {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} | arXiv | `{q}` | {total} | {len(rows)} | {dups} |\n")
    print(f"arXiv: {total} total hits, fetched {len(rows)} unique records ({dups} duplicates removed) -> {a.out}")


if __name__ == "__main__":
    main()
