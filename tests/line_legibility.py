#!/usr/bin/env python3
"""OCR legibility of the line fonts: the sentences, typesetting and score of tests/legibility.py,
as the median of three readings (raster enlarged 2x, 3x, 4x). With a single reading tesseract's
page layout step now and then drops a whole line or page, which says nothing about the letters.

    .venv/bin/python tests/line_legibility.py [FONT.ttf ...] [--sizes 16,24,32,48]
"""
import argparse
import pathlib
import subprocess
import tempfile

import legibility as lg

ROOT = lg.HERE.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fonts", nargs="*")
    ap.add_argument("--sizes", default="16,24,32,48")
    a = ap.parse_args()
    sizes = [int(s) for s in a.sizes.split(",")]
    fonts = a.fonts or sorted(str(p) for p in (ROOT / "fonts-line").glob("*.ttf"))
    truth = lg.norm(" ".join(lg.TEXT))
    print("character error rate, median of 3 readings (lowest-highest); lower is better")
    print(f"{'font':28}" + "".join(f"{f'{s} px':>16}" for s in sizes))
    for fp in fonts:
        row = []
        for px in sizes:
            rates = []
            with tempfile.TemporaryDirectory() as td:
                svg, png, big = (pathlib.Path(td) / n for n in ("t.svg", "t.png", "big.png"))
                svg.write_text(lg.typeset_svg(fp, px))
                subprocess.run(["rsvg-convert", str(svg), "-o", str(png)], check=True)
                for zoom in (200, 300, 400):
                    subprocess.run(["magick", str(png), "-filter", "Triangle", "-resize", f"{zoom}%", str(big)], check=True)
                    got = subprocess.run(["tesseract", str(big), "-", "--psm", "6", "-l", "eng"], capture_output=True,
                                         text=True, check=True).stdout
                    rates.append(lg.levenshtein(truth, lg.norm(got)) / len(truth))
            lo, mid, hi = sorted(rates)
            row.append(f"{mid:.0%} ({lo:.0%}-{hi:.0%})")
        print(f"{pathlib.Path(fp).name:28}" + "".join(f"{c:>16}" for c in row), flush=True)


if __name__ == "__main__":
    main()
