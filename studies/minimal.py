"""Simple line alphabet in the spirit of the "alphabet but with cats" meme (own letter
designs, not copies): plain monoline pen letters where one stretch of the stroke is the top
of a cat's head (two pointy ears with a soft dip between) and two dot eyes sit just below
it, on the other side of the line from the ears. The rest of the head is implied. The head
can sit anywhere in the letter, at any angle.

Usage: minimal.py cat|fox|dog|devil|skel [CHARACTERS] [--no-grid]   (SVG on stdout;
collision warnings on stderr). Cell = 100 units, cap height y=38..104, pen PEN wide.
Default characters = A-Z; digits and punctuation are in the same LETTERS table.
As a module (build_line.py): set_creature(name), then build(ch) -> strokes, dots/marks.
"""
import math, random, sys

_CLI = __name__ == "__main__"        # an importing program's arguments are not ours
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")] if _CLI else []
FLAGS = {a for a in sys.argv[1:] if a.startswith("--")} if _CLI else set()
ANIMAL = ARGS[0] if ARGS else "cat"
PEN = 4.5          # pen width (reference: ~0.057 of the letter height)
EYE = 3.6          # eye dot radius (reference: dot diameter ~1.5 pen widths)
LETTERS = {}
STROKES, DOTS, MARKS = [], [], []   # MARKS: small extra strokes (teeth, brows, nose): (kind, pts)
TOP, BASE = 38, 104


def letter(ch):
    def deco(fn):
        LETTERS[ch] = fn
        return fn
    return deco


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


ARC_RNG = random.Random(1)


def arc(cx, cy, rx, ry, a0, a1, n=None, wobble=True):
    """Points on an ellipse from angle a0 to a1 (degrees; 0 = right, 90 = down). The
    radius wobbles a few per cent (no compass-perfect circles)."""
    if n is None:
        n = max(6, int(abs(a1 - a0) / 6))
    p1, p2 = ARC_RNG.uniform(0, 6.28), ARC_RNG.uniform(0, 6.28)
    out = []
    for k in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * k / n)
        f = 1 + ((0.03 * math.sin(2 * t + p1) + 0.015 * math.sin(3 * t + p2)) * math.sin(math.pi * k / n)
                 if wobble else 0)          # ends stay put, so bowls meet their bars cleanly
        out.append((cx + rx * f * math.cos(t), cy + ry * f * math.sin(t)))
    return out


NAMES = {"cat": "cat", "fox": "fox", "dog": "dog", "puppy": "dog", "devil": "devil",
         "skel": "skel", "skeleton": "skel"}
CREATURE = NAMES[ANIMAL]


HEAVY = False      # drawing for the Bold pen: a few details move apart so they don't clog


def set_creature(name, heavy=False):
    """Switch the creature (and weight) drawn by the following build() calls."""
    global ANIMAL, CREATURE, TALLFACE, FOLDSP, HEAVY
    HEAVY = heavy
    ANIMAL = CREATURE = NAMES[name]
    TALLFACE, FOLDSP = _tallface(), _foldsp()


def ear_profile(iw, lean=2.6, wide=1.0, free=True, flare=0.0):
    """The left ear of a head top as (s, k) points in head units: s along the head line
    (inward from the ear's outer base), k up from it. Starts at the outer base (0, 0) and
    ends at the inner base, where the dip between the ears begins. The right ear is the
    mirror image. Returns (points, inner-base s)."""
    if CREATURE == "fox":      # big, tall, wide-based ears leaning out; inner edge a little concave
        eh = clamp(0.55 * iw, 16, 21)
        eb = clamp(0.33 * iw, 10, 13.5)
        lean_ = lean + (2.5 if lean >= 2 else 0)          # free ears lean further out
        return [(0, 0), (-lean_, eh), (eb * 0.55, eh * 0.33), (eb, 1.4)], eb
    if CREATURE == "dog":
        f = clamp(iw / 40, 0.8, 1.0)
        if free:               # a long narrow flap with a low fold, hanging OUTSIDE the head
            prof = [(0, 0), (-1.8, -3.2), (-3.6, -7.4), (-5.0, -11.4), (-6.4, -14.2), (-8.6, -15.0),
                    (-10.2, -13.0), (-10.4, -7.6), (-9.4, -2.2), (-7.2, 2.2), (-4.0, 4.6), (-0.4, 5.2),
                    (3.2, 4.0), (6.0, 1.4)]
            c_, s_n = math.cos(math.radians(flare)), math.sin(math.radians(flare))
            prof = [(s_ * c_ + k * s_n if k < 0 else s_, k * c_ if k < 0 else k) for s_, k in prof]
            return [(s_ * f, k * f) for s_, k in prof], 6.0 * f   # flare swings the flap outward
        # where a stroke runs on: the ear folds forward over the head, its tip drooping just
        # below the line (creature r5/r6: flaps there read as goggles inside, or lay across stems)
        prof = [(0, 0), (0.3, 3.4), (2.0, 5.2), (4.6, 5.0), (6.8, 2.8), (7.4, -1.0), (7.0, -5.6),
                (8.6, -2.6), (9.6, 0.4), (10.2, 1.2)]   # r7: round knobs read as bear/koala
        if HEAVY:
            prof = [(0, 0), (0.3, 3.0), (2.4, 4.6), (5.2, 4.0), (7.8, 1.8), (9.4, 1.2)]   # head() hangs a flap on it
        return [(s_ * f, k * f) for s_, k in prof], prof[-1][0] * f
    if CREATURE == "devil":    # a slim solid crescent horn bowing out, then up to a sharp tip;
        f = clamp(iw / 30, 0.85, 1.05)                    # head() sets the pair in from the ends
        prof = [(0, 0), (-1.0, 2.6), (-2.2, 5.2), (-3.0, 8.0), (-2.9, 10.2), (-2.0, 12.0), (-1.0, 9.2),
                (-0.1, 6.6), (1.1, 4.2), (2.6, 2.2), (4.2, 1.2), (5.2, 1.0)]
        # r6: ear-sized horns at the ends read as cat/owl ears; r9: short stubby ones too
        return [(s_ * f, k * f) for s_, k in prof], 5.2 * f
    if CREATURE == "skel":     # no ears: the dome is drawn by head() itself
        return [(0, 0)], 0.0
    eh = clamp(0.29 * iw, 9, 12)          # cat (meme: ear ≈0.13–0.16 of the letter height, base
    eb = clamp(0.29 * iw, 9, 12) * wide   # ≈0.3 of the head width); apex leans `lean` outward
    # the inner edge rounds off into the dip instead of meeting it at a hard corner
    return [(0, 0), (-lean, eh), (eb * 0.82, 0.16 * eh + 0.9), (eb, 1.4)], eb


