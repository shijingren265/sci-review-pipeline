#!/usr/bin/env python3
"""Download PDFs for the INCLUDEd records in search/results.csv from arXiv.

Usage:
  download_pdfs.py --results search/results.csv --out literature/pdfs \
      [--status literature/paper-status.csv] [--limit N]

- Files: literature/pdfs/<arxiv_id>.pdf   (old-style ids: '/' replaced by '_')
- Rate limit: 1 request / 3 s, descriptive User-Agent (set SCI_CONTACT_EMAIL).
- Resumable: valid existing files are kept; status CSV is rewritten at the end. Paths in the
  status CSV are relative to the project root (parent of literature/).
- Validation: %PDF header, %%EOF trailer, size > 10 KB, SHA-256 recorded, page count
  (pdfinfo, else pypdf, else UNKNOWN). Invalid files are deleted and marked MISSING.
- Only arXiv's own PDF endpoint is used. No other sources, no scraping.
"""
import argparse
import csv
import hashlib
import os
import re

from _common import http_get

PDF_URL = "https://arxiv.org/pdf/{id}"


def safe_name(arxiv_id):
    return arxiv_id.replace("/", "_") + ".pdf"


def count_pages(path):
    """Page count via pdfinfo, then pypdf; 'UNKNOWN' if neither works (never a guessed 0)."""
    import shutil
    import subprocess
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
    """Return (ok, sha256, pages, note)."""
    data = open(path, "rb").read()
    if len(data) < 10_000:
        return False, "", 0, f"too small ({len(data)} bytes)"
    if not data.startswith(b"%PDF"):
        return False, "", 0, "not a PDF (bad header)"
    if b"%%EOF" not in data[-2048:]:
        return False, "", 0, "truncated (no %%EOF)"
    sha = hashlib.sha256(data).hexdigest()
    pages = count_pages(path)
    return True, sha, pages, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--status", default=None)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    # Paths in the status file are stored relative to the project root (the parent of
    # `literature/`), so the file stays valid wherever the script is run from.
    proj_root = os.path.dirname(os.path.dirname(os.path.abspath(a.out)))
    rel = lambda p: os.path.relpath(os.path.abspath(p), proj_root)  # noqa: E731
    status_path = a.status or os.path.join(os.path.dirname(os.path.abspath(a.out)), "paper-status.csv")
    rows = [r for r in csv.DictReader(open(a.results, encoding="utf-8")) if r["decision"] == "INCLUDE"]
    if a.limit:
        rows = rows[:a.limit]

    out_rows = []
    for r in rows:
        aid = r["arxiv_id"]
        path = os.path.join(a.out, safe_name(aid))
        note = ""
        if os.path.exists(path):
            ok, sha, pages, note = pdf_info(path)
            if ok:
                out_rows.append([aid, "OBTAINED", "arxiv", rel(path), sha, pages, "already present"])
                print(f"= {aid} (already present, {pages} pp)")
                continue
            os.remove(path)
        try:
            blob = http_get(PDF_URL.format(id=aid), timeout=120, throttle_key="arxiv-pdf", interval=3.0, accept="application/pdf")
            open(path, "wb").write(blob)
            ok, sha, pages, note = pdf_info(path)
            if not ok:
                os.remove(path)
        except Exception as ex:  # noqa: BLE001
            ok, sha, pages, note = False, "", 0, f"download failed: {ex}"
        out_rows.append([aid, "OBTAINED" if ok else "MISSING", "arxiv", rel(path) if ok else "", sha, pages, note])
        print(f"{'+' if ok else '!'} {aid} {'OK, %s pp' % pages if ok else note}")

    with open(status_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["paper_id", "status", "source", "path", "sha256", "pages", "note"])
        w.writerows(out_rows)
    got = sum(1 for r in out_rows if r[1] == "OBTAINED")
    print(f"PDFs: obtained {got}/{len(out_rows)}; status -> {status_path}")


if __name__ == "__main__":
    main()
