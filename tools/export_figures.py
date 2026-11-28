#!/usr/bin/env python3
"""Export SVG figures to journal-ready raster files: exact width at 300 dpi, RGB, correct dpi metadata.

Usage: export_figures.py <project-dir> [--width-mm N ...] [--dpi 300] [--format png|tiff|jpeg]
Default width: each figure's own `data-width-mm` attribute (set by make_figures.py: 88.9 or 182), or
85 and 180 when a figure has none; --width-mm overrides. 300 dpi, png and tiff.
Reads   draft/figures/*.svg
Writes  draft/figures/export/<name>_<W>mm.<ext>      (exact pixel width = round(mm / 25.4 * dpi);
                                                       height keeps the figure's aspect ratio)
        draft/figures/export/export-report.md        (measured size, colour mode, alpha, dpi, minimum text height)
Needs   a Chromium-based browser (Google Chrome / Chromium / Edge; override with $CHROME) to rasterize,
        and macOS `sips` to convert to TIFF/JPEG and to write the dpi metadata (PNG only: dpi is patched
        directly into the file with a pHYs chunk, so no other tool is needed for PNG).
Checks  (and fails with exit 1 if violated): pixel width equals the target exactly; no alpha channel;
        colour mode RGB; dpi metadata equals --dpi; smallest text in the figure is >= 8 pt at the final
        physical size (the journal rule), computed from the SVG font sizes and the scale applied.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

BROWSERS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "google-chrome", "chromium", "chromium-browser", "microsoft-edge"]


def find_browser():
    env = os.environ.get("CHROME")
    if env and (os.path.exists(env) or shutil.which(env)):
        return env
    for b in BROWSERS:
        if os.path.exists(b) or shutil.which(b):
            return b
    return None


def svg_size(path):
    t = open(path, encoding="utf-8").read(600)
    m = re.search(r'width="(\d+)"\s+height="(\d+)"', t)
    return (int(m.group(1)), int(m.group(2))) if m else None


def svg_width_mm(path):
    m = re.search(r'data-width-mm="([\d.]+)"', open(path, encoding="utf-8").read(600))
    return float(m.group(1)) if m else None


def min_font_px(path):
    sizes = [float(x) for x in re.findall(r'font-size="([\d.]+)"', open(path, encoding="utf-8").read())]
    return min(sizes) if sizes else None


def png_info(path):
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h, depth, ctype = struct.unpack(">IIBB", d[16:26])
    dpi = None
    i = 8
    while i < len(d):
        ln, typ = struct.unpack(">I4s", d[i:i + 8])
        if typ == b"pHYs":
            ppx, _, unit = struct.unpack(">IIB", d[i + 8:i + 17])
            dpi = round(ppx * 0.0254) if unit == 1 else None
        i += 12 + ln
    return {"w": w, "h": h, "colortype": ctype, "alpha": ctype in (4, 6), "dpi": dpi}


def set_png_dpi(path, dpi):
    d = open(path, "rb").read()
    ppm = round(dpi / 0.0254)
    chunk = b"pHYs" + struct.pack(">IIB", ppm, ppm, 1)
    new = struct.pack(">I", 9) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)
    out, i, done = bytearray(d[:8]), 8, False
    while i < len(d):
        ln, typ = struct.unpack(">I4s", d[i:i + 8])
        c = d[i:i + 12 + ln]
        if typ == b"pHYs":
            c = new; done = True
        elif typ == b"IDAT" and not done:
            out += new; done = True
        out += c
        i += 12 + ln
    open(path, "wb").write(bytes(out))


def strip_alpha(png_path):
    """Chrome screenshots are opaque (hasAlpha: no); re-check and flatten via sips if needed."""
    info = png_info(png_path)
    if info and info["alpha"]:
        subprocess.run(["sips", "-s", "format", "jpeg", png_path, "--out", png_path + ".jpg"], capture_output=True)
        subprocess.run(["sips", "-s", "format", "png", png_path + ".jpg", "--out", png_path], capture_output=True)
        os.remove(png_path + ".jpg")


def rasterize(browser, svg, w_px, h_px, w_svg, out_png):
    scale = w_px / w_svg
    tmp = tempfile.mkdtemp(prefix="figexp_")
    html = os.path.join(tmp, "p.html")
    open(html, "w").write(f'<!doctype html><html><body style="margin:0;background:#fff"><img src="file://{os.path.abspath(svg)}" '
                          f'style="width:{w_svg}px;height:{h_svg_of(svg)}px;display:block"></body></html>')
    # Chrome rounds window*scale; render slightly larger then crop to the exact size with sips
    over_w, over_h = w_px + 8, h_px + 8
    cmd = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={scale:.6f}",
           f"--window-size={int(over_w / scale) + 2},{int(over_h / scale) + 2}", f"--screenshot={out_png}", "file://" + html]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    shutil.rmtree(tmp, ignore_errors=True)
    if not os.path.exists(out_png):
        raise RuntimeError("browser did not write a screenshot: " + (r.stderr or "")[-200:])
    info = png_info(out_png)
    # crop (sips -c height width, from top-left via --cropOffset 0 0) to exact size
    subprocess.run(["sips", "--cropToHeightWidth", str(h_px), str(w_px), "--cropOffset", "0", "0", out_png], capture_output=True)


def h_svg_of(svg):
    s = svg_size(svg)
    return s[1]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if args else 2)
    root = args[0]
    if not os.path.isdir(root):
        print(f"ERROR: project directory not found: {root}", file=sys.stderr); sys.exit(2)

    def opts(name, default):
        out, i = [], 0
        while i < len(sys.argv):
            if sys.argv[i] == name and i + 1 < len(sys.argv):
                out.append(sys.argv[i + 1])
            i += 1
        return out or default
    override = opts("--width-mm", None)
    dpi = int(opts("--dpi", ["300"])[0])
    fmts = opts("--format", ["png", "tiff"])
    browser = find_browser()
    if not browser:
        print("ERROR: no Chromium-based browser found (set $CHROME)", file=sys.stderr); sys.exit(2)
    if not shutil.which("sips") and any(f != "png" for f in fmts):
        print("ERROR: macOS `sips` is needed for tiff/jpeg", file=sys.stderr); sys.exit(2)
    fdir = os.path.join(root, "draft", "figures")
    outdir = os.path.join(fdir, "export")
    os.makedirs(outdir, exist_ok=True)
    rep = ["# Figure export report", "", f"Generated by tools/export_figures.py. Target: {dpi} dpi, RGB, width per figure from its data-width-mm (IEEE: 88.9 or 182 mm).",
           "", "| File | px (w x h) | mm (w x h) | colour | alpha | dpi tag | min text at final size | result |", "|---|---|---|---|---|---|---|---|"]
    bad = 0
    for svg in sorted(f for f in os.listdir(fdir) if f.endswith(".svg")):
        base = svg[:-4]
        sz = svg_size(os.path.join(fdir, svg))
        mf = min_font_px(os.path.join(fdir, svg))
        own = svg_width_mm(os.path.join(fdir, svg))
        widths = [float(w) for w in override] if override else ([own] if own else [88.9, 182])
        for wmm in widths:
            w_px = round(wmm / 25.4 * dpi)
            wl = (f"{wmm:g}")
            h_px = round(w_px * sz[1] / sz[0])
            png = os.path.join(outdir, f"{base}_{wl}mm.png")
            try:
                rasterize(browser, os.path.join(fdir, svg), w_px, h_px, sz[0], png)
            except Exception as e:  # noqa: BLE001
                rep.append(f"| {base}_{wmm}mm.png | - | - | - | - | - | - | FAIL: {str(e)[:60]} |"); bad += 1; continue
            strip_alpha(png)
            set_png_dpi(png, dpi)
            info = png_info(png)
            scale = w_px / sz[0]
            pt = mf * scale / dpi * 72 if mf else None   # SVG px -> output px -> inches -> points
            ok = (info["w"] == w_px and info["h"] == h_px and not info["alpha"] and info["colortype"] == 2 and info["dpi"] == dpi
                  and (pt is None or pt >= 8))
            if not ok:
                bad += 1
            rep.append(f"| {os.path.basename(png)} | {info['w']} x {info['h']} | {info['w']/dpi*25.4:.1f} x {info['h']/dpi*25.4:.1f} | "
                       f"{'RGB' if info['colortype']==2 else 'other('+str(info['colortype'])+')'} | {'yes' if info['alpha'] else 'no'} | {info['dpi']} | "
                       f"{'%.2f pt' % pt if pt else 'n/a'} | {'OK' if ok else 'FAIL'} |")
            for fmt in fmts:
                if fmt == "png":
                    continue
                ext = {"tiff": "tif", "jpeg": "jpg"}[fmt]
                dst = os.path.join(outdir, f"{base}_{wl}mm.{ext}")
                subprocess.run(["sips", "-s", "format", fmt, "-s", "dpiWidth", str(dpi), "-s", "dpiHeight", str(dpi), png, "--out", dst], capture_output=True)
                r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "space", "-g", "dpiWidth", "-g", "hasAlpha", dst], capture_output=True, text=True).stdout
                g = lambda k: (re.search(k + r":\s*(\S+)", r) or [None, "?"])[1]  # noqa: E731
                good = g("pixelWidth") == str(w_px) and g("space") == "RGB" and g("hasAlpha") == "no" and float(g("dpiWidth") or 0) == dpi
                bad += 0 if good else 1
                rep.append(f"| {os.path.basename(dst)} | {g('pixelWidth')} wide | - | {g('space')} | {g('hasAlpha')} | {g('dpiWidth')} | - | {'OK' if good else 'FAIL'} |")
    for svg in sorted(f for f in os.listdir(fdir) if f.endswith(".svg")):
        sz = svg_size(os.path.join(fdir, svg)); pdf = os.path.join(outdir, svg[:-4] + ".pdf")
        h = os.path.join(tempfile.mkdtemp(prefix="figpdf_"), "v.html")
        open(h, "w").write(f'<!doctype html><html><head><style>@page{{size:{sz[0]}pt {sz[1]}pt;margin:0}}html,body{{margin:0}}</style></head>'
                           f'<body><img src="file://{os.path.abspath(os.path.join(fdir, svg))}" style="width:{sz[0]}pt;height:{sz[1]}pt;display:block"></body></html>')
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", "file://" + h], capture_output=True, timeout=120)
        ok = os.path.exists(pdf) and open(pdf, "rb").read(4) == b"%PDF"
        pages = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout if ok and shutil.which("pdfinfo") else ""
        mm = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", pages)
        rep.append(f"| {os.path.basename(pdf)} | vector PDF | {('%.1f x %.1f mm' % (float(mm.group(1))/72*25.4, float(mm.group(2))/72*25.4)) if mm else '-'} | vector | - | - | - | {'OK' if ok else 'FAIL'} |")
        bad += 0 if ok else 1
    open(os.path.join(outdir, "export-report.md"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))
    print(f"\n{'ALL OK' if not bad else str(bad) + ' FAILED'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
