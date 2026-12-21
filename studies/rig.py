"""Posable animal rig for shape studies: real proportions (head with muzzle and ears, neck,
chest, waist, haunch, jointed legs with paws, tail), posed the way animals actually sit, lie
and stretch. Each letter is a natural posture that loosely looks like the letter.
Ink only, no faces. Usage: rig.py fox|cat LETTERS"""
import math, sys
import pathops
from fontTools.pens.svgPathPen import SVGPathPen

ANIMAL = ([a for a in sys.argv[1:] if not a.startswith("--")] or ["cat"])[0]
OP = pathops.PathOp


def P():
    return pathops.Path()


def poly(pts):
    p = P(); pen = p.getPen(); pen.moveTo(pts[0])
    for q in pts[1:]:
        pen.lineTo(q)
    pen.closePath()
    return p


def U(*ps):
    out = P()
    for p in ps:
        if p is not None:
            out = pathops.op(out, p, OP.UNION)
    return out


def ell(cx, cy, rx, ry, rot=0, n=48):
    t = math.radians(rot)
    return poly([(cx + rx * math.cos(a) * math.cos(t) - ry * math.sin(a) * math.sin(t),
                  cy + rx * math.cos(a) * math.sin(t) + ry * math.sin(a) * math.cos(t))
                 for a in [2 * math.pi * k / n for k in range(n)]])


def catmull(pts, n=10):
    """Smooth polyline through points (Catmull-Rom)."""
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def tube(pts, widths, n=10):
    """Body along a smooth line through pts; widths: half-width at each point (interpolated)."""
    line = catmull(pts, n)
    m = len(line) - 1
    seg = len(pts) - 1
    def w(i):
        u = i / m * seg
        k = min(int(u), seg - 1)
        return widths[k] + (widths[k + 1] - widths[k]) * (u - k)
    rec = dict(kind="tube", role=ROLE[0], line=line, ws=[w(i) for i in range(m + 1)])
    REC.append(rec)
    out = P()
    prev = None
    for i, (x, y) in enumerate(line):
        r = w(i)
        out = pathops.op(out, ell(x, y, r, r, n=24), OP.UNION)
        if prev:
            px, py, pr = prev
            dx, dy = x - px, y - py
            ln = math.hypot(dx, dy) or 1
            nx, ny = -dy / ln, dx / ln
            out = pathops.op(out, poly([(px + nx * pr, py + ny * pr), (x + nx * r, y + ny * r),
                                        (x - nx * r, y - ny * r), (px - nx * pr, py - ny * pr)]), OP.UNION)
        prev = (x, y, r)
    rec["path"] = out
    return out


ROLE = ["body"]   # what the next tube is: body, leg or tail (markings depend on it)


def tube_smooth(pts, widths, n=10):
    """One smooth outline: offset curves either side of the centre line, round caps."""
    line = catmull(pts, max(n, 12))
    m = len(line) - 1
    seg = len(pts) - 1
    def w(i):
        u = i / m * seg
        k = min(int(u), seg - 1)
        return widths[k] + (widths[k + 1] - widths[k]) * (u - k)
    left, right, normals = [], [], []
    for i, (x, y) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(m, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        r = w(i)
        left.append((x + nx * r, y + ny * r))
        right.append((x - nx * r, y - ny * r))
        normals.append((nx, ny, r))
    def cap(i, sign):
        x, y = line[i]
        nx, ny, r = normals[i]
        tx, ty = -ny * sign, nx * sign     # pointing out of the end
        return [(x + r * (math.cos(t) * nx + math.sin(t) * tx), y + r * (math.cos(t) * ny + math.sin(t) * ty))
                for t in [math.pi * q / 10 for q in range(1, 10)]]
    ring = left + cap(m, 1)[::-1] + right[::-1] + cap(0, -1)
    p = poly(ring)
    p.simplify(fix_winding=True)
    return p


def fillet(p, r=2.2):
    """Round the inside corners where parts meet (closing: grow by r, then shrink by r)."""
    def ring(q, width):
        q2 = pathops.Path(q)
        q2.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        q2.convertConicsToQuads()
        q2.simplify(fix_winding=True)
        return q2
    try:
        g = pathops.op(p, ring(p, 2 * r), OP.UNION)
        out = pathops.op(g, ring(g, 2 * r), OP.DIFFERENCE)
    except Exception:
        return p
    if not (0.97 * p.area <= out.area <= 1.12 * p.area):   # the closing went wrong: keep the plain shape
        return p
    return out


def rot(cx, cy, deg):
    t = math.radians(deg)
    return lambda x, y: (cx + (x - cx) * math.cos(t) - (y - cy) * math.sin(t), cy + (x - cx) * math.sin(t) + (y - cy) * math.cos(t))


REC = []   # parts drawn for the current letter (detail pass)


def head(cx, cy, r, facing=1, tilt=0, view="side", sleep=False, bib=True, outline=False, whiskers=True):
    """Side view: skull + muzzle toward `facing`, two ears. Front view: round head, ears apart.
    sleep: eyes closed. bib: (fox) white throat patch below the head."""
    if "--detail" in sys.argv:
        r *= 1.3
    REC.append(dict(kind="head", cx=cx, cy=cy, r=r, facing=facing, tilt=tilt, view=view, sleep=sleep, bib=bib, outline=outline,
                    whiskers=whiskers))
    R = rot(cx, cy, tilt)
    sx = facing
    parts = [ell(cx, cy, r, r * 0.9)]
    if view == "front":
        parts = [ell(cx, cy, r * 1.05, r * 0.92)]
        if ANIMAL == "fox":
            parts.append(poly([R(cx - 0.62 * r, cy + 0.2 * r), R(cx - 0.2 * r, cy + 1.12 * r), R(cx, cy + 1.22 * r), R(cx + 0.2 * r, cy + 1.12 * r),
                               R(cx + 0.62 * r, cy + 0.2 * r)]))
            ears = [((-0.25, -0.75), (-0.9, -1.8), (-1.0, -0.2)), ((0.25, -0.75), (0.9, -1.8), (1.0, -0.2))]
        else:
            ears = [((-0.2, -0.8), (-0.85, -1.6), (-1.02, -0.15)), ((0.2, -0.8), (0.85, -1.6), (1.02, -0.15))]
        REC[-1]["ears"] = []
        for b1, apex, b0 in ears:
            e = dict(b0=b0, b1=b1, apex=apex, bf=0.06, bb=0.08, far=False)
            ear = dict(e, pts=[R(cx + x * r, cy + y * r) for x, y in curved_ear(e)])
            for k in ("b0", "b1", "apex"):
                ear[k] = R(cx + e[k][0] * r, cy + e[k][1] * r)
            REC[-1]["ears"].append(ear)
            parts.append(poly(ear["pts"]))
        REC[-1]["path"] = U(*parts)
        return REC[-1]["path"]
    prof = FOX_HEAD if ANIMAL == "fox" else CAT_HEAD

    pts = closed_spline([R(cx + sx * x * r, cy + y * r) for x, y in prof[0]], prof[1])
    parts = [poly(pts)]
    REC[-1]["ears"] = []
    for e in (FOX_EARS if ANIMAL == "fox" else CAT_EARS):
        ear = dict(e)
        ear["pts"] = [R(cx + sx * x * r, cy + y * r) for x, y in curved_ear(e)]
        for k in ("b0", "b1", "apex"):
            ear[k] = R(cx + sx * e[k][0] * r, cy + e[k][1] * r)
        REC[-1]["ears"].append(ear)
        parts.append(poly(ear["pts"]))
    rec = [r for r in REC if r["kind"] == "head"][-1]
    rec["path"] = U(*parts)
    return rec["path"]


def closed_spline(pts, corners=(), n=8):
    """A smooth closed outline through pts (Catmull-Rom), sharp at the indices in `corners`."""
    m = len(pts)
    out = []
    for i in range(m):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        if i in corners:
            p0 = p1
        if (i + 1) % m in corners:
            p3 = p2
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    return out


# profile heads (unit skull radius, facing right, y down): outline points + indices of sharp corners
FOX_HEAD = ([(-0.95, 0.08), (-0.86, -0.42), (-0.48, -0.8), (0.08, -0.86), (0.55, -0.66), (0.86, -0.36), (1.3, -0.08),
             (1.84, 0.2), (1.8, 0.4), (1.45, 0.5), (1.0, 0.6), (0.55, 0.76), (0.08, 0.9), (-0.42, 0.88), (-0.82, 0.58)], (7,))
# awake fox: a fluffy cheek ruff (two tufts) at the back of the jaw
FOX_HEAD_RUFF = ([(-0.95, 0.08), (-0.86, -0.42), (-0.48, -0.8), (0.08, -0.86), (0.55, -0.66), (0.86, -0.36), (1.3, -0.08),
                  (1.84, 0.2), (1.8, 0.4), (1.45, 0.5), (1.0, 0.6), (0.55, 0.76), (0.15, 0.9), (-0.12, 1.16), (-0.3, 0.95),
                  (-0.58, 1.06), (-0.66, 0.82), (-0.9, 0.55)], (7, 13, 15))
CAT_HEAD = ([(-0.96, 0.06), (-0.86, -0.44), (-0.45, -0.82), (0.12, -0.88), (0.6, -0.64), (0.9, -0.3), (1.08, -0.1),
             (1.24, 0.06), (1.27, 0.24), (1.16, 0.42), (0.96, 0.54), (0.76, 0.7), (0.35, 0.84), (-0.22, 0.9), (-0.72, 0.64)], (8,))
# ears: base rear b0, base front b1, apex; bulge of the front / back edge (outward); far = the ear behind
FOX_EARS = [dict(b0=(-0.86, -0.34), b1=(0.06, -0.84), apex=(-0.5, -1.82), bf=0.03, bb=0.12, far=False)]
CAT_EARS = [dict(b0=(-0.78, -0.42), b1=(-0.02, -0.86), apex=(-0.55, -1.56), bf=0.05, bb=0.1, far=False),
            dict(b0=(-0.08, -0.86), b1=(0.62, -0.56), apex=(0.3, -1.55), bf=0.06, bb=0.06, far=True)]


def curved_ear(e, n=6):
    """An ear as a curved triangle: the front edge (base front -> apex) and the back edge (apex ->
    base rear) bulge outward a little."""
    (x0, y0), (x1, y1), (ax, ay) = e["b0"], e["b1"], e["apex"]
    gx, gy = (x0 + x1 + ax) / 3, (y0 + y1 + ay) / 3
    def edge(p, q, b):
        dx, dy = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln, dx / ln
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if (mx - gx) * nx + (my - gy) * ny < 0:
            nx, ny = -nx, -ny
        return [(p[0] + dx * t + nx * ln * b * 4 * t * (1 - t), p[1] + dy * t + ny * ln * b * 4 * t * (1 - t)) for t in [k / n for k in range(n)]]
    return edge((x1, y1), (ax, ay), e["bf"]) + edge((ax, ay), (x0, y0), e["bb"]) + [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 0.25)]


LEG_K = 1.2


def paw_shape(lx, ly, ux, uy, r):
    """A foot from the ankle (lx, ly) pointing along u. Side view: a pad with two toe bumps on
    top at the front. Pointing straight down: a round paw seen from the front with three toes.
    Returns (path, toe line d)."""
    if abs(ux) < 0.35 and uy > 0:                       # front view
        cx, cy = lx, ly + 0.35 * r
        parts = [tube([(lx, ly - r), (lx, cy)], [r, r * 1.1], n=3), ell(cx, cy + 0.15 * r, 1.3 * r, 0.85 * r)]
        parts += [ell(cx + k * 0.78 * r, cy + 0.55 * r, 0.52 * r, 0.5 * r) for k in (-1, 0, 1)]
        lines = " ".join(_d([(cx + k * 0.4 * r, cy + 0.6 * r), (cx + k * 0.4 * r, cy + 0.98 * r)]) for k in (-1, 1))
        return U(*parts), lines
    nx, ny = uy, -ux
    if ny > 0:
        nx, ny = -nx, -ny                               # n points away from the sole
    L = lambda a, b: (lx + (ux * a + nx * b) * r, ly + (uy * a + ny * b) * r)
    parts = [tube([L(0, 0.15), L(0.9, -0.1)], [r, r * 0.95], n=3),
             poly(_ell_pts(L(1.05, -0.2), 1.25 * r, 0.78 * r, math.degrees(math.atan2(uy, ux)), 28)),
             ell(*L(1.55, 0.12), 0.56 * r, 0.56 * r), ell(*L(2.08, -0.18), 0.55 * r, 0.52 * r)]
    lines = _d([L(1.85, 0.55), L(1.7, 0.05)]) + " " + _d([L(2.35, 0.15), L(2.15, -0.25)])
    return U(*parts), lines


