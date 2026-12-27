#!/usr/bin/env python3
"""Build the Poses fonts (posed animals, full colour) from studies/rig.py.

    .venv/bin/python build_poses.py [--rig studies/rig.py] [--creatures fox,cat,dog,devil,skel]
                                    [--chars ABC] [--out fonts-poses] [--jobs 4]

Per creature two files in fonts-poses/:
  <Name>Poses-Color.ttf  "<Name> Alphabet Poses": COLR with version 1 paints (linear gradients) and version 0
                         records (flat colours, for renderers without version 1), CPAL palettes 0 = light pages,
                         1 = dark pages (light outer outlines); the glyph under the colours is the line drawing.
  <Name>Poses-Ink.ttf    "<Name> Alphabet Poses Ink": the line drawing alone, one colour.

Every character the rig can draw is built (`letter_table()`), so new digits or punctuation need no change here.
Pipeline (geometry in studies/pose_font.py): rig SVG -> paint operations (clips applied, strokes expanded) ->
halo cut out as a real gap, outlines split into page part ("rim") and part on a fill -> same-paint operations
joined -> each letter nudged to the creature's common cap line and baseline -> curves fitted -> shapes that
recur (a second identical animal, an eye) stored once -> side bearings and optical kerning from the silhouette.
"""
import argparse
import hashlib
import json
import math
import os
import pathlib
import pickle
import statistics
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool

from fontTools.colorLib.builder import buildCOLR, buildCPAL, populateCOLRv0
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "studies"))
import build_font as bf          # released builder: glyph names, aliases, kerning, licence texts
import pose_font as pf

VERSION = "1.000"
NAMES = bf.ANIMALS               # fox -> Fox, dog -> Puppy, ...
UPM = 1000
SCALE = 10                       # font units per cell unit
BASE_Y = 105                     # cell y of the baseline
SIDE = 55                        # side bearing (font units)
SIDES = {"skel": 65}              # thin posts and bones need a little more air
MIN_GAP = 72                     # kerning floor: nothing comes closer than this
SPACE = 360
TOL, QUAD = 0.55, 0.3            # curve fit errors in font units (1 unit = 0.43 px at a 300 px letter height)
DARK_RIM = "#f3ede4"             # outer outlines on dark pages, as in the released fonts
CACHE = HERE / "studies/renders/font/cache"

# Line drawing: colours darker than this are ink. Cat stripes are drawn as solid marks too.
INK_LUM = 0.215
INK_LOOK = {"fox": dict(edged={"#fff7ec": 45}),
            "cat": dict(marks=("#6b6976",), edged={"#f2a3b5": 1, "#ffffff": 45}, glint=2.5),
            "dog": dict(marks=("#4a3428", "#4a3826"), edged={"#fff4e2": 12}, light=("#ffffff",))}   # paw pads, rope outline
DARK_FILL = {"devil": {"#6d6e7a": "#a9abba", "#494a55": "#7f818f"}}   # iron that would vanish on a dark page
OPEN_GAP = 500                   # kerning: how much of an open space counts (the released fonts use 260, which left LT, AV loose)
CAP = 80.0                       # cells from baseline to the median letter top, the same in all five families
TALL, MARK_TOP = "$£€&@#()/?!", 78.0
QUOTES, DASH_MID = "'\"‘’“”", 38.0
FOOT = 1.2                       # cells the letters' median foot line hangs below the baseline


# ---------------------------------------------------------------- stages --

_RIG = {}
FAILED = []          # (creature, character, error) the rig could not draw


def _svg(job):
    rig, creature, ch = job
    if (rig, creature) not in _RIG:
        _RIG[rig, creature] = pf.load_rig(rig, creature)
    try:
        return pf.glyph_svg(_RIG[rig, creature], ch)
    except Exception as e:          # a drawing the rig itself cannot finish: that character is left out, loudly
        return e


