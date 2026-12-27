"""Posable animal rig for shape studies: real proportions (head with muzzle and ears, neck,
chest, waist, haunch, jointed legs with paws, tail), posed the way animals actually sit, lie
and stretch. Each letter is a natural posture that loosely looks like the letter.
Ink only, no faces. Usage: rig.py fox|cat LETTERS"""
import math, sys
import pathops
from fontTools.pens.svgPathPen import SVGPathPen

def _positional():
    """The arguments that are not --flags (a flag starts with a letter: "-", "--" and "--+" are characters to draw)."""
    return [a for a in sys.argv[1:] if not (a.startswith("--") and a[2:3].isalpha())]


ANIMAL = (_positional() or ["cat"])[0]
OP = pathops.PathOp
PUP5 = ANIMAL == "dog" and "--dog-p4" not in sys.argv     # the Phase 5 puppy (ear, muzzle, plumed tail, new letters)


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
            q = pathops.op(out, p, OP.UNION)
            if PUP5 and out.area and p.area:   # skia sometimes drops a piece: check the area, retry with a tiny nudge
                try:
                    want = abs(out.area) + abs(p.area) - abs(pathops.op(out, p, OP.INTERSECTION).area)
                except pathops.PathOpsError:
                    want = abs(q.area)
                for d in (0.013, -0.017, 0.031, -0.043):
                    if abs(abs(q.area) - want) < 0.02 * want + 1:
                        break
                    q = pathops.op(out, _shift(p, d, d * 0.7), OP.UNION)
            out = q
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


FLOAT = [False]   # set for punctuation: no contact shadow
SOLID = [False]   # set while a Phase 6 character is drawn


def solid_tube(line, ws):
    for turn in (0.37, 0.11, 0.23, 0.53, 0.71):      # Skia sometimes fails on one set of circles and not on another
        try:
            return _solid_tube(line, ws, turn)
        except pathops.PathOpsError:
            pass
    return U(*[ell(x, y, r, r) for (x, y), r in zip(line, ws)])


def _solid_tube(line, ws, turn):
    out = P(); pen = out.getPen()
    def ring(pts):
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
            pts = pts[::-1]
        pen.moveTo(pts[0])
        for q in pts[1:]:
            pen.lineTo(q)
        pen.closePath()
    for i, (x, y) in enumerate(line):
        r = ws[i]
        ring([(x + r * math.cos(2 * math.pi * (k + turn) / 24), y + r * math.sin(2 * math.pi * (k + turn) / 24)) for k in range(24)])
        if i:
            (px, py), pr = line[i - 1], ws[i - 1]
            ln = math.hypot(x - px, y - py)
            if ln > 1e-6:
                nx, ny = -(y - py) / ln, (x - px) / ln
                ring([(px + nx * pr, py + ny * pr), (x + nx * r, y + ny * r), (x - nx * r, y - ny * r), (px - nx * pr, py - ny * pr)])
    out.simplify()
    return out


def tube(pts, widths, n=10):
    """Body along a smooth line through pts; widths: half-width at each point (interpolated)."""
    if ANIMAL == "dog" and ROLE[0] == "body" and DETAIL:   # puppies are chunkier
        widths = [w * 1.12 for w in widths]
    line = catmull(pts, n)
    m = len(line) - 1
    seg = len(pts) - 1
    def w(i):
        u = i / m * seg
        k = min(int(u), seg - 1)
        return widths[k] + (widths[k + 1] - widths[k]) * (u - k)
    rec = dict(kind="tube", role=ROLE[0], line=line, ws=[w(i) for i in range(m + 1)])
    REC.append(rec)
    if SOLID[0]:                                    # (Phase 6) all pieces united in one go: no notches
        rec["path"] = solid_tube(line, rec["ws"])
        return rec["path"]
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


def _fillet_once(p, r):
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


def fillet(p, r=2.2):
    """_fillet_once, and for the puppy a check of the result: closing keeps the whole shape and only adds small corner
    pieces (skia sometimes drops a part or fills a gap); if not, a slightly different radius, else the plain shape."""
    if not PUP5:
        return _fillet_once(p, r)
    def ok(q):
        try:
            lost, added = pathops.op(p, q, OP.DIFFERENCE), pathops.op(q, p, OP.DIFFERENCE)
        except pathops.PathOpsError:
            return False
        big = max([0.5 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))) for c in _contours(added)] or [0])
        return abs(lost.area) < 0.8 and big < 9 and abs(added.area) < 0.05 * abs(p.area)
    for k in (1.0, 0.985, 1.021, 0.94, 1.06, 0.88, 0.8, 0.7):
        q = _fillet_once(p, r * k)
        if ok(q):
            return q
    return p


def despike(p, r=0.7):
    """Remove hair-thin spikes and slivers from a silhouette (morphological opening: shrink by r, grow by r)."""
    try:
        q = pathops.op(p, _ring(p, 2 * r), OP.DIFFERENCE)
        q = pathops.op(q, _ring(q, 2 * r), OP.UNION)
    except Exception:
        return p
    if not (0.95 * p.area <= q.area <= 1.02 * p.area):
        return p
    return q


def rot(cx, cy, deg):
    t = math.radians(deg)
    return lambda x, y: (cx + (x - cx) * math.cos(t) - (y - cy) * math.sin(t), cy + (x - cx) * math.sin(t) + (y - cy) * math.cos(t))


REC = []   # parts drawn for the current letter (detail pass)


def head(cx, cy, r, facing=1, tilt=0, view="side", sleep=False, bib=True, outline=False, whiskers=True):
    """Side view: skull + muzzle toward `facing`, two ears. Front view: round head, ears apart.
    sleep: eyes closed. bib: (fox) white throat patch below the head."""
    if "--detail" in sys.argv:
        r *= 1.3 * (1.15 if PUP5 else 1.1 if ANIMAL == "dog" else 1.0)   # puppies: bigger heads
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
        elif ANIMAL == "devil":   # imp: a pointed chin and two curved horns
            parts.append(poly([R(cx - 0.55 * r, cy + 0.3 * r), R(cx - 0.15 * r, cy + 1.05 * r), R(cx, cy + 1.14 * r), R(cx + 0.15 * r, cy + 1.05 * r),
                               R(cx + 0.55 * r, cy + 0.3 * r)]))
            REC[-1]["ears"] = []
            for sd in (-1, 1):
                pts = closed_spline([R(cx + sd * x * r, cy + y * r) for x, y in HORN_FRONT], corners=(3,))
                REC[-1]["ears"].append(dict(flop=True, pts=pts, far=False))
                parts.append(poly(pts))
            REC[-1]["path"] = U(*parts)
            return REC[-1]["path"]
        elif ANIMAL == "dog":   # puppy: a broad round muzzle and two soft ears hanging at the sides
            parts.append(ell(cx, cy + 0.42 * r, 0.62 * r, 0.48 * r))
            REC[-1]["ears"] = []
            for sd in (-1, 1):
                pts = closed_spline([R(cx + sd * x * r, cy + y * r) for x, y in DOG_EAR_FRONT])
                REC[-1]["ears"].append(dict(flop=True, pts=pts, far=False))
                parts.append(poly(pts))
            REC[-1]["path"] = U(*parts)
            return REC[-1]["path"]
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
    prof = FOX_HEAD if ANIMAL in ("fox", "devil") else DOG_HEAD if ANIMAL == "dog" else CAT_HEAD

    pts = closed_spline([R(cx + sx * x * r, cy + y * r) for x, y in prof[0]], prof[1])
    parts = [poly(pts)]
    REC[-1]["ears"] = []
    if ANIMAL == "devil":   # two horns sweeping back from the brow (the far one a little behind)
        for hz, far_ in ((HORN_FAR, True), (HORN, False)):
            pts = horn_pts([(sx * x, y) for x, y in hz], R, cx, cy, r)
            REC[-1]["ears"].append(dict(flop=True, pts=pts, far=far_))
            parts.append(poly(pts))
    if ANIMAL == "dog":   # one soft ear hanging down the side of the head, behind the eye
        pts = closed_spline([R(cx + sx * x * r, cy + y * r) for x, y in DOG_EAR])
        REC[-1]["ears"].append(dict(flop=True, pts=pts, far=False))
        parts.append(poly(pts))
    for e in (FOX_EARS if ANIMAL == "fox" else [] if ANIMAL in ("dog", "devil") else CAT_EARS):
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
# puppy: round skull, a clear stop, a broad blunt muzzle, round chin
DOG_HEAD = ([(-0.95, 0.05), (-0.88, -0.45), (-0.5, -0.84), (0.1, -0.9), (0.55, -0.66), (0.78, -0.34), (1.1, -0.24), (1.45, -0.14),
             (1.62, 0.06), (1.58, 0.34), (1.32, 0.56), (0.9, 0.66), (0.4, 0.86), (-0.2, 0.92), (-0.7, 0.64)], ())
# devil horns (profile): a curved, tapering horn from the brow sweeping up and back; front: two horns curving out
HORN = [(0.56, -0.62), (0.56, -1.08), (0.38, -1.5), (-0.04, -1.86), (-0.62, -1.98), (-0.3, -1.68), (-0.14, -1.34), (-0.12, -1.0), (-0.2, -0.72)]   # broad crescent
HORN_FAR = [(x + 0.55, y + 0.08) for x, y in HORN]                                                                  # does not fill it
HORN_FRONT = [(-0.1, -1.0), (-0.52, -1.34), (-0.92, -1.62), (-1.12, -2.08), (-0.78, -1.06), (-0.58, -0.78), (-0.4, -0.56)]   # out sideways, then up


def horn_pts(pts, R, cx, cy, r):
    return closed_spline([R(cx + x * r, cy + y * r) for x, y in pts], corners=(4,) if len(pts) > 7 else (3,))


# a floppy ear (profile): from the top of the skull, hanging down the side behind the eye
DOG_EAR = [(0.16, -0.8), (-0.1, -0.9), (-0.46, -0.78), (-0.74, -0.36), (-0.82, 0.2), (-0.7, 0.78), (-0.44, 0.92), (-0.24, 0.62),
           (-0.12, 0.0), (0.02, -0.46)]
DOG_EAR_FRONT = [(-0.42, -0.84), (-0.86, -0.7), (-1.18, -0.28), (-1.26, 0.3), (-1.08, 0.66), (-0.84, 0.52), (-0.72, 0.06), (-0.58, -0.5)]
if PUP5:   # a flap attached below the crown (it read as a cap), a shorter muzzle
    DOG_EAR = [(-0.06, -0.60), (-0.34, -0.72), (-0.70, -0.50), (-0.99, -0.02), (-1.08, 0.52), (-0.84, 1.04), (-0.48, 0.94), (-0.24, 0.44), (-0.12, -0.10)]
    DOG_HEAD = ([(-0.95, 0.05), (-0.88, -0.45), (-0.5, -0.86), (0.1, -0.93), (0.55, -0.70), (0.78, -0.36), (1.02, -0.25), (1.32, -0.17),
                 (1.48, 0.04), (1.46, 0.36), (1.22, 0.60), (0.86, 0.68), (0.4, 0.86), (-0.2, 0.92), (-0.7, 0.64)], ())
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
        foot, toes = paw_shape(lx, ly, ux, uy, r * 1.12 if PUP5 else r)     # puppies have big paws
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
    elif ANIMAL == "devil":   # thin whip of a tail, ending in a spade
        ws = [k * (2.0 - 0.6 * i / (n - 1)) for i in range(n)]
    elif ANIMAL == "dog":   # puppy (retriever pup): thick at the root, tapering to a soft point
        ws = [k * (3.4 - 2.0 * (i / (n - 1)) ** 1.3) for i in range(n)]
        if PUP5:              # a retriever's plume: slim root, full middle, soft point
            ws = [k * (2.2 + 2.8 * math.sin(math.pi * min(1.0, 1.12 * i / (n - 1))) ** 0.9 - 0.6 * (i / (n - 1)) ** 3) for i in range(n)]
    else:                 # cat: long, even, round tip
        ws = [k * (2.8 - 0.5 * i / (n - 1)) for i in range(n)]
    ROLE[0] = "tail"
    p = tube(pts, ws)
    ROLE[0] = "body"
    if ANIMAL == "devil":   # the spade tip: a heart-shaped point continuing the tail's last direction
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ln = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
        nx, ny = -uy, ux
        sz = 4.2 * max(0.8, k)
        L_ = lambda a, b: (x1 + ux * a * sz + nx * b * sz, y1 + uy * a * sz + ny * b * sz)
        spade = poly(closed_spline([L_(-0.25, 0), L_(-0.6, 0.72), L_(0.05, 1.05), L_(0.85, 0.6), L_(1.7, 0), L_(0.85, -0.6), L_(0.05, -1.05),
                                    L_(-0.6, -0.72)], corners=(4,)))
        REC[-2]["spade"] = spade
        p = U(p, spade)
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
    if ANIMAL == "devil":   # a fallen charred log (same dead wood as the trunks)
        return recolour(log(x0, y0, x1, y1, w + 2), CHAR)
    if ANIMAL == "devil_slab":   # (unused) a leaning slab of dark volcanic rock
        k = [0, 0.25, 0.5, 0.75, 1]
        jit = [0.6, -0.8, 0.9, -0.5, 0.3]
        top_ = [(x0 + dx * t + nx * (1.5 + jit[i]), y0 + dy * t + ny * (1.5 + jit[i])) for i, t in enumerate(k)]
        bot = [(x0 + dx * t - nx * (1.3 - jit[i] * 0.6), y0 + dy * t - ny * (1.3 - jit[i] * 0.6)) for i, t in enumerate(k)]
        p = poly(top_ + [(x1 + 3, y1)] + bot[::-1] + [(x0 - 1.5, y0 - 1)])
        return Prop(p, f"M{x0 + dx * 0.3},{y0 + dy * 0.3} L{x0 + dx * 0.36 + nx * 0.8},{y0 + dy * 0.36 + ny * 0.8}",
                    shade=poly([(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 - nx * 0.2, y1 - ny * 0.2), (x0 - nx * 0.2, y0 - ny * 0.2)]), **BASALT)
    if ANIMAL == "dog":   # puppy: a wooden dog ramp (same wood as the fence) with raised cleats for grip
        p = poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])
        cleats = U(*[poly([(x0 + dx * t + nx * 1.5, y0 + dy * t + ny * 1.5), (x0 + dx * (t + 0.035) + nx * 1.5, y0 + dy * (t + 0.035) + ny * 1.5),
                           (x0 + dx * (t + 0.035) - nx, y0 + dy * (t + 0.035) - ny), (x0 + dx * t - nx, y0 + dy * t - ny)]) for t in [0.08 + 0.12 * q for q in range(8)]])
        lines = f"M{x0 + dx * 0.02},{y0 + dy * 0.02} L{x1 - dx * 0.02},{y1 - dy * 0.02}"
        return Prop(U(p, cleats), lines, shade=poly([(x0 - nx * 0.2, y0 - ny * 0.2), (x1 - nx * 0.2, y1 - ny * 0.2), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]), **WOOD)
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


def leaning_tree(x0, y0, x1, y1, w=7.5):
    """The fox's Z diagonal: a tree that grew at a slant from roots spread on the ground at (x0, y0) up to
    (x1, y1), its broken-off top just above, so it stands on its own roots (not a propped stick)."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    trunk = log(x1 + ux * 11, y1 + uy * 11, x0, y0, w)    # broken-off end at the top, above where the branch grows
    trunk.path = U(trunk.path, poly([(x0 - 11, 104.5), (x0 - 6, 101.5), (x0 - 2, 97), (x0 + 4, 96.5), (x0 + 6, 100.5), (x0 + 13, 104.5),
                                     (x0 + 4, 103.2), (x0 - 1, 104.6), (x0 - 5, 103.4)]))
    trunk.lines += f" M{x0 - 6},{102.5} Q{x0 - 2},{100} {x0 + 1},{98.5} M{x0 + 7},{102.8} Q{x0 + 4},{101} {x0 + 3},{99}"
    return trunk


def stick(x0, y0, x1, y1, w=4.2, twig=0.62):
    """A puppy's fetched stick: a knobbly branch, slightly crooked, bark lines, a short side twig."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    bend = lambda t: 0.9 * math.sin(t * math.pi * 1.3)
    hw = lambda t: w / 2 * (1.05 - 0.2 * t) * (1 + 0.12 * math.sin(t * 17))
    top = [(x0 + dx * t + nx * (hw(t) + bend(t)), y0 + dy * t + ny * (hw(t) + bend(t))) for t in [k / 14 for k in range(15)]]
    bot = [(x0 + dx * t - nx * (hw(t) - bend(t)), y0 + dy * t - ny * (hw(t) - bend(t))) for t in [k / 14 for k in range(15)]]
    body = poly(top + bot[::-1])
    tx, ty = x0 + dx * twig, y0 + dy * twig
    tw = poly([(tx - ux * 1.5 + nx * 0.6, ty - uy * 1.5 + ny * 0.6), (tx + ux * 5 + nx * 7, ty + uy * 5 + ny * 7),
               (tx + ux * 6.2 + nx * 6.2, ty + uy * 6.2 + ny * 6.2), (tx + ux * 1.5, ty + uy * 1.5)])
    lines = " ".join(_d([(x0 + dx * a + nx * o, y0 + dy * a + ny * o), (x0 + dx * (a + 0.12) + nx * o, y0 + dy * (a + 0.12) + ny * o)])
                     for a, o in ((0.12, 0.4), (0.4, -0.5), (0.75, 0.3)))
    ends = f"M{x0 + nx * w * 0.3},{y0 + ny * w * 0.3} L{x0 - nx * w * 0.3},{y0 - ny * w * 0.3}"
    return Prop(U(body, tw), lines + " " + ends, shade=poly(bot + [(x1, y1), (x0, y0)]), **BARK)


def post_for(x, top, bottom=104):
    return tree(x, top, bottom) if ANIMAL == "fox" else post(x, top, bottom)


def shelf_for(x0, x1, y):
    return branch(x0, x1, y) if ANIMAL == "fox" else plank(x0, x1, y)


WOOD = dict(fill="#cfa77a", stroke="#5b4330", line_col="#a07a52", shade_col="#b48c60")
CHAR = dict(fill="#5e4d48", stroke="#1f1513", line_col="#3a2c29", shade_col="#4a3b37")       # the devil's dead, charred wood
BASALT = dict(fill="#6b6466", stroke="#1f1b1c", line_col="#4a4446", shade_col="#575052")    # the devil's dark volcanic rock


def recolour(prop, style):
    prop.fill, prop.stroke, prop.line_col, prop.shade_col = style["fill"], style["stroke"], style["line_col"], style["shade_col"]
    return prop


def pitchfork(x, top, bottom=104, w=2.6):
    """The devil's pitchfork stuck upright in the ground: a wooden handle, an iron collar and crossbar, three prongs."""
    head_h = 15
    handle = poly([(x - w, top + head_h), (x + w, top + head_h), (x + w * 1.1, bottom), (x - w * 1.1, bottom)])
    collar = poly([(x - w * 1.8, top + head_h - 1), (x + w * 1.8, top + head_h - 1), (x + w * 1.6, top + head_h + 3), (x - w * 1.6, top + head_h + 3)])
    bar = poly([(x - 8, top + head_h - 3.5), (x + 8, top + head_h - 3.5), (x + 8, top + head_h - 1), (x - 8, top + head_h - 1)])
    prongs = []
    for dx in (-7, 0, 7):
        prongs.append(poly([(x + dx - 1.1, top + head_h - 3), (x + dx - 1.1, top + 3), (x + dx, top - 0.5), (x + dx + 1.1, top + 3), (x + dx + 1.1, top + head_h - 3)]))
    iron = U(collar, bar, *prongs)
    grain = _d([(x - w * 0.3, top + head_h + 6), (x - w * 0.2, bottom - 4)])
    pr = Prop(U(handle, iron), grain, fill="#8a6a4c", stroke="#24170f", line_col="#5e4532", shade=iron, shade_col="#4b4a50")
    return pr


def post(x, top, bottom=104, w=4.5):
    """The cat's scratching post: a sisal-wound column with a rounded top on a low base.
    Puppy: a wooden garden fence post with a pointed cap, set in the ground."""
    if ANIMAL == "devil":   # a dead, charred tree trunk, broken off at the top
        return recolour(tree(x, top, bottom, w=w * 1.25), CHAR)
    if ANIMAL == "dog":
        w = w * 1.05
        body = poly([(x - w, top + 3), (x, top - 1.5), (x + w, top + 3), (x + w, bottom), (x - w, bottom)])
        grain = " ".join(_d([(x + dx, top + 6 + k), (x + dx + 0.4 * math.sin(k), bottom - 4 - k)]) for dx, k in ((-w * 0.45, 2), (w * 0.1, 7), (w * 0.5, 4)))
        knot = f"M{x - w * 0.2},{top + (bottom - top) * 0.55} a1.2,1.8 0 1,0 0.1,0"
        grass = " ".join(_d([(x + dx, bottom), (x + dx + 1.2 * sg, bottom - 3.2)]) for dx, sg in ((-w - 2, -1), (-w + 0.5, 1), (w - 0.5, -1), (w + 2, 1)))
        return Prop(body, grain + " " + grass, shade=poly([(x + w * 0.35, top + 2), (x + w, top + 3), (x + w, bottom), (x + w * 0.35, bottom)]), **WOOD)
    body = U(poly([(x - w, top + 2), (x + w, top + 2), (x + w, bottom - 2), (x - w, bottom - 2)]),
             ell(x, top + 2, w, 2.2), ell(x, bottom - 1.8, w * 2.3, 2.4))
    rope = " ".join(f"M{x - w + 0.3},{y + 1.6} Q{x},{y + 0.6} {x + w - 0.3},{y - 1.6}" for y in range(int(top) + 7, int(bottom) - 5, 4))
    rope += f" M{x - w},{top + 2.4} Q{x},{top + 4.6} {x + w},{top + 2.4}"
    shade = poly([(x + w * 0.4, top + 3), (x + w, top + 3), (x + w, bottom - 3), (x + w * 0.4, bottom - 3)])
    return Prop(body, rope, shade=shade, shade_col="#cdb994")


def plank(x0, x1, y, h=4, brackets=False):
    """A wooden shelf board, front edge shaded, with grain lines; brackets: on two wall brackets.
    Puppy: a garden bench seat / fence rail in the same weathered wood as its fence post."""
    if ANIMAL == "devil":   # a charred dead branch (no leafy twig: it read as a second tail)
        th = lambda k: 1.3 - 0.4 * k / 8
        yc = y + h / 2
        top = [(x0 + (x1 - x0) * k / 8, yc - h * 0.6 * th(k) - 0.7 * math.sin(math.pi * k / 8)) for k in range(9)]
        bot = [(x0 + (x1 - x0) * k / 8, yc + h * 0.6 * th(k) - 0.5 * math.sin(math.pi * k / 8)) for k in range(9)][::-1]
        b = poly(top + [(x1 + 1.5, yc)] + bot + [(x0 - 1, yc + 0.3)])
        return Prop(b, f"M{x0 + 3},{yc + 0.2} Q{(x0 + x1) / 2},{yc - 0.8} {x1 - 8},{yc + 0.4}", shade=poly(bot + [(x0, yc + 0.8), (x1, yc + 0.6)]), **CHAR)
    if ANIMAL == "dog":
        b = [poly([(bx - 2.2, y + h), (bx + 2.2, y + h), (bx + 1, y + h + 6), (bx - 1, y + h + 6)]) for bx in ((x0 + 9, x1 - 9) if brackets else ())]
        return Prop(U(poly([(x0, y + 0.4), (x0 + 1, y), (x1 - 1, y), (x1, y + 0.4), (x1, y + h), (x0, y + h)]), *b),
                    f"M{x0 + 3},{y + h * 0.45} Q{(x0 + x1) / 2},{y + h * 0.3} {x1 - 3},{y + h * 0.5} M{x0 + (x1 - x0) * 0.3},{y + h * 0.25} L{x0 + (x1 - x0) * 0.42},{y + h * 0.3}",
                    shade=poly([(x0, y + h * 0.6), (x1, y + h * 0.6), (x1, y + h), (x0, y + h)]), **WOOD)
    b = []
    if brackets:   # two small wall brackets under the board
        for bx in (x0 + 9, x1 - 9):
            b.append(poly([(bx - 2.2, y + h), (bx + 2.2, y + h), (bx + 1, y + h + 6), (bx - 1, y + h + 6)]))
    return Prop(U(poly([(x0, y), (x1, y), (x1, y + h), (x0, y + h)]), *b),
                f"M{x0 + 3},{y + h * 0.45} Q{(x0 + x1) / 2},{y + h * 0.3} {x1 - 3},{y + h * 0.5}",
                shade=poly([(x0, y + h * 0.6), (x1, y + h * 0.6), (x1, y + h), (x0, y + h)]), shade_col="#cbb690")


def rug(cx, cy, rx, ry):
    """A round braided rug seen from above (under a puppy asleep): concentric braid rings."""
    rings = " ".join(_d([(cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)) for a in [2 * math.pi * q / 60 for q in range(61)]]) for k in (0.78, 0.55, 0.32))
    return Prop(ell(cx, cy, rx, ry), rings, fill="#d9c7a6", stroke="#7d6849", line_col="#b49b74",
                shade=_D(ell(cx, cy, rx, ry), ell(cx - 1.5, cy - 2, rx - 2.5, ry - 2.5)), shade_col="#c4ae88")


LEAF_VEINS = []


def bed(cx, cy, rx, ry, arc=None):
    """Seen from above, under an animal curled up asleep: cat -- a round plush cushion with a piped rim;
    fox -- a hollow of dry grass and leaves. Makes the top view of a curled ring read as lying, not standing.
    arc=(a0, a1): the open side of a loose curl (degrees, 0 = right) is left free (a crescent)."""
    fox = ANIMAL == "fox"
    def free(a):
        if not arc:
            return True
        d = (math.degrees(a) - arc[0]) % 360
        return d > (arc[1] - arc[0]) % 360 + 22 and d < 360 - 14
    if fox:
        pts = [(cx + (rx + 1.6 * math.sin(7 * a) + 0.8 * math.sin(13 * a)) * math.cos(a), cy + (ry + 1.4 * math.sin(9 * a)) * math.sin(a))
               for a in [2 * math.pi * k / 90 for k in range(90)]]
        b = poly(pts)
        leaves = []
        for q in range(16):   # dry leaves lying round the rim of the hollow, pointing outward
            a = 2 * math.pi * (q + 0.3 * (q % 3)) / 16
            lx, ly = cx + rx * 0.95 * math.cos(a), cy + ry * 0.95 * math.sin(a)
            leaves.append(poly(_ell_pts((lx, ly), 5.2, 2.4, math.degrees(a) + 25 * ((q % 3) - 1), 16)))
        b = U(b, *leaves)
        LEAF_VEINS[:] = [(cx + rx * 0.95 * math.cos(2 * math.pi * (q + 0.3 * (q % 3)) / 16), cy + ry * 0.95 * math.sin(2 * math.pi * (q + 0.3 * (q % 3)) / 16),
                          math.degrees(2 * math.pi * (q + 0.3 * (q % 3)) / 16) + 25 * ((q % 3) - 1)) for q in range(16)]
    else:
        b = ell(cx, cy, rx, ry)
    if arc:   # leave the open side of a loose curl free: the bed only under the body
        m = math.radians((arc[0] + arc[1]) / 2)
        b = _D(b, ell(cx + rx * 0.75 * math.cos(m), cy + ry * 0.75 * math.sin(m), rx * 0.66, ry * 0.66))
        # round off the crescent's horns (opening: shrink, then grow back) so they don't read as ears or a moon
        rr, b0 = 5.0, b
        b = _D(b, _ring(b, 2 * rr))
        b = U(b, _ring(b, 2 * rr))
        if fox and "--cf-p4" not in sys.argv:      # (skia can lose the growing step: check, try another radius)
            for rr in (4.8, 4.6, 5.2, 4.4, 4.0, 3.6):
                if 0.93 * b0.area < b.area < 1.02 * b0.area:
                    break
                b = _D(b0, _ring(b0, 2 * rr))
                b = U(b, _ring(b, 2 * rr))
    shade = _D(b, _shift(b, -2, -2.5))
    if fox and arc and "--cf-p4" not in sys.argv:   # P5 C/G: short straws lying along the rim, inside it
        st = []
        for q in range(34):
            a, k = 2 * math.pi * (q + 0.35 * (q % 3)) / 34, (0.9, 0.8, 0.86)[q % 3]
            px, py, t = cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), a + math.pi / 2 + (0.5, -0.45, 0.15)[q % 3]
            e0, e1 = (px - 3 * math.cos(t), py - 3 * math.sin(t)), (px + 3 * math.cos(t), py + 3 * math.sin(t))
            if all(_I(b, ell(*e, 1.4, 1.4)).area > 5 for e in (e0, e1)):
                st.append(_d([e0, e1]))
        ends = []
        for q in range(11):      # a few straw ends sticking out over the rim
            a = math.radians(118 + 14.5 * q)
            c_ = (cx + rx * 0.97 * math.cos(a), cy + ry * 0.97 * math.sin(a))
            ends.append(poly(_ell_pts(c_, 5.0, 1.1, math.degrees(a) + (38, -30, 55)[q % 3], 14)))
        b = U(b, *ends)
        return Prop(b, " ".join(st), fill="#c9b07a", stroke="#6e5a35", line_col="#8f7646", shade=shade, shade_col="#a98f5c")
    if fox:
        lines = " ".join(_d([(lx - 4 * math.cos(math.radians(d)), ly - 4 * math.sin(math.radians(d))),
                             (lx + 4.5 * math.cos(math.radians(d)), ly + 4.5 * math.sin(math.radians(d)))])
                         for lx, ly, d in LEAF_VEINS if free(math.atan2((ly - cy) / ry, (lx - cx) / rx))
                         and (not arc or "--cf-p4" in sys.argv or _I(b, ell(lx + 4 * math.cos(math.radians(d)), ly + 4 * math.sin(math.radians(d)), 1.5, 1.5)).area > 5
                              and _I(b, ell(lx - 3.5 * math.cos(math.radians(d)), ly - 3.5 * math.sin(math.radians(d)), 1.5, 1.5)).area > 5))
        return Prop(b, lines, fill="#c9b07a", stroke="#6e5a35", line_col="#8f7646", shade=shade, shade_col="#a98f5c")
    seam = [(cx + rx * 0.86 * math.cos(a), cy + ry * 0.86 * math.sin(a)) for a in [2 * math.pi * k / 72 for k in range(73)]]
    runs, cur = [], []
    for p_, k in zip(seam, range(73)):
        if free(2 * math.pi * k / 72):
            cur.append(p_)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    lines = " ".join(_d(r_) for r_ in runs if len(r_) > 1)
    lines += " " + " ".join(_d([(cx + rx * 0.86 * math.cos(a), cy + ry * 0.86 * math.sin(a)), (cx + rx * 0.99 * math.cos(a), cy + ry * 0.99 * math.sin(a))])
                            for a in [k * 0.5 for k in range(13)] if free(a))
    if ANIMAL == "devil":   # a soft patch of warm grey ash (an old fire's ashes), a wavy edge, no stones or sparks
        wav = [(cx + (rx * 0.95 + 1.8 * math.sin(5 * a) + 1.1 * math.sin(11 * a + 1)) * math.cos(a),
                cy + (ry * 0.95 + 1.5 * math.sin(7 * a + 2)) * math.sin(a)) for a in [2 * math.pi * k / 90 for k in range(90)]]
        ash = _I(poly(wav), b) if arc else poly(wav)
        smudges = " ".join(_d([(cx + rx * 0.7 * math.cos(a), cy + ry * 0.7 * math.sin(a)), (cx + rx * 0.78 * math.cos(a + 0.15), cy + ry * 0.78 * math.sin(a + 0.15))])
                           for a in [k * 0.83 for k in range(8)] if free(k * 0.83))
        return Prop(ash, "", fill="#c9c0b8", stroke="#5a5049", line_col="#a59a91", shade=_D(ash, _shift(ash, -2, -2.5)), shade_col="#b3a89f")
    if ANIMAL == "dog":   # a round dog bed: plaid-blue cushion with a raised rim
        return Prop(b, lines, fill="#8fb0d0", stroke="#344a63", line_col="#5f7f9f", shade=shade, shade_col="#7596b8")
    return Prop(b, lines, fill="#e3a7a0", stroke="#7a3f45", line_col="#b86d70", shade=shade, shade_col="#cf8f8a")


def loaf(cx, cy, w, h, facing=1, sleep=False):
    """Curled up like a loaf, side on: round body, head up at the front, front paws tucked under
    the chin, the tail wrapped along the bottom and round the front."""
    f = facing
    hx = cx + f * (w * 0.4)
    fox = ANIMAL == "fox"
    dog = ANIMAL == "dog"
    if dog:   # forepaws stretched out in front, the chin resting on them (the chest fills under the head); the
              # haunch at the back with its thigh line and the hind foot tucked forward along the bottom
        hcx = cx - f * w * 0.24
        paws = [body_ell(hcx, cy + h * 0.06, w * 0.26, h * 0.42, thigh=-30 if f > 0 else -150),
                leg((hcx + f * 2, cy + h * 0.36), (hcx + f * 9, cy + h * 0.46), w=(4.4, 3.2), paw=(hcx + f * 17, cy + h * 0.5)),
                body_ell(hx - f * 2, cy + h * 0.12, h * 0.3, h * 0.3, stripes=False),
                leg((hx - f * 2, cy + h * 0.24), (hx + f * 10, cy + h * 0.3), w=(4.6, 3.6), paw=(hx + f * 22, cy + h * 0.33)),
                leg((hx - f * 4, cy + h * 0.3), (hx + f * 6, cy + h * 0.4), w=(4.2, 3.3), paw=(hx + f * 17, cy + h * 0.45), far=True)]
    else:
        paws = [] if fox else [leg((hx - f * 3, cy + h * 0.22), (hx + f * 1, cy + h * 0.42), w=(3.4, 2.7), paw=(hx + f * 10, cy + h * 0.5))]
    if fox:   # a fox lies with its brush wrapped round over its forepaws, the white tip under its chin
        tl = tail([(cx - f * w * 0.44, cy + h * 0.05), (cx - f * w * 0.36, cy + h * 0.44), (cx - f * w * 0.02, cy + h * 0.58),
                   (cx + f * w * 0.32, cy + h * 0.52), (cx + f * w * 0.54, cy + h * 0.36), (cx + f * w * 0.64, cy + h * 0.12)], 0.82)
        return animal(body_ell(cx, cy - h * 0.08, w / 2, h * 0.42, thigh=-30 if f > 0 else -150), tl,
                      head(hx, cy - h * 0.24, min(8, h * 0.4), f, tilt=-f * 6 if f < 0 else f * 6, sleep=sleep, bib=False))
    else:
        tl = tail([(cx - f * w * 0.46, cy + h * 0.18), (cx - f * w * 0.3, cy + h * 0.5), (cx + f * w * 0.05, cy + h * 0.56),
                   (cx + f * w * 0.32, cy + h * 0.52), (cx + f * w * 0.52, cy + h * 0.36)], 0.75, rings=False)
    return animal(body_ell(cx, cy, w / 2, h / 2), *paws,
                  head(hx, cy - h * (-0.02 if dog else 0.2), min(8, h * 0.4), f, tilt=-f * 6 if f < 0 else f * 6, sleep=sleep, bib=False), tl)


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


class Lip:
    """An animal drawn again over something it holds in its mouth, clipped to `region` (its upper muzzle)."""
    def __init__(self, a, region):
        self.a, self.region, self.path = a, region, P()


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
    if a.flip:   # a mirrored animal is placed in its own (unmirrored) coordinates, then mirrored about x = 50:
                 # to put its anchor at X pass tx = 100 + dx - X
        out = _shift(_mirror_path(out), a.dx, 0)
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
    if ANIMAL == "dog" and DETAIL:
        rx, ry = rx * 1.06, ry * 1.06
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


def up_stretch(cx=24, cy=56, hip=(66, 90), r=8.2, tilt=-20, tail_pts=None, g=104):
    """The upward stretch dogs do after a play bow: forelegs straight down under the raised chest, head up,
    the back sloping down to the hips held low, hind legs stretched out behind along the floor. Faces left."""
    hx, hy = hip
    parts = []
    if tail_pts:
        parts.append(tail(tail_pts, 1.0, behind=True))
    parts.append(leg((hx + 2, hy - 4), (hx + 15, g - 15), (hx + 25, g - 9), w=(5.4, 4.0, 3.2), paw=(hx + 34, g - 5), far=True, lift=(1, 0.45)) if PUP5 else
                 leg((hx + 2, hy - 4), (hx + 12, g - 9), (hx + 22, g - 4), w=(4.8, 3.4, 2.8), paw=(hx + 30, g - 1), far=True, lift=(1, 0.3)))
    parts.append(leg((cx + 3, cy + 6), (cx + 3.5, cy + 24), (cx + 3, g - 3.5), w=(4.2, 3.4, 2.9), paw=(cx - 6, g), far=True, stand=True))
    parts.append(tube([(cx + 2, cy + 2), ((cx + hx) / 2, (cy + hy) / 2 - 2), (hx, hy)], [11, 10.5, 11]))
    hp = body_ell(hx - (1 if PUP5 else 0), hy - (1 if PUP5 else 0), 13.5 if PUP5 else 11, 12.5 if PUP5 else 10, 20, centre=-90, thigh=-20)
    parts.append(hp)
    parts.append(leg((hx + 1, hy + 1), (hx + 9, g - (9 if PUP5 else 6)), (hx + 17, g - 2.5), w=(6.4, 4.4, 3.4) if PUP5 else (5.6, 3.8, 3.0), paw=(hx + 26, g), lift=(1, 0.15), root=hp))
    ch = body_ell(cx + 1, cy + 4, 9.5, 11, -10, stripes=False)
    parts.append(ch)
    parts.append(tube([(cx + 1, cy - 2), (cx, cy - 12)], [8.5, 7]))
    parts.append(leg((cx - 1, cy + 8), (cx - 3.5, cy + 24), (cx - 2, g - 3.5), w=(5.0, 3.9, 3.1), paw=(cx - 11, g), root=ch, stand=True))
    parts.append(head(cx - 1, cy - 17, r, -1, tilt=tilt))
    return parts


def s_sleeper(r=8.5):
    """Asleep stretched out on its side in a lazy S, seen from above on a rug: head at the top right, the back
    curving through the shoulders on the left, across the middle, round the hips on the right, the tail curling
    back along the bottom to the left; legs tucked in."""
    # P4 puppy r6: the body only makes the top curve and the middle (a real puppy's length); its tail curls round
    # from the hips to make the lower bowl
    parts = [tail([(66, 80), (76, 88), (76, 98), (64, 104), (46, 105), (31, 102), (23, 95)], 1.0)]
    spine = [(60, 37), (43, 32.5), (28, 39), (25, 52), (37, 64), (53, 70), (63, 78)] if PUP5 else [(58, 37), (41, 33), (25, 42), (27, 56), (42, 65), (57, 74)]
    parts.append(tube(spine, [6.8, 8.6, 9.6, 9.6, 9.2, 9.6, 10.0] if PUP5 else [8, 9, 9.8, 9.4, 9.4, 10.5]))
    if PUP5:      # the forelegs stretched out under the chin
        parts.append(leg((34, 43), (46, 48), (58, 51), w=(5.0, 4.0, 3.4), paw=(68, 52.5), lift=(1, 0.12), root=ell(30, 43, 9.5, 11)))
    parts.append(body_ell(29, 44, 11, 11.5, 0, stripes=False, edge=(20, 150)) if PUP5 else body_ell(28, 46, 9.5, 10, 0, stripes=False))
    hp = body_ell(60, 77, 11.5, 10.5, 0, centre=-60, edge=(160, 300))
    parts.append(hp)
    if PUP5:
        parts.append(leg((57, 82), (48, 85.5), (41, 84.5), w=(5.0, 3.9, 3.2), paw=(33, 83), lift=(-1, -0.12), root=hp))
    else:
        parts.append(leg((54, 80), (46, 84), (40, 83), w=(4.6, 3.3, 2.8), paw=(34, 81), lift=(-1, -0.1), root=hp, tucked=True))
    parts.append(head(64, 38, r, 1, tilt=18, sleep=True, bib=False, outline=True))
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
    dk = 1.18 if ANIMAL == "dog" else 1.0   # puppies: chunkier
    parts = [head(hx, hy, r, view="front"),
             tube([(hx, hy + 6), (hx, hy + 18), (hx, g - 24), (hx, g - 12)], [7.5 * dk, 10.5 * dk, 10.5 * dk, 10.5 * dk]),
             body_ell(hx, hy + 18, 10.5 * dk, 10, stripes=False)]
    for s in (-1, 1):
        parts.append(body_ell(hx + s * 7.5 * dk ** 2, g - 10, 8 * dk, 9.5, -s * 10, centre=-90 + s * 40))
        parts.append(leg((hx + s * 10.5, g - 6), (hx + s * 12, g - 3.4), w=(4.2, 3.1), paw=(hx + s * 12, g + 6)))
    for s in (-1, 1):
        parts.append(leg((hx + s * 4.6, hy + 22), (hx + s * 4.6, hy + 40), (hx + s * 4.4, g - 4), w=(4.6, 3.8, 3.5) if PUP5 else (4.0, 3.1, 2.8), paw=(hx + s * 4.4, g + 6)))
    if PUP5:   # a cream bib running down the chest between the shoulders
        bib = poly(closed_spline([(hx - 6.5, hy + 9), (hx, hy + 7), (hx + 6.5, hy + 9), (hx + 5.6, hy + 17), (hx, hy + 26), (hx - 5.6, hy + 17)], corners=(4,)))
        parts.append(patch(_D(bib, parts[0])))
    t = tail_side
    parts.append(tail([(hx + t * 15, g - 6), (hx + t * 10, g + 0.5), (hx - t * 2, g + 1.5), (hx - t * 12, g - 1), (hx - t * 15, g - 6)],
                      0.75 if ANIMAL == "fox" else 0.8))
    return parts


def curled(cx, cy, rx, ry, a_head, a_hip, a_tail, r=8.5, tail_k=None, flick=None, legs=None, head_tilt=None, sleep=True,
           head_facing=None, tail_pts=None, paws=True, bulk=1.0, fore=None):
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
    if paws and "--curl-hindfoot" in sys.argv:   # P4: the folded hind foot read as a thumb in the counter (cat) / a blob (fox)
        k0, k1 = at(a_hip + sweep * 12, -6.5), at(a_hip + sweep * 30, -7.5)
        parts.append(leg(at(a_hip + sweep * 4, -2), k0, k1, w=(4.6, 3.6, 3.0), paw=at(a_hip + sweep * 46, -7.5),
                         lift=(k1[0] - k0[0], k1[1] - k0[1]), root=hp, tucked=True))
    # head: just past the end of the spine, muzzle along the curve
    ha = a_head + sweep * 9
    hx, hy = at(ha, -1.5)
    t = math.radians(ha)
    tx, ty = -math.sin(t) * sweep * rx, math.cos(t) * sweep * ry
    f = 1 if tx >= 0 else -1
    tilt = math.degrees(math.atan2(ty, tx)) if f > 0 else math.degrees(math.atan2(-ty, -tx))
    tilt = max(-55, min(55, tilt)) if head_tilt is None else head_tilt
    f = head_facing or f
    if paws and PUP5:   # a foreleg folded under the chin, its paw showing past it toward the nose
        s0, s1, s2 = at(a_head - sweep * 34, -4), at(a_head - sweep * 4, -13), at(a_head + sweep * 24, -18.5)
        parts.append(leg(s0, s1, s2, w=(4.8, 4.0, 3.3), paw=at(a_head + sweep * 46, -17), lift=(s2[0] - s1[0], s2[1] - s1[1]), root=parts[2]))
    elif paws:
        s0, s1 = at(a_head - sweep * 36, -4), at(a_head - sweep * 22, -12)
        parts.append(leg(s0, s1, at(a_head - sweep * 6, -15), w=(3.8, 3.2, 2.8), paw=at(a_head + sweep * 10, -16),
                         lift=(s1[0] - s0[0], s1[1] - s0[1]), root=parts[2]))
    if fore:   # puppy: a foreleg from the shoulder, lying under the chin, the paw just past it (shoulder, wrist..., paw)
        parts.append(leg(*fore[:-1], w=(5.2, 4.2, 3.5), paw=fore[-1], lift=(fore[-1][0] - fore[-2][0], fore[-1][1] - fore[-2][1]), root=parts[2]))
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
              hind=(1.0, 1.0), head_d=-1.0, ws=None, k=1.0, leg_dy=0.0, fore=True, kick=None, legs=True, bib=False, chest=1.0):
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
    ch = body_ell(*at(angs[5] + (8 if chest > 1 else 0), 0.5 - 3 * (chest - 1)), 11.5 * k * chest, 11 * k * chest, stripes=False)
    parts.append(ch)
    # forelegs folded in under the chin
    s0, s1 = at(angs[5], -5), at(angs[6] + 4, -14)
    if fore and (ANIMAL != "fox" or "--catfore" in sys.argv):
        parts.append(leg(s0, s1, at(a_head + 16, -17), w=(3.9, 3.2, 2.8), paw=at(a_head + 30, -17), lift=(s1[0] - s0[0], s1[1] - s0[1]), root=ch))
    elif fore:   # fox: the white chest under the bowed head (no forelegs: a black paw under the chin read as a
                 # beard, a folded foreleg as a black blob)
        parts.append(patch(_I(ell(*at(angs[5] + 12, -10), 6 * k, 9 * k, 30), ch)))
    ha = a_head + 9
    hx, hy = at(ha, head_d)
    t = math.radians(ha)
    tx, ty = -math.sin(t) * rx, math.cos(t) * ry
    tilt = math.degrees(math.atan2(ty, tx)) if tx >= 0 else math.degrees(math.atan2(-ty, -tx))
    tilt = max(-55, min(55, tilt)) if head_tilt is None else head_tilt
    if tail_pts:
        parts.append(tail([(hx0 - 4, hy0 + 4)] + tail_pts, tail_k or (1.12 if ANIMAL == "fox" else 1.0)))
    parts.append(head(hx, hy, r, 1 if tx >= 0 else -1, tilt=tilt, sleep=sleep, bib=bib, outline=True))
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


def looker(cx=50, g=104, f=-1, r=8.8, length=52, head_at=(44, 46), tilt=-8, sleep=False, tail_pts=None, tail_k=None, chest_x=None):
    """Lying down facing f (loaf-like, forepaws tucked under the chest), the head turned round to look back
    over its shoulder: chest at x = cx + f * length/2, haunch at the other end, neck rising from the
    shoulders, the head (at head_at) facing back the other way above the back."""
    X = lambda dx: cx + f * dx
    hl = length / 2
    hx, hy = head_at
    parts = []
    if tail_pts:
        parts.append(tail(tail_pts, tail_k or (1.05 if ANIMAL == "fox" else 1.0)))
    # far foreleg tucked, back, haunch, belly
    parts.append(tube([(X(hl - 4), g - 12), (X(0), g - 13), (X(-hl + 8), g - 13)], [10.5, 10, 11]))
    hp = body_ell(X(-hl + 8), g - 12, 13, 12, 0, centre=-90 + 40 * f, edge=(100, 250) if f < 0 else (-70, 80))
    parts.append(hp)
    parts.append(leg((X(-hl + 6), g - 7), (X(-hl + 15), g - 3), w=(4.8, 3.2), paw=(X(-hl + 24), g), root=hp))
    ch = body_ell(X(hl - 6), g - 15, 11, 13, -10 * f, stripes=False)
    # neck: from the shoulders up and round to the head
    parts.append(tube([(X(hl - 8), g - 20), (X(hl - 9), (g - 20 + hy) / 2 + 2), (hx - f * 2.5, hy + 5)], [9.5, 8, 6.8]))
    parts.append(ch)
    parts.append(leg((X(hl - 4), g - 10), (X(hl + 2), g - 3.4), w=(4.2, 3.1), paw=(X(hl + 10), g), root=ch, sock=0.9))
    parts.append(head(hx, hy, r, -f, tilt=tilt, sleep=sleep))
    return parts


@letter("A")
def _A():   # two sitting leaning in to each other: the left one stretches its nose up (the apex), the right
            # one nuzzles in under its chin; their paws meet lower down as the crossbar
    fox = ANIMAL in ("fox", "devil")   # (the devil has the fox's long muzzle)
    up = animal(tail([(12, 100), (5, 103), (0, 99), (0, 91)], 0.75, behind=True),
                *sitter(41 if fox else 42, 46, 1, 8.0, tilt=-32 if fox else -28, lean=0.3, paw=(48, 80), lift=(1, -0.3), far=True, whiskers=False))
    nuz = animal(*sitter(31 if fox else 33, 55, 1, 8.0, tilt=0, lean=0.3, paw=(48, 82), lift=(1, -0.3), far=False, whiskers=False),
                 tail([(10, 101), (17, 106), (29, 106), (36, 103)], 0.75))
    return [up, mirror(nuz, dx=0)]


@letter("B")
def _B():   # two curled up on a little cat tree (fox: a rock ledge), heads toward the post, round backs
            # making the bowls: one on the shelf, a bigger one below
    if ANIMAL == "fox" and "--fox-b-loaf" not in sys.argv:   # P4 r4: loaves are a cat pose -- foxes lying down, heads
        # toward the rock, forepaws out in front, the brush wrapped round along the floor in front of them;
        # their round backs and rumps make the bowls
        up = animal(*lier(29, 43, -1, length=30, g=60, r=7.2, tilt=-6, sleep=False, far=False),
                    tail([(58, 55), (62, 60.5), (54, 62.5), (42, 62.5), (33, 60)], 0.8))
        low = animal(*lier(30, 88, -1, length=38, g=104, r=7.6, tilt=4, sleep=True, far=False),
                     tail([(68, 98), (73, 104), (62, 106.5), (46, 106.5), (34, 104)], 0.9))
        return [rocks(21, 34, bottom=104, w=10, ledges=[(61, 72)]), up, low]
    if ANIMAL == "dog" and "--dog-b-lie" in sys.argv:   # P4 puppy r2 HIGH: tapering rumps, no round bowls
        up = animal(*lier(30, 44, -1, length=30, g=61, r=7.2, tilt=-4, far=False),
                    tail([(58, 54), (64, 52), (68, 48)], 0.9))
        low = animal(*lier(31, 87, -1, length=38, g=104, r=7.8, tilt=4, sleep=True, far=False),
                     tail([(68, 97), (74, 95), (78, 91)], 0.95))
        return [post(20, 37, w=5), plank(14, 74, 61, 4.5), up, low]
    stem = [rocks(21, 37, 64, 70)] if ANIMAL == "fox" else [post_for(22, 37), shelf_for(18, 64, 64)]
    if ANIMAL == "devil":   # P4 devil r3 HIGH: loaves -- two imps lying with forelegs out toward the trunk, tails curled
        up = animal(*lier(31, 43, -1, length=30, g=61, r=7.2, tilt=-4, far=False),
                    tail([(58, 56), (64, 60), (65, 67), (61, 71)], 0.85))     # hanging down over the branch end
        low = animal(*lier(32, 87, -1, length=38, g=104, r=7.6, tilt=4, sleep=True, far=False),
                     tail([(69, 99), (73, 104), (64, 106), (54, 105.5)], 0.9))  # curled round along the floor
        return [post(20, 37, w=5), plank(14, 74, 59.5, 5), up, low]
    dx = 4 if ANIMAL == "devil" else 0   # (the devil's long muzzle must not reach into the trunk)
    return stem + [loaf(52 + dx, 52, 32, 19, -1), loaf(55 + dx, 89, 42, 25, -1, sleep=True)]


@letter("D")
def _D():   # sitting facing its post (fox: a tree), the round back making the bowl, tail round the bottom
    hx = 41 if ANIMAL in ("fox", "devil") else 37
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
                       tail([(70, 40), (77, 48), (79, 61), (76, 72), (68, 78), (58, 79), (52, 76)], 1.0))]
    if ANIMAL == "dog":   # a puppy curled up like a loaf on a garden bench by the fence post: its round body is the bowl
        return [post(20, 37, w=5), plank(14, 76, 71, 4.5), loaf(50, 55, 46, 31, -1, sleep=True)]
    stem = [post(22, 38), plank(17, 72, 46, 4.5)]
    return stem + [animal(*lier(31, 34, -1, length=39, g=46, sleep=True, far=False),
                          tail([(70, 40), (76, 47), (78, 60), (75, 71), (66, 77), (55, 77), (48, 73)], 1.3))]


@letter("R")
def _R():   # asleep on the top platform (fox: on top of a rock outcrop), its tail curling down the right side
            # and back along the shelf below to close the bowl; a ramp (fox: a leaning slab) is the R's leg
    if ANIMAL == "fox":   # the leg: a fallen log leaning against the rock
        return [log(88, 102, 30, 70, 7.5), rocks(21, 46, bottom=104, w=9, ledges=[(46, 64)]),
                animal(*lier(31, 34, -1, length=39, g=46, sleep=True, far=False),
                       tail([(70, 40), (77, 47), (80, 59), (75, 70), (63, 76), (44, 77), (33, 75)], 1.0))]
    elif ANIMAL == "dog":   # like the P, an agility ramp running up to the bench is the R's leg
        return [ramp(90, 104, 64, 73, 7), post(20, 37, w=5), plank(14, 70, 71, 4.5), loaf(48, 55, 44, 31, -1, sleep=True)]
    else:
        stem = [ramp(46, 78, 86, 104, 5), post(22, 38), plank(17, 72, 46, 4.5), plank(17, 64, 74, 4.5)]
    tk = 1.05 if ANIMAL == "fox" else 1.25
    return stem + [animal(*lier(31, 34, -1, length=39, g=46, sleep=True, far=False),
                          tail([(70, 40), (76, 46), (78, 58), (75, 68), (67, 73), (58, 73)], tk))]


CF_FORE = {   # P5: a foreleg from the shoulder lying under the chin, the paw just past it (C and G less tube-like)
    "fox C": [(52, 49.5), (60, 60.8), (70, 66.3), (79.5, 68.3)], "cat C": [(52, 48), (61, 57.5), (71, 61.5), (81, 63)],
    "fox G": [(48, 49.5), (55, 59.3), (65, 64.3), (74.5, 66)], "cat G": [(48, 48), (57, 56.5), (67, 60), (77, 61)]}


def cf_clean(a):
    """P5 C/G touches: no toe scribbles under the nose, the cat's white muzzle kept inside the head, the fox's white tail
    tip wrapped across the whole tail."""
    if "--cf-p4" not in sys.argv and ANIMAL in ("fox", "cat"):
        for r_ in a.recs:
            r_.pop("toes", None)
            if r_["kind"] == "tail":
                r_["tipw"] = 20
        a.clip_white, a.cf = ANIMAL == "cat", True
    return a


def CF(which):
    return {} if "--cf-p4" in sys.argv or ANIMAL not in ("fox", "cat") else dict(paws=False, fore=CF_FORE[which])


@letter("C")
def _C():   # curled up asleep, seen from the side: a compact body across the top (haunch and folded hind
            # foot at the top left, head resting at the top right with its paws under the chin), the tail
            # sweeping round the left and along the bottom (fox: the big brush)
    fox = ANIMAL == "fox"
    if "--sidecurl" not in sys.argv:   # P4: curled up asleep seen from above, in a hollow of leaves (cat: on a
                                        # half-moon cushion), the open side of the curl free
        if fox:
            return [bed(52, 69, 44, 40, arc=(-40, 40)) if "--cf-p4" in sys.argv else bed(46, 66, 46, 42, arc=(-68, 74)), cf_clean(animal(*curled(52, 67, 27, 30, -45, -155, -318, head_facing=1, head_tilt=28, tail_k=1.55, **CF("fox C"))))]
        return [bed(52, 69, 44, 40, arc=(-40, 40)), cf_clean(animal(*curled(52, 67, 26, 30, -45, -225, -330, head_facing=1, head_tilt=28, tail_k=1.2, **CF("cat C"))))]
    if "--look" in sys.argv:   # tried (P4): lying facing left, looking back -- reads L with a giraffe neck
        return animal(*looker(52, f=-1, length=50, head_at=(43, 44), tilt=14, tail_pts=[(78, 98), (86, 103), (93, 99), (95, 90)]))
    if "--oldcurl" not in sys.argv:   # (both animals) lying curled on its side on the floor: back = the C's arc, hind legs along the floor
        if fox:   # P4: a shorter, chunkier arch with a deep chest and the white bib showing under the bowed head
            return animal(*side_curl(56, 74, 24, 20, 132, 288, r=9.5, head_tilt=40, head_d=2, legs="--flegs" in sys.argv, bib=True, chest=1.25, k=1.1,
                                     hind=(0.8, 0.8), tail_pts=[(20, 104), (36, 106), (56, 106), (74, 105), (82, 100), (83, 94)]))
        return animal(*side_curl(56, 72, 24, 22, 132, 298, r=9, head_tilt=34, head_d=-1,
                                 tail_pts=[(20, 104), (36, 106), (56, 106), (74, 105), (82, 100), (83, 94)]))
    return animal(*curled(52, 67, 27, 30, -45, -155, -318, head_facing=1, head_tilt=28, tail_k=1.55 if fox else 1.4))


@letter("E")
def _E():   # sitting upright with its back against its post (fox: a tree trunk), the post the E's stem; a perch
            # board on top of the post (fox: a branch) is the top bar, a paw raised to bat the middle bar, the tail
            # curled forward along the floor the bottom bar
    fox = ANIMAL == "fox"
    k = 0.7 if ANIMAL == "devil" else 0.8   # (the devil's horns must stay under the bar)
    stem = [tree(17, 37, w=6.5), branch(19, 72, 39, 5)] if fox else [post(18, 37, w=5), plank(10, 70, 34, 4.5)]
    if ANIMAL == "dog":
        stem = [post(18, 33, w=5), plank(2, 72, 38, 4.5)]   # a fence: the top rail runs past the post   # the bottom bar is its stick lying on the floor in front of it (no ruler-long tail)
        a = animal(*sitter(40, 42, 1, 9.6, tilt=-4, paw=(70, 64), elbow=(13, 7), lean=0.0, haunch=0.95, arm=1.15),
                   tail([(24, 101), (17, 104), (11, 101)], 0.9))
        return stem + [place(a, k, 24, 104, 25, 104), stick(92, 101, 34, 101.5, 4.6, twig=0.25)]
    a = animal(*sitter(40, 42, 1, 9.6, tilt=-4, paw=(70, 64), elbow=(13, 7), lean=0.0, haunch=0.95, arm=1.15),
               tail([(24, 101), (40, 106), (66, 106), (86, 102)], 0.9 if fox else 1.05))
    return stem + [place(a, k, 24, 104, 25 + (1 if fox else 0), 104)]


@letter("F")
def _F():   # like the E without the bottom bar: under the perch board (fox: branch) on its post, a paw held up
            # (the middle bar), the tail tucked round its feet
    fox = ANIMAL == "fox"
    k = 0.7 if ANIMAL == "devil" else 0.8   # (the devil's horns must stay under the bar)
    stem = [tree(17, 37, w=6.5), branch(19, 72, 39, 5)] if fox else [post(18, 37, w=5), plank(10, 70, 34, 4.5)]
    a = animal(*sitter(40, 42, 1, 9.6, tilt=-6, paw=(68, 59), elbow=(14, 5), lean=0.0, haunch=0.9, arm=1.15),
               tail([(24, 101), (16, 104.5), (10, 101), (9, 93)] if ANIMAL == "devil" else [(24, 101), (33, 105.5), (45, 105.5), (52, 102)],
                    0.8 if fox else 0.95))   # (devil: the spade tail curls up behind, so it shows)
    return stem + [place(a, k, 24, 104, 25 + (1 if fox else 0), 104)]


@letter("G")
def _G():   # curled up asleep like the C, the tail tip curling in at the right to make the bar
    fox = ANIMAL == "fox"
    if "--sidecurl" not in sys.argv:   # P4: from above like the C; the tail tip curls in at the right as the bar
        if fox:
            return [bed(52, 70, 44, 40, arc=(-62, -8)) if "--cf-p4" in sys.argv else bed(46, 67, 46, 42, arc=(-68, 52)), cf_clean(animal(*curled(52, 70, 27, 30, -62, -160, None, head_facing=1, head_tilt=20, tail_k=1.45 if "--cf-p4" in sys.argv else 1.28, **CF("fox G"),
                                     tail_pts=[(25, 76), (31, 95), (50, 104), (68, 100), (79, 91), (79, 83), (69, 81), (57, 82)] if "--cf-p4" in sys.argv else
                                     [(25, 76), (30, 94), (48, 105), (68, 103), (82, 96), (84.5, 88), (76, 83), (61, 84)])))]
        return [bed(52, 70, 44, 40, arc=(-62, -8)), cf_clean(animal(*curled(52, 70, 26, 30, -62, -225, None, head_facing=1, head_tilt=20, tail_k=1.2, **CF("cat G"),
                                 tail_pts=[(44, 102), (60, 103), (74, 97), (80, 88), (75, 82), (64, 81), (56, 82)])))]
    if "--oldcurl" not in sys.argv:   # (both animals) lying on its side like the C; the tail comes up the right side and turns in as the bar
        if fox:   # like the C; the brush comes up the right side and runs in level at mid-height as the bar
            return animal(*side_curl(56, 74, 24, 20, 132, 288, r=9.5, head_tilt=40, head_d=2, legs=False, bib=True, chest=1.25, k=1.1,
                                     tail_pts=[(20, 104), (40, 106), (62, 106), (80, 103), (88, 96), (86, 89), (77, 87), (67, 87.5), (59, 89)], tail_k=0.95))
        return animal(*side_curl(56, 72, 24, 22, 132, 296, r=9, head_tilt=30, hind=(0.85, 0.85), head_d=-1, fore=False,
                                 tail_pts=[(22, 101.5), (40, 103), (62, 103), (79, 100), (86, 91), (85, 82), (78, 78), (68, 77.5), (60, 78.5)], tail_k=1.15))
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
    return animal(*front_sitter(50, 44 if ANIMAL != "fox" else 49, r=8.5 if ANIMAL != "fox" else 9))


@letter("J")
def _J():   # sitting tall facing left, its tail swept round in front and curling up
    return animal(*sitter(60, 44, -1, 9, tilt=4),
                  tail([(68, 101), (56, 106), (38, 106), (26, 100), (24, 90)], 0.9))


@letter("K")
def _K():   # a long stretch against its post (fox: a tree): rump up at the post, back sloping down to the
            # chest, forelegs stretched flat along the ground (the K's leg), tail raised up to the right (the arm)
    fox = ANIMAL == "fox"
    if fox and "--fox-k-sit" in sys.argv:   # tried (P4): sitting looking up -- one diagonal, no K vertex   # P4: a fox doesn't arch its brush forward over its back (scorpion): it
        # sits with its back to the tree, leaning forward, head stretched up and out sniffing the air (the K's arm),
        # one foreleg reaching forward down to the ground (the K's leg), the brush lying along the floor behind
        a = animal(tail([(30, 100), (22, 105), (12, 105), (5, 101)], 0.85),
                   *sitter(58, 40, 1, 8.6, tilt=-45, lean=0.0, reach=-6, haunch=1.0, front=(82, 99)))
        return [tree(19, 37, w=6.5), a]
    kt = ([(31, 55), (39, 46), (51, 40), (63, 35), (75, 30)] if fox else [(31, 55), (35, 46), (43, 39), (54, 36), (64, 32), (71, 26)]
          if ANIMAL == "dog" else [(31, 55), (40, 45), (56, 39), (71, 37), (78, 41)])
    cat = animal(tail(kt, 1.0 if fox else 0.9 if ANIMAL == "dog" else 1.3, behind=True),   # fox: brush raised up and back (no forward scorpion curl)
                 body_ell(32, 60, 10, 10.5, centre=-120, thigh=-20),
                 leg((33, 64), (39, 78), (33, 91), (34, 99), w=(4.8, 3.6, 3, 2.7), paw=(42, 104), far=True, sock=0.82),
                 leg((31, 64), (36, 78), (29, 91), (30, 99), w=(5.4, 3.8, 3, 2.8), paw=(38, 104), sock=0.82),
                 tube([(35, 59), (48, 72), (60, 85)], [9.5, 7.4, 8.5]),
                 body_ell(62, 89, 8.5, 8, stripes=False),
                 leg((64, 94), (73, 100.5), w=(3.6, 2.8), paw=(83, 103), far=True),
                 leg((61, 95), (70, 101), w=(3.8, 2.9), paw=(80, 104)),
                 tube([(63, 86), (68, 82)], [6.5, 6]),
                 head(71, 79, 7.8, 1, tilt=-4))
    return [post_for(20, 38), cat]


@letter("L")
def _L():   # lying down like a sphinx facing right, tail straight up behind
    if ANIMAL == "fox":   # P4: a fox carries its brush low -- lying at the foot of a tree (the stem), the brush
                          # curled round in front of the trunk's base
        return [tree(19, 37, w=6.5), animal(tail([(38, 95), (30, 102), (20, 105.5), (11, 104), (6, 98)], 0.9),
                                            *lier(72, 78, 1, length=39))]
    if "--cat-l-tail" in sys.argv:   # P4: a lying cat with its tail bolt upright read as unnatural (both reviewers)
        return animal(tail([(34, 94), (24, 82), (20, 66), (23, 51), (30, 42), (37, 41)], 1.05, behind=True),
                      *lier(70, 78, 1, length=39))
    stem = pitchfork(19, 35) if ANIMAL == "devil" else post(19, 37, w=5)   # devil: its pitchfork stuck in the ground
    return [stem, animal(tail([(38, 95), (30, 102), (20, 105), (11, 104), (8, 98)], 1.0), *lier(72, 78, 1, length=39))]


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
    hp = body_ell(X(1), 57, 10.8 if PUP5 else 12, 12 if PUP5 else 12.5, 0, centre=-90 - 40 * f, edge=(-5, 75) if PUP5 else (-40, 100) if f > 0 else (80, 220))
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


WIDTH = {"M": 150, "W": 150}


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
        return [tree(20, 37, w=6.5), fox]
    if ANIMAL == "dog" and "--dog-n-jump" not in sys.argv:   # P4 puppy r4: rearing read as kangaroo/weasel (both) --
        # the upward stretch: forelegs straight (the stem), back sloping down to the hips (the diagonal), tail up (right stem)
        return animal(*up_stretch(tail_pts=[(70, 86), (76, 74), (79, 58), (82, 42), (85, 38)]))
    if ANIMAL == "dog":   # a puppy jumping up at the fence post, both forepaws hooked over its top, peering over
        parts, X = rearer(39, 38, -1, r=7.8, tilt=-14, stretch=6)
        pup = animal(*parts,
                     leg((41, 58), (33, 55), (26, 50), w=(4.6, 3.8, 3.2), paw=(22, 51), far=True, lift=(-0.6, 0.6)),
                     leg((43, 56), (35, 53), (28, 48), w=(4.8, 4.0, 3.3), paw=(24, 49.5), lift=(-0.6, 0.6)),
                     tail([(62, 90), (71, 79), (75, 62), (80, 44), (84, 40)], 1.1, behind=True))
        return [post(21, 44, w=5.5), pup]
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
    if "--sidecurl" not in sys.argv:   # P4: curled up asleep seen from above, on a hollow of leaves (cat: a round cushion)
        if fox:
            return [bed(50, 69, 44, 40), animal(*curled(50, 67, 27, 31, -60, -165, -368, tail_k=1.5))]
        return [bed(50, 69, 44, 40), animal(*curled(50, 67, 26, 30, -58, -235, -375, tail_k=1.2))]
    if not fox:   # lying on its side like the C, the head drooping down the right side onto the curled tail
        return animal(*side_curl(51, 69, 23, 24, 132, 338, r=9, head_tilt=76, hind=(0.88, 0.92), k=0.82, leg_dy=6, fore=False, head_d=1.5,
                                 tail_pts=[(22, 101.5), (40, 103), (62, 103), (79, 101), (88, 94), (90, 84), (86, 75), (79, 71)], tail_k=1.15))
    return animal(*curled(50, 67, 27, 31, -60, -165, -368, tail_k=1.5 if fox else 1.4))


@letter("Q")
def _Q():   # curled like the O, but the head hangs down the right side with the chin on its paws, and the
            # tail goes round the left and the bottom and sweeps out past the ring at the bottom right
    fox = ANIMAL == "fox"
    if "--sidecurl" not in sys.argv:   # P4: the O curl from above on its bed, the tail tip crossing out past the bed
        if fox:
            return [bed(50, 69, 42, 38), animal(*curled(50, 67, 27, 31, 4, -165, None, tail_k=1.45, head_facing=1, head_tilt=38,
                                  tail_pts=[(23, 80), (30, 97), (46, 104), (62, 104), (75, 101), (86, 102), (94, 106), (98, 109)]))]
        return [bed(50, 69, 42, 38), animal(*curled(50, 67, 26, 30, 2, -235, None, tail_k=1.2, head_facing=1, head_tilt=40,
                                 tail_pts=[(50, 101), (64, 100), (75, 97), (86, 101), (94, 107), (99, 106)]))]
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
    if ANIMAL == "dog" and "--dog-s-sit" not in sys.argv:   # P4 puppy r4: the look-back sitter = hump (both, HIGH) --
        # asleep stretched out in a lazy S on a rug, seen from above
        return [rug(48, 72, 46, 34), animal(*s_sleeper())]
    return animal(*sitter(30, 52, -1, 8.4, lean=0.55, haunch=1.0, look=(54, 47, 1, -6) if ANIMAL == "dog" else (54, 44, 1, 2),
                          chest=0.78 if ANIMAL == "dog" else 1.0),
                  tail([(76, 99), (66, 103.5), (48, 104), (30, 103), (19, 98), (15, 89)], 1.1 if fox else 1.0))


@letter("T")
def _T():   # two lying back to back along a shelf on a post (fox: a log across a stump), rump to rump in the
            # middle; one tail hangs down in front of the post as the stem, the other lies curled on the shelf
    fox = ANIMAL == "fox"
    if ANIMAL == "dog":   # P4: a puppy sitting up straight (front view), a long fetched stick held crosswise in its mouth
        return [animal(*front_sitter(50, 47, r=8.6)), stick(5, 54, 95, 53.5, 5.2)]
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
        end = 43 if ANIMAL == "devil" else 51   # (devil: the spade tips must not knot together)
        return animal(*sitter(20, 47, 1, 8.3, tilt=-22 if v == 0 else -16, haunch=0.88, far=True),
                      tail([(11, 100), (20, 105.5), (36, 106.5), (end, 104)], k))
    return [one(0), mirror(one(1), dx=-1)]   # two animals: separate outlines, the right one in front


@letter("V")
def _V():   # P4: two sitting back to back, each leaning out and looking away, their haunches together at the
            # bottom (the V's point), backs sloping up and apart; tails wrapped round their own front paws
    if "--v-pair" in sys.argv:   # P4 r3: back-to-back sitters tilted ~40 degrees -- would topple (both reviewers)
        return v_pair()
    if "--v-groom" in sys.argv:   # P4 r4-r6 (cat), r7 HIGH: leg from the back, head blob, lopsided U
        return animal(*groomer())
    if ANIMAL == "fox" and "--v-dive" in sys.argv:   # P4 r7: mousing dive -- stick legs, "slingshot" (P4 r6: groomer = cat, not fox)
        # a fox mousing: dived head first into a snow drift, hind legs kicked up one side, brush up the other
        return [animal(*diver(hip=(48, 86), snow_at=(50, 92), legs=((14, 36), (22, 32)), brush=(86, 32))), snow(50, 22, 89)]
    # the Phase 3 V (finished per both P3 r7 reviewers): sitting leaning out to the left, tail held up to the right
    return animal(*sitter(26, 45, -1, 8.5, tilt=-10, lean=0.3),
                  tail(V_TAIL_P3, (1.0 if ANIMAL == "fox" else 1.3), behind=True))


V_TAIL = [(51, 96), (61, 86), (66, 73), (70, 58), (76, 45), (82, 39)]
V_TAIL_P3 = [(51, 96), (60, 84), (67, 70), (72, 56), (78, 40)]
if ANIMAL in ("dog", "devil"):   # a puppy's / imp's raised tail curves (not a ruler-straight spike)
    V_TAIL_P3 = [(51, 96), (62, 86), (66, 72), (68, 58), (73, 46), (80, 40)]


def groomer(f=1, r=8.6, hip=(48, 89), sh=(19, 58), head_at=(31, 51), tilt=62, foot=(80, 36), tail_side=-1, hold=False, base="narrow"):
    """Sitting on its rump grooming, one hind leg raised straight up in the air (the cat's "cello" pose), facing
    the leg (f = 1: the leg up to the right): the back leans up and away from the leg to the shoulders, the head
    bent toward the raised thigh, one forepaw holding the leg, the other hind leg stretched along the floor,
    the tail along the floor behind. The back and the raised leg make a V."""
    fox = ANIMAL == "fox"
    hx, hy = hip
    sx, sy = sh
    X = lambda x: hx + f * (x - hx)    # positions are given for f = 1 and mirrored about the hip for f = -1
    parts = []
    if base == "wide":   # P4 r4: tail and far hind leg along the floor, foreleg propping behind -- a wide holed base (reads A/4)
        parts.append(tail([(X(hx - 9), 99), (X(hx - 20), 104.5), (X(hx - 33), 104.5), (X(hx - 42), 100)], 0.85 if fox else 1.0))
        parts.append(leg((X(hx + 4), hy + 6), (X(hx + 13), 100), (X(hx + 21), 102), w=(4.8, 3.4, 2.8), paw=(X(hx + 29), 104), far=True, lift=(f, 0.1)))
        parts.append(leg((X(sx + 1), sy + 4), (X(sx - 4), sy + 24), (X(sx - 6), 99), w=(4.2, 3.4, 2.9), paw=(X(sx - 14), 104), far=True, stand=True))
    else:   # the tail curled tight round the haunch, the far hind leg folded under, the far foreleg propping close
            # behind the haunch: the base comes to a rounded point (the V's bottom)
        parts.append(tail([(X(hx - 6), 97), (X(hx - 12), 103), (X(hx - 4), 106), (X(hx + 8), 105.5), (X(hx + 15), 102)], 0.75 if fox else 0.9))
        parts.append(leg((X(sx + 1), sy + 4), (X(sx - 1), sy + 22), (X(hx - 13), 97), w=(4.2, 3.4, 2.9), paw=(X(hx - 20), 101), far=True, lift=(-f, 0.6)))
    parts.append(tube([(X(hx - 2), hy - 2), (X((hx + sx) / 2 - 1), (hy + sy) / 2), (X(sx), sy)], [12.5, 10, 9.5]))
    hp = body_ell(X(hx), hy, 15, 14, -20 * f, centre=-90 - 60 * f, edge=(-40, 120) if f > 0 else (60, 220))
    parts.append(hp)
    ch = body_ell(X(sx + 2), sy + 3, 9, 10.5, 30 * f, stripes=False)
    parts.append(ch)
    parts.append(tube([(X(sx), sy), (X(head_at[0] - 2), head_at[1] + 5)], [8.5, 6.8]))
    # the raised hind leg: thigh from the hip, knee, long shin and hock pointing up, the foot at the top
    fx, fy = foot
    kx, ky = hx + (fx - hx) * 0.36 + 4, hy + (fy - hy) * 0.36
    ax, ay = hx + (fx - hx) * 0.78, hy + (fy - hy) * 0.78
    th = body_ell(X(hx + 9), hy - 9, 8.5, 13, 32 * f, centre=-90 + 60 * f, edge=(-150, -10) if f > 0 else (190, 330))
    parts.append(th)
    parts.append(leg((X(hx + 10), hy - 10), (X(kx + 2), ky), (X(ax), ay), w=(5.6, 4.0, 3.5), paw=(X(fx + 3), fy - 8), lift=(f * 0.75, -0.7), root=th))
    if hold:   # the near forepaw holding the raised leg
        hx2, hy2 = hx + (fx - hx) * 0.42, hy + (fy - hy) * 0.42
        parts.append(leg((X(sx + 4), sy + 6), (X(sx + 8), sy + 17), (X(hx2 - 3), hy2 + 3), w=(4.0, 3.2, 2.7), paw=(X(hx2 + 3), hy2 - 1),
                         lift=(f, -0.5), root=ch))
    parts.append(head(X(head_at[0]), head_at[1], r, f, tilt=f * tilt))
    return parts


def snow(cx=50, w=22, top=93, bottom=104):
    """A snow drift (the fox's mousing dive): a soft white mound with a cool outline and sparkle ticks."""
    pts = [(cx + w * math.cos(a), bottom - (bottom - top) * max(0.0, math.sin(a)) ** 0.8 - 0.8 * math.sin(5 * a))
           for a in [math.pi * k / 40 for k in range(41)]]
    pts += [(cx - w - 3, bottom + 0.5), (cx + w + 3, bottom + 0.5)][::-1]
    lines = " ".join(_d([(cx + dx, top + dy), (cx + dx + 2.5, top + dy - 0.6)]) for dx, dy in ((-12, 4), (-3, 2.5), (7, 4.5), (14, 7)))
    return Prop(poly(pts), lines, fill="#f6f9fc", stroke="#7d93aa", line_col="#b8c8d8", shade=poly([(cx - w, bottom - 3), (cx + w, bottom - 3), (cx + w, bottom), (cx - w, bottom)]),
                shade_col="#dde7f1")


def diver(hip=(48, 72), snow_at=(50, 99), legs=((20, 33), (30, 30)), brush=(82, 30), k=1.0):
    """A fox mousing: it has leapt and dived head first into the snow, so only its back half shows -- the body
    rising out of the drift, the hind legs kicked up and out to one side, the brush up the other. No head: it is
    in the snow (the snow drift is drawn in front by the caller)."""
    hx, hy = hip
    sx, sy = snow_at
    parts = [tail([(hx + 4, hy - 2), (hx + 12, hy - 12), ((hx + brush[0]) / 2 + 6, (hy + brush[1]) / 2 - 2), (brush[0] - 4, brush[1] + 6), brush], 1.0 * k,
                  behind=False)]
    # far hind leg (higher, more upright), body, haunch, near hind leg
    (fx, fy), (nx_, ny_) = legs
    parts.append(leg((hx - 2, hy - 3), (hx - 1 + (nx_ - hx) * 0.25, hy - 14), (nx_ + 4, ny_ + 8), w=(4.6, 3.4, 2.8), paw=(nx_ - 2, ny_ - 6), far=True,
                     lift=(-0.4, -1)))
    parts.append(tube([(sx, sy + 2), ((sx + hx) / 2, (sy + hy) / 2 + 2), (hx, hy)], [8.5, 8.0, 10.5]))
    hp = body_ell(hx, hy - 2, 11, 11.5, 20, centre=-150, edge=(110, 230))
    parts.append(hp)
    parts.append(leg((hx - 4, hy - 5), (hx - 10, hy - 4 + (fy - hy) * 0.15), (fx + 7, fy + 9), w=(5.4, 3.8, 3.0), paw=(fx - 2, fy - 4), lift=(-0.7, -0.8),
                     root=hp))
    return parts


def roller(f=-1, g=104, r=8.2, fore=((6, 44), (49, 38)), hind=((53, 38), (95, 44))):
    """Rolling on its back (playing): the back on the floor, all four legs up in the air, splayed -- forelegs
    a V at the chest, hind legs a V at the hips (a W), the head on the floor at one end, the tail along the
    floor at the other. f: which end the head is at (-1 = left)."""
    fox = ANIMAL == "fox"
    X = lambda x: 50 + (x - 50) * (-f)    # coordinates written for the head at the left (f = -1)
    parts = []
    parts.append(tail([(X(72), g - 8), (X(82), g - 2), (X(92), g - 2), (X(98), g - 7)], 0.85 if fox else 1.0))
    (f0, f1), (h0, h1) = fore, hind
    # far legs first (darker): the foreleg reaching back up-left, the hind leg up-right
    mid = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    def limb(root, tip, dx, far, w, rt=None):
        e = mid(root, tip, 0.45)
        return leg((X(root[0]), root[1]), (X(e[0] + dx), e[1]), (X(tip[0] + (3 if tip[0] < root[0] else -3)), tip[1] + 9),
                   w=w, paw=(X(tip[0]), tip[1] - 3), lift=((-0.5 if tip[0] < root[0] else 0.5) * -f, -1), far=far, root=rt)
    parts.append(limb((32, g - 14), f0, -2, True, (4.2, 3.3, 2.8)))
    parts.append(limb((66, g - 14), h1, 2, True, (4.8, 3.6, 3.0)))
    parts.append(tube([(X(26), g - 10), (X(40), g - 9), (X(56), g - 9), (X(68), g - 10)], [9.5, 9, 9, 10.5]))
    hp = body_ell(X(66), g - 11, 11.5, 10, 0, centre=-90, edge=(200, 340) if f < 0 else (200, 340))
    parts.append(hp)
    ch = body_ell(X(30), g - 11, 10, 9.5, stripes=False)
    parts.append(ch)
    parts.append(patch(_I(U(ell(X(36), g - 15, 11, 4.5), ell(X(52), g - 15, 9, 4)), U(ch, hp, ell(X(46), g - 12, 14, 6)))))
    # near legs: foreleg up-right, hind leg up-left, paws curled over
    parts.append(limb((34, g - 14), f1, 2, False, (4.4, 3.4, 2.8), ch))
    parts.append(limb((62, g - 15), h0, -2, False, (5.4, 3.8, 3.0), hp))
    parts.append(head(X(14), g - 12, r, f, tilt=-f * 150))
    return parts


def v_one(hx=24, hy=45, tilt=-6, lean=0.42, r=8.5, look_up=False):
    """One half of a back-to-back V: sitting facing left, leaning out, its tail wrapped forward round its paws."""
    fox = ANIMAL == "fox"
    return animal(*sitter(hx, hy, -1, r, tilt=tilt, lean=lean, haunch=0.92),
                  tail([(hx + 28, 101), (hx + 18, 105.5), (hx + 4, 105.5), (hx - 8, 102), (hx - 12, 96)], 0.8 if fox else 0.95))


V_HX = 15


def v_pair(k=1.0, cx=50, base=104, tilts=(-6, -14), gap=1.5):
    """Two sitting back to back (each a v_one), scaled by k about their feet, centred on cx, feet at y = base."""
    a = v_one(hx=V_HX, tilt=tilts[0])
    b = mirror(v_one(hx=V_HX, tilt=tilts[1]))
    if k == 1.0 and cx == 50 and base == 104:
        return [a, b]
    return [place(a, k, 50, 104, cx - gap * k, base), place(b, k, 50, 104, 100 - (cx + gap * k), base)]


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
                      tail(V_TAIL, (1.0 if ANIMAL == "fox" else 1.3), behind=True))
    if "--w-vv" in sys.argv:   # P4 r2: two V-pose animals in a row read as "VV" (both reviewers)
        return [place(v(-6), 0.9, 50, 104, 36, 104), place(v(-26), 0.9, 50, 104, 106, 104)]
    if "--w-roll" in sys.argv:   # P4 r7 HIGH (both): reads as a dead animal / upturned stool
        return animal(*roller())
    if not any(a in sys.argv for a in ("--w-groom", "--w-family")):   # the Phase 3 W (finished per both P3 r7 reviewers)
        def vp(t):
            return animal(*sitter(26, 45, -1, 8.5, tilt=t, lean=0.3), tail(V_TAIL_P3, (1.0 if ANIMAL == "fox" else 1.3), behind=True))
        return [place(vp(-10), 0.92, 50, 104, 38, 104), place(vp(-22), 0.92, 50, 104, 102, 104)]
    if "--w-family" not in sys.argv:   # P4 r3: two grooming face to face, each with a hind leg raised between them:
        # backs = the outer strokes, the two raised legs = the inner strokes meeting at the middle peak
        a = animal(*groomer(tilt=26))
        b = mirror(animal(*groomer(tilt=34)))
        return [place(a, 0.92, 50, 104, 48, 104), place(b, 0.92, 50, 104, 100 - 102, 104)]
    # P4 r2 (rejected r3: tilted sitters, reads \|/): a family -- two adults back to back but apart, leaning
    # out, a youngster sitting upright between them, looking up (the middle peak)
    fox = ANIMAL == "fox"
    kid = animal(*sitter(50, 44, 1, 9, tilt=-12), tail([(36, 101), (44, 106), (58, 106), (66, 102)], 0.8 if fox else 0.95))
    a = v_one(tilt=-6, lean=0.5)
    b = v_one(tilt=-10, lean=0.5)
    return [place(kid, 0.66, 50, 104, 75, 104), place(a, 0.92, 50, 104, 46, 104), place(mirror(b), 0.92, 50, 104, 100 - 104, 104)]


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
    parts.append(leg((px + f * 1, py + 3), (px + f * (9 if PUP5 else 6), py + (9 if PUP5 else 11)), (px - f * 4, 99.5), w=(6.0, 4.2, 3.0) if PUP5 else (5.4, 3.8, 3.0), paw=(px + f * 6, 104), sock=0.78))
    ch = body_ell(cx, cy, 8.8, 10, -20 * f, stripes=False)
    parts.append(leg((cx + f * 1, cy - 2), (cx + f * 7, cy + 4), ((cx + arm[0]) / 2 + f * 3, arm[1] + 4), w=(3.8, 3.1, 2.7),
                     paw=arm, far=True, lift=(f * 1, -0.2)))
    parts.append(tube([(cx - f * 1, cy - 4), ((cx + hx) / 2 + f * 1.5, (cy + hy) / 2 - 1), (hx + f * 2, hy + 4)], [10.4, 10.4, 10.0] if PUP5 else [8.6, 7.2, 6.6]))
    if PUP5:      # a thick nape running from the skull into the back
        parts.append(body_ell(hx + f * 2, hy + 13, 10.5, 11, 0, stripes=False))
    parts.append(ch)
    parts.append(head(hx, hy, r, f, tilt=tilt, whiskers=whiskers))
    parts.append(leg((cx + f * 2, cy - 1 + (3 if PUP5 else 0)), (cx + f * 9, cy + 1 + (3 if PUP5 else 0)), arm, w=(4.0, 3.2, 2.9) if PUP5 else (4.2, 3.3, 2.8), paw=(arm[0] + f * 4, arm[1] - 1),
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
    # (P4 r5 tried shorter necks/torsos -- the top of the X closed up; reverted)
    if ANIMAL == "dog":   # puppies play-boxing up on their hind legs, tails wagging up behind (no tail braced on the floor)
        a = animal(*sparrer(hd=(27, 46), hip=(23, 83), tilt=-26, arm=(57, 56), tail_pts=[(19, 80), (14, 75), (12, 69)]))
        b = animal(*sparrer(hd=(27.5, 47.5), hip=(23, 83), tilt=-20, arm=(63, 61), tail_pts=[(19, 80), (13, 76), (10, 70)]))
        return [a, mirror(b, dx=0)]
    a = animal(*sparrer(hd=(hx, 46), tilt=-30 if fox else -22, arm=(57, 56), tail_pts=[(21, 86), (13, 95), (6, 101), (0, 101), (-2, 96)]))
    b = animal(*sparrer(hd=(hx + 0.5, 47.5), tilt=-24 if fox else -16, arm=(63, 61), tail_pts=[(21, 86), (13, 96), (6, 102), (0, 103), (-3, 99)]))
    return [a, mirror(b, dx=0)]


@letter("Y")
def _Y():   # a youngster (kitten / fox kit) perched on top of a post (fox: a stump), leaning out to the
            # left with its tail held up to the right: the V on the stem
    if not any(a in sys.argv for a in ("--y-pair", "--y-groom", "--y-dive")):   # the Phase 3 Y (LOW from both P4 r1 reviewers)
        kit = animal(*sitter(24, 42, -1, 9, tilt=-10, lean=0.36), tail([(50, 92), (60, 82), (67, 68), (72, 54), (80, 40)], 1.0, behind=True))
        stem = tree(50, 78, w=8) if ANIMAL in ("fox", "dog") else post(50, 78, w=6)
        return [stem, place(kit, 0.74, 52, 104, 50, 80)]
    # P4: two youngsters sitting back to back on top of a stump (cat: a post with a round perch), leaning out:
    # the V pair on the stem
    if "--y-pair" in sys.argv:   # P4 r3: two tilted youngsters on a small top -- precarious, unnatural
        stem = [tree(50, 74, w=9)] if ANIMAL == "fox" else [post(50, 74, w=5.5), plank(36, 64, 72, 4)]
        return stem + v_pair(k=0.62, cx=50, base=73)
    if ANIMAL == "fox" and "--y-dive" in sys.argv:   # P4 r7: the mousing dive -- "headstand", stick legs
        return [animal(*diver(hip=(50, 56), snow_at=(50, 92), legs=((22, 24), (30, 20)), brush=(80, 21))), snow(50, 19, 93)]
    # P4 r3: grooming (the V pose: back and a raised hind leg) on top of a wide stump (cat: a post with a round perch)
    stem = [tree(50, 70, w=10)] if ANIMAL == "fox" else [post(50, 70, w=5.5), plank(30, 70, 68, 4)]
    return stem + [place(animal(*groomer()), 0.66, 47, 104, 50, 69)]


@letter("Z")
def _Z():   # a cat-tree shelf at the top (fox: a fallen branch) with one lying along it looking down, a ramp
            # (fox: a leaning slab of rock) as the diagonal, and one lying along the floor at the bottom
    fox = ANIMAL == "fox"
    shelf = log(4, 47.5, 95, 47.5, 6.5) if fox else plank(6, 94, 45, 4.5, brackets=ANIMAL == "cat")   # cat: a wall shelf on brackets
    # fox: a tree grown at a slant from its roots at the bottom left, a long branch from its top
    rp = leaning_tree(22, 103, 86, 48, 9.5) if fox else ramp(84, 50, 32, 103, 5)
    if ANIMAL == "cat" and "--cf-p4" not in sys.argv:   # P5: a stout slanted scratching post carries the shelf (no wall brackets)
        shelf, rp = plank(6, 95, 45, 5), ramp(85, 49, 33, 98, 8.5)
        rp = [rp]
    top = animal(*lier(78, 31, 1, length=40, g=45 if not fox else 44, tilt=14, far=False),
                 tail([(40, 38), (30, 39), (18, 41), (10, 45), (8, 52)], 0.85 if fox else 1.0, behind=True))
    if fox:
        low = animal(*lier(88, 88, 1, length=38, g=104, far=True, sleep=True), tail([(52, 98), (47, 103), (41, 104.5), (35, 103)], 0.8))
    else:
        low = animal(*lier(24, 88, -1, length=42, g=104, far=True, sleep=True),
                     tail([(64, 97), (76, 101), (88, 100), (97, 96)], 1.0))
    return ([*rp, shelf, low, top] if isinstance(rp, list) else [shelf, rp, low, top])


# ---------------------------------------------------------------------------------------------------------------
# Puppy letters redone in Phase 5 (the Phase 4 ones: --dog-p4)
DOG_LETTERS = {}


def dletter(ch):
    def deco(fn):
        DOG_LETTERS[ch] = fn
        return fn
    return deco


def bone(x0, x1, y, w=2.6):
    """A chewed bone lying (or held) level."""
    r = w * 1.15
    p = U(poly([(x0 + r, y - w), (x1 - r, y - w * 0.92), (x1 - r, y + w * 0.92), (x0 + r, y + w)]),
          *[ell(x + sx * r * 0.25, y + sy * r * 0.85, r, r) for x, sx in ((x0 + r, -1), (x1 - r, 1)) for sy in (-1, 1)])
    return Prop(p, f"M{x0 + r * 2.4},{y - w * 0.3} L{x0 + r * 4.2},{y - w * 0.35} M{x1 - r * 4.4},{y + w * 0.2} L{x1 - r * 3},{y + w * 0.15}", fill="#f3e9d2", stroke="#5e4c38", line_col="#c2ae8a",
                shade=poly([(x0 - r, y + w * 0.35), (x1 + r, y + w * 0.35), (x1 + r, y + w * 3), (x0 - r, y + w * 3)]), shade_col="#dccdae")


def round_sitter(r=9, tilt=0, far=True, tail_pts=None, tail_k=0.85, floor_tail=False, slim=False):
    """A puppy sitting facing left, its back one smooth round curve from the nape to the floor; both forelegs, the
    chest and a hind foot showing."""
    parts = []
    if floor_tail:
        parts.append(tail([(70, 100), (52, 102.5), (30, 102.5), (16, 101)], 0.8, behind=True))
    parts.append(leg((42, 66), (37, 83), (35.5, 99.5), w=(4.6, 3.9, 3.3), paw=(20, 104), far=True, stand=True))
    parts.append(tube([(41, 50), (49, 57), (58, 69), (62, 84), (57, 94)], [8, 10, 12.5, 15.5, 11]) if slim else
                 tube([(41, 50), (52, 55), (61, 68), (62, 84), (57, 94)], [8, 12, 14.5, 15.5, 11]))
    hp = body_ell(61, 88.5, 17, 15.5, 0, centre=-30, thigh=-165)
    parts.append(hp)
    parts.append(leg((58, 98), (46, 99.6), w=(5.2, 4.0), paw=(32, 103), root=hp))
    ch = body_ell(43, 63, 10.5, 14, 14, stripes=False)
    parts.append(ch)
    parts.append(leg((44, 66), (42, 84), (41, 99.5), w=(5.2, 4.4, 3.6), paw=(26, 104), root=ch, stand=True))
    parts.append(head(37, 43, r, -1, tilt=tilt))
    if not floor_tail:
        parts.append(tail(tail_pts or [(76, 94), (74, 102), (63, 105), (51, 104.5)], tail_k))
    a = animal(*parts)
    a.halo = False
    return a


def small_sitter(k, x, g, r=12, tilt=0, wide=1.0):
    from fontTools.pens.transformPen import TransformPen
    a = place(round_sitter(r, tilt), k, 24, 104, x, g)
    if wide != 1.0:      # a plumper pup
        m = a.matrix
        a.matrix = (m[0] * wide, m[1], m[2], m[3], x - 24 * m[0] * wide, m[5])
        a.path = P()
        a.base.draw(TransformPen(a.path.getPen(), a.matrix))
    a.halo = False
    return a


@dletter("B")
def _dB():
    return [post(18, 31, w=5), plank(11, 61, 63.5, 2.8), small_sitter(0.468, 26, 104, wide=1.16), small_sitter(0.468, 26, 63.5, wide=1.16)]


@dletter("P")
def _dP():
    return [post(18, 31, w=5), plank(11, 66, 74, 4.5), small_sitter(0.62, 28, 74)]


@dletter("R")
def _dR():
    return [ramp(86, 104, 54, 77, 7), post(18, 31, w=5), plank(11, 66, 74, 4.5), small_sitter(0.62, 28, 74)]


def beggar(stand=False, x=30):
    """Sitting pretty (or up on its hind legs), facing right: back straight, both forepaws held up in front."""
    parts = []
    if stand:
        parts.append(tail([(x - 6, 80), (x - 16, 83), (x - 22, 74)], 0.8, behind=True))
        parts.append(leg((x + 4, 78), (x + 18, 86), (x + 12, 98.5), w=(5.4, 4.0, 3.0), paw=(x + 27, 104), far=True))
        parts.append(tube([(x + 0.5, 47), (x - 0.5, 58), (x - 2.0, 68), (x - 2, 77)], [8.6, 9.6, 10.2, 10.0]))
        hp = body_ell(x - 1, 77, 11.5, 11.5, 0, centre=-135, thigh=-12)
        parts.append(hp)
        parts.append(leg((x - 1, 79), (x + 9, 88), (x + 0, 98.6), w=(6.4, 4.4, 3.1), paw=(x + 15, 104), root=hp))
    else:
        parts.append(tail([(x - 10, 98), (x - 19, 102.5), (x - 27, 97)], 0.85, behind=True))
        parts.append(leg((x + 3, 91), (x + 23, 84), (x + 17, 98.5), w=(7.0, 4.8, 3.2), paw=(x + 34, 104), far=True))
        parts.append(tube([(x + 1, 47), (x - 0.5, 60), (x - 2.5, 76), (x - 2, 90)], [8.6, 9.6, 10.4, 11.4]))
        hp = body_ell(x - 1, 92, 13, 11.6, 0, centre=-135)
        parts.append(hp)
        parts.append(leg((x + 0, 93), (x + 17, 86), (x + 9, 99), w=(8.0, 5.4, 3.5), paw=(x + 26, 104), root=ell(x - 3, 93, 9, 10)))
    ch = body_ell(x + 3.5, 60, 9.5, 12, -6, stripes=False)
    parts.append(ch)
    parts.append(leg((x + 5, 62), (x + 11, 72), (x + 22, 65), w=(4.4, 3.7, 3.2), paw=(x + 22, 65), lift=(1, 0.5), far=True))
    parts.append(leg((x + 4, 64), (x + 10, 75), (x + 21, 70.5), w=(4.8, 4.0, 3.4), paw=(x + 21, 70.5), lift=(1, 0.5), root=U(ch, ell(x + 5, 65, 8, 8))))
    parts.append(head(x + 2, 44, 9.4, 1, tilt=-4))
    return animal(*parts)


def _with_stick(a):
    """The stick held in the side of the mouth: over the lower jaw, under the upper lip."""
    lip = poly([(30, 30), (60, 30), (60, 45.0), (51.5, 45.4), (47.5, 47.2), (44, 47.8), (30, 47.8)])
    return [a, stick(44.5, 48.0, 86, 45.6, 4.2, twig=0.72), Lip(a, lip)]


@dletter("E")
def _dE():
    return _with_stick(beggar()) + [bone(62, 90, 100, 3.4)]


@dletter("F")
def _dF():
    return _with_stick(beggar(stand=True))


@dletter("T")
def _dT():   # sitting up straight, a long fetched stick crosswise in its mouth (under the lip, over the chin)
    a = animal(*front_sitter(50, 47, r=8.6))
    return [a, stick(5, 56.0, 95, 55.6, 4.6), Lip(a, poly([(43, 44), (57, 44), (56.5, 51), (54.5, 53.6), (50, 54.6), (45.5, 53.6), (43.5, 51)]))]


@dletter("D")
def _dD():
    return [post_for(17, 31), round_sitter(9, 4, slim=True)]


@dletter("M")
def _dM():   # (P4 pose; the heads higher and the tails curled low behind, so the rumps are the top corners)
    a = animal(*bower(19, 1, 8.5, hy=66, tilt=2, tail_pts=[(17, 54), (8, 56), (1, 50), (1, 42)]))
    b = animal(*bower(19, 1, 8.5, hy=68, tilt=6, tail_pts=[(17, 54), (8, 57), (0, 52), (-1, 44)]))
    for r_ in a.recs + b.recs:
        r_.pop("toes", None)
    return [a, mirror(b, dx=61)]


def _v_pup(tilt):
    return animal(*sitter(26, 45, -1, 8.5, tilt=tilt, lean=0.3), tail([(46, 98), (58, 95), (67, 85), (73, 71), (78, 57), (85, 45)], 0.88, behind=True))


@dletter("V")
def _dV():   # (P4 pose; a slimmer tail rooted at the rump)
    return _v_pup(-6)


@dletter("Y")
def _dY():
    pup = animal(*sitter(24, 42, -1, 9, tilt=-10, lean=0.36), tail([(48, 96), (59, 90), (67, 77), (73, 62), (82, 46)], 0.95, behind=True))
    return [tree(50, 79, w=11), place(pup, 0.76, 50, 104, 50, 80.5)]


@dletter("W")
def _dW():
    return [place(_v_pup(-6), 0.9, 50, 104, 34, 104), place(_v_pup(-14), 0.9, 50, 104, 108, 104)]


@dletter("N")
def _dN():
    return animal(*up_stretch(tail_pts=[(68, 88), (76, 77), (80, 64), (83, 51), (90, 41)]))


def flopped(cx=50, r=9.0):
    """A puppy flat on its back seen from above: head at the top, chin up, forelegs and hind legs flung out to the four
    corners, a cream chest and belly, the tail swept out between the hind legs."""
    parts = [tail([(cx, 90), (cx + 2, 98), (cx + 9, 103), (cx + 17, 101)], 0.8, behind=True)]
    for s in (-1, 1):
        parts.append(leg((cx + s * 7, 60), (cx + s * 18, 51), (cx + s * 28, 42), w=(5.4, 4.4, 3.8), paw=(cx + s * 34, 36), lift=(s, -0.95)))
        parts.append(leg((cx + s * 7, 84), (cx + s * 20, 88), (cx + s * 28, 97), w=(7.0, 5.2, 3.9), paw=(cx + s * 34, 103), lift=(s, 0.95)))
    parts.append(tube([(cx, 52), (cx, 62), (cx, 74), (cx, 85)], [9, 11, 10.2, 10.5]))
    parts.append(patch(poly(closed_spline([(cx, 51), (cx + 6.5, 58), (cx + 5.6, 70), (cx + 6.4, 82), (cx, 90), (cx - 6.4, 82), (cx - 5.6, 70), (cx - 6.5, 58)]))))
    parts.append(head(cx, 44, r, view="front"))
    return animal(*parts)


@dletter("X")
def _dX():   # flopped on its back on the rug, seen from above, legs out to all four corners, waiting for a belly rub
    if "--dog-x-box" not in sys.argv:
        return [rug(50, 70, 44, 33), flopped()]
    # (rounds 1-7) play-boxing: the front one's paw on the other's chest (its neck and face stay clear)
    a = animal(*sparrer(hd=(23, 46), hip=(20, 82), tilt=-10, arm=(57, 56), tail_pts=[(15, 83), (6, 79), (0, 70), (0, 60)]))
    b = animal(*sparrer(hd=(23.5, 47.5), hip=(20, 82), tilt=-6, arm=(60, 66), tail_pts=[(15, 83), (6, 80), (-1, 72), (-2, 62)]))
    return [a, mirror(b, dx=5)]


@dletter("Z")
def _dZ():
    top = animal(*lier(78, 29.5, 1, length=40, g=45, tilt=14, far=False), tail([(40, 38), (30, 39), (18, 41), (10, 45), (8, 52)], 1.0, behind=True))
    low = animal(*lier(24, 92.5, -1, length=42, g=104, far=True, sleep=True), tail([(64, 97), (76, 101), (88, 100), (97, 96)], 1.0))
    top.halo = False
    for r_ in top.recs + low.recs:      # no toe ticks on the folded forelegs
        r_.pop("toes", None)
    return [ramp(84, 50, 40, 94, 6), plank(6, 94, 45, 4.5), low, top]


_DB = dict(bulk=1.16, r=10.2)


@dletter("C")
def _dC():
    return [bed(46, 67, 45, 42, arc=(-70, 46)), animal(*curled(52, 68, 25, 28, -48, -205, -330, paws=False, fore=[(51, 50), (61, 61), (72, 66.5), (83, 68.5)], head_facing=1, head_tilt=22, tail_k=1.15, **_DB))]


@dletter("G")
def _dG():
    return [bed(46, 68, 45, 42, arc=(-70, 58)), animal(*curled(52, 70, 25, 28, -60, -210, None, paws=False, fore=[(48, 48), (57, 58.0), (68, 62.5), (78, 63.5)], head_facing=1, head_tilt=18, tail_k=1.15,
                                                       tail_pts=[(34, 98), (52, 104.5), (73, 102), (85, 94), (84, 84), (73, 80.5), (60, 82)], **_DB))]


@dletter("O")
def _dO():
    return [bed(50, 69, 44, 40), animal(*curled(50, 68, 25, 28, -55, -205, -344, paws=False, fore=[(50, 48), (58, 58), (65, 67), (69, 75)], tail_k=1.15, **_DB))]


@dletter("Q")
def _dQ():
    return [bed(48, 67, 45, 41), animal(*curled(50, 68, 25, 28, -30, -205, None, tail_k=1.15, head_facing=1, head_tilt=38, paws=False, fore=[(50, 51), (56, 64), (65, 73), (75, 80)],
                                        tail_pts=[(34, 98), (52, 102), (70, 97), (84, 101), (97, 108)], **_DB))]


# ---------------------------------------------------------------------------------------------------------------
# Skeleton (human-ish, spooky): its own rig. A pose is a set of joints; each bone is drawn as its own ivory shape
# with a dark outline, back to front.
BONE = dict(fill="#efe7d4", shade="#d5cab3", hi="#fbf8f0", line="#2b241f", dark="#2a2320")


class Bones:
    """One skeleton (or a bony prop): a list of (path, kind) drawn in order; kind 'bone' = ivory with an outline,
    'dark' = a dark hole drawn over the bones (sockets, gaps), 'line' = an svg stroke d."""
    def __init__(self):
        self.items = []
        self.flip, self.dx = False, 0

    def add(self, path, kind="bone"):
        self.items.append((path, kind + "f" if getattr(self, "far", False) and kind in ("bone", "small") else kind))   # ...f: a far limb, darker

    @property
    def path(self):
        return U(*[p for p, k in self.items if k in ("bone", "small", "bonef", "smallf")])


def _bone_shape(p, q, w, knob=1.0):
    """A long bone from p to q: a shaft slightly waisted in the middle, each end a double knob."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    k = min(1.0, ln / 10)
    shaft = poly([(x0 + ux * w * 0.6 + nx * w * 0.75, y0 + uy * w * 0.6 + ny * w * 0.75),
                  ((x0 + x1) / 2 + nx * w * 0.55, (y0 + y1) / 2 + ny * w * 0.55),
                  (x1 - ux * w * 0.6 + nx * w * 0.75, y1 - uy * w * 0.6 + ny * w * 0.75),
                  (x1 - ux * w * 0.6 - nx * w * 0.75, y1 - uy * w * 0.6 - ny * w * 0.75),
                  ((x0 + x1) / 2 - nx * w * 0.55, (y0 + y1) / 2 - ny * w * 0.55),
                  (x0 + ux * w * 0.6 - nx * w * 0.75, y0 + uy * w * 0.6 - ny * w * 0.75)])
    r = w * 0.62 * knob * (0.7 + 0.3 * k)
    knobs = [ell(x + nx * sg * w * 0.48 + ux * o, y + ny * sg * w * 0.48 + uy * o, r, r)
             for (x, y), o in (((x0, y0), w * 0.35), ((x1, y1), -w * 0.35)) for sg in (-1, 1)]
    return U(shaft, *knobs)


def skull(sk, cx, cy, s=1.0, tilt=0, view="front", f=1):
    """A human skull: cranium, cheekbones and jaw; dark eye sockets, nose hole, a row of teeth."""
    R = rot(cx, cy, tilt)
    X = lambda x, y: R(cx + f * x * s, cy + y * s)
    if view == "front":
        cran = poly(closed_spline([X(x, y) for x, y in ((0, -6.6), (4.4, -5.6), (6.0, -2.4), (5.8, 1.2), (4.6, 3.4), (3.6, 6.2), (2.0, 8.0),
                                                        (0, 8.4), (-2.0, 8.0), (-3.6, 6.2), (-4.6, 3.4), (-5.8, 1.2), (-6.0, -2.4), (-4.4, -5.6))]))
        sk.add(cran)
        for sg in (-1, 1):
            sk.add(poly(closed_spline([X(sg * x, y) for x, y in ((1.0, -0.6), (2.6, -1.6), (4.0, -0.6), (3.9, 1.4), (2.4, 2.4), (1.1, 1.4))])), "dark")
        sk.add(poly([X(0, 2.6), X(-0.9, 4.4), X(0.9, 4.4)]), "dark")
        sk.add(" ".join(_d([X(-3.0, 6.2), X(3.0, 6.2)]).split()) + " " + " ".join(_d([X(x, 5.6), X(x, 6.9)]) for x in (-1.9, -0.65, 0.65, 1.9)), "line")
    else:
        cran = poly(closed_spline([X(x, y) for x, y in ((-5.6, -1.0), (-4.6, -4.8), (-0.6, -6.8), (3.4, -5.6), (5.2, -2.6), (5.8, 0.6), (6.6, 2.4),
                                                        (6.4, 4.0), (5.6, 4.6), (5.8, 6.8), (4.2, 8.2), (1.4, 8.0), (0.2, 5.8), (-2.2, 4.8), (-4.8, 2.8))]))
        sk.add(cran)
        sk.add(poly(closed_spline([X(x, y) for x, y in ((2.0, -0.8), (3.6, -1.4), (4.9, -0.2), (4.6, 1.6), (3.0, 1.8), (2.0, 0.8))])), "dark")
        sk.add(poly([X(5.6, 2.2), X(6.3, 3.4), X(5.2, 3.6)]), "dark")
        if "--skel-p4" in sys.argv:
            sk.add(_d([X(3.0, 5.2), X(5.8, 5.2)]) + " " + " ".join(_d([X(x, 4.6), X(x, 5.9)]) for x in (3.6, 4.6, 5.5)) + " " + _d([X(-0.6, 2.6), X(0.6, 5.6)]), "line")
        else:            # a full row of teeth back to the cheek
            sk.add(_d([X(1.6, 5.5), X(3.6, 5.6), X(5.7, 5.4)]) + " " + " ".join(_d([X(x, 4.8), X(x, 6.3)]) for x in (2.2, 3.2, 4.2, 5.1)), "line")


def hand(sk, wrist, d, s=1.0):
    """A bony hand at the wrist pointing along d: a small palm and four fingers (thin bones)."""
    (x, y), (ux, uy) = wrist, d[:2]
    ln = math.hypot(ux, uy) or 1
    ux, uy = ux / ln, uy / ln
    nx, ny = -uy, ux
    px, py = x + ux * 2.0 * s, y + uy * 2.0 * s
    if len(d) > 2:      # (dx, dy, "fist"): a closed hand -- the palm with four bent finger bones across it
        sk.add(poly(_ell_pts((px + ux * 0.8 * s, py + uy * 0.8 * s), 3.2 * s, 2.9 * s, math.degrees(math.atan2(uy, ux)), 16)), "small")
        for o in (-2.0, -0.65, 0.7, 2.05):
            bx, by = px + nx * o * s + ux * 0.4 * s, py + ny * o * s + uy * 0.4 * s
            sk.add(_bone_shape((bx, by), (bx + ux * 3.2 * s, by + uy * 3.2 * s), 1.25 * s, 0.75), "small")
        return
    sk.add(poly(_ell_pts((px, py), 2.3 * s, 2.0 * s, math.degrees(math.atan2(uy, ux)), 16)), "small")
    for o, L, a in ((-1.2, 5.2, -0.38), (0.0, 5.8, 0.0), (1.2, 5.2, 0.38), (2.0, 3.6, 1.05)):   # three fingers and a thumb, spread
        fx, fy = ux * math.cos(a) - uy * math.sin(a), ux * math.sin(a) + uy * math.cos(a)
        bx, by = px + nx * o * 0.9 * s + ux * 1.2 * s, py + ny * o * 0.9 * s + uy * 1.2 * s
        sk.add(_bone_shape((bx, by), (bx + fx * L * s, by + fy * L * s), 1.1 * s, 0.75), "small")


def foot(sk, ankle, d, s=1.0):
    (x, y), (ux, uy) = ankle, d
    ln = math.hypot(ux, uy) or 1
    ux, uy = ux / ln, uy / ln
    sk.add(_bone_shape((x, y), (x + ux * 6.5 * s, y + uy * 6.5 * s + 0.4), 1.6 * s, 0.9))
    sk.add(ell(x - ux * 0.6, y + 0.3, 1.9 * s, 1.6 * s))


def skeleton(head, neck, pelvis, arms, legs, view="front", f=1, tilt=None, hands=None, feet=None, s=1.15, order=None, curve=0.0):
    """A posed skeleton. head = skull centre; neck = base of the neck (top of the ribcage); pelvis = its centre;
    arms = [(elbow, wrist), (elbow, wrist)] for the viewer's left then right shoulder; legs likewise
    [(knee, ankle), ...]. hands/feet: pointing directions (defaults: along the forearm / outward-down)."""
    sk = Bones()
    (nx_, ny_), (px_, py_) = neck, pelvis
    ax, ay = px_ - nx_, py_ - ny_
    L = math.hypot(ax, ay) or 1
    ux, uy = ax / L, ay / L           # down the spine
    vx, vy = -uy, ux                   # to the viewer's left... (perpendicular)
    if vx > 0:
        vx, vy = -vx, -vy
    side = view == "side"
    sh_w, hip_w = (2.0, 1.8) if side else (7.2 * s, 4.4 * s)
    shoulders = [(nx_ + vx * sh_w + ux * 1.2, ny_ + vy * sh_w + uy * 1.2), (nx_ - vx * sh_w + ux * 1.2, ny_ - vy * sh_w + uy * 1.2)]
    hips = [(px_ + vx * hip_w, py_ + vy * hip_w), (px_ - vx * hip_w, py_ - vy * hip_w)]
    hands = hands or [None, None]
    feet = feet or [None, None]
    shaded = side and "--skel-p4" not in sys.argv
    def leg_(i):
        sk.far = shaded and i == 0
        leg__(i)
        sk.far = False
    def arm_(i):
        sk.far = shaded and i == 0
        arm__(i)
        sk.far = False
    def leg__(i):
        (kx, ky), (fx, fy) = legs[i]
        hx, hy = hips[i]
        sk.add(_bone_shape((hx, hy), (kx, ky), 2.0 * s))
        sk.add(_bone_shape((kx, ky), (fx, fy), 1.7 * s))
        sk.add(ell(kx, ky, 1.5 * s, 1.5 * s))
        d = feet[i] or ((-1 if i == 0 else 1) * (0 if side else 0.6) + (f * 1.0 if side else 0), 0.25)
        foot(sk, (fx, fy), d, s)
    def arm__(i):
        (ex, ey), (wx, wy) = arms[i]
        sx_, sy_ = shoulders[i]
        sk.add(_bone_shape((sx_, sy_), (ex, ey), 1.55 * s))
        sk.add(_bone_shape((ex, ey), (wx, wy), 1.35 * s))
        hand(sk, (wx, wy), hands[i] or (wx - ex, wy - ey), s * 0.88)
    for i in (order or {}).get("back_legs", []):
        leg_(i)
    for i in (order or {}).get("back_arms", []):
        arm_(i)
    for i in (0, 1):
        if i not in (order or {}).get("back_legs", []):
            leg_(i)
    # pelvis: a broad butterfly shape with two dark holes
    P = lambda a, b: (px_ + vx * a * s + ux * b * s, py_ + vy * a * s + uy * b * s)
    if side:
        def hip_side():
            if "--skel-p4" in sys.argv:
                sk.add(poly(closed_spline([P(-4, -3), P(0, -4.5), P(4, -3), P(5, 1), P(2, 4), P(-2, 3.5), P(-4.5, 1)])))
            else:            # a hip bone: the flared blade above, the seat bone below
                b = -f                           # (a grows to the viewer's left: mirrored with the facing side)
                sk.add(poly(closed_spline([P(b * q[0], q[1]) for q in ((-3.4, -4.2), (0.6, -5.4), (4.8, -4.4), (5.6, -1.4), (3.4, 0.6), (3.6, 3.6), (1.2, 4.8), (-1.6, 3.6), (-3.8, 1.4), (-4.4, -1.4))])))
            sk.add(poly(_ell_pts(P(0.5, 0.6), 1.6 * s, 1.3 * s, 0, 12)), "dark")
        if "--skel-p4" in sys.argv:
            hip_side()
    else:
        sk.add(poly(closed_spline([P(-8.2, -2.4), P(-4.6, -4.4), P(-1.4, -2.6), P(0, -3.4), P(1.4, -2.6), P(4.6, -4.4), P(8.2, -2.4),
                                   P(7.2, 1.8), P(3.6, 4.4), P(0, 3.6), P(-3.6, 4.4), P(-7.2, 1.8)])))
        for sg in (-1, 1):
            sk.add(poly(_ell_pts(P(sg * 3.4, 1.2), 1.35 * s, 1.05 * s, 0, 14)), "dark")   # small: big holes read as a second face
    # the spine: straight, or bowed toward the back by `curve` (a hunched or curled back)
    fnx, fny = -uy, ux                       # the chest side in side view (toward f)
    if fnx * f < 0 or (abs(fnx) < 1e-6 and fny > 0):
        fnx, fny = -fnx, -fny
    cx_, cy_ = (nx_ + px_) / 2 - fnx * curve, (ny_ + py_) / 2 - fny * curve
    B = lambda t: ((1 - t) ** 2 * nx_ + 2 * t * (1 - t) * cx_ + t * t * px_, (1 - t) ** 2 * ny_ + 2 * t * (1 - t) * cy_ + t * t * py_)
    for t in (0.62, 0.7, 0.78, 0.86, 0.94):
        (x, y), (x2, y2) = B(t), B(t + 0.04)
        sk.add(poly(_ell_pts((x, y), 2.2 * s, 1.45 * s, math.degrees(math.atan2(y2 - y, x2 - x)) + 90, 12)))
    if side and "--skel-p4" not in sys.argv:      # the spine ends behind the hip bone
        hip_side()
    # ribcage along the upper part of the spine: an egg of ribs with dark gaps, the sternum down the middle
    # (side view: the chest bulging toward f)
    (ex_, ey_) = B(0.58)
    Lc = math.hypot(ex_ - nx_, ey_ - ny_) or 1
    cux, cuy = (ex_ - nx_) / Lc, (ey_ - ny_) / Lc
    cvx, cvy = -cuy, cux
    if side:
        if abs(cux) > 0.8:   # lying down: the chest faces up (on its back)
            if cvy > 0:
                cvx, cvy = -cvx, -cvy
        elif cvx * f < 0 or (abs(cvx) < 1e-6 and cvy > 0):
            cvx, cvy = -cvx, -cvy
    elif cvx > 0:
        cvx, cvy = -cvx, -cvy
    cage_h = Lc * 1.03
    C = lambda a, b: (nx_ + cvx * a + cux * b, ny_ + cvy * a + cuy * b)
    if side:   # thoracic spine, then five ribs curving forward and down from it, a sternum joining their front ends
        for t in (0.06, 0.18, 0.3, 0.42, 0.54):
            (x, y), (x2, y2) = B(t), B(t + 0.04)
            sk.add(poly(_ell_pts((x, y), 1.9 * s, 1.25 * s, math.degrees(math.atan2(y2 - y, x2 - x)) + 90, 12)))
        cw = 6.6 * s
        fronts = []
        if "--skel-p4" not in sys.argv:      # the dark inside of the chest behind the ribs
            sk.add(poly(closed_spline([C(0, cage_h * 0.02), C(cw * 0.75, cage_h * 0.16), C(cw * 1.0, cage_h * 0.5), C(cw * 0.85, cage_h * 0.86), C(cw * 0.3, cage_h * 0.9), C(0, cage_h * 0.8)])), "dark")
        for k in range(5):
            b0 = cage_h * (0.1 + 0.17 * k)
            depth = cw * (0.8 + 0.3 * math.sin(math.pi * (k + 0.5) / 5))
            pts = [C(-1.2 * s + (depth + 1.2 * s) * math.sin(math.pi / 2 * q / 8), b0 + (2.2 + 1.6 * k / 4) * s * (1 - math.cos(math.pi / 2 * q / 8)))
                   for q in range(9)]
            fronts.append(pts[-1])
            sk.add(_line_path(pts, 1.7 * s))
        sk.add(_bone_shape(fronts[0], fronts[3], 1.1 * s, 0.6))
        cage = None
    else:
        cw = 7.2 * s
        cage = poly(closed_spline([C(0, -0.4), C(cw * 0.8, 0.8), C(cw * 1.02, cage_h * 0.45), C(cw * 0.75, cage_h), C(0, cage_h * 0.88),
                                   C(-cw * 0.75, cage_h), C(-cw * 1.02, cage_h * 0.45), C(-cw * 0.8, 0.8)]))
    if cage is not None:
        sk.add(cage)
    gaps = P_()
    for t in (0.28, 0.5, 0.72):
        pts = [C(a, cage_h * t + 0.06 * abs(a) ** 1.6) for a in [-cw + 2 * cw * k / 16 for k in range(17)]]
        gaps = U(gaps, _line_path(pts, 1.25 * s))
    if not side:
        gaps = _I(gaps, _D(cage, _ring(cage, 2.6 * s)))
        gaps = _D(gaps, _line_path([C(0, -1), C(0, cage_h * 0.8)], 2.4 * s))
        sk.add(gaps, "dark")
    # clavicles
    if not side:
        for sh in shoulders:
            sk.add(_bone_shape(C(0, 0.8), sh, 1.05 * s, 0.8))
    # neck vertebrae, then the arms (in front of the ribs), then the skull
    hx_, hy_ = head
    tl = math.radians(tilt if tilt is not None else 0)
    bx, by = hx_ - math.sin(tl) * 6.5 * s - (f * 0.8 * s if side else 0), hy_ + math.cos(tl) * 6.5 * s   # the skull's base
    nd = math.hypot(bx - nx_, by - ny_)
    k = max(2, int(nd / (2.6 if "--skel-p4" in sys.argv or not side else 1.9)))
    for q in range(k + 1):
        t = q / k
        sk.add(poly(_ell_pts((nx_ + (bx - nx_) * t, ny_ + (by - ny_) * t), 1.7 * s, 1.2 * s, math.degrees(math.atan2(by - ny_, bx - nx_)) + 90, 10)))
    for i in (0, 1):
        if i not in (order or {}).get("back_arms", []):
            arm_(i)
    skull(sk, hx_, hy_, s, tilt if tilt is not None else 0, view, f)
    return sk


def P_():
    return pathops.Path()


def gravestone(x, w, top, bottom=104, text=True):
    """A rounded-top gravestone with an engraved cross and a crack, on a little grass mound."""
    body = U(poly([(x - w, top + w), (x + w, top + w), (x + w * 1.05, bottom), (x - w * 1.05, bottom)]), ell(x, top + w, w, w))
    lines = f"M{x},{top + w * 0.7} L{x},{top + w * 2.1} M{x - w * 0.45},{top + w * 1.1} L{x + w * 0.45},{top + w * 1.1}"
    mound = ell(x, bottom + 0.5, w * 1.8, 2.6)
    return Prop(U(body, mound), lines, fill="#9a9aa3", stroke="#26252b", line_col="#5d5c66",
                shade=poly([(x + w * 0.45, top + w * 0.3), (x + w * 1.2, top + w), (x + w * 1.2, bottom), (x + w * 0.45, bottom)]), shade_col="#83838c")


def iron_post(x, top, bottom=104, w=1.4):
    """A wrought-iron fence post with a spear tip."""
    bar = poly([(x - w, top + 5), (x + w, top + 5), (x + w, bottom), (x - w, bottom)])
    tip = poly([(x - 2.8, top + 5.5), (x, top - 1), (x + 2.8, top + 5.5), (x + 1, top + 4.5), (x, top + 6.5), (x - 1, top + 4.5)])
    collar = ell(x, top + 7, 2.2, 1.0)
    return Prop(U(bar, tip, collar), "", fill="#2f2c33", stroke="#121014", line_col="#4a4650", shade=None, shade_col=None)


def iron_rail(x0, x1, y, h=2.2):
    return Prop(U(poly([(x0, y), (x1, y), (x1, y + h), (x0, y + h)]), *[ell(x, y + h / 2, 1.3, 1.3) for x in (x0, x1)]), "",
                fill="#2f2c33", stroke="#121014", line_col="#4a4650")


def coffin(cx, top, bottom=104, w=10):
    """An upright coffin (hexagonal, dark wood) with its lid's cross."""
    shape = poly([(cx - w * 0.6, top), (cx + w * 0.6, top), (cx + w, top + (bottom - top) * 0.28), (cx + w * 0.7, bottom), (cx - w * 0.7, bottom),
                  (cx - w, top + (bottom - top) * 0.28)])
    lines = f"M{cx},{top + 6} L{cx},{top + 22} M{cx - 4.5},{top + 11} L{cx + 4.5},{top + 11}"
    return Prop(shape, lines, fill="#4a3440", stroke="#160d12", line_col="#a28a5a",
                shade=poly([(cx + w * 0.3, top), (cx + w * 0.6, top), (cx + w, top + (bottom - top) * 0.28), (cx + w * 0.7, bottom), (cx + w * 0.25, bottom)]),
                shade_col="#3a2832")


SKEL_LETTERS = {}
SKEL_WIDTH = {"W": 150}


def sletter(ch):
    def deco(fn):
        SKEL_LETTERS[ch] = fn
        return fn
    return deco


# standing proportions: skull centre y 40, neck base 49, pelvis 69, knees 86, ankles 102
@sletter("T")
def _sT():   # arms straight out to the sides
    return skeleton((50, 40), (50, 49), (50, 69), [((37, 50.5), (25, 51)), ((63, 50.5), (75, 51))],
                    [((47.5, 86), (47, 102)), ((52.5, 86), (53, 102))], hands=[(-1, 0), (1, 0)])


@sletter("Y")
def _sY():   # arms raised up and out
    return skeleton((50, 40), (50, 49), (50, 69), [((36, 40), (27, 29)), ((64, 40), (73, 29))],
                    [((48, 86), (48, 102)), ((52, 86), (52, 102))], hands=[(-0.6, -1), (0.6, -1)])


@sletter("X")
def _sX():   # a star jump: arms up and out, legs apart
    return skeleton((50, 40), (50, 49), (50, 68), [((38, 40), (27, 29)), ((62, 40), (73, 29))],
                    [((40, 84), (30, 101)), ((60, 84), (70, 101))], hands=[(-0.6, -1), (0.6, -1)])


@sletter("I")
def _sI():   # standing to attention, arms at the sides
    return skeleton((50, 40), (50, 49), (50, 69), [((41.5, 61), (41, 73)), ((58.5, 61), (59, 73))],
                    [((48, 86), (48, 102)), ((52, 86), (52, 102))])


@sletter("K")
def _sK():   # standing on one leg by the stem side: one arm up and out, one leg kicked out
    return skeleton((40, 40), (40, 49), (40, 69), [((33, 59), (34, 71)), ((52, 41), (66, 34))],
                    [((38, 86), (38, 102)), ((52, 80), (64, 92))], hands=[None, (1, -0.5)], feet=[(-1, 0.05), (1, 0.6)])


@sletter("L")
def _sL():   # sitting on the ground, back straight up against a gravestone, legs straight out along the ground
    sk = skeleton((27, 58), (27, 67), (27, 98), [((23, 81), (25, 93)), ((32, 81), (38, 93))],
                  [((44, 100), (62, 101)), ((45, 101), (63, 102))], view="side", f=1, feet=[(1, -0.7), (1, -0.6)])
    return [gravestone(17, 8, 40), sk]


@sletter("H")
def _sH():   # two standing apart, holding hands across the middle
    a = skeleton((22, 40), (22, 49), (22, 69), [((15, 60), (15, 72)), ((31, 57), (44, 61))],
                 [((20, 86), (20, 102)), ((24, 86), (24, 102))], hands=[None, (1, 0)])
    b = skeleton((78, 40), (78, 49), (78, 69), [((69, 57), (56, 61)), ((85, 60), (85, 72))],
                 [((76, 86), (76, 102)), ((80, 86), (80, 102))], hands=[(-1, 0), None])
    return [a, b]


@sletter("A")
def _sA():   # two leaning in, skulls touching at the top, their hands joined in the middle (the crossbar)
    a = skeleton((43.5, 41), (40, 49), (31, 68), [((29, 59), (24, 69)), ((40, 60), (48, 71))],
                 [((23, 84), (14, 102)), ((28, 85), (21, 102))], tilt=-12, hands=[None, (1, 0.1)])
    b = skeleton((56.5, 41), (60, 49), (69, 68), [((60, 60), (52, 71)), ((71, 59), (76, 69))],
                 [((72, 85), (79, 102)), ((77, 84), (86, 102))], tilt=12, hands=[(-1, 0.1), None])
    return [a, b]


@sletter("B")
def _sB():   # side-on, standing on one leg: a hand on the hip (the top bowl), the other knee raised with the foot
             # tucked against the standing knee (the bottom bowl) -- the flamingo pose
    return skeleton((30, 40), (30, 49), (30, 69), [((52, 58), (36, 68)), ((33, 60), (35, 72))],
                    [((30, 86), (30, 102)), ((48, 79), (34, 89))], view="side", f=1, hands=[(-0.2, 1), (0.2, 1)], feet=[(1, 0.2), (-0.4, 0.8)])


@sletter("C")
def _sC():   # sitting on the ground folded forward, the back rounded (the C's curve), skull bowed toward the
             # shins, legs out along the floor, arms hanging forward
    return skeleton((53, 57), (43, 58), (30, 98), [((44, 72), (42, 86)), ((46, 73), (45, 87))],
                    [((47, 92), (65, 101)), ((48, 93), (66, 102))], view="side", f=1, tilt=45, curve=11, feet=[(1, -0.5), (1, -0.4)])


@sletter("D")
def _sD():   # sitting facing its gravestone, hunched and hugging its knees, forehead resting on the stone: the round
             # back is the D's bowl
    sk = skeleton((40, 56), (54, 58), (68, 98), [((52, 76), (44, 84)), ((54, 77), (46, 85))],
                  [((46, 80), (37, 101)), ((48, 81), (39, 102))], view="side", f=-1, tilt=-45, curve=11, feet=[(-1, 0.2), (-1, 0.2)])
    return [gravestone(22, 9, 52), sk]


@sletter("E")
def _sE():   # an iron fence post with its top rail (stem and top bar); sitting against it, an arm straight out (middle
             # bar), legs straight out along the ground (bottom bar)
    sk = skeleton((28, 58), (28, 67), (28, 98), [((40, 68), (53, 68)), ((24, 81), (26, 93))],
                  [((46, 100), (64, 101)), ((47, 101), (65, 102))], view="side", f=1, hands=[(1, 0), None], feet=[(1, -0.7), (1, -0.6)])
    return [iron_post(20, 34), iron_rail(20, 74, 38), sk]


@sletter("F")
def _sF():   # the fence post and rail; standing beside it, an arm straight out at chest height (middle bar)
    if "--skel-f-post" in sys.argv:   # (rounds 1-6: the post and rail made the F; the figure stood beside it)
        sk = skeleton((32, 48), (32, 57), (32, 77), [((44, 62), (57, 62)), ((30, 68), (31, 79))],
                      [((32, 90), (32, 102)), ((34, 90), (34, 102))], view="side", f=1, hands=[(1, 0), None])
        return [iron_post(20, 34), iron_rail(20, 74, 38), sk]
    return skeleton((32, 41), (32, 50), (32, 70), [((44, 51), (57, 51)), ((42, 66), (54, 66))],
                    [((32, 87), (32, 102)), ((34, 87), (34, 102))], view="side", f=1, hands=[(1, 0), (1, 0)])


@sletter("G")
def _sG():   # the C's rounded forward fold, one knee drawn up at the right (the G's upright) with a hand resting on it,
             # pointing in (the bar)
    cross = Prop(U(poly([(65, 76), (68, 76), (68, 104), (65, 104)]), poly([(56, 81), (72, 81), (72, 84), (56, 84)])),
                 "M66.5,88 L66.5,100", fill="#8a6a4c", stroke="#24170f", line_col="#5e4532")
    sk = skeleton((53, 57), (43, 58), (30, 98), [((48, 72), (54, 84)), ((50, 73), (56, 85))],
                  [((47, 92), (60, 101)), ((48, 93), (61, 102))], view="side", f=1, tilt=45, curve=11, feet=[(1, -0.5), (1, -0.4)])
    return [cross, sk]


@sletter("J")
def _sJ():   # a deep lunge facing right: front leg the stem, the back leg stretched back along the floor with the
             # toes turned up (the hook)
    return skeleton((62, 50), (62, 59), (60, 80), [((60, 70), (66, 80)), ((64, 70), (70, 81))],
                    [((74, 82), (74, 101)), ((46, 100), (31, 86))], view="side", f=1, feet=[(1, 0.2), (-0.9, -0.5)])


@sletter("M")
def _sM():   # two standing apart (the stems), each reaching its inner hand down to meet in the middle (the V)
    a = skeleton((22, 40), (22, 49), (22, 69), [((16, 60), (16, 72)), ((38, 56), (46, 66))],
                 [((20, 86), (20, 102)), ((24, 86), (24, 102))], hands=[None, (0.5, 1)])
    b = skeleton((78, 40), (78, 49), (78, 69), [((62, 56), (54, 66)), ((84, 60), (84, 72))],
                 [((76, 86), (76, 102)), ((80, 86), (80, 102))], hands=[(-0.5, 1), None])
    return [a, b]


@sletter("N")
def _sN():   # an iron post at each side; between them one leans in a long diagonal, hands gripping the left post's
             # top, feet braced at the foot of the right post
    sk = skeleton((30, 46), (36, 54), (52, 72), [((30, 60), (22, 58)), ((32, 62), (24, 61))],
                  [((62, 84), (74, 99)), ((64, 83), (77, 98))], view="side", f=-1, tilt=-40, hands=[(-1, 0.3), (-1, 0.3)], feet=[(1, 0.2), (1, 0.2)])
    return [iron_post(18, 34), iron_post(82, 34), sk]


@sletter("O")
def _sO():   # two sitting face to face, each folded forward with a rounded back (a C and a mirrored C): skulls
             # bowed toward each other at the top, legs out to meet sole to sole at the bottom
    a = skeleton((43.5, 50), (33, 55), (22, 98), [((22, 74), (16, 88)), ((24, 75), (18, 89))],
                 [((34, 100), (47, 101)), ((35, 101), (48, 102))], view="side", f=1, tilt=45, curve=17, feet=[(0.1, -1), (0.1, -1)])
    b = skeleton((56.5, 50), (67, 55), (78, 98), [((78, 74), (84, 88)), ((76, 75), (82, 89))],
                 [((66, 100), (53, 101)), ((65, 101), (52, 102))], view="side", f=-1, tilt=-45, curve=17, feet=[(-0.1, -1), (-0.1, -1)])
    return [a, b]


@sletter("P")
def _sP():   # side-on, standing straight (the stem), a hand on top of the skull with the elbow out (the bowl)
    return skeleton((32, 41), (32, 50), (32, 70), [((54, 57), (38, 68)), ((34, 61), (36, 73))],
                    [((32, 87), (32, 102)), ((34, 87), (34, 102))], view="side", f=1, hands=[(-0.2, 1), (0.2, 1)])


@sletter("Q")
def _sQ():   # the O, the right one propping itself on an arm reaching out behind to the floor at the bottom right
    a = skeleton((43.5, 50), (33, 55), (22, 98), [((22, 74), (16, 88)), ((24, 75), (18, 89))],
                 [((34, 100), (47, 101)), ((35, 101), (48, 102))], view="side", f=1, tilt=45, curve=11, feet=[(0.1, -1), (0.1, -1)])
    b = skeleton((56.5, 50), (67, 55), (78, 98), [((78, 74), (84, 88)), ((86, 82), (96, 98))],
                 [((66, 100), (53, 101)), ((65, 101), (52, 102))], view="side", f=-1, tilt=-45, curve=11, hands=[None, (1, 0.4)],
                 feet=[(-0.1, -1), (-0.1, -1)])
    return [a, b]


@sletter("R")
def _sR():   # the P, standing on one leg, the other kicked out diagonally (the leg)
    return skeleton((32, 41), (32, 50), (32, 70), [((54, 57), (38, 68)), ((34, 61), (36, 73))],
                    [((32, 87), (32, 102)), ((48, 84), (62, 98))], view="side", f=1, hands=[(-0.2, 1), (0.2, 1)], feet=[None, (1, 0.6)])


@sletter("S")
def _sS():   # a deep squat side-on: skull forward over the knees (top right), the back sloping down to the hips at
             # the left, knees forward to the right, shins back to the feet at the bottom left
    return skeleton((56, 46), (49, 52), (36, 68), curve=5, *(), **{}) if False else skeleton((56, 46), (49, 52), (36, 68), [((55, 60), (64, 68)), ((56, 61), (66, 69))],
                    [((60, 84), (42, 99)), ((62, 85), (44, 100))], view="side", f=1, tilt=10, hands=[(1, 0.3), (1, 0.3)], feet=[(1, 0.15), (1, 0.15)])


@sletter("U")
def _sU():   # lying on its back on a stone tomb, arms and legs raised straight up
    tomb = Prop(poly([(10, 84), (90, 84), (90, 104), (10, 104)]), "M14,88 L86,88 M30,94 L30,100 M50,94 L50,100 M70,94 L70,100",
                fill="#9a9aa3", stroke="#26252b", line_col="#5d5c66", shade=poly([(10, 99), (90, 99), (90, 104), (10, 104)]), shade_col="#83838c")
    sk = skeleton((15, 76), (25, 77), (60, 78), [((26, 61), (25, 45)), ((30, 61), (30, 45))],
                  [((70, 61), (72, 42)), ((74, 62), (78, 42))], view="side", f=-1, tilt=90, hands=[(0, -1), (0.1, -1)], feet=[(1, 0.1), (1, 0.2)])
    return [tomb, sk]


@sletter("V")
def _sV():   # balancing on its seat in a V-sit: back leaning up to the left, legs raised straight up to the right
    return skeleton((28, 50), (33, 59), (48, 99), [((42, 62), (54, 58)), ((43, 63), (55, 59))],
                    [((61, 76), (73, 52)), ((63, 77), (75, 53))], view="side", f=1, tilt=-20, hands=[(1, -0.4), (1, -0.4)], feet=[(1, 0.3), (1, 0.3)])


@sletter("W")
def _sW():   # two in a V-sit facing each other, their raised feet meeting in the middle (the middle peak)
    a = skeleton((26, 50), (31, 59), (46, 99), [((40, 62), (52, 58)), ((41, 63), (53, 59))],
                 [((59, 76), (71, 50)), ((61, 77), (73, 51))], view="side", f=1, tilt=-20, hands=[(1, -0.4), (1, -0.4)], feet=[(1, 0.3), (1, 0.3)])
    b = skeleton((124, 50), (119, 59), (104, 99), [((110, 62), (98, 58)), ((109, 63), (97, 59))],
                 [((91, 76), (79, 50)), ((89, 77), (77, 51))], view="side", f=-1, tilt=20, hands=[(-1, -0.4), (-1, -0.4)], feet=[(-1, 0.3), (-1, 0.3)])
    return [a, b]


@sletter("Z")
def _sZ():   # one lying along a stone tomb lid at the top, a coffin leaning as the diagonal, one lying on the ground
    lid = Prop(poly([(6, 47), (94, 47), (94, 52), (6, 52)]), "M10,49.5 L90,49.5", fill="#9a9aa3", stroke="#26252b", line_col="#5d5c66",
               shade=poly([(6, 50.5), (94, 50.5), (94, 52), (6, 52)]), shade_col="#83838c")
    cof = Prop(poly([(82, 50), (90, 55), (84, 66), (36, 104), (26, 102), (30, 92)]), "M74,62 L62,74 M64,64 L72,72", fill="#4a3440", stroke="#160d12",
               line_col="#a28a5a")
    top = skeleton((80, 41), (71, 42), (46, 43), [((66, 46), (60, 46)), ((70, 45), (62, 44))],
                   [((32, 43), (16, 44)), ((32, 44), (16, 45))], tilt=-90, hands=[(-1, 0), (-1, 0)], feet=[(-0.4, -1), (-0.4, -1)])
    low = skeleton((42, 96), (50, 97), (72, 97), [((56, 101), (63, 101)), ((58, 100), (65, 100))],
                   [((84, 97), (95, 98)), ((84, 98), (95, 99))], tilt=-90, hands=[(1, 0), (1, 0)], feet=[(0.4, -1), (0.4, -1)])
    return [lid, cof, low, top]


SKEL_P4 = dict(SKEL_LETTERS)     # the Phase 4 versions (--skel-p4)


def skel_k(k, o, head, neck, pelvis, arms, legs, curve=0.0, s=1.15, dx=0.0, dy=0.0, **kw):
    """skeleton() with every joint scaled by k about o, then moved by (dx, dy)."""
    T = lambda p: (o[0] + (p[0] - o[0]) * k + dx, o[1] + (p[1] - o[1]) * k + dy)
    return skeleton(T(head), T(neck), T(pelvis), [(T(a), T(b)) for a, b in arms], [(T(a), T(b)) for a, b in legs], s=s * k, curve=curve * k, **kw)


def wreath(cx, cy, R=15.0, r=8.6, bow=True):
    """A round funeral wreath of dark leaves with a few pale flowers and a purple ribbon at the bottom."""
    m, h = (R + r) / 2, (R - r) / 2
    ring = _D(ell(cx, cy, R - 0.8, R - 0.8), ell(cx, cy, r + 0.4, r + 0.4))
    leaves, veins = [], []
    n = int(R * 1.5)
    for q in range(n):
        for side in (-1, 1):
            a = 2 * math.pi * (q + (0.5 if side > 0 else 0)) / n
            c = (cx + (m + side * h * 0.62) * math.cos(a), cy + (m + side * h * 0.62) * math.sin(a))
            ang = math.degrees(a) + 90 - side * 38
            leaves.append(poly(_ell_pts(c, 3.3, 1.5, ang, 12)))
            t = math.radians(ang)
            veins.append(_d([(c[0] - 2.0 * math.cos(t), c[1] - 2.0 * math.sin(t)), (c[0] + 2.0 * math.cos(t), c[1] + 2.0 * math.sin(t))]))
    p = Prop(U(ring, *leaves), " ".join(veins), fill="#445a4a", stroke="#19241c", line_col="#6f8870", shade=_D(ell(cx, cy, R + 3, R + 3), ell(cx - 1.6, cy - 2.2, R - 0.6, R - 0.6)), shade_col="#334639")
    out = [p]
    fl = [ell(cx + m * math.cos(a) + 1.5 * math.cos(b), cy + m * math.sin(a) + 1.5 * math.sin(b), 1.35, 1.35, n=12) for a in (-2.5, -1.2, 0.1) for b in [2 * math.pi * k / 5 for k in range(5)]]
    eyes = " ".join(_d([(cx + m * math.cos(a) - 0.3, cy + m * math.sin(a)), (cx + m * math.cos(a) + 0.3, cy + m * math.sin(a))]) for a in (-2.5, -1.2, 0.1))
    out.append(Prop(U(*fl), eyes, fill="#d9c6e0", stroke="#43304c", line_col="#6b4a78"))
    if bow:
        bx, by = cx + m * math.cos(1.25), cy + m * math.sin(1.25)
        tails = [poly([(bx - 0.6, by), (bx - 4.6, by + 8.5), (bx - 2.6, by + 7.9), (bx - 1.2, by + 9.2), (bx + 1.0, by + 0.6)]), poly([(bx - 0.6, by), (bx + 2.2, by + 9.0), (bx + 3.4, by + 7.4), (bx + 5.4, by + 7.8), (bx + 1.2, by)])]
        loops = [poly(_ell_pts((bx - 3.0, by - 0.6), 3.3, 1.9, 20, 14)), poly(_ell_pts((bx + 3.0, by - 0.6), 3.3, 1.9, -20, 14)), ell(bx, by, 1.5, 1.5)]
        out.append(Prop(U(*tails, *loops), "", fill="#7a4a86", stroke="#2b1a30", line_col="#4d2c57"))
    return out


def tombstone(x, w, top, bottom=104):
    """A slab gravestone with a round head, an engraved cross, set in a low mound of earth and grass."""
    r = w * 0.8
    slab = U(ell(x, top + r, w, r), poly([(x - w, top + r), (x + w, top + r), (x + w, bottom), (x - w, bottom)]))
    lines = (f"M{x},{top + 7} L{x},{top + 25} M{x - 5},{top + 13} L{x + 5},{top + 13} M{x - w + 2.6},{top + r + 14} L{x + w - 2.6},{top + r + 14} "
             f"M{x - w + 4.6},{top + r + 18.5} L{x + w - 4.6},{top + r + 18.5} M{x - w + 1.5},{bottom - 17} L{x - w + 5},{bottom - 13} L{x - w + 4},{bottom - 9}")
    m = [(x - w - 7, bottom + 0.8), (x - w - 3.5, bottom - 2.6), (x - w * 0.4, bottom - 4.4), (x + w * 0.5, bottom - 4.0), (x + w + 3, bottom - 2.2), (x + w + 6, bottom + 0.8)]
    earth = poly(closed_spline(m, corners=(0, 5)))
    tufts = " ".join(_d([(a, bottom - 0.6), (a + d, bottom - 4.2)]) for a, d in ((x - w - 2.6, -1.4), (x - w - 1.4, 0.5), (x + w + 1.4, -0.4), (x + w + 2.6, 1.4)))
    return [Prop(slab, lines, fill="#9a9aa3", stroke="#26252b", line_col="#5d5c66", shade=poly([(x + w * 0.5, top), (x + w * 1.2, top), (x + w * 1.2, bottom), (x + w * 0.5, bottom)]), shade_col="#83838c"),
            Prop(earth, tufts, fill="#6d6a4c", stroke="#26251b", line_col="#4a4a31", shade=poly([(x, bottom - 1.6), (x + w + 8, bottom - 1.6), (x + w + 8, bottom + 2), (x, bottom + 2)]), shade_col="#5a573d")]


def raven(x, y, k=1.0, f=-1, leg=0.0):
    """A raven perched with its feet at (x, y), level, looking toward f."""
    X = lambda a, b: (x - f * a * k, y + b * k)      # (drawn facing left)
    out = poly(closed_spline([X(*q) for q in ((-16.5, -10.2), (-11.0, -13.2), (-7.0, -15.6), (-2.4, -14.0), (4.0, -10.6), (11.0, -6.4), (17.6, -3.4), (16.8, -0.8), (11.0, -1.2), (6.0, -0.6),
                                              (0.0, -1.0), (-5.6, -3.6), (-8.6, -7.6), (-10.6, -9.4))], corners=(0, 6, 7, 13)))
    legs = U(*[_line_path(p_, 0.6) for p_ in ([X(-1 + leg, -2.2), X(-1.6 + leg, 1.2)], [X(2 + leg, -2.0), X(1.8 + leg, 1.2)], [X(-3.4 + leg, 1.6), X(-1.6 + leg, 0.9), X(-0.4 + leg, 1.8)],
                                                  [X(0.2 + leg, 1.6), X(1.8 + leg, 0.9), X(3.2 + leg, 1.8)])])
    wing = poly(closed_spline([X(*q) for q in ((-3.6, -9.6), (2.0, -9.4), (9.0, -6.2), (17.0, -3.0), (9.0, -2.6), (1.0, -3.2), (-3.4, -5.6))], corners=(3,)))
    lines = " ".join([_d([X(-16.0, -10.1), X(-10.6, -11.0)]), _d([X(3, -5.6), X(9, -4.0)]), _d([X(1, -7.6), X(8, -5.6)])]) + " " + _d(_ell_pts(X(-8.0, -12.2), 0.55 * k, 0.55 * k, 0, 8))
    return Prop(U(out, legs), lines, fill="#454a63", stroke="#14151d", line_col="#a9b0cf", shade=wing, shade_col="#30344a")


def scythe(x0, y0, x1, y1, reach=54, side=1, sweep=9, w=1.9):
    """A reaper's scythe: a wooden pole from its butt (x0, y0) to the head (x1, y1), two hand grips, and a long curved
    blade going out sideways from the head (side = +1 to the right, -1 to the left), level, its tip drooping by `sweep`."""
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    nx, ny = -uy, ux
    pole = poly([(x0 - nx * w, y0 - ny * w), (x1 - nx * w, y1 - ny * w), (x1 + nx * w, y1 + ny * w), (x0 + nx * w, y0 + ny * w)])
    X = lambda a: x1 + side * a
    N = 14
    top = [(X(-1 + (reach + 1) * k / N), y1 + 0.6 - 2.6 * math.sin(math.pi * k / N) + sweep * (k / N) ** 2.4) for k in range(N + 1)]
    bot = [(X(6 + (reach - 6) * k / N), y1 + 0.6 + 7.2 * (1 - (k / N) ** 1.7) - 2.0 * math.sin(math.pi * k / N) + sweep * (k / N) ** 2.4) for k in range(N + 1)]
    blade = poly(top + bot[::-1])
    edge = _d([(a, b - 1.7 * (1 - k / N)) for k, (a, b) in enumerate(bot)])
    collar = poly([(x1 - nx * w * 1.6 - ux * 7.5, y1 - ny * w * 1.6 - uy * 7.5), (x1 - nx * w * 1.6 + ux * 1.5, y1 - ny * w * 1.6 + uy * 1.5),
                   (x1 + nx * w * 1.6 + ux * 1.5, y1 + ny * w * 1.6 + uy * 1.5), (x1 + nx * w * 1.6 - ux * 7.5, y1 + ny * w * 1.6 - uy * 7.5)])
    grain = " ".join(_d([(x0 + ux * ln * a, y0 + uy * ln * a), (x0 + ux * ln * b, y0 + uy * ln * b)]) for a, b in ((0.08, 0.24), (0.34, 0.5), (0.6, 0.78)))
    return [Prop(blade, edge, fill="#c3c6d0", stroke="#26252b", line_col="#eceef4", shade=poly([(a, b - 1.2) for a, b in top] + [(a, b + 2.0) for a, b in top[::-1]]), shade_col="#9a9dab"),
            Prop(pole, grain, fill="#7b5b41", stroke="#24170f", line_col="#543a27"), Prop(collar, "", fill="#4b4a52", stroke="#1a191d")]


def _s5_arms(up):
    return [((33.5, 45), (25.5, 35)), ((66.5, 45), (74.5, 35))] if up else None


@sletter("X")
def _s5X():   # (P4 pose, the hands down to the cap height)
    return skeleton((50, 41), (50, 50), (50, 69), _s5_arms(True), [((40, 84), (30, 101)), ((60, 84), (70, 101))], hands=[(-0.6, -1), (0.6, -1)])


@sletter("Y")
def _s5Y():
    return skeleton((50, 41), (50, 50), (50, 70), _s5_arms(True), [((48, 86), (48, 102)), ((52, 86), (52, 102))], hands=[(-0.6, -1), (0.6, -1)])


@sletter("A")
def _s5A():   # (P4 pose, a closed clasp for the crossbar)
    a = skeleton((43.5, 41), (40, 49), (31, 68), [((29, 59), (24, 69)), ((39, 63), (46, 71))],
                 [((23, 84), (14, 102)), ((28, 85), (21, 102))], tilt=-12, hands=[None, (1, 0.05, "fist")])
    b = skeleton((56.5, 41), (60, 49), (69, 68), [((61, 63), (54.5, 71)), ((71, 59), (76, 69))],
                 [((72, 85), (79, 102)), ((77, 84), (86, 102))], tilt=12, hands=[(-1, 0.05, "fist"), None])
    return [a, b]


def _ring_dancer(f, kick=False):
    X = (lambda v: v) if f > 0 else (lambda v: 100 - v)
    P2 = lambda *ps: tuple((X(a), b) for a, b in ps)
    legs = [P2((29.5, 92), (42, 101)), P2((30.5, 91), (43.5, 101.3))]
    if kick:
        legs[0] = P2((27, 92.5), (8, 101))
    arm = P2((28, 40.5), (44.8, 34))
    return skeleton((X(35), 48), (X(25.5), 54), (X(19), 77), [arm, arm], legs, view="side", f=f, tilt=28 * f, curve=4,
                    hands=[(f, 0.05, "fist"), (f, 0.05, "fist")], feet=[(-f, 0.12) if kick else (f, 0.05), (f, 0.05)])


@sletter("O")
def _s5O():   # a ring dance (danse macabre): two leaning back from each other, hands joined over their heads, toe to toe
    return [_ring_dancer(1), _ring_dancer(-1)]


@sletter("Q")
def _s5Q():   # the ring dance, the right one kicking a leg out behind
    return [_ring_dancer(1), _ring_dancer(-1, kick=True)]


def _stretch(legs, feet):
    """Sitting on the ground facing right, the back rounded, both arms thrown up and over in a long stretch."""
    arm = ((30, 46), (46, 35.5))
    return skeleton((42, 50.5), (32, 60), (36, 97), [arm, arm], legs, view="side", f=1, tilt=20, curve=15, s=1.27, hands=[(1, 0.12), (1, 0.12)], feet=feet)


@sletter("C")
def _s5C():
    return _stretch([((55, 101), (72, 94)), ((56, 102), (73, 96))], [(0.3, -1), (0.35, -1)])


@sletter("G")
def _s5G():   # the C, a raven settled on its toes looking in: the bar
    return [_stretch([((54, 101), (72, 101)), ((55, 102), (73, 102))], [(0.0, -1), (0.05, -1)]), raven(66.5, 91.0, 1.0, leg=6)]


@sletter("D")
def _s5D():   # hanging back off a tall gravestone: the body bowed out is the D's bowl
    sk = skeleton((46, 44), (54, 53), (67, 75), [((42, 49), (32, 44)), ((44, 59), (32, 54))], [((54, 87), (37, 100)), ((56, 87), (39, 100))],
                  view="side", f=-1, tilt=-14, curve=11, s=1.2, hands=[(-1, -0.1, "fist"), (-1, -0.1, "fist")], feet=[(-1, 0.05), (-1, 0.05)])
    return tombstone(19, 10.5, 33) + [sk]


def _bearer(legs, feet=None, dy=0):
    return skeleton((28, 41), (28, 50), (28, 70), [((37, 61), (45, 62 + dy)), ((34, 63), (46, 66 + dy))], legs, view="side", f=1, hands=[(1, -0.35, "fist"), (1, -0.35, "fist")], feet=feet)


@sletter("P")
def _s5P():   # a mourner carrying a round wreath at its chest: the bowl
    return wreath(58, 51, 17, 9.5) + [_bearer([((28, 87), (28, 102)), ((30, 87), (30, 102))])]


@sletter("R")
def _s5R():   # the mourner striding along with it
    return wreath(58, 51, 17, 9.5) + [_bearer([((28, 87), (28, 102)), ((45, 83), (60, 98))], [None, (1, 0.5)])]


@sletter("B")
def _s5B():   # one wreath carried, a bigger one standing on the ground against its shins
    return wreath(58, 85, 17.5, 10) + wreath(57, 50, 15.5, 8.6, bow=False) + [_bearer([((28, 87), (28, 102)), ((30, 87), (30, 102))])]


@sletter("J")
def _s5J():   # kneeling upright, a hand on its thigh: shins and pointed toes behind are the hook
    arm = ((73, 65), (70, 78))
    return skeleton((64, 42), (64, 52), (63, 76), [arm, arm], [((66, 101), (44, 99)), ((67, 102), (45, 100))], view="side", f=1, s=1.3,
                    hands=[(-0.3, 1, "fist"), (-0.3, 1, "fist")], feet=[(-1, -0.4), (-1, -0.36)])


@sletter("S")
def _s5S():   # sitting back over its heels, the back bowed, one arm thrown up and over (the top), thighs across, shins trailing left
    arm = ((38, 39), (55, 34))
    return skeleton((49, 48), (38, 55), (55, 82), [arm, arm], [((69, 98), (46, 101)), ((70, 99), (47, 102))], view="side", f=1, tilt=14, curve=10,
                    s=1.25, hands=[(1, 0.25), (1, 0.25)], feet=[(-1, 0.08), (-1, 0.08)])


@sletter("E")
def _s5E():   # the reaper resting: its scythe upright beside it (stem, blade = top bar), an arm out (middle), legs out (bottom)
    sk = skeleton((31, 57), (30, 67), (30, 97), [((42.5, 68.4), (56, 68.4)), ((43, 69), (57, 69))], [((49, 99), (68, 101)), ((50, 101), (69, 102))], view="side", f=1, s=1.25,
                  hands=[(1, 0), (1, 0)], feet=[(1, -0.7), (1, -0.6)])
    return scythe(19, 104, 19, 36, 56) + [sk]


@sletter("Z")
def _s5Z():   # the reaper lying on its back along the ground, holding its leaning scythe: blade = top bar, pole = diagonal
    sk = skeleton((86, 94), (75, 96), (52, 98), [((64, 84), (49, 82)), ((66, 83), (51, 80))], [((36, 99), (19, 101)), ((36, 100), (19, 102))], view="side", f=-1, tilt=84, s=1.15,
                  hands=[(-0.8, -1, "fist"), (-0.8, -1, "fist")], feet=[(-0.4, -1), (-0.4, -1)])
    return scythe(14, 103, 84, 38, 66, side=-1, sweep=5) + [sk]


@sletter("L")
def _s5L():
    arm = ((34, 82), (42, 95))
    sk = skel_k(1.12, (27, 102), (27, 58), (27, 67), (27, 98), [arm, arm],
                [((44, 100), (62, 101)), ((45, 101), (63, 102))], view="side", f=1, hands=[(1, 0.5, "fist"), (1, 0.5, "fist")], feet=[(1, -0.7), (1, -0.6)])
    return tombstone(16, 9.5, 33) + [sk]


@sletter("U")
def _s5U():   # lying on its back on a stone slab, arms and legs raised straight up
    tomb = Prop(U(poly([(6, 97), (86, 97), (86, 100), (6, 100)]), poly([(11, 99), (81, 99), (81, 104.5), (11, 104.5)])), "M11,100.6 L81,100.6",
                fill="#9a9aa3", stroke="#26252b", line_col="#5d5c66", shade=poly([(11, 100), (89, 100), (89, 105), (11, 105)]), shade_col="#83838c")
    sk = skeleton((18, 88), (30, 90), (67, 91), [((31, 70), (30, 48)), ((34, 70), (33, 48))], [((73, 69), (74, 46)), ((76, 70), (78, 46))],
                  view="side", f=1, tilt=-86, s=1.3, hands=[(0, -1), (0.1, -1)], feet=[(-0.35, -1), (-0.3, -1)])
    return [tomb, sk]


def _vsit(X=lambda v: v, f=1):
    """Balancing on its seat, back leaning one way, legs straight up the other."""
    return skeleton((X(28), 47.5), (X(35), 60), (X(48), 98), [((X(47), 68), (X(59), 71)), ((X(48), 69), (X(60), 72))], [((X(63), 73), (X(73.5), 46)), ((X(65), 74), (X(75.5), 47))], view="side", f=f,
                    tilt=-20 * f, s=1.32, hands=[(f, -0.4), (f, -0.4)], feet=[(-0.15 * f, -1), (-0.1 * f, -1)])


@sletter("V")
def _s5V():
    return _vsit()


@sletter("W")
def _s5W():
    return [_vsit(lambda v: v - 3), _vsit(lambda v: 153 - v, -1)]



# suggestions for letters the brief keeps as they are (reviewers: M reads as H, T has stubby upper arms, H's hands tangle, N
# does not grip its post and has its feet backwards): the default now; the old ones with --skel-hmnt-p4
if "--skel-hmnt-p4" not in sys.argv and "--skel-p4" not in sys.argv:
    @sletter("M")
    def _altM():   # leaning in toward each other, straight arms down to a clasp at knee height: a deep V
        a = skeleton((25, 41), (23, 50), (19, 70), [((12, 60), (10, 72)), ((38, 64), (46, 79))], [((17, 87), (15, 102)), ((21, 87), (20, 102))], tilt=8, hands=[None, (0.6, 1, "fist")])
        b = skeleton((75, 41), (77, 50), (81, 70), [((62, 64), (54, 79)), ((88, 60), (90, 72))], [((79, 87), (80, 102)), ((83, 87), (85, 102))], tilt=-8, hands=[(-0.6, 1, "fist"), None])
        return [a, b]

    @sletter("T")
    def _altT():
        return skeleton((50, 40), (50, 49), (50, 69), [((31, 50.5), (18, 51)), ((69, 50.5), (82, 51))], [((47.5, 86), (47, 102)), ((52.5, 86), (53, 102))], hands=[(-1, 0), (1, 0)])

    @sletter("H")
    def _altH():
        a = skeleton((22, 40), (22, 49), (22, 69), [((15, 60), (15, 72)), ((33, 60), (45, 64))], [((20, 86), (20, 102)), ((24, 86), (24, 102))], hands=[None, (1, 0, "fist")])
        b = skeleton((78, 40), (78, 49), (78, 69), [((67, 60), (55, 64)), ((85, 60), (85, 72))], [((76, 86), (76, 102)), ((80, 86), (80, 102))], hands=[(-1, 0, "fist"), None])
        return [a, b]

    @sletter("N")
    def _altN():
        sk = skeleton((30, 46), (36, 54), (52, 72), [((31, 62), (22, 57)), ((33, 64), (22, 62))], [((62, 84), (75, 99)), ((64, 83), (77, 98))], view="side", f=-1, tilt=-40,
                      hands=[(-1, 0.1, "fist"), (-1, 0.1, "fist")], feet=[(-0.7, 0.6), (-0.7, 0.6)])
        return [iron_post(18, 34), iron_post(82, 34), sk]


# ---------------------------------------------------------------------------------------------------------------
# Devil (P5): a small humanoid imp with its own rig -- a horned head with hair and pointed ears, a pot-bellied torso,
# arms with hands, goat legs with hooves, a spade tail, bat wings, a pitchfork. A letter adds the parts back to front.
IMP = dict(paper=("#fbf1d6", "#f3e3b8", "#e6d2a0", "#c9b07a"), skin=("#ec6a61", "#d6434a", "#b9303c", "#94212f"), fur=("#b04a57", "#96394a", "#7e2d3d", "#5e1d2b"),
           horn=("#f7eccb", "#ead8a8", "#d6bf88", "#b89b64"), hoof=("#b9a59e", "#96827d", "#7c6965", "#5a4847"),
           hair=("#4a2a3c", "#33192a", "#28121f", "#1b0b15"), wing=("#a13a55", "#86294a", "#6d1e3e", "#521430"),
           belly=("#f7a184", "#f39a7f", "#ea8a70", "#d8745e"), spade=("#8c3140", "#742636", "#5f1c2b", "#48131f"),
           wood=("#a98458", "#8f6b45", "#7c5a39", "#5e4229"), iron=("#8f909c", "#6d6e7a", "#5a5b67", "#454651"))
IMP_LINE = "#2a1319"


class Imp:
    """One imp. items = [(path, role, root, far)] back to front; every part gets a fine inner outline, except inside
    `root` (a circle (x, y, r)) where it grows out of the part behind it; the union gets the heavy outer outline.
    front=True: an overlay (a hand closed round a fork), its outline left open at the root."""
    def __init__(self, front=False):
        self.items, self.lines, self.svg, self.front, self.fists = [], [], [], front, []

    def add(self, path, role="skin", root=None, far=False, inner=True):
        self.items.append((path, role, root, far, inner))
        return path

    @property
    def path(self):
        return U(*[i[0] for i in self.items if i[1] != "stroke"])

    def limb(self, pts, ws, n=8):
        return tube(pts, ws, n)

    # -- body
    def torso(self, neck, pelvis, f=0, bend=0.0, k=1.0, belly=1.0, patched=True):
        """Neck to seat: narrow shoulders, a round pot belly (toward f in side view). bend: the back bowed away from f."""
        (x0, y0), (x1, y1) = neck, pelvis
        L = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = uy, -ux                     # to the viewer's right for an upright body
        g = f or 1
        at = lambda t, o: (x0 + ux * L * t + nx * g * o, y0 + uy * L * t + ny * g * o)
        spine = [at(0, 0), at(0.35, -bend), at(0.72, -bend * 0.9), at(1.0, 0)]
        w = [5.4 * k, 6.6 * k, 7.6 * k, 6.8 * k] if f else [6.2 * k, 7.0 * k, 8.4 * k, 7.4 * k]
        bx, by = at(0.68, 2.1 * k - bend * 0.8 if f else 0)
        ang = math.degrees(math.atan2(uy, ux))
        body = U(self.limb(spine, w), poly(_ell_pts((bx, by), 7.6 * k * belly, (7.6 if f else 9.0) * k * belly, ang, 40)))
        self.add(body, "skin")
        px, py = at(0.66, 5.6 * k - bend * 0.8 if f else 0)
        patch = _I(poly(_ell_pts((px, py), 7.4 * k * belly, (4.6 if f else 5.6) * k * belly, ang, 40)), body)
        patch = _D(patch, _ring(body, 2.6 * k))
        if patched:
            self.add(patch, "belly", inner=False)
        if not f:
            nx_, ny_ = at(0.86, 0)
            self.lines.append(_d([(nx_ - 0.9, ny_ - 0.5), (nx_, ny_ + 0.3), (nx_ + 0.9, ny_ - 0.5)]))
        self.sh = [at(0.12, -4.6 * k), at(0.12, 4.6 * k)] if not f else [at(0.16, -0.6), at(0.16, 0.8)]
        self.hip = [at(0.98, -4.2 * k), at(0.98, 4.2 * k)] if not f else [at(0.98, -1.0), at(0.98, 1.0)]
        return self

    def arm(self, sh, el, wr, kind="open", d=None, far=False, k=1.0, side=1):
        """Shoulder, elbow, wrist; a hand pointing along d (default: along the forearm)."""
        a = self.limb([sh, el, wr], [3.6 * k, 3.1 * k, 2.6 * k])
        d = d or (wr[0] - el[0], wr[1] - el[1])
        if kind == "hold":     # a fist round a handle: drawn again over the fork by Regrip
            kind = "fist"
            self.fists.append(self.hand_path(wr, d, kind, k, side))
        h = self.hand_path(wr, d, kind, k, side)
        self.add(U(a, h), "skin", (sh[0], sh[1], 5.0 * k), far)
        self.hand_lines(wr, d, kind, k, side)
        return self

    @staticmethod
    def _axes(d):
        ln = math.hypot(*d) or 1
        ux, uy = d[0] / ln, d[1] / ln
        return ux, uy, -uy, ux

    def hand_path(self, wr, d, kind, k=1.0, side=1):
        ux, uy, nx, ny = self._axes(d)
        H = lambda a, b: (wr[0] + (ux * a + nx * b * side) * k, wr[1] + (uy * a + ny * b * side) * k)
        if kind == "none":
            return P()
        if kind == "fist":
            return U(poly(_ell_pts(H(2.4, 0), 3.7 * k, 3.5 * k, math.degrees(math.atan2(uy, ux)), 24)))
        fingers = {"open": ((-1.7, -30, 5.7), (0.1, 0, 6.6), (1.9, 30, 5.7), (-2.4, -92, 4.6)),
                   "flat": ((-1.5, -5, 6.0), (0.0, 0, 6.6), (1.5, 6, 6.0), (-2.4, -62, 4.0)),
                   "point": ((0.0, 0, 8.2), (-2.4, -70, 3.8))}[kind]
        parts = [poly(_ell_pts(H(2.2, 0), 3.3 * k, 3.1 * k, math.degrees(math.atan2(uy, ux)), 24))]
        for o, a, L in fingers:
            t = math.radians(a)
            bx, by = 2.6, o
            ex, ey = bx + L * math.cos(t), by + L * math.sin(t)
            (x0, y0), (x1, y1) = H(bx, by), H(ex, ey)
            dx, dy = x1 - x0, y1 - y0
            l2 = math.hypot(dx, dy)
            px, py = -dy / l2, dx / l2
            w = 1.45 * k
            parts.append(poly([(x0 + px * w, y0 + py * w), (x0 + dx * 0.74 + px * w, y0 + dy * 0.74 + py * w), (x1 + px * w * 0.4, y1 + py * w * 0.4),
                               (x1 - px * w * 0.4, y1 - py * w * 0.4), (x0 + dx * 0.74 - px * w, y0 + dy * 0.74 - py * w), (x0 - px * w, y0 - py * w)]))
        return U(*parts)

    def hand_lines(self, wr, d, kind, k=1.0, side=1):
        if kind != "fist":
            return
        ux, uy, nx, ny = self._axes(d)
        H = lambda a, b: (wr[0] + (ux * a + nx * b * side) * k, wr[1] + (uy * a + ny * b * side) * k)
        for b in (0.2, 1.8):
            self.lines.append(_d([H(3.6, b), H(5.7, b * 0.85)]))
        self.lines.append(_d(catmull([H(0.6, -1.3), H(3.0, -1.0), H(4.6, -1.7), H(4.4, -2.9)], 5)))   # the thumb closed over it

    def leg(self, hip, knee, ankle, d=(1, 0), far=False, k=1.0, w=(5.6, 4.3, 2.7)):
        """A goat leg in dark fur (hip, knee, ankle) with a cloven hoof pointing along d."""
        ln = math.hypot(ankle[0] - knee[0], ankle[1] - knee[1]) or 1
        vx, vy = (ankle[0] - knee[0]) / ln, (ankle[1] - knee[1]) / ln
        l = self.limb([hip, knee, ankle], [v * k for v in w])
        N = lambda a_, b_: (ankle[0] + vx * a_ * k - vy * b_ * k, ankle[1] + vy * a_ * k + vx * b_ * k)
        tuft = poly([N(-6, -3.0), N(-2.4, -3.9), N(1.6, -4.4), N(0.2, -2.0), N(2.4, -0.7), N(0.6, 0.6), N(2.4, 1.9), N(0.0, 2.6), N(1.2, 4.5), N(-2.4, 3.9), N(-6, 3.0)])
        hoof = self.hoof(ankle, (vx, vy), d, k)
        self.add(hoof, "hoof", None, far)
        hl = math.hypot(knee[0] - hip[0], knee[1] - hip[1]) or 1     # a ragged fur edge round the top of the thigh
        tx, ty = (hip[0] - knee[0]) / hl, (hip[1] - knee[1]) / hl
        R0, crown = w[0] * k, []
        for q in range(-5, 6):
            a = math.radians(q * 20)
            c_, s_ = math.cos(a), math.sin(a)
            rr = R0 * ((1.19 if q % 2 else 0.97) if d != (0, 1) else 0.9)
            crown.append((hip[0] + (tx * c_ - ty * s_) * rr, hip[1] + (tx * s_ + ty * c_) * rr))
        self.add(U(l, tuft, poly(crown + [hip])), "fur", None, far)
        if not far:       # a few tufts of fur down the thigh and shin
            for (ax, ay), (bx, by), t, o_ in ((hip, knee, 0.62, -1.4), (hip, knee, 0.95, 1.2), (knee, ankle, 0.5, -0.6)):
                qx, qy = ax + (bx - ax) * t, ay + (by - ay) * t
                hx_, hy_, mx_, my_ = Imp._axes((bx - ax, by - ay))
                V = lambda a, b: (qx + (hx_ * a + mx_ * (b + o_)) * k, qy + (hy_ * a + my_ * (b + o_)) * k)
                self.items.append((_d([V(-1.3, -0.9), V(1.1, -0.4)]) + " " + _d([V(-0.5, 0.9), V(1.7, 0.7)]), "stroke", None, far, False))
        return self

    def hoof(self, a, v, d, k):
        """v = down the shin, d = which way the toe points."""
        if abs(d[1]) < 0.15 and a[1] > 95:      # standing: the hoof flat on the ground whatever the slope of the shin
            v = (0, 1)
        vx, vy = v
        s = d[0] * -vy + d[1] * vx             # toe side: along n = (-vy, vx)
        nx, ny = (-vy, vx) if s >= 0 else (vy, -vx)
        front = abs(s) < 0.3
        A = lambda p, q: (a[0] + (nx * p + vx * q) * k, a[1] + (ny * p + vy * q) * k)
        if front:
            pts = [A(-2.6, -0.8), A(2.6, -0.8), A(4.3, 4.4), A(0.8, 4.4), A(0, 2.4), A(-0.8, 4.4), A(-4.3, 4.4)]
        else:
            pts = [A(-2.7, -1.0), A(2.6, -1.2), A(6.6, 2.4), A(7.0, 4.4), A(3.4, 4.4), A(2.5, 3.2), A(1.9, 4.4), A(-3.2, 4.4)]
        return poly(pts)

    def tail(self, pts, k=1.0, spade=1.0, far=False, end=None):
        """A whip tail through pts, ending in a spade (pointing along the last stretch, or along `end`)."""
        n = len(pts)
        ws = [(3.2 - 1.45 * i / (n - 1)) * k for i in range(n)]
        t = tube_smooth(pts, ws, 12)
        line = catmull(pts, 10)
        (x0, y0), (x1, y1) = line[-4], line[-1]
        ux, uy, nx, ny = self._axes(end or (x1 - x0, y1 - y0))
        q = max(spade, 0.88 * k)      # the spade always clearly broader than the tail
        T = lambda a, b: (x1 + (ux * a + nx * b) * q, y1 + (uy * a + ny * b) * q)
        sp = poly(closed_spline([T(11.5, 0), T(7.0, 3.0), T(2.6, 5.9), T(-2.8, 6.6), T(0.2, 2.0), T(0.2, -2.0), T(-2.8, -6.6), T(2.6, -5.9), T(7.0, -3.0)],
                                corners=(0, 3, 6)))
        self.add(t, "skin", (pts[0][0], pts[0][1], 3.6 * k), far)
        self.add(sp, "spade", None, far)
        return self

    def wing(self, root, wrist, tips, back, far=False, sag=0.24):
        """A bat wing: the arm root -> wrist, then the finger tips, then back to the body at `back`; the membrane's
        edge is scooped between the tips."""
        edge = [wrist] + list(tips) + [back]
        out = [root]
        mx, my = (root[0] + wrist[0]) / 2, (root[1] + wrist[1]) / 2
        out += catmull([root, (mx, my), wrist], 6)[1:]
        for i, (p, q) in enumerate(zip(edge, edge[1:])):
            if i == 0:                      # leading edge: slightly bowed out
                cx_, cy_ = (p[0] + q[0]) / 2 + (p[0] - root[0]) * 0.10, (p[1] + q[1]) / 2 + (p[1] - root[1]) * 0.05
            else:                           # scallops toward the wrist
                c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                cx_, cy_ = c[0] + (wrist[0] - c[0]) * sag * 1.6, c[1] + (wrist[1] - c[1]) * sag * 1.6
            out += [((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * cx_ + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * cy_ + t * t * q[1])
                    for t in [j / 10 for j in range(1, 11)]]
        w = poly(out)
        self.add(w, "wing", (back[0], back[1], 3.0), far)
        bone = self.limb([root, (mx, my), wrist], [2.0, 1.8, 1.7], 6)
        self.add(U(bone, ell(wrist[0], wrist[1], 2.1, 2.1)), "skin", (root[0], root[1], 3.0), far)
        for t in tips[1:] if len(tips) > 2 else tips[1:]:
            c = ((wrist[0] + t[0]) / 2 + (t[1] - wrist[1]) * 0.05, (wrist[1] + t[1]) / 2 - (t[0] - wrist[0]) * 0.05)
            self.lines.append(_d(catmull([wrist, c, (t[0] + (wrist[0] - t[0]) * 0.06, t[1] + (wrist[1] - t[1]) * 0.06)], 6)))
        return self

    # -- head
    def head(self, cx, cy, turn=0.0, tilt=0.0, r=11.2, mood="grin", look=(0, 0), ears=True):
        """turn: 0 = front, +-1 = three-quarter view to the right / left. tilt in degrees (clockwise)."""
        R = rot(cx, cy, tilt)
        t = turn
        X = lambda x, y: R(cx + x * r, cy + y * r)
        sx = lambda x: x * (1 - 0.16 * abs(t)) + 0.24 * t       # face features slide toward the facing side
        def ear(sd, rear):
            b = 0.80 if not rear else 0.62
            pts = [(sd * b, -0.30), (sd * (b + 0.42), -0.52), (sd * (b + 0.92), -0.66), (sd * (b + 0.60), -0.12), (sd * (b + 0.12), 0.26)]
            p = poly(closed_spline([X(*q) for q in pts], corners=(2,)))
            c = [(sd * (b + 0.12), -0.18), (sd * (b + 0.62), -0.50), (sd * (b + 0.20), 0.08)]
            return p, poly(closed_spline([X(*q) for q in c], corners=(1,)))
        sides = (-1, 1)
        far_side = 1 if t > 0 else -1
        def horn(sd, far):
            o = 0.20 * t
            kx = 1 - (0.35 * abs(t) if far else 0.05 * abs(t))
            pts = [(sd * 0.44 * kx + o, -0.62), (sd * 0.72 * kx + o, -1.08), (sd * 0.80 * kx + o, -1.46), (sd * 0.60 * kx + o - 0.0 * t, -1.98)]
            c = [X(*q) for q in pts]
            line = catmull(c, 6)
            m = len(line) - 1
            ws = [0.30 * r * (1 - 0.86 * (i / m) ** 1.5) for i in range(m + 1)]
            left, right = [], []
            for i, (x, y) in enumerate(line):
                a, b = line[max(0, i - 1)], line[min(m, i + 1)]
                ux, uy, nx, ny = Imp._axes((b[0] - a[0], b[1] - a[1]))
                left.append((x + nx * ws[i], y + ny * ws[i])); right.append((x - nx * ws[i], y - ny * ws[i]))
            for i in (int(m * 0.42), int(m * 0.62)):
                self.lines.append(_d([left[i], line[i + 1], right[i]]))
            return poly(left + right[::-1])
        if ears:
            for sd in sides:
                if t and sd != far_side:
                    continue
                p, c = ear(sd, False)
                if t:      # the far ear peeks out only a little
                    p, c = _shift(p, -sd * 0.5 * abs(t) * r, 0), _shift(c, -sd * 0.5 * abs(t) * r, 0)
                self.add(p, "skin"); self.add(c, "fur", inner=False)
        chin = 0.22 * t
        out = [(0, -0.92), (0.52, -0.82), (0.88, -0.44), (0.97 + (0.02 if t > 0 else 0), 0.02), (0.82, 0.46), (0.44 + chin * 0.6, 0.80), (chin, 0.98),
               (-0.44 + chin * 0.6, 0.80), (-0.82, 0.46), (-0.97, 0.02), (-0.88, -0.44), (-0.52, -0.82)]
        skull_ = poly(closed_spline([X(*q) for q in out]))
        self.add(skull_, "skin")
        # hair: a black cap with a widow's peak, between the horns
        pk = sx(0)
        hair = [(-0.99, -0.34), (-0.90, -0.62), (-0.52, -0.97), (0, -1.07), (0.52, -0.97), (0.90, -0.62), (0.99, -0.34), (0.66 + 0.12 * t, -0.56),
                (0.36 + pk * 0.6, -0.62), (pk, -0.30), (-0.36 + pk * 0.6, -0.62), (-0.66 + 0.12 * t, -0.56)]
        for sd in ((far_side, -far_side) if t else sides):
            self.add(horn(sd, bool(t) and sd == far_side), "horn", None, bool(t) and sd == far_side)
        self.add(poly(closed_spline([X(*q) for q in hair], corners=(0, 6, 9))), "hair")
        if ears and (t and abs(t) >= 0.1):
            p, c = ear(-far_side, True)
            self.add(p, "skin", (*X(-far_side * 0.60, 0.0), 0.30 * r)); self.add(c, "fur", inner=False)
        elif ears:
            pass
        # face
        F = self.svg
        for sd in sides:
            far = bool(t) and sd == far_side
            k = 1 - (0.28 * abs(t) if far else 0.0)
            ex, ey = sx(sd * 0.40), 0.02
            rx, ry = 0.235 * r * k, 0.27 * r
            c = X(ex, ey)
            eye = poly(_ell_pts(c, rx, ry, tilt, 28))
            lid = poly([X(ex - sd * 0.60, ey - 0.02 + 0.06), X(ex + sd * 0.60, ey - 0.36), X(ex + sd * 0.60, ey - 1.0), X(ex - sd * 0.60, ey - 1.0)])
            if mood == "sleepy":
                F.append(("line", _d([X(ex - 0.2 * k, ey), X(ex, ey + 0.09), X(ex + 0.2 * k, ey)]), 1.0))
            else:
                e2 = _D(eye, lid)
                F.append(("fill", _pd(e2), "#ffd84a"))
                pc = X(ex + 0.05 * t + 0.08 * look[0], ey + 0.05 + 0.08 * look[1])
                F.append(("fill", _pd(_I(poly(_ell_pts(pc, 0.095 * r * k, 0.19 * r, tilt, 20)), e2)), IMP_LINE))
                F.append(("line", _pd(e2), 0.7))
                g = X(ex - 0.09 * k, ey - 0.02)
                F.append(("fill", _d(_ell_pts(g, 0.055 * r, 0.055 * r, 0, 12)) + " Z", "#ffffff"))
            F.append(("fill", _d([X(ex - sd * 0.26 * k, ey - 0.05), X(ex - sd * 0.24 * k, ey - 0.17), X(ex + sd * 0.30 * k, ey - 0.44), X(ex + sd * 0.34 * k, ey - 0.33)]) + " Z", IMP_LINE))
        nx_ = sx(0) + 0.06 * t
        F.append(("line", _d([X(nx_ - 0.10, 0.27), X(nx_, 0.33), X(nx_ + 0.10, 0.27)]), 0.8))
        m0, m1 = sx(-0.44), sx(0.48)
        g = 1 if t >= 0 else -1
        lo, hi_ = (0.44, 0.36) if g > 0 else (0.36, 0.44)
        if mood in ("smirk", "strain"):
            if mood == "smirk":      # closed, one corner up, the fang over the lip
                ln_ = [X(m0 + (m1 - m0) * q / 8, 0.60 + (-0.14 if g > 0 else 0.0) * q / 8 + (0.0 if g > 0 else -0.14 * (1 - q / 8)) + 0.10 * math.sin(math.pi * q / 8)) for q in range(9)]
                b_ = ln_[5 if g > 0 else 3]
                fg_ = [ln_[2 if g < 0 else 4], ln_[4 if g < 0 else 6], (b_[0], b_[1] + 0.19 * r)]
                F.append(("fill", _d(fg_) + " Z", "#ffffff")); F.append(("line", _d([fg_[0], fg_[2], fg_[1]]), 0.5))
                F.append(("line", _d(ln_), 1.0))
            else:                    # gritted teeth
                bx = [X(m0 + 0.06, 0.44), X((m0 + m1) / 2, 0.47), X(m1 - 0.06, 0.44), X(m1 - 0.10, 0.68), X((m0 + m1) / 2, 0.72), X(m0 + 0.10, 0.68)]
                F.append(("fill", _d(bx) + " Z", "#ffffff"))
                F.append(("line", _d(bx + bx[:1]), 0.8))
                F.append(("line", " ".join(_d([X(m0 + (m1 - m0) * q, 0.46), X(m0 + (m1 - m0) * q, 0.70)]) for q in (0.32, 0.5, 0.68)), 0.6))
            return self
        top = [X(m0 + (m1 - m0) * q / 8, lo + (hi_ - lo) * q / 8 + 0.16 * math.sin(math.pi * q / 8)) for q in range(9)]
        bot = [X(m0 + (m1 - m0) * q / 8, lo + (hi_ - lo) * q / 8 + 0.36 * math.sin(math.pi * q / 8)) for q in range(9)]
        F.append(("fill", _d(top + bot[::-1]) + " Z", "#4a0f1a"))
        F.append(("fill", _d([top[5 if g > 0 else 2], top[6 if g > 0 else 3], ((top[5 if g > 0 else 2][0] + top[6 if g > 0 else 3][0]) / 2 + 0.0, top[5 if g > 0 else 3][1] + 0.19 * r)]) + " Z", "#ffffff"))
        F.append(("line", _d(top) , 0.9)); F.append(("line", _d(bot), 0.7))
        return self


def fork(x0, y0, x1, y1, w=2.0, hw=7.0, hl=17):
    """A pitchfork from its butt (x0, y0) to the prong tips (x1, y1): a wooden handle, an iron crossbar, three prongs
    with barbs."""
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    nx, ny = -uy, ux
    A = lambda a, b: (x0 + ux * a + nx * b, y0 + uy * a + ny * b)
    s = ln - hl
    handle = poly([A(0, -w), A(s, -w), A(s, w), A(0, w)])
    pr = []
    for o, top in ((-hw, ln - 1.5), (0, ln), (hw, ln - 1.5)):
        pr.append(poly([A(s + 3, o - 1.25), A(top - 5, o - 1.25), A(top - 5.5, o - 2.9), A(top, o), A(top - 5.5, o + 2.9), A(top - 5, o + 1.25), A(s + 3, o + 1.25)]))
    cross = _line_path([A(s + 9, -hw), A(s + 5, -hw * 0.86), A(s + 3, -hw * 0.45), A(s + 2.4, 0), A(s + 3, hw * 0.45), A(s + 5, hw * 0.86), A(s + 9, hw)], 2.7)
    collar = poly([A(s - 2.5, -w * 1.5), A(s + 3.5, -w * 1.5), A(s + 3.5, w * 1.5), A(s - 2.5, w * 1.5)])
    iron = U(cross, collar, *pr)
    p = Prop(U(handle, iron), " ".join(_d([A(s * a, 0.3), A(s * b, 0.3)]) for a, b in ((0.08, 0.3), (0.42, 0.55), (0.68, 0.86))), fill="#a67c4f", stroke=IMP_LINE,
             line_col="#77542f", shade=iron, shade_col="#6d6e7a")
    return p


def draw_imp(im):
    """Paint the parts back to front; the heavy outline is a stroke behind all of them (no boolean union needed)."""
    o = []
    cid = f"m{decorate.n}"; decorate.n += 1
    for role in sorted({i[1] for i in im.items} - {"stroke"}):
        c = IMP[role]
        o.append(f'<linearGradient id="{cid}{role}" gradientUnits="userSpaceOnUse" x1="0" y1="30" x2="0" y2="104"><stop offset="0" stop-color="{c[0] if role != "belly" else c[1]}"/>'
                 f'<stop offset="0.4" stop-color="{c[1]}"/><stop offset="1" stop-color="{c[2]}"/></linearGradient>')
    o.append(f'<path d="{" ".join(_pd(i[0]) for i in im.items if i[4])}" fill="none" stroke="{IMP_LINE}" stroke-width="{OUTLINE_W * 1.45}" stroke-linejoin="round"/>')
    for path, role, root, far, inner in im.items:
        if role == "stroke":
            o.append(f'<path d="{path}" fill="none" stroke="{IMP_LINE}" stroke-width="0.75" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.7"/>')
            continue
        c = IMP[role]
        o.append(f'<path d="{_pd(path)}" fill="{c[2] if far else f"url(#{cid}{role})"}"/>')
        if inner:
            sh = _D(path, _shift(path, -1.5, -1.9))
            hi = _D(path, _shift(path, 0.9, 1.2))
            if root:
                hole = ell(*root[:2], root[2] * 1.25, root[2] * 1.25)
                sh, hi = _D(sh, hole), _D(hi, hole)
            if root and root[2] >= 10:      # the hem over both thighs: no shading of its own (it left a seam)
                sh = hi = P()
            if not far:
                o.append(f'<path d="{_pd(hi)}" fill="{c[0]}"/>')
            o.append(f'<path d="{_pd(sh)}" fill="{c[3]}" fill-opacity="{0.9 if role != "belly" else 0.5}"/>')
            ring = _ring(path, FINE_W * 1.5)
            if root:
                ring = _D(ring, ell(*root[:2], root[2], root[2]))
            o.append(f'<path d="{_pd(ring)}" fill="{IMP_LINE}"/>')
    if im.lines:
        o.append(f'<path d="{" ".join(im.lines)}" fill="none" stroke="{IMP_LINE}" stroke-width="{FINE_W * 0.85}" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.75"/>')
    for kind, d, a in im.svg:
        o.append(f'<path d="{d}" fill="{a}"/>' if kind == "fill" else f'<path d="{d}" fill="none" stroke="{IMP_LINE}" stroke-width="{a}" stroke-linecap="round" stroke-linejoin="round"/>')
    return "".join(o)


class Regrip(Imp):
    """The fists of an imp drawn again on top of whatever they hold: the same figure, clipped to its fists."""
    def __init__(self, im):
        super().__init__(front=True)
        self.im = im

    @property
    def path(self):
        return U(*self.im.fists)

    def draw(self):
        cid = f"g{decorate.n}"; decorate.n += 1
        clip = " ".join(f'<path d="{_pd(U(p, _ring(p, OUTLINE_W * 1.45)))}"/>' for p in self.im.fists)
        return f'<clipPath id="{cid}">{clip}</clipPath><g clip-path="url(#{cid})">{draw_imp(self.im)}</g>'


IMP_LETTERS = {}
IMP_WIDTH = {"W": 148, "M": 120, "H": 110, "N": 113}


def iletter(ch):
    def deco(fn):
        IMP_LETTERS[ch] = fn
        return fn
    return deco


def fur_hem(m, x, dy=0.0, deg=0.0):
    R = rot(x, 82 + dy, deg)
    zz = [(-9.0, 82.5), (-8.6, 77.5), (-6.6, 80.6), (-5.0, 79.0), (-3.2, 82.6), (-1.4, 81.2), (0, 84.0), (1.4, 81.2), (3.2, 82.6),
          (5.0, 79.0), (6.6, 80.6), (8.6, 77.5), (9.0, 82.5), (8.6, 88), (1.2, 89), (0, 87), (-1.2, 89), (-8.6, 88)]
    m.add(poly([R(x + a, b + dy) for a, b in zz]), "fur", (x, 94.6 + dy, 10))


def istand(x, f=0, m=None, legs=True, tail_pts=None, tail_k=1.0):
    """An upright imp up to the neck (the head and arms are added by the letter): f = 0 front, +-1 side."""
    m = m or Imp()
    if tail_pts:
        m.tail(tail_pts, tail_k)
    if f:
        if legs:
            m.leg((x - f * 1, 81), (x + f * 3, 91), (x + f * 1, 100), (f, 0), far=True)
        m.torso((x, 59), (x - f * 2, 80), f=f)
        if legs:
            m.leg((x - f * 2, 81), (x, 91), (x - f * 4, 100), (f, 0))
    else:
        if legs:
            m.leg((x - 4, 81), (x - 5, 91), (x - 5.5, 100), (0, 1)); m.leg((x + 4, 81), (x + 5, 91), (x + 5.5, 100), (0, 1))
        m.torso((x, 59), (x, 80))
        if legs:          # the fur's ragged top edge over the hips
            fur_hem(m, x)
    return m


def scroll(x0, x1, y0, y1):
    """A parchment contract held out level between two hands: rolled ends, scribbled lines, a red wax seal."""
    h = y1 - y0
    sheet = poly([(x0, y0 + 1)] + [(x0 + (x1 - x0) * k / 8, y0 + 1 + 0.8 * math.sin(math.pi * k / 8)) for k in range(9)] + [(x1, y1 - 1)]
                 + [(x1 - (x1 - x0) * k / 8, y1 - 1 + 0.8 * math.sin(math.pi * k / 8)) for k in range(9)])
    rolls = [U(poly([(x - 2.2, y0 - 1.5), (x + 2.2, y0 - 1.5), (x + 2.2, y1 + 1.5), (x - 2.2, y1 + 1.5)]), ell(x, y0 - 1.5, 2.2, 1.1), ell(x, y1 + 1.5, 2.2, 1.1)) for x in (x0, x1)]
    m = (x0 + x1) / 2
    lines = " ".join(_d([(x0 + 5, y), (x1 - e, y)]) for y, e in ((y0 + h * 0.32, 6), (y0 + h * 0.54, 12), (y0 + h * 0.76, 15)))
    lines += " " + " ".join(_d([(x + 2.2, y0 - 1), (x + 2.2, y1 + 1)]) + " " + _d([(x - 2.2, y0 - 1), (x - 2.2, y1 + 1)]) for x in (x0, x1))
    seal = ell(x1 - 7.5, y1 - 3.2, 2.5, 2.5)
    return Prop(U(sheet, *rolls), lines, fill="#f6e8c3", stroke=IMP_LINE, line_col="#8d7547", shade=seal, shade_col="#c22c39")


def mound(x, w=9):
    """A little heap of dark earth round the foot of a planted fork."""
    p = poly(closed_spline([(x - w, 104.5), (x - w * 0.62, 101.4), (x - w * 0.15, 99.4), (x + w * 0.35, 100.2), (x + w * 0.75, 102.2), (x + w, 104.5)], corners=(0, 5), n=6))
    return Prop(p, f"M{x - w * 0.5},{103} L{x - w * 0.3},{102.4} M{x + w * 0.2},{102.2} L{x + w * 0.45},{102.8}", fill="#7a5a48", stroke=IMP_LINE, line_col="#4f382c",
                shade=poly([(x + w * 0.1, 98), (x + w, 98), (x + w, 105), (x - w * 0.2, 105)]), shade_col="#654a3b")


@iletter("A")
def _iA():   # leaning on its pitchfork (stuck in the ground): body and fork the two sides, the forearm the crossbar
    m = Imp()
    m.tail([(32, 82), (22, 88), (14, 84), (12, 76)], 0.85, 0.8)
    m.leg((36, 81), (34, 91), (30, 100), (1, 0), far=True)
    m.torso((45, 60), (34, 80), f=1)
    m.leg((34, 81), (28, 91), (19, 100), (1, 0))
    m.head(48, 49, 0.8, 8, mood="smirk")
    m.arm(m.sh[1], (58, 75), (73, 74), "hold", (1, 0))
    return [fork(64, 30, 87, 104), m]


@iletter("B")
def _iB():   # in profile: the folded wing on its back is the upper bowl, the tail looping to its heels the lower one
    m = Imp()
    m.tail([(38, 80), (56, 76), (71, 80), (76, 90), (70, 98), (59, 100)], 1.2, 0.8, end=(-1, 0.05))
    m.wing((42, 63), (59, 37), [(70, 39), (78, 49), (78, 61), (69, 71)], (44, 77), sag=0.09)
    istand(38, -1, m)
    m.arm(m.sh[1], (49, 70), (41, 75), "fist")
    m.head(37, 49, -0.8, mood="smirk")
    return m


def _i_sneak(tail_pts, end=None, rest=False):
    m = Imp()
    m.tail(tail_pts, 1.25, end=end)
    m.leg((33, 80), (42, 89), (41, 99), (1, 0), far=True)
    m.torso((44, 55), (31, 79), f=1, bend=5)
    m.leg((31, 81), (38, 91), (32, 100), (1, 0))
    if rest:              # a hand on its thigh, the head over the chest
        m.head(53, 45, 0.9, 6, mood="smirk")
        m.arm((40, 58), (36, 72), (44, 80), "fist")
    else:                 # craning forward, the arm held back like a prowler
        m.head(55, 45, 0.9, 9)
        m.arm((40, 58), (31, 67), (33, 79), "fist")
    return m


@iletter("C")
def _iC():   # sneaking up on someone, a finger to its lips: hunched back, one claw out at the top, the tail along the floor
    return _i_sneak([(32, 78), (22, 88), (25, 99), (40, 104), (59, 103), (74, 98), (82, 86)])


@iletter("G")
def _iG():   # the C, the tail rising at the right and pointing back in, level (the bar)
    return _i_sneak([(32, 78), (22, 88), (25, 99), (40, 104), (63, 104), (80, 98), (85, 86), (80, 77), (72, 76)], (-1, 0), rest=True)


@iletter("D")
def _iD():   # hanging back off its planted pitchfork, hooves at its foot: the body bowed out, the tail closing the bowl
    m = Imp()
    m.tail([(58, 70), (68, 83), (68, 94), (62, 99.5)], 1.3, 0.8, end=(-1, 0.15))
    m.arm((49, 56), (36, 55), (23, 46), "hold", (-1, -0.2), far=True)
    m.leg((56, 79), (48, 89), (39, 99), (-1, 0), far=True)
    m.torso((50, 55), (58, 77), f=-1, bend=5)
    m.leg((57, 79), (46, 91), (31, 99), (-1, 0))
    m.head(48, 44, -0.8, 8)
    m.arm((50, 57), (37, 62), (23, 56), "hold", (-1, -0.2))
    return [fork(20, 103, 20, 28), mound(20), m]


def _i_javelin(tail_pts, k=1.0):
    m = Imp()
    m.tail(tail_pts, k)
    m.arm((30, 62), (45, 65), (58, 65), "flat")
    istand(29, 1, m)
    m.head(33, 51, 0.8)
    m.arm((27, 62), (15, 57), (16, 41), "hold", (0.1, -1))
    return [fork(4, 36, 90, 36), m]


@iletter("E")
def _iE():   # aiming its pitchfork like a javelin (top bar), the free arm pointing (middle), the tail along the floor
    return _i_javelin([(28, 79), (18, 88), (19, 99), (32, 104), (54, 103), (74, 101)], 1.3)


@iletter("F")
def _iF():
    return _i_javelin([(23, 82), (12, 88), (8, 78)], 0.9)


@iletter("H")
def _iH():   # a deal with the devil: two of them holding out a contract
    a = istand(22, 1, None, True, [(16, 82), (8, 92), (4, 84)], 0.9)
    a.head(24, 49, 0.8); a.arm((22, 62), (28, 74), (40, 71), "hold", (1, 0))
    b = istand(88, -1, None, True, [(94, 82), (102, 92), (106, 84)], 0.9)
    b.head(86, 49, -0.8, mood="smirk"); b.arm((88, 62), (82, 74), (70, 71), "hold", (-1, 0))
    return [a, b, scroll(41, 69, 65, 77), Regrip(a), Regrip(b)]


@iletter("I")
def _iI():   # smug, arms folded
    m = istand(50, 0, None, True, [(54, 84), (62, 98), (68, 88)], 0.85)
    m.arm(m.sh[0], (39, 73), (55, 74.5), "fist"); m.arm(m.sh[1], (61, 71), (46, 70), "fist")
    m.head(50, 49, mood="smirk")
    return m


@iletter("J")
def _iJ():   # the tail sweeps down and up behind it: the hook
    m = istand(62, 1, None, True, [(56, 82), (48, 98), (30, 102), (18, 92)], 1.3)
    m.head(64, 49, 0.8)
    m.arm(m.sh[1], (50, 70), (58, 75), "fist")
    return m


@iletter("K")
def _iK():   # a pitchfork thrust up and out, kicking forward
    m = Imp()
    m.tail([(24, 82), (14, 90), (8, 82)], 0.9)
    m.arm((31, 61), (42, 66), (53, 57), "hold", (1, -0.4))
    m.leg((29, 81), (28, 91), (24, 100), (1, 0))
    m.torso((30, 59), (29, 80), f=1, belly=0.75)
    m.leg((30, 80), (45, 87), (59, 99), (1, 0.2))
    m.head(30, 49, 0.8, mood="strain")
    m.arm((30, 62), (24, 74), (37, 71), "hold", (1, 0))
    return [m, fork(27, 80, 80, 32), Regrip(m)]


@iletter("L")
def _iL():   # standing tall and looking back over the letter's foot: the tail stretched out along the floor behind
    m = istand(30, -1, None, True, [(33, 80), (37, 94), (50, 103), (66, 103), (84, 101)], 1.35)
    m.head(29, 49, -0.8, mood="smirk")
    m.arm(m.sh[1], (37, 72), (34, 83), "fist")
    return m


@iletter("M")
def _iM():   # hovering between its great arched wings, hooves dangling
    m = Imp()
    for s in (-1, 1):
        X = lambda x: 60 + s * x
        m.wing((X(5), 68), (X(38), 31), [(X(51), 62), (X(49), 104), (X(33), 84), (X(19), 78)], (X(6), 76))
    m.leg((56, 80), (53.5, 90), (55.5, 99), (0, 1), k=0.95); m.leg((64, 80), (66.5, 90), (64.5, 99), (0, 1), k=0.95)
    m.torso((60, 62), (60, 80))
    fur_hem(m, 60, -1)
    m.arm(m.sh[0], (48, 71), (51, 78), "fist"); m.arm(m.sh[1], (72, 71), (69, 78), "fist")
    m.head(60, 52)
    return m


@iletter("N")
def _iN():   # handing a pitchfork down from one to the other
    a = istand(20, 1, None, True, [(16, 80), (6, 90), (2, 82)], 0.85); a.head(20, 49, 0.8); a.arm((20, 62), (30, 64), (37, 53), "hold", (0.7, -0.6))
    b = istand(93, -1, None, True, [(97, 80), (107, 90), (111, 82)], 0.85); b.head(92, 49, -0.8, mood="smirk"); b.arm((93, 62), (86, 77), (67.5, 84), "hold", (-1, 0.1))
    return [a, b, fork(33, 43.5, 76, 101.5, hw=6.6, hl=17), Regrip(a), Regrip(b)]


def _i_ring(second=None):
    m = Imp()
    m.tail([(32, 76), (22, 88), (32, 100), (52, 104), (73, 95), (81, 74), (78, 56), (73, 47)], 1.35, 0.85, end=(-0.8, -0.9))
    m.leg((30, 80), (46, 88), (54, 98), (1, 0), far=True)
    m.torso((38, 53), (30, 78), f=1, bend=5)
    m.leg((30, 80), (42, 92), (44, 99), (1, 0.1))
    m.head(48, 45, 0.9, 6)
    if not second:
        m.arm((37, 57), (58, 63), (74, 52), "hold", (1, -0.35))
    else:
        m.arm((37, 57), *second, "hold", (1, 0.3))
    return m


@iletter("O")
def _iO():   # curled round, holding on to the end of its own tail: a ring
    m = _i_ring()
    return [m]


@iletter("Q")
def _iQ():   # the O, its pitchfork held out across at the lower right
    m = _i_ring(((47, 71), (60, 77)))
    return [m, fork(50, 69, 92, 106, hw=5.5, hl=14), Regrip(m)]


@iletter("P")
def _iP():   # the tail curled up over its back to the nape: the bowl
    m = istand(36, -1, None, True, [(42, 80), (62, 78), (76, 64), (74, 45), (62, 37.5)], 1.35, )
    m.arm(m.sh[1], (33, 73), (25, 66), "fist")
    m.head(35, 49, -0.8, mood="smirk")
    return m


@iletter("R")
def _iR():   # the P striding off, one leg pushing out behind
    m = Imp()
    m.tail([(42, 79), (62, 77), (76, 63), (74, 45), (62, 37.5)], 1.35)
    m.leg((39, 81), (54, 88), (66, 98), (0.3, 1), far=True)
    m.torso((36, 59), (38, 80), f=-1)
    m.leg((38, 81), (34, 91), (35, 100), (-1, 0))
    m.arm(m.sh[1], (33, 73), (25, 66), "fist")
    m.head(35, 49, -0.8)
    return m


@iletter("S")
def _iS():   # hip-shot and sassy: shoulders swung left, hips right, pointing off to the right, the tail round to the left
    m = Imp()
    m.tail([(58, 78), (71, 85), (72, 97), (58, 104), (36, 104), (20, 100), (13, 89)], 1.35)
    m.leg((53.5, 81), (50, 91), (52, 100), (0, 1)); m.leg((61, 80), (62, 91), (61, 100), (0, 1))
    m.torso((42, 58), (57, 79))
    fur_hem(m, 57.5, -0.5, -8)
    m.arm(m.sh[0], (28, 68), (41, 76), "fist")
    m.arm(m.sh[1], (60, 63), (71, 50), "point", (1, -0.2), side=-1)
    m.head(47, 47, 0.45, 10)
    return m


@iletter("T")
def _iT():   # its pitchfork raised overhead in both hands
    m = istand(50, 0, None, True, [(54, 84), (62, 98), (68, 88)], 0.85)
    m.arm(m.sh[0], (33, 55), (32, 38), "hold", (0, -1)); m.arm(m.sh[1], (67, 55), (68, 38), "hold", (0, -1))
    m.head(50, 52, mood="strain")
    return [fork(4, 34, 98, 34), m]


@iletter("U")
def _iU():   # the tail runs along the floor and straight up on the other side
    m = istand(26, -1, None, True, [(31, 82), (42, 99), (60, 103), (77, 94), (82, 72), (82, 44)], 1.45)
    m.arm(m.sh[1], (33, 72), (30, 83), "fist")
    m.head(25, 49, -0.8)
    return m


def _i_leanback(flip=False, x=0, mood="grin"):
    X = (lambda v: x - v) if flip else (lambda v: x + v)
    f = -1 if flip else 1
    m = Imp()
    m.tail([(X(34), 78), (X(25), 85), (X(17), 80)], 0.9, 0.7)
    m.leg((X(37), 81), (X(48), 89), (X(47), 99), (f, 0), far=True)
    m.torso((X(24), 61), (X(36), 80), f=f, belly=0.72, patched=False)
    m.leg((X(36), 81), (X(42), 91), (X(41), 100), (f, 0))
    m.head(X(20), 50, 0.8 * f, -14 * f, mood=mood)
    m.arm((X(24), 64), (X(38), 77), (X(58), 79), "hold", (f, 0.1))
    return m


@iletter("V")
def _iV():   # leaning back from its slanted pitchfork
    m = _i_leanback()
    return [fork(52, 103, 86, 28), m]


@iletter("W")
def _iW():   # two of them not on speaking terms: backs turned, leaning apart, their tails meeting in the middle
    out = []
    for f, X in ((-1, lambda v: v), (1, lambda v: 148 - v)):
        m = Imp()
        m.tail([(X(40), 80), (X(48), 97), (X(58), 92), (X(68), 72), (X(83), 50)], 1.3, 1.0, end=(-f * 0.55, -1))
        m.leg((X(37), 81), (X(38), 91), (X(44), 100), (f, 0), far=True)
        m.torso((X(25), 60), (X(37), 80), f=f, belly=0.88)
        m.leg((X(37), 81), (X(35), 91), (X(39), 100), (f, 0))
        m.head(X(21), 49, 0.8 * f, 10 * f, mood="smirk" if f < 0 else "grin")
        m.arm((X(26), 63), (X(41), 68), (X(34), 76), "fist")
        out.append(m)
    return out


@iletter("X")
def _iX():   # leaping, the pitchfork slung across: body and fork cross
    m = Imp()
    m.arm((36, 58), (50, 63), (59, 57), "hold", (1, -0.3), far=True)
    m.leg((48, 76), (64, 84), (75, 98), (1, 0), far=True)
    m.torso((34, 57), (47, 75), f=1)
    m.leg((47, 77), (60, 87), (64, 99.5), (1, 0))
    m.head(28, 47, 0.8, -18)
    m.arm((34, 60), (31, 74), (38, 82), "hold", (1, 0.2))
    return [m, fork(18, 103, 84, 30), Regrip(m)]


@iletter("Y")
def _iY():   # wings thrown up, hands on its hips
    m = Imp()
    m.wing((45, 62), (20, 30), [(9, 40), (18, 52), (31, 62)], (43, 72)); m.wing((55, 62), (80, 30), [(91, 40), (82, 52), (69, 62)], (57, 72))
    istand(50, 0, m)
    m.arm(m.sh[0], (36, 71), (43, 79), "none"); m.arm(m.sh[1], (64, 71), (57, 79), "none")
    m.head(50, 49)
    return m


@iletter("Z")
def _iZ():   # limbo under its own pitchfork, leaning right back, the tail along the floor behind
    m = Imp()
    m.tail([(41, 78), (37, 94), (44, 103), (64, 103), (85, 101)], 1.35)
    m.arm((54, 60), (49, 51), (50, 39), "hold", (0, -1), far=True)
    m.leg((40, 80), (29, 88), (29, 99), (-1, 0), far=True)
    m.torso((56, 60), (41, 78), f=-1, belly=0.86)
    m.leg((40, 80), (25, 88), (20, 100), (-1, 0))
    m.head(65, 52, -0.8, 18, mood="strain")
    m.arm((53, 62), (42, 53), (35, 39), "hold", (0, -1))
    return [fork(92, 35, 8, 35), m]


# ---------------------------------------------------------------------------------------------------------------
# Phase 6: a new M for fox, cat and puppy (the bowing pair: --m-bow), digits and punctuation for all five creatures.
# EXTRA[creature][character] is laid over the creature's letters by letter_table().
EXTRA = {k: {} for k in ("fox", "cat", "dog", "devil", "skel")}
EXTRA_WIDTH = {k: {} for k in EXTRA}


def extra(chars, who, width=None):
    """Register a drawing for one or more creatures (space separated)."""
    def deco(fn):
        for a in who.split():
            for ch in chars:
                EXTRA[a][ch] = fn
                if width:
                    EXTRA_WIDTH[a][ch] = width
        return fn
    return deco


# -- M: two stems and a deep V between them
@extra("M", "cat", 142)
def _p6_M_cat():   # two cats back to back, each scratching its own post: posts = stems, bodies = the V
    def one(tilt, tl):
        parts, X = rearer(39, 45, -1, r=7.5, tilt=tilt, stretch=16)
        return animal(*parts,
                      leg((42, 64), (35, 63), (28, 59), w=(3.4, 2.7, 2.4), paw=(24, 57), far=True, lift=(-1, -0.6)),
                      leg((46, 71), (38, 78), (29, 76.5), w=(3.7, 2.8, 2.4), paw=(24, 75), lift=(-1, -0.3)),
                      *([tail(tl, 1.15, behind=True)] if tl else []))     # (tails: hidden behind the other cat)
    a = one(-26, None)
    b = one(-24, None)
    return [post(17, 33, w=5), post(125, 33, w=5), a, mirror(b, dx=42)]


@extra("M", "dog", 142)
def _p6_M_dog():   # two puppies sitting back to back on straight forelegs, chests high: forelegs = stems, backs = the V
    def one(tilt, tl):
        cx, cy, hx, hy, g = 24, 57, 58, 90, 104
        parts = [tail(tl, 0.8, behind=True)]
        parts.append(leg((cx + 3, cy + 6), (cx + 3.5, cy + 24), (cx + 3, g - 3.5), w=(4.2, 3.4, 2.9), paw=(cx - 6, g), far=True, stand=True))
        parts.append(tube([(cx + 2, cy + 2), ((cx + hx) / 2, (cy + hy) / 2 - 2), (hx, hy)], [10.5, 9.5, 11]))
        hp = body_ell(hx, hy - 0.5, 13, 12.5, 20, centre=-90, thigh=-165)
        parts.append(hp)
        parts.append(leg((hx - 1, hy + 4), (hx - 8, g - 3.6), w=(5.6, 3.8), paw=(hx - 20, g), root=hp))
        ch = body_ell(cx + 1, cy + 4, 9.5, 11.5, -10, stripes=False)
        parts.append(ch)
        parts.append(tube([(cx + 1, cy - 2), (cx, cy - 11)], [8.5, 7]))
        parts.append(leg((cx - 1, cy + 8), (cx - 3, cy + 24), (cx - 2.4, g - 3.5), w=(5.0, 4.1, 3.2), paw=(cx - 11, g), root=ch, stand=True))
        parts.append(head(cx - 1, cy - 15, 8.6, -1, tilt=tilt))
        return animal(*parts)
    a = one(-8, [(60, 92), (63, 94), (66, 95), (68, 96)])
    b = one(4, [(66, 95), (72, 100), (80, 103), (88, 104)])
    return [a, mirror(b, dx=42)]


@extra("M", "fox", 110)
def _p6_M_fox():   # sitting between two trees, looking up at one, its brush up against the other: | V |
    f = animal(*sitter(26, 45, -1, 8.5, tilt=-14, lean=0.34), tail([(51, 96), (61, 84), (69, 70), (75, 56), (82, 38)], 1.05, behind=True))
    return [tree(12, 33, w=6.5), tree(98, 33, w=6.5), place(f, 1.0, 50, 104, 58, 104)]


# -- digits: fox, cat, puppy
def snooze(pts, r=8.4, bulk=1.0, hd=None, tilt=0, f=1, tail_pts=(), tail_k=None, fore=None, hind=None, flat=False, sleep=True, edge=None, ws=None):
    """Asleep on its side seen from above, the spine along pts (hips first, neck last): haunch, waist, shoulders;
    hd = the head's centre; fore / hind = a leg's joints (root first, the paw last) lying in front of the body."""
    parts = [tail([pts[0]] + list(tail_pts), tail_k or (1.3 if ANIMAL == "fox" else 1.15))]
    n = len(pts)
    base = ws or [11.5, 10.5, 9.2, 9.0, 10.0, 10.2, 8.2]
    w = [base[min(6, round(6 * i / (n - 1)))] * bulk for i in range(n)]
    parts.append(tube(pts, w))
    (x0, y0), (x1, y1) = pts[0], pts[1]
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    hp = body_ell(x0, y0, 14.2 * bulk, 13.0 * bulk, a, centre=a + 180, edge=edge or (a - 80, a + 80))
    parts.append(hp)
    sx, sy = pts[-2]
    sh = body_ell(sx, sy, 11.2 * bulk, 10.8 * bulk, stripes=False)
    parts.append(sh)
    if hind:
        parts.append(leg(*hind[:-1], w=(5.0, 4.4, 4.9) if flat else (5.0, 3.9, 3.2), paw=hind[-1], lift=None if flat else (hind[-1][0] - hind[-2][0], hind[-1][1] - hind[-2][1]), root=hp))
    if fore:
        parts.append(leg(*fore[:-1], w=(4.8, 3.9, 3.2), paw=fore[-1], lift=(fore[-1][0] - fore[-2][0], fore[-1][1] - fore[-2][1]), root=sh))
    parts.append(head(hd[0], hd[1], r, f, tilt=tilt, sleep=sleep, bib=False, outline=True))
    a = animal(*parts)
    for r_ in a.recs:
        if not flat:
            r_.pop("toes", None)
    if ANIMAL == "cat":
        a.clip_white = True
    return a


def nest(cx, cy, rx, ry):
    """A plain bed under a small sleeper seen from above: fox -- a hollow of dry grass with a quiet rim, others -- bed()."""
    if ANIMAL != "fox":
        return bed(cx, cy, rx, ry)
    pts = [(cx + (rx + 0.7 * math.sin(9 * a) + 0.5 * math.sin(17 * a)) * math.cos(a), cy + (ry + 0.6 * math.sin(11 * a + 1)) * math.sin(a)) for a in [2 * math.pi * k / 90 for k in range(90)]]
    b = poly(pts)
    st = []
    for q in range(22):
        a, k = 2 * math.pi * (q + 0.35 * (q % 3)) / 22, (0.92, 0.84, 0.88)[q % 3]
        px, py, t = cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), a + math.pi / 2 + (0.4, -0.35, 0.1)[q % 3]
        st.append(_d([(px - 2.4 * math.cos(t), py - 2.4 * math.sin(t)), (px + 2.4 * math.cos(t), py + 2.4 * math.sin(t))]))
    return Prop(b, " ".join(st), fill="#c9b07a", stroke="#6e5a35", line_col="#8f7646", shade=_D(b, _shift(b, -2, -2.5)), shade_col="#a98f5c")


def board(x0, y0, x1, y1, w):
    """A plain slanting board in the puppy's fence wood."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    A = lambda t, o: (x0 + dx * t + nx * o, y0 + dy * t + ny * o)
    return Prop(poly([A(0, 1), A(1, 1), A(1, -1), A(0, -1)]), " ".join(_d([A(a, o), A(b, o + 0.06)]) for a, b, o in ((0.05, 0.4, 0.35), (0.5, 0.94, 0.3), (0.2, 0.7, -0.15))),
                shade=poly([A(0, -0.3), A(1, -0.3), A(1, -1), A(0, -1)]), **WOOD)


def no_bib(a):
    """The head turned back: its white throat would lie on the back."""
    for r_ in a.recs:
        if r_["kind"] == "head":
            r_["bib"] = False
    return a


def ring(*parts, clip=True):
    """A curled animal whose muzzle white stays on the head (not on the tail tip under it)."""
    a = animal(*parts)
    a.clip_white = clip
    return a


def over(a, *kinds):
    """The animal's head drawn again on top of whatever covers it."""
    hd = [r_ for r_ in a.recs if r_["kind"] == "head"][0]["path"]
    return Lip(a, U(hd, _ring(hd, 3.4)))


@extra("0", "dog", 78)
def _p6_0_dog():   # chasing its own tail, wide awake: the tip is just under its nose
    return [ring(*curled(39, 68, 20.5, 27, -50, -190, None, r=7.8, bulk=0.9, sleep=False, paws=False, head_facing=1, head_tilt=56,
                           fore=[(32, 48), (36, 57), (44, 60), (49, 62)], tail_pts=[(26, 93), (40, 98.5), (54, 93), (60.5, 81), (59, 66)], tail_k=1.3), clip=True)]


@extra("0", "fox cat", 78)
def _p6_0_fox():   # curled up asleep, the tail closing the ring, its tip under the chin
    return [ring(*curled(39, 68, 20.5, 27, -50, -190, None, r=7.6, bulk=0.86, sleep=True, paws=False, head_facing=1, head_tilt=50,
                           fore=[(32, 48), (36, 57), (44, 60), (49, 62)], tail_pts=[(24, 92), (37, 99), (52, 95), (60.5, 81), (58, 62)], tail_k=1.02 if ANIMAL == "fox" else 1.5), clip=ANIMAL != "fox")]


@extra("1", "cat fox", 72)
def _p6_1():   # sitting up straight on top of a tall post (fox: a tree stump), leaning its head out to look down to the left
    fox = ANIMAL == "fox"
    kit = animal(tail([(42, 95), (50, 99), (55, 110), (56, 126), (53, 142)], 0.95 if fox else 1.2),
                 *sitter(27, 45, -1, 9.4, tilt=20, lean=0.1, reach=6, haunch=0.86, far=True))
    stem = [tree(41, 72, w=8)] if fox else [post(41, 72, w=6.5), plank(17, 65, 100, 5)]
    return stem + [place(kit, 0.62, 40, 104, 41, 73.5)]


def crate(x0, x1, y0, y1):
    """The puppy's wooden toy box: two boards between two battens, a bone painted on it."""
    box = poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    m = (y0 + y1) / 2
    b = _bone_shape(((x0 + x1) / 2 - 6, m + 1), ((x0 + x1) / 2 + 6, m + 1), 2.6, 1.15)
    lid = poly([(x0 - 2, y0 - 1), (x1 + 2, y0 - 1), (x1 + 2, y0 + 3.4), (x0 - 2, y0 + 3.4)])
    out = [Prop(box, f"M{x0 + 3.6},{y0 + 3} V{y1 - 1} M{x1 - 3.6},{y0 + 3} V{y1 - 1}", shade=poly([(x1 - 6, y0), (x1, y0), (x1, y1), (x1 - 6, y1)]), **WOOD),
           Prop(lid, f"M{x0 + 3},{y0 + 1.2} H{x1 - 6}", shade=poly([(x0 - 2, y0 + 2), (x1 + 2, y0 + 2), (x1 + 2, y0 + 3.4), (x0 - 2, y0 + 3.4)]), **WOOD)]
    o = Obj(b, "", fill="#f3e9d2", stroke="#6b4a2c", line_col="none")
    o.pen = 0.9
    return out + [o]


@extra("1", "dog", 72)
def _p6_1_dog():   # sitting bolt upright on its toy box, looking down its nose
    a = animal(tail([(56, 98), (64, 101), (71, 96)], 0.85), *sitter(38, 43, -1, 9.2, tilt=20, lean=-0.08, haunch=0.8))
    return [plank(12, 60, 100, 4.6), *crate(23, 49, 79.4, 100), place(a, 0.75, 40, 104, 34, 77.6)]


def _look_back(tail_pts, tail_k, r=9.0, hd=(41, 44)):
    """Sitting facing right, the head turned round to look back to the left: one smooth line from the neck over the shoulders
    and down the back to the haunch, the chest and the forelegs on the right, the tail behind the feet."""
    parts = [tail(tail_pts, tail_k, behind=True),
             leg((60, 74), (60, 87), (58, 100.8), w=(3.6, 3.1, 2.7), paw=(68, 104), far=True, sock=0.9),
             tube([(hd[0] + 4, hd[1] + 5), (55, 51.2), (64.2, 58.4), (60.6, 69.3), (47, 83), (32, 92)], [7.0, 9.7, 10.6, 10.5, 9.9, 10.6])]
    hp = body_ell(30, 92, 12.6, 12.2, -12, centre=-135, edge=(-80, 88))
    parts += [hp, leg((32, 99.8), (42, 101.6), w=(4.2, 3.0), paw=(52, 104))]
    sh = body_ell(62, 63.5, 9.8, 10.6, 20, stripes=False)
    parts += [sh, leg((60, 68), (56, 84), (52, 100.8), w=(4.4, 3.5, 2.8), paw=(62, 104), root=sh, stand=True),
              head(hd[0], hd[1], r, -1, tilt=-2)]
    return no_bib(animal(*parts))


@extra("2", "cat", 90)
def _p6_2_cat():   # sitting facing right, looking back over its shoulder, the tail straight out along the floor
    return _look_back([(52, 100), (64, 101), (76, 101), (90, 99.5)], 1.35)


@extra("2", "fox", 92)
def _p6_2_fox():   # sitting facing right, looking back over its shoulder, the brush straight out along the ground
    return _look_back([(42, 97), (56, 98), (72, 97), (94, 96.5)], 1.0, 9.0)


@extra("2", "dog", 90)
def _p6_2_dog():   # sitting facing right, looking back over its shoulder, the tail straight out along the floor
    return _look_back([(52, 99.5), (64, 101), (77, 100.5), (90, 97.5)], 1.5, 9.0, (40, 43.5))


@extra("3", "fox", 80)
def _p6_3_fox():   # asleep: the bent back is the upper bowl, the brush swept round the lower one, the folded hind leg between
    return [nest(47, 69, 28, 30), snooze([(43, 66), (55, 61), (60, 50), (54, 40), (42, 37.5), (33, 39.5)], hd=(25, 42), r=7.4, f=-1, tilt=-8, bulk=0.8,
                  tail_pts=[(60, 69), (66, 81), (60, 94), (44, 100), (25, 97)], tail_k=1.12, hind=[(43, 65), (34, 65), (36, 72), (27, 73)], fore=[(47, 40), (38, 47), (30, 49.5), (22, 50)])]


@extra("3", "cat dog", 80)
def _p6_3():   # asleep on its bed: the bent back is the upper bowl, the folded hind leg the middle, the long tail swept round the lower one
    dog = ANIMAL == "dog"
    return [nest(47, 69, 28, 30), snooze([(43, 66), (55, 61), (60, 50), (54, 40), (42, 37.5), (33, 39.5)], hd=(25, 41 if dog else 42), r=7.0 if dog else 7.4, f=-1, tilt=-8, bulk=0.72 if dog else 0.8,
                  tail_pts=[(58, 71), (64, 83), (58, 95), (43, 100.5), (26, 99)], tail_k=1.25 if dog else 1.55, flat=True, hind=[(46, 65), (40, 66), (32, 67.5), (20, 69)], fore=[(47, 40), (38, 47), (30, 49.5), (22, 50)])]


@extra("4", "cat dog fox", 92)
def _p6_4():   # sitting on a low shelf (fox: a log) facing the post: its back is the slope, the shelf the bar
    a = animal(tail([(18, 100), (26, 105), (40, 105.5), (50, 103)], 0.9), *sitter(64, 44, 1, 8.8, tilt=-6, lean=0.55, far=False))
    if ANIMAL == "fox":
        base = [tree(65, 33, w=6.5), log(4, 84, 88, 83.5, 8)]
    else:
        base = [post(65, 33, w=5), plank(4, 86, 80, 5.5)]
    return base + [place(a, 0.66, 70, 104, 53, 79.6)]


@extra("5", "cat dog fox", 84)
def _p6_5():   # curled round on its bed, chin on its paws; the tail goes up from its rump and over: stem and top bar
    fox, dog = ANIMAL == "fox", ANIMAL == "dog"
    a = snooze([(37, 59), (49, 56), (61, 61), (66, 74), (61, 88), (48, 96)], hd=(31, 95), r=6.9, f=-1, tilt=2, bulk=0.79,
               tail_pts=[(27, 56), (23, 48), (26, 40), (37, 36.5), (52, 37.5), (69, 35)] if dog else [(26, 56), (22.5, 47), (26, 38.5), (39, 36.5), (57, 37), (75, 36)], tail_k=0.8 if fox else 1.5 if not dog else 1.1,
               fore=[(52, 95), (42, 101), (30, 102), (18, 102)])
    return [rug(47, 80, 32, 24) if dog else nest(47, 80, 32, 24), a]


@extra("6", "cat dog fox", 80)
def _p6_6():   # curled up on its bed, the tail stretched up and over
    fox = ANIMAL == "fox"
    return [nest(43, 79, 28, 20), animal(*curled(42, 80, 21, 15.5, -52, 175, None, r=7.0, bulk=0.74, paws=False, head_facing=-1, head_tilt=-8,
                  fore=[(62, 73), (56, 76), (51, 76.5), (45, 76)] if ANIMAL == "dog" else [(62, 76), (55, 83), (46, 83), (38, 82)], tail_pts=[(17, 66), (23, 51), (35, 40), (49, 35), (61, 36)], tail_k=1.05 if fox else 1.3 if ANIMAL == "cat" else 1.0))]


@extra("7", "cat dog fox", 90)
def _p6_7():   # lying along a shelf (fox: a branch) on a slanting post, looking down
    fox = ANIMAL == "fox"
    g = 44 if fox else 45
    shelf, rp = (log(4, 47.5, 88, 47.5, 6.5), leaning_tree(38, 103, 76, 48, 9.5)) if fox else (plank(4, 85, 45, 5), board(77, 49, 40, 104, 8.5) if ANIMAL == "dog" else ramp(77, 49, 40, 104, 8.5))
    a = animal(*lier(19, 31, -1, length=40, g=g, tilt=-12, far=False), tail([(57, 38), (66, 40), (75, 42), (83, 46), (86, 54)], 0.8 if fox else 0.95, behind=True))
    if ANIMAL != "dog":        # (ears no higher than the other digits)
        a = place(a, 0.92, 40, g, 44.5, g)
    return [rp, shelf, a]


@extra("8", "cat dog fox", 74)
def _p6_8():   # two of them curled up asleep, one above the other
    out = []
    for cy, k in ((86.3, 1.0), (50.0, 0.9)):
        kw = dict(r=7.0 * k, bulk=0.58 * k, paws=False, head_facing=1)
        if ANIMAL == "fox":
            an = curled(37, cy - 0.5, 18.5 * k, 11.8 * k, -58, -172, -372, tail_k=0.92 * k, head_tilt=36, **kw)
        elif ANIMAL == "cat":
            an = curled(37, cy - 0.5, 18.5 * k, 11.8 * k, -58, -228, -378, tail_k=1.0 * k, head_tilt=36, **kw)
        else:
            an = curled(37, cy - 0.5, 18.5 * k, 11.8 * k, -58, -205, -350, tail_k=0.85 * k, head_tilt=34, **kw)
        out += [nest(37, cy - 0.5, 21.5 * k, 15 * k), animal(*an)]
    return out


@extra("9", "cat dog fox", 80)
def _p6_9():   # curled up on its bed, the tail hanging down past the edge
    fox = ANIMAL == "fox"
    return [nest(40, 57, 27, 19.5), animal(*curled(41, 56, 21, 15.5, -232, -5, None, r=7.0, bulk=0.74, paws=False, head_facing=1, head_tilt=2,
                  fore=[(21, 60), (28, 57), (37, 58), (45, 59)] if ANIMAL == "dog" else [(21, 60), (28, 53), (37, 54), (45, 55)], tail_pts=[(67, 71), (62, 86), (49, 97), (34, 102), (22, 100)], tail_k=1.05 if fox else 1.3 if ANIMAL == "cat" else 1.0))]


def _xf_d(d, m):
    """An svg path string moved by the affine matrix m."""
    from fontTools.svgLib.path import parse_path
    from fontTools.pens.transformPen import TransformPen
    pen = SVGPathPen(None)
    parse_path(d, TransformPen(pen, m))
    return pen.getCommands()


def imp_place(im, k, ox, oy, tx, ty, deg=0.0, flip=False):
    """A whole imp scaled by k (and turned, mirrored) about (ox, oy), moved to (tx, ty)."""
    from fontTools.pens.transformPen import TransformPen
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = (k * c * (-1 if flip else 1), k * s_ * (-1 if flip else 1), -k * s_, k * c)
    m = m + (tx - (m[0] * ox + m[2] * oy), ty - (m[1] * ox + m[3] * oy))
    pt = lambda x, y: (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])
    def T(p):
        out = P(); p.draw(TransformPen(out.getPen(), m)); return out
    b = Imp(im.front)
    b.items = [(_xf_d(p, m) if role == "stroke" else T(p), role, root and (*pt(*root[:2]), root[2] * k), far, inner) for p, role, root, far, inner in im.items]
    b.lines = [_xf_d(d, m) for d in im.lines]
    b.svg = [(kind, _xf_d(d, m), a if kind == "fill" else max(0.45, a * k)) for kind, d, a in im.svg]
    b.fists = [T(p) for p in im.fists]
    return b


def pillar(x, top, w=8, bottom=104.5):
    """A stone column: a capital, a shaft with cracks, a broad stepped base."""
    parts = [(x - w * 1.45, top, x + w * 1.45, top + 4.5), (x - w, top + 4, x + w, bottom - 7), (x - w * 1.5, bottom - 8, x + w * 1.5, bottom - 4), (x - w * 2.3, bottom - 4.5, x + w * 2.3, bottom)]
    p = U(*[poly([(a, b), (c, b), (c, d), (a, d)]) for a, b, c, d in parts])
    lines = (f"M{x - w * 1.1},{top + 4.5} L{x + w * 1.1},{top + 4.5} M{x - w * 1.1},{bottom - 8} L{x + w * 1.1},{bottom - 8} M{x - w * 1.5},{bottom - 4.2} L{x + w * 1.5},{bottom - 4.2} "
             f"M{x - w * 0.4},{top + 9} L{x - w * 0.4},{bottom - 11} M{x + w * 0.25},{top + 9} L{x + w * 0.25},{bottom - 11}")
    return Prop(p, lines, shade=poly([(x + w * 0.5, top), (x + w * 3, top), (x + w * 3, bottom), (x + w * 0.5, bottom)]), **BASALT)


@extra("0", "devil", 74)
def _i0():   # sitting in a long hanging loop of chain as on a swing
    m = Imp()
    m.arm((31, 66), (17, 70), (5, 59), "fist", (-0.5, -1))
    m.arm((43, 66), (57, 70), (69, 59), "fist", (0.5, -1))
    m.torso((37, 63), (37, 82))
    m.leg((33, 83), (25, 88), (27, 97), (-1, 0.2), k=0.9)
    m.leg((41, 83), (49, 88), (47, 97), (1, 0.2), k=0.9)
    m.head(37, 53, 0, r=9.6)
    lp = [(37 + 27.5 * math.sin(t) , 67.5 + 33.5 * math.cos(t)) for t in [2 * math.pi * q / 200 for q in range(201)]]
    return chain(_arc_pts(lp, 1.0), 4.6) + [imp_place(m, 0.74, 37, 98, 37, 98)]


@extra("1", "devil", 72)
def _i1():   # a gargoyle crouched on top of its pillar, leaning out to the left
    m = Imp()
    m.wing((50, 66), (60, 57), [(66, 72), (62, 88)], (54, 84), sag=0.1)
    m.leg((50, 86), (32, 84), (38, 98), (-1, 0), far=True)
    m.torso((40, 64), (51, 88), f=-1, bend=4)
    m.leg((51, 88), (36, 85), (44, 100), (-1, 0))
    m.head(31, 54, -0.85, -8)
    m.arm((42, 68), (32, 80), (30, 98), "fist", (0, 1))
    return [pillar(38, 74, 7), imp_place(m, 0.72, 44, 104, 40, 74.5)]


@extra("2", "devil", 90)
def _i2():   # creeping along, back humped, claws out; the tail curls down behind it and runs out along the floor
    m = Imp()
    m.tail([(60, 72), (66, 80), (58, 90), (45, 99), (52, 104), (68, 103.5), (82, 102)], 1.3)
    m.arm((49, 56), (37, 64), (25, 60), "open", (-1, 0.5), far=True)
    m.leg((57, 78), (46, 87), (37, 99), (-1, 0), far=True)
    m.torso((49, 54), (59, 76), f=-1, bend=5.5)
    m.leg((58, 78), (45, 90), (30, 100), (-1, 0))
    m.head(43, 45, -0.85, -4)
    m.arm((51, 58), (40, 68), (28, 66), "open", (-1, 0.7), side=-1)
    return m


@extra("3", "devil", 82)
def _i3():   # sitting on the bend of its own tail, reaching out: arm and hump are the upper bowl, the tail the lower one
    m = Imp()
    m.tail([(56, 78), (74, 81), (84, 94), (76, 110), (54, 117), (30, 115), (16, 107)], 1.7, 1.1)
    m.arm((48, 54), (32, 52), (16, 46), "open", (-1, -0.2), far=True)
    m.leg((54, 78), (36, 70), (24, 82), (-1, 0.3), far=True)
    m.torso((45, 50), (57, 75), f=-1, bend=7)
    m.leg((55, 79), (36, 76), (22, 86), (-1, 0.3))
    m.head(37, 41, -0.9, -4)
    m.arm((49, 55), (33, 59), (17, 53), "open", (-1, 0.1), side=-1)
    return imp_place(m, 0.80, 50, 117, 44, 103)


@extra("4", "devil", 92)
def _i4():   # one great wing swept back and down to a level edge (the slope and the bar), itself the stem
    m = Imp()
    m.wing((59, 64), (52, 33), [(8, 79), (26, 78), (42, 78)], (58, 80), sag=0.05)
    istand(62, 1, m)
    m.head(64, 49, 0.8)
    m.arm(m.sh[1], (64, 75), (76, 78), "flat", (1, 0))
    return m


@extra("5", "devil", 86)
def _i5():   # its pitchfork held out level overhead, sitting on the bend of its own tail: bar, stem and bowl
    m = Imp()
    m.tail([(34, 81), (52, 80), (72, 88), (79, 104), (66, 120), (42, 124), (18, 117)], 1.7, 1.1)
    m.arm((29, 57), (17, 46), (22, 28), "hold", (0, -1), far=True)
    m.leg((31, 82), (19, 84), (21, 97), (-1, 0.2), far=True)
    m.torso((33, 56), (32, 80), f=-1)
    m.leg((32, 83), (22, 89), (27, 101), (-1, 0.2))
    m.head(30, 45, -0.8, mood="strain")
    m.arm((32, 58), (50, 52), (52, 28), "hold", (0, -1))
    b = imp_place(m, 0.76, 40, 124, 38, 103.5)
    return [fork(14, 33, 86, 33, w=1.8, hw=6.2, hl=15), b]


@extra("6", "devil", 80)
def _i6():   # hunched over, hugging the end of its own tail, which has come all the way round: a closed ring below
    m = Imp()
    m.add(m.limb([(28, 80), (19, 88), (22, 99), (40, 104), (60, 102), (72, 91), (69, 78), (55, 72), (38, 74)], [4.2, 4.2, 4.2, 4.1, 4.0, 3.9, 3.7, 3.5, 3.2], 12), "skin", (28, 80, 5))
    m.leg((29, 80), (41, 87), (44, 98), (1, 0), far=True)
    m.torso((41, 54), (27, 78), f=1, bend=6)
    m.leg((28, 81), (36, 91), (34, 100), (1, 0))
    m.head(52, 45, 0.9, 10, mood="smirk")
    m.arm((37, 58), (38, 73), (53, 73), "fist", (1, -0.1))
    return m


@extra("7", "devil", 84)
def _i7():   # leaning right back under its own pitchfork
    m = Imp()
    m.arm((54, 60), (49, 51), (50, 39), "hold", (0, -1), far=True)
    m.leg((40, 80), (31, 89), (33, 99), (-1, 0), far=True)
    m.torso((56, 60), (41, 78), f=-1, belly=0.86)
    m.leg((40, 80), (27, 88), (24, 100), (-1, 0))
    m.head(65, 52, -0.8, 18, mood="strain")
    m.arm((53, 62), (42, 53), (35, 39), "hold", (0, -1))
    return [fork(78, 35, 3, 35), m]


def _i8_ring():
    """An imp curled round, holding the end of its own tail (the O's pose, broader and lower)."""
    m = Imp()
    m.tail([(24, 78), (12, 88), (22, 101), (48, 105), (74, 98), (86, 80), (82, 62), (75, 52)], 1.7, 0.95, end=(-0.8, -0.9))
    m.leg((24, 82), (42, 88), (52, 98), (1, 0), far=True)
    m.torso((36, 56), (24, 79), f=1, bend=5)
    m.leg((24, 82), (38, 92), (41, 99), (1, 0.1))
    m.head(48, 50, 0.9, 6, r=12.4)
    m.arm((35, 60), (57, 67), (74, 57), "fist", (1, -0.35))
    return m


@extra("8", "devil", 80)
def _i8():   # hands joined high over its horns: the upper ring; standing in the ring of its own tail: the lower one
    m = Imp()
    m.tail([(43, 78), (55, 74), (65, 82), (64, 95), (53, 103), (40, 104.5), (27, 103), (16, 95), (15, 84), (20, 77)], 1.45, 0.95, end=(1, -0.55))
    m.torso((40, 63), (40, 80), k=0.86)
    m.leg((36, 81), (31, 89), (34, 98), (-1, 0), k=0.86)
    m.leg((44, 81), (49, 89), (46, 98), (1, 0), k=0.86)
    m.head(40, 54, 0, r=8.4)
    m.arm((35, 65), (18, 53), (33.5, 34), "fist", (1, -0.2), k=1.05)
    m.arm((45, 65), (62, 53), (46.5, 34), "fist", (-1, -0.2), k=1.05)
    return m


@extra("9", "devil", 80)
def _i9():   # striding off, the tail curled up over its back to the nape: the ring
    m = Imp()
    m.tail([(52, 79), (33, 80), (15, 66), (16.5, 47), (28, 38)], 1.4, 0.85, end=(1, 0.18))
    m.leg((54, 81), (46, 91), (34, 99), (0.3, 1), far=True)
    m.torso((57, 59), (55, 80), f=1)
    m.leg((55, 81), (58, 91), (51, 100), (1, 0))
    m.arm(m.sh[1], (62, 73), (69, 66), "fist")
    m.head(58, 49, 0.8)
    return m


def slab(x0, x1, y=99.5, bottom=104.5):
    """A low grave slab."""
    return Prop(U(poly([(x0, y), (x1, y), (x1, y + 2.6), (x0, y + 2.6)]), poly([(x0 + 3, y + 2), (x1 - 3, y + 2), (x1 - 3, bottom), (x0 + 3, bottom)])), f"M{x0 + 3},{y + 2.7} L{x1 - 3},{y + 2.7}",
                fill="#9a9aa3", stroke="#26252b", line_col="#5d5c66", shade=poly([(x0, y + 2.6), (x1, y + 2.6), (x1, bottom), (x0, bottom)]), shade_col="#83838c")


def _sk_x(f=1, c=50.0):
    """Mirror helper: X(v) for a pose written facing right."""
    return (lambda v: v) if f > 0 else (lambda v: 2 * c - v)


def iron_hoop(cx, cy, rx, ry, w=4.4):
    """A tall wrought-iron ring hanging from a short chain link."""
    p = _D(ell(cx, cy, rx, ry, n=80), ell(cx, cy, rx - w, ry - w, n=80))
    return Prop(p, _d(_ell_pts((cx, cy), rx - w * 0.36, ry - w * 0.36, 0, 60)[32:46]), fill="#4a4752", stroke="#121014", line_col="#8d8a99")


@extra("0", "skel", 72)
def _k0():   # lounging in a tall iron hoop as in a new moon: back along one side, legs along the other
    sk = skeleton((26, 50), (18.5, 58), (25, 90), [((22, 72), (32, 79)), ((24, 73), (34, 80))], [((45, 93), (54, 76)), ((46, 94), (55.5, 77))], view="side", f=1, tilt=4, curve=5, s=1.1,
                  hands=[(1, 0.3), (1, 0.3)], feet=[(0.2, -1), (0.25, -1)])
    return [iron_hoop(36, 68, 30, 36.5), sk]


@extra("1", "skel", 72)
def _k1():   # standing to attention on a grave slab in profile, saluting: the forearm is the flag
    sk = skeleton((41, 40), (43, 49), (43, 68), [((52, 60), (47, 70)), ((24.5, 55), (27, 41.5))],
                  [((43, 84), (43, 97.5)), ((45, 84), (45, 97.5))], view="side", f=-1, hands=[None, (0.75, -0.7)], feet=[(-1, 0.1), (-1, 0.1)])
    return [slab(18, 66), sk]


@extra("2", "skel", 84)
def _k2():   # sitting back over its heels, back bowed, an arm thrown up and over
    X = _sk_x(-1, 44)
    arm = ((X(38), 39), (X(55), 34))
    return skeleton((X(49), 48), (X(38), 55), (X(55), 82), [arm, arm], [((X(69), 98), (X(42), 101)), ((X(70), 99), (X(43), 102))], view="side", f=-1, tilt=-14, curve=10,
                    s=1.25, hands=[(-1, 0.25), (-1, 0.25)], feet=[(1, 0.08), (1, 0.08)])


def _acrobat(y0, h, x0=20.0, w=42.0, s=0.88):
    """An acrobat arched right back, facing left: hands at the top left, the body bent round to the right, feet at the bottom
    left (a shallow bowl from y0 down to y0 + h, x0 to x0 + w)."""
    T = lambda x, y: (x0 + x * w, y0 + y * h)
    arm = (T(0.36, 0.02), T(0.06, 0.03))
    legs = [(T(0.52, 0.93), T(0.04, 0.97)), (T(0.55, 0.96), T(0.07, 1.0))]
    return skeleton(T(0.47, 0.30), T(0.68, 0.17), T(0.93, 0.68), [arm, arm], legs, view="side", f=-1, tilt=-30, curve=4,
                    s=s, hands=[(-1, 0.05, "fist"), (-1, 0.05, "fist")], feet=[(-1, 0.05), (-1, 0.05)])


@extra("3", "skel", 80)
def _k3():   # acrobats: one stands arched right back and holds the other one up by the feet
    return [_acrobat(68, 34, x0=16, w=52), _acrobat(32.5, 32, x0=17, w=48)]


@extra("4", "skel", 92)
def _k4():   # mowing: the scythe's pole is the slope, its blade the bar, the reaper the stem
    sk = skeleton((64, 41), (66, 50), (66, 70), [((56, 61), (45, 54)), ((54, 66), (35, 63))], [((65, 86), (65, 102)), ((67, 86), (67, 102))], view="side", f=-1, tilt=-8,
                  hands=[(-0.6, 0.2, "fist"), (-0.6, 0.2, "fist")], feet=[(-1, 0.1), (-1, 0.1)])
    blade, pole, collar = scythe(54, 42, 12, 79, 74, side=1, sweep=1.5)
    return [blade, sk, pole, collar]


def big_bone(x0, y0, x1, y1, w=5.0):
    b = Bones()
    b.add(_bone_shape((x0, y0), (x1, y1), w, 1.25))
    return b


@extra("5", "skel", 82)
def _k5():   # a deep squat, a short-handled scythe held upright in front: blade = bar, handle and back = stem, legs = bowl
    sk = skeleton((36, 52), (32, 61), (30, 79), [((42, 66), (30, 62)), ((44, 68), (31, 70))], [((61, 83), (38, 99)), ((62, 85), (37, 101))], view="side", f=1, s=1.15,
                  hands=[(-1, 0, "fist"), (-1, 0, "fist")], feet=[(-1, 0.05), (-1, 0.05)])
    return scythe(23, 78, 23, 36, 58, side=1, sweep=4) + [sk]


@extra("6", "skel", 80)
def _k6():   # the C's long stretch, a wreath in its lap
    arm = ((28, 44), (45, 34.5))
    sk = skeleton((41, 49.5), (31, 59), (30, 97), [arm, arm], [((49, 100), (67, 101)), ((50, 102), (68, 102))], view="side", f=1, tilt=20, curve=14, s=1.22, hands=[(1, 0.12), (1, 0.12)], feet=[(0.2, -1), (0.25, -1)])
    return [sk] + wreath(48, 82, 20, 11.5)


@extra("7", "skel", 86)
def _k7():   # the reaper leaning back on its scythe: blade = bar, pole and body = the slope
    sk = skeleton((74, 52), (70, 61), (59, 78), [((62, 70), (57, 68)), ((64, 72), (54, 73))], [((52, 90), (46, 101)), ((54, 91), (48, 102))], view="side", f=-1, tilt=10,
                  hands=[(-1, -0.3, "fist"), (-1, -0.3, "fist")], feet=[(-1, 0.1), (-1, 0.1)])
    return scythe(32, 104, 74, 38, 64, side=-1, sweep=5) + [sk]


@extra("8", "skel", 76)
def _k8():   # an acrobat in two iron hoops, one held up round its head, its knees and feet in the other
    sk = skeleton((38, 50), (38, 61.5), (38, 73), [((25, 60), (20.5, 46)), ((51, 60), (55.5, 46))], [((25, 87), (33.5, 98)), ((51, 87), (42.5, 98))], view="front", s=1.0,
                  hands=[(-0.5, -1, "fist"), (0.5, -1, "fist")], feet=[(-1, 0.12), (1, 0.12)])
    return [iron_hoop(38, 49.5, 20.5, 18, 4.2), iron_hoop(38, 85, 24.5, 19.5, 4.6), sk]


@extra("9", "skel", 80)
def _k9():   # the mourner walking off, a wreath held up in front
    X = _sk_x(-1, 45)
    sk = skeleton((X(27), 41), (X(28), 50), (X(29), 70), [((X(37), 61), (X(45), 62)), ((X(34), 63), (X(46), 66))], [((X(36), 85), (X(46), 100)), ((X(28), 87), (X(32), 102))], view="side", f=-1,
                  hands=[(-1, -0.35, "fist"), (-1, -0.35, "fist")], feet=[(-1, 0.1), (-1, 0.1)])
    return wreath(X(58), 52, 19, 10.5) + [sk]


# -- punctuation: small themed objects in the same shaded style. Materials per creature:
#    fox -- brush, black paw, branches, berries; cat -- grey paw, yarn, sisal rods, feathers; puppy -- gold paw, ball, bones,
#    rope toy, stick; devil -- glowing coal, horn, chain, charred logs, flames, fork; skeleton -- skull, bones, spine, iron fence.
class Obj(Prop):
    """A Prop with the creatures' heavier outline."""
    pen = 2.0


def _arc_pts(line, step=1.0):
    """A polyline resampled evenly: [(x, y, ux, uy)]."""
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(line, line[1:]))
    n = max(2, int(round(tot / step)))
    out = []
    for k in range(n + 1):
        (x, y), (ux, uy) = polyline_at(line, min(tot * k / n, tot - 1e-6))
        out.append((x, y, ux, uy))
    return out


def _flow(ctrl, sig=4.0, keep=()):
    """A smooth line through ctrl without the little kinks a spline has at its points, evenly sampled: [(x, y, ux, uy)]."""
    p = [a[:2] for a in _arc_pts(catmull(ctrl, 14), 1.0)]
    n, R_ = len(p) - 1, int(sig * 2.5)
    out = []
    for i in range(n + 1):
        r = min(R_, i, n - i)                 # the ends stay where they are
        ws = [math.exp(-j * j / (2 * sig * sig)) for j in range(-r, r + 1)]
        out.append(tuple(sum(w * p[i + j][c] for j, w in zip(range(-r, r + 1), ws)) / sum(ws) for c in (0, 1)))
    return _arc_pts(out, 1.0)


def _turned(shape_fn, cx, cy, flip):
    """flip: the point mirrored through (cx, cy) (an opening quote = the closing one turned half round)."""
    return (lambda p: (2 * cx - p[0], 2 * cy - p[1])) if flip else (lambda p: p)


def _light(path, d=1.5):
    return _D(path, _shift(path, d * 0.8, d))


def solid_obj(path, col, lines="", pen=2.0, inner=None):
    """An outlined object with a shaded lower right edge and a lit upper left one. col = (fill, shade, light, outline, line)."""
    o = Obj(path, lines, fill=col[0], stroke=col[3], line_col=col[4], shade=_D(path, _shift(path, -1.7, -2.0)), shade_col=col[1])
    o.pen = pen
    hi = Obj(_light(inner) if inner else _I(_light(path), _D(path, _ring(path, pen))), "", fill=col[2], stroke="none", line_col="none")
    return [o, hi]


FURCOL = dict(fox=("#e5732a", "#b9521a", "#f39a52", "#2b211b", "#8d3f14"), cat=("#a9a7b5", "#85838f", "#c3c1cd", "#2b211b", "#6b6976"),
              dog=("#e2a654", "#b8782f", "#f2c681", "#2b211b", "#a56b28"))
YARN = ("#d9657c", "#ac4259", "#f0a0ae", "#4a1c28", "#8f3047")
ROPE = ("#ecdcb8", "#c5ab78", "#fbf3df", "#4a3826", "#a58a56")
BALL = ("#cfdc4e", "#9fae2f", "#e9f29a", "#3c4216", "#ffffff")
BARKC = ("#8d6b4c", "#6e5139", "#ab8763", "#33261a", "#5f4632")
SISAL = ("#e3d2b4", "#c6ad84", "#f4e9d3", "#5b4a36", "#a88d65")
BERRY = ("#c93a35", "#93221f", "#ee7f74", "#3d100e", "#7a1a18")
LEAF = ("#7d9a4a", "#5d7734", "#a3bd70", "#29361a", "#4a6129")
HORNC = ("#ead8a8", "#b89b64", "#f9f0d4", IMP_LINE, "#8f7340")
CHARC = ("#5e4d48", "#40322e", "#7d6a63", "#1f1513", "#2f2320")
IRON = ("#6d6e7a", "#494a55", "#a3a4b0", "#19171d", "#c9cad4")
FLAME = ("#f39a2f", "#d8602a", "#ffd65a", IMP_LINE, "#ffd65a")
BONEC = (BONE["fill"], BONE["shade"], BONE["hi"], BONE["line"], "#a8997a")


# dots
def paw_dot(cx, cy, k=1.0):
    """A paw held up, seen from below: a round furry foot, one big pad, four toe beans. About 17 wide."""
    fur = FURCOL[ANIMAL] if ANIMAL != "fox" else ("#43322b", "#2b1f1a", "#6b5347", "#1c1310", "#2b1f1a")
    pad = {"cat": ("#f2a3b5", "#8f4257"), "dog": ("#4a3428", "#2b1f18"), "fox": ("#a98672", "#2b1c15")}[ANIMAL]
    toes = [(-5.6, -1.6, 2.9), (-2.1, -5.2, 3.1), (2.1, -5.2, 3.1), (5.6, -1.6, 2.9)]
    foot = U(ell(cx, cy + 1.8 * k, 7.4 * k, 6.2 * k), *[ell(cx + x * k, cy + y * k, r * k, (r + 0.4) * k) for x, y, r in toes])
    pads = U(poly(closed_spline([(cx + x * k, cy + y * k) for x, y in ((0, -0.7), (3.0, 1.4), (4.1, 4.4), (1.9, 5.6), (0, 4.9), (-1.9, 5.6), (-4.1, 4.4), (-3.0, 1.4))])),
             *[ell(cx + x * k, cy + (y - 0.1) * k, r * 0.52 * k, r * 0.62 * k) for x, y, r in toes])
    b = Obj(pads, "", fill=pad[0], stroke=pad[1], line_col="none")
    b.pen = 0.6
    return [*solid_obj(foot, fur), b]


def skull_dot(cx, cy, k=1.0):
    b = Bones()
    skull(b, cx, cy - 0.9 * k, 1.12 * k)
    return [b]


def dot(cx, cy=96.6, k=1.0):
    if ANIMAL == "devil":
        return round_ball(cx, cy, 8.0 * k)
    return skull_dot(cx, cy, k * 1.03) if ANIMAL == "skel" else paw_dot(cx, cy, k * 1.04)


# strands: something long and bendy along a line
def _twist(pts, ws, pitch=4.6, slant=0.9):
    """Short slanting strokes across a strand (yarn, rope)."""
    out = []
    n = max(1, int(len(pts) / pitch))
    for q in range(1, n):
        i = min(len(pts) - 2, int(q * pitch))
        x, y, ux, uy = pts[i]
        w = ws[i] * 0.72
        nx, ny = -uy, ux
        out.append(_d([(x + nx * w - ux * w * slant, y + ny * w - uy * w * slant), (x - nx * w + ux * w * slant, y - ny * w + uy * w * slant)]))
    return " ".join(out)


def strand(ctrl, w=4.0, ends=(1.0, 1.0), over=None, plain=False):
    """The creature's strand through the points ctrl (half-width w, tapering to ends[0] / ends[1] of it).
    over=(0, t): the strand up to t passes over the rest of it."""
    pts = _flow(ctrl)
    n = len(pts) - 1
    if ANIMAL == "skel" and not plain:
        if over:                  # leave the strand out where the beginning crosses it
            i = int(n * over[1])
            near = lambda q: min(math.hypot(pts[q][0] - x, pts[q][1] - y) for x, y, *_ in pts[:i]) < w * 1.75
            cut = [q for q in range(i + int(w * 3), n + 1) if near(q)]
            runs, a = [], i
            for q in cut:
                if q - a > w * 1.6:
                    runs.append(pts[a:q])
                a = q + 1
            runs.append(pts[a:])
            return [x for r in runs for x in spine(r, w)] + spine(pts[:i + 1], w)
        return spine(pts, w)
    if ANIMAL == "devil" and not plain:
        if over:                  # the crossing stretch laid on top afterwards
            i = int(n * over[1])
            return chain(pts[i:], w) + chain(pts[:i + 1], w)
        return chain(pts, w)
    ws = [w * (min(1.0, ends[0] + (1 - ends[0]) * min(1, 5 * i / n)) * min(1.0, ends[1] + (1 - ends[1]) * min(1, 5 * (n - i) / n))) for i in range(n + 1)]
    col = {"fox": BARKC, "cat": YARN, "dog": ROPE}[ANIMAL]
    def texture(p, q):
        if ANIMAL == "fox":
            return " ".join(_d([(x - uy * o * w, y + ux * o * w) for x, y, ux, uy in p[a:a + 9]]) for a, o in [(j, (0.35, -0.3, 0.05)[(j // 7) % 3]) for j in range(4, len(p) - 10, 7)])
        return _twist(p, q, 4.4 if ANIMAL == "cat" else 5.2, 0.9)
    def layers(p, q):
        return solid_tube([a[:2] for a in p], q), solid_tube([a[:2] for a in p], [max(0.3, r - 0.95) for r in q])
    body, inner = layers(pts, ws)
    out = solid_obj(body, col, texture(pts, ws), inner=inner)
    if over:                      # the beginning of the strand again, on top, cut off square at over[1]
        i = int(n * over[1])
        p, q = pts[:i + 14], ws[:i + 14]
        body, inner = layers(p, q)
        x, y, ux, uy = p[0]
        ln = [(x - ux * 9, y - uy * 9, ux, uy)] + [p[0]] + p[1:i + 1]
        cut = poly([(x - uy * (w + 1), y + ux * (w + 1)) for x, y, ux, uy in ln] + [(x + uy * (w + 1), y - ux * (w + 1)) for x, y, ux, uy in ln[::-1]])
        edge = _I(_ring(body, 2.0), cut)
        out += [Obj(_I(body, cut), texture(p[:i], q[:i]), fill=col[0], stroke="none", line_col=col[4], shade=_I(_D(body, _shift(body, -1.7, -2.0)), cut), shade_col=col[1]),
                Obj(_I(_light(inner), cut), "", fill=col[2], stroke="none", line_col="none"),
                Obj(edge, "", fill=col[3], stroke="none", line_col="none")]
    return out


def chain(pts, w):
    """An iron chain: flat links with links seen edge-on between them."""
    n = len(pts) - 1
    pitch = w * 1.62
    k = max(2, int(round(n / pitch)))
    k += k % 2                                  # begins and ends with a flat link
    faces, edges = [], []
    for q in range(k + 1):
        x, y, ux, uy = pts[min(n, int(round(n * q / k)))]
        a = math.degrees(math.atan2(uy, ux))
        if q % 2:
            edges += solid_obj(poly(_ell_pts((x, y), w * 1.5, w * 0.42, a, 24)), IRON, pen=1.6)
        else:
            faces += solid_obj(_D(poly(_ell_pts((x, y), w * 1.45, w * 1.06, a, 30)), poly(_ell_pts((x, y), w * 0.66, w * 0.34, a, 20))), IRON, pen=1.6)
    return faces + edges


def spine(pts, w, end=1.0, back=False):
    """A backbone: drum-shaped vertebrae with a pointed spur on either side, small dark discs between them.
    end: size at the far end. back: laid from the far end, so the near end lies on top."""
    b = Bones()
    n = len(pts) - 1
    q, at = 0.0, []
    while q <= n + 0.01:
        at.append(q)
        q += w * 1.5 * (1 + (end - 1) * q / n)
    if end == 1.0:
        at = [n * i / (len(at) - 1) for i in range(len(at))]
    for q in at[::-1] if back else at:
        x, y, ux, uy = pts[min(n, int(round(q)))]
        r = w * (1 + (end - 1) * q / n)
        A = lambda a, c: (x + ux * a * r - uy * c * r, y + uy * a * r + ux * c * r)
        if q != (at[0] if back else at[-1]):
            g = -1 if back else 1
            b.add(poly([A(0.3 * g, -0.42), A(1.2 * g, -0.42), A(1.2 * g, 0.42), A(0.3 * g, 0.42)]), "small")
        spur = lambda s: poly(closed_spline([A(-0.42, s * 0.5), A(-0.2, s * 1.2), A(0.06, s * 1.5), A(0.3, s * 1.14), A(0.36, s * 0.5)], corners=(0, 4)))
        drum = poly(closed_spline([A(-0.56, -0.84), A(0, -0.7), A(0.56, -0.84), A(0.62, 0), A(0.56, 0.84), A(0, 0.7), A(-0.56, 0.84), A(-0.62, 0)]))
        b.add(U(drum, spur(1), spur(-1)))
    return [b]


# bars: something straight and stiff
def bar(x0, y0, x1, y1, w=3.6):
    """The creature's straight piece from (x0, y0) to (x1, y1), half-width w."""
    if ANIMAL in ("dog", "skel"):
        p = _bone_shape((x0, y0), (x1, y1), w * (1.25 if ANIMAL == "dog" else 1.1), 1.15 if ANIMAL == "dog" else 1.0)
        return solid_obj(p, BONEC if ANIMAL == "skel" else ("#f3e9d2", "#d3c199", "#fffaf0", "#4a3a2a", "#c2ae8a"), pen=1.8)
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    nx, ny = -uy, ux
    A = lambda a, b: (x0 + ux * a + nx * b, y0 + uy * a + ny * b)
    if ANIMAL == "cat":           # a sisal-wound rod
        p = U(poly([A(0, -w), A(ln, -w), A(ln, w), A(0, w)]), *[poly(_ell_pts(A(a, 0), 1.2, w, math.degrees(math.atan2(uy, ux)), 16)) for a in (0, ln)])
        lines = " ".join(_d([A(a - 0.9, -w), A(a + 0.9, w)]) for a in [2.6 + 3.4 * q for q in range(int((ln - 3) / 3.4) + 1)])
        return solid_obj(p, SISAL, lines)
    if ANIMAL == "fox":           # a length of branch
        jit = (0.3, -0.5, 0.4, -0.2, 0.5, -0.4, 0.2)
        top = [A(ln * q / 6, -w * (1.06 - 0.02 * q) + jit[q]) for q in range(7)]
        bot = [A(ln * q / 6, w * (1.06 - 0.02 * q) + jit[(q + 3) % 7]) for q in range(7)]
        p = U(poly(top + bot[::-1]), poly(_ell_pts(A(0, 0), w * 0.45, w * 1.04, math.degrees(math.atan2(uy, ux)), 18)), poly(_ell_pts(A(ln, 0), w * 0.45, w * 0.96, math.degrees(math.atan2(uy, ux)), 18)))
        lines = " ".join(_d([A(ln * a, w * o), A(ln * b, w * (o + 0.12))]) for a, b, o in ((0.12, 0.42, -0.35), (0.3, 0.62, 0.3), (0.58, 0.88, -0.3))) + " " + _d(_ell_pts(A(0.3, 0), w * 0.2, w * 0.5, math.degrees(math.atan2(uy, ux)), 14))
        return solid_obj(p, BARKC, lines)
    jit = (0.6, -0.7, 0.4, -0.5, 0.7, -0.4, 0.3)     # devil: a charred log, glowing cracks
    top = [A(ln * q / 6, -w * 1.05 + jit[q]) for q in range(7)]
    bot = [A(ln * q / 6, w * 1.05 + jit[(q + 2) % 7]) for q in range(7)]
    p = poly(top + [A(ln + 1.4, -w * 0.3), A(ln - 0.4, w * 0.25)] + bot[::-1] + [A(-1.2, w * 0.35), A(0.6, -w * 0.2)])
    cr = [_line_path([A(ln * a, w * o), A(ln * (a + 0.09), w * (o + 0.45)), A(ln * (a + 0.17), w * (o + 0.05)), A(ln * (a + 0.26), w * (o + 0.4))], 1.3) for a, o in ((0.14, -0.4), (0.56, -0.15))]
    glow = Obj(U(*cr), "", fill="#f7a13a", stroke="#c1431d", line_col="none")
    glow.pen = 0.5
    return [*solid_obj(p, CHARC), glow]


def brush(ctrl, k=1.0, prof=None, tip=0.74):
    """A fox's brush by itself: full at the root end, narrowing to its white tip (the end of ctrl)."""
    pts = _flow(ctrl)
    n = len(pts) - 1
    prof = prof or (0.72, 1.0, 1.0, 0.86, 0.62, 0.2)
    def w(t):
        u = t * (len(prof) - 1); i = min(int(u), len(prof) - 2)
        s = u - i; s = s * s * (3 - 2 * s) * 0.5 + s * 0.5
        return 7.2 * k * (prof[i] + (prof[i + 1] - prof[i]) * s)
    ws = [w(i / n) for i in range(n + 1)]
    body = solid_tube([p[:2] for p in pts], ws)
    i = int(n * tip)
    x, y, ux, uy = pts[i]
    nx, ny = -uy, ux
    zz = [(x + nx * t + ux * d, y + ny * t + uy * d) for t, d in ((-11, 1.4), (-6, -1.2), (-3.6, 1.8), (-1.2, -1.8), (1.2, 1.6), (3.6, -1.6), (6, 1.4), (11, -1))]
    region = poly(zz + [(zz[-1][0] + ux * 60, zz[-1][1] + uy * 60), (zz[0][0] + ux * 60, zz[0][1] + uy * 60)])
    end = solid_tube([p[:2] for p in pts[max(0, i - 4):]], ws[max(0, i - 4):])
    white = _I(_I(body, region), end)
    out = solid_obj(body, FURCOL["fox"], inner=solid_tube([p[:2] for p in pts], [max(0.2, r - 0.95) for r in ws]))
    wh = Obj(_D(white, _ring(body, 2.0)), "", fill="#fff7ec", stroke="none", line_col="none", shade=_D(white, _shift(white, -1.6, -1.8)), shade_col="#e3d3c2")
    fur = Obj(P(), " ".join(_d([(pts[j][0] + -pts[j][3] * o, pts[j][1] + pts[j][2] * o), (pts[j + 4][0] - pts[j + 4][3] * (o * 1.25), pts[j + 4][1] + pts[j + 4][2] * (o * 1.25))])
                            for j, o in ((int(n * 0.22), 2.2 * k), (int(n * 0.36), -2.4 * k), (int(n * 0.5), 1.6 * k)) if j + 4 <= n), fill="none", stroke="none", line_col="#b4551d")
    return out + [wh, fur]


def feather(x0, y0, x1, y1, w=5.2, col=None):
    """A toy feather from its quill (x0, y0) to its tip (x1, y1)."""
    col = col or ("#5fa8a6", "#3d7f80", "#98d0cc", "#173636", "#2a5f60")
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    A = lambda a, b: (x0 + ux * a * ln - uy * b * w, y0 + uy * a * ln + ux * b * w)
    vane = poly(closed_spline([A(0.13, 0.12), A(0.24, 0.72), A(0.5, 1.0), A(0.78, 0.86), A(1.0, 0.0), A(0.78, -0.86), A(0.58, -1.0), A(0.53, -0.62), A(0.46, -1.0), A(0.24, -0.72), A(0.13, -0.12)], corners=(4, 7)))
    quill = _line_path([A(-0.03, 0), A(0.2, 0)], 2.0)
    barbs = " ".join([_d([A(0.02, 0), A(0.92, 0)])] + [_d([A(t, 0), A(t + 0.1, s * 0.62)]) for t in (0.28, 0.42, 0.56, 0.7) for s in (-1, 1)])
    return solid_obj(U(vane, quill), col, barbs)


def horn_shape(ctrl, w0, w1=0.6, rings=5, cap=True, col=None):
    """A horn along ctrl from its broad root to its point, ridged near the root."""
    pts = _flow(ctrl)
    n = len(pts) - 1
    ws = [w1 + (w0 - w1) * (1 - (i / n) ** 1.35) for i in range(n + 1)]
    left = [(x - uy * r, y + ux * r) for (x, y, ux, uy), r in zip(pts, ws)]
    right = [(x + uy * r, y - ux * r) for (x, y, ux, uy), r in zip(pts, ws)]
    x, y, ux, uy = pts[0]
    p = U(poly(left + right[::-1]), poly(_ell_pts((x, y), w0 * (0.5 if cap else 0.3), w0, math.degrees(math.atan2(uy, ux)), 24)))
    rg = []
    for q in range(rings):
        i = int(n * (0.1 + 0.12 * q))
        x, y, ux, uy = pts[i]
        r = ws[i] * 0.86
        rg.append(_d([(x - uy * r, y + ux * r), (x + ux * r * 0.32, y + uy * r * 0.32), (x + uy * r, y - ux * r)]))
    return solid_obj(p, col or HORNC, " ".join(rg), pen=1.5 if col else 2.0)


def round_ball(cx, cy, r):
    """cat: a ball of yarn; puppy: a tennis ball; fox: a red berry; devil: a glowing coal; skeleton: a skull."""
    if ANIMAL == "skel":
        return skull_dot(cx, cy, r / 7.6)
    c = ell(cx, cy, r, r)
    if ANIMAL == "cat":
        L_ = []
        for a0, off in ((25, -0.5), (25, -0.12), (25, 0.26), (-50, 0.62), (-50, 0.28)):
            t = math.radians(a0)
            half = math.sqrt(1 - off * off) * 0.86
            L_.append(_d([(cx + r * (math.cos(t) * u - math.sin(t) * (off + 0.2 * (1 - (u / half) ** 2))), cy + r * (math.sin(t) * u + math.cos(t) * (off + 0.2 * (1 - (u / half) ** 2)))) for u in [half * q / 6 for q in range(-6, 7)]]))
        return solid_obj(c, YARN, " ".join(L_))
    if ANIMAL == "dog":
        seams = " ".join(_d([(cx + s * r * (1.25 - 0.92 * math.cos(a)), cy + r * 0.92 * math.sin(a)) for a in [math.radians(q * 7.5) for q in range(-8, 9)] if math.hypot(1.25 - 0.92 * math.cos(a), 0.92 * math.sin(a)) < 0.86]) for s in (-1, 1))
        return solid_obj(c, BALL, seams)
    if ANIMAL == "fox":
        star = " ".join(_d([(cx - 0.1 * r, cy + 0.42 * r), (cx - 0.1 * r + 0.22 * r * math.cos(a), cy + 0.42 * r + 0.22 * r * math.sin(a))]) for a in [math.radians(18 + 72 * q) for q in range(5)])
        return solid_obj(c, BERRY, star)
    cr = [_line_path([(cx + x * r, cy + y * r) for x, y in q], 1.7) for q in (((-0.72, -0.1), (-0.32, -0.3), (-0.08, 0.04), (0.3, -0.16), (0.66, 0.1)), ((-0.08, 0.04), (-0.2, 0.42), (0.02, 0.72)), ((0.3, -0.16), (0.26, -0.5), (0.42, -0.68)))]
    glow = Obj(U(*cr), "", fill="#ffb347", stroke="#d1481d", line_col="none")
    glow.pen = 0.6
    return [*solid_obj(c, CHARC), glow]


def leaf_obj(x, y, ang, L_=11.0, w=3.6):
    t = math.radians(ang)
    A = lambda a, b: (x + math.cos(t) * a * L_ - math.sin(t) * b * w, y + math.sin(t) * a * L_ + math.cos(t) * b * w)
    p = poly(closed_spline([A(0, 0), A(0.3, 0.9), A(0.65, 0.8), A(1, 0), A(0.65, -0.8), A(0.3, -0.9)], corners=(0, 3)))
    return solid_obj(p, LEAF, _d([A(0.05, 0), A(0.85, 0)]), pen=1.6)


# commas and quotes: a heavy round head and a tail curling away from it
def comma(cx, cy, k=1.0, flip=False):
    """Head at (cx, cy), the tail curling down to the left (flip: the whole mark turned half round)."""
    T = _turned(None, cx, cy, flip)
    G = lambda *ps: [T((cx + x * k, cy + y * k)) for x, y in ps]
    if ANIMAL == "fox":
        return brush(G((1.6, -3.4), (3.0, 2.6), (1.6, 9.6), (-3.6, 15.4), (-9.4, 18.4)), 1.0 * k, (0.92, 1.1, 1.0, 0.74, 0.46, 0.14), 0.6)
    if ANIMAL == "devil":
        return horn_shape(G((1.2, -6.0), (4.6, 1.6), (3.0, 9.4), (-3.2, 15.6), (-10.0, 18.0)), 8.0 * k, 0.5)
    if ANIMAL == "skel":
        tl = horn_shape(G((4.6, 3.0), (6.4, 9.4), (3.0, 15.6), (-3.4, 19.0), (-9.6, 19.8)), 3.4 * k, 1.5, 0, col=BONEC)   # a rib
        b = Bones()
        skull(b, cx, cy - 0.6 * k, 1.12 * k)
        return tl + [b]
    tl = strand(G((4.6, 3.6), (6.0, 9.0), (3.0, 14.4), (-3.0, 18.0), (-8.6, 18.6)), 2.3 * k, (1.0, 0.8))
    return tl + round_ball(cx, cy, 8.0 * k)


def straight(cx, y0, y1, k=1.0):
    """A straight quote or the stem of the !: broad at the top, narrower at the foot."""
    if ANIMAL == "fox":
        return brush([(cx, y0 + 5.0 * k), (cx + 0.6, (y0 * 2 + y1) / 3), (cx - 0.4, (y0 + 2 * y1) / 3), (cx, y1)], 1.0 * k, (0.8, 1.05, 1.0, 0.84, 0.6, 0.18), 0.66)
    if ANIMAL == "cat":
        return feather(cx, y1, cx, y0, 6.4 * k)
    if ANIMAL == "devil":
        h = y1 - y0
        return horn_shape([(cx, y0 + 3 * k), (cx + 0.7 * k, y0 + h * 0.35), (cx + 0.6 * k, y0 + h * 0.7), (cx - 0.3 * k, y1)], 7.0 * k, 0.7, 5)
    return bar(cx, y0 + 2.5 * k, cx, y1 - 2.5 * k, 4.3 * k)


@extra(".", "fox cat dog devil skel", 26)
def _p6_period():
    return dot(13)


@extra(",", "fox cat dog devil skel", 28)
def _p6_comma():
    return comma(15, 96)


@extra(":", "fox cat dog devil skel", 26)
def _p6_colon():
    return dot(13, 66) + dot(13)


@extra(";", "fox cat dog devil skel", 28)
def _p6_semi():
    return dot(15, 66) + comma(15, 96)


@extra("…", "fox cat dog devil skel", 82)
def _p6_dots():
    return dot(14) + dot(41) + dot(68)


@extra("·", "fox cat dog devil skel", 26)
def _p6_mid():
    return dot(13, 71)


@extra("•", "fox cat dog", 40)
def _p6_bullet():
    return animal(head(20, 71 if ANIMAL != "fox" else 69, 9.6, view="front"))


@extra("•", "skel", 34)
def _k_bullet():
    out = []
    for f in (-1, 1):
        out += bar(17 - 15.5 * f, 61.5, 17 + 15.5 * f, 82.5, 2.7)
    return out + skull_dot(17, 70, 1.75)


@extra("•", "devil", 50)
def _i_bullet():
    m = Imp()
    m.head(25, 75, 0, r=12.5)
    return m


@extra("!", "fox cat dog devil skel", 30)
def _p6_excl():
    return straight(15, 33, 81.5 if ANIMAL in ("fox", "devil") else 83) + dot(15)


@extra("'", "fox cat dog devil skel", 24)
def _p6_q1():
    return straight(12, 33, 60, 0.86)


@extra('"', "fox cat dog devil skel", 42)
def _p6_q2():
    return straight(12, 33, 60, 0.86) + straight(30, 33, 60, 0.86)


@extra("’", "fox cat dog devil skel", 26)
def _p6_qr():
    return comma(14, 41, 0.92)


@extra("”", "fox cat dog devil skel", 48)
def _p6_qrr():
    return comma(14, 41, 0.92) + comma(35, 41, 0.92)


@extra("‘", "fox cat dog devil skel", 26)
def _p6_ql():
    return comma(12, 52, 0.92, True)


@extra("“", "fox cat dog devil skel", 48)
def _p6_qll():
    return comma(12, 52, 0.92, True) + comma(33, 52, 0.92, True)


def dash(x0, x1, y=71):
    if ANIMAL == "fox":
        return brush([(x0 + 5, y + 0.4), (x0 + (x1 - x0) * 0.35, y - 0.8), (x0 + (x1 - x0) * 0.7, y + 0.6), (x1, y)], 0.92, (0.7, 1.0, 1.0, 0.9, 0.66, 0.16), 0.72)
    return bar(x0 + 2.5, y, x1 - 2.5, y, 4.3)


@extra("-", "fox cat dog devil skel", 38)
def _p6_hyphen():
    return dash(4, 34)


@extra("–", "fox cat dog devil skel", 60)
def _p6_en():
    return dash(4, 56)


@extra("—", "fox cat dog", 110)
def _p6_em():   # fast asleep, stretched out flat: chin down on the forelegs, hind legs straight out behind
    fox = ANIMAL == "fox"
    g = 82
    a = animal(tail([(77, g - 10), (86, g - 11), (96, g - 10.5), (106, g - 7)], 0.95 if fox else 1.15, behind=True),
               leg((40, g - 7), (26, g - 3.6), (14, g - 3.2), w=(5.0, 3.6, 3.0), paw=(5, g - 2.8), far=True),
               tube([(28, g - 9), (42, g - 10.5), (56, g - 10), (70, g - 10)], [7.4, 9.4, 8.8, 9.6]),
               body_ell(70, g - 9.8, 12, 9.8, centre=-90, edge=(100, 250)),
               leg((72, g - 6.5), (83, g - 4), (92, g - 3.4), w=(5.6, 3.6, 2.9), paw=(101, g - 2.6)),
               leg((42, g - 6), (30, g - 3.6), (18, g - 3.2), w=(5.2, 3.7, 3.1), paw=(9, g - 2.6)),
               head(25, g - 11.5, 8.2, -1, tilt=0, sleep=True, bib=False, outline=True))
    for r_ in a.recs:
        r_.pop("toes", None)
    return a


@extra("—", "devil", 104)
def _i_em():   # its chain pulled tight
    return chain([(x, 71, 1, 0) for x in range(5, 100)], 4.6)


@extra("—", "skel", 104)
def _k_em():   # lying in state, arms along the sides
    arm = ((42, 74), (55, 74.5))
    return skeleton((14, 70), (24.5, 71), (56, 72), [arm, arm], [((75, 71.5), (93, 72.5)), ((76, 72.5), (93.5, 73.5))], view="side", f=1, tilt=-88, s=1.12, feet=[(0.1, -1), (0.15, -1)], hands=[(1, 0), (1, 0)])


# brackets
@extra("(", "cat", 44)
def _c_paren_l():   # a cat asleep on its side in a long bend, seen from above
    a = snooze([(17, 80), (14, 68), (16, 56), (22, 46)], hd=(29, 39), r=6.6, f=1, tilt=-18, bulk=0.72, tail_pts=[(20.4, 91.5), (27, 101), (36.5, 108)], tail_k=1.2,
               fore=[(18, 54), (24, 55), (27, 51), (31, 48)])
    return a


@extra(")", "cat", 44)
def _c_paren_r():
    return [mirror(_c_paren_l(), dx=-56)]


def _paren(f):
    X = (lambda v: v) if f > 0 else (lambda v: 32 - v)
    if ANIMAL == "fox":
        return brush([(X(26), 34), (X(13), 48), (X(9), 70), (X(13), 92), (X(27), 108)], 0.86, (0.5, 0.95, 1.05, 0.95, 0.66, 0.14), 0.8)
    if ANIMAL == "devil":
        return horn_shape([(X(27), 104), (X(12), 90), (X(8), 68), (X(13), 48), (X(27), 32)], 7.4, 0.6, 6)
    if ANIMAL == "skel":
        return strand([(X(26), 34), (X(13), 49), (X(9), 70), (X(13), 91), (X(26), 106)], 4.6)
    ln = [(X(25), 40), (X(13), 53), (X(9.5), 70), (X(13), 87), (X(25), 100)]
    out = strand(ln, 4.2)
    for (x, y), (ax, ay) in ((ln[0], (0.75, -0.7)), (ln[-1], (0.75, 0.7))):     # a knot and a frayed end
        ax *= f
        fr = U(*[_line_path([(x, y), (x + (ax * math.cos(t) - ay * math.sin(t)) * 9.5, y + (ax * math.sin(t) + ay * math.cos(t)) * 9.5)], 2.6) for t in (-0.45, 0, 0.45)])
        out = solid_obj(fr, ROPE, pen=1.8) + out + solid_obj(ell(x, y, 5.6, 5.2), ("#6f9bc8", "#4d769f", "#a4c3e0", "#24384d", "#3f6285"), _d([(x - 3, y - 1.5), (x + 2.5, y + 2.4)]) + " " + _d([(x - 1, y - 3.4), (x + 3.4, y - 0.4)]))
    return out


@extra("(", "fox dog devil skel", 32)
def _p6_paren_l():
    return _paren(1)


@extra(")", "fox dog devil skel", 32)
def _p6_paren_r():
    return _paren(-1)


def slash(x0, y0, x1, y1, w=3.4):
    """A long slanting thing from the bottom (x0, y0) to the top (x1, y1)."""
    if ANIMAL == "cat":           # a teaser wand: a stick, a string's worth of feather at its end
        ux, uy = x1 - x0, y1 - y0
        ln = math.hypot(ux, uy); ux, uy = ux / ln, uy / ln
        mx, my = x1 - ux * 21, y1 - uy * 21
        p = solid_tube([(x0 + ux * 2, y0 + uy * 2), (mx + ux * 4, my + uy * 4)], [w * 0.72, w * 0.6])
        grip = solid_tube([(x0 + ux * 2, y0 + uy * 2), (x0 + ux * 18, y0 + uy * 18)], [w * 1.1, w * 1.0])
        return solid_obj(p, ("#cfa77a", "#a88258", "#e6c8a2", "#4d3826", "#a07a52")) + feather(mx - ux, my - uy, x1, y1, w * 1.75) + solid_obj(grip, YARN, _d([(x0 + ux * 6 - uy * 2, y0 + uy * 6 + ux * 2), (x0 + ux * 6 + uy * 2, y0 + uy * 6 - ux * 2)]))
    if ANIMAL == "devil":
        return [fork(x0, y0, x1, y1, w=w * 0.62, hw=6.2, hl=16)]
    if ANIMAL == "dog":
        return [stick(x0, y0, x1, y1, w * 1.9, twig=0.6)]
    if ANIMAL == "fox":
        return bar(x0, y0, x1, y1, w * 0.95) + leaf_obj(x0 + (x1 - x0) * 0.72, y0 + (y1 - y0) * 0.72, -20, 10.5, 3.4)
    return bar(x0, y0, x1, y1, w * 1.1)


@extra("/", "fox cat dog devil skel", 58)
def _p6_slash():
    return slash(9, 104, 49, 32)


@extra("+", "fox cat dog devil skel", 62)
def _p6_plus():
    return bar(31, 47, 31, 95, 4.2) + bar(7, 71, 55, 71, 4.2)


@extra("=", "fox cat dog devil skel", 60)
def _p6_equal():
    return bar(6, 60.5, 54, 60.5, 4.0) + bar(6, 81.5, 54, 81.5, 4.0)


@extra("*", "fox cat dog skel", 44)
def _p6_star():   # three crossed: feathers, sticks, bones; the fox's: a snow star
    cx, cy, R = 22, 51, 18
    out = []
    if ANIMAL == "cat":
        for q, col in enumerate((None,) * 6):
            a = math.radians(-90 + 60 * q)
            out += feather(cx + 1.5 * math.cos(a), cy + 1.5 * math.sin(a), cx + R * math.cos(a), cy + R * math.sin(a), 3.7, col)
        return out + solid_obj(ell(cx, cy, 3.4, 3.4), YARN)
    if ANIMAL == "dog":           # a rubber throwing toy, knobs all round
        arms = [solid_tube([(cx - R * 0.84 * math.cos(a), cy - R * 0.84 * math.sin(a)), (cx + R * 0.84 * math.cos(a), cy + R * 0.84 * math.sin(a))], [2.7, 2.7]) for a in (math.radians(90), math.radians(30), math.radians(-30))]
        knobs = [ell(cx + R * 0.9 * math.cos(a), cy + R * 0.9 * math.sin(a), 4.1, 4.1) for a in [math.radians(30 + 60 * q) for q in range(6)]]
        return solid_obj(U(*arms, *knobs, ell(cx, cy, 5.0, 5.0)), ("#6f9bc8", "#4d769f", "#a9c9e6", "#24384d", "#3f6285"))
    if ANIMAL == "fox":
        arms = []
        for q in range(6):
            a = math.radians(-90 + 60 * q)
            A = lambda r, s: (cx + r * math.cos(a) - s * math.sin(a), cy + r * math.sin(a) + s * math.cos(a))
            arms += [solid_tube([A(0, 0), A(R, 0)], [2.3, 2.3]), solid_tube([A(R * 0.5, 0), A(R * 0.82, R * 0.3)], [1.9, 1.8]), solid_tube([A(R * 0.5, 0), A(R * 0.82, -R * 0.3)], [1.9, 1.8])]
        return solid_obj(U(*arms), ("#d9ecf7", "#a5c5da", "#ffffff", "#2f4b60", "#8fb2c9"), pen=1.8)
    for a in (-30, 30, 90):
        t = math.radians(a)
        out += bar(cx - R * math.cos(t), cy - R * math.sin(t), cx + R * math.cos(t), cy + R * math.sin(t), 2.9)
    return out


@extra("*", "devil", 44)
def _i_star():   # a burst of flame
    cx, cy, pts = 22, 51, []
    for q in range(6):
        a0, a1 = math.radians(-120 + 60 * q), math.radians(-90 + 60 * q)
        pts += [(cx + 5.4 * math.cos(a0), cy + 5.4 * math.sin(a0)), (cx + 12 * math.cos(a1 - 0.3), cy + 12 * math.sin(a1 - 0.3)), (cx + 20.5 * math.cos(a1 + 0.12), cy + 20.5 * math.sin(a1 + 0.12)), (cx + 11 * math.cos(a1 + 0.36), cy + 11 * math.sin(a1 + 0.36))]
    fl = poly(closed_spline(pts, corners=tuple([4 * q + 2 for q in range(6)] + [4 * q for q in range(6)]), n=6))
    pts2 = [(cx + (x - cx) * 0.55, cy + (y - cy) * 0.55) for x, y in pts]
    core = Obj(poly(closed_spline(pts2, corners=tuple([4 * q + 2 for q in range(6)] + [4 * q for q in range(6)]), n=6)), "", fill="#ffdf6b", stroke="none", line_col="none")
    return [*solid_obj(fl, FLAME), core]


@extra("#", "fox cat dog devil skel", 78)
def _p6_hash():
    if ANIMAL == "dog":           # a bit of garden fence
        return [plank(5, 73, 53, 6), plank(5, 73, 80, 6), post(27, 34, 104, w=4.4), post(51, 34, 104, w=4.4)]
    if ANIMAL == "skel":          # a bit of iron railing
        out = [iron_rail(6, 72, 53, 4.4), iron_rail(6, 72, 80, 4.4), iron_post(27, 34, 104, 2.4), iron_post(51, 34, 104, 2.4)]
        for p in out:
            p.fill, p.shade, p.shade_col = "#5a5b67", _D(p.path, _shift(p.path, -1.5, -1.6)), "#3a3b45"
        return out
    return bar(5, 56, 73, 56, 3.6) + bar(5, 83, 73, 83, 3.6) + bar(27, 104, 29, 35, 3.6) + bar(49, 104, 51, 35, 3.6)


@extra("%", "fox cat dog devil skel", 84)
def _p6_percent():
    return slash(20, 104, 64, 32, 3.2) + round_ball(18, 48, 10.5) + round_ball(66, 90, 10.5)


# signs made of a strand
@extra("?", "fox cat dog devil skel", 52)
def _p6_question():
    p = [(10, 50), (13, 39), (25, 33.5), (38, 38), (42, 50), (36, 61), (28, 69), (26, 77.5 if ANIMAL in ("devil", "skel") else 79)]
    if ANIMAL == "fox":
        return brush(p[::-1], 0.84, (0.55, 0.8, 1.0, 1.05, 0.95, 0.75, 0.2), 0.84) + dot(26)
    return strand(p, 4.3) + dot(26)


@extra("&", "fox cat dog devil skel", 84)
def _p6_amp():
    p = [(76, 101), (62, 88), (46, 70), (32, 53), (31, 40), (42, 33.5), (53, 40), (51, 53), (37, 64), (20, 76), (14, 89), (22, 101), (38, 103), (54, 95), (66, 79), (70, 66)]
    return strand(p, 4.1, over=(0.0, 0.25)) + (leaf_obj(70, 66, -60, 11, 3.6) if ANIMAL == "fox" else round_ball(70, 66, 6.4) if ANIMAL == "cat" else [])


@extra("@", "fox cat dog devil skel", 96)
def _p6_at():   # a ball (fox: berry, devil: ball and chain, skeleton: skull) with its strand wound round it
    p = [(58, 60), (60, 72), (62, 81), (71, 84), (81, 76), (84, 62), (76, 44), (59, 34), (40, 34), (22, 44), (13, 62), (15, 82), (28, 97), (47, 104), (64, 101)]
    c = (47, 69, 12.5)
    if ANIMAL == "devil":
        return strand(p, 3.6) + solid_obj(ell(*c[:2], c[2], c[2]), IRON, _d([(c[0] + 8.6 * math.cos(math.radians(t)), c[1] + 8.6 * math.sin(math.radians(t))) for t in range(185, 262, 8)]))
    return strand(p, 3.6) + round_ball(*c)


@extra("$", "fox cat dog devil skel", 68)
def _p6_dollar():
    p = [(55, 48), (47, 41), (34, 39), (20, 44), (17, 55), (27, 65), (41, 71), (52, 80), (50, 93), (36, 99), (21, 97), (12, 89)]
    return bar(34, 30, 34, 109, 2.7) + strand(p, 4.1)


@extra("£", "fox cat dog devil skel", 72)
def _p6_pound():
    p = [(58, 49), (53, 38), (41, 34), (29, 40), (26, 54), (29, 70), (28, 86), (17, 99), (32, 98), (48, 101), (62, 96)]
    if ANIMAL in ("devil", "skel"):      # links and bones do not bend round a sharp corner: the foot is a piece of its own
        return strand(p[:7] + [(25, 94)], 4.1) + strand([(13, 100), (28, 98.5), (46, 101.5), (62, 96)], 4.1) + bar(12, 71, 50, 71, 2.8)
    return strand(p, 4.1) + bar(12, 71, 50, 71, 2.8)


@extra("€", "fox cat dog devil skel", 78)
def _p6_euro():
    p = [(68, 45), (58, 37), (44, 35), (29, 44), (22, 60), (22, 78), (30, 94), (45, 102), (59, 100), (69, 92)]
    return strand(p, 4.1) + bar(8, 62, 54, 62, 2.6) + bar(8, 77, 51, 77, 2.6)


# ---------------------------------------------------------------------------------------------------------------
# Phase 7: the weak characters redrawn. P7[creature][character] is laid over everything else by letter_table() for the
# characters listed in P7_OK (accepted); --p7 shows all of them, --p6 none (the versions before this phase).
P7 = {k: {} for k in EXTRA}
P7_WIDTH = {k: {} for k in EXTRA}
P7_OK = dict(fox="0235B8", cat="0235WB", dog="0235WE", devil="79D", skel="")


def p7(chars, who, width):
    def deco(fn):
        for a in who.split():
            for ch in chars:
                P7[a][ch], P7_WIDTH[a][ch] = fn, width
        return fn
    return deco


def put(a, k, ox, oy, X, Y, deg=0.0):
    """place() for plain and mirrored animals alike: the animal's own point (ox, oy) lands on (X, Y)."""
    return place(a, k, ox, oy, 100 + a.dx - X if a.flip else X, Y, deg)


# -- fox, cat, puppy
def limb_prop(pts, ws, twigs=(), leaves=()):
    """A fallen branch along pts (half-widths ws) with bark lines and a sawn or broken end."""
    line = catmull(pts, 12)
    m, seg = len(line) - 1, len(pts) - 1
    w = lambda i: ws[min(seg - 1, int(i / m * seg))] + (ws[min(seg, int(i / m * seg) + 1)] - ws[min(seg - 1, int(i / m * seg))]) * (i / m * seg - min(seg - 1, int(i / m * seg)))
    p = solid_tube(line, [w(i) * (1 + 0.05 * math.sin(i * 0.9)) for i in range(m + 1)])
    for (x0, y0), (x1, y1), r in twigs:
        p = U(p, solid_tube([(x0, y0), (x1, y1)], [r, r * 0.75]))
    n = lambda i: Imp._axes((line[min(m, i + 1)][0] - line[max(0, i - 1)][0], line[min(m, i + 1)][1] - line[max(0, i - 1)][1]))
    off = lambda i, o: (line[i][0] + n(i)[2] * w(i) * o, line[i][1] + n(i)[3] * w(i) * o)
    lines = " ".join(_d([off(i, o + 0.06 * math.sin(i)) for i in range(int(m * a), int(m * b))]) for a, b, o in ((0.05, 0.3, 0.3), (0.2, 0.52, -0.25), (0.45, 0.72, 0.35), (0.66, 0.95, -0.1)))
    out = [Prop(p, lines, shade=_D(p, _shift(p, -1.2, -2.4)), **BARK)]
    return out + [Obj(*leaf_obj(*q)) if isinstance(leaf_obj(*q), tuple) else leaf_obj(*q) for q in leaves]


@p7("5", "fox", 82)
def _p7_5_fox():   # washing a paw in the lee of a fallen branch: the crooked branch is the bar and the stem, the bowed fox the bowl
    bar_, stem = limb_prop([(75, 36.5), (60, 38.5), (42, 38), (24, 39)], [3.2, 4.0, 4.8, 5.0])[0], limb_prop([(24, 39), (21.5, 50), (22.5, 66)], [4.9, 4.8, 4.4])[0]
    bar_.path, bar_.lines, bar_.shade = U(bar_.path, stem.path), bar_.lines + " " + stem.lines, U(bar_.shade, stem.shade)
    return [bar_, put(_bowl(), 0.68, 65, 104, 55, 101.5)]


STRAP = ("#d14b45", "#a13330", "#e98078", "#4a1512", "#f3d9c8")


def strap(pts, w=2.6, stitch=True):
    """A flat webbing strap (leash) along pts."""
    line = catmull(pts, 10)
    p = solid_tube(line, [w] * len(line))
    o = Prop(p, "", fill=STRAP[0], stroke=STRAP[3], line_col=STRAP[4], shade=_D(p, _shift(p, -0.8, -1.4)), shade_col=STRAP[1])
    if stitch:
        o.lines = " ".join(_d(line[i:i + 4]) for i in range(3, len(line) - 4, 7))
    return o


@p7("5", "dog", 82)
def _p7_5_dog():   # asleep under an agility jump: the striped pole is the bar, the blue upright the stem, the curled puppy the bowl
    up = strap([(21.5, 34), (21.5, 48), (22.5, 60)], 4.2, False)
    up.fill, up.shade_col, up.stroke = "#5f94c9", "#46759f", "#22384f"
    box = lambda x0, x1: poly([(x0, 33.6), (x1, 33.6), (x1, 40.2), (x0, 40.2)])
    pole = box(14, 76)
    bar_ = Prop(pole, "", fill="#f6efe2", stroke="#4a1512", line_col="none", shade=poly([(14, 38), (76, 38), (76, 40.2), (14, 40.2)]), shade_col="#d8cdb9")
    out = [up, bar_]
    for x in (23, 41, 59):
        b = _I(box(x, x + 9), pole)
        out.append(Prop(b, "", fill=STRAP[0], stroke="#4a1512", line_col="none", shade=poly([(x, 38), (x + 9, 38), (x + 9, 40.2), (x, 40.2)]), shade_col=STRAP[1]))
        out[-1].pen = 0.7
    return out + [put(_bowl(), 0.68, 65, 104, 56, 101.5)]


@p7("5", "cat", 82)
def _p7_5_cat():   # asleep under its wall shelf: the shelf is the bar, the sisal post under it the stem, the curled cat the bowl
    pst = strap([(21.5, 38), (21.5, 50), (22.5, 60)], 4.4, False)
    pst.fill, pst.shade_col, pst.stroke, pst.line_col = "#e3d2b4", "#cdb994", "#6b5a45", "#9c8463"
    pst.lines = " ".join(_d([(17.6, y + 1.3), (25.6, y - 1.3)]) for y in range(44, 60, 3))
    return [pst, plank(13, 76, 33.5, 6), put(_bowl(), 0.68, 65, 104, 56, 101.5)]


@p7("2", "fox", 90)
def _p7_2_fox():   # draped over the forked top of a leaning trunk, a foreleg and the brush hanging down; a log along the ground
    trunk = limb_prop([(66, 60), (44, 80), (19, 99.5)], [4.6, 5.0, 4.6], twigs=[((58, 67), (40, 60.5), 2.8)])[0]
    return [trunk, log(14, 100, 84, 100, 8), _drape(tail_pts=[(62, 49), (70, 54), (74, 64), (69, 76), (60, 84)], tail_k=0.95)]


@p7("2", "cat", 90)
def _p7_2_cat():   # sprawled on top of a curved sisal scratching wave, forelegs dangling, its tail hanging down behind; a board as its foot
    pts = catmull([(38, 61), (60, 61), (71, 65), (69, 76), (54, 86), (36, 94), (24, 99)], 12)
    wave = solid_tube(pts, [4.4] * len(pts))
    n = lambda i: Imp._axes((pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]))
    rope = " ".join(_d([(pts[i][0] + n(i)[2] * 4, pts[i][1] + n(i)[3] * 4), (pts[i][0] - n(i)[2] * 4, pts[i][1] - n(i)[3] * 4)]) for i in range(5, len(pts) - 3, 5))
    p = Prop(wave, rope, fill="#e3d2b4", stroke="#6b5a45", line_col="#9c8463", shade=_D(wave, _shift(wave, -1.0, -2.0)), shade_col="#cdb994")
    return [p, plank(8, 84, 97.5, 6), _drape(tail_k=1.4)]


@p7("2", "dog", 90)
def _p7_2_dog():   # asleep at the top of its slide, the forelegs hanging down; the slide sweeps round and runs out along the ground
    pts = [(38, 61), (60, 61), (71, 65), (69, 76), (54, 86), (36, 94), (24, 99)]
    chute = solid_tube(catmull(pts, 12), [4.2] * (len(catmull(pts, 12))))
    s = Prop(chute, _d([(x, y + 0.6) for x, y in catmull(pts, 12)[4:-6]]), shade=_D(chute, _shift(chute, -1.0, -2.0)), **WOOD)
    return [s, plank(8, 84, 97.5, 6), _drape(tilt=-12, sleep=True, tail_pts=[(63, 48), (71, 52), (77, 61), (76, 72), (70, 82)], tail_k=1.15, hd=(20, 49))]


def hoop(cx, cy, rx, ry, w, fill, stroke, line_col, shade_col, bands=0, band_col=None):
    """A standing ring seen a little from the side."""
    e = lambda d: ell(cx, cy, rx + d, ry + d, n=90)
    p = _D(e(w / 2), e(-w / 2))
    shade = _D(p, _shift(e(w / 2 - 1.6), -0.8, -0.8))
    at = lambda a, d: (cx + (rx + d) * math.cos(a), cy + (ry + d) * math.sin(a))
    lines = ""
    out = Prop(p, lines, fill=fill, stroke=stroke, line_col=line_col, shade=U(shade, _I(p, _D(e(-w / 2 + 2.2), _shift(e(-w / 2), 0, 0)))), shade_col=shade_col)
    return out, at


@p7("0", "dog", 78)
def _p7_0_dog():   # jumping through the agility hoop
    h, at = hoop(39, 68.5, 22.5, 31.5, 8.5, "#5f94c9", "#22384f", "#d7e6f4", "#46759f")
    parts = [tail([(-37, 30), (-47, 24), (-55, 16), (-59, 6)], 0.85, behind=True),
             leg((-33, 34), (-38, 45), (-50, 47), w=(4.8, 3.6, 3.0), paw=(-60, 50), lift=(-1, 0.45), far=True),
             leg((-7, 14), (6, 24), (18, 21), w=(4.0, 3.4, 3.1), paw=(26, 19), lift=(1, -0.15), far=True),
             tube([(-3, 6), (-14, 17), (-26, 26), (-35, 32)], [8.4, 9.0, 8.6, 9.6])]
    hp = body_ell(-36, 34, 11, 10.4, 35, centre=-130, edge=(-60, 80)); parts.append(hp)
    parts.append(leg((-36, 38), (-42, 49), (-55, 53), w=(5.6, 4.0, 3.2), paw=(-66, 57), lift=(-1, 0.5), root=hp))
    ch = body_ell(-9, 14, 9.6, 10, 35, stripes=False); parts.append(ch)
    parts.append(leg((-9, 19), (2, 31), (14, 31), w=(4.6, 3.9, 3.4), paw=(22, 30), lift=(1, -0.05), root=ch))
    parts.append(head(0, 0, 8.4, 1, tilt=-8, bib=False))
    a = put(animal(*parts), 0.74, -20, 20, 38, 68)
    for r_ in a.recs:
        r_.pop("toes", None)
    return [a, h, Lip(a, poly([(39, 20), (120, 20), (120, 110), (39, 110)]))]   # in front of the right rim only


@p7("0", "cat", 78)
def _p7_0_cat():   # sitting inside its scratching hoop, a paw up on the rim
    h, at = hoop(39, 68.5, 22.5, 31.5, 8.5, "#e3d2b4", "#6b5a45", "#9c8463", "#cdb994")
    h.lines = " ".join(_d([at(a, -4), at(a + 0.05, 4)]) for a in [2 * math.pi * k / 40 for k in range(40)])
    a = animal(*sitter(40, 42, 1, 9.8, tilt=-6, paw=(68, 61), elbow=(13, 5), lean=0.0, haunch=0.92, arm=1.12), tail([(26, 101), (36, 105), (47, 105), (55, 101)], 1.1))
    return [h, put(a, 0.58, 38, 104, 38, 97.5)]


@p7("0", "fox", 78)
def _p7_0_fox():   # sitting in the hollow of an old tree
    h, at = hoop(39, 68.5, 22.5, 31.5, 9.5, BARK["fill"], BARK["stroke"], BARK["line_col"], BARK["shade_col"])
    h.path = _D(poly([(39 + (27.2 + 0.7 * math.sin(5 * t) + 0.5 * math.sin(11 * t)) * math.cos(t), 68.5 + (36 + 0.6 * math.sin(7 * t)) * math.sin(t)) for t in [2 * math.pi * q / 120 for q in range(120)]]),
                ell(39, 68.5, 17.6, 26.6, n=90))
    h.lines = " ".join(_d([at(a + k * 0.09, d + 0.5 * math.sin(k)) for k in range(5)]) for a, d in [(0.7 * q, (-1.8, 1.6, 0)[q % 3]) for q in range(9)])
    a = animal(*sitter(60, 44, -1, 9.8, tilt=4, haunch=0.92), tail([(68, 101), (58, 105), (46, 105), (38, 100)], 0.8))
    return [h, put(a, 0.56, 62, 104, 39.5, 97)]


def _v_lean(tilt, tail_pts, k):
    return animal(*sitter(26, 45, -1, 8.5, tilt=tilt, lean=0.3), tail(tail_pts, k, behind=True))


@p7("W", "cat", 150)
def _p7_W_cat():   # sitting back to back, leaning apart, their tails up and crossing: the middle peak
    t = [(51, 96), (60, 84), (67, 70), (73, 56), (80, 40)]
    return [put(_v_lean(-10, t, 1.3), 0.92, 50, 104, 47, 104), put(mirror(_v_lean(-16, t, 1.3)), 0.92, 50, 104, 103, 104)]


@p7("W", "dog", 142)
def _p7_W_dog():   # two sitting back to back, leaning apart, their tails up and meeting: the middle peak
    t = [(50, 97), (59, 88), (66, 76), (72, 62), (79, 46)]
    return [put(_v_lean(-6, t[:4] + [(76, 53)], 1.45), 0.92, 50, 104, 46, 104), put(mirror(_v_lean(-12, t, 1.45)), 0.92, 50, 104, 96, 104)]


@p7("B", "fox", 82)
def _p7_B_fox():   # a kit on its mother's back, both asleep against a tree: the trunk is the stem, the round backs the bowls
    return [tree(16, 30, w=6.8), put(_bowl(), 0.635, 65, 104, 54, 102.8), put(_bowl(short=12), 0.575, 65, 104, 56.5, 65.6)]


@p7("8", "fox", 80)
def _p7_8():   # two curled up asleep one above the other, the lower one in front (its ear whole); wider rings than in Phase 6
    out = []
    for cy, k in ((49.5, 1.0), (85.5, 1.08)):
        out += [nest(40, cy, 24 * k, 16.5 * k), animal(*curled(40, cy, 21.5 * k, 13.8 * k, -58, -172, -372, tail_k=0.92 * k, head_tilt=36,
                                                                r=7.3 * k, bulk=0.62 * k, paws=False, head_facing=1))]
    n0, a0, n1, a1 = out
    return [n0, n1, a0, a1]


@p7("3", "fox cat dog", 82)
def _p7_3():   # two washing a paw, the small one sitting on the big one's back (fox: a kit on its mother)
    return [put(_bowl(), 0.62, 65, 104, 52, 102), put(_bowl(short=12), 0.54, 65, 104, 57, 64.5)]


@p7("9", "devil", 80)
def _p7_9_devil():   # standing straight, the tail curled up over its back and down to its hair: a closed ring
    m = istand(55, 1, None, True, [(51, 76), (36, 78), (19, 69), (15, 52), (23, 38), (33, 36)], 1.45)
    m.head(56, 49, 0.8)
    m.arm(m.sh[1], (60, 73), (67, 66), "fist")
    return m


@p7("7", "devil", 88)
def _p7_7_devil():   # leaning right back under its pitchfork, held up level over its horns
    m = Imp()
    m.arm((57, 60), (46, 48), (50, 29), "hold", (0, -1), far=True)
    m.leg((41, 80), (32, 89), (34, 99), (-1, 0), far=True)
    m.torso((58, 61), (42, 79), f=-1, belly=0.86)
    m.leg((41, 80), (28, 88), (25, 100), (-1, 0))
    m.arm((61, 63), (84, 57), (86, 29), "hold", (0, -1))
    m.head(65, 53, -0.8, 14, mood="strain")
    b = imp_place(m, 0.84, 30, 104, 30, 104)
    return [fork(86, 38, 3, 38, w=2.2), b, Regrip(b)]


@p7("D", "devil", 96)
def _p7_D_devil():   # standing tall, its tail along the floor and all the way up behind it to its horns: the bowl
    m = istand(30, -1, None, True, [(33, 79), (40, 94), (55, 101.5), (73, 95), (83, 74), (80, 52), (67, 38), (53, 34.5)], 1.4)
    m.head(29, 49, -0.8, mood="smirk")
    m.arm(m.sh[1], (27, 73), (19, 66), "fist")
    return m


def _drape(tilt=-10, tail_pts=None, tail_k=1.0, sleep=False, hd=(20, 47.5), r=8):
    """Lying along the top of something that ends under its chest, facing left: head and shoulders low over the edge, the back
    rounded, one foreleg hanging down, the tail hanging behind (belly at y = 58)."""
    hx, hy = hd
    parts = [head(hx, hy, r, -1, tilt=tilt, sleep=sleep, bib=False),
             leg((33, 52), (30.5, 61), (30, 68), w=(3.8, 3.0, 2.7), paw=(26, 73), lift=(-0.75, 0.8), far=True),
             tube([(hx + 2, hy + 4), (30, 49), (45, 46.5), (59, 48.5)], [6.6, 8.2, 9.2, 9.6])]
    hp = body_ell(61, 48.6, 11.5, 10.4, 10, centre=-60, edge=(110, 230))
    parts += [hp, leg((58, 53), (50, 55.2), w=(4.6, 3.1), paw=(38, 58), root=hp)]
    ch = body_ell(30.5, 50.5, 8.6, 8.8, stripes=False)
    parts += [ch, leg((29, 52), (24.5, 61), (23.5, 69.5), w=(4.6, 3.5, 3.0), paw=(19, 75), lift=(-0.75, 0.8), root=ch)]
    a = animal(*parts, tail(tail_pts or [(63, 48), (71, 52), (76, 62), (73, 74), (66, 84)], tail_k))
    for r_ in a.recs:
        r_.pop("toes", None)
    return a


def _bowl(r=None, tilt=-8, tail_pts=None, tail_k=None, sleep=True, hd=(28, 49), short=0):
    """Sitting bowed forward, facing left: a round back, the haunch on the ground, a hind leg stretched out along the floor with its foot
    up, the tail under it, the forepaws held up under the chin. Open to the left."""
    fox, cat = ANIMAL == "fox", ANIMAL == "cat"
    hx, hy = hd
    parts = [tube([(hx + 3, hy + 2), (42, 45), (56, 46.3), (67, 57), (70, 72), (67.5, 86)], [8.6, 10.0, 12.2, 13.0, 13.4, 13.8])]
    hp = body_ell(65.5, 88.0, 16.4, 15.4, 0, centre=20, edge=(178, 325))
    parts.append(hp)
    ch = body_ell(48, 54, 12.0, 11.6, -20, stripes=False)
    parts.append(ch)
    parts.append(tail(tail_pts or [(74, 95), (66, 104.5), (54, 108), (40 + short * 0.6, 108), (30 + short, 105.5)], tail_k or (0.8 if fox else 1.3 if cat else 1.1), behind=True))
    parts.append(leg((60, 95), (46, 96), (26 + short, 99.5), w=(7.2, 5.2, 4.2), paw=(24, 88), lift=(-0.22, -1), root=hp))
    parts.append(leg((48, 59), (41, 69), (33, 69.5), w=(5.2, 4.4, 3.9), paw=(24, 72), lift=(-1, 0.4), root=U(ch, ell(39, 59, 9.5, 8))))
    parts.append(head(hx, hy, r or (9.4 if fox else 9.6 if cat else 9.4), -1, tilt=tilt, sleep=sleep, bib=False, outline=True))
    a = animal(*parts, ell(37, 62.5, 7, 5))   # (no gap between chin and forearm)
    for r_ in a.recs:
        r_["plain"] = r_["kind"] == "leg" and r_["joints"][0][1] < 70   # (no rings on the short forearm)
        if r_["kind"] == "tail":
            r_["under"] = True
        if fox:
            r_.pop("toes", None)
    a.clip_white, a.cf = cat, True
    return a




# -- Phase 8: the three weakest characters before the first release
def _hunched(sleep=False):
    """A cat sitting hunched up, facing left: the head drawn in, the back one full round curve from the nape to the floor, the tail
    round its feet."""
    parts = [leg((42, 72), (38, 86), (37, 99.5), w=(4.8, 4.2, 3.6), paw=(24, 104), far=True, stand=True),
             tube([(43, 56), (56, 55), (67, 64), (71, 79), (66, 92)], [12, 14.5, 15.5, 15.5, 12])]
    hp = body_ell(67, 88, 18.5, 16, 0, centre=-30, edge=(170, 300))
    parts.append(hp)
    ch = body_ell(45, 68, 11.5, 14, 10, stripes=False)
    parts.append(ch)
    parts.append(leg((46, 72), (45, 87), (45, 99.5), w=(5.6, 4.8, 4.0), paw=(31, 104), root=ch, stand=True))
    parts.append(tail([(80, 96), (74, 102.5), (60, 104.5), (46, 104.5)], 1.15))
    parts.append(head(38, 52, 13, -1, tilt=0, sleep=sleep, bib=False, outline=True))
    a = animal(*parts)
    a.halo = False
    return a


@p7("B", "cat", 78)
def _p8_B_cat():   # two sitting one above the other on a cat tree, facing the post: the round backs are the bowls (loaves read as E)
    return [post(18, 30.5, w=5), plank(11, 57, 62.6, 2.4), put(_hunched(), 0.505, 24, 104, 23, 104), put(_hunched(True), 0.48, 24, 104, 23, 62.6)]


def _slump(x=30):
    """A puppy's sloppy sit: on its rump, the hind legs stuck out in front along the floor, soles up, forepaws held up."""
    parts = [tail([(x - 10, 98), (x - 19, 102.5), (x - 27, 97)], 0.85, behind=True),
             leg((x + 6, 95), (x + 27, 95), (x + 45, 96), w=(7.6, 5.4, 4.2), paw=(x + 52, 85), lift=(0.1, -1), far=True),
             tube([(x + 1, 47), (x - 0.5, 60), (x - 2.5, 76), (x - 2, 90)], [8.6, 9.6, 10.4, 11.4])]
    hp = body_ell(x + 1, 91.8, 14, 11.6, 0, centre=-135, edge=(-95, 25))
    parts.append(hp)
    parts.append(leg((x + 4, 96), (x + 24, 99), (x + 46, 99.6), w=(7.4, 5.6, 4.4), paw=(x + 57, 89), lift=(0.15, -1), root=hp))
    ch = body_ell(x + 3.5, 60, 9.5, 12, -6, stripes=False)
    parts.append(ch)
    parts.append(leg((x + 5, 62), (x + 11, 72), (x + 22, 65), w=(4.4, 3.7, 3.2), paw=(x + 22, 65), lift=(1, 0.5), far=True))
    parts.append(leg((x + 4, 64), (x + 10, 75), (x + 21, 70.5), w=(4.8, 4.0, 3.4), paw=(x + 21, 70.5), lift=(1, 0.5), root=U(ch, ell(x + 5, 65, 8, 8))))
    parts.append(head(x + 2, 44, 9.4, 1, tilt=-4))
    return animal(*parts)


@p7("E", "dog", 96)
def _p8_E_dog():   # the bottom bar is its own legs (a bone lying in front of it read as a hyphen)
    return _with_stick(_slump())


@p7("8", "fox", 80)
def _p8_8_fox():   # an old trunk with two hollows, like the 0: a kit asleep in the upper one, its mother sitting in the lower
    rings = [(39, 49.5, 19.5, 15.2, 8.0), (39, 84, 23.0, 18.4, 8.6)]
    made = [hoop(*q, BARK["fill"], BARK["stroke"], BARK["line_col"], BARK["shade_col"]) for q in rings]
    outer = [poly([(cx + (rx + w / 2 + 0.7 * math.sin(5 * t) + 0.5 * math.sin(11 * t)) * math.cos(t), cy + (ry + w / 2 + 0.6 * math.sin(7 * t)) * math.sin(t))
                   for t in [2 * math.pi * q / 120 for q in range(120)]]) for cx, cy, rx, ry, w in rings]
    waist = poly([(24, 60), (54, 60), (56, 74), (22, 74)])
    h = made[0][0]
    h.path = _D(U(*outer, waist), U(*[ell(cx, cy, rx - w / 2, ry - w / 2, n=90) for cx, cy, rx, ry, w in rings]))
    h.shade = _I(h.path, U(made[0][0].shade, made[1][0].shade))
    h.lines = " ".join(_d([at(a + k * 0.1, d + 0.5 * math.sin(k)) for k in range(5)]) for (_, at), skip in zip(made, ((1.0, 2.1), (4.2, 5.2)))
                       for a, d in [(0.7 * q, (-1.8, 1.6, 0)[q % 3]) for q in range(9)] if not skip[0] < a < skip[1])
    mum = animal(*sitter(60, 44, -1, 11.0, tilt=4, haunch=0.92), tail([(68, 101), (58, 105), (46, 105), (38, 100)], 0.8))
    kit = animal(*lier(30, 84, -1, length=34, r=10.5, sleep=True, far=False), tail([(66, 97), (72, 102), (58, 105), (44, 105)], 0.85))
    return [h, put(mum, 0.45, 62, 104, 41.5, 99), put(kit, 0.47, 48, 104, 40.5, 62)]


# (phase 7 drawings end)


def _d(pts):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


DETAIL = "--detail" in sys.argv


COLOURS = {
    "fox": dict(fur="#e5732a", fur2="#d4631f", shade="#b9521a", hi="#f39a52", light="#fff7ec", dark="#382923", iris="#e7a52c",
                inner="#fff3e4", stripe="#c0571c", farear="#3a2a22", fardark="#1f1714"),
    "devil": dict(fur="#c8373f", fur2="#a92b33", shade="#86202a", hi="#e65c62", light="#f2b09a", dark="#2b1517", iris="#f5c531",
                  inner="#7a1d24", stripe="#8f2229", farear="#cdbb96", fardark="#1d0f10", ear="#ecdcb8"),
    "dog": dict(fur="#e2a654", fur2="#d0913f", shade="#b8782f", hi="#f2c681", light="#fff4e2", dark="#3a2a20", iris="#6e4423",
                inner="#c98a3f", stripe="#b97a32", farear="#a96a2a", fardark="#2b1f18", ear="#c07f38" if PUP5 else "#b9772f"),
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
    L = dict(white=[], dark=[], inner=[], stripe=[], thin=[], fill=[], iris=[], pupil=[], glint=[], farear=[], nose=[], whisker=[], dogear=[])
    cx, cy, rr, sx, view, tilt = r["cx"], r["cy"], r["r"], r["facing"], r["view"], r["tilt"]
    R = rot(cx, cy, tilt)
    fox = ANIMAL == "fox"
    dog = ANIMAL == "dog"
    devil = ANIMAL == "devil"
    def E(x, y, rx, ry, a=0, n=20):
        return poly(_ell_pts(R(x, y), rx, ry, a + tilt, n))
    # ears: fox black tips, light inner fur; cat pink inner ear
    for ear in r.get("ears", []):
        shape = poly(ear["pts"])
        if ear.get("flop"):   # puppy: the soft ear in a darker gold, its own outline over the head (devil: a horn)
            L["farear" if ear.get("far") else "dogear"].append(shape)
            continue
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
    if devil:   # imp: sly almond eyes under angled brows, a wide grin with fangs, a small dark nose
        if view == "front":
            ny = cy + 0.42 * rr
            L["fill"].append(_d([R(cx - 0.14 * rr, ny - 0.05 * rr), R(cx + 0.14 * rr, ny - 0.05 * rr), R(cx, ny + 0.1 * rr)]) + " Z")
            L["thin"].append(_d([R(cx + x * rr, cy + y * rr) for x, y in ((-0.48, 0.52), (-0.3, 0.7), (0, 0.76), (0.3, 0.7), (0.48, 0.52))]))
            for sd in (-1, 1):
                L["glint"].append(_d([R(cx + sd * 0.22 * rr, cy + 0.72 * rr), R(cx + sd * 0.12 * rr, cy + 0.74 * rr), R(cx + sd * 0.17 * rr, cy + 0.9 * rr)]) + " Z")
                L["dark"].append(poly([R(cx + sd * 0.12 * rr, cy - 0.3 * rr), R(cx + sd * 0.62 * rr, cy - 0.44 * rr), R(cx + sd * 0.6 * rr, cy - 0.34 * rr),
                                       R(cx + sd * 0.14 * rr, cy - 0.2 * rr)]))
            eyes = [((cx + sd * 0.36 * rr, cy - 0.06 * rr), sd * -12) for sd in (-1, 1)]
        else:
            X = lambda x, y: R(cx + sx * x * rr, cy + y * rr)
            L["fill"].append(_d(_ell_pts(X(1.76, 0.27), 0.15 * rr, 0.12 * rr, tilt + sx * 25)) + " Z")
            L["thin"].append(_d([X(1.72, 0.42), X(1.45, 0.5), X(1.12, 0.5), X(0.86, 0.38), X(0.78, 0.28)]))   # the grin
            L["glint"].append(_d([X(1.38, 0.49), X(1.5, 0.49), X(1.44, 0.68)]) + " Z")                    # fang
            L["dark"].append(poly([X(0.28, -0.38), X(0.98, -0.2), X(0.95, -0.1), X(0.3, -0.26)]))          # brow
            eyes = [((cx + sx * 0.6 * rr, cy - 0.06 * rr), sx * -12)]
    elif view == "front" and dog:   # puppy: cream muzzle, a big round black nose, a soft smile, round eyes
        L["white"].append(U(E(cx, cy + 0.44 * rr, 0.6 * rr, 0.44 * rr), E(cx, cy - 0.35 * rr, 0.12 * rr, 0.32 * rr)))
        ny = cy + 0.24 * rr
        L["fill"].append(_d(_ell_pts(R(cx, ny), 0.24 * rr, 0.16 * rr, tilt, 20)) + " Z")
        L["thin"].append(_d([R(cx, ny + 0.14 * rr), R(cx, ny + 0.32 * rr)]) + " " +
                         _d([R(cx + x * rr, ny + y * rr) for x, y in ((-0.34, 0.26), (-0.24, 0.38), (-0.1, 0.4), (0, 0.32), (0.1, 0.4), (0.24, 0.38), (0.34, 0.26))]))
        eyes = [((cx + side * 0.4 * rr, cy - 0.08 * rr), 0) for side in (-1, 1)]
    elif view == "front":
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
        nk = 1.0 if fox else 1.4
        L["fill" if fox else "nose"].append(_d([R(cx - 0.17 * nk * rr, ny - 0.06 * nk * rr), R(cx + 0.17 * nk * rr, ny - 0.06 * nk * rr), R(cx, ny + 0.13 * nk * rr)]) + " Z")
        L["thin"].append(_d([R(cx, ny + 0.1 * rr), R(cx, ny + 0.24 * rr)]) + " " +
                         _d([R(cx + x * rr, ny + y * rr) for x, y in ((-0.27, 0.2), (-0.2, 0.3), (-0.1, 0.33), (0, 0.24), (0.1, 0.33), (0.2, 0.3), (0.27, 0.2))]))
        eyes = [((cx + side * 0.4 * rr, cy - 0.02 * rr), -side * (18 if fox else 0)) for side in (-1, 1)]
    else:
        X = lambda x, y: R(cx + sx * x * rr, cy + y * rr)
        if dog:   # puppy: big black nose on the end of the muzzle, cream muzzle and chin, a smiling mouth line
            L["white"].append(P() if r.get("sleep") else E(cx + sx * 1.12 * rr, cy + 0.36 * rr, 0.5 * rr, 0.3 * rr, sx * 8) if not r.get("bib", True) else
                              U(E(cx + sx * 1.12 * rr, cy + 0.36 * rr, 0.5 * rr, 0.3 * rr, sx * 8), E(cx + sx * 0.75 * rr, cy + 0.62 * rr, 0.38 * rr, 0.24 * rr)))
            mz = 0.14 if PUP5 else 0.0
            L["fill"].append(_d(_ell_pts(X(1.52 - mz, 0.04 - mz * 0.2), 0.2 * rr, 0.15 * rr, tilt + sx * 20)) + " Z")
            if PUP5 and r.get("sleep"):   # the cream muzzle stays on when it sleeps
                L["white"].append(U(E(cx + sx * 1.08 * rr, cy + 0.38 * rr, 0.52 * rr, 0.31 * rr, sx * 6), E(cx + sx * 0.72 * rr, cy + 0.62 * rr, 0.36 * rr, 0.22 * rr)))
            if not r.get("sleep"):
                L["thin"].append(_d([X(1.5 - mz, 0.2), X(1.44 - mz, 0.4), X(1.22 - mz, 0.5), X(1.0 - mz * 0.6, 0.46)]))
            if not PUP5:
                L["thin"].append(_d([X(0.9, -0.3), X(0.78, -0.18)]))   # the stop between eye and muzzle
        elif fox:
            L["fill"].append(_d(_ell_pts(X(1.76, 0.27), 0.16 * rr, 0.13 * rr, tilt + sx * 25)) + " Z")
            # white: the lower jaw and lips, the cheek under the eye, the throat
            L["white"].append(U(poly([X(1.78, 0.4), X(1.45, 0.36), X(1.0, 0.38), X(0.55, 0.3), X(0.15, 0.36), X(0.1, 0.9), X(0.6, 0.8), X(1.2, 0.6)]),
                                E(cx + sx * 0.3 * rr, cy + 0.6 * rr, 0.45 * rr, 0.36 * rr, sx * 10),
                                E(cx + sx * 0.25 * rr, cy + 1.1 * rr, 0.55 * rr, 0.55 * rr, -sx * 10)))
            L["thin"].append(_d([X(1.74, 0.42), X(1.4, 0.5), X(1.1, 0.5)]))
            # dark tear line from the eye toward the muzzle
            L["dark"].append(poly([X(0.7, 0.02), X(1.12, 0.24), X(0.68, 0.1)]))
        else:
            nz = lambda x, y: X(1.17 + (x - 1.17) * 1.5, 0.17 + (y - 0.17) * 1.5)   # P4: nose x1.5
            L["nose"].append(_d([nz(1.17, 0.06), nz(1.26, 0.2), nz(1.24, 0.27), nz(1.05, 0.22)]) + " Z")
            L["white"].append(U(E(cx + sx * 0.98 * rr, cy + 0.4 * rr, 0.36 * rr, 0.3 * rr), E(cx + sx * 0.8 * rr, cy + 0.62 * rr, 0.3 * rr, 0.2 * rr)))
            L["thin"].append(_d([X(1.2, 0.3), X(1.12, 0.44), X(0.95, 0.5)]))
            for dy, dd in ((0.3, -0.12), (0.42, 0.0), (0.52, 0.12)):
                L["whisker"].append(_d([X(1.0, dy), X(1.55, dy + dd * 0.6), X(2.05, dy + dd)]))
            for k in range(3):   # forehead and cheek stripes
                bx = cx - sx * (0.05 + 0.22 * k) * rr
                L["stripe"].append(poly([R(bx - 0.06 * rr, cy - 0.92 * rr), R(bx + 0.06 * rr, cy - 0.92 * rr), R(bx - sx * 0.08 * rr, cy - 0.55 * rr)]))
            L["stripe"].append(poly([X(-0.05, 0.05), X(-0.65, 0.12), X(-0.05, 0.17)]))
        eyes = [((cx + sx * (0.55 if fox else 0.5 if dog else 0.45) * rr, cy - (0.14 if fox else 0.12 if dog else 0.1) * rr), sx * (-16 if fox else 0))]
    for (ex, ey), ang in eyes:
        c = R(ex, ey)
        if r.get("sleep"):   # closed eye: a soft downward arc with lashes line
            w = (0.32 if fox else 0.26) * rr
            pts = [R(ex + k / 6 * w * 2 - w, ey + 0.1 * rr * math.sin(math.pi * k / 6)) for k in range(7)]
            L["thin"].append(_d(pts))
            continue
        rx, ry = (0.27 * rr, 0.2 * rr) if fox else (0.19 * rr, 0.2 * rr) if dog else (0.26 * rr, 0.15 * rr) if devil else (0.22 * rr, 0.27 * rr)
        if view != "front" and not fox and not dog and not devil:
            rx *= 0.8
        L["iris"].append(_d(_ell_pts(c, rx, ry, ang + tilt)) + " Z")
        L["pupil"].append(_d(_ell_pts(c, rx * (0.62 if dog else 0.22 if devil else 0.3 if not fox else 0.4), ry * (0.62 if dog else 0.92), ang + tilt)) + " Z")
        g = 0.2 * min(rx, ry) + 0.35
        L["glint"].append(_d(_ell_pts((c[0] - 0.3 * rx * (sx if view != "front" else 1), c[1] - 0.35 * ry), g, g, 0)) + " Z")
    if view != "front" and (fox or dog or devil) and r.get("bib", True):   # white throat and chest, tapering to a point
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
    S0 = despike(fillet(an.base))
    sd, S = smooth(S0)
    layers = {k: [] for k in ("stripe", "white", "dark", "inner", "thin", "fill", "iris", "pupil", "glint", "lines", "fur", "farear", "toes", "fardark", "headlines", "sockfade", "tuck", "nose", "pawline", "thigh", "whisker", "occl", "legline", "dogear")}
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
            hr_ = _ring(r["path"], FINE_W * 1.5)
            if PUP5:      # not round the back of the skull (a second arc behind the ear read as a headband)
                Rh, kr = rot(r["cx"], r["cy"], r["tilt"]), r["r"]
                hr_ = _D(hr_, poly([Rh(r["cx"] + r["facing"] * x_ * kr, r["cy"] + y_ * kr) for x_, y_ in ((-2, -2), (0.25, -2), (0.25, -0.5), (-0.4, 0.2), (-0.4, 0.75), (-2, 0.75))]))
            layers["headlines"].append(hr_)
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
            if ANIMAL in ("fox", "devil"):   # (devil: dark hooves)
                raised = "foot" in r and r["joints"][-1][1] < 96
                layers["dark"].append(_D(sock_cut(r, facing) if r.get("stand") else (r["foot"] if raised else sock(r)[0]), fronts[ri]))
            if ANIMAL == "cat" and len(r["joints"]) > 2 and not r.get("plain"):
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

            if ANIMAL in ("fox", "devil") and not r.get("tucked"):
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
            ring = _D(_ring(r["path"], FINE_W * (1.15 if r.get("behind") else 1.45)), ell(root[0], root[1], 5.5 * r["k"], 5.5 * r["k"]))
            if r.get("tipw"):   # (P5 C/G: only the edges at the root, no line in the crease of the curled-in tip)
                ring = _I(ring, ell(root[0], root[1], 24, 24))
            if headp.area:   # heads are always in front of the tail
                ring = _D(ring, headp)
            if r.get("behind"):
                ring = _D(ring, U(*[q["path"] for q in recs if "path" in q and q["kind"] in ("blob", "tube") and q.get("role") == "body"]))
            if r.get("under"):   # (Phase 7) the legs lie on it
                over = U(*[q["limb"] for q in recs if q["kind"] == "leg" and not q.get("far")])
                ring = _D(ring, U(over, _ring(over, 5.5)))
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
                edge = [(x + nx * t + dx * tuft(t), y + ny * t + dy * tuft(t)) for t in [-r.get("tipw", 12) + 0.5 * q for q in range(4 * r.get("tipw", 12) + 1)]]
                tipzone = _D(r["path"], headp)
                if r.get("tipw"):     # (P5 C/G) a curled-in tip: the white only on the tail's own end, not on the bend it lies against
                    n_ = len(pts)
                    pw = [r["k"] * (2.5 + 6.5 * math.sin(math.pi * min(0.95, q / (n_ - 1))) ** 0.7) for q in range(n_)]
                    pw[-1] = r["k"] * 1.2
                    wid = lambda q: pw[min(n_ - 2, int(q / 10))] + (pw[min(n_ - 1, int(q / 10) + 1)] - pw[min(n_ - 2, int(q / 10))]) * (q / 10 - min(n_ - 2, int(q / 10)))
                    end_ = U(*[ell(*line[q], wid(q), wid(q), n=28) for q in range(i - 3, len(line))])
                    tipzone = _I(tipzone, end_)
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
            elif ANIMAL == "dog":   # puppy: plain gold tail, a few feathery fur strokes on the underside
                pass
            elif ANIMAL == "devil":   # the spade tip in the dark colour (only where it shows)
                if r.get("spade") is not None:
                    sp = _D(r["spade"], headp)
                    if r.get("behind"):
                        sp = _D(sp, U(*[q["path"] for q in recs if "path" in q and (q["kind"] in ("blob", "leg") or (q["kind"] == "tube" and q.get("role") == "body"))]))
                    layers["dark"].append(sp)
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
    if ANIMAL in ("fox", "dog", "devil") and limbs:   # legs in front of the chest stay orange (the white runs down only at the root)
        white = _D(white, U(*[_D(r["limb"], ell(r["joints"][0][0], r["joints"][0][1], r["ws"][0] * 2.2, r["ws"][0] * 2.2))
                                for r in recs if r["kind"] == "leg"]))
    if getattr(an, "clip_white", False):
        white = _I(white, headp)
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
         (f'<path d="{_pd(U(*layers["dogear"]))}" fill="{C["ear"]}"/>'
          f'<path d="{_pd(_I(_ring(U(*layers["dogear"]), FINE_W * 1.35), S))}" fill="{LINE}" fill-opacity="0.85"/>') if layers["dogear"] else "",
         f'<path d="{_pd(_D(lines, U(darkp, *layers["fardark"])))}" fill="{LINE}" fill-opacity="0.8"/>',
         f'<path d="{_pd(_D(_I(U(*layers["legline"]), S), U(darkp, *layers["fardark"])))}" fill="{LINE}" fill-opacity="0.8"/>' if layers["legline"] else "",
         f'<path d="{_pd(_I(_I(U(*layers["legline"]), S), U(darkp, *layers["fardark"])))}" fill="#7d6253"/>' if layers["legline"] and not getattr(an, "cf", False) else "",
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
    if FLOAT[0]:        # a mark hangs in the line, it does not stand on the ground
        pass
    elif ANIMAL == "skel" and "--skel-p4" not in sys.argv:   # bones are thin: take the shadow's width from every part that reaches the ground
        bs = [q.bounds for shp in shapes for q in ([i_[0] for i_ in shp.items if i_[1] != "line"] if isinstance(shp, Bones) else [shp.path])]
        bs = [b for b in bs if b[3] > 100]
        if bs:
            x0, x1 = min(b[0] for b in bs), max(b[2] for b in bs)
            out.append(f'<ellipse cx="{(x0 + x1) / 2:.1f}" cy="105" rx="{(x1 - x0) / 2 + 5:.1f}" ry="2.3" fill="#000" fill-opacity="0.09"/>')
    elif lo.area > 2:   # one soft contact shadow on the ground under the whole letter
        x0, _, x1, _ = lo.bounds
        out.append(f'<ellipse cx="{(x0 + x1) / 2:.1f}" cy="105" rx="{(x1 - x0) / 2 + 4:.1f}" ry="2.3" fill="#000" fill-opacity="0.09"/>')
    for n, shp in enumerate(shapes):
        if isinstance(shp, Lip):
            out.append(f'<clipPath id="lip{decorate.n}"><path d="{_pd(shp.region)}"/></clipPath><g clip-path="url(#lip{decorate.n})">{styled(i, [shp.a])}</g>')
            continue
        if isinstance(shp, Imp):
            out.append(shp.draw() if isinstance(shp, Regrip) else draw_imp(shp))
            continue
        if isinstance(shp, Animal) and n > 0 and getattr(shp, "halo", True):   # a thin gap (halo) where this animal passes in front of earlier ones
            out.append(f'<path d="{_pd(shp.path)}" fill="none" stroke="#eef1f3" stroke-width="{OUTLINE_W + 1.5}" stroke-linejoin="round"/>')
        if isinstance(shp, Bones):   # a skeleton: each bone its own ivory shape, outlined, back to front
            for path, kind in shp.items:
                if kind in ("bonef", "smallf"):
                    out.append(f'<path d="{_pd(path)}" fill="#c4b698" stroke="{BONE["line"]}" stroke-width="{0.6 if kind == "smallf" else 1.15}" stroke-linejoin="round"/>')
                elif kind == "small":   # hand bones: thin outline so they stay ivory at small size
                    out.append(f'<path d="{_pd(path)}" fill="{BONE["fill"]}" stroke="{BONE["line"]}" stroke-width="0.6" stroke-linejoin="round"/>')
                elif kind == "bone":
                    sh = _D(path, _shift(path, -0.9, -1.1))
                    out.append(f'<path d="{_pd(path)}" fill="{BONE["fill"]}"/><path d="{_pd(sh)}" fill="{BONE["shade"]}"/>'
                               f'<path d="{_pd(path)}" fill="none" stroke="{BONE["line"]}" stroke-width="1.15" stroke-linejoin="round"/>')
                elif kind == "dark":
                    out.append(f'<path d="{_pd(path)}" fill="{BONE["dark"]}"/>')
                else:
                    out.append(f'<path d="{path}" fill="none" stroke="{BONE["line"]}" stroke-width="0.8" stroke-linecap="round"/>')
            continue
        if isinstance(shp, Prop):
            shade = _I(shp.shade, shp.path) if shp.shade is not None else P()
            out.append(f'<path d="{_pd(shp.path)}" fill="{shp.fill}"/>'
                       f'<path d="{_pd(shade)}" fill="{shp.shade_col}"/>'
                       f'<path d="{shp.lines}" stroke="{shp.line_col}" stroke-width="0.95" fill="none" stroke-linecap="round"/>'
                       f'<path d="{_pd(shp.path)}" fill="none" stroke="{shp.stroke}" stroke-width="{getattr(shp, "pen", 1.6)}" stroke-linejoin="round"/>')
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
        if isinstance(s, (Prop, Animal, Bones, Imp, Lip)):
            out.append(s)
        else:
            out.append(Animal(s, REC[_CLAIMED[0]:]))
            _CLAIMED[0] = len(REC)
    return out


def base_table():
    """The letters and their widths for this creature (devil: the humanoid imp; --devil-quad = the old four-legged one)."""
    if ANIMAL == "skel":
        return (SKEL_P4 if "--skel-p4" in sys.argv else SKEL_LETTERS), SKEL_WIDTH
    if ANIMAL == "devil" and "--devil-quad" not in sys.argv:
        return IMP_LETTERS, IMP_WIDTH
    if ANIMAL == "dog" and "--dog-p4" not in sys.argv:
        return {**LETTERS, **DOG_LETTERS}, WIDTH
    return LETTERS, WIDTH


def letter_table():
    """Every character this creature has: its letters, with the Phase 6 M (--m-bow: the old one), digits and punctuation."""
    table, widths = base_table()
    if "--p5" in sys.argv:          # letters only, as in Phase 5
        return table, widths
    x, w = dict(EXTRA[ANIMAL]), dict(EXTRA_WIDTH[ANIMAL])
    if any(a in sys.argv for a in ("--m-bow", "--dog-p4", "--cf-p4", "--devil-quad", "--skel-p4")):
        x.pop("M", None); w.pop("M", None)
    elif "--p6" not in sys.argv:    # Phase 7 (--p6: the versions before it; --p7: also the new drawings that were not taken over)
        for ch in P7[ANIMAL]:
            if ch in P7_OK[ANIMAL] or "--p7" in sys.argv:
                x[ch] = P7[ANIMAL][ch]
                w[ch] = P7_WIDTH[ANIMAL].get(ch, w.get(ch, widths.get(ch, 100)))
    return {**table, **x}, {**widths, **w}


def svg(chars, cols=9):
    table, widths = letter_table()
    out = []
    xs, x, y, wmax = [], 0, 0, 0
    for ch in chars:              # rows wrap at about seven letters
        w = widths.get(ch, 100)
        if x and x + w > 760:
            x, y = 0, y + 110
        xs.append((x, y))
        x += w + 10
        wmax = max(wmax, x)
    for i, ch in enumerate(chars):
        REC.clear()
        _CLAIMED[0] = 0
        SOLID[0] = table[ch] in EXTRA[ANIMAL].values() or table[ch] in P7[ANIMAL].values()
        shapes = _collect(table[ch]())
        SOLID[0] = False
        FLOAT[0] = table[ch] in EXTRA[ANIMAL].values() and not ch.isalnum() and ch != "#"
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
    h = y + (124 if any(c in ",;" and table[c] in EXTRA[ANIMAL].values() for c in chars) else 110)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 8 {w} {h}" width="{w * 1.5}" height="{h * 1.5}">'
            f'<rect x="0" y="8" width="{w}" height="{h}" fill="#eef1f3"/>{"".join(out)}</svg>')


_args = _positional()
print(svg(_args[1] if len(_args) > 1 else "".join(letter_table()[0])))
