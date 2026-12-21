#!/usr/bin/env python3
"""How easy are the emoji faces to tell apart at real emoji size?

    python3 tests/emoji_distinct.py [--px 28] [--show 6]      (system python: needs numpy)

Renders every face emoji (fa.FACES) alone, from the same drawings the fonts are
built from (no paper, no wobble), at --px pixels per em-ish cell, in colour and
in ink, for both animals. For each face it finds the most similar other face
(RMS pixel difference, 0 = identical, 1 = opposite). Reports the mean and the
worst nearest-neighbour distance plus the most confusable pairs. Higher = more
distinct. Compare runs against each other; the absolute numbers mean little.
"""
import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import fox_alphabet as fa  # noqa: E402


def glyph_svg(ch, mono, cell=110):
    els = fa.elements(ch)
    pal = fa.coat_for(ch)
    if fa.PAINTER[0]:   # painter-mode drawings render in drawing order
        body = "".join(fa._svg_elem(l, d, tf, mono, pal) for (l, d, tf) in els)
    else:
        body = "".join(fa._svg_elem(l, d, tf, mono, pal) for layer in fa.LAYER_ORDER for (l, d, tf) in els if l == layer)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-5 -5 {cell} {cell}" width="{cell}" height="{cell}">'
            f'<style>.ink{{fill:none;stroke:{fa.INK};stroke-width:{fa.INK_WIDTH};stroke-linecap:round;stroke-linejoin:round}}'
            f'.thin{{fill:none;stroke:{fa.INK};stroke-width:{fa.THIN_WIDTH};stroke-linecap:round}}'
            f'.dot{{fill:none;stroke:{fa.INK};stroke-width:{fa.DOT_WIDTH};stroke-linecap:round}}'
            f'.dstroke{{fill:none;stroke:{fa.INK};stroke-width:{fa.DSTROKE_WIDTH};stroke-linecap:round;stroke-linejoin:round}}</style>'
            f'<rect x="-5" y="-5" width="{cell}" height="{cell}" fill="#ffffff"/>{body}</svg>')


def raster(svg, px, td):
    src, png = os.path.join(td, "g.svg"), os.path.join(td, "g.png")
    with open(src, "w") as fh:
        fh.write(svg)
    subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px), src, "-o", png], check=True)
    raw = subprocess.run(["magick", png, "-background", "white", "-flatten", "-depth", "8", "rgb:-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(px, px, 3).astype(np.float32) / 255


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--px", type=int, default=28)
    ap.add_argument("--show", type=int, default=6)
    a = ap.parse_args()
    all_faces = list(fa.FACES)
    with tempfile.TemporaryDirectory() as td:
        for animal in ("fox", "cat", "dog", "devil", "skel"):
            fa.OPTS["animal"] = animal
            faces = [c for c in all_faces if fa.has(c, animal)]
            for mono in (False, True):
                imgs = [raster(glyph_svg(ch, mono), a.px, td) for ch in faces]
                n = len(imgs)
                dist = np.full((n, n), np.inf)
                for i in range(n):
                    for j in range(i + 1, n):
                        dist[i, j] = dist[j, i] = float(np.sqrt(np.mean((imgs[i] - imgs[j]) ** 2)))
                nearest = dist.min(axis=1)
                pairs = sorted({(dist[i, j], min(i, j), max(i, j)) for i in range(n) for j in range(n) if i != j})
                kind = "ink" if mono else "colour"
                print(f"{animal:3} {kind:6}  mean nearest {nearest.mean():.4f}  worst {nearest.min():.4f}  "
                      f"closest: " + ", ".join(f"{faces[i]}{faces[j]} {d:.3f}" for d, i, j in pairs[:a.show]))


if __name__ == "__main__":
    main()