def polyline_at(pts, s):
    """Point and unit direction at arc length s along a polyline (clamped)."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0) or 1e-9
        if s <= ln:
            return (x0 + (x1 - x0) * s / ln, y0 + (y1 - y0) * s / ln), ((x1 - x0) / ln, (y1 - y0) / ln)
        s -= ln
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ln = math.hypot(x1 - x0, y1 - y0) or 1e-9
    return (x1, y1), ((x1 - x0) / ln, (y1 - y0) / ln)


def leg(*joints, w=(4.2, 3.0, 2.6), paw=None, far=False, lift=None, tucked=False, sock=None, root=None, stand=False):
    """A leg through the joints (shoulder/hip, elbow/knee, wrist/hock): one smooth tapering
    limb from a strong root, and a foot. A foot on the ground points toward `paw` (only its
    x, y are used); a raised paw droops at the wrist, the way a relaxed paw hangs."""
    ws = [x * LEG_K for x in list(w) + [w[-1]] * (len(joints) - len(w))]
    rec = dict(kind="leg", joints=joints, ws=list(ws), far=far, tucked=tucked, sock=sock, root=root, stand=stand)
    REC.append(rec)
    ws[0] *= 1.25
    x0, y0 = joints[0]
    ROLE[0] = "farleg" if far else "leg"
    parts = [ell(x0, y0, ws[0] * 1.2, ws[0] * 1.2), tube(list(joints), ws, n=10)]
    ROLE[0] = "body"
    if paw:
        (lx, ly), r = joints[-1], ws[-1]
        (px, py) = joints[-2]
        if lift:                                       # a paw held up (high five): pads forward
            dx, dy = lift
        elif ly > 96 or abs(paw[1] - ly) < 6:          # standing (or lying on a shelf): the foot points toward `paw`
            dx, dy = paw[0] - lx, paw[1] - ly
        else:                                          # raised: droop 55 degrees toward the ground
            dx, dy = lx - px, ly - py
            ln = math.hypot(dx, dy) or 1
            dx, dy = dx / ln, dy / ln
            a = math.radians(55) * (1 if dx >= 0 else -1)
            dx, dy = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
            if dy < 0:
                dx, dy = -dx * 0 + dx, -dy * 0.2 + 0.6
        ln = math.hypot(dx, dy) or 1
        ux, uy = dx / ln, dy / ln
        ROLE[0] = "farleg" if far else "leg"
        foot, toes = paw_shape(lx, ly, ux, uy, r)
        rec["foot"] = foot
        ROLE[0] = "body"
        parts.append(foot)
        rec["toes"] = toes
        rec["tip"] = (lx + ux * r * 2.6, ly + uy * r * 2.6)
    rec["path"] = U(*parts)
    rec["limb"] = U(*parts[1:])      # without the shoulder/thigh mass: its edge is what shows on the body
    return rec["path"]


def tail(pts, k=1.0, behind=False, rings=True):
    """A tail along pts. behind: it passes behind the body (its outline is not drawn over it)."""
    REC.append(dict(kind="tail", pts=pts, k=k, behind=behind, rings=rings))
    n = len(pts)
    if ANIMAL == "fox":   # bushy: thin root, fat middle, pointed tip
        ws = [k * (2.5 + 6.5 * math.sin(math.pi * min(0.95, i / (n - 1)) ) ** 0.7) for i in range(n)]
        ws[-1] = k * 1.2
    else:                 # cat: long, even, round tip
        ws = [k * (2.8 - 0.5 * i / (n - 1)) for i in range(n)]
    ROLE[0] = "tail"
    p = tube(pts, ws)
    ROLE[0] = "body"
    REC[-2]["path"] = p
    return p


class Prop:
    """Scenery (scratching post, tree, rocks, shelf): its own fill, outline and texture lines,
    plus an optional shade shape, so it never reads as part of an animal."""
    def __init__(self, path, lines="", fill="#e3d2b4", stroke="#6b5a45", line_col="#9c8463", shade=None, shade_col=None):
        self.path, self.lines, self.fill, self.stroke, self.line_col = path, lines, fill, stroke, line_col
        self.shade, self.shade_col = shade, shade_col


BARK = dict(fill="#8d6b4c", stroke="#3f2e20", line_col="#5f4632", shade_col="#6e5139")


def tree(x, top, bottom=104, w=5.5):
    """The fox's prop: a sawn-off tree trunk, slightly tapering and leaning, with bark furrows,
    a knot, growth rings on the cut top and roots flaring into the ground."""
    L = lambda k, y: x + k * w * (1 + 0.12 * (y - top) / (bottom - top)) + 0.8 * math.sin((y - top) / 9)
    ys = [top + (bottom - 9 - top) * k / 8 for k in range(9)]
    left = [(L(-1, y), y) for y in ys]
    right = [(L(1, y), y) for y in ys][::-1]
    trunk = poly([(L(-1, top), top)] + left + [(x - w * 2.0, bottom - 3), (x - w * 2.7, bottom), (x - w * 0.6, bottom - 1.5),
                                               (x + w * 0.9, bottom), (x + w * 2.6, bottom), (x + w * 1.9, bottom - 4)] + right)
    cap = ell(x, top, w, w * 0.42)
    bark = []
    for dx, k in ((-0.55, 3), (0.05, 11), (0.6, 1)):
        pts = [(L(dx, y) + 0.7 * math.sin(y / 4 + k), y) for y in [top + 5 + k + q * 6 for q in range(int((bottom - top - 16 - k) / 6))]]
        if len(pts) > 1:
            bark.append(_d(pts))
    knot = f"M{x + w * 0.2},{top + (bottom - top) * 0.45} a1.6,2.4 0 1,0 0.1,0"
    rings = (f"M{x - w * 0.6},{top} A{w * 0.6},{w * 0.25} 0 1,0 {x + w * 0.6},{top} A{w * 0.6},{w * 0.25} 0 1,0 {x - w * 0.6},{top} "
             f"M{x - w * 0.25},{top} A{w * 0.25},{w * 0.1} 0 1,0 {x + w * 0.25},{top} A{w * 0.25},{w * 0.1} 0 1,0 {x - w * 0.25},{top}")
    shade = poly([(L(0.45, y), y) for y in ys] + [(L(1, y), y) for y in ys][::-1])
    return Prop(U(trunk, cap), " ".join(bark + [knot, rings]), shade=shade, **BARK)


def branch(x0, x1, y, h=4):
    """A thick branch, slightly bowed, with bark lines, a broken stub and a twig with a leaf."""
    th = lambda k: 1.35 - 0.45 * k / 8      # thicker at the tree end (x0)
    top = [(x0 + (x1 - x0) * k / 8, y - h * 0.6 * th(k) - 0.9 * math.sin(math.pi * k / 8)) for k in range(9)]
    bot = [(x0 + (x1 - x0) * k / 8, y + h * 0.6 * th(k) - 0.6 * math.sin(math.pi * k / 8)) for k in range(9)][::-1]
    b = poly(top + [(x1 + 1.5, y)] + bot + [(x0 - 1, y + 0.3)])
    twig = poly([(x1 - 12, y - h * 0.4), (x1 - 6, y - h * 2.0), (x1 - 4.6, y - h * 1.8), (x1 - 9, y - h * 0.4)])
    leaf = ell(x1 - 4.5, y - h * 2.4, 2.6, 1.2, -40)
    lines = f"M{x0 + 3},{y + 0.2} Q{(x0 + x1) / 2},{y - 0.8} {x1 - 8},{y + 0.4}"
    return Prop(U(b, twig, leaf), lines, shade=poly(bot + [(x0, y + 0.8), (x1, y + 0.6)]), **BARK)


STONE = dict(fill="#aaa59a", stroke="#4a4640", line_col="#6f6a62", shade_col="#8d887e")


def _stone(cx, cy, rx, ry, seed, n=9):
    jit = [0.08, -0.06, 0.1, -0.1, 0.04, -0.08, 0.09, -0.03, 0.06, -0.07, 0.02]
    return [(cx + rx * (1 + jit[(k + seed) % 11]) * math.cos(2 * math.pi * (k + 0.3 * seed) / n),
             cy + ry * (1 + jit[(k * 3 + seed) % 11]) * math.sin(2 * math.pi * (k + 0.3 * seed) / n)) for k in range(n)]


def rocks(x, top, ledge_y=None, ledge_x1=None, bottom=104, w=9, ledges=None):
    """The fox's place: one craggy rock outcrop -- a single irregular mass, wider at the foot, with
    slanting strata cracks -- and an optional flat slab ledge casting a shadow."""
    h = bottom - top
    jl = [0.0, -1.4, 0.6, -0.8, 1.2, -0.4, -1.6, 0.8, -0.6, 0.0]
    n = len(jl) - 1
    wid = lambda k: w * (0.82 + 0.5 * (k / n) ** 1.6)
    left = [(x - wid(k) + jl[k], top + 5 + (h - 5) * k / n) for k in range(n + 1)]
    right = [(x + wid(k) - jl[(k + 4) % (n + 1)] * 0.8, top + 4 + (h - 4) * k / n) for k in range(n + 1)]
    crest = [(x - w * 0.75, top + 2.5), (x - w * 0.3, top - 0.5), (x + w * 0.15, top + 1.2), (x + w * 0.6, top - 0.2), (x + w * 0.85, top + 3)]
    left[-1] = (left[-1][0] - 2, bottom)
    right[-1] = (right[-1][0] + 2, bottom)
    mass = poly([left[0]] + crest + right + left[::-1])
    lines, shade = [], []
    for k, frac in enumerate((0.22, 0.46, 0.7, 0.88)):   # slanting strata cracks, part way across
        y = top + h * frac
        tilt = 2.2 if k % 2 else -1.8
        lines.append(f"M{x - w * 0.9},{y - tilt} L{x - w * 0.1},{y + 0.4} L{x + w * 0.5},{y + tilt * 0.6}")
        lines.append(f"M{x + w * (0.1 if k % 2 else -0.4)},{y + 1} L{x + w * (0.25 if k % 2 else -0.3)},{y + h * 0.1}")
    shade.append(poly([(x + w * 0.35, top + 1), (x + w * 2, top + 1), (x + w * 2.5, bottom), (x + w * 0.5, bottom)]))
    ledges = list(ledges or []) + ([(ledge_y, ledge_x1)] if ledge_y is not None else [])
    for ledge_y, ledge_x1 in ledges:
        L_ = ledge_x1 - x
        slab = [(x - w * 0.6, ledge_y - 1), (x + 0.25 * L_, ledge_y - 3.2), (x + 0.55 * L_, ledge_y - 1.6), (x + 0.8 * L_, ledge_y - 2.6),
                (ledge_x1 - 1.5, ledge_y - 0.4), (ledge_x1 + 0.5, ledge_y + 3), (ledge_x1 - 2.5, ledge_y + 6.5),
                (x + 0.7 * L_, ledge_y + 8.6), (x + 0.4 * L_, ledge_y + 7.4), (x + 6, ledge_y + 10), (x - w * 0.6, ledge_y + 7.5)]
        mass = U(mass, poly(slab))
        lines.append(f"M{x + w},{ledge_y + 3.6} L{ledge_x1 - 6},{ledge_y + 3.2}")
        shade.append(poly([(x + w - 1, ledge_y + 4.6), (ledge_x1 - 2, ledge_y + 4.4), (ledge_x1 - 3, ledge_y + 7), (x + 6, ledge_y + 7.6)]))
    return Prop(mass, " ".join(lines), shade=U(*shade), **STONE)


def ramp(x0, y0, x1, y1, w=5):
    """A diagonal prop from (x0, y0) down to (x1, y1): the cat tree's sisal-covered ramp, or for
    the fox a long slab of rock leaning against the outcrop."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    if ANIMAL == "fox":
        k = [0, 0.25, 0.5, 0.75, 1]
        jit = [0.6, -0.8, 0.9, -0.5, 0.3]
        top = [(x0 + dx * t + nx * (1.5 + jit[i]), y0 + dy * t + ny * (1.5 + jit[i])) for i, t in enumerate(k)]
        bot = [(x0 + dx * t - nx * (1.3 - jit[i] * 0.6), y0 + dy * t - ny * (1.3 - jit[i] * 0.6)) for i, t in enumerate(k)]
        p = poly(top + [(x1 + 3, y1)] + bot[::-1] + [(x0 - 1.5, y0 - 1)])
        lines = f"M{x0 + dx * 0.3},{y0 + dy * 0.3} L{x0 + dx * 0.36 + nx * 0.8},{y0 + dy * 0.36 + ny * 0.8}"
        lines += f" M{x0 + dx * 0.62},{y0 + dy * 0.62} L{x0 + dx * 0.7 - nx * 0.6},{y0 + dy * 0.7 - ny * 0.6}"
        return Prop(p, lines, shade=poly([(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 - nx * 0.2, y1 - ny * 0.2), (x0 - nx * 0.2, y0 - ny * 0.2)]), **STONE)
    p = poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])
    lines = " ".join(f"M{x0 + dx * t + nx},{y0 + dy * t + ny} L{x0 + dx * (t + 0.03) - nx},{y0 + dy * (t + 0.03) - ny}"
                     for t in [0.08 + 0.09 * q for q in range(10)])
    return Prop(p, lines, shade=poly([(x0 - nx * 0.2, y0 - ny * 0.2), (x1 - nx * 0.2, y1 - ny * 0.2), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]),
                shade_col="#cdb994")


def log(x0, y0, x1, y1, w=6.5):
    """The fox's fallen log from (x0, y0) to (x1, y1): slightly tapering toward the far end, bark
    furrows along it, a sawn end with growth rings at (x0, y0)."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    hw = lambda t: w / 2 * (1 - 0.12 * t)
    top = [(x0 + dx * t + nx * hw(t) + nx * 0.4 * math.sin(t * 9), y0 + dy * t + ny * hw(t) + ny * 0.4 * math.sin(t * 9)) for t in [k / 10 for k in range(11)]]
    bot = [(x0 + dx * t - nx * hw(t), y0 + dy * t - ny * hw(t)) for t in [k / 10 for k in range(11)]]
    body = poly(top + [(x1 + ux * 1.2, y1 + uy * 1.2)] + bot[::-1])
    end = poly(_ell_pts((x0, y0), w * 0.24, w / 2, math.degrees(math.atan2(uy, ux)), 20))
    lines = " ".join(_d([(x0 + dx * t + nx * hw(t) * o, y0 + dy * t + ny * hw(t) * o) for t in [a + k * 0.08 for k in range(4)]])
                     for o, a in ((0.4, 0.15), (-0.3, 0.45), (0.1, 0.7)))
    rings = f"M{x0 + nx * w * 0.25},{y0 + ny * w * 0.25} L{x0 - nx * w * 0.25},{y0 - ny * w * 0.25}"
    shade = poly(bot + [(x1 - nx * hw(1) * 0.2, y1 - ny * hw(1) * 0.2), (x0 - nx * hw(0) * 0.2, y0 - ny * hw(0) * 0.2)])
    p = Prop(U(body, end), lines + " " + rings, shade=shade, **BARK)
    return p


def post_for(x, top, bottom=104):
    return tree(x, top, bottom) if ANIMAL == "fox" else post(x, top, bottom)


def shelf_for(x0, x1, y):
    return branch(x0, x1, y) if ANIMAL == "fox" else plank(x0, x1, y)


def post(x, top, bottom=104, w=4.5):
    """The cat's scratching post: a sisal-wound column with a rounded top on a low base."""
    body = U(poly([(x - w, top + 2), (x + w, top + 2), (x + w, bottom - 2), (x - w, bottom - 2)]),
             ell(x, top + 2, w, 2.2), ell(x, bottom - 1.8, w * 2.3, 2.4))
    rope = " ".join(f"M{x - w + 0.3},{y + 1.6} Q{x},{y + 0.6} {x + w - 0.3},{y - 1.6}" for y in range(int(top) + 7, int(bottom) - 5, 4))
    rope += f" M{x - w},{top + 2.4} Q{x},{top + 4.6} {x + w},{top + 2.4}"
    shade = poly([(x + w * 0.4, top + 3), (x + w, top + 3), (x + w, bottom - 3), (x + w * 0.4, bottom - 3)])
    return Prop(body, rope, shade=shade, shade_col="#cdb994")


def plank(x0, x1, y, h=4, brackets=False):
    """A wooden shelf board, front edge shaded, with grain lines; brackets: on two wall brackets."""
    b = []
    if brackets:   # two small wall brackets under the board
        for bx in (x0 + 9, x1 - 9):
            b.append(poly([(bx - 2.2, y + h), (bx + 2.2, y + h), (bx + 1, y + h + 6), (bx - 1, y + h + 6)]))
    return Prop(U(poly([(x0, y), (x1, y), (x1, y + h), (x0, y + h)]), *b),
                f"M{x0 + 3},{y + h * 0.45} Q{(x0 + x1) / 2},{y + h * 0.3} {x1 - 3},{y + h * 0.5}",
                shade=poly([(x0, y + h * 0.6), (x1, y + h * 0.6), (x1, y + h), (x0, y + h)]), shade_col="#cbb690")


def loaf(cx, cy, w, h, facing=1, sleep=False):
    """Curled up like a loaf, side on: round body, head up at the front, front paws tucked under
    the chin, the tail wrapped along the bottom and round the front."""
    f = facing
    hx = cx + f * (w * 0.4)
    fox = ANIMAL == "fox"
    paws = [leg((hx - f * 3, cy + h * 0.22), (hx + f * 1, cy + h * 0.42), w=(3.4, 2.7), paw=(hx + f * 10, cy + h * 0.5))]
    return animal(body_ell(cx, cy, w / 2, h / 2), *paws,
                  head(hx, cy - h * 0.2, min(8, h * 0.4), f, tilt=-f * 6 if f < 0 else f * 6, sleep=sleep, bib=False),
                  tail([(cx - f * w * 0.46, cy + h * 0.18), (cx - f * w * 0.3, cy + h * 0.5), (cx + f * w * 0.05, cy + h * 0.56),
                        (cx + f * w * 0.32, cy + h * 0.52), (cx + f * w * 0.52, cy + h * 0.36)], 1.0 if fox else 0.75, rings=False))


LETTERS = {}


def letter(ch):
    def deco(fn):
        LETTERS[ch] = fn
        return fn
    return deco


def _mirror_path(p, axis=50):
    from fontTools.pens.transformPen import TransformPen
    out = P()
    p.draw(TransformPen(out.getPen(), (-1, 0, 0, 1, 2 * axis, 0)))
    out.simplify(fix_winding=True)
    return out


class Animal:
    """One animal of a letter: its silhouette and the parts it was built from (in its own,
    unmirrored coordinates; `flip` mirrors the whole animal about x=50 when drawn)."""
    def __init__(self, base, recs, flip=False, dx=0.0):
        self.base, self.recs, self.flip, self.dx = base, recs, flip, dx
        self.path = _shift(_mirror_path(base), dx, 0) if flip else base


def place(a, k, ox, oy, tx, ty, deg=0.0):
    """Draw animal `a` scaled by k and turned by deg (clockwise) about (ox, oy), moved to (tx, ty)
    (a young animal, perched; an animal diving)."""
    from fontTools.pens.transformPen import TransformPen
    out = P()
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = (k * c, k * s_, -k * s_, k * c)
    m = m + (tx - (m[0] * ox + m[2] * oy), ty - (m[1] * ox + m[3] * oy))
    a.base.draw(TransformPen(out.getPen(), m))
    b = Animal(a.base, a.recs, a.flip, a.dx)
    b.path, b.scale, b.matrix = out, (k, ox, oy, tx, ty), m
    return b