def face(P, c, dd, sp, iw, mini=False):
    """Eyes (and creature extras) below the head line, centred at s = c. `mini` = the short
    form for the narrow loops of & @ $: eyes, plus a nose or brows, no jaw or grin."""
    if mini:
        dd += 1.2 if HEAVY and CREATURE == "devil" else 0
        r = EYE * (1.15 if CREATURE == "skel" else 0.85)
        for side in (-1, 1):
            DOTS.append((*P(c + side * sp / 2, -dd), r, "dot"))
            if CREATURE == "devil":
                MARKS.append(("line", [P(c + side * (sp / 2 + (1.9 if HEAVY else 3.2)), -dd + (5.2 if HEAVY else 5.6)), P(c + side * (sp / 2 - 2.4), -dd + 3.6)]))
        if CREATURE == "skel":
            MARKS.append(("poly", [P(c - 1.7, -dd - 5.6), P(c + 1.7, -dd - 5.6), P(c, -dd - 8.2)]))
        elif CREATURE in ("dog", "fox"):
            DOTS.append((*P(c, -dd - 6.4), EYE * (1.15 if CREATURE == "dog" else 0.75), "dot"))
        return
    if CREATURE == "skel":     # big solid sockets, a nose hole, a short row of teeth
        dd -= 2.5                                             # face sits close under the cranium
        for s in (c - sp * 0.55, c + sp * 0.55):
            DOTS.append((*P(s, -dd + 2.0), EYE * 1.4, "dot"))
        MARKS.append(("poly", [P(c - 2.4, -dd - 3.2), P(c + 2.4, -dd - 3.2), P(c, -dd - 6.8)]))
        MARKS.append(("line", [P(c - 7.4, -dd - 8.6), P(c - 5.0, -dd - 11.6), P(c + 5.0, -dd - 11.6), P(c + 7.4, -dd - 8.6)]))
        for t in (-4.2, -1.4, 1.4, 4.2):
            MARKS.append(("line", [P(c + t, -dd - 8.4), P(c + t, -dd - 11.6)]))
        return
    if CREATURE == "fox":      # dot eyes and a pointed chin: two cheek lines from outside the eyes
        v = __import__("os").environ.get("FOXFACE", "jaw")
        if v == "jaw":
            sp *= 0.8
        for s in (c - sp / 2, c + sp / 2):                    # converging on a small nose
            DOTS.append((*P(s, -dd), EYE, "dot"))
        if v == "jaw":       # the lower sides of a pointed face: from wide of the eyes down to the nose
            for side in (-1, 1):
                top = (5.4, 4.7) if HEAVY else (5.1, 3.4)             # clear of the eyes in Bold
                MARKS.append(("line", [P(c + side * (sp * 0.5 + top[0]), -dd - top[1]), P(c + side * 2.0, -dd - 9.2)]))
            DOTS.append((*P(c, -dd - 9.8), EYE * 0.8, "dot"))
        elif v == "snout":
            MARKS.append(("line", [P(c - sp * 0.3, -dd - 4.6), P(c, -dd - 8.4), P(c + sp * 0.3, -dd - 4.6)]))
            DOTS.append((*P(c, -dd - 9.0), EYE * 0.75, "dot"))
        else:
            DOTS.append((*P(c, -dd - 7.0), EYE * 0.8, "dot"))
        return
    low = HEAVY and CREATURE == "devil"         # Bold: eyes and brows apart, both off the head line
    for s in (c - sp / 2, c + sp / 2):
        DOTS.append((*P(s, -dd - (1.2 if low else 0)), EYE, "dot"))
    if CREATURE == "dog":      # a big button nose, clearly lower than the eyes
        DOTS.append((*P(c, -dd - 7.8), EYE * (1.4 if sp > 11 else 1.2), "dot"))
    if CREATURE == "devil":    # mischievous brows sloping down toward the middle, a fanged grin
        for side, s in ((-1, c - sp / 2), (1, c + sp / 2)):
            MARKS.append(("line", [P(s + side * 3.4, -dd + (5.5 if low else 6.2)), P(s - side * 2.6, -dd + (3.5 if low else 4.0))]))
        g = [P(c + 6.0 * math.cos(math.radians(a)), -dd - 6.2 - 2.6 * math.sin(math.radians(a)))
             for a in range(0, 181, 20)]
        MARKS.append(("line", g))
        MARKS.append(("poly", [P(c + 1.2, -dd - 8.6), P(c + 3.8, -dd - 8.1), P(c + 2.6, -dd - (10.9 if low else 11.4))]))


def head(a, b, flip=False, eyes=True, inset=0.0, eye_t=0.5, depth=None, spacing=None, dip=1.0,
         lean=(2.6, 2.6), cheek=(0, 0), bulge=0.0, size=1.0, wide=1.0, free=None, flare=0.0, hin=None, mini=False,
         ears=1.0):
    """The top of a head from a to b: two ears on the left of the direction of travel
    (up for a left-to-right line; `flip` puts them on the right), the eyes on the other
    side. `inset` moves both ears in from the ends (units); `eye_t` slides the eye pair
    along the line; `lean` = how far each ear tip leans outward (negative: inward, e.g. to
    continue a slanted leg); `cheek` = length of the side of the face drawn down from a
    free end; `bulge` bows the whole head line outward (a head on a round bowl follows the
    bowl instead of cutting a chord into it); `size` scales the ears within their limits,
    `ears` past them (the small rings of %). Returns the points."""
    (ax, ay), (bx, by) = a, b
    w = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / w, (by - ay) / w
    nx, ny = (uy, -ux) if not flip else (-uy, ux)
    def P(s, k):
        k += bulge * math.sin(math.pi * clamp(s / w, 0, 1))
        return (ax + ux * s + nx * k, ay + uy * s + ny * k)
    iw = w - 2 * inset                       # width between the ears' outer edges
    s0, s1 = inset, w - inset
    def cheek_pts(L, s_at, inward):   # the ear's outer side runs on a little below the line
        if CREATURE == "skel":        # a free end turns in at the temple
            return [P(s_at + inward * 0.9, -3.2)]
        if CREATURE == "devil":       # a free end curves down as a cheek (r9: a short turn = blot)
            return [P(s_at + inward * 1.2, -6.8), P(s_at + inward * 0.3, -4.2), P(s_at - inward * 0.2, -1.6)]
        return [P(s_at + inward * 0.15 * L, -L)]
    pts = cheek_pts(cheek[0], 0, 1) if cheek[0] else []
    pts.append(P(0, 0))
    if s0 > 0:
        pts.append(P(s0, 0))
    if CREATURE == "skel":                   # a skull dome instead of ears
        n = 16
        hgt = clamp(0.34 * iw, 9, 12)                         # a round cranium over the whole head
        e0 = 1.6 if lean[0] <= FWD else 0.75                  # a bar running in blends in smoothly;
        e1 = 1.6 if lean[1] <= FWD else 0.75                  # elsewhere the dome rises steeply
        for i in range(1, n):
            f = i / n
            pts.append(P(s0 + (s1 - s0) * f, hgt * math.sin(math.pi * f) ** (e0 + (e1 - e0) * f)))
    else:
        free = free or [bool(cheek[i]) or lean[i] >= 2 for i in (0, 1)]
        if CREATURE == "devil":              # horns stand in from the corners, the line runs flat
            d0, d1 = hin or (0.17 * iw, 0.17 * iw)                 # out to them (a free end turns down as a cheek,
                                                 # r7: flat flicks read as ticks); a widow's peak
            if d0:
                pts.append(P(s0 + d0, 0))
            s0 += d0; s1 -= d1
        ear, eb = ear_profile(iw * size, lean[0], wide, free[0], flare)
        pts += [P(s0 + s, k) for s, k in ear[1:]]
        ear, eb = ear_profile(iw * size, lean[1], wide, free[1], flare)
        if ears != 1.0:
            w0 = [(s0 + s * ears, k * ears) for s, k in ear_profile(iw * size, lean[0], wide, free[0], flare)[0]][1:]
            pts[-len(w0):] = [P(*q) for q in w0]
            ear, eb = [(s * ears, k * ears) for s, k in ear], eb * ears
        if HEAVY and CREATURE == "dog":      # folded ears are small solid flaps, tip outward of the eyes
            f = clamp(iw * size / 40, 0.8, 1.0)     # (drawn with the Bold pen they closed to knots)
            for i, (s_end, d) in enumerate(((s0, 1), (s1, -1))):
                if not free[i]:
                    MARKS.append(("flap", [P(s_end + d * s * f, k * f) for s, k in curve(
                        [(0.6, 2), (4.4, 5), (8.4, 2.6), (8.6, -2), (7.2, -7.4), (4.8, -10.6), (2.6, -9), (1.0, -4), (0.6, 2)], 5)]))
        n = 12                               # soft dip between the ears
        kb = ear[-1][1]                      # dip starts at the ear's inner base height and
        for i in range(1, n):                # sags softly, staying above a bar that runs on
            f = i / n
            sag = (1.4 * (1 - abs(2 * f - 1)) ** 1.4 if CREATURE == "devil" else dip * math.sin(math.pi * f))
            pts.append(P(s0 + eb + (s1 - s0 - 2 * eb) * f, kb - sag))
        pts += [P(s1 - s, k) for s, k in ear[::-1][:-1]]
    if s1 < w - 1e-6:
        pts.append(P(s1, 0))
    pts.append(P(w, 0))
    if cheek[1]:
        pts += cheek_pts(cheek[1], w, -1)[::-1]
    if eyes:
        dd = depth if depth is not None else clamp(0.32 * iw, 10.5, 13.5)
        sp = spacing if spacing is not None else clamp(0.36 * iw, 12.5, 15)
        face(P, s0 + (s1 - s0) * eye_t, dd, sp, iw, mini)
    return pts


