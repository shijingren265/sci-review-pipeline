#!/usr/bin/env python3
"""Enrich arXiv records with OpenAlex citation counts and apply the candidate-selection rule.

Usage:
  openalex_enrich.py --raw search/raw.json --out-dir search \
      [--min-citations 20] [--recent-months 12] [--today 2026-11-28]

Reads  : search/raw.json            (from arxiv_fetch.py)
Writes : search/results.csv         (ALL records: decision + reason + full authors + OpenAlex id)
         search/results.md          (SELECTED records only; columns exactly:
                                     Index | arXiv ID | Full title | Authors | Year | Citations)

Selection rule (the "OpenAlex citation rule"):
  INCLUDE if cited_by_count >= --min-citations
  INCLUDE if published within the last --recent-months months (preprint grace: new papers
          have had no time to be cited)
  otherwise EXCLUDE. Records with no OpenAlex match have Citations = UNKNOWN (never 0) and are
  INCLUDEd only through the recency grace; the reason says so, so a human can review them.

Manual overrides: --overrides search/overrides.csv (columns: arxiv_id,decision,reason) is applied
after the rule, so a researcher's INCLUDE/EXCLUDE survives every re-run. The reason is prefixed
"MANUAL:". Overrides for ids not in raw.json are reported and ignored.

Auth: set OPENALEX_API_KEY (free key, https://openalex.org/settings/api). Without a key the
shared per-IP free quota is small. Also set SCI_CONTACT_EMAIL for the polite pool.
"""
import argparse
import csv
import datetime as dt
import json
import os
import urllib.parse

from _common import die, http_json, norm_title, parse_arxiv_id

BASE = "https://api.openalex.org/works"
FIELDS = "id,doi,display_name,publication_year,cited_by_count,ids,locations"
BATCH = 40


def with_key(params):
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        params["api_key"] = key
    mail = os.environ.get("SCI_CONTACT_EMAIL")
    if mail:
        params["mailto"] = mail
    return params


def arxiv_doi(arxiv_id):
    return f"10.48550/arxiv.{arxiv_id.lower()}"


def arxiv_ids_of(w):
    """All arXiv ids an OpenAlex work is linked to. When OpenAlex has merged a preprint into its
    published version, the work's own DOI is the journal DOI, so matching on the arXiv DOI string
    would miss it; ids.arxiv and the locations still carry the arXiv id."""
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


def lookup_by_doi(ids):
    """Return {arxiv_id: openalex work dict}. Batched filter on the arXiv DOI; the returned works
    are then mapped back through every arXiv id they carry (see arxiv_ids_of). If two returned
    works claim the same id, the one with more citations wins."""
    found = {}
    for i in range(0, len(ids), BATCH):
        chunk = ids[i:i + BATCH]
        flt = "doi:" + "|".join(f"https://doi.org/{arxiv_doi(x)}" for x in chunk)
        q = urllib.parse.urlencode(with_key({"filter": flt, "per-page": BATCH, "select": FIELDS}))
        data = http_json(f"{BASE}?{q}", throttle_key="openalex", interval=0.2)
        want = set(chunk)
        for w in data.get("results", []):
            for x in arxiv_ids_of(w) & want:
                if x not in found or (w.get("cited_by_count") or 0) > (found[x].get("cited_by_count") or 0):
                    found[x] = w
    return found


def lookup_by_title(title, year):
    q = urllib.parse.urlencode(with_key({
        "filter": f"title.search:{title.replace(',', ' ').replace(':', ' ')}",
        "per-page": 5, "select": FIELDS}))
    try:
        data = http_json(f"{BASE}?{q}", throttle_key="openalex", interval=0.2)
    except Exception:  # noqa: BLE001
        return None
    nt = norm_title(title)
    for w in data.get("results", []):
        if norm_title(w.get("display_name") or "") == nt and abs((w.get("publication_year") or 0) - year) <= 1:
            return w
    return None


def months_between(d_from, d_to):
    return (d_to.year - d_from.year) * 12 + (d_to.month - d_from.month) - (1 if d_to.day < d_from.day else 0)


def short_authors(authors):
    if not authors:
        return "UNKNOWN"
    return authors[0] if len(authors) == 1 else f"{authors[0]} et al."


