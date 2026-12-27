"""Geometry side of the Poses fonts: rig SVG -> flat list of filled, clipped shapes -> compact TrueType outlines.

`load_rig` runs a rig.py for one creature without its command-line output; `glyph_svg` asks it for one
character's drawing; `read_svg` turns that SVG into paint operations (`Op`) in back-to-front order with
transforms and clip paths applied and pen strokes expanded; `flatten` resolves what a font cannot express
(the page-coloured halo becomes a real gap, outlines are split into the part on the page and the part on a
fill); `line_art` makes the one-colour drawing; `fit` turns the rig's dense polylines into few curves.
All coordinates are the rig's cell units (cap line y = 35, baseline y = 105, y down) until `fit`.
"""
import contextlib
import io
import math
import re
import sys
import types
import xml.etree.ElementTree as ET

import pathops
import pyclipper
from fontTools.cu2qu import curve_to_quadratic
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path.parser import parse_path

PAGE = "#eef1f3"            # the sheets' page colour; a stroke in it is a halo
IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


# ------------------------------------------------------------------- rig --

def load_rig(path, creature):
    """The rig as a module, for one creature (it reads sys.argv while loading and prints a sheet at the end:
    an empty character list keeps that instant)."""
    src = open(path).read()
    mod = types.ModuleType(f"rig_{creature}")
    mod.__file__ = str(path)
    old = sys.argv
    sys.argv = [str(path), creature, "", "--detail"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(src, str(path), "exec"), mod.__dict__)
    finally:
        sys.argv = old
    mod._argv = [str(path), creature, "", "--detail"]
    return mod


def rig_chars(mod):
    """Every single character this rig can draw for its creature."""
    old, sys.argv = sys.argv, mod._argv
    try:
        table = mod.letter_table()[0]
    finally:
        sys.argv = old
    return [c for c in table if isinstance(c, str) and len(c) == 1]


def glyph_svg(mod, ch):
    old, sys.argv = sys.argv, mod._argv
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return mod.svg(ch)
    finally:
        sys.argv = old


# ------------------------------------------------------- polygon algebra --
# A shape is a list of closed contours of integer points, K per cell unit, filled non-zero. Clipper works on exact
# integers: skia-pathops (used for the released fonts) dropped pieces or failed on the rig's dense outlines.

K = 1000


def _run(kind, a, b):
    if not a and not b:
        return []
    c = pyclipper.Pyclipper()
    c.StrictlySimple = False
    if a:
        c.AddPaths(a, pyclipper.PT_SUBJECT, True) if any(len(p) > 2 for p in a) else None
    if b:
        c.AddPaths(b, pyclipper.PT_CLIP, True)
    return c.Execute(kind, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)


def bounds(a):
    xs = [p[0] for c in a for p in c]; ys = [p[1] for c in a for p in c]
    return min(xs), min(ys), max(xs), max(ys)


def _apart(a, b):
    A, B = bounds(a), bounds(b)
    return A[2] < B[0] or B[2] < A[0] or A[3] < B[1] or B[3] < A[1]


def union(*shapes):
    return _run(pyclipper.CT_UNION, _keep([c for s in shapes for c in s]), [])


def minus(a, b):
    return a if not a or not b or _apart(a, b) else _run(pyclipper.CT_DIFFERENCE, a, b)


def both(a, b):
    return [] if not a or not b or _apart(a, b) else _run(pyclipper.CT_INTERSECTION, a, b)


def area(a):
    """In square cells."""
    return abs(sum(pyclipper.Area(c) for c in a)) / K / K


def _keep(a):
    return [c for c in a if len(c) > 2 and pyclipper.Area(c) != 0]


def grow(a, d):
    """Shape grown (d > 0) or shrunk (d < 0) by |d| cells."""
    if not a:
        return a
    o = pyclipper.PyclipperOffset(4, 8)
    o.AddPaths(a, pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON)
    return o.Execute(d * K)


def moved(a, m):
    """Shape under an SVG matrix."""
    out = [[(round(m[0] * x + m[2] * y + m[4] * K), round(m[1] * x + m[3] * y + m[5] * K)) for x, y in c] for c in a]
    return [c[::-1] for c in out] if m[0] * m[3] - m[1] * m[2] < 0 else out


