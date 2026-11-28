#!/usr/bin/env python3
"""Extract reading-order text from the PDFs in literature/pdfs/ to literature/text/<id>.txt.

Usage: pdf_to_text.py <project-dir> [--ids ID ID ...]

Also writes <id>.paged.txt with '===== PDF PAGE n =====' markers (for reading in chunks).
Pages are separated by form feed (\\f), so page N of the PDF is split("\\f")[N-1]; this is the page
numbering used by evidence rows (`page` = PDF page index, 1-based, as in a PDF viewer).
Uses `pdftotext` (poppler, reading order - do NOT use -layout: it interleaves two-column papers),
else `pypdf`. Prints words/page per paper; < 150 words/page suggests a scanned PDF (mark the note
UNREADABLE rather than inventing content).
"""
import glob
import os
import shutil
import subprocess
import sys


def extract(pdf):
    if shutil.which("pdftotext"):
        return subprocess.run(["pdftotext", pdf, "-"], capture_output=True, timeout=180).stdout.decode("utf-8", "ignore")
    try:
        from pypdf import PdfReader
        return "\f".join((p.extract_text() or "") for p in PdfReader(pdf).pages) + "\f"
    except Exception:  # noqa: BLE001
        print("ERROR: install poppler (pdftotext) or `pip install pypdf`", file=sys.stderr)
        sys.exit(2)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(2)
    root = args[0]
    ids = None
    if "--ids" in sys.argv:
        ids = set(sys.argv[sys.argv.index("--ids") + 1:])
    out_dir = os.path.join(root, "literature", "text")
    os.makedirs(out_dir, exist_ok=True)
    for pdf in sorted(glob.glob(os.path.join(root, "literature", "pdfs", "*.pdf"))):
        pid = os.path.basename(pdf)[:-4]
        if ids and pid not in ids:
            continue
        t = extract(pdf)
        open(os.path.join(out_dir, pid + ".txt"), "w", encoding="utf-8").write(t)
        # paged copy for humans/agents: explicit page markers, so a reader can cite "PDF page N" safely
        pgs = t.split("\f")
        if pgs and not pgs[-1].strip():
            pgs = pgs[:-1]
        with open(os.path.join(out_dir, pid + ".paged.txt"), "w", encoding="utf-8") as f:
            for n, pg in enumerate(pgs, 1):
                f.write(f"\n===== PDF PAGE {n} =====\n{pg}\n")
        pages = max(1, t.count("\f"))
        wpp = len(t.split()) / pages
        print(f"{pid}: {pages} pages, {wpp:.0f} words/page" + ("  <-- looks scanned?" if wpp < 150 else ""))


if __name__ == "__main__":
    main()
