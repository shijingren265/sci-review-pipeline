#!/usr/bin/env python3
"""Compute every number the manuscript quotes from the data files -> synthesis/numbers.json.

Usage: make_numbers.py <project-dir>
The manuscript refers to them as {{n:key}}; render_manuscript.py substitutes the values and FAILS if a
key is unknown, so a number can never be typed by hand or drift from the data.
Inputs (all optional except the matrix): search/raw.json, search/results.csv, literature/screening.csv,
  literature/evidence/*.csv, literature/audit/{sample,result}[1-4].csv, literature/evidence/spot-check.md,
  synthesis/survey-matrix.csv, synthesis/theme-coverage.json
"""
import collections
import csv
import glob
import json
import os
import re
import statistics as st
import sys


def rows(p):
    return list(csv.DictReader(open(p, encoding="utf-8"))) if os.path.exists(p) else []


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if len(sys.argv) >= 2 else 2)
    root = sys.argv[1]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)
    P = lambda *a: os.path.join(root, *a)  # noqa: E731
    N = {}
    M = rows(P("synthesis", "survey-matrix.csv"))
    if not M:
        print("ERROR: synthesis/survey-matrix.csv missing", file=sys.stderr); sys.exit(1)
    n = len(M); N["n_surveys"] = n
    C = collections.Counter
    for col, pre in [("search_method", "search"), ("novelty_claim_type", "nov"), ("prior_survey_comparison", "prior"),
                     ("own_experiments", "exp"), ("companion_resource", "comp"), ("states_own_limitations", "lim"), ("states_cutoff", "cut")]:
        for k, v in C(r[col] for r in M).items():
            N[f"{pre}_{k.replace('-', '_')}"] = v
    for pre, keys in [("search", ["explicit", "informal", "none"]), ("nov", ["survey_first", "topic_gap", "none"]), ("prior", ["table", "text", "none"]),
                      ("exp", ["yes", "no"]), ("comp", ["yes", "no"]), ("lim", ["yes", "no"]), ("cut", ["yes", "no"])]:
        for k in keys:
            N.setdefault(f"{pre}_{k}", 0)
    N["search_any"] = N["search_explicit"] + N["search_informal"]
    N["cut_no"] = n - N["cut_yes"]; N["lim_no"] = n - N["lim_yes"]; N["comp_no"] = n - N["comp_yes"]
    N["nov_claim_any"] = N["nov_survey_first"] + N["nov_topic_gap"]
    first_no_prior = [r for r in M if r["novelty_claim_type"] == "survey-first" and r["prior_survey_comparison"] == "none"]
    first_text = [r for r in M if r["novelty_claim_type"] == "survey-first" and r["prior_survey_comparison"] == "text"]
    N["first_no_prior"], N["first_prior_text"] = len(first_no_prior), len(first_text)
    N["search_and_limits"] = sum(1 for r in M if r["search_method"] != "none" and r["states_own_limitations"] == "yes")
    # corpus
    yr = C(r["first_posted"][:4] for r in M)
    for y in ("2023", "2024", "2025", "2026"):
        N[f"posted_{y}"] = yr.get(y, 0)
    N["first_posted_min"] = min(r["first_posted"] for r in M); N["first_posted_max"] = max(r["first_posted"] for r in M)
    cit = sorted(int(r["citations_openalex"]) for r in M if r["citations_openalex"].isdigit())
    N.update(cit_min=cit[0], cit_max=cit[-1], cit_median=int(st.median(cit)), cit_ge100=sum(x >= 100 for x in cit), cit_ge20=sum(x >= 20 for x in cit))
    N["ver_v1"] = sum(r["arxiv_version"] == "v1" for r in M); N["ver_later"] = n - N["ver_v1"]
    lf = C(r["primary_leaf"].split(".")[0] for r in M)
    N.update(theme_general=lf["01"], theme_multimodal=lf["02"], theme_agents=lf["03"], theme_trust=lf["04"], theme_eff=lf["05"])
    leaf = C(r["primary_leaf"] for r in M)
    N["theme_general_families"] = leaf["01.1"]; N["theme_specific"] = leaf["01.2"]
    refs = [int(r["reference_count"]) for r in M if r["reference_count"].isdigit()]
    N.update(refs_n=len(refs), refs_min=min(refs), refs_max=max(refs), refs_median=int(st.median(refs)), refs_unusable=n - len(refs),
             refs_approx=sum(1 for r in M if r["reference_count_basis"] == "approx"))
    # search / selection flow
    raw = P("search", "raw.json")
    if os.path.exists(raw):
        d = json.load(open(raw, encoding="utf-8"))
        N["n_fetched"] = d["fetched"]; N["n_dups"] = d["duplicates_removed"]
    full = P("search_full", "raw.json")
    N["n_hits"] = json.load(open(full, encoding="utf-8"))["total_hits"] if os.path.exists(full) else (json.load(open(raw))["total_hits"] if os.path.exists(raw) else 0)
    res = rows(P("search", "results.csv"))
    if res:
        exc = [r for r in res if r["decision"] == "EXCLUDE"]
        N["n_selected"] = sum(r["decision"] == "INCLUDE" for r in res); N["n_excluded_rule"] = len(exc)
        N["n_excl_unknown"] = sum(r["citations"] == "UNKNOWN" for r in exc); N["n_excl_lowcite"] = len(exc) - N["n_excl_unknown"]
        N["n_unmatched_all"] = sum(r["citations"] == "UNKNOWN" for r in res)
    scr = rows(P("literature", "screening.csv"))
    if scr:
        N["n_kept"] = sum(r["decision"] == "KEEP" for r in scr); N["n_dropped"] = sum(r["decision"] == "DROP" for r in scr)
    N["n_not_enriched"] = N["n_hits"] - N.get("n_fetched", 0)
    # evidence
    ev = []
    for f in glob.glob(P("literature", "evidence", "[0-9]*.csv")):
        ev += rows(f)
    N["evidence_rows"] = len(ev); N["evidence_papers"] = len({r["paper_id"] for r in ev})
    low = sum(r["confidence"] == "low" for r in ev); N["evidence_low_conf"] = low
    # audit
    ar = []
    for g in range(1, 5):
        ar += rows(P("literature", "audit", f"result{g}.csv"))
    if ar:
        N["audit_rows"] = len(ar)
        N["audit_claim_partly"] = sum(r["claim_supported"].strip().upper() == "PARTLY" for r in ar)
        N["audit_claim_no"] = sum(r["claim_supported"].strip().upper() == "NO" for r in ar)
        N["audit_value_partly"] = sum(r["value_supported"].strip().upper() == "PARTLY" for r in ar)
        N["audit_quote_ok"] = sum(r["quote_ok"].strip().upper() == "YES" for r in ar)
        N["audit_flagged"] = sum(1 for r in ar if r["claim_supported"].strip().upper() != "YES" or r["value_supported"].strip().upper() not in ("YES", "N/A", ""))
        N["audit_papers"] = len({r["paper_id"] for r in ar})
        N["audit_claim_partly_pct"] = round(100 * N["audit_claim_partly"] / len(ar))
    full_re = rows(P("literature", "audit", "result_2508.15361.csv"))
    if full_re:
        N["reaudit_rows"] = len(full_re)
        N["reaudit_claim_partly"] = sum(r["claim_supported"].strip().upper() == "PARTLY" for r in full_re)
        N["reaudit_corrected"] = sum(1 for r in full_re if r["fix_claim"].strip() or r["fix_value"].strip())
    sp = P("literature", "evidence", "spot-check.md")
    if os.path.exists(sp):
        t = open(sp, encoding="utf-8").read()
        N["spot_ok"] = len(re.findall(r"\| OK \|$", t, re.M)); N["spot_error"] = len(re.findall(r"\| ERROR \|$", t, re.M))
        N["spot_pending"] = t.count("(pending)"); N["spot_rows"] = N["spot_ok"] + N["spot_error"] + N["spot_pending"]
    cov = json.load(open(P("synthesis", "theme-coverage.json"), encoding="utf-8")) if os.path.exists(P("synthesis", "theme-coverage.json")) else {}
    meta = cov.get("_meta", {})
    N["chal_rows"] = meta.get("rows_in_sections", 0); N["chal_papers"] = meta.get("papers_with_rows", 0); N["chal_papers_theme"] = meta.get("papers_matching_any_theme", 0)
    N["chal_papers_none"] = n - N["chal_papers"]
    for k, v in cov.items():
        if not k.startswith("_"):
            N["theme_cov_" + re.sub(r"[^a-z]+", "_", k.lower()).strip("_")] = len(v)
    os.makedirs(P("synthesis"), exist_ok=True)
    json.dump(N, open(P("synthesis", "numbers.json"), "w"), indent=1, sort_keys=True)
    print(f"{len(N)} numbers -> synthesis/numbers.json")


if __name__ == "__main__":
    main()