CAPS = {"butt": pyclipper.ET_OPENBUTT, "round": pyclipper.ET_OPENROUND, "square": pyclipper.ET_OPENSQUARE}
JOINS = {"miter": pyclipper.JT_MITER, "round": pyclipper.JT_ROUND, "bevel": pyclipper.JT_SQUARE}


def stroke(lines, width, cap="butt", join="miter"):
    """Pen lines [(points, closed)] as one filled shape."""
    o = pyclipper.PyclipperOffset(4, 8)
    for pts, closed in lines:
        if closed and len(pts) > 2:
            o.AddPath(pts, JOINS[join], pyclipper.ET_CLOSEDLINE)
        else:
            o.AddPath(pts, JOINS[join], CAPS[cap])
    return o.Execute(width / 2 * K)


def polylines(path, tol=0.004):
    """SVG path data -> [(integer points, closed)]; curves sampled to within `tol` cells."""
    p = pathops.Path()
    if path.strip():
        parse_path(path, p.getPen(glyphSet=None))
    p.convertConicsToQuads()
    out, cur = [], []

    def done(closed):
        pts = []
        for q in cur:
            q = (round(q[0] * K), round(q[1] * K))
            if not pts or q != pts[-1]:
                pts.append(q)
        if closed and len(pts) > 2 and pts[0] == pts[-1]:
            pts.pop()
        if len(pts) > 1:
            out.append((pts, closed))
    for verb, pts in p.segments:
        if verb == "moveTo":
            cur = [pts[0]]
        elif verb == "lineTo":
            cur.append(pts[0])
        elif verb == "qCurveTo":
            for c, e in decomposeQuadraticSegment(pts):
                s = cur[-1]
                dev = math.hypot(s[0] - 2 * c[0] + e[0], s[1] - 2 * c[1] + e[1]) / 4
                n = max(1, math.ceil(math.sqrt(dev / tol)))
                for k in range(1, n + 1):
                    t = k / n; m = 1 - t
                    cur.append((m * m * s[0] + 2 * m * t * c[0] + t * t * e[0], m * m * s[1] + 2 * m * t * c[1] + t * t * e[1]))
        elif verb == "curveTo":
            s = cur[-1]; c1, c2, e = pts
            n = max(4, math.ceil(math.sqrt(max(math.dist(s, c1), math.dist(c1, c2), math.dist(c2, e)) / tol / 4)))
            for k in range(1, n + 1):
                cur.append(_bez((s, c1, c2, e), k / n))
        elif verb in ("closePath", "endPath"):
            done(verb == "closePath")
            cur = []
    if cur:
        done(False)
    return out


def filled(lines):
    return union([pts for pts, _ in lines])


# ------------------------------------------------------------ SVG reader --

class Op:
    """One paint operation. paint = ("solid", "#rrggbb", alpha) or ("grad", (x0, y0, x1, y1), ((offset, "#rrggbb"), ...), alpha)."""
    __slots__ = ("path", "paint", "pen", "halo", "role")

    def __init__(self, path, paint, pen=0.0, halo=False, role=""):
        self.path, self.paint, self.pen, self.halo, self.role = path, paint, pen, halo, role

    @property
    def alpha(self):
        return self.paint[-1]

    @property
    def colour(self):
        return self.paint[1] if self.paint[0] == "solid" else self.paint[2][len(self.paint[2]) // 2][1]


def _hex(c):
    c = c.strip().lower()
    c = {"white": "#ffffff", "black": "#000000"}.get(c, c)
    if len(c) == 4:
        c = "#" + "".join(k * 2 for k in c[1:])
    if not re.fullmatch(r"#[0-9a-f]{6}", c):
        raise ValueError(f"colour {c!r}")
    return c


def _mul(m, n):   # m after n
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


def _transform(s):
    m = IDENT
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip())]
        if name == "translate":
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            n = (v[0], 0, 0, v[-1], 0, 0)
        elif name == "matrix":
            n = tuple(v)
        elif name == "rotate":
            t = math.radians(v[0])
            n = (math.cos(t), math.sin(t), -math.sin(t), math.cos(t), 0, 0)
            if len(v) == 3:
                n = _mul(_mul((1, 0, 0, 1, v[1], v[2]), n), (1, 0, 0, 1, -v[1], -v[2]))
        else:
            raise ValueError(f"transform {name}")
        m = _mul(m, n)
    return m


