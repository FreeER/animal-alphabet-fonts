#!/usr/bin/env python3
"""Build the "<Creature> Alphabet Line" fonts from studies/minimal.py into fonts-line/.

Simple monoline capitals, digits and punctuation in which part of the pen stroke is the top of
a creature's head. Five families (Cat, Fox, Puppy, Devil, Skeleton), each Regular + Bold (a
heavier pen on the same drawing). No emoji: those fall back to the system font.

    .venv/bin/python build_line.py [--creatures cat,fox] [--styles regular,bold] [--no-kern]

Per glyph: minimal.build() gives hand-wavered pen strokes, dots and solid marks in the
100-unit cell (cap height y=38, baseline y=104). Strokes become smooth curves between their
corners, get stroked at the weight's pen width (skia), everything is united, `hole` marks are
cut out, and the result is converted to TrueType quadratics. Kerning is build_font.auto_kern.
"""
import argparse
import math
import os
import sys

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable

import build_font as bf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "studies"))
import minimal as mn  # noqa: E402

OUT = os.path.join(HERE, "fonts-line")
VERSION = "1.000"
SCALE = 700 / (mn.BASE - mn.TOP)        # cell units -> font units; the capitals are 700 tall
CREATURES = {"cat": "Cat", "fox": "Fox", "dog": "Puppy", "devil": "Devil", "skel": "Skeleton"}
CAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CHARS = CAPS + "0123456789" + ".,!?'\"‘’“”-–—:;…·•()/+=*#%&@$£€"
SPACE = 330

# pen = stroke width; line = teeth, brows, jaw; grow = added around small solids (paws), mark =
# around solids that stand for a line (commas, quotes, !); eye = added to
# the face dots (cell units; per creature where the face is crowded). side / min_gap (font units) are what build_font.auto_kern reads.
STYLES = {
    "regular": dict(pen=mn.PEN, line=2.2, poly=1.2, grow=0.0, mark=0.0, speck=90, eye={}, side=62, min_gap=78, cls=400, bold=False, style="Regular"),
    "bold": dict(pen=7.2, line=2.9, poly=1.6, grow=0.5, mark=1.1, speck=2000, eye={"cat": 0.6, "fox": -0.3, "dog": -0.3, "devil": -0.4, "skel": -0.6}, side=54, min_gap=66, cls=700, bold=True, style="Bold"),
}
# One set of line metrics for all ten fonts, so switching creature or weight never moves a
# line. Measured extremes over all glyphs are checked against it in build().
ASCENT, DESCENT = 920, 320
ROUND = (pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)


def pt(p):
    return (p[0] * SCALE, (mn.BASE - p[1]) * SCALE)


def corners(pts, limit=20.0):
    """Indexes where the pen turns sharply (kept sharp), plus both ends."""
    out = [0]
    for i in range(1, len(pts) - 1):
        a = math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
        b = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
        if abs(math.degrees((b - a + math.pi) % math.tau - math.pi)) > limit:
            out.append(i)
    return out + [len(pts) - 1]


FINE = {"skel": 2.2, "devil": 2.4, "fox": 2.5}      # widest face lines (teeth, brows) that stay apart in Bold
CORNER = {"dog": 52.0}      # the puppy's ears are sampled coarsely: these bends are curves