_CLAIMED = [0]


def animal(*parts):
    """Group the parts drawn since the previous animal into one Animal."""
    recs = REC[_CLAIMED[0]:]
    _CLAIMED[0] = len(REC)
    return Animal(U(*parts), recs)


def mirror(a, axis=50, dx=0.0):
    """Mirror an animal (or a plain path) left-right about x=axis, then shift it by dx."""
    if isinstance(a, Animal):
        return Animal(a.base, a.recs, not a.flip, dx)
    return _mirror_path(a, axis)


def body_ell(cx, cy, rx, ry, rot=0, stripes=True, centre=-90, thigh=None, edge=None):
    """An oval body mass (haunch, curled body); recorded so markings can follow it. Tabby
    stripes run in from the outline around the angle `centre` (-90 = the top)."""
    p = ell(cx, cy, rx, ry, rot)
    REC.append(dict(kind="blob", cx=cx, cy=cy, rx=rx, ry=ry, rot=rot, stripes=stripes, centre=centre, path=p, thigh=thigh, edge=edge))
    return p


def sitter(hx, hy, f=1, r=8, tilt=0, paw=None, far=True, hind=True, chest=1.0, lift=None, lean=0.0, front=None,
           sleep=False, haunch=1.0, arm=1.0, reach=0.0, look=None, whiskers=True, elbow=None, arm_far=False):
    """Parts of an animal sitting side-on, facing f (1 = right), head centre (hx, hy), built the
    way an illustrator layers it (back to front): far foreleg; neck and back sloping down to a
    big round haunch sitting on the ground (its front edge drawn over the belly as the thigh);
    the hind foot flat along the floor in front of it; a deep chest under the head; the near
    foreleg coming out of the chest as its own shape (outlined from the elbow down) and standing
    in front. paw=(x, y) raises the near front paw to that point instead (elbow bent, the paw
    drooping; lift=(dx, dy) holds it up). lean > 0 leans the body forward (the haunch moves
    back by lean per unit of height); front=(x, y) puts the near front paw there (reaching
    forward). Feet on the ground (y 104)."""
    def Q(dx, dy):
        y = 42 + dy
        return (hx - f * reach + f * dx - f * lean * (y - hy), y)
    hk = haunch
    hr = 14 * hk
    hcx, hcy = Q(-13 - 3 * (hk - 1), 62 - hr)[0], 104 - hr
    gx = lambda dx: Q(dx, 62)[0]
    parts = []
    if far and not paw:
        parts.append(leg(Q(-0.5, 24), Q(1, 37), Q(2, 58.5), w=(3.6, 3.3, 2.7), paw=(gx(12), 104), far=True, stand=True))
    if look:   # looking back over its shoulder: the head turned round above the back
        parts.append(tube([(look[0] + f * 3, look[1] + 5), Q(-4, 12), Q(-8, 28), (hcx + f * 1, hcy - hr * 0.45)], [6.8, 8.8, 9.5, 10.5]))
        parts.append(tube([(look[0] + f * 1, look[1] + 4), Q(1, 10), Q(2, 16)], [6.8, 8, 9]))
    else:
        parts.append(tube([(hx - f * 3.5, hy + 4), Q(-3, 14), Q(-8, 28), (hcx + f * 1, hcy - hr * 0.45)], [6.8, 8.5, 9.5, 10.5]))
    parts.append(tube([Q(1, 27), Q(-2, 40), (hcx + f * 5, hcy + 2)], [8, 8, 9]))
    hp = body_ell(hcx, hcy, hr, hr * 0.98, -12 * f, centre=-90 - 45 * f, edge=(-80, 88) if f > 0 else (92, 260))
    parts.append(hp)
    if hind:
        parts.append(leg((hcx + f * 2, 99.5), Q(-1, 59.8), w=(4.6, 3.2), paw=(gx(9), 104)))
    ch = body_ell(*Q(3, 18), 9.6 * chest, 12, -14 * f, stripes=False)
    parts.append(ch)
    sh = Q(2.5, 20)
    if paw and far:   # the supporting foreleg, standing in front of the chest
        parts.append(leg(Q(2, 21), Q(4, 35), Q(5, 58.5), w=(4.4, 3.7, 2.9), paw=(gx(16), 104), root=ch, stand=True))
    if paw:
        px, py = paw
        if elbow:  # reaching up: elbow given relative to the shoulder (dx along f, dy)
            ex, ey = sh[0] + f * elbow[0], sh[1] + elbow[1]
        elif lift:   # held up level: the elbow only just below the line
            ex, ey = sh[0] + (px - sh[0]) * 0.5, max(sh[1], py) + 1.5
        else:      # batting: the elbow bent down, the forearm rising to the paw
            ex, ey = sh[0] + (px - sh[0]) * 0.42, max(sh[1], py) + 9
        parts.append(leg(sh, (ex, ey), (px, py), w=(4.4 * arm, 3.4 * arm, 2.9 * arm), paw=(px, py), lift=lift and (f * lift[0], lift[1]),
                         root=None if arm_far else ch, far=arm_far))
    elif front:
        fx, fy = front
        parts.append(leg(sh, (sh[0] + (fx - sh[0]) * 0.42 - f * 1.5, sh[1] + (fy - sh[1]) * 0.55), (fx, fy), w=(4.6, 3.6, 2.9),
                         paw=(fx + f * 9, 104), root=ch))
    else:
        parts.append(leg(Q(3, 21), Q(5, 35), Q(6, 58.5), w=(4.6, 3.9, 3.0), paw=(gx(17), 104), root=ch, stand=True))
    if look:
        parts.append(head(look[0], look[1], r, look[2], tilt=look[3], sleep=sleep, whiskers=whiskers))
    else:
        parts.append(head(hx, hy, r, f, tilt=tilt, sleep=sleep, whiskers=whiskers))
    return parts


def lier(hx, hy, f=1, length=40, g=104, r=8, tilt=0, sploot=False, sleep=False, paw=None, hind=True, far=True):
    """Parts of an animal lying down like a sphinx, facing f, head raised at (hx, hy), the
    ground (or shelf top) at y = g: chest, long back, haunch at the rear, forearms flat along the
    ground, the hind foot tucked forward. sploot: hind legs stretched straight out behind.
    paw=(x, y) lifts the near front paw to that point (batting at something)."""
    X = lambda dx: hx + f * dx
    parts = [head(hx, hy, r, f, tilt=tilt, sleep=sleep, bib=False),
             tube([(hx - f * 1.5, hy + 5), (X(-3), g - 12)], [6.5, 7.5]),
             body_ell(X(-3), g - 9, 8, 8.5, stripes=False),
             tube([(X(-3), g - 11), (X(-14), g - 11.5), (X(-26), g - 11), (X(-length + 6), g - 10)], [8, 7.5, 7.5, 9])]
    if sploot:
        parts.append(body_ell(X(-length + 7), g - 8.5, 10, 8.5, centre=-90))
        parts.append(leg((X(-length + 4), g - 7), (X(-length - 8), g - 5), (X(-length - 20), g - 4), w=(5, 3.4, 2.8),
                         paw=(X(-length - 30), g - 2)))
    else:
        parts.append(body_ell(X(-length + 8), g - 10, 11, 9.5, centre=-90 - 35 * f, thigh=-20 if f > 0 else -160))
        if hind:
            parts.append(leg((X(-length + 9), g - 6), (X(-length + 17), g - 3.4), w=(4.5, 3.1), paw=(X(-length + 28), g)))
    if far:
        parts.append(leg((X(-6), g - 9), (X(-3), g - 3.4), w=(3.8, 2.9), paw=(X(9), g), far=True, sock=0.92))
    if paw:
        px, py = paw
        parts.append(leg((X(-2), g - 10), (X(3), g - 8), (px, py), w=(4, 3.1, 2.8), paw=(px, py)))
    else:
        parts.append(leg((X(-2), g - 9), (X(2), g - 3.4), w=(4.2, 3.0), paw=(X(14), g), sock=0.92))
    return parts


def rearer(hx, hy, f=1, r=8, tilt=0, g=104, far=True, stretch=0, whiskers=True):
    """Parts of an animal up on its hind legs, leaning toward f: chest under the raised head,
    back down to the haunch, hind legs bent (knee forward, hock back, foot flat). Front legs and
    tail are the caller's (they make the letter)."""
    X0 = lambda dx, y: (hx + f * dx, y)
    X = lambda dx, y: (hx + f * (dx - stretch * (y - hy) / (g - hy)), y)   # stretch pulls the lower body back
    hip = X(-11, g - 20)
    parts = [head(hx, hy, r, f, tilt=tilt, whiskers=whiskers),
             tube([(hx - f * 2, hy + 5), X(-3, hy + 16), X(-8, (hy + 16 + g - 20) / 2), hip], [6.5, 8.5, 7.8, 9.5]),
             body_ell(*X(-2.5, hy + 17), 7.5, 9, stripes=False),
             body_ell(*X(-12, g - 17), 10, 11, 20 * f, centre=-90 - 40 * f, thigh=-20 if f > 0 else -160)]
    if far:
        parts.append(leg(X(-9, g - 16), X(-3, g - 10), X(-8, g - 3.5), w=(4.6, 3.4, 2.9), paw=X(3, g), far=True, sock=0.8))
    parts.append(leg(X(-12, g - 15), X(-5, g - 9), X(-13, g - 3.5), w=(5, 3.6, 3), paw=X(-1, g), sock=0.8))
    return parts, X0


def front_sitter(hx, hy, r=8.5, g=104, tail_side=1):
    """Parts of an animal sitting up straight, seen from the front: chest, front legs side by
    side, haunches bulging out at the bottom, hind paws at the sides, tail round the front paws."""
    parts = [head(hx, hy, r, view="front"),
             tube([(hx, hy + 6), (hx, hy + 18), (hx, g - 24), (hx, g - 12)], [6.5, 9, 9.5, 10]),
             body_ell(hx, hy + 18, 8.5, 9.5, stripes=False)]
    for s in (-1, 1):
        parts.append(body_ell(hx + s * 7.5, g - 10, 8, 9.5, -s * 10, centre=-90 + s * 40))
        parts.append(leg((hx + s * 10.5, g - 6), (hx + s * 12, g - 3.4), w=(4.2, 3.1), paw=(hx + s * 12, g + 6)))
    for s in (-1, 1):
        parts.append(leg((hx + s * 4, hy + 22), (hx + s * 4.3, hy + 40), (hx + s * 4.3, g - 4), w=(3.8, 3.0, 2.8), paw=(hx + s * 4.3, g + 6)))
    t = tail_side
    parts.append(tail([(hx + t * 15, g - 6), (hx + t * 10, g + 0.5), (hx - t * 2, g + 1.5), (hx - t * 12, g - 1), (hx - t * 15, g - 6)],
                      0.75 if ANIMAL == "fox" else 0.8))
    return parts


def curled(cx, cy, rx, ry, a_head, a_hip, a_tail, r=8.5, tail_k=None, flick=None, legs=None, head_tilt=None, sleep=True,
           head_facing=None, tail_pts=None, paws=True, bulk=1.0):
    """Parts of an animal curled up asleep, seen from the side, its spine along an oval
    (centre cx, cy; radii rx, ry; angles in degrees, 0 = right, 90 = down): hips at a_hip,
    head at a_head, the tail carrying on round from the hips to a_tail (then to `flick`).
    Deep chest near the head, waist, big haunch; front and hind paws tucked into the middle."""
    def at(a, d=0.0):
        t = math.radians(a)
        return (cx + (rx + d) * math.cos(t), cy + (ry + d) * math.sin(t))
    n = 6
    angs = [a_hip + (a_head - a_hip) * k / n for k in range(n + 1)]
    sweep = 1 if a_head > a_hip else -1
    spine = [at(a) for a in angs]
    ws = [w * bulk for w in (12, 10.5, 8.8, 8.6, 10, 10.5, 8.5)]
    hipc = at(a_hip, 0.5)
    spine_t = tube(spine, ws)
    # the haunch: a big round mass; its edge shows as the thigh line where it lies over the belly
    fwd = a_hip + sweep * 90          # the direction the spine leaves the hip (toward the head), in degrees
    hp = body_ell(*hipc, 15.5 * bulk, 14.5 * bulk, a_hip + 90, centre=a_hip - 180, edge=(fwd - 75, fwd + 75) if sweep > 0 else (fwd - 75, fwd + 75))
    parts = [spine_t, hp, body_ell(*at(angs[5], 0.5), 11.5 * bulk, 11 * bulk, stripes=False)]
    if paws and ANIMAL == "cat":   # the hind foot folded forward along the belly (the fox's brush covers it)
        k0, k1 = at(a_hip + sweep * 12, -9), at(a_hip + sweep * 30, -10.5)
        parts.append(leg(at(a_hip + sweep * 4, -4), k0, k1, w=(4.6, 3.6, 3.0), paw=at(a_hip + sweep * 48, -11),
                         lift=(k1[0] - k0[0], k1[1] - k0[1]), root=hp))
    # head: just past the end of the spine, muzzle along the curve
    ha = a_head + sweep * 9
    hx, hy = at(ha, -1.5)
    t = math.radians(ha)
    tx, ty = -math.sin(t) * sweep * rx, math.cos(t) * sweep * ry
    f = 1 if tx >= 0 else -1
    tilt = math.degrees(math.atan2(ty, tx)) if f > 0 else math.degrees(math.atan2(-ty, -tx))
    tilt = max(-55, min(55, tilt)) if head_tilt is None else head_tilt
    f = head_facing or f
    if paws:
        s0, s1 = at(a_head - sweep * 36, -4), at(a_head - sweep * 22, -12)
        parts.append(leg(s0, s1, at(a_head - sweep * 6, -15), w=(3.8, 3.2, 2.8), paw=at(a_head + sweep * 10, -16),
                         lift=(s1[0] - s0[0], s1[1] - s0[1]), root=parts[2]))
    parts.append(head(hx, hy, r, f, tilt=tilt, sleep=sleep, bib=False, outline=True))
    if legs is None:
        legs = False
    if legs:   # legs folded flat against the body, inside its outline (no bumps into the counter)
        sa = a_head - sweep * 28
        parts.append(leg(at(sa, -1), at(sa - sweep * 10, -3.5), at(sa - sweep * 24, -3.5), w=(3.2, 2.6, 2.4), tucked=True,
                         paw=at(sa - sweep * 40, -3.5), lift=(lambda p, q: (q[0] - p[0], q[1] - p[1]))(at(sa - sweep * 24, -3.5), at(sa - sweep * 34, -3.5))))
        parts.append(leg(at(a_hip, 0), at(a_hip + sweep * 14, -3), at(a_hip + sweep * 26, -3), w=(4.4, 3.0, 2.6), tucked=True,
                         paw=at(a_hip + sweep * 50, -3), lift=(lambda p, q: (q[0] - p[0], q[1] - p[1]))(at(a_hip + sweep * 26, -3), at(a_hip + sweep * 36, -3))))
    if tail_pts:
        parts.append(tail([at(a_hip)] + tail_pts, tail_k or (1.3 if ANIMAL == "fox" else 0.95)))
    if a_tail is not None:
        ta = [a_hip - sweep * (a_hip - a_tail) * 0 + (a_tail - a_hip) * k / 4 for k in range(5)]
        tp = [at(a, 0.5 if ANIMAL == "fox" else 1) for a in ta]
        if flick:
            tp.append(flick)
        parts.append(tail(tp, tail_k or (1.3 if ANIMAL == "fox" else 0.95)))
    return parts


