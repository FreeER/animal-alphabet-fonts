#!/usr/bin/env python3
"""Checks for the built line fonts (fonts-line/*.ttf); exits 1 on any failure.

    .venv/bin/python tests/line_fonts.py [FONT.ttf ...]

Per font: OTS sanitizer; full coverage (A-Z, a-z on the capitals, digits, all punctuation, the
same aliases as the released fonts); no emoji mapped; every glyph's ink inside the line metrics;
hhea = OS/2 typo = win metrics; names, version 1.000, OFL text; opening and closing quotes and
every pair of characters drawn differently; HarfBuzz applies the kerning. Per family: Bold's
stems are really heavier. Across families: the same line metrics.
Pair collisions and OCR: tests/collisions.py and tests/legibility.py take these files directly.
"""
import contextlib
import io
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import pathops  # noqa: E402
import uharfbuzz as hb  # noqa: E402
from fontTools.pens.boundsPen import BoundsPen  # noqa: E402
from fontTools.pens.recordingPen import DecomposingRecordingPen  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402

import build_line as bl  # noqa: E402
import content  # noqa: E402
from collisions import N, SLICE, Y0, slices  # noqa: E402


def stem(gs):
    """Thickness of the slash's stroke across a slice at mid height (same drawing in both weights)."""
    lo, hi = slices(gs["slash"], gs)
    i = (350 - Y0) // SLICE
    assert 0 <= i < N
    return hi[i] - lo[i]


def lost_ink(path, f, gs):
    """Glyphs that miss part of their drawing: points along every pen line and the centre of
    every dot of the generator must lie on ink of the built glyph (path operations can silently
    drop a stroke)."""
    mn = bl.mn
    mn.set_creature(next(c for c, n in bl.CREATURES.items() if path.name.startswith(n)), "Bold" in path.name)
    out, cmap = [], f.getBestCmap()
    for ch in bl.CHARS:
        with contextlib.redirect_stderr(io.StringIO()):
            strokes, dots = mn.build(ch)
        ink = pathops.Path()
        gs[cmap[ord(ch)]].draw(ink.getPen(glyphSet=gs))
        pts = [bl.pt(p) for s in strokes for p in s] + [bl.pt(d[:2]) for d in dots if len(d) == 4]
        pts += [bl.pt(p) for d in dots if d[0] == "line" for p in d[1]]
        if not pts:
            continue
        # the builder shifts each glyph to its side bearing: undo that by the pen lines' left edge
        w = bl.STYLES["bold" if "Bold" in path.name else "regular"]
        with contextlib.redirect_stderr(io.StringIO()):
            dx = bl.outline(ch, w, shift=False).bounds[0] - w["side"]
        miss = sum(not ink.contains((x - dx, y)) for x, y in pts)
        if miss > 0.01 * len(pts):
            out.append(f"{ch} {miss}/{len(pts)}")
    return out


def check(path):
    bad = []
    r = subprocess.run([sys.executable, "-m", "ots", str(path), "/dev/null"], capture_output=True, text=True)
    if r.returncode:
        bad.append(f"OTS: {r.stdout}{r.stderr}")
    f = TTFont(path)
    cmap, gs = f.getBestCmap(), f.getGlyphSet()
    want = set(bl.CHARS) | set(bl.CAPS.lower()) | {" "} | {chr(c) for c in bl.bf.ALIASES}
    for name, text in content.CASES.items():        # the released fonts' real-world strings
        want |= {c for c in text if ord(c) < 0x2600 and ord(c) not in bl.bf.ZERO_WIDTH}   # all but the emoji
    missing = sorted(c for c in want if ord(c) not in cmap)
    if missing:
        bad.append(f"missing {missing}")
    if any(cmap[ord(c)] != cmap[ord(c.lower())] for c in bl.CAPS):
        bad.append("lowercase does not map to the capitals")
    emoji = [chr(c) for c in cmap if c >= 0x2600]
    if emoji:
        bad.append(f"maps emoji {emoji}")
    hhea, os2 = f["hhea"], f["OS/2"]
    asc, desc = hhea.ascent, hhea.descent
    if (asc, desc) != (os2.sTypoAscender, os2.sTypoDescender) or (asc, -desc) != (os2.usWinAscent, os2.usWinDescent):
        bad.append("line metrics disagree")
    shapes, lo, hi = {}, 0, 0
    for g in sorted(set(cmap.values()) - {"space"}):
        pen = BoundsPen(gs)
        gs[g].draw(pen)
        if pen.bounds is None:
            bad.append(f"{g} is empty")
            continue
        lo, hi = min(lo, pen.bounds[1]), max(hi, pen.bounds[3])
        rec = DecomposingRecordingPen(gs)
        gs[g].draw(rec)
        shapes.setdefault(str(rec.value), []).append(g)
    if hi > asc or lo < desc:
        bad.append(f"ink {lo:.0f}..{hi:.0f} outside {desc}..{asc}")
    same = [v for v in shapes.values() if len(v) > 1]
    if same:
        bad.append(f"identical drawings: {same}")
    name = f["name"]
    if name.getDebugName(5) != "Version 1.000" or abs(f["head"].fontRevision - 1) > 1e-6:
        bad.append("version is not 1.000")
    if "Open Font License" not in (name.getDebugName(13) or "") or name.getDebugName(14) != "https://openfontlicense.org":
        bad.append("no OFL text")
    lost = lost_ink(path, f, gs)
    if lost:
        bad.append(f"drawing not fully in the glyph: {lost}")
    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
    adv = {}
    for kern in (True, False):
        buf = hb.Buffer()
        buf.add_str("AVATAR LT.")
        buf.guess_segment_properties()
        hb.shape(font, buf, {"kern": kern})
        adv[kern] = sum(p.x_advance for p in buf.glyph_positions)
    if adv[True] == adv[False]:
        bad.append("kerning has no effect")
    gap = (asc - desc) - (hi - lo)
    print(f"{path.name:26} {'FAIL' if bad else 'ok':4} {len(cmap)} chars, ink {lo:.0f}..{hi:.0f} in {desc}..{asc} "
          f"(worst-case gap between set lines {gap:.0f}), stem {stem(gs):.0f}")
    for b in bad:
        print("   ", b)
    return not bad, stem(gs), (asc, desc)


def main():
    paths = [pathlib.Path(p) for p in sys.argv[1:]] or sorted((ROOT / "fonts-line").glob("*.ttf"))
    res = {p.stem: check(p) for p in paths}
    ok = all(r[0] for r in res.values())
    for k, r in res.items():
        b = res.get(k.replace("-Regular", "-Bold"))
        if k.endswith("-Regular") and b and b[1] < 1.35 * r[1]:
            print(f"{k}: Bold stem {b[1]:.0f} is not clearly heavier than {r[1]:.0f}")
            ok = False
    if len({r[2] for r in res.values()}) > 1:
        print("line metrics differ between the fonts")
        ok = False
    if len(paths) != len(bl.CREATURES) * len(bl.STYLES) and not sys.argv[1:]:
        print(f"expected {len(bl.CREATURES) * len(bl.STYLES)} fonts, found {len(paths)}")
        ok = False
    print("all checks passed" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