def drawings(rig, creature, chars, pool):
    """{char: SVG}, cached per rig file content (the rig takes about a minute per creature)."""
    tag = hashlib.sha256(pathlib.Path(rig).read_bytes()).hexdigest()[:12]
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{creature}-{tag}.pickle"
    have = pickle.loads(f.read_bytes()) if f.exists() else {}
    todo = [c for c in chars if c not in have]
    if todo:
        for ch, s in zip(todo, pool.imap(_svg, [(rig, creature, c) for c in todo])):
            if isinstance(s, Exception):
                FAILED.append((creature, ch, f"{type(s).__name__}: {s}"))
            else:
                have[ch] = s
        for old in CACHE.glob(f"{creature}-*.pickle"):
            old.unlink()
        f.write_bytes(pickle.dumps(have))
    return {c: have[c] for c in chars if c in have}


def _shapes(job):
    """SVG -> (operations as plain tuples, line drawing, silhouette, dropped crumbs), all in cell units."""
    creature, ch, svg = job
    ops = pf.read_svg(svg)
    flat, crumbs = pf.flatten(ops)
    look = dict(INK_LOOK.get(creature, {}))
    if creature == "fox" and ch in ",;?‘’“”":
        look.pop("edged")          # on a small tail the white tip's edge falls apart into flecks
    ink = pf.line_art(ops, INK_LUM, **look)
    for c in crumbs:
        ink = pf.minus(ink, c)
    flat = pf.merge(flat)
    sil = pf.union(*[o.path for o in flat])
    if ch.isalnum():       # loose blades of grass don't count for spacing
        sil = pf.minus(sil, pf.grow(pf.pieces(sil, 4), 0.02)) or sil
    return [(o.path, o.paint, o.role) for o in flat], ink, sil, [[v / pf.K for v in pf.bounds(c)] for c in crumbs]


def _outline(job):
    """Shape + placement -> (fitted contours relative to its own corner, dx, dy) in font units."""
    shape, s, tx, ty = job           # cell -> cell: x' = s x + tx, y' = s y + ty
    if not shape:
        return None
    x0, _, _, y1 = pf.bounds(shape)
    f = s * SCALE / pf.K
    local = [[((x - x0) * f, (y1 - y) * f) for x, y in c] for c in shape]
    return pf.fit(local, TOL, QUAD), round(x0 * f + tx * SCALE), round((BASE_Y - ty) * SCALE - y1 * f)


# ----------------------------------------------------------- normalising --

def placement(boxes, letters):
    """Small scale and shift per letter so tops and feet line up: {char: (s, ty)}. Feet go to within 2 cells of the
    creature's median foot line, tops to within 3 of its median top; the foot line itself goes just under the
    baseline (the rig lets paws and tails hang up to 9 cells below it). Punctuation stays where it is drawn. Then
    the whole family is scaled to the common cap height."""
    ref = [boxes[c] for c in letters]
    if not ref:
        return {c: (1.0, 0.0) for c in boxes}, CAP
    top, foot = statistics.median(b[1] for b in ref), statistics.median(b[3] for b in ref)
    up = BASE_Y + FOOT - foot
    out = {}
    for c, (_, t, _, b) in boxes.items():
        if not c.isalnum():
            out[c] = (1.0, 0.0)
            continue
        t2, b2 = min(max(t, top - 3), top + 3), min(max(b, foot - 2), foot + 2)
        s = min(1.15 if c.isdigit() else 1.08, max(0.92, (b2 - t2) / (b - t)))
        out[c] = (s, b2 - s * b + up)
    k = CAP / (BASE_Y - top - up)
    out = {c: (k * s, BASE_Y + k * (ty - BASE_Y)) for c, (s, ty) in out.items()}
    # Marks: one scale for all of them that brings the tall ones just under the capitals, dashes to the middle of
    # the capitals, opening and closing quotes to the same height.
    tall = [k * (BASE_Y - boxes[c][1]) for c in TALL if c in boxes]
    m = min(1.25, max(0.85, MARK_TOP / statistics.median(tall))) * k if tall else k
    up_ = lambda c: m * (BASE_Y - boxes[c][1])
    quotes = max((up_(c) for c in QUOTES if c in boxes), default=0)
    for c, (_, t, _, b) in boxes.items():
        if not c.isalnum():
            dy = -m * (BASE_Y - (t + b) / 2) + DASH_MID if c in "-–—" else quotes - up_(c) if c in QUOTES else 0
            out[c] = (m, BASE_Y - m * BASE_Y - dy)
    return out, CAP