def _known(el, names):
    extra = set(el.attrib) - set(names)
    if extra:
        raise ValueError(f"<{el.tag}> attribute(s) this builder does not understand: {sorted(extra)}")


def read_svg(text):
    """The paint operations of one rig drawing. The sheet's page rectangle and the ground shadow are left out.
    Anything the reader does not know raises, so a new rig feature can't silently vanish from the font."""
    root = ET.fromstring(text)
    clips, grads, ops = {}, {}, []

    def tag(el):
        return el.tag.split("}")[-1]

    def walk(el, ctm, clip):
        t = tag(el)
        if t == "g":
            _known(el, ("transform", "clip-path"))
            ctm = _mul(ctm, _transform(el.get("transform")))
            ref = el.get("clip-path")
            if ref:
                c = moved(clips[ref[5:-1]], ctm)
                clip = c if clip is None else both(clip, c)
            for k in el:
                walk(k, ctm, clip)
        elif t == "clipPath":
            for k in el:
                _known(k, ("d",))
            clips[el.get("id")] = union(*(filled(polylines(k.get("d"))) for k in el))
        elif t == "linearGradient":
            _known(el, ("id", "gradientUnits", "x1", "y1", "x2", "y2"))
            assert el.get("gradientUnits") == "userSpaceOnUse"
            grads[el.get("id")] = (tuple(float(el.get(k)) for k in ("x1", "y1", "x2", "y2")),
                                   tuple((float(s.get("offset")), _hex(s.get("stop-color"))) for s in el))
        elif t == "path":
            _known(el, ("d", "fill", "stroke", "stroke-width", "fill-opacity", "stroke-opacity", "stroke-linecap",
                        "stroke-linejoin", "opacity"))
            raw = polylines(el.get("d"))
            if not raw:
                return
            whole = float(el.get("opacity", 1))
            fill, pen = el.get("fill", "#000"), el.get("stroke", "none")
            if fill != "none":
                a = whole * float(el.get("fill-opacity", 1))
                if fill.startswith("url("):
                    (x0, y0, x1, y1), stops = grads[fill[5:-1]]
                    pt = lambda x, y: (ctm[0] * x + ctm[2] * y + ctm[4], ctm[1] * x + ctm[3] * y + ctm[5])
                    paint = ("grad", pt(x0, y0) + pt(x1, y1), stops, a)
                else:
                    paint = ("solid", _hex(fill), a)
                emit(moved(filled(raw), ctm), paint, clip)
            if pen != "none":
                a = whole * float(el.get("stroke-opacity", 1))
                w = float(el.get("stroke-width", 1))
                s = stroke(raw, w, el.get("stroke-linecap", "butt"), el.get("stroke-linejoin", "miter"))
                if _hex(pen) == PAGE and fill == "none":
                    ops.append(Op(moved(union(s, filled(raw)), ctm), ("solid", PAGE, a), halo=True))
                else:
                    emit(moved(s, ctm), ("solid", _hex(pen), a), clip, pen=w)
        elif t == "ellipse":
            if el.get("fill") != "#000" or float(el.get("fill-opacity", 1)) > 0.2:
                raise ValueError("an ellipse that is not the ground shadow")
        elif t == "rect":
            if _hex(el.get("fill")) != PAGE:
                raise ValueError("a rect that is not the page")
        elif t == "svg":
            for k in el:
                walk(k, ctm, clip)
        else:
            raise ValueError(f"<{t}>")

    def emit(p, paint, clip, pen=0.0):
        if clip is not None:
            p = both(p, clip)
        if p and area(p) > 0.004:
            ops.append(Op(p, paint, pen))

    walk(root, IDENT, None)
    return ops


# ------------------------------------------------------------- flattening --