def md_cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--min-citations", type=int, default=20)
    ap.add_argument("--recent-months", type=int, default=12)
    ap.add_argument("--overrides", help="CSV with columns arxiv_id,decision,reason (manual decisions)")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD) for reproducibility")
    a = ap.parse_args()

    raw = json.load(open(a.raw, encoding="utf-8"))
    recs = raw["records"]
    if not recs:
        die("no records in raw.json")
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()

    try:
        by_id = lookup_by_doi([r["arxiv_id"] for r in recs])
    except RuntimeError as ex:
        die(f"OpenAlex lookup failed: {ex}")
    rows = []
    for r in recs:
        w = by_id.get(r["arxiv_id"]) or lookup_by_title(r["title"], r["year"])
        cites = w.get("cited_by_count") if w else None
        pub = dt.date.fromisoformat(r["published"]) if r["published"] else None
        age = months_between(pub, today) if pub else 999
        recent = age < a.recent_months
        if cites is not None and cites >= a.min_citations:
            dec, why = "INCLUDE", f"citations {cites} >= {a.min_citations}"
        elif recent:
            dec = "INCLUDE"
            why = f"recent preprint ({age} mo < {a.recent_months}); citations " + (str(cites) if cites is not None else "UNKNOWN")
        elif cites is None:
            dec, why = "EXCLUDE", f"citations UNKNOWN (no OpenAlex match) and older than {a.recent_months} mo - review manually"
        else:
            dec, why = "EXCLUDE", f"citations {cites} < {a.min_citations} and older than {a.recent_months} mo"
        rows.append({**r, "citations": cites if cites is not None else "UNKNOWN",
                     "openalex_id": (w or {}).get("id", ""), "decision": dec, "reason": why})

    if a.overrides and os.path.exists(a.overrides):
        ov = {r["arxiv_id"].strip(): r for r in csv.DictReader(open(a.overrides, encoding="utf-8"))}
        known = {r["arxiv_id"] for r in rows}
        for r in rows:
            o = ov.get(r["arxiv_id"])
            if o:
                d = o["decision"].strip().upper()
                if d not in ("INCLUDE", "EXCLUDE"):
                    die(f"override for {r['arxiv_id']}: decision must be INCLUDE or EXCLUDE, got {d!r}")
                r["decision"], r["reason"] = d, "MANUAL: " + (o.get("reason") or "no reason given").strip()
        for k in ov:
            if k not in known:
                print(f"note: override for {k} ignored (not in raw.json)")

    rows.sort(key=lambda x: (-(x["citations"] if isinstance(x["citations"], int) else -1), x["arxiv_id"]))
    os.makedirs(a.out_dir, exist_ok=True)

    with open(os.path.join(a.out_dir, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["index", "arxiv_id", "title", "authors_full", "year", "citations", "openalex_id",
                    "decision", "reason", "published", "categories"])
        for i, r in enumerate(rows, 1):
            w.writerow([i, r["arxiv_id"], r["title"], "; ".join(r["authors"]), r["year"], r["citations"],
                        r["openalex_id"], r["decision"], r["reason"], r["published"], " ".join(r["categories"])])

    sel = [r for r in rows if r["decision"] == "INCLUDE"]
    unknown = sum(1 for r in rows if r["citations"] == "UNKNOWN")
    with open(os.path.join(a.out_dir, "results.md"), "w", encoding="utf-8") as f:
        f.write("# Query results - selected candidates\n\n")
        f.write(f"Rule: citations >= {a.min_citations} (OpenAlex) OR published within {a.recent_months} months. "
                f"Retrieved {len(rows)}, selected {len(sel)}, citations UNKNOWN for {unknown}. "
                f"Citation counts from OpenAlex on {today.isoformat()}. Full list and reasons: `results.csv`.\n\n")
        f.write("| Index | arXiv ID | Full title | Authors | Year | Citations |\n|---|---|---|---|---|---|\n")
        for i, r in enumerate(sel, 1):
            f.write(f"| {i} | {r['arxiv_id']} | {md_cell(r['title'])} | {md_cell(short_authors(r['authors']))} | {r['year']} | {r['citations']} |\n")
    print(f"OpenAlex: matched {sum(1 for r in rows if r['citations'] != 'UNKNOWN')}/{len(rows)}; "
          f"selected {len(sel)}; excluded {len(rows) - len(sel)}; UNKNOWN {unknown}")
    if not os.environ.get("OPENALEX_API_KEY"):
        print("note: OPENALEX_API_KEY not set - running on the shared free quota.")


if __name__ == "__main__":
    main()