# --------------------------------------------------------------- the font --

class _Lines:
    """Polylines with the `draw` method build_font.profile expects."""
    def __init__(self, polys):
        self.polys = polys

    def draw(self, pen):
        for c in self.polys:
            pen.moveTo(c[0])
            for p in c[1:]:
                pen.lineTo(p)
            pen.closePath()


def tuck(profiles, widths, kerns):
    """auto_kern closes half of a pair's average gap, at most 200 units; an L with its foot far out or a T before a
    dot still leaves a hole. Pairs whose nearest approach stays above 150 units close most of the rest."""
    n = len(next(iter(profiles.values())))
    right = {g: [max((p[j][1] for j in range(max(0, i - bf.REACH), min(n, i + bf.REACH + 1)) if p[j]), default=None)
                 for i in range(n)] for g, p in profiles.items()}
    for a in profiles:
        for b, pb in profiles.items():
            near = min((widths[a] - r + q[0] for r, q in zip(right[a], pb) if r is not None and q), default=None)
            if near is None:
                continue
            k = kerns.get((a, b), 0)
            if near + k > 150:
                kerns[a, b] = max(-400, round((k - 0.8 * (near + k - 120)) / 5) * 5)


def across(profiles, widths, kerns, marks):
    """Neighbours on both sides of a small mark (L’S, F.T, L".) must not meet under or over it. Pair kerns stay as
    tight as the pair allows (HELP.); where a third character needs room, a contextual rule widens the mark:
    {(before, mark): {extra: [after, ...]}}."""
    n = len(next(iter(profiles.values())))
    right = {g: [max((p[j][1] for j in range(max(0, i - bf.REACH), min(n, i + bf.REACH + 1)) if p[j]), default=None)
                 for i in range(n)] for g, p in profiles.items()}
    names = [g for g in profiles if g not in marks]
    near = {(a, b): min((widths[a] - r + q[0] for r, q in zip(right[a], profiles[b]) if r is not None and q), default=math.inf)
            for a in names for b in profiles}
    rules = defaultdict(lambda: defaultdict(list))
    for m in marks:
        for (a, b), gap in near.items():
            short = MIN_GAP - (gap + kerns.get((a, m), 0) + widths[m] + kerns.get((m, b), 0))
            if short > 0:
                rules[a, m][math.ceil(short / 10) * 10].append(b)
    return rules