def side_curl(cx, cy, rx, ry, a_hip, a_head, r=8.5, tail_pts=None, tail_k=None, head_tilt=None, sleep=True,
              hind=(1.0, 1.0), head_d=-1.0, ws=None, k=1.0, leg_dy=0.0, fore=True, kick=None, legs=True):
    """Lying curled on its side ON the ground (side view): the haunch rests on the floor at a_hip
    (degrees on the oval, 0 = right, 90 = down), the back arcs round to the shoulders and the head at
    a_head (angles increase from hip to head); the hind legs lie stretched along the floor toward the
    belly side (the lower stroke), the forelegs fold in under the chin, the tail lies along the floor."""
    def at(a, d=0.0):
        t = math.radians(a)
        return (cx + (rx + d) * math.cos(t), cy + (ry + d) * math.sin(t))
    n = 6
    angs = [a_hip + (a_head - a_hip) * k / n for k in range(n + 1)]
    if ANIMAL == "fox":   # slimmer build than the cat's; the brush must not swallow the legs
        k *= 0.86
    ws = [w * k for w in (ws or [17, 14, 12, 12, 13.5, 14.5, 10])]
    parts = []
    hx0, hy0 = at(a_hip, 1)
    hy0l = hy0 + leg_dy
    # far hind leg (behind, a little higher), then the spine, haunch, near hind leg along the floor
    if legs:
        parts.append(leg((hx0 + 6, hy0l - 4), (hx0 + 18 * hind[0], hy0l - 2), (hx0 + 30 * hind[0], hy0l + 1), w=(4.8, 3.4, 2.8),
                     paw=(hx0 + 40 * hind[0], hy0l + 1), far=True, lift=(1, 0.1)))
    parts.append(tube([at(a) for a in angs], ws))
    hp = body_ell(hx0, hy0, 17 * k, 15 * k, a_hip - 90, centre=a_hip + 120, edge=(a_hip - 160, a_hip - 20))
    parts.append(hp)
    if not legs:
        pass
    elif kick:   # the near hind leg stretched out of the curl to (x, y)
        kx, ky = kick
        parts.append(leg((hx0 + 5, hy0l + 4), (hx0 + (kx - hx0) * 0.4, hy0l + 6), (kx - 8, ky - 2.5), w=(5.4, 3.7, 3.0),
                         paw=(kx, ky), root=hp, lift=(1, 0.35)))
    else:
        parts.append(leg((hx0 + 5, hy0l + 4), (hx0 + 18 * hind[1], hy0l + 8), (hx0 + 31 * hind[1], hy0l + 11), w=(5.4, 3.7, 3.0),
                         paw=(hx0 + 42 * hind[1], hy0l + 12), root=hp, lift=(1, 0.1)))
    ch = body_ell(*at(angs[5], 0.5), 11.5 * k, 11 * k, stripes=False)
    parts.append(ch)
    # forelegs folded in under the chin
    s0, s1 = at(angs[5], -5), at(angs[6] + 4, -14)
    if fore and ANIMAL != "fox":
        parts.append(leg(s0, s1, at(a_head + 16, -17), w=(3.9, 3.2, 2.8), paw=at(a_head + 30, -17), lift=(s1[0] - s0[0], s1[1] - s0[1]), root=ch))
    ha = a_head + 9
    hx, hy = at(ha, head_d)
    t = math.radians(ha)
    tx, ty = -math.sin(t) * rx, math.cos(t) * ry
    tilt = math.degrees(math.atan2(ty, tx)) if tx >= 0 else math.degrees(math.atan2(-ty, -tx))
    tilt = max(-55, min(55, tilt)) if head_tilt is None else head_tilt
    if tail_pts:
        parts.append(tail([(hx0 - 4, hy0 + 4)] + tail_pts, tail_k or (1.12 if ANIMAL == "fox" else 1.0)))
    parts.append(head(hx, hy, r, 1 if tx >= 0 else -1, tilt=tilt, sleep=sleep, bib=False, outline=True))
    return parts


def curled_top(cx, cy, rx, ry, a_head, a_hip, a_tail=None, r=8.5, tail_pts=None, tail_k=None, gap=0):
    """Curled up asleep, seen from ABOVE (how a sleeping cat or fox makes a ring): the back is the
    outer edge of the ring, shoulders and hips a little wider than the waist, the head tucked at the
    end with its ears toward the shoulders and the nose along the curl, front paws tucked under the
    chin and a hind foot folded forward inside the ring, the tail wrapped round the outside."""
    def at(a, d=0.0):
        t = math.radians(a)
        return (cx + (rx + d) * math.cos(t), cy + (ry + d) * math.sin(t))
    sweep = 1 if a_head > a_hip else -1
    n = 8
    angs = [a_hip + (a_head - a_hip) * k / n for k in range(n + 1)]
    fox = ANIMAL == "fox"
    ws = [10.5, 11, 9.6, 8.4, 8.2, 8.8, 9.8, 9.6, 7.6]
    parts = []
    # paws inside the ring: hind foot folded forward from the hip, front paws under the chin
    k0 = at(a_hip + sweep * 14, -7)
    parts.append(leg(at(a_hip + sweep * 4, -3), k0, at(a_hip + sweep * 34, -10), w=(4.4, 3.4, 2.8),
                     paw=at(a_hip + sweep * 50, -11), lift=(lambda p, q: (q[0] - p[0], q[1] - p[1]))(k0, at(a_hip + sweep * 34, -10))))
    for side, d in ((0, -7), (1, -11)):
        s0 = at(a_head - sweep * (30 + 6 * side), d * 0.4)
        s1 = at(a_head - sweep * (14 + 4 * side), d)
        parts.append(leg(s0, s1, w=(3.6, 2.9), paw=at(a_head + sweep * (2 - 4 * side), d - 1.5), lift=(s1[0] - s0[0], s1[1] - s0[1]),
                         far=(side == 1)))
    parts.append(tube([at(a) for a in angs], ws))
    parts.append(body_ell(*at(a_hip + sweep * 6, 0.5), 11.5, 11.5, stripes=True, centre=a_hip + sweep * 6))
    # head: crown toward the shoulders, nose along the curl
    ha = a_head + sweep * 8
    hx, hy = at(ha, -1)
    t = math.radians(ha)
    tx, ty = -math.sin(t) * sweep * rx, math.cos(t) * sweep * ry   # tangent, toward the nose
    ln = math.hypot(tx, ty)
    tx, ty = tx / ln, ty / ln
    tilt = math.degrees(math.atan2(-tx, ty))   # head "up" (ears) points back along the spine
    parts.append(head(hx, hy, r, view="front", tilt=tilt, sleep=True))
    if tail_pts is None:
        ta = [a_hip - sweep * 4 + (a_tail - a_hip + sweep * 4) * k / 6 for k in range(7)]
        tail_pts = [at(a, 7 if fox else 8) for a in ta]
    else:
        tail_pts = [at(a_hip - sweep * 4, 2)] + tail_pts
    parts.append(tail(tail_pts, tail_k or (1.35 if fox else 1.15)))
    return parts


@letter("A")
def _A():   # two sitting leaning in to each other: the left one stretches its nose up (the apex), the right
            # one nuzzles in under its chin; their paws meet lower down as the crossbar
    fox = ANIMAL == "fox"
    up = animal(*sitter(41 if fox else 42, 46, 1, 8.0, tilt=-32 if fox else -28, lean=0.3, paw=(48, 80), lift=(1, -0.3), far=False, whiskers=False),
                tail([(10, 101), (5, 95), (4, 86), (8, 79)], 0.75, behind=True))
    nuz = animal(*sitter(33 if fox else 35, 59, 1, 8.0, tilt=10, lean=0.3, paw=(48, 82), lift=(1, -0.3), far=False, whiskers=False),
                 tail([(10, 101), (17, 106), (29, 106), (36, 103)], 0.75))
    return [up, mirror(nuz, dx=0)]


@letter("B")
def _B():   # two curled up on a little cat tree (fox: a rock ledge), heads toward the post, round backs
            # making the bowls: one on the shelf, a bigger one below
    stem = [rocks(21, 37, 64, 58)] if ANIMAL == "fox" else [post_for(22, 37), shelf_for(18, 64, 64)]
    return stem + [loaf(52, 52, 32, 19, -1), loaf(55, 89, 42, 25, -1, sleep=True)]


@letter("D")
def _D():   # sitting facing its post (fox: a tree), the round back making the bowl, tail round the bottom
    hx = 41 if ANIMAL == "fox" else 33
    cat = animal(*sitter(hx, 42, -1, 9, tilt=4, chest=1.3, lean=0.3, far=False, haunch=1.12),
                 body_ell(hx + 15, 66, 13.5, 19, -12, centre=-30),
                 tail([(hx + 30, 100), (hx + 18, 105), (hx + 2, 105), (26, 102)], 0.85))
    return [post_for(20, 31), cat]


@letter("P")
def _P():   # asleep on the top platform of a cat tree (fox: on top of a rock outcrop), its tail hanging
            # down the right side to rest on the shelf (ledge) below: back, tail and shelf make the bowl
    if ANIMAL == "fox":   # one rock pillar, flat on top; the brush curls back to it to close the bowl
        return [rocks(21, 46, bottom=104, w=9, ledges=[(46, 64)]),
                animal(*lier(31, 34, -1, length=39, g=46, sleep=True, far=False),
                       tail([(70, 40), (77, 47), (80, 59), (75, 70), (63, 76), (44, 77), (33, 75)], 1.0))]
    stem = [post(22, 38), plank(17, 72, 46, 4.5), plank(17, 48, 74, 4.5)]
    return stem + [animal(*lier(31, 34, -1, length=39, g=46, sleep=True, far=False),
                          tail([(70, 40), (76, 46), (78, 58), (75, 68), (67, 73), (58, 73)], 1.25))]


@letter("R")
def _R():   # asleep on the top platform (fox: on top of a rock outcrop), its tail curling down the right side
            # and back along the shelf below to close the bowl; a ramp (fox: a leaning slab) is the R's leg
    if ANIMAL == "fox":   # the leg: a fallen log leaning against the rock
        return [log(84, 101, 44, 76, 7), rocks(21, 46, bottom=104, w=9, ledges=[(46, 64)]),
                animal(*lier(31, 34, -1, length=39, g=46, sleep=True, far=False),
                       tail([(70, 40), (77, 47), (80, 59), (75, 70), (63, 76), (44, 77), (33, 75)], 1.0))]
    else:
        stem = [ramp(46, 78, 86, 104, 5), post(22, 38), plank(17, 72, 46, 4.5), plank(17, 64, 74, 4.5)]
    tk = 1.05 if ANIMAL == "fox" else 1.25
    return stem + [animal(*lier(31, 34, -1, length=39, g=46, sleep=True, far=False),
                          tail([(70, 40), (76, 46), (78, 58), (75, 68), (67, 73), (58, 73)], tk))]


@letter("C")
def _C():   # curled up asleep, seen from the side: a compact body across the top (haunch and folded hind
            # foot at the top left, head resting at the top right with its paws under the chin), the tail
            # sweeping round the left and along the bottom (fox: the big brush)
    fox = ANIMAL == "fox"
    if "--oldcurl" not in sys.argv:   # (both animals) lying curled on its side on the floor: back = the C's arc, hind legs along the floor
        return animal(*side_curl(56, 72, 26 if fox else 24, 22, 132, 298, r=9, head_tilt=34, head_d=2 if fox else -1, legs=not fox,
                                 tail_pts=[(20, 104), (36, 106), (56, 106), (74, 105), (82, 100), (83, 94)]))
    return animal(*curled(52, 67, 27, 30, -45, -155, -318, head_facing=1, head_tilt=28, tail_k=1.55 if fox else 1.4))


@letter("E")
def _E():   # sitting upright with its back against its post (fox: a tree trunk), the post the E's stem: head
            # facing right at the top, a paw raised to bat (the middle bar), the tail curled forward along
            # the floor (the bottom bar)
    fox = ANIMAL == "fox"
    stem = tree(17, 37, w=6.5) if fox else post(18, 37, w=5)
    return [stem, animal(*sitter(40, 42, 1, 9.6, tilt=-4, paw=(68, 66), elbow=(13, 7), lean=0.0, haunch=0.95, arm=1.15),
                         tail([(24, 101), (40, 106), (64, 106), (82, 102)], 0.9 if fox else 1.05))]


@letter("F")
def _F():   # sitting very upright, its tail raised straight up behind its back with the tip hooked forward
            # (back and tail make the stem, the tip and the head the top bar), a paw held out (the middle bar);
            # nothing along the floor
    fox = ANIMAL == "fox"
    stem = tree(17, 37, w=6.5) if fox else post(18, 37, w=5)
    return [stem, animal(*sitter(40, 42, 1, 9.6, tilt=-6, paw=(68, 59), elbow=(14, 5), lean=0.0, haunch=0.9, arm=1.15),
                         tail([(24, 101), (33, 105.5), (45, 105.5), (52, 102)], 0.8 if fox else 0.95))]


@letter("G")
def _G():   # curled up asleep like the C, the tail tip curling in at the right to make the bar
    fox = ANIMAL == "fox"
    if "--oldcurl" not in sys.argv:   # (both animals) lying on its side like the C; the tail comes up the right side and turns in as the bar
        return animal(*side_curl(56, 72, 26 if fox else 24, 22, 132, 296, r=9, head_tilt=30, hind=(0.85, 0.85), head_d=2 if fox else -1, legs=not fox, fore=False,
                                 tail_pts=[(20, 104), (40, 106), (62, 106), (79, 101), (86, 91), (85, 82), (78, 78), (68, 77.5), (60, 78.5)], tail_k=1.0 if fox else 1.15))
    return animal(*curled(52, 70, 27, 30, -62, -160, None, head_facing=1, head_tilt=20, tail_k=1.45 if fox else 1.35,
                          tail_pts=[(25, 76), (31, 95), (50, 104), (68, 100), (79, 91), (79, 83), (69, 81), (57, 82)]))


@letter("H")
def _H():   # two sitting face to face, giving a high five, paws pressed together level at chest height
    def one(v):
        t = [(14, 100), (8, 96), (6, 86), (10, 78)] if v == 0 else [(14, 100), (22, 106), (34, 106), (40, 102)]
        return animal(*sitter(25, 43, 1, 8, tilt=-16 if v == 0 else -10, paw=(46.5, 70), lift=(1, -0.4)), tail(t, 0.7, behind=(v == 0)))
    return [one(0), mirror(one(1), dx=0)]   # two animals: separate outlines, the right one in front


@letter("I")
def _I():   # cat: sitting up straight, seen from the front, tail round its feet.
            # fox: sitting side-on (so its pointed muzzle shows), tail wrapped round its feet
    return animal(*front_sitter(50, 44))


@letter("J")
def _J():   # sitting tall facing left, its tail swept round in front and curling up
    return animal(*sitter(60, 44, -1, 9, tilt=4),
                  tail([(68, 101), (56, 106), (38, 106), (26, 100), (24, 90)], 0.9))


@letter("K")
def _K():   # a long stretch against its post (fox: a tree): rump up at the post, back sloping down to the
            # chest, forelegs stretched flat along the ground (the K's leg), tail raised up to the right (the arm)
    fox = ANIMAL == "fox"
    cat = animal(tail([(31, 55), (40, 45), (56, 39), (71, 37), (78, 41)], 1.0 if fox else 1.3, behind=True),
                 body_ell(32, 60, 10, 10.5, centre=-120, thigh=-20),
                 leg((33, 66), (36, 82), (32, 98), w=(4.6, 3.4, 3), paw=(40, 104), far=True, sock=0.8),
                 leg((31, 65), (34, 82), (29, 98), w=(5.2, 3.6, 3), paw=(37, 104), sock=0.8),
                 tube([(35, 59), (48, 72), (60, 85)], [9.5, 7.4, 8.5]),
                 body_ell(62, 89, 8.5, 8, stripes=False),
                 leg((64, 94), (73, 100.5), w=(3.6, 2.8), paw=(83, 103), far=True),
                 leg((61, 95), (70, 101), w=(3.8, 2.9), paw=(80, 104)),
                 tube([(63, 86), (68, 82)], [6.5, 6]),
                 head(71, 79, 7.8, 1, tilt=-4))
    return [post_for(20, 38), cat]