def lum(c):
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def pieces(a, small):
    """The separate islands of a shape that are smaller than `small` square cells."""
    return [c for c in a if pyclipper.Orientation(c) and pyclipper.Area(c) / K / K < small]


def flatten(ops, reach=1.9, hole=80):
    """Halos become real gaps; every outline is split where it leaves the coloured fills: the outer part gets
    role "rim" (light on dark pages), the part lying on a fill stays "ink". The two overlap by a hair so no
    seam shows. Outline further than `reach` cells from the open page (the slit between two legs, filled by
    their outlines) stays ink as well. Returns (ops, crumbs dropped)."""
    out, body, all_, whole = [], [], [], []
    line = {o.paint[1] for o in ops if o.pen and o.paint[0] == "solid" and o.alpha > 0.6
            and lum(o.paint[1]) < (0.6 if o.pen > 1.4 else 0.35)}      # thin light lines (grass, grain) keep their colour
    for o in ops:
        if o.halo:
            for q in out:
                q.path = minus(q.path, o.path)
            body, all_ = minus(body, o.path), minus(all_, o.path)
            continue
        o = Op(o.path, o.paint, o.pen)
        o.role = "line" if o.paint[0] == "solid" and o.paint[1] in line else ""
        if not o.role and o.alpha == 1 and not o.pen:
            body = union(body, o.path)
        all_, whole = union(all_, o.path), union(whole, o.path)
        out.append(o)
    # Pinholes (between two hooves, inside a chain link) are not open page: no light ring round them.
    full = [c for c in all_ if pyclipper.Orientation(c) or -pyclipper.Area(c) / K / K > hole]
    # Crumbs: a gap may cut a tiny island off a shape (a bit of root beside a tail); one drawn on its own stays.
    alone, crumbs = pieces(whole, 4), []
    for c in pieces(all_, 4):
        if not both([c], union(alone)):
            crumb = grow([c], 0.05)
            crumbs.append(crumb)
            for q in out:
                q.path = minus(q.path, crumb)
            full = minus(full, crumb)
    out = [o for o in out if o.path]
    core = grow(full, -reach)
    inner, over = union(body, core), grow(union(body, core), 0.25)
    res = []
    for o in out:
        if o.role == "line":
            rim = minus(o.path, inner)
            if area(rim) > 0.03 and o.alpha == 1:
                res.append(Op(rim, o.paint, o.pen, role="rim"))
                o.path = both(o.path, over)
            o.role = "ink"
        if o.path:
            res.append(o)
    return res, crumbs


def line_art(ops, dark=0.2, marks=(), edged={}, light=(), glint=0.0, patch=0.7):
    """The one-colour drawing: what stays visible of the lines and dark features, back to front; every lighter
    opaque fill wipes what lies under it. Pen lines are ink whatever their colour, except on a dark fill, where a
    lighter line is cut out instead. `marks`: further colours to draw solid (cat stripes). `edged`: {fill colour:
    least area} of patches that get a line of their own, `patch` cells wide (white fur, the cat's inner ears; never
    the highlights of bones and ropes). `light`: pale pen colours to draw all the same (seams of a tennis ball). White specks under `glint` square cells are ignored (they chipped the cat's slit pupils)."""
    ink, solid = [], []                      # solid = the dark fills, for lines lying on them
    for o in ops:
        if o.halo:
            ink, solid = minus(ink, o.path), minus(solid, o.path)
        elif o.alpha < 0.65:
            continue
        elif o.pen and lum(o.colour) >= dark:
            if lum(o.colour) < 0.75 or o.colour in light:
                ink = union(ink, minus(o.path, solid))
            ink = minus(ink, both(o.path, solid))
        elif lum(o.colour) < dark or o.colour in marks:
            ink = union(ink, o.path)
            if not o.pen:
                solid = union(solid, o.path)
        elif o.alpha == 1:
            if area(o.path) < glint and lum(o.colour) > 0.9:
                continue
            ink, solid = minus(ink, o.path), minus(solid, o.path)
            if area(o.path) > edged.get(o.colour, 1e9):
                ink = union(ink, minus(o.path, grow(o.path, -patch)))
    return minus(ink, grow(pieces(ink, 0.35), 0.02))     # crumbs