def rgba(hexcolor, a=1.0):
    return tuple(int(hexcolor[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (a,)


def key_of(contours):
    r = lambda p: (round(p[0]), round(p[1]))
    return tuple((r(s), tuple((k, r(v) if k == "l" else tuple(map(r, v))) for k, v in segs)) for s, segs in contours)


def names_of(chars):
    return {c: (c if c.isascii() and c.isalpha() else bf.GLYPH_NAMES.get(c) or f"uni{ord(c):04X}") for c in chars}


def family_names(creature, color):
    n = NAMES[creature]
    return (f"{n} Alphabet Poses" + ("" if color else " Ink"), f"{n}AlphabetPoses" + ("" if color else "Ink"),
            f"{n}Poses-{'Color' if color else 'Ink'}.ttf")


def finish(creature, color, glyph_order, glyphs, widths, cmap, kerns, rules, cap, ymin, ymax, out_dir, extra=None):
    family, ps, fname = family_names(creature, color)
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    glyf = fb.font["glyf"]
    fb.setupHorizontalMetrics({g: (widths.get(g, 0), getattr(glyf[g], "xMin", 0)) for g in glyph_order})
    asc, desc = 1000, -250
    win_asc, win_desc = max(asc, math.ceil(ymax)), max(-desc, math.ceil(-ymin))
    fb.setupHorizontalHeader(ascent=win_asc, descent=-win_desc, lineGap=0)
    fb.setupNameTable({
        "familyName": family, "styleName": "Regular", "uniqueFontIdentifier": f"{family} Regular {VERSION}",
        "fullName": f"{family} Regular", "psName": f"{ps}-Regular", "version": f"Version {VERSION}",
        "copyright": f"Copyright {bf.COPYRIGHT_YEAR} {bf.COPYRIGHT_HOLDER}",
        "licenseDescription": ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
                               "This license is available with a FAQ at: https://openfontlicense.org"),
        "licenseInfoURL": "https://openfontlicense.org",
        "vendorURL": "https://github.com/FreeER/animal-alphabet-fonts",
        "description": f"Capitals made of posed {NAMES[creature].lower()} drawings."
                       + (" Colour font (COLR/CPAL) with the line drawing as fallback." if color else ""),
    })
    fb.setupOS2(version=4, sTypoAscender=asc, sTypoDescender=desc, sTypoLineGap=0, usWinAscent=win_asc,
                usWinDescent=win_desc, sxHeight=round(cap), sCapHeight=round(cap), achVendID="NONE", fsType=0,
                fsSelection=0x40 | 0x80, usWeightClass=400)
    fb.setupPost(keepGlyphNames=not color)     # thousands of layer glyphs: leave their names out
    fb.font["head"].fontRevision = float(VERSION)
    if color:
        colr, cpal_args = extra
        fb.font["COLR"] = colr
        fb.font["CPAL"] = buildCPAL(**cpal_args, nameTable=fb.font["name"])
    fea = "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nfeature kern {\n"
    fea += "".join(f"  pos {a} {b} {v};\n" for (a, b), v in sorted(kerns.items()))
    fea += "  lookup across {\n" + "".join(f"    pos {a} {m}' {v} [{' '.join(bs)}];\n" for (a, m), r in sorted(rules.items())
                                         for v, bs in sorted(r.items())) + "  } across;\n" if rules else ""
    fea += "} kern;\n"
    if kerns:
        addOpenTypeFeaturesFromString(fb.font, fea)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, fname)
    fb.save(path)
    return path


def build(creature, rig, out_dir, pool, only=None, log=print):
    t0 = time.time()
    chars = pf.rig_chars(pf.load_rig(rig, creature))
    if only:
        chars = [c for c in chars if c in only]
    chars.sort(key=lambda c: (not c.isalpha(), not c.isdigit(), c))
    svgs = drawings(rig, creature, chars, pool)
    chars = [c for c in chars if c in svgs]
    t1 = time.time()
    data = dict(zip(chars, pool.imap(_shapes, [(creature, c, svgs[c]) for c in chars])))
    boxes = {c: [v / pf.K for v in pf.bounds(d[2])] for c, d in data.items()}
    place, cap = placement(boxes, [c for c in chars if c.isalpha()])
    gn = names_of(chars)

    side = SIDES.get(creature, SIDE)
    jobs, slots = [], []
    for c in chars:
        ops, ink, sil, _ = data[c]
        s, ty = place[c]
        tx = side / SCALE - s * boxes[c][0]
        for k, (shape, paint, role) in enumerate(ops):
            jobs.append((shape, s, tx, ty)); slots.append((c, k))
        jobs.append((ink, s, tx, ty)); slots.append((c, "ink"))
    fitted = dict(zip(slots, pool.imap(_outline, jobs, chunksize=16)))

    # widths, kerning (from the coloured silhouette)
    widths, profiles, meta = {".notdef": 600, "space": SPACE}, {}, {}
    ymin = ymax = 0.0
    for c in chars:
        s, ty = place[c]
        x0, y0, x1, y1 = boxes[c]
        tx = side / SCALE - s * x0
        widths[gn[c]] = round((x1 - x0) * s * SCALE + 2 * side)
        f = s * SCALE / pf.K
        profiles[gn[c]] = bf.profile(_Lines([[(x * f + tx * SCALE, (BASE_Y - ty) * SCALE - y * f) for x, y in p]
                                             for p in data[c][2]]))
        ymin, ymax = min(ymin, (BASE_Y - ty - s * y1) * SCALE), max(ymax, (BASE_Y - ty - s * y0) * SCALE)
        meta[c] = dict(glyph=gn[c], s=s, tx=tx, ty=ty, advance=widths[gn[c]], top=round((BASE_Y - ty - s * y0) * SCALE),
                       bottom=round((BASE_Y - ty - s * y1) * SCALE), crumbs=data[c][3])
    bf.OPEN_GAP = OPEN_GAP
    kerns = bf.auto_kern(profiles, widths, [gn[c] for c in chars], dict(side=side, min_gap=MIN_GAP))
    tuck(profiles, widths, kerns)
    # A dot and a closing quote share no height, so auto_kern sees no gap between them; tuck them together.
    for a in ".,…":
        for b in "’”'\"":
            if a in gn and b in gn:
                for p in ((a, b), (b, a)):
                    kerns.setdefault((gn[p[0]], gn[p[1]]), -170)
    # A full stop or comma tucked wholly under a P stops reading as one: half of it stays outside the letter.
    ink = {g: (min(q[0] for q in p if q), max(q[1] for q in p if q)) for g, p in profiles.items() if any(p)}
    for m in (gn[c] for c in ".," if c in gn):
        for g in (gn[c] for c in chars if c.isalnum()):
            low = ink[g][1] - widths[g] - (ink[m][0] + ink[m][1]) / 2
            if kerns.get((g, m), 0) < low:
                kerns[g, m] = round(low / 5) * 5
    rules = across(profiles, widths, kerns, [gn[c] for c in ".,:;·…'\"‘’“”-–" if c in gn])
    kerns = {p: k for p, k in kerns.items() if abs(k) >= bf.MIN_KERN}

    cmap = {0x20: "space"}
    for c in chars:
        cmap[ord(c)] = gn[c]
        if c.isalpha() and c.isupper() and c.lower() not in gn:
            cmap[ord(c.lower())] = gn[c]
    for cp, g in bf.ALIASES.items():
        if g in gn.values() or g == "space":
            cmap[cp] = g

    glyphs = {".notdef": bf.notdef_glyph(), "space": TTGlyphPen(None).glyph()}
    for c in chars:
        cont, dx, dy = fitted[c, "ink"]
        glyphs[gn[c]] = pf.tt_glyph(cont, dx, dy)
    order = [".notdef", "space"] + [gn[c] for c in chars]
    out = [finish(creature, False, order, dict(glyphs), widths, cmap, kerns, rules, cap * SCALE, ymin, ymax, out_dir)]

    # colour: one glyph per distinct shape; the same shape at several places -> composites of one stored shape
    uses = defaultdict(set)
    for (c, k), r in fitted.items():
        if k != "ink" and r and r[0]:
            uses[key_of(r[0])].add(r[1:])
    names, parts = {}, []

    def layer(r):
        cont, dx, dy = r
        key = key_of(cont)
        if (key, dx, dy) in names:
            return names[key, dx, dy]
        n = f"p{len(parts)}"
        if len(uses[key]) == 1:
            glyphs[n] = pf.tt_glyph(cont, dx, dy)
        else:
            if key not in names:
                names[key] = n
                glyphs[n] = pf.tt_glyph(cont)
                parts.append(n)
                n = f"p{len(parts)}"
            pen = TTGlyphPen(glyphs)
            pen.addComponent(names[key], (1, 0, 0, 1, dx, dy))
            glyphs[n] = pen.glyph()
        parts.append(n)
        names[key, dx, dy] = n
        return n

    pal = {}                                          # (colour, alpha, is rim) -> index
    idx = lambda col, a, rim=False: pal.setdefault((col, round(a, 3), rim), len(pal))
    v0, v1, clip = {}, {}, {}
    for c in chars:
        s, ty = place[c]
        tx = meta[c]["tx"]
        flat, paints = [], []
        for k, (shape, paint, role) in enumerate(data[c][0]):
            r = fitted[c, k]
            if not r or not r[0]:
                continue
            n = layer(r)
            if not getattr(glyphs[n], "numberOfContours", 0):
                continue
            if paint[0] == "solid":
                i = idx(paint[1], paint[2], role == "rim")
                fill = {"Format": ot.PaintFormat.PaintSolid, "PaletteIndex": i, "Alpha": 1.0}
            else:
                (gx0, gy0, gx1, gy1), stops, a = paint[1:]
                i = idx(pf.Op(None, paint).colour, a)
                P = lambda x, y: (round((s * x + tx) * SCALE), round((BASE_Y - ty - s * y) * SCALE))
                (ax, ay), (bx, by) = P(gx0, gy0), P(gx1, gy1)
                fill = {"Format": ot.PaintFormat.PaintLinearGradient,
                        "ColorLine": {"Extend": "pad", "ColorStop": [{"StopOffset": o, "PaletteIndex": idx(col, a), "Alpha": 1.0}
                                                                     for o, col in stops]},
                        "x0": ax, "y0": ay, "x1": bx, "y1": by, "x2": ax - (by - ay), "y2": ay + (bx - ax)}
            flat.append((n, i))
            paints.append({"Format": ot.PaintFormat.PaintGlyph, "Paint": fill, "Glyph": n})
        g = gn[c]
        v0[g] = flat
        v1[g] = {"Format": ot.PaintFormat.PaintColrLayers, "Layers": paints}
        clip[g] = (0, meta[c]["bottom"] - 4, widths[g], meta[c]["top"] + 4)
    order += parts
    gid = {g: i for i, g in enumerate(order)}
    colr = buildCOLR(v1, version=1, glyphMap=gid, clipBoxes=clip)
    populateCOLRv0(colr.table, v0, gid)
    light = [rgba(col, a) for (col, a, rim) in pal]
    dark = [rgba(DARK_RIM if rim else DARK_FILL.get(creature, {}).get(col, col), a) for (col, a, rim) in pal]
    cpal = dict(palettes=[light, dark], paletteTypes=[1, 2], paletteLabels=["Light pages", "Dark pages"],
                paletteEntryLabels=[("Outer outline " if rim else "") + col + (f" {a:.0%}" if a < 1 else "") for col, a, rim in pal])
    out.append(finish(creature, True, order, glyphs, widths, cmap, kerns, rules, cap * SCALE, ymin, ymax, out_dir, (colr, cpal)))
    with open(CACHE.parent / f"metrics-{creature}.json", "w") as fh:
        json.dump(dict(rig=str(rig), chars=meta, cap=cap * SCALE, side=side, scale=SCALE), fh, indent=1)
    shared = sum(len(v) - 1 for v in uses.values() if len(v) > 1)
    log(f"{creature}: {len(chars)} characters, {len(parts)} part glyphs ({shared} placed again), {len(pal)} colours, "
        f"{len(kerns)} kerning pairs, cap {cap * SCALE:.0f}; rig {t1 - t0:.0f}s, font {time.time() - t1:.0f}s")
    for p in out:
        log(f"  {p}  {os.path.getsize(p) / 1024:.0f} KB")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rig", default=str(HERE / "studies/rig.py"))
    ap.add_argument("--creatures", default=",".join(NAMES))
    ap.add_argument("--chars", help="only these characters (for a quick look)")
    ap.add_argument("--out", default=str(HERE / "fonts-poses"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    with Pool(a.jobs) as pool:
        for creature in a.creatures.split(","):
            build(creature, a.rig, a.out, pool, a.chars)
    for creature, ch, err in FAILED:
        print(f"NOT BUILT: {creature} {ch!r}: the rig failed ({err})")
    sys.exit(bool(FAILED))