@letter("L")
def _L():   # lying down like a sphinx facing right, tail straight up behind
    return animal(tail([(34, 94), (24, 82), (20, 66), (23, 51), (30, 42), (37, 41)], (1.0 if ANIMAL == "fox" else 1.05), behind=True),
                  *lier(70, 78, 1, length=39))


def bower(rx, f=1, r=8.5, hx=None, hy=76, tilt=0, tail_pts=None, whiskers=False):
    """Parts of an animal in a play bow, facing f: rump high at x = rx with the hind legs standing
    straight under it (knee forward, hock back), the back sloping down to a chest held just above
    the ground, forearms flat along the ground, head raised in front looking ahead."""
    X = lambda dx: rx + f * dx
    fox = ANIMAL == "fox"
    parts = []
    if tail_pts:
        parts.append(tail(tail_pts, 0.85 if fox else 0.95, behind=True))
    parts.append(leg((X(3), 61), (X(8.5), 77), (X(2), 91), (X(3.5), 99.5), w=(4.6, 3.6, 3.0, 2.7), paw=(X(12), 104), far=True, sock=0.8))
    parts.append(tube([(X(0), 55), (X(14), 66), (X(25), 77), (X(30), 82)], [10.5, 8.6, 8.8, 9.5]))
    hp = body_ell(X(1), 57, 12, 12.5, 0, centre=-90 - 40 * f, edge=(-40, 100) if f > 0 else (80, 220))
    parts.append(hp)
    parts.append(leg((X(0), 63), (X(6), 78), (X(-0.5), 91), (X(1), 99.5), w=(5.4, 4.0, 3.1, 2.8), paw=(X(10), 104), sock=0.8, root=hp))
    ch = body_ell(X(31), 86, 9.5, 9, 0, stripes=False)
    parts.append(leg((X(30), 91), (X(35), 99.8), w=(4.2, 3.2), paw=(X(46), 103.5), far=True, sock=0.85))
    parts.append(ch)
    hx = X(44 if not fox else 39) if hx is None else hx
    parts.append(tube([(X(32), 84), (X(36), 80), (hx - f * 2.5, hy + 4)], [8.5, 7.4, 6.6]))
    parts.append(leg((X(33), 92), (X(38), 100.6), w=(4.4, 3.3), paw=(X(49), 104), sock=0.85, root=ch))
    parts.append(head(hx, hy, r, f, tilt=tilt, whiskers=whiskers))
    return parts


WIDTH = {"M": 150, "W": 145}


@letter("M")
def _M():   # two in a play bow facing each other (a wide letter): rumps and tails up at the outer top
            # corners, hind legs standing straight as the stems, backs sloping down to the middle, heads
            # raised, noses nearly touching in the middle
    fox = ANIMAL == "fox"
    a = animal(*bower(17, 1, 8.5, hy=72, tilt=2 if fox else -2, whiskers=not fox, tail_pts=[(17, 50), (12, 41), (14, 32), (22, 29)]))
    b = animal(*bower(17, 1, 8.5, hy=74, tilt=6 if fox else 2, whiskers=not fox, tail_pts=[(17, 50), (11, 42), (8, 33), (11, 26)]))
    return [a, mirror(b, dx=50)]   # mirrored about x = 75: separate outlines, the right one in front


@letter("N")
def _N():   # up on its hind legs with its front paws on a stump (cat: its scratching post), peering over the
            # top; tail up the right
    if ANIMAL == "fox":
        parts, X = rearer(37, 40, -1, r=7.8, tilt=-34, stretch=12)
        fox = animal(*parts,
                     leg((42, 63), (35, 68), (28, 66), w=(3.6, 2.9, 2.6), paw=(24, 66), far=True, lift=(-1, -0.1)),
                     leg((44, 62), (37, 67), (29, 64), w=(3.8, 3.0, 2.7), paw=(25, 63.5), lift=(-1, -0.1)),
                     tail([(70, 88), (77, 76), (74, 60), (78, 42)], 1.0, behind=True))
        return [tree(20, 46, w=6.5), fox]
    parts, X = rearer(40, 41, -1, r=7.5, tilt=-30, stretch=14)
    cat = animal(*parts,
                 leg((43, 62), (35, 64), (28, 61), w=(3.6, 2.9, 2.6), paw=(26, 59), far=True, lift=(-0.5, -1)),
                 leg((45, 60), (37, 60), (29, 56), w=(3.8, 3.0, 2.7), paw=(27, 54), lift=(-0.5, -1)),
                 tail([(70, 88), (77, 76), (74, 60), (78, 42)], 1.3, behind=True))
    return [post_for(20, 36), cat]


@letter("O")
def _O():   # curled into a ring: compact body across the top, nose resting on the tail at the right, the
            # tail making the rest of the ring
    fox = ANIMAL == "fox"
    if not fox:   # lying on its side like the C, the head drooping down the right side onto the curled tail
        return animal(*side_curl(51, 69, 23, 24, 132, 338, r=9, head_tilt=76, hind=(0.88, 0.92), k=0.82, leg_dy=7, fore=False,
                                 tail_pts=[(22, 105), (42, 106.5), (64, 106.5), (80, 104), (88, 96), (89, 85), (84, 76), (78, 72)]))
    return animal(*curled(50, 67, 27, 31, -60, -165, -368, tail_k=1.5 if fox else 1.4))


@letter("Q")
def _Q():   # curled like the O, but the head hangs down the right side with the chin on its paws, and the
            # tail goes round the left and the bottom and sweeps out past the ring at the bottom right
    fox = ANIMAL == "fox"
    if fox:   # the O curl (head resting on the tail, upright), the brush tip crossing out of the ring at the
              # bottom right
        return animal(*curled(50, 67, 27, 31, 4, -165, None, tail_k=1.45, head_facing=1, head_tilt=64,
                              tail_pts=[(23, 80), (30, 97), (46, 104), (62, 104), (75, 101), (86, 102), (94, 106), (98, 109)]))
    if True:   # lying on its side like the O (the tail closes the ring at the chin), one hind leg stretched
                  # out of the curl at the bottom right as the Q's tail
        return animal(*side_curl(51, 69, 23, 24, 132, 338, r=9, head_tilt=76, hind=(0.88, 0.92), k=0.82, leg_dy=7, fore=False,
                                 kick=(83, 84), tail_pts=[(26, 105), (46, 106), (62, 103), (72, 97), (84, 101), (93, 107), (99, 106)]))
    return animal(*curled(50, 66, 25, 28, 8, -165, None, head_facing=1, head_tilt=62, tail_k=1.5 if fox else 1.4,
                          tail_pts=[(23, 80), (31, 97), (48, 104), (64, 101), (78, 101), (93, 107)] if fox else
                          [(23, 80), (30, 96), (46, 102), (62, 97), (74, 92), (84, 97), (94, 105)]))


@letter("S")
def _S():   # sitting facing left but looking back over its shoulder: head at the top right, chest at the
            # left, back sloping down to the haunch at the bottom right, tail wrapped round the front paws
    fox = ANIMAL == "fox"
    return animal(*sitter(30, 52, -1, 8.4, lean=0.55, haunch=1.0, look=(54, 44, 1, 2)),
                  tail([(76, 99), (66, 103.5), (48, 104), (30, 103), (19, 98), (15, 89)], 1.1 if fox else 1.0))


@letter("T")
def _T():   # two lying back to back along a shelf on a post (fox: a log across a stump), rump to rump in the
            # middle; one tail hangs down in front of the post as the stem, the other lies curled on the shelf
    fox = ANIMAL == "fox"
    shelf = [tree(50, 59, w=6), log(1, 54, 99, 54, 9)] if fox else [post(50, 53, w=5), plank(4, 96, 51, 5.5)]
    g = 49.5 if fox else 51
    tk = 0.95 if fox else 1.25
    a = animal(*lier(15, g - 14, -1, length=32, g=g, far=False),
               tail([(46, g - 8), (50, g - 1), (50, g + 14), (49, g + 30), (51, g + 44)], tk))
    b = animal(*lier(15, g - 13, -1, length=32, g=g, far=False, sleep=True),
               tail([(46, g - 8), (40, g - 2.5), (30, g - 1.5), (22, g - 2.5), (18, g - 6)], 0.8 if fox else 1.0))
    return shelf + [b, mirror(a, dx=0.5)]


@letter("U")
def _U():   # two sitting face to face, their tails wrapped forward round their paws, meeting in the middle
    def one(v):
        k = (0.8 if v == 0 else 0.75) if ANIMAL == "fox" else 1.3
        return animal(*sitter(20, 47, 1, 8.3, tilt=-22 if v == 0 else -16, haunch=0.88, far=True),
                      tail([(11, 100), (20, 105.5), (36, 106.5), (51, 104)], k))
    return [one(0), mirror(one(1), dx=-1)]   # two animals: separate outlines, the right one in front


@letter("V")
def _V():   # sitting leaning out to the left, its tail held up to the right
    return animal(*sitter(26, 45, -1, 8.5, tilt=-10, lean=0.3),
                  tail([(51, 96), (60, 84), (67, 70), (72, 56), (78, 40)], (1.0 if ANIMAL == "fox" else 1.3), behind=True))


@letter("W")
def _W():   # two sitting back to back, leaning apart, tails up and meeting in the middle
    def one(v):
        return animal(*sitter(18, 46, -1, 8, tilt=-8 if v == 0 else -2, lean=0.3, haunch=0.9),
                      tail([(37, 93), (42, 78), (45, 60), (49, 42)], 1.12 if ANIMAL == "fox" else 1.1, behind=True))
    if "--w-backtoback" in sys.argv:   # P3: notches only 40-60% deep, reads as a crown (leaning further piles the haunches)
        return [one(0), mirror(one(1), dx=1)]
    # a wide letter: two sitting in a row, both in the V pose (leaning out to the left, tail up to the right);
    # the back one's tail tip and the front one's ears make the middle peak, both valleys reach the floor
    def v(t):
        return animal(*sitter(26, 45, -1, 8.5, tilt=t, lean=0.3),
                      tail([(51, 96), (60, 84), (67, 70), (72, 56), (78, 40)], (1.0 if ANIMAL == "fox" else 1.3), behind=True))
    return [place(v(-10), 0.92, 50, 104, 38, 104), place(v(-22), 0.92, 50, 104, 102, 104)]


def leaper(hx, hy, f=1, r=8, tilt=-18, tail_d=None):
    """Parts of an animal in mid-leap toward f, head at (hx, hy): body rising diagonally, forelegs
    reaching forward and up, hind legs stretched back and down, the tail trailing behind."""
    X = lambda dx, dy: (hx + f * dx, hy + dy)
    fox = ANIMAL == "fox"
    parts = [tail([X(*p) for p in (tail_d or [(-27, 28), (-36, 31), (-45, 29), (-52, 23)])], 0.95 if fox else 1.1, behind=True),
             leg(X(-24, 29), X(-29, 39), X(-38, 45), w=(4.4, 3.2, 2.7), paw=X(-48, 52), lift=(-f * 1, 0.7), far=True),
             leg(X(-4, 14), X(5, 11), X(11, 5), w=(3.6, 3.0, 2.6), paw=X(16, 1), lift=(f * 1, -0.5), far=True)]
    spine = tube([X(-3, 6), X(-14, 16), X(-26, 27)], [8, 7.2, 9.5])
    parts.append(spine)
    hp = body_ell(*X(-27, 29), 10.5, 10, 35 * f, centre=-90 - 40 * f, edge=(-60, 80) if f > 0 else (100, 240))
    parts.append(hp)
    parts.append(leg(X(-27, 33), X(-31, 43), X(-41, 49), w=(5, 3.5, 2.9), paw=X(-51, 55), lift=(-f * 1, 0.6), root=hp))
    ch = body_ell(*X(-6, 10), 8.5, 9, 35 * f, stripes=False)
    parts.append(ch)
    parts.append(leg(X(-6, 15), X(4, 14), X(12, 8), w=(3.8, 3.1, 2.7), paw=X(18, 4), lift=(f * 1, -0.4), root=ch))
    parts.append(head(hx, hy, r, f, tilt=tilt))
    return parts


def patch(path):
    """A light fur patch (belly, chest) drawn over the fur but under the lines; adds no silhouette."""
    REC.append(dict(kind="patch", path=path))
    return P()


def belly_up(cx=50, top=47, r=8.6, sleep=False, tail_side=1, tilt=6):
    """An animal lying on its back, seen from above, legs splayed out to the four corners (the
    belly-up sprawl): head at the top, forelegs reaching up and out with the paws flopped over,
    hind legs out and down with the soles showing, the tail curling out to one side."""
    fox = ANIMAL == "fox"
    parts = []
    t = tail_side
    parts.append(tail([(cx + t * 2, 92), (cx + t * 5, 100), (cx + t * 14, 104), (cx + t * 26, 103), (cx + t * 34, 98)],
                      0.95 if fox else 1.05, behind=True))
    for s in (-1, 1):   # hind legs: thigh, shin out and down, sole up
        th = body_ell(cx + s * 8.5, 88, 9.5, 8.5, s * 35, centre=-90 + s * 60)
        parts.append(th)
        parts.append(leg((cx + s * 10, 90), (cx + s * 20, 92), (cx + s * 28, 100), w=(5.2, 3.6, 3.0), paw=(cx + s * 40, 103), root=th))
    parts.append(tube([(cx, top + 8), (cx, top + 20), (cx, top + 32), (cx, top + 42)], [10, 12.5, 13, 11.5]))
    ch = body_ell(cx, top + 18, 12.5, 11, stripes=False)
    parts.append(ch)
    parts.append(body_ell(cx, top + 32, 13, 11.5, stripes=False))
    parts.append(patch(U(ell(cx, top + 22, 7.5, 9), ell(cx, top + 33, 8.5, 8.5))))
    for s in (-1, 1):   # forelegs: up and out, the paws flopped over at the wrist
        parts.append(leg((cx + s * 9, top + 15), (cx + s * 19, top + 7), (cx + s * 27, top - 2), w=(5.0, 3.8, 3.0),
                         paw=(cx + s * 30, top - 4), lift=(s * 0.6, 0.8), root=ch))
    parts.append(head(cx, top, r, view="front", tilt=tilt, sleep=sleep))
    return parts


def sparrer(cx=45, cy=66, f=1, r=8.4, hd=(31, 46), tilt=-24, hip=(27, 82), arm=(58, 57), tail_pts=None, whiskers=False):
    """Up on its hind legs play-sparring (how foxes jaw-spar and cats box), standing, not sitting: hind
    legs braced back toward the bottom corner (thigh, knee, hock, foot flat), the body rising to the
    chest pushed forward at (cx, cy), the head held back up and away (`hd`) but looking at the other,
    a foreleg on the other animal's shoulder at `arm`. Each animal makes a < (or >)."""
    fox = ANIMAL == "fox"
    hx, hy = hd
    px, py = hip
    parts = []
    if tail_pts:
        parts.append(tail(tail_pts, 0.95 if fox else 1.05, behind=True))
    parts.append(leg((px + f * 3, py + 1), (px + f * 9, py + 9), (px + f * 1, 99.5), w=(4.8, 3.5, 2.9), paw=(px + f * 11, 104), far=True, sock=0.78))
    parts.append(tube([(px, py), ((px + cx) / 2 - f * 1, (py + cy) / 2 + 1), (cx - f * 2, cy + 1)], [9.6, 8.2, 9]))
    hp = body_ell(px, py, 9.5, 10.5, 25 * f, centre=-90 - 45 * f, thigh=-20 if f > 0 else -160)
    parts.append(hp)
    parts.append(leg((px + f * 1, py + 3), (px + f * 6, py + 11), (px - f * 4, 99.5), w=(5.4, 3.8, 3.0), paw=(px + f * 6, 104), sock=0.78))
    ch = body_ell(cx, cy, 8.8, 10, -20 * f, stripes=False)
    parts.append(leg((cx + f * 1, cy - 2), (cx + f * 7, cy + 4), ((cx + arm[0]) / 2 + f * 3, arm[1] + 4), w=(3.8, 3.1, 2.7),
                     paw=arm, far=True, lift=(f * 1, -0.2)))
    parts.append(tube([(cx - f * 1, cy - 4), ((cx + hx) / 2 + f * 1.5, (cy + hy) / 2 - 1), (hx + f * 2, hy + 4)], [8.6, 7.2, 6.6]))
    parts.append(ch)
    parts.append(head(hx, hy, r, f, tilt=tilt, whiskers=whiskers))
    parts.append(leg((cx + f * 2, cy - 1), (cx + f * 9, cy + 1), arm, w=(4.2, 3.3, 2.8), paw=(arm[0] + f * 4, arm[1] - 1),
                     lift=(f * 1, -0.3), root=ch))
    return parts