def S(*parts):
    """One pen stroke through the given points / point lists."""
    pts = []
    for p in parts:
        if not p:
            continue
        for q in ([p] if isinstance(p[0], (int, float)) else p):
            if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 1e-6:
                pts.append(tuple(q))
    STROKES.append(pts)
    return pts


def eyes(*pts):
    """Eyes placed by hand (for heads whose top is not a head() line): the frame is
    upright, centred between the two points."""
    (x0, y0), (x1, y1) = pts
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    face(lambda s, k: (s, c[1] - k), c[0], 0, abs(x1 - x0), 32)


# ---------------------------------------------------------------- hand-drawn line

def handify(pts, rng):
    """Subdivide, bow each longer straight run a little (a hand-drawn 'straight' line is
    never ruler straight) and add a gentle low-frequency waver."""
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L / 1.2))
        bow = wig = 0.0
        if L > 9:
            bow = rng.choice((-1, 1)) * rng.uniform(0.008, 0.016) * L
            wig = rng.uniform(-0.004, 0.004) * L       # a slight S in longer lines
        nx, ny = (-(y1 - y0) / L, (x1 - x0) / L) if L else (0, 0)
        for k in range(1, n + 1):
            t = k / n
            e = math.sin(math.pi * t)          # ends leave along the stroke: no hooks
            s = (bow * e + wig * math.sin(2 * math.pi * t)) * e
            out.append((x0 + (x1 - x0) * t + nx * s, y0 + (y1 - y0) * t + ny * s))
    return out


def waver(x, y, ph):
    a = 0.45
    return (x + a * math.sin(x * 0.09 + y * 0.05 + ph) + 0.35 * a * math.sin(y * 0.21 - 0.6 + ph)
            + 0.06 * math.sin(y * 0.35 + 1.7 * ph),
            y + a * math.cos(y * 0.08 - x * 0.05 + 0.4 + ph) + 0.35 * a * math.sin(x * 0.19 + 2.1 - ph)
            + 0.06 * math.sin(x * 0.32 - ph))