def merge(ops):
    """Join operations with the same paint when nothing painted between them touches the later one."""
    out = []
    boxes = []
    hit = lambda a, b: not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])
    for o in ops:
        bb = bounds(o.path)
        j = len(out) - 1
        while j >= 0:
            q = out[j]
            same = q.paint == o.paint and q.role == o.role
            touch = hit(boxes[j], bb) and area(both(q.path, o.path)) > 0.002
            if same and (o.alpha == 1 or not touch):
                q.path = union(q.path, o.path)
                boxes[j] = bounds(q.path)
                break
            if touch:
                j = -1
                break
            j -= 1
        if j < 0:
            out.append(Op(o.path, o.paint, o.pen, role=o.role))
            boxes.append(bb)
    return out


# ---------------------------------------------------------- curve fitting --

def _bez(b, t):
    m = 1 - t
    a0, a1, a2, a3 = m * m * m, 3 * m * m * t, 3 * m * t * t, t * t * t
    return (a0 * b[0][0] + a1 * b[1][0] + a2 * b[2][0] + a3 * b[3][0], a0 * b[0][1] + a1 * b[1][1] + a2 * b[2][1] + a3 * b[3][1])


def _unit(x, y):
    n = math.hypot(x, y) or 1e-12
    return (x / n, y / n)


def _fit_cubic(pts, t1, t2, tol, out):
    """Schneider's curve fit (Graphics Gems I) with squared tolerance `tol`."""
    p0, p3 = pts[0], pts[-1]
    n = len(pts)
    if n == 2:
        d = math.dist(p0, p3) / 3
        out.append((p0, (p0[0] + t1[0] * d, p0[1] + t1[1] * d), (p3[0] + t2[0] * d, p3[1] + t2[1] * d), p3))
        return
    u = [0.0]
    for a, b in zip(pts, pts[1:]):
        u.append(u[-1] + math.dist(a, b))
    total = u[-1] or 1e-12
    u = [x / total for x in u]
    for attempt in range(5):
        c00 = c01 = c11 = x0 = x1 = 0.0
        for (px, py), t in zip(pts, u):
            m = 1 - t
            b0, b1, b2, b3 = m * m * m, 3 * m * m * t, 3 * m * t * t, t * t * t
            ax, ay, bx, by = t1[0] * b1, t1[1] * b1, t2[0] * b2, t2[1] * b2
            c00 += ax * ax + ay * ay; c01 += ax * bx + ay * by; c11 += bx * bx + by * by
            rx, ry = px - p0[0] * (b0 + b1) - p3[0] * (b2 + b3), py - p0[1] * (b0 + b1) - p3[1] * (b2 + b3)
            x0 += ax * rx + ay * ry; x1 += bx * rx + by * ry
        det = c00 * c11 - c01 * c01
        a1 = (x0 * c11 - x1 * c01) / det if abs(det) > 1e-9 else 0.0
        a2 = (c00 * x1 - c01 * x0) / det if abs(det) > 1e-9 else 0.0
        chord = math.dist(p0, p3)
        lim = 3 * total
        if a1 < 1e-3 * chord or a2 < 1e-3 * chord or a1 > lim or a2 > lim:
            a1 = a2 = total / 3 if chord < 0.3 * total else chord / 3
        b = (p0, (p0[0] + t1[0] * a1, p0[1] + t1[1] * a1), (p3[0] + t2[0] * a2, p3[1] + t2[1] * a2), p3)
        worst, split = 0.0, n // 2
        for i in range(1, n - 1):
            q = _bez(b, u[i])
            e = (q[0] - pts[i][0]) ** 2 + (q[1] - pts[i][1]) ** 2
            if e > worst:
                worst, split = e, i
        if worst <= tol:
            out.append(b)
            return
        if worst > tol * 16 or attempt == 4:
            break
        # Newton step on every parameter
        d1 = [(3 * (b[k + 1][0] - b[k][0]), 3 * (b[k + 1][1] - b[k][1])) for k in range(3)]
        d2 = [(2 * (d1[k + 1][0] - d1[k][0]), 2 * (d1[k + 1][1] - d1[k][1])) for k in range(2)]
        nu = [0.0]
        for i in range(1, n - 1):
            t = u[i]; m = 1 - t
            q = _bez(b, t)
            v = [m * m * d1[0][j] + 2 * m * t * d1[1][j] + t * t * d1[2][j] for j in (0, 1)]
            w = [m * d2[0][j] + t * d2[1][j] for j in (0, 1)]
            ex, ey = q[0] - pts[i][0], q[1] - pts[i][1]
            den = v[0] * v[0] + v[1] * v[1] + ex * w[0] + ey * w[1]
            nu.append(min(1.0, max(0.0, t - (ex * v[0] + ey * v[1]) / den)) if abs(den) > 1e-9 else t)
        nu.append(1.0)
        u = nu
    split = max(1, min(n - 2, split))
    lo, hi = max(0, split - 2), min(n - 1, split + 2)
    tc = _unit(pts[lo][0] - pts[hi][0], pts[lo][1] - pts[hi][1])
    _fit_cubic(pts[:split + 1], t1, tc, tol, out)
    _fit_cubic(pts[split:], (-tc[0], -tc[1]), t2, tol, out)