@letter("X")
def _X():   # two sitting face to face, leaning in, play-swatting: each raises a foreleg high over the other's
            # head, so the two forelegs cross above the noses and reach the top corners (the upper arms);
            # the backs sloping down to the haunches at the bottom corners make the lower arms. Normal
            # sitting bodies (rearing hugs and leapfrog were tried: stretched 45-degree tubes / no cross).
    fox = ANIMAL == "fox"
    def one(v):
        t = [(12, 100), (6, 95), (5, 86), (9, 79)] if v == 0 else [(12, 100), (19, 106), (31, 106), (37, 102)]
        return animal(*sitter(36, 66 if v == 0 else 68, 1, 8.2, tilt=14 if v == 0 else 20, lean=0.5, haunch=0.95,
                              paw=(80, 39), elbow=(9, -13), arm=1.3, whiskers=False, arm_far=True, lift=(1, -0.6)),
                      tail(t, 0.75 if fox else 0.95, behind=(v == 0)))
    if "--belly" in sys.argv:   # tried: the belly-up sprawl read as a figure cheering upright
        return animal(*belly_up())
    if "--swat" in sys.argv:    # tried (P3 r1): the raised far forelegs read as horns / bunny ears
        return [one(0), mirror(one(1), dx=0)]
    # one pounces down nose first (the \: hind legs and tail up at the top left, forepaws landing at the
    # bottom right) while the other springs up past it (the /: hind feet pushing off at the bottom left,
    # forepaws reaching to the top right); compact bodies crossing at the waist
    if "--leap" in sys.argv:    # tried (P3): one pouncing down past one springing up -- a tangle
        td = [(-27, 28), (-33, 36), (-36, 46), (-34, 55)]
        down = animal(*leaper(80, 44, 1, r=8.2, tilt=-18, tail_d=td))
        up = animal(*leaper(80, 44, 1, r=8.2, tilt=-22, tail_d=td))
        return [place(down, 0.95, 80, 44, 82, 93, deg=108), place(up, 0.95, 80, 44, 82, 42, deg=-16)]
    fox = ANIMAL == "fox"
    hx = 25 if fox else 28   # the fox's long muzzle needs the heads further apart to keep the top open
    a = animal(*sparrer(hd=(hx, 46), tilt=-30 if fox else -22, arm=(57, 56), tail_pts=[(21, 86), (13, 95), (6, 101), (0, 101), (-2, 96)]))
    b = animal(*sparrer(hd=(hx + 0.5, 47.5), tilt=-24 if fox else -16, arm=(63, 61), tail_pts=[(21, 86), (13, 96), (6, 102), (0, 103), (-3, 99)]))
    return [a, mirror(b, dx=0)]


@letter("Y")
def _Y():   # a youngster (kitten / fox kit) perched on top of a post (fox: a stump), leaning out to the
            # left with its tail held up to the right: the V on the stem
    kit = animal(*sitter(24, 42, -1, 9, tilt=-10, lean=0.36), tail([(50, 92), (60, 82), (67, 68), (72, 54), (80, 40)], 1.0, behind=True))
    stem = tree(50, 78, w=8) if ANIMAL == "fox" else post(50, 78, w=6)
    return [stem, place(kit, 0.74, 52, 104, 50, 80)]


@letter("Z")
def _Z():   # a cat-tree shelf at the top (fox: a fallen branch) with one lying along it looking down, a ramp
            # (fox: a leaning slab of rock) as the diagonal, and one lying along the floor at the bottom
    fox = ANIMAL == "fox"
    shelf = log(4, 47.5, 96, 47.5, 6.5) if fox else plank(6, 94, 45, 4.5)
    # fox: a leaning dead tree (root end on the ground at the left), the branch growing from its top
    rp = log(32, 102, 92, 47, 7) if fox else ramp(84, 50, 32, 103, 5)
    top = animal(*lier(78, 31, 1, length=40, g=45 if not fox else 44, tilt=14, far=False),
                 tail([(40, 38), (30, 39), (18, 41), (10, 45), (8, 52)], 0.85 if fox else 1.0, behind=True))
    low = animal(*lier(24, 88, -1, length=42, g=104, far=True, sleep=True),
                 tail([(64, 97), (76, 101), (88, 100), (97, 96)], 0.85 if fox else 1.0))
    return [shelf, rp, low, top]


def _d(pts):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


DETAIL = "--detail" in sys.argv


COLOURS = {
    "fox": dict(fur="#e5732a", fur2="#d4631f", shade="#b9521a", hi="#f39a52", light="#fff7ec", dark="#382923", iris="#e7a52c",
                inner="#fff3e4", stripe="#c0571c", farear="#3a2a22", fardark="#1f1714"),
    "cat": dict(fur="#a9a7b5", fur2="#9896a4", shade="#85838f", hi="#c3c1cd", light="#ffffff", dark="#5a5864", iris="#a3c95e",
                inner="#f2a3b5", stripe="#6b6976", farear="#8f8d9a", fardark="#5a5864"),
}
LINE = "#2b211b"
OUTLINE_W = 2.2
FINE_W = 0.85


def _pd(path):
    pen = SVGPathPen(None); path.draw(pen)
    return pen.getCommands()


def _shift(path, dx, dy):
    from fontTools.pens.transformPen import TransformPen
    out = P()
    path.draw(TransformPen(out.getPen(), (1, 0, 0, 1, dx, dy)))
    return out


def _ell_pts(c, rx, ry, ang, n=20):
    a = math.radians(ang)
    return [(c[0] + rx * math.cos(t) * math.cos(a) - ry * math.sin(t) * math.sin(a),
             c[1] + rx * math.cos(t) * math.sin(a) + ry * math.sin(t) * math.cos(a)) for t in [2 * math.pi * k / n for k in range(n)]]


def _contours(path):
    """Flattened closed contours of a path."""
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.basePen import decomposeQuadraticSegment
    rec = RecordingPen(); path.draw(rec)
    out, cur = [], []
    for op, args in rec.value:
        if op == "moveTo":
            cur = [args[0]]
        elif op == "lineTo":
            cur.append(args[0])
        elif op == "qCurveTo":
            for c, e in decomposeQuadraticSegment(args):
                s0 = cur[-1]
                for k in range(1, 7):
                    t = k / 6
                    cur.append(((1 - t) ** 2 * s0[0] + 2 * t * (1 - t) * c[0] + t * t * e[0],
                                (1 - t) ** 2 * s0[1] + 2 * t * (1 - t) * c[1] + t * t * e[1]))
        elif op == "curveTo":
            s0 = cur[-1]; c1, c2, e = args
            for k in range(1, 9):
                t = k / 8; mt = 1 - t
                cur.append(tuple(mt ** 3 * s0[j] + 3 * mt * mt * t * c1[j] + 3 * mt * t * t * c2[j] + t ** 3 * e[j] for j in (0, 1)))
        elif op in ("closePath", "endPath"):
            if len(cur) > 2:
                out.append(cur)
            cur = []
    return out


def smooth(path, sigma=1.1, step=0.5, corner=62, speck=40):
    """Even out the bumps of a silhouette made of unions (Gaussian smoothing along the outline)
    while keeping sharp corners (ear tips, muzzle tip, tail tip). Returns (svg d, Path)."""
    ds, out = [], P()
    pen = out.getPen()
    for c in _contours(path):
        area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))
        if abs(area) < speck:     # specks and pinholes between parts
            continue
        pts = c + [c[0]]
        per = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
        n = max(12, int(per / step))
        q, seg, acc = [], 0, 0.0
        lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
        for k in range(n):
            target = per * k / n
            while seg < len(lens) - 1 and acc + lens[seg] < target:
                acc += lens[seg]; seg += 1
            t = (target - acc) / (lens[seg] or 1e-9)
            a, b = pts[seg], pts[seg + 1]
            q.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        K = 3
        turn = []
        for i in range(n):
            ax, ay = q[i][0] - q[i - K][0], q[i][1] - q[i - K][1]
            bx, by = q[(i + K) % n][0] - q[i][0], q[(i + K) % n][1] - q[i][1]
            cosv = (ax * bx + ay * by) / ((math.hypot(ax, ay) * math.hypot(bx, by)) or 1e-9)
            turn.append(math.degrees(math.acos(max(-1, min(1, cosv)))))
        corners = [i for i in range(n) if turn[i] > corner and turn[i] >= turn[i - 1] and turn[i] >= turn[(i + 1) % n]]
        dist = [n] * n
        for c0 in corners:
            for j in range(-30, 31):
                ii = (c0 + j) % n
                dist[ii] = min(dist[ii], abs(j))
        sg = sigma / step
        sm = []
        for i in range(n):
            s_i = min(sg, dist[i] / 2.5)
            if s_i < 0.3:
                sm.append(q[i]); continue
            R = int(3 * s_i) + 1
            wx = wy = wt = 0.0
            for j in range(-R, R + 1):
                w = math.exp(-0.5 * (j / s_i) ** 2)
                p = q[(i + j) % n]
                wx += w * p[0]; wy += w * p[1]; wt += w
            sm.append((wx / wt, wy / wt))
        ds.append(_d(sm) + " Z")
        pen.moveTo(sm[0])
        for p in sm[1:]:
            pen.lineTo(p)
        pen.closePath()
    return " ".join(ds), out


def _ring_poly(path, width):
    """Robust outline band: a union of thin quads along the flattened contours (all wound the
    same way, so one simplify unions them)."""
    out = P()
    pen = out.getPen()
    h = width / 2
    for c in _contours(path):
        pts = c + [c[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy)
            if ln < 1e-6:
                continue
            nx, ny = -dy / ln * h, dx / ln * h
            ex, ey = dx / ln * h * 0.6, dy / ln * h * 0.6     # overlap the next quad a little
            quad = [(x0 - ex + nx, y0 - ey + ny), (x0 - ex - nx, y0 - ey - ny), (x1 + ex - nx, y1 + ey - ny), (x1 + ex + nx, y1 + ey + ny)]
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(quad, quad[1:] + quad[:1]))
            if area < 0:
                quad = quad[::-1]
            pen.moveTo(quad[0])
            for q in quad[1:]:
                pen.lineTo(q)
            pen.closePath()
    try:
        out.simplify()
    except pathops.PathOpsError:
        return P()
    return out


def _ring(path, width):
    """The outline of `path` as a filled band `width` wide. Skia's stroke is fast, but its raw
    winding can make boolean ops fill whole areas (and simplify can fail), so a result whose area
    is far more than perimeter x width falls back to the robust quad version."""
    per = sum(sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(c, c[1:] + c[:1])) for c in _contours(path))
    for k in (1.0, 1.013, 0.987):
        q = pathops.Path(path)
        q.stroke(width * k, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        q.convertConicsToQuads()
        try:
            q.simplify(fix_winding=True)
        except pathops.PathOpsError:
            continue
        if q.area <= 1.5 * per * width + 10:
            return q
        break
    return _ring_poly(path, width)


def _line_path(pts, width):
    q = P(); pen = q.getPen(); pen.moveTo(pts[0])
    for p in pts[1:]:
        pen.lineTo(p)
    pen.endPath()
    return _ring(q, width)


def _I(a, b):
    try:
        return pathops.op(a, b, OP.INTERSECTION)
    except Exception:
        return P()


def _D(a, b):
    try:
        return pathops.op(a, b, OP.DIFFERENCE)
    except Exception:
        return a


def sock_cut(r, facing, frac=0.64, tilt=30):
    """Fox: a standing leg's black stocking -- the lower leg and paw, its top edge slanting up
    toward the front of the leg (as on a real fox) with a slightly ragged fur edge."""
    j = list(r["joints"])
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(j, j[1:]))
    (cx, cy), (dx, dy) = polyline_at(j, tot * frac)
    px, py = -dy, dx
    if px * (facing or 1) < 0:
        px, py = -px, -py
    t = math.tan(math.radians(tilt))
    wave = lambda s: 0.45 * math.sin(s * 1.9) + 0.25 * math.sin(s * 3.7 + 1)
    edge = [(cx + px * s - dx * (t * s - wave(s)), cy + py * s - dy * (t * s - wave(s))) for s in [-12 + 0.5 * q for q in range(49)]]
    region = poly(edge + [(edge[-1][0] + dx * 60, edge[-1][1] + dy * 60), (edge[0][0] + dx * 60, edge[0][1] + dy * 60)])
    return _I(r["limb"], region)


def sock(r, facing=0):
    """Fox: the lower leg and foot in black, cut from the leg's own outline with a furry edge."""
    j = list(r["joints"])
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(j, j[1:]))
    raised = "tip" in r and r["tip"][1] < 96
    if r.get("sock") is not None:
        raised, frac = False, r["sock"]
    s = tot * ((0.78 if raised else (0.68 if r.get("root") is not None else 0.6)) if len(j) > 2 else (0.55 if raised else 0.72))
    if r.get("sock") is not None:
        s = tot * r["sock"]
    (cx, cy), (dx, dy) = polyline_at(j, s)
    px, py = -dy, dx
    edge = []
    for k in range(-28, 29):   # a soft, slightly wavy fur edge
        t = k * 0.5
        o = 1.1 * (1 - (t / 14) ** 2) - 0.5 + (0.12 * t if r.get("root") is None else 0.9 * facing * t)
        edge.append((cx + px * t + dx * o, cy + py * t + dy * o))
    band = poly(edge + [(cx + px * 14 + dx * 60, cy + py * 14 + dy * 60), (cx - px * 14 + dx * 60, cy - py * 14 + dy * 60)][::-1] if False else
                edge + [(edge[-1][0] + dx * 60, edge[-1][1] + dy * 60), (edge[0][0] + dx * 60, edge[0][1] + dy * 60)])
    lower = [(cx, cy)] + [p for p, d in zip(j, [0] + [0] * len(j)) if True][1:]
    acc, keep = 0, [(cx, cy)]
    for a, b in zip(j, j[1:]):
        acc += math.hypot(b[0] - a[0], b[1] - a[1])
        if acc > s:
            keep.append(b)
    if "tip" in r:
        keep.append(r["tip"])
    cap = _line_path(keep, max(r["ws"]) * 4.2)
    sk = _I(_I(r["limb"], band), cap)
    e2 = [(x + dx * 3.2, y + dy * 3.2) for x, y in edge]
    beyond = poly(e2 + [(e2[-1][0] + dx * 60, e2[-1][1] + dy * 60), (e2[0][0] + dx * 60, e2[0][1] + dy * 60)])
    return sk, (_D(sk, beyond), (cx - dx * 0.5, cy - dy * 0.5, cx + dx * 3.2, cy + dy * 3.2))   # the sock, its top strip + fade axis


