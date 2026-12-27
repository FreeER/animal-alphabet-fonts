#!/usr/bin/env python3
"""Spacing of the Poses fonts as text engines set it (HarfBuzz: pair kerning plus the contextual rules).
Every pair of characters, and every letter/digit + small mark + character (L’S, F.T, L".), must keep its ink at
least --min-gap units apart. .venv/bin/python tests/poses_spacing.py fonts-poses/*.ttf   (exit 1 on a miss)"""
import argparse
import math
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont

import collisions as co

MARKS = ".,:;·…'\"‘’“”-–"
ap = argparse.ArgumentParser()
ap.add_argument("fonts", nargs="+")
ap.add_argument("--min-gap", type=float, default=30)
a_ = ap.parse_args()
bad = 0
for path in a_.fonts:
    f = TTFont(path)
    gs, cm = f.getGlyphSet(), f.getBestCmap()
    chars = [chr(c) for c in cm if c > 0x20 and not chr(c).islower() and c not in (0xA0, 0x2010, 0x2011, 0x2212, 0x2BC)]
    prof = {c: co.slices(gs[cm[ord(c)]], gs) for c in chars}
    near = {(a, b): min((l - r for r, l in zip(prof[a][1], prof[b][0]) if r > -math.inf and l < math.inf), default=math.inf)
            for a in chars for b in chars}
    font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def advances(text):
        buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(font, buf)
        return [p.x_advance for p in buf.glyph_positions]
    res = [(near[a, b] + advances(a + b)[0], a + b) for a in chars for b in chars]
    alnum, marks = [c for c in chars if c.isalnum()], [c for c in MARKS if c in chars]
    res += [(near[a, b] + sum(advances(a + m + b)[:2]), a + m + b) for a in alnum for m in marks for b in chars if near[a, b] < math.inf]
    low = [r for r in res if r[0] < a_.min_gap]
    bad += len(low)
    print(f"{path}: {len(res)} combinations, {len(low)} closer than {a_.min_gap:g}; closest " + ", ".join(f"{t} {g:.0f}" for g, t in sorted(res)[:5]))
sys.exit(bool(bad))