def seg_dist(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else clamp(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1)
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def build(ch):
    STROKES.clear()
    DOTS.clear()
    MARKS.clear()
    key = sum(ord(k) * (i + 1) for i, k in enumerate(ch))   # = ord(ch) for one character
    ARC_RNG.seed(key * 31 + 7)
    LETTERS[ch]()
    rng = random.Random(key * 7919 + len(ANIMAL))
    ph = rng.uniform(0, 6.28)
    strokes = [[waver(x, y, ph) for x, y in handify(s, rng)] for s in STROKES]
    dots = [(*waver(x, y, ph), r * rng.uniform(0.93, 1.06), kind) for x, y, r, kind in DOTS]
    dots += [(kind, [waver(x, y, ph) for x, y in pts]) for kind, pts in MARKS]
    # clearance check: an eye must not touch a stroke or the other eye
    for i, (x, y, r, kind) in enumerate(d for d in dots if len(d) == 4 and d[3] == "dot"):
        gap = min(seg_dist((x, y), a, b) for s in strokes for a, b in zip(s, s[1:])) - r - PEN / 2
        if gap < 3.0:
            print(f"{ch}: eye {i} only {gap:.1f} from a stroke", file=sys.stderr)
    return strokes, dots


# ---------------------------------------------------------------- letters

def tip_ear(apex, arm_to, spread=32, length=11):
    """An ear on the free end of an arm: the arm is its outer edge, the inner edge leaves
    the apex `spread` degrees flatter, toward the inside of the letter, and stops."""
    (x, y), (tx, ty) = apex, arm_to
    ang = math.degrees(math.atan2(ty - y, tx - x))
    inner = ang - spread if x < 50 else ang + spread
    return (x + length * math.cos(math.radians(inner)), y + length * math.sin(math.radians(inner)))


def top_ear(base, inward, iw=30, stub=3.0):
    """An ear standing on the top end of an arm (U V W X Y): from a stub of head line
    inside, over the ear and down its outer edge to `base`, where the arm continues.
    `inward` = +1 if the inside of the letter is to the right of the ear."""
    x, y = base
    if CREATURE == "skel":     # the arm top curls inward like the side of a skull
        prof = [(0, 0), (0.6, 3.5), (2.6, 6.2), (6, 7.6), (9.5, 7.8), (12.5, 7)]
        return [(x + inward * s, y - k) for s, k in prof[::-1]]
    prof, eb = ear_profile(iw)
    if CREATURE == "devil":    # horns stand a little in from the arm end
        prof = [(0, 0)] + [(s + 1.5, k) for s, k in prof[1:]]
        eb += 1.5
    pts = [(eb + stub, 1.2)] + prof[::-1]
    return [(x + inward * s, y - k) for s, k in pts]


# Head line of an upright top head: y=49, so the ear tips reach the cap line (y=38).
H = 47.5
STEM = 0.5      # lean of an ear whose outer edge continues a vertical stem
def _tallface():     # B/E: face high enough to clear the bar
    return 9.0 if CREATURE in ("fox", "dog") else None


def _foldsp():       # digits: eye spacing between two folded puppy ears
    return 10.5 if CREATURE == "dog" else None


TALLFACE, FOLDSP = _tallface(), _foldsp()
FWD = -2        # lean of an ear rising out of a bar that runs on into it (no zig-zag)
FREE = 1e-9        # how far a free ear's outer side runs on below the head line (closes the ear)


def tip_head(came_from, stem_top, to, flip=False, **kw):
    """A tilted head on a stroke end. The stroke runs straight on into the near ear's outer
    side (its tip lies on the stroke's own line, as on B/J/L), then the head line tilts off
    toward `to`; the far ear stands upright in the drawing. No elbow, no run, so no neck jog
    (r25–r30 tried a run + elbow: every version read as a Z/stair step)."""
    (cx, cy), (x0, y0), (x1, y1) = came_from, stem_top, to
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = (uy, -ux) if not flip else (-uy, ux)          # the side the ears are on
    Li = math.hypot(x0 - cx, y0 - cy)
    ix, iy = (x0 - cx) / Li, (y0 - cy) / Li                 # incoming stroke direction
    a_, b_ = ix * ux + iy * uy, ix * nx + iy * ny           # incoming dir in head frame
    eh = clamp(0.28 * L * kw.get("size", 1.0), 8.5, 11.5)
    near = -(a_ / b_) * eh if b_ > 0.2 else 0.0             # tip on the stroke's line
    far = 9.5 * abs(uy / ux) + 0.5                          # far tip upright
    kw["lean"] = (near, far)
    return [came_from] + head((x0, y0), to, flip=flip, **kw)


@letter("A")
def _A():   # a pointed A; the crossbar is a head top: ears up into the counter, eyes below it
    S((8, 104), (50, 36), (92, 104))
    fx = CREATURE == 'fox'
    S(head((22, 84), (78, 84), inset=13 if fx else 15 if HEAVY and CREATURE == 'cat' else 10, lean=(-3.5, -3.5) if fx else (-2, -2), depth=10.5,
           size=0.55 if fx else 0.7 if CREATURE == 'devil' else 1.0))


@letter("B")
def _B():   # the top of the B is the head, eyes in the upper bowl
    S((24, 104), (24, H), head((24, H), (62, H), eye_t=0.5 if CREATURE == 'dog' else 0.52, lean=(STEM, 0.5), depth=10.8 if HEAVY and CREATURE in ("skel", "devil") else TALLFACE,
                                   spacing=11.5 if CREATURE == 'dog' else None)[1:], arc(55.5, 61, 15, 13.5, -60, 90), (25.5, 74.5))
    S((25.5, 74.5), (58, 74.5), arc(58, 89.25, 19, 14.75, -90, 90), (25.5, 104))


@letter("C")
def _C():   # the upper arm ends in a gently tilted head, looking down into the C
    a = arc(54, 73, 29, 31, 58, 245)
    S(a, head(a[-1], (82, 51), lean=(1.5, 1.0), cheek=(0, FREE)))


@letter("D")
def _D():   # a cat under the D: the wide bowl sweeps round into its head top, ears up into the D
    S((22, 104), (22, 38), (40, 38), arc(40, 71, 42, 33, -90, 62), (58, 101),
      head((60, 101), (33, 104), flip=True, lean=(FWD, FWD), depth=12.8 if HEAVY and CREATURE == "skel" else 11), (23.5, 104))


@letter("E")
def _E():   # the top bar is a head; the stem runs up into its left ear
    if CREATURE == "skel":     # a flat arm, then the dome (r7: a dome to the bar's end read as €)
        S((78, H), (64, H), head((64, H), (26, H), flip=True, lean=(FWD, STEM)), (26, 104), (76, 104))
    else:
        S(head((78, H), (26, H), flip=True, lean=(0.8, STEM), depth=TALLFACE), (26, 104), (76, 104))
    S((27.5, 77), (64, 77))


@letter("F")
def _F():   # a cat peeking up through the F: the middle arm is its head top, eyes in the open below
    S((26, 104), (26, 38), (76, 38))
    S((27.5, 72), (38, 72), head((38, 72), (74, 72), lean=(FWD, 2.6), cheek=(0, FREE)))


@letter("G")
def _G():   # the top terminal is a tilted head looking down into the G; a plain bar and spur
    a = arc(52, 72, 30, 32, 40, 232)
    S(a, head(a[-1], (70, 46), lean=(1.0, 1.5), size=0.85, cheek=(0, FREE)))
    S(a[0], (81, 75), (61, 75))


@letter("H")
def _H():   # the left stem's top tips outward into a tilted head
    S((76, 38), (76, 104))
    S((37.5, 71), (75, 71))
    S(tip_head((36, 104), (36, 52), (2, 46), flip=True, lean=(-0.5, 0.8), cheek=(0, FREE)))


@letter("I")
def _I():   # a full top bar whose left half is a head; the stem drops from its right ear
    S(head((12, H), (52, H), eye_t=0.42, lean=(0.5, -2.5), cheek=(FREE, 0)), (84, H))
    S((52, H), (52, 104))
    S((34, 104), (70, 104))


@letter("J")
def _J():   # the top bar is a head; the stem drops from its right ear
    S(head((28, H), (72, H), eye_t=0.45, lean=(FWD if CREATURE == "skel" else 2.6, STEM), cheek=(0 if CREATURE == "skel" else FREE, 0)), (72, 86), arc(54, 86, 18, 18, 0, 165))


@letter("K")
def _K():   # the upper arm runs out into a head, eyes between the arms
    S((26, 38), (26, 104))
    S((27, 80), (48, 57), head((48, 57), (80 if CREATURE == 'dog' else 88, 51), eye_t=0.5, lean=(-3, 2.0), cheek=(0, FREE)))
    S((38, 70), (80, 104))


@letter("L")
def _L():   # the stem's top tips OUTWARD (left) into a head, so nothing points right over the foot
    S(tip_head((36, 104), (36, 52), (2, 46), flip=True, cheek=(0, FREE)))
    S((36, 104), (84, 104))


@letter("M")
def _M():   # a cat on the M's left shoulder: the left stem runs up into the near ear of a head
            # tilted outward; the M's V leaves from that ear tip
    hd = tip_head((32, 104), (32, 50), (-5 if CREATURE == "devil" else 1, 45), flip=True, cheek=(0, FREE),
                  **({"hin": (13.0 if HEAVY else 11.0, 5.0)} if CREATURE == "devil" else {}))   # horn clear of the M's corner;
                  # a wider head: in Bold the horns and the corner ran into one lump
    S(hd)
    S((32, 49.5), (32, 41), (59, 76), (86, 38), (86, 104))   # the stem itself is in `hd`: drawn twice it swelled


@letter("N")
def _N():   # the right stem's top curls outward into a tilted head
    S((22, 104), (22, 38), (64, 104))
    S(tip_head((64, 104), (64, 52), (99, 46), cheek=(0, FREE)))


@letter("O")
def _O():   # a round head: ears on a flat top, eyes inside
    r = arc(50, 72, 30, 32, -52, 232)
    S(head(r[-1], r[0], flare=34 if CREATURE == "dog" else 0.0), r)


@letter("P")
def _P():   # a cat peeking up into the P: the bowl's lower stroke is its head top, eyes under it
    S((22, 104), (22, 38), (62, 38), arc(62, 60, 26, 22, -90, 90))
    S((64, 82), head((64, 82), (33, 82), flip=True, lean=(FWD, FWD), depth=11), (23.5, 82))


@letter("Q")
def _Q():   # a round head with a tail for the stroke
    r = arc(50, 72, 30, 32, -52, 232)
    S(head(r[-1], r[0], flare=34 if CREATURE == "dog" else 0.0), r)
    S((60, 93), (70, 102), arc(78, 98, 8, 6, 140, -40, wobble=False))


@letter("R")
def _R():   # a cat under the R: the leg lands and runs on into a short foot, then its head
    S((20, 104), (20, 38), (38, 38), arc(38, 55, 17, 17, -90, 90), (21.5, 72))
    S((32, 72), (52, 104), (57, 104), head((57, 104), (93, 104), lean=(FWD, 2.6), cheek=(0, FREE)))


@letter("S")
def _S():   # a cat under the S: the bottom curve runs into its head top
    S(arc(52, 53, 22, 15, -25, -270), arc(52, 85, 24, 17, -90, 55), (60, 103.5),
      head((60, 103.5), (22, 102), flip=True, depth=11, lean=(FWD, 2.6), cheek=(0, FREE)))


@letter("T")
def _T():   # a cat under the T: the stem's foot runs on into a short bar, then its head
    S((14, 38), (78, 38))
    S((46, 38), (46, 104), (52, 104), head((52, 104), (88, 104), lean=(FWD, 2.6), cheek=(0, FREE)))


@letter("U")
def _U():   # a cat on the U: the right arm tips outward into a tilted head
    S((27, 38), (27, 78), arc(48, 78, 21, 26, 180, 0)[1:-1], tip_head((69, 78), (69, 52), (101, 46), lean=(-0.5, 0.8), cheek=(0, FREE)))


@letter("V")
def _V():   # a cat on the V: the right arm runs up into the near ear of a head tilted outward
    S((12, 38), (38, 104), tip_head((38, 104), (63, 46), (96, 44), cheek=(0, FREE)))


@letter("W")
def _W():   # the middle peak is a head, between the two Vs
    S((6, 38), (22, 104), (32, 60), head((32, 60), (68, 60), lean=(-1.5, -1.5))[1:-1], (68, 60), (78, 104), (94, 38))


@letter("X")
def _X():   # a cat on the X: the upper left arm tips over into a tilted head
    S((30, 104), (86, 38))
    S(tip_head((86, 104), (46, 58), (12, 54), flip=True, lean=(-0.5, 0.8), cheek=(0, FREE)))


@letter("Y")
def _Y():   # a cat on the Y: the right arm tips over into a tilted head
    S((14, 38), (38, 74))
    S((38, 104), tip_head((38, 74), (58, 52), (92, 48), lean=(-0.5, 0.8), cheek=(0, FREE)))


@letter("Z")
def _Z():   # the left part of the top bar is a head
    S(head((18, H), (58, H), lean=(2.6, FWD), cheek=(FREE, 0)), (80, H), (20, 104), (80, 104))


# ---------------------------------------------------------------- digits
# Same rules as the letters: one head per digit, part of the pen line, free ends point out.

def land(cx, cy, rx, ry, to, lo, hi):
    """The angle in lo..hi at which an ellipse (drawn clockwise) heads straight for `to`, so a
    bowl runs into its diagonal without a corner."""
    def miss(a):
        t = math.radians(a)
        x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
        d = math.atan2(to[1] - y, to[0] - x) - math.atan2(ry * math.cos(t), -rx * math.sin(t))
        return abs((d + math.pi) % (2 * math.pi) - math.pi)
    return min(range(lo, hi + 1), key=miss)


def crown(b, end, **kw):
    """The top of 2 3 ?: hook, head, then the bowl `b` (cx, cy, rx, ry) down to angle `end`. The
    skeleton's skull and bowl are one round top (a dome in front of a bowl made a double hump)."""
    if CREATURE == "skel":
        head((25, H), (60, H), **{"depth": 13.5, **kw})
        cx, cy, rx, ry = b
        return [(23.5, 62)] + curve([(23.5, 62), (25.5, 50), (34, 40.5), (47, 37.5), (60, 40), (70, 47.5), (cx + rx, cy)])[1:] + arc(*b, 0, end)[1:]
    return [(23, 60)] + head((25, H), (60, H), lean=(0.8, FWD), spacing=FOLDSP, **kw) + arc(*b, -80, end)


@letter("0")
def _0():   # a narrow upright oval (the O is round), its top is the head
    r = arc(50, 72, 23, 32, -48, 228)
    S(head(r[-1], r[0], flare=30 if CREATURE == "dog" else 0.0, spacing=11.5, depth=12.5), r)


@letter("1")
def _1():   # the flag is a head tilted down to the left; a foot bar on both sides
    S(tip_head((57, 104), (57, 50), (17 if CREATURE == "skel" else 21, 55), flip=True, eye_t=0.54 if CREATURE == "skel" else 0.56,
               lean=(-0.5, 0.8), cheek=(0, FREE)))
    S((37, 104), (77, 104))


@letter("2")
def _2():   # the head is the 2's flat crown; the hook on the left is the side of its face
    b = (59, 62, 17, 14.5)
    S(crown(b, land(*b, (22, 104), 0, 80)), (22, 104), (78, 104))


@letter("3")
def _3():   # crown like the 2, a round lower bowl
    S(crown((58, 61, 15, 13.5), 90, **({"depth": TALLFACE} if TALLFACE else {"depth": 12.0} if CREATURE == "skel" else {})), (52, 74.5))
    S((54, 74.5), arc(54, 89.25, 21, 14.75, -88, 150))


@letter("4")
def _4():   # an open 4; the bar is a head top, ears up in the opening, eyes under it
    fx = CREATURE == "fox"
    S((30, 38), (15, 82), head((28, 82) if fx else (25, 82), (59, 82), lean=(FWD, FWD), size=0.55 if fx else 0.85, depth=11,
                               ears=0.72 if fx else 1.0), (86, 82))
    S((68, 50), (68, 104))


@letter("5")
def _5():   # the top bar is a head; the neck drops from its left ear into the bowl
    if CREATURE == "skel":       # as on the E: a dome, then a flat arm (a dome to the bar's end read as S)
        top = [(79, H)] + head((66, H), (30, H), flip=True, lean=(FWD, STEM), depth=10.5)
    else:
        top = head((76, H), (30, H), flip=True, lean=(0.8, STEM), depth={"devil": 9.5, "fox": 8.5, "dog": 8.5}.get(CREATURE))
    S(top, (28.5, 80), arc(48, 89.5, 27, 14.5, -136, 145, wobble=False))


@letter("6")
def _6():   # a creature sitting in the 6: one line from the top, round the bowl and over its head
    bowl = arc(48, 83, 25, 21, 180, -26, wobble=False)
    if CREATURE == "skel":       # as on 8 and 9: a round skull
        S(arc(56, 78, 33, 40, 262, 180), (23, 83))
        ring(48, 83, 25, 21, depth=11)
        return
    fx = CREATURE == "fox"
    S(arc(56, 78, 33, 40, 262, 180), bowl,
      head(bowl[-1], (32, 74), flip=True, lean=(1.5, -3.5), size=0.6 if fx else 0.9, depth=10.5, ears=0.95 if fx else 1.0), (24, 76.5))


@letter("7")
def _7():   # the left part of the bar is a head
    S(head((18, H), (58, H), lean=(2.6, FWD), cheek=(FREE, 0)), (80, H), (42, 104))


@letter("8")
def _8():   # the small upper ring is the head
    ring(50, 60.5, 20, 15, 48, spacing=11.5, depth=9.5 if CREATURE in ("fox", "dog") else 10.5, mini=CREATURE != "cat")
    S(arc(50, 89.75, 24, 14.25, -90, 270))


@letter("9")
def _9():   # the ring is a head; the tail runs down from its right side
    ring(46, 63, 23, 20, 48, spacing=11.5, depth=11, flare=20 if CREATURE == "dog" else 0.0)
    S((69, 62), (68, 80), arc(47, 82, 21, 22, 0, 110))


# ---------------------------------------------------------------- punctuation

def ring(cx, cy, rx, ry, a=48, **kw):
    """A closed bowl whose top is a head. The skeleton's skull takes the whole upper half (a
    dome narrower than the ring stands on it like a knob)."""
    if CREATURE == "skel":
        e = arc(cx, cy, rx, ry, -14, 194, wobble=False)
        k = {**{"spacing": 12.0}, **kw}
        x0, y0 = e[-1]
        top = [(cx + rx * 0.98 * math.cos(math.radians(t)), cy - ry * 1.04 * math.sin(math.radians(t)))
               for t in range(162, 17, -6)]
        head((cx - rx * 0.7, cy - ry * 0.68), (cx + rx * 0.7, cy - ry * 0.68), **k)   # the face only
        S(e, top, e[0])
        return e
    e = arc(cx, cy, rx, ry, -a, 180 + a)
    S(head(e[-1], e[0], **kw), e)
    return e


def ell(cx, cy, rx, ry, rot=0.0, n=28):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(cx + rx * math.cos(t) * c - ry * math.sin(t) * s, cy + rx * math.cos(t) * s + ry * math.sin(t) * c)
            for t in (2 * math.pi * k / n for k in range(n))]