def _corners(pts, reach=2.2, limit=math.radians(38)):
    """Indices of a closed polyline's corners: where the direction over `reach` units before and after differs."""
    n = len(pts)
    seg = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    if sum(seg) < 3 * reach:
        return list(range(n))
    turn = []
    for i in range(n):
        d, j = 0.0, i
        while d < reach:
            j = (j + 1) % n; d += seg[j - 1]
        f = pts[j]
        d, j = 0.0, i
        while d < reach:
            j = (j - 1) % n; d += seg[j]
        b = pts[j]
        ax, ay, bx, by = pts[i][0] - b[0], pts[i][1] - b[1], f[0] - pts[i][0], f[1] - pts[i][1]
        turn.append(abs(math.atan2(ax * by - ay * bx, ax * bx + ay * by)))
    out = []
    for i in range(n):
        if turn[i] < limit:
            continue
        # local maximum within the reach
        ok, d, j = True, 0.0, i
        while ok and d < reach:
            j = (j + 1) % n; d += seg[j - 1]
            if j == i: break
            ok = turn[j] < turn[i] or (turn[j] == turn[i] and j > i)
        d, j = 0.0, i
        while ok and d < reach:
            j = (j - 1) % n; d += seg[j]
            if j == i: break
            ok = turn[j] < turn[i] or (turn[j] == turn[i] and j > i)
        if ok:
            out.append(i)
    return out


def _resample(pts, step):
    """Drop crowded points and split long straight runs, so the fit weighs the outline evenly."""
    out = [pts[0]]
    for q in pts[1:-1]:
        if math.dist(q, out[-1]) >= step * 0.5:
            out.append(q)
    out.append(pts[-1])
    if len(out) > 2 and math.dist(out[-2], out[-1]) < step * 0.25:
        out.pop(-2)
    res = [out[0]]
    for a, b in zip(out, out[1:]):
        n = int(math.dist(a, b) / (step * 6)) + 1
        res += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return res


def _straight(pts, tol):
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    ln = math.hypot(x1 - x0, y1 - y0)
    if ln < 1e-9:
        return False
    return all(abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) <= tol * ln for x, y in pts[1:-1])


LONG = 20.0     # font units; the rig samples its curves far more finely than this


def _facet(cl, i):
    """Is edge i one side of a hoop drawn as a polygon: no longer than 70 units, and on both sides (past the tiny
    edges a round join leaves) an edge of similar length turning a little the same way? Then it is a curve."""
    n = len(cl)
    l = math.dist(cl[i], cl[(i + 1) % n])
    if l > 70:
        return False
    d = _unit(cl[(i + 1) % n][0] - cl[i][0], cl[(i + 1) % n][1] - cl[i][1])
    turns = []
    for step in (-1, 1):
        j = i + step
        for _ in range(6):
            a, b = cl[j % n], cl[(j + 1) % n]
            if math.dist(a, b) > 3:
                break
            j += step
        m = math.dist(a, b)
        e = _unit(b[0] - a[0], b[1] - a[1])
        if not l / 2.2 < m < l * 2.2 or d[0] * e[0] + d[1] * e[1] < 0.95:
            return False
        turns.append(step * (d[0] * e[1] - d[1] * e[0]))
    return turns[0] * turns[1] > 0


