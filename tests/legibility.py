#!/usr/bin/env python3
"""Small-size legibility benchmark: typeset -> rasterize at real pixel size -> OCR -> error rate.

    .venv/bin/python tests/legibility.py FONT.ttf [FONT2.ttf ...] [--sizes 16,20,24,32,48]

Each font sets the same sentences with its own advances + GPOS pair kerning, is
rasterized by rsvg-convert at the given pixel size (font size = em in px, grey
antialiasing like a screen), upscaled 3x (standard OCR preprocessing; the blur
from the small raster stays), then read by tesseract. Score = character error
rate (Levenshtein / length) against the text in capitals, since the fox fonts
map lowercase to the capitals. Lower is better. OCR is only a proxy for human
reading, so compare fonts against each other, not to zero.
Images go to tests/out/ for eyeballing.
"""
import argparse
import pathlib
import subprocess
import sys
import tempfile

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
TEXT = [
    "The quick brown fox jumps over the lazy dog.",
    "Foxes have upright ears, a pointed snout and a long bushy tail.",
    "Open daily from 9 to 5, closed on Sundays and holidays.",
    "Pack my box with five dozen liquor jugs!",
]


def kerning(font):
    vals = {}
    if "GPOS" in font:
        for lk in font["GPOS"].table.LookupList.Lookup:
            if lk.LookupType != 2:  # only plain pair kerning (all the fox fonts use)
                continue
            for st in lk.SubTable:
                if st.Format != 1:
                    continue
                cov = st.Coverage.glyphs
                for i, ps in enumerate(st.PairSet):
                    for r in ps.PairValueRecord:
                        vals[(cov[i], r.SecondGlyph)] = r.Value1.XAdvance
    return vals


def typeset_svg(font_path, px):
    f = TTFont(font_path)
    gs, cmap, hmtx, upm = f.getGlyphSet(), f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    kern = kerning(f)
    asc, desc = f["hhea"].ascent, -f["hhea"].descent
    line_h = asc + desc
    paths, width = [], 0
    for li, line in enumerate(TEXT):
        x, prev = 0, None
        base = asc + li * line_h
        for ch in line:
            g = cmap.get(ord(ch), ".notdef")
            if prev:
                x += kern.get((prev, g), 0)
            pen = SVGPathPen(gs)
            gs[g].draw(pen)
            cmd = pen.getCommands()
            if cmd:
                paths.append(f'<path transform="translate({x},{base}) scale(1,-1)" d="{cmd}"/>')
            x += hmtx[g][0]
            prev = g
        width = max(width, x)
    pad = upm // 2
    W, H = width + 2 * pad, line_h * len(TEXT) + 2 * pad
    s = px / upm
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} {-pad} {W} {H}" '
            f'width="{W * s:.0f}" height="{H * s:.0f}"><rect x="{-pad}" y="{-pad}" width="{W}" height="{H}" fill="#fff"/>'
            f'<g fill="#000">{"".join(paths)}</g></svg>')


def levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def norm(s):
    return " ".join(s.upper().split())


def score(font_path, px, outdir):
    stem = f"{pathlib.Path(font_path).stem}-{px}px"
    with tempfile.TemporaryDirectory() as td:
        svg = pathlib.Path(td) / "t.svg"
        png = outdir / f"{stem}.png"
        big = pathlib.Path(td) / "big.png"
        svg.write_text(typeset_svg(font_path, px))
        subprocess.run(["rsvg-convert", str(svg), "-o", str(png)], check=True)
        subprocess.run(["magick", str(png), "-filter", "Triangle", "-resize", "300%", str(big)], check=True)
        out = subprocess.run(["tesseract", str(big), "-", "--psm", "6", "-l", "eng"],
                             capture_output=True, text=True, check=True).stdout
    truth, got = norm(" ".join(TEXT)), norm(out)
    return levenshtein(truth, got) / len(truth), got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fonts", nargs="+")
    ap.add_argument("--sizes", default="16,20,24,32,48")
    ap.add_argument("--show", action="store_true", help="print what OCR read")
    a = ap.parse_args()
    sizes = [int(s) for s in a.sizes.split(",")]
    outdir = HERE / "out"
    outdir.mkdir(exist_ok=True)
    print("character error rate (lower is better)")
    print(f"{'font':34}" + "".join(f"{s:>7}px" for s in sizes))
    for fp in a.fonts:
        row, reads = [], []
        for px in sizes:
            cer, got = score(fp, px, outdir)
            row.append(cer)
            reads.append((px, got))
        print(f"{pathlib.Path(fp).name:34}" + "".join(f"{c:>9.0%}" for c in row))
        if a.show:
            for px, got in reads:
                print(f"    {px}px: {got[:110]}")


if __name__ == "__main__":
    sys.exit(main())