def fill(pts, kind="fill"):
    """A solid shape. `mark` = one that stands for a pen line, so it grows more in Bold."""
    MARKS.append((kind, pts))


def hole(pts):
    MARKS.append(("hole", pts))


def curve(pts, n=8):
    """Smooth open curve (Catmull-Rom) through the points."""
    q = [pts[0], *pts, pts[-1]]
    out = [pts[0]]
    for p0, p1, p2, p3 in zip(q, q[1:], q[2:], q[3:]):
        for k in range(1, n + 1):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


def taper(pts, widths, flat=False):
    """Solid brush mark along a smooth curve; `widths` = half widths at the given points.
    `flat` cuts the first end off square instead of rounding it (a horn's root)."""
    line = curve(pts)
    w = [v[0] for v in curve([(x, 0) for x in widths])]
    left, right = [], []
    for i, (x, y) in enumerate(line):
        (x0, y0), (x1, y1) = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        L = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        left.append((x + nx * w[i], y + ny * w[i]))
        right.append((x - nx * w[i], y - ny * w[i]))
    fill(left + right[::-1], "mark")
    if not flat:
        fill(ell(*line[0], w[0], w[0]), "mark")
    fill(ell(*line[-1], w[-1], w[-1]), "mark")


def turned(fn, cx, cy):
    """Run a drawing function and turn everything it added by 180 degrees about (cx, cy)."""
    n, d, k = len(MARKS), len(DOTS), len(STROKES)
    fn()
    MARKS[n:] = [(kind, [(2 * cx - x, 2 * cy - y) for x, y in pts]) for kind, pts in MARKS[n:]]
    DOTS[d:] = [(2 * cx - x, 2 * cy - y, r, kind) for x, y, r, kind in DOTS[d:]]
    STROKES[k:] = [[(2 * cx - x, 2 * cy - y) for x, y in s] for s in STROKES[k:]]