def fit(polys, tol=0.55, quad=0.3, speck=2.0):
    """Closed polylines in font units -> list of contours, each a list of ("l", pt) / ("q", [offs..., pt]) with a
    start point: [(start, segs)]. `tol`/`quad` are the fit and cubic->quadratic errors in font units."""
    out = []
    for pts in polys:
        area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if abs(area) < speck:
            continue
        cl = [pts[0]]
        for q in pts[1:]:
            if math.dist(q, cl[-1]) > 0.05:
                cl.append(q)
        while len(cl) > 3 and math.dist(cl[0], cl[-1]) <= 0.05:
            cl.pop()
        if len(cl) < 3:
            continue
        cs = _corners(cl)
        n = len(cl)
        # A long straight edge is a line of its own: both its ends are breaks, and a curve running into it
        # without a corner takes over its direction.
        ahead, back = {}, {}
        for i in range(n):
            a, b = cl[i], cl[(i + 1) % n]
            if math.dist(a, b) > LONG and not _facet(cl, i):
                back[i] = ahead[(i + 1) % n] = _unit(b[0] - a[0], b[1] - a[1])
        hard = set(cs)
        cs = sorted(hard | set(back) | set(ahead))
        smooth = not cs
        if smooth:   # start a round shape at its leftmost point
            cs = [min(range(len(cl)), key=lambda i: cl[i])]
        segs, start = [], cl[cs[0]]
        for a, b in zip(cs, cs[1:] + [cs[0] + n]):
            run = [cl[i % n] for i in range(a, b + 1)]
            if _straight(run, tol * 0.8):
                segs.append(("l", run[-1]))
                continue
            run = _resample(run, 0.9)
            if smooth:
                t = _unit(cl[(a + 1) % n][0] - cl[a - 1][0], cl[(a + 1) % n][1] - cl[a - 1][1])
                t1, t2 = t, (-t[0], -t[1])
            else:
                def lead(r):
                    d, i = 0.0, 0
                    while i + 1 < len(r) and d < 2.0:
                        d += math.dist(r[i], r[i + 1]); i += 1
                    return _unit(r[i][0] - r[0][0], r[i][1] - r[0][1])
                t1, t2 = lead(run), lead(run[::-1])
                if a % n not in hard and a % n in ahead:
                    t1 = ahead[a % n]
                if b % n not in hard and b % n in back:
                    t2 = (-back[b % n][0], -back[b % n][1])
            cubics = []
            _fit_cubic(run, t1, t2, tol * tol, cubics)
            for c in cubics:
                if _straight(c, 0.25):
                    segs.append(("l", c[3]))
                else:
                    segs.append(("q", curve_to_quadratic(c, quad)[1:]))
        out.append((start, segs))
    return out


def tt_glyph(contours, dx=0, dy=0):
    pen = TTGlyphPen(None)
    for start, segs in contours:
        r = lambda p: (round(p[0]) + dx, round(p[1]) + dy)
        pts = [r(start)]
        pen_ops = []
        for kind, v in segs:
            if kind == "l":
                if r(v) != pts[-1]:
                    pen_ops.append(("l", [r(v)])); pts.append(r(v))
            else:
                pen_ops.append(("q", [r(p) for p in v])); pts += [r(p) for p in v]
        if len(set(pts)) < 3:
            continue
        pen.moveTo(pts[0])
        for k, (kind, v) in enumerate(pen_ops):
            if kind == "l":
                if k == len(pen_ops) - 1 and v[0] == pts[0]:
                    break
                pen.lineTo(v[0])
            else:
                pen.qCurveTo(*v)
        pen.closePath()
    return pen.glyph(dropImpliedOnCurves=True)
