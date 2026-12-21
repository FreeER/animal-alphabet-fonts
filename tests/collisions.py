#!/usr/bin/env python3
"""Check every glyph pair of a built font for ink collisions after kerning.

Reads the finished TTF (outlines + hmtx + GPOS kern), places glyph B at
A's advance + kern, and measures the smallest horizontal gap between their ink
in 10-unit horizontal slices. Gap <= 0 means the glyphs touch or overlap.
Exits 1 if any pair is under --min-gap.
"""
import argparse
import math
import sys

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

SLICE = 10
Y0, Y1 = -400, 1200
N = (Y1 - Y0) // SLICE


class Edges(BasePen):
    def __init__(self, gs):
        super().__init__(gs)
        self.e = []

    def _moveTo(self, p):
        self.start = self.cur = p

    def _lineTo(self, p):
        self.e.append((self.cur, p)); self.cur = p

    def _curveToOne(self, p1, p2, p3):
        p0, prev = self.cur, self.cur
        for i in range(1, 17):
            t = i / 16; m = 1 - t
            q = (m**3*p0[0]+3*m*m*t*p1[0]+3*m*t*t*p2[0]+t**3*p3[0], m**3*p0[1]+3*m*m*t*p1[1]+3*m*t*t*p2[1]+t**3*p3[1])
            self.e.append((prev, q)); prev = q
        self.cur = p3

    def _closePath(self):
        if self.cur != self.start:
            self.e.append((self.cur, self.start))


def slices(glyph, gs):
    pen = Edges(gs)
    glyph.draw(pen)
    lo, hi = [math.inf] * N, [-math.inf] * N
    for (x0, y0), (x1, y1) in pen.e:
        for s in range(max(0, int((min(y0, y1) - Y0) // SLICE)), min(N - 1, int((max(y0, y1) - Y0) // SLICE)) + 1):
            a, b = Y0 + s * SLICE, Y0 + (s + 1) * SLICE
            if y0 == y1:
                xs = (x0, x1)
            else:
                ta = max(0.0, min(1.0, (a - y0) / (y1 - y0))); tb = max(0.0, min(1.0, (b - y0) / (y1 - y0)))
                xs = (x0 + (x1 - x0) * ta, x0 + (x1 - x0) * tb)
            lo[s] = min(lo[s], *xs); hi[s] = max(hi[s], *xs)
    return lo, hi


def kerning(font):
    vals = {}
    if "GPOS" in font:
        for lk in font["GPOS"].table.LookupList.Lookup:
            for st in lk.SubTable:
                cov = st.Coverage.glyphs
                for i, ps in enumerate(st.PairSet):
                    for r in ps.PairValueRecord:
                        vals[(cov[i], r.SecondGlyph)] = r.Value1.XAdvance
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fonts", nargs="+")
    ap.add_argument("--min-gap", type=float, default=30)
    a = ap.parse_args()
    failed = False
    for path in a.fonts:
        f = TTFont(path)
        gs, hmtx, kern = f.getGlyphSet(), f["hmtx"], kerning(f)
        # Only glyphs you can type (colour fonts also hold COLR layer glyphs, which are
        # drawn stacked on their base glyph, never next to other glyphs).
        typed = set(f.getBestCmap().values())
        names = [g for g in f.getGlyphOrder() if g in typed and g != "space"]
        prof = {g: slices(gs[g], gs) for g in names}
        bad = []
        for x in names:
            hx = prof[x][1]
            for y in names:
                dx = hmtx[x][0] + kern.get((x, y), 0)
                ly = prof[y][0]
                gap = min((ly[s] + dx - hx[s] for s in range(N) if hx[s] > -math.inf and ly[s] < math.inf), default=math.inf)
                if gap < a.min_gap:
                    bad.append((gap, x, y))
        bad.sort()
        print(f"{path}: {len(names)**2} pairs, {len(bad)} closer than {a.min_gap:g} units")
        for gap, x, y in bad[:20]:
            print(f"  {x:>14} {y:<14} closest horizontal gap {gap:6.0f}")
        failed |= bool(bad)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