def dot(x, y, s=1.0):
    """The creature's full stop, standing on y: paw print / cloven hoof / tiny skull."""
    if CREATURE == "skel":
        fill(ell(x, y - 8.2 * s, 6.8 * s, 6.0 * s))
        fill([(x - 3.9 * s, y - 5 * s), (x + 3.9 * s, y - 5 * s), (x + 3.3 * s, y), (x - 3.3 * s, y)])
        for side in (-1, 1):
            hole(ell(x + side * 2.7 * s, y - 7.4 * s, 1.75 * s, 2.0 * s))
        return
    if CREATURE == "devil":      # a cloven hoof: one solid shape, two points, a notch between
        half = curve([(0, -0.2), (4.4, 0), (6.8, 2.6), (6.6, 7.0), (4.9, 10.6), (3.4, 12.8)], 5) + [(1.5, 9.8), (0, 5.4)]
        fill([(x + k * s, y - v * s) for k, v in half] + [(x - k * s, y - v * s) for k, v in half[::-1][1:-1]])
        return                   # (split right through, it read as a low quotation mark or two dots)
    if CREATURE == "cat":        # round pad, three round toes
        fill(ell(x, y - 4.4 * s, 5.8 * s, 4.4 * s))
        toes = [(-6.0, 11.1, 2.2, 2.6, -20), (0, 13.4, 2.2, 2.7, 0), (6.0, 11.1, 2.2, 2.6, 20)]
    elif CREATURE == "fox":      # a slim print: small pad, long narrow toes close together
        fill([(x + k * s, y - v * s) for k, v in curve([(0, 8.4), (4.6, 5.0), (6.0, 0.2), (0, 0.4), (-6.0, 0.2), (-4.6, 5.0), (0, 8.4)], 5)])
        toes = [(-7.0, 9.0, 1.9, 3.1, -16), (-2.5, 13.2, 1.9, 3.4, -4), (2.5, 13.2, 1.9, 3.4, 4), (7.0, 9.0, 1.9, 3.1, 16)]
    else:                        # puppy: a big heart-shaped pad and four fat toes
        fill([(x + k * s, y - v * s) for k, v in
              curve([(0, 9), (4.0, 7.0), (6.6, 2.8), (4.2, -0.2), (0, 0.8), (-4.2, -0.2), (-6.6, 2.8), (-4.0, 7.0), (0, 9)], 5)])
        toes = [(-7.9, 9.4, 2.1, 2.6, -25), (-2.8, 13.5, 2.2, 2.8, -6), (2.8, 13.5, 2.2, 2.8, 6), (7.9, 9.4, 2.1, 2.6, 25)]
    for k, v, rx, ry, rot in toes:
        fill(ell(x + k * s, y - v * s, rx * s, ry * s, rot))


def tail_mark(x, y):
    """Comma / closing quote, head centred on (x, y): heavy end up, tail down to the left."""
    if CREATURE == "devil":      # a horn: broad flat root, sharp tip
        taper([(x + 0.4, y - 5.6), (x + 2.4, y + 1), (x + 0.6, y + 8), (x - 5.0, y + 13.5)], [5.0, 4.6, 3.0, 0.5], flat=True)
    elif CREATURE == "skel":     # a tiny skull trailing a little spine
        fill(ell(x, y, 5.8, 5.4))
        for side in (-1, 1):
            hole(ell(x + side * 2.4, y + 0.6, 1.5, 1.8))
        taper([(x + 3.2, y + 2), (x + 3.0, y + 8), (x - 4.6, y + 15.5)], [2.8, 3.0, 1.0])
    elif CREATURE == "fox":      # a bushy tail running to a point (a cut-out tip made it a bean)
        taper([(x, y - 0.6), (x + 2.0, y + 4), (x + 0.2, y + 9), (x - 6.0, y + 14.5)], [5.3, 4.6, 3.2, 0.6])
    elif CREATURE == "dog":      # a short thick tail
        taper([(x, y), (x + 2.4, y + 5), (x + 0.6, y + 10.5), (x - 4.4, y + 15)], [5.0, 4.4, 3.4, 1.7])
    else:                        # a thin cat tail, its tip curled out
        taper([(x, y), (x + 2.4, y + 4), (x + 0.4, y + 9.5), (x - 4.6, y + 12.4), (x - 7.8, y + 11.0)], [4.9, 3.4, 2.5, 1.9, 1.2])