def face_parts(r, C):
    """Eyes, nose, mouth, ears, muzzle for one head record: dict of layer -> list."""
    L = dict(white=[], dark=[], inner=[], stripe=[], thin=[], fill=[], iris=[], pupil=[], glint=[], farear=[], nose=[], whisker=[])
    cx, cy, rr, sx, view, tilt = r["cx"], r["cy"], r["r"], r["facing"], r["view"], r["tilt"]
    R = rot(cx, cy, tilt)
    fox = ANIMAL == "fox"
    def E(x, y, rx, ry, a=0, n=20):
        return poly(_ell_pts(R(x, y), rx, ry, a + tilt, n))
    # ears: fox black tips, light inner fur; cat pink inner ear
    for ear in r.get("ears", []):
        shape = poly(ear["pts"])
        (ax, ay), (b0x, b0y), (b1x, b1y) = ear["apex"], ear["b0"], ear["b1"]
        if ear["far"]:   # the far ear: its back shows, darker
            L["farear"].append(shape)
            continue
        # inner ear: the ear shrunk toward a point low on the front half of its base
        ox, oy = b1x + (b0x - b1x) * 0.35, b1y + (b0y - b1y) * 0.35
        k = 0.5 if fox else 0.6
        inner = poly([(ox + (x - ox) * k + (ax - ox) * 0.08, oy + (y - oy) * k + (ay - oy) * 0.08) for x, y in ear["pts"]])
        if fox:   # black tip: the top ~40% of the ear, edge slanting
            mx, my = (b0x + b1x) / 2, (b0y + b1y) / 2
            ux, uy = ax - mx, ay - my
            px, py = -uy, ux
            c0 = (mx + ux * 0.58 + px * 0.9, my + uy * 0.58 + py * 0.9)
            c1 = (mx + ux * 0.66 - px * 0.9, my + uy * 0.66 - py * 0.9)
            half = poly([c0, c1, (c1[0] + ux * 2, c1[1] + uy * 2), (c0[0] + ux * 2, c0[1] + uy * 2)])
            L["white"].append(_D(inner, half))
            L["dark"].append(_I(shape, half))
        else:
            L["inner"].append(inner)
    if view == "front":
        if fox:   # white cheeks and muzzle, dark nose at the tip of the muzzle
            L["white"].append(poly([R(cx + x * rr, cy + y * rr) for x, y in
                                    ((-1.0, 0.2), (-0.55, 0.22), (-0.2, 0.45), (0, 0.52), (0.2, 0.45), (0.55, 0.22), (1.0, 0.2),
                                     (0.7, 0.62), (0.3, 0.9), (0.12, 1.12), (-0.12, 1.12), (-0.3, 0.9), (-0.7, 0.62))]))
            ny = cy + 0.9 * rr
        else:
            L["white"].append(U(E(cx - 0.22 * rr, cy + 0.42 * rr, 0.3 * rr, 0.24 * rr), E(cx + 0.22 * rr, cy + 0.42 * rr, 0.3 * rr, 0.24 * rr),
                                E(cx, cy + 0.6 * rr, 0.22 * rr, 0.2 * rr)))
            for side in (-1, 1):
                for dy, dd in ((0.36, -0.08), (0.48, 0.06)):
                    L["whisker"].append(_d([R(cx + side * 0.5 * rr, cy + dy * rr), R(cx + side * 1.65 * rr, cy + (dy + dd) * rr)]))
            for k in (-1, 0, 1):   # forehead stripes
                L["stripe"].append(poly([R(cx + k * 0.22 * rr - 0.07 * rr, cy - 0.88 * rr), R(cx + k * 0.22 * rr + 0.07 * rr, cy - 0.88 * rr),
                                         R(cx + k * 0.16 * rr, cy - 0.5 * rr)]))
            ny = cy + 0.3 * rr
        L["fill" if fox else "nose"].append(_d([R(cx - 0.17 * rr, ny - 0.06 * rr), R(cx + 0.17 * rr, ny - 0.06 * rr), R(cx, ny + 0.13 * rr)]) + " Z")
        L["thin"].append(_d([R(cx, ny + 0.1 * rr), R(cx, ny + 0.24 * rr)]) + " " +
                         _d([R(cx + x * rr, ny + y * rr) for x, y in ((-0.27, 0.2), (-0.2, 0.3), (-0.1, 0.33), (0, 0.24), (0.1, 0.33), (0.2, 0.3), (0.27, 0.2))]))
        eyes = [((cx + side * 0.4 * rr, cy - 0.02 * rr), -side * (18 if fox else 0)) for side in (-1, 1)]
    else:
        X = lambda x, y: R(cx + sx * x * rr, cy + y * rr)
        if fox:
            L["fill"].append(_d(_ell_pts(X(1.76, 0.27), 0.16 * rr, 0.13 * rr, tilt + sx * 25)) + " Z")
            # white: the lower jaw and lips, the cheek under the eye, the throat
            L["white"].append(U(poly([X(1.78, 0.4), X(1.45, 0.36), X(1.0, 0.38), X(0.55, 0.3), X(0.15, 0.36), X(0.1, 0.9), X(0.6, 0.8), X(1.2, 0.6)]),
                                E(cx + sx * 0.3 * rr, cy + 0.6 * rr, 0.45 * rr, 0.36 * rr, sx * 10),
                                E(cx + sx * 0.25 * rr, cy + 1.1 * rr, 0.55 * rr, 0.55 * rr, -sx * 10)))
            L["thin"].append(_d([X(1.74, 0.42), X(1.4, 0.5), X(1.1, 0.5)]))
            # dark tear line from the eye toward the muzzle
            L["dark"].append(poly([X(0.7, 0.02), X(1.12, 0.24), X(0.68, 0.1)]))
        else:
            L["nose"].append(_d([X(1.17, 0.06), X(1.26, 0.2), X(1.24, 0.27), X(1.05, 0.22)]) + " Z")
            L["white"].append(U(E(cx + sx * 0.98 * rr, cy + 0.4 * rr, 0.36 * rr, 0.3 * rr), E(cx + sx * 0.8 * rr, cy + 0.62 * rr, 0.3 * rr, 0.2 * rr)))
            L["thin"].append(_d([X(1.2, 0.3), X(1.12, 0.44), X(0.95, 0.5)]))
            for dy, dd in ((0.3, -0.12), (0.42, 0.0), (0.52, 0.12)):
                L["whisker"].append(_d([X(1.0, dy), X(1.55, dy + dd * 0.6), X(2.05, dy + dd)]))
            for k in range(3):   # forehead and cheek stripes
                bx = cx - sx * (0.05 + 0.22 * k) * rr
                L["stripe"].append(poly([R(bx - 0.06 * rr, cy - 0.92 * rr), R(bx + 0.06 * rr, cy - 0.92 * rr), R(bx - sx * 0.08 * rr, cy - 0.55 * rr)]))
            L["stripe"].append(poly([X(-0.05, 0.05), X(-0.65, 0.12), X(-0.05, 0.17)]))
        eyes = [((cx + sx * (0.55 if fox else 0.45) * rr, cy - (0.14 if fox else 0.1) * rr), sx * (-16 if fox else 0))]
    for (ex, ey), ang in eyes:
        c = R(ex, ey)
        if r.get("sleep"):   # closed eye: a soft downward arc with lashes line
            w = (0.32 if fox else 0.26) * rr
            pts = [R(ex + k / 6 * w * 2 - w, ey + 0.1 * rr * math.sin(math.pi * k / 6)) for k in range(7)]
            L["thin"].append(_d(pts))
            continue
        rx, ry = (0.27 * rr, 0.2 * rr) if fox else (0.22 * rr, 0.27 * rr)
        if view != "front" and not fox:
            rx *= 0.8
        L["iris"].append(_d(_ell_pts(c, rx, ry, ang + tilt)) + " Z")
        L["pupil"].append(_d(_ell_pts(c, rx * (0.3 if not fox else 0.4), ry * 0.92, ang + tilt)) + " Z")
        g = 0.2 * min(rx, ry) + 0.35
        L["glint"].append(_d(_ell_pts((c[0] - 0.3 * rx * (sx if view != "front" else 1), c[1] - 0.35 * ry), g, g, 0)) + " Z")
    if view != "front" and fox and r.get("bib", True):   # white throat and chest, tapering to a point
        X = lambda x, y: R(cx + sx * x * rr, cy + y * rr)
        L["white"].append(poly(closed_spline([X(0.95, 0.5), X(0.75, 1.15), X(0.85, 1.75), X(0.6, 2.45), X(0.2, 1.8), X(-0.15, 1.15),
                                              X(-0.05, 0.6), X(0.4, 0.45)], (3,))))
    return L


def _stripe(ox, oy, ix, iy, bx, by, w0):
    """One tabby stripe: a tapering, slightly curved band from (ox, oy) on the outline in to
    (ix, iy), bending toward (bx, by) (a unit vector) on the way."""
    dx, dy = ix - ox, iy - oy
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    left, right = [], []
    for k in range(7):
        t = k / 6
        bend = 4 * t * (1 - t) * 1.2 + t * t * 0.8
        x = ox + dx * t + bx * bend
        y = oy + dy * t + by * bend
        h = w0 * (1 - t) ** 0.8 / 2 + 0.05
        left.append((x + nx * h, y + ny * h))
        right.append((x - nx * h, y - ny * h))
    return poly(left + right[::-1])


def _stripes_tube(line, ws, back, step=7.0, depth=0.88):
    """Tabby stripes across a body tube, from the back edge `back(nx, ny)` side, curving in."""
    out = []
    m = len(line) - 1
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(line, line[1:]))
    nst = max(1, int(tot / step))
    for q in range(nst):
        f = (q + 0.6) / (nst + 0.2)
        k = min(m - 1, max(1, int(m * f)))
        (x0, y0), (x1, y1) = line[k - 1], line[k + 1]
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1
        ux, uy = dx / ln, dy / ln
        nx, ny = -uy, ux
        for sgn in back(nx, ny):
            ax, ay = nx * sgn, ny * sgn
            x, y = line[k]
            w = ws[k]
            d = depth * (1.0 if q % 2 else 0.72)
            out.append(_stripe(x + ax * w * 1.15, y + ay * w * 1.15, x + ax * w * (1 - d), y + ay * w * (1 - d), -ux, -uy, 1.5 + 0.07 * w))
    return out