def even(run, every):
    """The run at equal steps of about `every` along its length, ends kept, small facets of the
    sampled arcs averaged out (equal steps, or the cubics through the nodes get bumpy)."""
    at = [0.0]
    for p, q in zip(run, run[1:]):
        at.append(at[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    n = max(1, round(at[-1] / every))
    out, j = [run[0]], 0
    for k in range(1, n):
        d = at[-1] * k / n
        while at[j + 1] < d:
            j += 1
        t = (d - at[j]) / (at[j + 1] - at[j])
        out.append((run[j][0] + (run[j + 1][0] - run[j][0]) * t, run[j][1] + (run[j + 1][1] - run[j][1]) * t))
    out.append(run[-1])
    return [out[0]] + [((a[0] + 6 * b[0] + c[0]) / 8, (a[1] + 6 * b[1] + c[1]) / 8)
                       for a, b, c in zip(out, out[1:], out[2:])] + [out[-1]] if n > 1 else out


def smooth(pen, pts, every=4.0, limit=None, closed=False):
    """A dense polyline as Catmull-Rom cubics: one node per `every` cell units,
    corners kept."""
    pts = [p for i, p in enumerate(pts) if i == 0 or math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1e-6]
    pen.moveTo(pt(pts[0]))
    cs = corners(pts, limit or CORNER.get(mn.CREATURE, 20.0))
    for c0, c1 in zip(cs, cs[1:]):
        run = pts[c0:c1 + 1]
        nodes = even(run, every)
        q = [pt(p) for p in (nodes[0], *nodes, nodes[-1])]
        for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
            pen.curveTo((b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6),
                        (c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6), c)
    pen.closePath() if closed else pen.endPath()


def covers(path, pts):
    """True if the pen's centre line lies inside the outline."""
    return all(path.contains(pt(p)) for p in pts[1:-1:3])


def stroked(pts, width):
    """A pen line as a filled outline. Skia's simplify sometimes drops a whole stroke (the
    skeleton L vanished), so check the result and retry at a hair's different width."""
    for k in range(12):
        p = pathops.Path()
        smooth(p.getPen(), pts)
        p.stroke(width * SCALE + 0.13 * k, *ROUND)
        p.convertConicsToQuads()
        p.simplify(fix_winding=True)
        if covers(p, pts):
            return p
    raise SystemExit("a stroke could not be outlined")


def disc(x, y, r):
    p, k = pathops.Path(), 0.5522847498
    pen = p.getPen()
    q = lambda a, b: pt((x + a * r, y + b * r))
    pen.moveTo(q(1, 0))
    pen.curveTo(q(1, k), q(k, 1), q(0, 1))
    pen.curveTo(q(-k, 1), q(-1, k), q(-1, 0))
    pen.curveTo(q(-1, -k), q(-k, -1), q(0, -1))
    pen.curveTo(q(k, -1), q(1, -k), q(1, 0))
    pen.closePath()
    return p


def solid(pts, grow=0.0):
    p = pathops.Path()
    smooth(p.getPen(), [*pts, pts[0]], every=2.6, limit=35.0, closed=True)
    if grow > 0:
        rim = pathops.Path(p)
        rim.stroke(2 * grow * SCALE, *ROUND)
        rim.convertConicsToQuads()
        p = pathops.op(p, rim, pathops.PathOp.UNION, fix_winding=True)
    p.simplify(fix_winding=True)
    return p


def without_slivers(path, least):
    """Fill enclosed white specks (a pinhole where strokes meet, the inside of a Bold flap):
    counters under `least` square font units."""
    parts = list(path.contours)
    if len(parts) < 2:
        return path
    outer = max(parts, key=lambda c: c.area).clockwise
    if all(c.clockwise == outer or c.area >= least for c in parts):
        return path
    out = pathops.Path()
    for c in parts:
        if c.clockwise == outer or c.area >= least:
            c.draw(out.getPen())
        elif "-v" in sys.argv:
            print(f"    filled a {c.area:.0f} unit speck", file=sys.stderr)
    return out


def outline(ch, w, shift=True):
    """One character as a filled path in font units, left edge on the side bearing."""
    strokes, dots = mn.build(ch)
    dabs = [d for d in dots if len(d) == 4]
    marks = [d for d in dots if len(d) == 2]
    # Skia's path operations sometimes drop a whole contour (the skeleton L lost its stroke), so
    # check that every line and dot is still there; if not, unite the parts in another order.
    for attempt in range(8):
        parts = [stroked(s, w["pen"] + 0.004 * attempt) for s in strokes]
        for x, y, r, kind in dabs:
            parts.append(disc(x, y, r + (w["eye"].get(mn.CREATURE, 0.0) if kind == "dot" else w["mark" if kind == "knob" else "grow"])))
        for kind, pts in marks:
            if kind == "line":
                parts.append(stroked(pts, min(w["line"], FINE.get(mn.CREATURE, 9))))
            elif kind == "poly":
                parts.append(solid(pts, w["poly"] / 2))
            elif kind == "flap":
                parts.append(solid(pts))
            elif kind in ("fill", "mark"):
                parts.append(solid(pts, w["grow" if kind == "fill" else "mark"]))
        p = bf.union(parts[attempt % len(parts):] + parts[:attempt % len(parts)])
        # the puppy's ears on a ring lie against it: solid in both weights, not a chance slit
        p = without_slivers(p, max(w["speck"], 1300 if mn.CREATURE == "dog" and ch in "OQ089&%@" else 0))
        cut = [solid(pts) for kind, pts in marks if kind == "hole"]
        if cut:
            p = pathops.op(p, bf.union(cut), pathops.PathOp.DIFFERENCE, fix_winding=True)
        p.convertConicsToQuads()
        p.simplify(fix_winding=True)
        lines = strokes + [pts for kind, pts in marks if kind == "line"]
        if all(covers(p, s) for s in lines) and all(p.contains(pt(d[:2])) for d in dabs):
            return p.transform(1, 0, 0, 1, w["side"] - p.bounds[0], 0) if shift else p
    raise SystemExit(f"{mn.CREATURE} {ch}: part of the drawing is lost in the union")


def clear_gap(left, right, advance):
    """Smallest horizontal gap between two unkerned neighbours (two bands of vertical slack)."""
    n = len(left)
    return min(advance - max(left[j][1] for j in range(max(0, i - 2), min(n, i + 3)) if left[j]) + right[i][0]
               for i in range(n) if right[i] and any(left[j] for j in range(max(0, i - 2), min(n, i + 3))))


def build(creature, style, kern=True):
    mn.set_creature(creature, STYLES[style]["bold"])
    w, name = STYLES[style], CREATURES[creature]
    glyph_name = {c: c if c in CAPS else bf.GLYPH_NAMES[c] for c in CHARS}
    names = list(glyph_name.values())
    glyphs = {".notdef": bf.notdef_glyph(), "space": TTGlyphPen(None).glyph()}
    widths, profiles, ymin, ymax = {".notdef": 600, "space": SPACE}, {}, (0, ""), (0, "")
    for ch, g in glyph_name.items():
        p = outline(ch, w)
        _, y0, x1, y1 = p.bounds
        ymin, ymax = min(ymin, (y0, g)), max(ymax, (y1, g))
        widths[g] = round(x1 + w["side"])
        profiles[g] = bf.profile(p)
        glyphs[g] = bf.to_ttglyph(p)
    if ymax[0] > ASCENT or -ymin[0] > DESCENT:
        raise SystemExit(f"{name} {style}: ink {ymin} .. {ymax} is outside the line metrics")

    cmap = {0x20: "space"}
    for ch, g in glyph_name.items():
        cmap[ord(ch)] = cmap[ord(ch.lower())] = g
    cmap.update(bf.ALIASES)

    family = f"{name} Alphabet Line"
    fb = FontBuilder(bf.UPM, isTTF=True)
    order = [".notdef", "space"] + names
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    glyf = fb.font["glyf"]
    fb.setupHorizontalMetrics({g: (widths[g], getattr(glyf[g], "xMin", 0)) for g in order})
    fb.setupHorizontalHeader(ascent=ASCENT, descent=-DESCENT, lineGap=0)
    ps = f"{name}AlphabetLine-{w['style']}"
    fb.setupNameTable({
        "familyName": family,
        "styleName": w["style"],
        "uniqueFontIdentifier": f"{VERSION};{ps}",
        "fullName": family if style == "regular" else f"{family} {w['style']}",
        "psName": ps,
        "version": f"Version {VERSION}",
        "copyright": f"Copyright {bf.COPYRIGHT_YEAR} {bf.COPYRIGHT_HOLDER} (https://github.com/FreeER/animal-alphabet-fonts)",
        "licenseDescription": ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
                               "This license is available with a FAQ at: https://openfontlicense.org"),
        "licenseInfoURL": "https://openfontlicense.org",
        "vendorURL": "https://github.com/FreeER/animal-alphabet-fonts",
        "description": f"Simple hand-drawn line capitals; part of every letter's stroke is the top of a {name.lower()}'s head.",
    })
    fb.setupOS2(version=4, sTypoAscender=ASCENT, sTypoDescender=-DESCENT, sTypoLineGap=0,
                usWinAscent=ASCENT, usWinDescent=DESCENT, sxHeight=700, sCapHeight=700, achVendID="NONE", fsType=0,
                fsSelection=(0x20 if w["bold"] else 0x40) | 0x80, usWeightClass=w["cls"],
                yStrikeoutPosition=320, yStrikeoutSize=round(w["pen"] * SCALE))
    os2 = fb.font["OS/2"]
    os2.recalcUnicodeRanges(fb.font)
    os2.recalcCodePageRanges(fb.font)
    os2.recalcAvgCharWidth(fb.font)
    fb.setupPost(underlinePosition=-130, underlineThickness=round(w["pen"] * SCALE))
    fb.font["head"].fontRevision = float(VERSION)
    fb.font["head"].macStyle = 1 if w["bold"] else 0
    gasp = fb.font["gasp"] = newTable("gasp")     # unhinted: smooth at every size
    gasp.version, gasp.gaspRange = 1, {0xFFFF: 0x000A}

    pairs = {}
    if kern:
        # Closer than the released fonts: a head beside or below a stem leaves a large hole.
        bf.STRENGTH, bf.MAX_TIGHTEN = 0.62, 260
        # a wider floor around marks, which else get squeezed (4.50, %!)
        marks = {glyph_name[c] for c in ".,:;…·!?%"}
        pairs = {k: v for k, v in bf.auto_kern(profiles, widths, names, w).items() if not marks & set(k)}
        loose = bf.auto_kern(profiles, widths, names, {**w, "min_gap": w["min_gap"] + 32})
        pairs.update({k: v for k, v in loose.items() if marks & set(k)})
        # A full stop or comma may stand close to an overhanging head (IN. DUSK.) but not under
        # it: there the eyes and the stop read as a colon.
        low, letters = {glyph_name[c] for c in ".,…"}, set(CAPS)
        for k in [k for k in pairs if k[0] in letters and k[1] in low]:
            del pairs[k]
        for a in letters:
            for b in low:
                room = clear_gap(profiles[a], profiles[b], widths[a]) - w["min_gap"] - 32
                k = -min(room, 2 * w["side"] - 20) if room > 0 else -room
                if abs(k) >= bf.MIN_KERN:
                    pairs[a, b] = round(k / 5) * 5
        roomy = bf.auto_kern(profiles, widths, names, {**w, "min_gap": w["min_gap"] + 62})
        figures = {glyph_name[c] for c in "0123456789"}
        pairs = {k: v for k, v in pairs.items() if not (figures & set(k) and low & set(k))}
        pairs.update({k: v for k, v in roomy.items() if figures & set(k) and low & set(k)})
    if pairs:
        addOpenTypeFeaturesFromString(fb.font, (
            "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nfeature kern {\n"
            + "".join(f"  pos {a} {b} {v};\n" for (a, b), v in sorted(pairs.items())) + "} kern;\n"))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{name}Line-{w['style']}.ttf")
    fb.save(path)
    points = max((len(glyf[g].coordinates), g) for g in names)
    print(f"{os.path.relpath(path, HERE)}: {len(cmap)} characters, {len(pairs)} kerning pairs, ink "
          f"{ymin[0]:.0f} ({ymin[1]}) .. {ymax[0]:.0f} ({ymax[1]}), most points {points[0]} ({points[1]}), "
          f"{os.path.getsize(path) // 1024} KB")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--creatures", default=",".join(CREATURES))
    ap.add_argument("--styles", default=",".join(STYLES))
    ap.add_argument("--no-kern", action="store_true")
    a = ap.parse_args()
    for c in a.creatures.split(","):
        for st in a.styles.split(","):
            build(c, st, kern=not a.no_kern)