def bone(p0, p1, knob=3.0, spread=2.7, far=1.0):
    """A pen stroke with two knobs at each end (`far` scales those at p1)."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    S(p0, p1)
    for (x, y), k in ((p0, 1.0), (p1, far)):
        for side in (-1, 1):
            DOTS.append((x - uy * side * spread * k, y + ux * side * spread * k, knob * k, "knob"))


def spine(x0, x1, y, n):
    """A pen stroke with n vertebrae swelling on it (separate blocks read as a dotted line)."""
    S((x0, y), (x1, y))
    step = (x1 - x0) / n
    for i in range(n):
        c = x0 + (i + 0.5) * step
        fill(ell(c, y, 4.8, 5.9 if HEAVY else 4.8), "mark")


def straight_quote(x):
    if CREATURE == "skel":
        bone((x, 41), (x, 55), 2.8, 2.6, far=0.64)
    elif CREATURE == "dog":      # a hanging ear
        taper([(x, 41), (x, 47), (x, 54.5)], [4.1, 3.6, 2.4])
    else:                        # a pointed ear / claw / horn, point down
        taper([(x, 41), (x, 48), (x, 57)], [3.9, 2.8, 0.9])


@letter(".")
def _period():
    dot(50, 104)


@letter(",")
def _comma():
    tail_mark(50, 99)


@letter(":")
def _colon():
    dot(50, 74); dot(50, 104)


@letter(";")
def _semicolon():
    dot(50, 74); tail_mark(50, 99)


@letter("…")
def _ellipsis():
    for x in (26, 50, 74):
        dot(x, 104)


@letter("·")
def _middot():
    dot(50, 79, 1.05)


@letter("•")
def _bullet():   # the creature's whole head as a solid silhouette
    x, y = 50, 74
    if CREATURE == "skel":
        fill(ell(x, y - 2, 12.5, 11))
        fill(curve([(x - 7, y + 5), (x - 6, y + 13), (x, y + 14), (x + 6, y + 13), (x + 7, y + 5)], 4))
        for side in (-1, 1):
            hole(ell(x + side * 5, y - 0.6, 3.2, 3.6))
        hole([(x - 1.7, y + 7.2), (x + 1.7, y + 7.2), (x, y + 4.2)])
        return
    if CREATURE == "fox":        # `top`: middle of the crown to the ear tip; `side`: the rest, smooth
        top, side = [(0, -6.5), (3.6, -7.2), (11.5, -19)], [(13.4, -5), (12.6, 1.5), (6, 8.5), (1.2, 12.6), (0, 13)]
    elif CREATURE == "dog":
        top, side = [(0, -10), (6, -9.8)], [(6, -9.8), (10.5, -11), (15, -8), (17.4, -1), (16, 6), (12.8, 5.6), (11.4, 1.5), (10, 6.6), (5.5, 11), (0, 12)]
    elif CREATURE == "devil":
        top, side = [(0, -7.6), (5, -8.6), (8, -11.5), (9, -15.5), (8.2, -20)], [(12.8, -16), (14, -10), (12, -4.4), (12, 1.5), (7.8, 8.6), (1.4, 13), (0, 13.5)]
    else:
        top, side = [(0, -8.2), (4, -8.8), (11, -15.5)], [(13, -4), (13, 1.5), (10.4, 7.4), (5.6, 10.8), (0, 11.8)]
    half = top + curve(side, 5)
    fill([(x + a, y + b) for a, b in half] + [(x - a, y + b) for a, b in half[::-1]])
    for side in (-1, 1):
        if CREATURE == "devil":  # slanted eyes
            hole([(x + side * 2.0, y + 1.6), (x + side * 7.6, y - 2.4), (x + side * 6.6, y + 2.4), (x + side * 3.4, y + 3.2)])
        else:
            hole(ell(x + side * 4.9, y - 0.2, 2.0, 2.3))
    if CREATURE == "dog":
        hole(ell(x, y + 5.8, 2.7, 2.1))


@letter("!")
def _exclam():
    if CREATURE == "skel":
        bone((50, 41), (50, 80.5), 3.8, 3.5, far=0.58)
    elif CREATURE == "fox":      # a bushy tail held up
        taper([(50.6, 38), (51, 48), (50, 62), (49.4, 82)], [1.4, 5.6, 4.0, 1.5])
    elif CREATURE == "devil":    # a horn, point down
        taper([(49, 38.5), (51.6, 52), (51, 66), (48.6, 82)], [5.0, 4.4, 3.2, 0.9], flat=True)
    else:
        taper([(50, 41), (50.6, 58), (50, 82)], [4.4, 3.4, 1.8] if CREATURE == "cat" else [5.0, 4.2, 2.8])
    dot(50, 104)


@letter("?")
def _question():   # the crown is a head, as on the 2
    b = (59, 60.5, 16, 13)
    S(crown(b, 50), curve([(62.5, 73), (55, 76.5), (52.5, 82)])[1:])
    dot(52.5, 104)


@letter("'")
def _quotesingle():
    straight_quote(50)


@letter('"')
def _quotedbl():
    d = 9 if CREATURE == "skel" else 7      # bones need air between their knobs
    straight_quote(50 - d); straight_quote(50 + d)


@letter("’")
def _quoteright():
    tail_mark(50, 43)


@letter("‘")
def _quoteleft():
    turned(lambda: tail_mark(50, 43), 50, 48)


@letter("”")
def _quotedblright():
    tail_mark(42, 43); tail_mark(58, 43)


@letter("“")
def _quotedblleft():
    turned(lambda: (tail_mark(42, 43), tail_mark(58, 43)), 50, 48)


@letter("-")
def _hyphen():
    if CREATURE == "dog":
        bone((38, 76), (62, 76), 3.5, 3.0)
    elif CREATURE == "skel":
        spine(33, 67, 76, 2)
    else:
        S((36, 76), (64, 76))


@letter("–")
def _endash():
    if CREATURE == "dog":
        bone((26, 76), (74, 76), 3.5, 3.0)
    elif CREATURE == "skel":
        spine(20, 80, 76, 3)
    else:
        S((24, 76), (76, 76))


@letter("—")
def _emdash():   # someone looking under the dash
    S((4, 74), (30, 74), head((30, 74), (70, 74), lean=(FWD, FWD), size=0.8 if CREATURE == "fox" else 1.0), (96, 74))


@letter("(")
def _parenleft():
    S(arc(76, 72, 33, 56, 224, 136, wobble=False))


@letter(")")
def _parenright():
    S(arc(24, 72, 33, 56, -44, 44, wobble=False))


@letter("/")
def _slash():
    S((70, 34), (30, 110))


@letter("+")
def _plus():
    S((50, 54), (50, 98)); S((28, 76), (72, 76))


@letter("=")
def _equal():
    S((28, 68), (72, 68)); S((28, 85), (72, 85))


@letter("*")
def _asterisk():
    for a in (-90, -18, 54, 126, 198):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        S((50, 53), (50 + 14 * c, 53 + 14 * s))
        if CREATURE == "skel":   # five little bones
            for side in (-1, 1):
                DOTS.append((50 + 14.5 * c - 2.1 * side * s, 53 + 14.5 * s + 2.1 * side * c, 2.5, "pad"))


@letter("#")
def _numbersign():
    S((42, 40), (34, 104)); S((68, 40), (60, 104))
    S((20, 61), (82, 61)); S((18, 83), (80, 83))


@letter("%")
def _percent():   # the two rings are little heads
    S((82, 38), (25, 104))
    for cx, cy in ((26, 56), (84, 90) if CREATURE == "fox" else (82, 89)):
        def P(s, k):
            return (cx + 1.16 * s, cy - 1.16 * k)
        if CREATURE == "skel":   # a skull seen from the front: round cranium, narrow jaw
            o = [(-6.5, -12.5), (-7.5, -7), (-12.5, -3), (-13.5, 4), (-9, 11.5), (0, 14), (9, 11.5), (13.5, 4), (12.5, -3), (7.5, -7), (6.5, -12.5)]
            S(curve([P(*q) for q in o]), P(*o[0]))
            dots, nose = (4.9, 2.2, 3.1), None
            MARKS.append(("poly", [P(-1.3, -2.8), P(1.3, -2.8), P(0, -5.2)]))
        elif CREATURE == "fox":  # a pointed chin
            top = head(P(-9.5, 8), P(9.5, 8), eyes=False, ears=0.8)
            S(top, curve([P(9.5, 8), P(12, 1), P(7.5, -7), P(0, -12.5), P(-7.5, -7), P(-12, 1), P(-9.5, 8)])[1:])
            dots, nose = (4.4, 0.2, 2.2), (-5.2, 2.0)
        else:
            ring(cx, cy, 15.6, 14, 45, eyes=False, size=0.8, ears=0.82 if CREATURE == "dog" else 1.0,
                 **({"hin": (0.6, 0.6)} if CREATURE == "devil" else {}))
            dots, nose = (4.8, -1.4, 2.3), (-5.2, 2.6) if CREATURE == "dog" else None
        ex, ey, er = dots
        for side in (-1, 1):
            DOTS.append((*P(side * ex, ey), er, "dot"))
            if CREATURE == "devil":
                MARKS.append(("line", [P(side * (ex + 2.4), ey + 4.8), P(side * (ex - 2.4), ey + 3.2)]))
        if nose:
            DOTS.append((*P(0, nose[0]), nose[1], "dot"))


@letter("&")
def _ampersand():   # the upper loop is a head
    hd = head((34, H), (62, H), spacing=11, depth=9.5, mini=True) if CREATURE != "skel" else curve([(34.5, 50), (40, 41), (48, 38), (56, 41), (61.5, 50)])
    if CREATURE == "skel":
        head((34, H), (62, H), spacing=11, depth=9.5, mini=True)
    S((83, 104), (36, 66), curve([(36, 66), (31.5, 58), (34, H)] if CREATURE != "skel" else [(36, 66), (32.5, 59), (34.5, 50)])[1:], hd,
      curve([hd[-1], (64.5, 58), (58, 68), (42, 76), (29, 84), (25.5, 92), (31, 101), (44, 104), (58, 101), (69, 92), (77, 77)])[1:])


@letter("@")
def _at():   # ears on the big ring, the eyes inside the small one
    cx, cy, rx, ry = 50, 76, 37, 31
    face(lambda s, k: (s, 74.5 - k), 47.3 if HEAVY and CREATURE == "devil" else 48.5, 0, 11, 32, mini=True)
    S(head(*(arc(cx, cy, rx, ry, a, a + 1, wobble=False)[0] for a in (242, 298)), eyes=False) if CREATURE != "skel"
      else arc(cx, cy, rx, ry, 242, 298, wobble=False), arc(cx, cy, rx, ry, -62, 6, wobble=False),
      curve([(86.6, 79.2), (84, 90), (75, 94.5), (67.5, 90), (65.5, 80), (65.5, 63)])[1:])
    S(arc(49, 77, 15.5, 14.5, -20, -340))
    S(arc(cx, cy, rx, ry, 60, 242, wobble=False))


@letter("$")
def _dollar():   # an S whose top is a head; the bar shows above and below
    if CREATURE == "skel":       # one round top, as on the 2
        top = curve([(75, 58), (72, 47), (63, 40), (52, 38), (40, 40.5), (28.5, 48), (24, 60)])
        head((70, H), (34, H), flip=True, depth=11, mini=True)
        S(top, arc(40, 60, 16, 13, 180, 110), arc(52, 88.5, 23, 15.5, -80, 155))
    else:
        S((74, 57), head((70, H), (34, H), flip=True, lean=(0.8, FWD), depth=9.5, mini=True), arc(40, 60, 16, 13, -110, -250),
          arc(52, 88.5, 23, 15.5, -80, 155))
    S((52, {"skel": 29, "fox": 23.5, "devil": 29.5}.get(CREATURE, 33)), (52, 38 if CREATURE == "skel" else 46)); S((52, 104), (52, 115))


@letter("£")
def _sterling():   # the hook is a head
    S((74, 60), head((72, H), (38, H), flip=True, lean=(0.8, STEM), depth=TALLFACE or 11, spacing=FOLDSP,
                     eye_t=0.43 if CREATURE == "fox" else 0.5),
      curve([(38, H), (38.5, 66), (39, 82), (34, 96), (24, 104)])[1:], (80, 104))
    S((22, 80), (57, 80))


@letter("€")
def _euro():   # the C with its tilted head, and two bars
    a = arc(58, 73, 29, 31, 58, 245)
    S(a, head(a[-1], (86, 51), lean=(1.5, 1.0), cheek=(0, FREE)))
    S((13, 68), (42, 68)); S((13, 81), (46, 81))


# ---------------------------------------------------------------- sheet

def svg(chars, cols=9):
    ink = "#222120"
    out = []
    for i, ch in enumerate(chars):
        strokes, dots = build(ch)
        parts = [f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in s)}"/>' for s in strokes]
        for d in dots:
            if len(d) == 2:
                kind, pts = d
                pp = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
                parts.append(f'<polygon points="{pp}" fill="{ink if kind != "hole" else "#dfe1e1"}" stroke="none"/>'
                             if kind in ("fill", "mark", "hole") else
                             f'<polygon points="{pp}" fill="{ink}" stroke-width="1.2"/>' if kind == "poly" else
                             f'<polyline points="{pp}" stroke-width="{EYE * 1.45:.2f}"/>' if kind == "eye" else
                             f'<polyline points="{pp}" stroke-width="2.2"/>')
                continue
            x, y, r, kind = d
            parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" stroke="none" fill="{ink}"/>' if kind in ("dot", "pad", "knob") else
                         f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r - 1.3:.2f}" stroke-width="2.6"/>')
        out.append(f'<g transform="translate({10 + (i % cols) * 110},{(i // cols) * 110})">{"".join(parts)}</g>')
    w = 20 + min(cols, len(chars)) * 110
    h = ((len(chars) + cols - 1) // cols) * 110 + 20
    grid = ("" if "--no-grid" in FLAGS else
            f'<defs><pattern id="g" x="5" y="2" width="110" height="110" patternUnits="userSpaceOnUse">'
            f'<path d="M110,0 L0,0 0,110 M55,0 L55,110 M0,55 L110,55" fill="none" stroke="#9aa1a6" stroke-width="0.6" opacity="0.55"/>'
            f'<path d="M110,0 L0,0 0,110" fill="none" stroke="#8c9398" stroke-width="1"/></pattern></defs>'
            f'<rect x="0" y="12" width="{w}" height="{h}" fill="url(#g)"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 12 {w} {h}" width="{w * 1.5:.0f}" height="{h * 1.5:.0f}">'
            f'<rect x="0" y="12" width="{w}" height="{h}" fill="#dfe1e1"/>{grid}'
            f'<g fill="none" stroke="{ink}" stroke-width="{PEN}" stroke-linecap="round" stroke-linejoin="round">{"".join(out)}</g></svg>')


if __name__ == "__main__":
    print(svg(ARGS[1] if len(ARGS) > 1 else "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