def decorate(an):
    """SVG for one animal, in its own coordinates."""
    C = COLOURS[ANIMAL]
    recs = an.recs
    heads = [r for r in recs if r["kind"] == "head"]
    facing = heads[0]["facing"] if heads and heads[0]["view"] != "front" else 0
    S0 = fillet(an.base)
    sd, S = smooth(S0)
    layers = {k: [] for k in ("stripe", "white", "dark", "inner", "thin", "fill", "iris", "pupil", "glint", "lines", "fur", "farear", "toes", "fardark", "headlines", "sockfade", "tuck", "nose", "pawline", "thigh", "whisker", "occl", "legline")}
    limbs = [r["limb"] for r in recs if r["kind"] == "leg"]
    near = U(*[r["path"] for r in recs if "path" in r and not r.get("far") and r.get("role") != "farleg"])
    far = U(*[r["limb"] for r in recs if r["kind"] == "leg" and r.get("far")])
    headp = U(*[r["path"] for r in heads])
    for r in recs:
        if r["kind"] == "patch":   # a light fur patch (belly)
            layers["white"].append(r["path"])
    for r in heads:
        for k, v in face_parts(r, C).items():
            if k == "whisker" and not r.get("whiskers", True):
                continue
            layers[k] += v
        if r.get("outline"):   # a head resting on its own body: its outline shows over the body
            layers["headlines"].append(_ring(r["path"], FINE_W * 1.5))
    def opaque(q):
        return (q["kind"] == "head" or (q["kind"] == "leg" and not q.get("far")) or q["kind"] == "blob"
                or (q["kind"] == "tube" and q.get("role") == "body") or (q["kind"] == "tail" and not q.get("behind")))
    fronts, acc_f = [None] * len(recs), P()
    for i in range(len(recs) - 1, -1, -1):   # union of everything drawn in front of rec i
        fronts[i] = acc_f
        if opaque(recs[i]) and "path" in recs[i]:
            acc_f = U(acc_f, recs[i]["path"])
    for ri, r in enumerate(recs):
        if r["kind"] == "blob" and r.get("edge"):   # layered: this mass's own edge over what is behind it
            a0, a1 = r["edge"]
            cx, cy = r["cx"], r["cy"]
            R0 = 3 * max(r["rx"], r["ry"])
            sector = poly([(cx, cy)] + [(cx + R0 * math.cos(math.radians(a)), cy + R0 * math.sin(math.radians(a)))
                                        for a in [a0 + (a1 - a0) * k / 16 for k in range(17)]])
            layers["lines"].append(_D(_I(_ring(r["path"], FINE_W * 1.2), sector), fronts[ri]))
        if r["kind"] == "leg" and r.get("root") is not None and not r.get("far"):
            (x0, y0), w0 = r["joints"][0], r["ws"][0]
            body = _D(r["limb"], r["root"])
            layers["legline"].append(_D(_D(_ring(r["limb"], FINE_W * 1.2), r["root"]), fronts[ri]))
            # a soft shadow cast on the body behind the leg
            sx = -1 if facing >= 0 else 1
            layers["occl"].append(_D(_D(_D(_shift(r["limb"], sx * 2.4, 0.6), r["limb"]), r["root"]), fronts[ri]))
            if "toes" in r and r["joints"][-1][1] < 96:
                layers["toes"].append(r["toes"]) if _I(r["foot"], fronts[ri]).area < 0.15 * r["foot"].area else None
            if ANIMAL == "fox":
                raised = "foot" in r and r["joints"][-1][1] < 96
                layers["dark"].append(_D(sock_cut(r, facing) if r.get("stand") else (r["foot"] if raised else sock(r)[0]), fronts[ri]))
            if ANIMAL == "cat" and len(r["joints"]) > 2:
                j = r["joints"]
                tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(j, j[1:]))
                for f in (0.55, 0.75):
                    (cx, cy), (dx, dy) = polyline_at(j, tot * f)
                    w = r["ws"][-1] * 1.25
                    layers["stripe"].append(_stripe(cx - dy * w * 1.15, cy + dx * w * 1.15, cx + dy * w * 0.1, cy - dx * w * 0.1, dx * 0.5, dy * 0.5, 1.5))
            continue
        if r["kind"] == "leg":
            if "toes" in r and r["joints"][-1][1] < 96:
                layers["toes"].append(r["toes"]) if _I(r["foot"], fronts[ri]).area < 0.15 * r["foot"].area else None

            if ANIMAL == "fox" and not r.get("tucked"):
                if r.get("stand"):
                    sk = sock_cut(r, facing)
                elif (len(r["joints"]) == 2 and "foot" in r and r.get("sock") is None
                      and abs(r["joints"][1][1] - r["joints"][0][1]) < abs(r["joints"][1][0] - r["joints"][0][0])):
                    sk = r["foot"]            # a hind foot flat on the ground: only the paw is black
                else:
                    sk = sock(r)[0]
                layers["fardark" if r.get("far") else "dark"].append(_D(sk, fronts[ri]))
            # the leg's own outline where it lies over the body (not at the shoulder/hip root)
            (x0, y0), w0 = r["joints"][0], r["ws"][0]
            if r.get("far"):
                continue
            j = list(r["joints"])
            tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(j, j[1:]))
            s0 = tot * 0.62
            acc, keep = 0, [polyline_at(j, s0)[0]]
            for p0, p1 in zip(j, j[1:]):
                acc += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                if acc > s0:
                    keep.append(p1)
            if "tip" in r:
                keep.append(r["tip"])
            ring = _D(_D(_ring(r["limb"], FINE_W * 1.15), ell(x0, y0, w0 * 2.4, w0 * 2.4)), fronts[ri])
            if not r.get("tucked"):   # a folded leg shows its whole outline on the body
                ring = _I(ring, _line_path(keep, max(r["ws"]) * 4))
            else:
                layers["tuck"].append(_D(r["limb"], ell(x0, y0, w0 * 2.4, w0 * 2.4)))
            layers["lines"].append(ring)
            if ANIMAL == "cat" and len(r["joints"]) > 2:   # faint rings on the lower leg
                j = r["joints"]
                tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(j, j[1:]))
                for f in (0.55, 0.75):
                    (cx, cy), (dx, dy) = polyline_at(j, tot * f)
                    w = r["ws"][-1] * 1.25
                    layers["stripe"].append(_stripe(cx - dy * w * 1.15, cy + dx * w * 1.15, cx + dy * w * 0.1, cy - dx * w * 0.1, dx * 0.5, dy * 0.5, 1.5))
        elif r["kind"] == "tail":
            pts = r["pts"]
            line = catmull(pts, 10)
            root = pts[0]
            ring = _D(_ring(r["path"], FINE_W * 1.15), ell(root[0], root[1], 5.5 * r["k"], 5.5 * r["k"]))
            if headp.area:   # heads are always in front of the tail
                ring = _D(ring, headp)
            if r.get("behind"):
                ring = _D(ring, U(*[q["path"] for q in recs if "path" in q and q["kind"] in ("blob", "tube") and q.get("role") == "body"]))
            layers["lines"].append(ring)
            if ANIMAL == "fox":   # white tip with a furry edge, fur strokes
                i = int(len(line) * 0.8)
                (x0, y0), (x1, y1) = line[i - 1], line[i + 1]
                dx, dy = x1 - x0, y1 - y0
                ln = math.hypot(dx, dy) or 1
                dx, dy = dx / ln, dy / ln
                nx, ny = -dy, dx
                x, y = line[i]
                tuft = lambda t: -1.6 * max(0.0, 1 - min(abs(t - c) for c in (-4.5, 0.5, 5)) / 1.4)
                edge = [(x + nx * t + dx * tuft(t), y + ny * t + dy * tuft(t)) for t in [-12 + 0.5 * q for q in range(49)]]
                tipzone = _D(r["path"], headp)
                if r.get("behind"):   # a tail passing behind the body shows its white tip only where it is visible
                    tipzone = _D(tipzone, U(*[q["path"] for q in recs if "path" in q and (q["kind"] in ("blob", "leg") or (q["kind"] == "tube" and q.get("role") == "body"))]))
                layers["white"].append(_I(tipzone, poly(edge + [(edge[-1][0] + dx * 30, edge[-1][1] + dy * 30), (edge[0][0] + dx * 30, edge[0][1] + dy * 30)])))
                for f in ():
                    j = int(len(line) * f)
                    (a0, b0), (a1, b1) = line[j - 1], line[j + 1]
                    ddx, ddy = a1 - a0, b1 - b0
                    l2 = math.hypot(ddx, ddy) or 1
                    mx, my = -ddy / l2, ddx / l2
                    xx, yy = line[j]
                    for sgn in (-1, 1):
                        wv = r["k"] * 5.5 * sgn
                        layers["fur"].append(_d([(xx + mx * wv * 0.25, yy + my * wv * 0.25), (xx + ddx / l2 * 2.5 + mx * wv * 0.6, yy + ddy / l2 * 2.5 + my * wv * 0.6)]))
            else:                 # cat: rings along the tail and a dark tip
                tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(line, line[1:]))
                hide = (U(*[q["path"] for q in recs if "path" in q and (q["kind"] in ("blob", "leg") or (q["kind"] == "tube" and q.get("role") == "body"))])
                        if r.get("behind") else P())   # a tail behind the body: its markings only where it shows
                for f in ((0.3, 0.45, 0.6, 0.74) if r.get("rings", True) else ()):
                    (cx, cy), (dx, dy) = polyline_at(line, tot * f)
                    w = 3.2 * r["k"]
                    layers["stripe"].append(_D(_line_path([(cx - dy * w, cy + dx * w), (cx + dy * w, cy - dx * w)], 1.4), hide))
                tip = [polyline_at(line, tot * f)[0] for f in (0.88, 0.92, 0.96, 1.0)]
                (ex, ey), (dx, dy) = polyline_at(line, tot)
                tip.append((ex + dx * 4, ey + dy * 4))
                layers["stripe"].append(_D(_D(_I(r["path"], _line_path(tip, 9)), headp), hide))
        elif r["kind"] == "tube" and r["role"] == "body" and ANIMAL == "cat":
            def back(nx, ny):
                if facing == 0:
                    return (1, -1)
                if abs(ny) > 0.55:
                    return (1 if ny < 0 else -1,)
                return (1 if nx * facing < 0 else -1,)
            layers["stripe"] += _stripes_tube(r["line"], r["ws"], back)
        elif r["kind"] == "blob" and r.get("thigh") is not None:   # the thigh's front edge on a haunch
            cx, cy, rx, ry, ph = r["cx"], r["cy"], r["rx"], r["ry"], r["thigh"]
            v = (int(cx * 7 + cy * 3) % 5) - 2            # a little variety per haunch
            k = 0.76 + 0.02 * v
            pts = [(cx + rx * k * math.cos(math.radians(a)), cy + ry * k * math.sin(math.radians(a)))
                   for a in range(int(ph - 55 + 4 * v), int(ph + 48 - 3 * v), 6)]
            others = U(*[q["path"] for q in recs if "path" in q and q["kind"] in ("head", "tail")],
                       *[q["foot"] for q in recs if "foot" in q],
                       *[q["limb"] for q in recs if q["kind"] == "leg" and q["joints"][0][1] < r["cy"] - r["ry"] * 0.3])
            arc = _D(_I(_line_path(pts, FINE_W), r["path"]), others)
            keep = P()
            for c in _contours(arc):
                a2 = 0.5 * abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(c, c[1:] + c[:1])))
                if a2 > 6 * FINE_W:
                    keep = U(keep, poly(c))
            layers["thigh"].append(keep)
        if r["kind"] == "blob" and ANIMAL == "cat":
            cx, cy, rx, ry = r["cx"], r["cy"], r["rx"], r["ry"]
            if not r["stripes"]:
                continue
            for t in (-0.55, -0.2, 0.15, 0.5):   # stripes over the top of the mass
                a = math.radians(r["centre"] + t * 100)
                ox, oy = cx + rx * math.cos(a), cy + ry * math.sin(a)
                ix, iy = cx + rx * 0.45 * math.cos(a), cy + ry * 0.45 * math.sin(a)
                tx, ty = -math.sin(a), math.cos(a)
                k = 1.0 if int((t + 1) * 10) % 2 else 0.8
                layers["stripe"].append(_stripe(ox + (ox - cx) * 0.1, oy + (oy - cy) * 0.1, cx + (ix - cx) * k + (ox - cx) * (1 - k),
                                                cy + (iy - cy) * k + (oy - cy) * (1 - k), tx * 0.6, ty * 0.6, 2.2))
    white = U(*layers["white"])
    if white.area:
        white = smooth(white, sigma=0.7, step=0.35, corner=179, speck=3)[1]
    if ANIMAL == "fox" and limbs:   # legs in front of the chest stay orange (the white runs down only at the root)
        white = _D(white, U(*[_D(r["limb"], ell(r["joints"][0][0], r["joints"][0][1], r["ws"][0] * 2.2, r["ws"][0] * 2.2))
                                for r in recs if r["kind"] == "leg"]))
    shade = _D(S, _shift(S, -2.0, -2.8))
    hi = _D(S, _shift(S, 1.4, 2.0))
    cid = f"c{decorate.n}"
    decorate.n += 1
    if far.area:   # far legs: darker where they show, the near parts' edge drawn over them
        layers["lines"].append(_I(_ring(near, FINE_W * 1.15), far))
        far_vis = _D(far, near)
    else:
        far_vis = P()
    lines = _I(U(*layers["lines"]), S) if layers["lines"] else P()
    darkp = U(*layers["dark"])
    x0, y0, x1, y1 = S.bounds
    o = [f'<clipPath id="{cid}"><path d="{sd}"/></clipPath>'
         f'<linearGradient id="{cid}g" gradientUnits="userSpaceOnUse" x1="0" y1="{y0}" x2="0" y2="{y1}">'
         f'<stop offset="0" stop-color="{C["hi"]}"/><stop offset="0.35" stop-color="{C["fur"]}"/>'
         f'<stop offset="1" stop-color="{C["fur2"]}"/></linearGradient><g clip-path="url(#{cid})">',
         f'<path d="{sd}" fill="url(#{cid}g)"/>',
         f'<path d="{_pd(hi)}" fill="{C["hi"]}"/>',
         f'<path d="{_pd(shade)}" fill="{C["shade"]}"/>',
         f'<path d="{_pd(far_vis)}" fill="{C["shade"]}"/>',
         f'<path d="{_pd(U(*layers["occl"]))}" fill="{C["shade"]}" fill-opacity="0.7"/>' if layers["occl"] else "",
         f'<path d="{_pd(_I(U(*layers["tuck"]), S))}" fill="{C["hi"]}"/>' if layers["tuck"] else "",
         f'<path d="{_pd(U(*layers["farear"]))}" fill="{C["farear"]}"/>' if layers["farear"] else "",
         f'<path d="{_pd(U(*layers["stripe"]))}" fill="{C["stripe"]}"/>' if layers["stripe"] else "",
         f'<path d="{" ".join(layers["fur"])}" fill="none" stroke="{C["stripe"]}" stroke-width="1.0" stroke-opacity="0.6" stroke-linecap="round"/>',
         f'<path d="{_pd(white)}" fill="{C["light"]}"/>',
         f'<path d="{_pd(U(*layers["fardark"]))}" fill="{C["fardark"]}"/>' if layers["fardark"] else "",
         f'<path d="{_pd(darkp)}" fill="{C["dark"]}"/>',
         f'<path d="{_pd(_I(_ring(U(*layers["pawline"]), 0.75), U(darkp, *layers["fardark"])))}" fill="#9a7b66"/>' if layers["pawline"] else "",

         f'<path d="{_pd(U(*layers["inner"]))}" fill="{C["inner"]}"/>' if layers["inner"] else "",
         f'<path d="{_pd(_D(lines, U(darkp, *layers["fardark"])))}" fill="{LINE}" fill-opacity="0.8"/>',
         f'<path d="{_pd(_D(_I(U(*layers["legline"]), S), U(darkp, *layers["fardark"])))}" fill="{LINE}" fill-opacity="0.8"/>' if layers["legline"] else "",
         f'<path d="{_pd(_I(_I(U(*layers["legline"]), S), U(darkp, *layers["fardark"])))}" fill="#7d6253"/>' if layers["legline"] else "",
         f'<path d="{_pd(_I(U(*layers["headlines"]), S))}" fill="{LINE}"/>' if layers["headlines"] else "",
         f'<path d="{" ".join(layers["toes"])}" fill="none" stroke="{"#6a4a3a" if ANIMAL == "fox" else LINE}" stroke-width="{FINE_W * 0.8}" stroke-linecap="round"/>',
         f'<path d="{_pd(U(*layers["thigh"]))}" fill="{LINE}" fill-opacity="0.85"/>' if layers["thigh"] else "",
         f'<path d="{" ".join(layers["thin"])}" fill="none" stroke="{LINE}" stroke-width="{FINE_W}" stroke-linecap="round" stroke-linejoin="round"/>',
         "".join(f'<path d="{e}" fill="{C["iris"]}" stroke="{LINE}" stroke-width="0.6"/>' for e in layers["iris"]),
         "".join(f'<path d="{e}" fill="{LINE}"/>' for e in layers["pupil"]),
         f'<path d="{" ".join(layers["fill"])}" fill="{LINE}"/>',
         f'<path d="{" ".join(layers["nose"])}" fill="#e2708c" stroke="{LINE}" stroke-width="0.5" stroke-linejoin="round"/>' if layers["nose"] else "",
         "".join(f'<path d="{e}" fill="#fff"/>' for e in layers["glint"]),
         '</g>',
         f'<path d="{sd}" fill="none" stroke="{LINE}" stroke-width="{OUTLINE_W}" stroke-linejoin="round"/>',
         f'<path d="{" ".join(layers["whisker"])}" fill="none" stroke="{LINE}" stroke-width="{FINE_W * 0.6}" stroke-linecap="round"/>' if layers["whisker"] else ""]
    return "".join(o)


decorate.n = 0


def styled(i, shapes):
    """Finished rendering of one letter: each animal (back to front) with fur, shading, white
    patches, markings, inner lines, face and outline; props in their own style."""
    global OUTLINE_W, FINE_W
    out = []
    lo = _I(U(*[shp.path for shp in shapes]), poly([(-20, 101), (130, 101), (130, 112), (-20, 112)]))
    if lo.area > 2:   # one soft contact shadow on the ground under the whole letter
        x0, _, x1, _ = lo.bounds
        out.append(f'<ellipse cx="{(x0 + x1) / 2:.1f}" cy="105" rx="{(x1 - x0) / 2 + 4:.1f}" ry="2.3" fill="#000" fill-opacity="0.09"/>')
    for n, shp in enumerate(shapes):
        if isinstance(shp, Animal) and n > 0:   # a thin gap (halo) where this animal passes in front of earlier ones
            out.append(f'<path d="{_pd(shp.path)}" fill="none" stroke="#eef1f3" stroke-width="{OUTLINE_W + 1.5}" stroke-linejoin="round"/>')
        if isinstance(shp, Prop):
            shade = _I(shp.shade, shp.path) if shp.shade is not None else P()
            out.append(f'<path d="{_pd(shp.path)}" fill="{shp.fill}"/>'
                       f'<path d="{_pd(shade)}" fill="{shp.shade_col}"/>'
                       f'<path d="{shp.lines}" stroke="{shp.line_col}" stroke-width="0.95" fill="none" stroke-linecap="round"/>'
                       f'<path d="{_pd(shp.path)}" fill="none" stroke="{shp.stroke}" stroke-width="1.6" stroke-linejoin="round"/>')
            continue
        sc = getattr(shp, "scale", None)
        if sc:   # keep line weights the same as the full-size animals
            ow, fw = OUTLINE_W, FINE_W
            OUTLINE_W, FINE_W = ow / sc[0], fw / sc[0]
            g = decorate(shp)
            OUTLINE_W, FINE_W = ow, fw
            g = f'<g transform="matrix({" ".join(f"{v:.4f}" for v in shp.matrix)})">{g}</g>'
        else:
            g = decorate(shp)
        if shp.flip:
            g = f'<g transform="matrix(-1 0 0 1 {100 + shp.dx} 0)">{g}</g>'
        out.append(g)
    return "".join(out)


def _collect(shapes):
    """Letter functions return a path, an Animal, a Prop or a list of them; plain paths become
    one Animal with all parts not yet claimed."""
    shapes = shapes if isinstance(shapes, list) else [shapes]
    out = []
    for s in shapes:
        if isinstance(s, (Prop, Animal)):
            out.append(s)
        else:
            out.append(Animal(s, REC[_CLAIMED[0]:]))
            _CLAIMED[0] = len(REC)
    return out


def svg(chars, cols=9):
    out = []
    xs, x, y, wmax = [], 0, 0, 0
    for ch in chars:              # rows wrap at about seven letters
        w = WIDTH.get(ch, 100)
        if x and x + w > 760:
            x, y = 0, y + 110
        xs.append((x, y))
        x += w + 10
        wmax = max(wmax, x)
    for i, ch in enumerate(chars):
        REC.clear()
        _CLAIMED[0] = 0
        shapes = _collect(LETTERS[ch]())
        if DETAIL:
            out.append(f'<g transform="translate({20 + xs[i][0]},{xs[i][1]})">{styled(i, shapes)}</g>')
            continue
        paths = []
        for shp in shapes:          # back to front: each animal its own outline, covering the one behind
            if isinstance(shp, Prop):
                paths.append(f'<path d="{_pd(shp.path)}" fill="{shp.fill}" stroke="{shp.stroke}" stroke-width="1.6" stroke-linejoin="round"/>'
                             f'<path d="{shp.lines}" stroke="{shp.line_col}" stroke-width="1.1" fill="none"/>')
                continue
            paths.append(f'<path d="{_pd(shp.path)}" fill="#fff" stroke="#1d1b19" stroke-width="3.2" stroke-linejoin="round"/>')
        out.append(f'<g transform="translate({20 + xs[i][0]},{xs[i][1]})">{"".join(paths)}</g>')
    w = 30 + wmax
    h = y + 110
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 8 {w} {h}" width="{w * 1.5}" height="{h * 1.5}">'
            f'<rect x="0" y="8" width="{w}" height="{h}" fill="#eef1f3"/>{"".join(out)}</svg>')


_args = [a for a in sys.argv[1:] if not a.startswith("--")]
print(svg(_args[1] if len(_args) > 1 else "".join(LETTERS)))
