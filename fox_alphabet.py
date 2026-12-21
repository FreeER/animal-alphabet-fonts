#!/usr/bin/env python3
"""Fox alphabet: each capital letter doubles as a fox.

The glyph geometry lives here once and feeds both outputs:
  python3 fox_alphabet.py [--mono] [--extras] [--cat] > sheet.svg   # specimen sheet (extras = digits +
                                                                    # punctuation; --cat = the cat version)
  .venv/bin/python build_font.py                 # FoxAlphabet-Ink.ttf (see that file)

Coordinates are in a 100-unit cell: cap height runs from y=35 down to the
baseline at y=105, ears reach up to y~10. Every element is recorded as
(layer, svg_path_d, affine_transform) with layers:
  ink      pen line, 3.2 wide
  thin     fine pen line, 1.8 wide (snout)
  inkfill  solid ink shapes (ear tips, eyes, nose)
  dot      pen dot (round-capped zero-length stroke, 1.5x the line)
  cut      removed from the ink after everything else (white tips of solid tails, bullet eyes)
  mark     solid ink that belongs to the strokes, not the face (solid punctuation tails,
           the bullet head): in colour fonts it follows the stroke colour (light on dark)
  bean     solid ink that the cat's colour version paints pink (paws, cat nose)
  fur      colour fill under the ink (heads, face patches, tails)
  ear      colour fill of the outer ears (own role so coats like Siamese can darken them)
  shade, sock, iris   detailed emoji animals: darker fur, legs/points, eye colour
  light    colour fill under the ink (muzzles, cheeks, tail tips)
  pink     colour fill under the ink (cat inner ears, emoji blush/tongues)
  dstroke  emoji feature lines (eyes, mouths, brows): pen line in the face-detail colour
  red, blue, yellow, green   emoji colour fills (hearts, tears, sparkles, ticks)
  redpen   a pen line that is red in the colour fonts (💯), ink in the one-colour fonts
"""
import html
import math
import sys

from fontTools.misc.transform import Identity, Transform

INK = "#1d1b19"
PAPER = "#eef1f3"
# Coats: the colour roles of each colourway (colour sheets + colour font palettes).
#   fur    face, head, tail      light  muzzle, cheeks, tail tip
#   ear    outer ears            detail eyes, nose (fox), ear tips, whiskers, tip outlines
#   pink   cat inner ears        bean   paws, cat nose
# Detail must contrast with fur AND light (it sits on both), so dark coats get a
# darker muzzle and light details (the black cat's golden eyes).
_PINK, _BEAN = "#f2a0b3", "#e2607f"   # beans deeper than ears: light pink paws read poorly on light pages
COATS = {
    "fox": {
        "Red": dict(fur="#e9772e", light="#fff6ea", ear="#e9772e", detail=INK, pink=_PINK, bean=INK,
                    shade="#c95e1f", sock="#5b3a28"),
        "Arctic": dict(fur="#d3deea", light="#ffffff", ear="#b9c6d6", detail=INK, pink=_PINK, bean="#3b3f46",
                       shade="#b4c3d4", sock="#9fb0c4"),
        "Silver": dict(fur="#757984", light="#e9ecf0", ear="#40434b", detail=INK, pink=_PINK, bean=INK,
                       shade="#5d616b", sock="#3f4148"),
        "Fennec": dict(fur="#e6c28c", light="#fff7ea", ear="#d9a873", detail=INK, pink=_PINK, bean=INK,
                       shade="#cfa26a", sock="#c9955f"),
    },
    "cat": {
        "Grey tabby": dict(fur="#a9a8b6", light="#ffffff", ear="#a9a8b6", detail=INK, pink=_PINK, bean=_BEAN,
                           shade="#807f8e", sock="#a9a8b6"),
        "Ginger": dict(fur="#f0a04b", light="#fff6ea", ear="#f0a04b", detail=INK, pink=_PINK, bean=_BEAN,
                       shade="#cf7f2e", sock="#f0a04b"),
        "Black": dict(fur="#3a3940", light="#5c5b63", ear="#3a3940", detail="#f2c94c", pink=_PINK, bean=_BEAN,
                      shade="#2a2930", sock="#3a3940"),
        "Siamese": dict(fur="#f1e2c8", light="#fffaf0", ear="#5a4032", detail=INK, pink=_PINK, bean=_BEAN,
                        shade="#e3cfae", sock="#5a4032"),
    },
}
COATS["dog"] = {   # puppies: ears are the floppy flaps (own role), sock = legs (Beagle: white socks)
    "Golden": dict(fur="#e3a857", light="#fff4e0", ear="#c98a3c", detail=INK, pink=_PINK, bean=INK,
                   shade="#c98f45", sock="#e3a857"),
    "Beagle": dict(fur="#c98a45", light="#ffffff", ear="#5a3b28", detail=INK, pink=_PINK, bean=INK,
                   shade="#a86f33", sock="#ffffff"),
    "Chocolate": dict(fur="#7b4b2a", light="#b58a62", ear="#5e3820", detail=INK, pink=_PINK, bean=INK,
                      shade="#633b20", sock="#7b4b2a"),
    "Black": dict(fur="#2f2b2b", light="#5a5452", ear="#242020", detail="#e8d9b0", pink=_PINK, bean=INK,
                  shade="#221f1f", sock="#2f2b2b"),
}
COATS["devil"] = {   # little devils: ear = horns, sock = hooves/lower legs, light = fangs, belly, cheeks
    "Red": dict(fur="#d6402f", light="#ffe1d6", ear="#3b2626", detail=INK, pink=_PINK, bean=INK,
                shade="#b02f22", sock="#3b2626"),
    "Imp": dict(fur="#8a55c9", light="#efe4fa", ear="#2f2440", detail=INK, pink=_PINK, bean=INK,
                shade="#6f3fae", sock="#2f2440"),
    "Shadow": dict(fur="#2e2a33", light="#d9d2de", ear="#8e2323", detail="#ff6a3d", pink=_PINK, bean=INK,
                   shade="#201d24", sock="#8e2323"),
    "Frost": dict(fur="#5b8fd6", light="#eef5ff", ear="#1f2f4a", detail=INK, pink=_PINK, bean=INK,
                  shade="#4475bd", sock="#1f2f4a"),
}
COATS["skel"] = {   # skeletons: fur = bone, detail = eye sockets / nose / teeth, ear = bone, sock = paws
    "Bone": dict(fur="#f2ead8", light="#ffffff", ear="#f2ead8", detail=INK, pink=_PINK, bean=INK,
                 shade="#d8ccb2", sock="#e6dcc5"),
    "Glow": dict(fur="#d4f5a6", light="#f4ffe6", ear="#d4f5a6", detail="#1d2a19", pink=_PINK, bean=INK,
                 shade="#a9dc78", sock="#c3ee8c"),
    "Midnight": dict(fur="#3d3c45", light="#5f5e68", ear="#3d3c45", detail="#8fe3ff", pink=_PINK, bean=INK,
                     shade="#2c2b33", sock="#34333b"),
    "Sugar": dict(fur="#ffe1ee", light="#fff7fb", ear="#ffc2dc", detail="#5b2a86", pink=_PINK, bean=INK,
                  shade="#f7bfd7", sock="#ffd3e6"),
}
DEFAULT_COAT = {"fox": "Red", "cat": "Grey tabby", "dog": "Golden", "devil": "Red", "skel": "Bone"}
# "Mixed": every letter gets one of these coats by its slot (a mixed litter).
MIXED = {"fox": ["Red", "Arctic", "Silver", "Fennec"], "cat": ["Ginger", "Grey tabby", "Black", "Siamese"],
         "dog": ["Golden", "Beagle", "Chocolate", "Black"], "devil": ["Red", "Imp", "Shadow", "Frost"],
         "skel": ["Bone", "Glow", "Midnight", "Sugar"]}
SLOTS = 4
PALETTES = {a: COATS[a][DEFAULT_COAT[a]] for a in COATS}


def coat_slot(ch):
    """Which of the SLOTS coat slots a character (or combined-emoji key) uses; neighbouring letters differ."""
    return (ord(ch[0]) * 5 + 3) % SLOTS
INK_WIDTH = 3.2
THIN_WIDTH = 1.8
DOT_WIDTH = 4.8
DSTROKE_WIDTH = 3.6   # emoji eyes/mouths: a pen line in the face-detail colour (bold enough for ~20 px)

ELEMS = []
# Painter mode (set by a glyph while drawing): later shapes cover earlier ones, fills
# hide the lines behind them. Off by default: letters stack colour roles in the fixed
# LAYER_ORDER. The detailed emoji animals need it (a paw in front of the white chest).
PAINTER = [False]
EAR_BASE = []   # y of each ear's base drawn so far in this glyph (faces colour up to it)


def add(layer, d, tf=Identity):
    ELEMS.append((layer, d, tf))


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def ellipse_d(cx, cy, rx, ry):
    return (f"M{f(cx - rx)},{f(cy)} A{f(rx)},{f(ry)} 0 1,0 {f(cx + rx)},{f(cy)} "
            f"A{f(rx)},{f(ry)} 0 1,0 {f(cx - rx)},{f(cy)} Z")


def rotate_about(deg, x, y):
    return Transform().translate(x, y).rotate(math.radians(deg)).translate(-x, -y)


CAT_EAR = 0.68   # cat ears: apex pulled toward the base midpoint (shorter, wider-looking ears)
CHIN = {"fox": 0.72, "cat": 0.62, "dog": 0.66, "devil": 0.72, "skel": 0.62}   # head outline: chin depth below the ear line, × head width


def _dog_ear(o, apex, i, anchor):
    """Puppy ear: a low rounded dome on the head line (returned as the stroke segment) and a
    floppy flap hanging outward over the side (ear colour, own outline)."""
    (ox, oy), (ax, ay), (ix, iy) = o, apex, i
    if anchor == "i" or (anchor == "mid" and abs(ix - ax) < abs(ox - ax)):
        (ox, oy), (ix, iy), swapped = (ix, iy), (ox, oy), True     # make (ox, oy) the outer base
    else:
        swapped = False
    span, height = abs(ix - ox), abs(ay - min(oy, iy))
    hd = max(3.0, 0.3 * height)
    out = 1 if ox > ix else -1
    dome = (f"M{f(ox)},{f(oy)} C{f(ox)},{f(oy - 1.3 * hd)} {f(ix)},{f(iy - 1.3 * hd)} {f(ix)},{f(iy)} Z")
    add("fur", dome)
    tx, ty = ox + out * 0.32 * span, max(oy, iy) + 0.55 * height          # tip of the flap
    px, py = ox + (ix - ox) * 0.3, min(oy, iy) - 0.9 * hd                  # where it folds over the dome
    flap = (f"M{f(px)},{f(py)} C{f(px + out * 0.45 * span)},{f(py - 0.15 * height)} {f(tx + out * 0.12 * span)},{f(ty - 0.45 * height)} "
            f"{f(tx)},{f(ty)} C{f(tx - out * 0.2 * span)},{f(ty + 0.06 * height)} {f(ox - out * 0.12 * span)},{f(oy + 0.25 * height)} "
            f"{f(ox - out * 0.05 * span)},{f(oy)} C{f(ox - out * 0.02 * span)},{f(oy - 0.6 * hd)} {f(px - out * 0.1 * span)},{f(py + 0.2 * hd)} {f(px)},{f(py)} Z")
    add("ear", flap)
    add("ink", flap)
    a, b = ((ix, iy), (ox, oy)) if swapped else ((ox, oy), (ix, iy))
    return f" C{f(a[0])},{f(a[1] - 1.3 * hd)} {f(b[0])},{f(b[1] - 1.3 * hd)} {f(b[0])},{f(b[1])}"


HORN = 0.8   # devil horns: height vs the ear they replace


def _devil_horn(o, apex, i, anchor):
    """Devil horn on the head line: a curved crescent standing on part of the ear's base,
    at the stem side (anchor) or the side the ear leans to, bowing outward with the tip
    curling back in. Horn colour = the "ear" role. Returns the outline segment."""
    (ox, oy), (ax, ay), (ix, iy) = o, apex, i
    near_o = anchor == "o" or (anchor == "mid" and abs(ox - ax) <= abs(ix - ax))
    (nx, ny), (fx, fy) = ((ox, oy), (ix, iy)) if near_o else ((ix, iy), (ox, oy))
    span = math.hypot(fx - nx, fy - ny)
    out = 1 if nx > fx else -1
    h = HORN * abs(ay - (oy + iy) / 2)
    bx, by = nx + (fx - nx) * 0.6, ny + (fy - ny) * 0.6
    tx, ty = nx + out * 0.1 * span, min(ny, by) - h
    c1, c2 = (nx + out * 0.26 * span, ny - 0.45 * h), (tx + out * 0.14 * span, ty + 0.3 * h)
    c3, c4 = (tx - out * 0.02 * span, ty + 0.38 * h), (bx + out * 0.14 * span, by - 0.4 * h)
    P = lambda q: f"{f(q[0])},{f(q[1])}"
    add("ear", f"M{P((nx, ny))} C{P(c1)} {P(c2)} {P((tx, ty))} C{P(c3)} {P(c4)} {P((bx, by))} Z")
    if near_o:
        return f" C{P(c1)} {P(c2)} {P((tx, ty))} C{P(c3)} {P(c4)} {P((bx, by))} L{P((ix, iy))}"
    return f" L{P((bx, by))} C{P(c4)} {P(c3)} {P((tx, ty))} C{P(c2)} {P(c1)} {P((nx, ny))}"


def ear(o, apex, i, anchor="mid"):
    """Ear (first base point, apex, second base point, in path order); returns the path segment.

    Fox: tall with a black tip. Cat: shorter, no tip. anchor="o"/"i": the cat ear
    shrinks toward that base point (the one where a stem continues: M U V X Y A H 1 4),
    so the stem's edge stays straight instead of bending in.
    """
    (ox, oy), (ax, ay), (ix, iy) = o, apex, i
    EAR_BASE.append(min(oy, iy))   # the higher base: face colour reaches up to it, no page gap
    if OPTS["animal"] == "dog":
        return _dog_ear(o, apex, i, anchor)
    if OPTS["animal"] == "devil":
        return _devil_horn(o, apex, i, anchor)
    if OPTS["animal"] == "skel":   # a human skull has no ears: the edge stays flat
        return f" L{f(ix)},{f(iy)}"
    if OPTS["animal"] == "cat":
        mx, my = {"o": (ox, oy), "i": (ix, iy)}.get(anchor, ((ox + ix) / 2, (oy + iy) / 2))
        ax, ay = mx + (ax - mx) * CAT_EAR, my + (ay - my) * CAT_EAR
        add("ear", f"M{f(ox)},{f(oy)} L{f(ax)},{f(ay)} L{f(ix)},{f(iy)} Z")
        gx, gy = (ox + ax + ix) / 3, (oy + ay + iy) / 3   # pink inner ear: the ear shrunk to its centre
        inner = [(gx + (px - gx) * 0.5, gy + (py - gy) * 0.5 + 0.08 * abs(oy - ay)) for px, py in ((ox, oy), (ax, ay), (ix, iy))]
        add("pink", "M" + " L".join(f"{f(px)},{f(py)}" for px, py in inner) + " Z")
        return f" L{f(ax)},{f(ay)} L{f(ix)},{f(iy)}"
    add("ear", f"M{f(ox)},{f(oy)} L{f(ax)},{f(ay)} L{f(ix)},{f(iy)} Z")
    edge = max(math.hypot(ax - ox, ay - oy), math.hypot(ax - ix, ay - iy))
    t = min(0.38, 9.5 / edge)   # big ears (M U V Y) got heavy black wedges
    p1 = (ax + (ox - ax) * t, ay + (oy - ay) * t)
    p2 = (ax + (ix - ax) * t, ay + (iy - ay) * t)
    add("inkfill", f"M{f(p1[0])},{f(p1[1])} L{f(ax)},{f(ay)} L{f(p2[0])},{f(p2[1])} Z")
    return f" L{f(ax)},{f(ay)} L{f(ix)},{f(iy)}"


def ears(xa, xb, y, h=20):
    """Two pointy ears along a horizontal edge from xa to xb (either direction)."""
    h *= 1.15
    w = xb - xa
    a1, p1, b1 = xa, xa + 0.06 * w, xa + 0.40 * w
    b2, p2, a2 = xb - 0.40 * w, xb - 0.06 * w, xb
    s = ear((a1, y), (p1, y - h), (b1, y))
    s += f" L{f(b2)},{f(y)}"
    s += ear((b2, y), (p2, y - h), (a2, y))
    return s


# Drawing options that optical-size styles change (set by build_font.py per style).
#   eyes:       "almond" (slanted, display) or "dots" (round, survive small sizes)
#   snout:      draw the thin snout lines (they vanish below ~30 px)
#   face_scale: enlarge faces around their centre
#   tail_scale: shrink/grow the letters' tails (not punctuation)
#   alternates: "text" swaps in TEXT_GLYPHS, simpler letters that small sizes need
#   detail:     detailed gesture animals (display cuts); simple ones at text sizes
#   punct_scale: paws and solid punctuation tails grow at text sizes (specks at 16 px otherwise)
#   animal:     "fox", "cat", "dog" (the puppy), "devil" or "skel" (a human-ish skeleton: no ears): ears, head shape, face, tails; letter skeletons are shared
DEFAULT_OPTS = {"eyes": "almond", "snout": True, "face_scale": 1.0, "tail_scale": 1.0, "alternates": None, "detail": True, "punct_scale": 1.0,
                "animal": "fox"}
OPTS = dict(DEFAULT_OPTS)


def face(cx, cy, s=12, whisk=1.05):
    """Fox face: up-slanted almond eyes and a long narrow snout ending in a nose."""
    s *= OPTS["face_scale"]
    if OPTS["animal"] == "cat":
        return cat_face(cx, cy, s, whisk)
    if OPTS["animal"] == "dog":
        return dog_face(cx, cy, s)
    if OPTS["animal"] == "devil":
        return devil_face(cx, cy, s)
    if OPTS["animal"] == "skel":
        return skull_face(cx, cy, s)
    ex, ey = 0.42 * s, -0.08 * s
    ny = cy + 0.62 * s
    # Colour only: orange face reaching up to the ears and narrowing to the snout,
    # with white cheeks and muzzle.
    top, w = fur_top(cy, s), 0.9 * s
    add("fur", f"M{f(cx - w)},{f(top)} L{f(cx + w)},{f(top)} C{f(cx + w)},{f(cy + 0.12 * s)} {f(cx + 0.3 * s)},{f(cy + 0.6 * s)} "
               f"{f(cx)},{f(cy + 0.9 * s)} C{f(cx - 0.3 * s)},{f(cy + 0.6 * s)} {f(cx - w)},{f(cy + 0.12 * s)} {f(cx - w)},{f(top)} Z")
    add("light", f"M{f(cx - 0.78 * s)},{f(cy + 0.02 * s)} Q{f(cx - 0.4 * s)},{f(cy + 0.2 * s)} {f(cx)},{f(cy + 0.14 * s)} "
                 f"Q{f(cx + 0.4 * s)},{f(cy + 0.2 * s)} {f(cx + 0.78 * s)},{f(cy + 0.02 * s)} "
                 f"C{f(cx + 0.6 * s)},{f(cy + 0.45 * s)} {f(cx + 0.25 * s)},{f(cy + 0.65 * s)} {f(cx)},{f(cy + 0.9 * s)} "
                 f"C{f(cx - 0.25 * s)},{f(cy + 0.65 * s)} {f(cx - 0.6 * s)},{f(cy + 0.45 * s)} {f(cx - 0.78 * s)},{f(cy + 0.02 * s)} Z")
    if OPTS["eyes"] == "dots":
        for sign in (-1, 1):
            add("inkfill", ellipse_d(cx + sign * ex, cy + ey, 0.15 * s, 0.15 * s))
        add("inkfill", ellipse_d(cx, ny - 0.06 * s, 0.15 * s, 0.12 * s))
    else:
        for sign in (-1, 1):
            x, y = cx + sign * ex, cy + ey
            add("inkfill", ellipse_d(x, y, 0.22 * s, 0.1 * s), rotate_about(-sign * 24, x, y))
        add("inkfill", ellipse_d(cx, ny, 0.12 * s, 0.085 * s))
    if OPTS["snout"]:
        add("thin", f"M{f(cx - 0.2 * s)},{f(cy + 0.1 * s)} L{f(cx - 0.07 * s)},{f(ny - 0.04 * s)} "
                    f"M{f(cx + 0.2 * s)},{f(cy + 0.1 * s)} L{f(cx + 0.07 * s)},{f(ny - 0.04 * s)}")


def fur_top(cy, s):
    """Top edge of a face's colour patch: the nearest ear base above the face, if close enough
    to belong to this face, else a little above the eyes."""
    near = [y for y in EAR_BASE if cy - 2.2 * s <= y <= cy - 0.5 * s]
    return max(near) if near else cy - 0.75 * s


def skull_face(cx, cy, s, outline=True):
    """Skull face: big dark eye sockets, an upside-down heart nose hole, a row of teeth.
    Inside a letter it brings its own little skull outline (a head draws its own)."""
    if outline:
        d, _ = fox_head_d(cx, cy - 0.12 * s, 1.6 * s)
        add("fur", d)
        add("thin", d)
    big = OPTS["eyes"] != "dots"
    for sign in (-1, 1):
        rx, ry = (0.25 * s, 0.29 * s) if big else (0.23 * s, 0.23 * s)
        add("inkfill", ellipse_d(cx + sign * 0.38 * s, cy - 0.02 * s, rx, ry), rotate_about(sign * 12, cx + sign * 0.38 * s, cy))
    ny = cy + 0.3 * s
    add("inkfill", f"M{f(cx)},{f(ny + 0.1 * s)} L{f(cx - 0.11 * s)},{f(ny - 0.04 * s)} Q{f(cx - 0.1 * s)},{f(ny - 0.11 * s)} {f(cx)},{f(ny - 0.06 * s)} "
                   f"Q{f(cx + 0.1 * s)},{f(ny - 0.11 * s)} {f(cx + 0.11 * s)},{f(ny - 0.04 * s)} Z")
    if OPTS["snout"]:
        ty = cy + 0.55 * s
        add("thin", f"M{f(cx - 0.3 * s)},{f(ty)} L{f(cx + 0.3 * s)},{f(ty)} " +
            " ".join(f"M{f(cx + k * 0.15 * s)},{f(ty - 0.09 * s)} L{f(cx + k * 0.15 * s)},{f(ty + 0.09 * s)}" for k in (-1, 0, 1)))


def devil_face(cx, cy, s):
    """Devil face: narrowed eyes slanting down to the middle, sly brows, a wide grin with a fang."""
    top, w = fur_top(cy, s), 0.9 * s
    add("fur", f"M{f(cx - w)},{f(top)} L{f(cx + w)},{f(top)} C{f(cx + w)},{f(cy + 0.2 * s)} {f(cx + 0.35 * s)},{f(cy + 0.7 * s)} "
               f"{f(cx)},{f(cy + 0.95 * s)} C{f(cx - 0.35 * s)},{f(cy + 0.7 * s)} {f(cx - w)},{f(cy + 0.2 * s)} {f(cx - w)},{f(top)} Z")
    ex, ey = 0.4 * s, -0.06 * s
    for sign in (-1, 1):
        x, y = cx + sign * ex, cy + ey
        if OPTS["eyes"] == "dots":
            add("inkfill", ellipse_d(x, y, 0.16 * s, 0.14 * s))
        else:   # half-closed: flat lid on top, round below, lid sloping down to the middle
            add("inkfill", f"M{f(x - 0.24 * s)},{f(y - 0.05 * s)} L{f(x + 0.24 * s)},{f(y - 0.05 * s)} "
                           f"Q{f(x + 0.22 * s)},{f(y + 0.17 * s)} {f(x)},{f(y + 0.17 * s)} "
                           f"Q{f(x - 0.22 * s)},{f(y + 0.17 * s)} {f(x - 0.24 * s)},{f(y - 0.05 * s)} Z",
                rotate_about(-sign * 20, x, y))
    gy, gw = cy + 0.4 * s, 0.46 * s                       # grin: a crescent, corners up
    t = 0.2 if OPTS["eyes"] == "dots" else 0.13
    add("inkfill", f"M{f(cx - gw)},{f(gy)} Q{f(cx)},{f(gy + 0.42 * s)} {f(cx + gw)},{f(gy)} "
                   f"Q{f(cx)},{f(gy + (0.42 + 2 * t) * s)} {f(cx - gw)},{f(gy)} Z")
    if OPTS["snout"]:
        for sign in (-1, 1):                              # brows, low at the middle
            add("thin", f"M{f(cx + sign * 0.14 * s)},{f(cy - 0.2 * s)} L{f(cx + sign * 0.66 * s)},{f(cy - 0.36 * s)}")
        fx, fy = cx + 0.2 * s, gy + 0.19 * s              # one fang
        fang = f"M{f(fx - 0.08 * s)},{f(fy - 0.01 * s)} L{f(fx + 0.09 * s)},{f(fy - 0.03 * s)} L{f(fx + 0.02 * s)},{f(fy + 0.17 * s)} Z"
        add("light", fang)
        add("thin", fang)


def dog_face(cx, cy, s):
    """Puppy face: round eyes, a big black nose on a wide muzzle, a little smile."""
    ex, ey = 0.42 * s, -0.12 * s
    top, w = fur_top(cy, s), 0.9 * s
    add("fur", f"M{f(cx - w)},{f(top)} L{f(cx + w)},{f(top)} C{f(cx + 1.0 * s)},{f(cy + 0.35 * s)} {f(cx + 0.65 * s)},{f(cy + 0.85 * s)} "
               f"{f(cx)},{f(cy + 0.85 * s)} C{f(cx - 0.65 * s)},{f(cy + 0.85 * s)} {f(cx - 1.0 * s)},{f(cy + 0.35 * s)} {f(cx - w)},{f(top)} Z")
    add("light", ellipse_d(cx, cy + 0.44 * s, 0.52 * s, 0.34 * s))                # muzzle
    for sign in (-1, 1):
        rx, ry = (0.15 * s, 0.15 * s) if OPTS["eyes"] == "dots" else (0.13 * s, 0.16 * s)
        add("inkfill", ellipse_d(cx + sign * ex, cy + ey, rx, ry))
    ny = cy + 0.3 * s
    add("inkfill", f"M{f(cx - 0.2 * s)},{f(ny - 0.07 * s)} C{f(cx - 0.2 * s)},{f(ny - 0.16 * s)} {f(cx + 0.2 * s)},{f(ny - 0.16 * s)} "
                   f"{f(cx + 0.2 * s)},{f(ny - 0.07 * s)} C{f(cx + 0.2 * s)},{f(ny + 0.04 * s)} {f(cx + 0.06 * s)},{f(ny + 0.12 * s)} "
                   f"{f(cx)},{f(ny + 0.12 * s)} C{f(cx - 0.06 * s)},{f(ny + 0.12 * s)} {f(cx - 0.2 * s)},{f(ny + 0.04 * s)} "
                   f"{f(cx - 0.2 * s)},{f(ny - 0.07 * s)} Z")                     # big nose
    if OPTS["snout"]:
        my = ny + 0.14 * s
        add("thin", f"M{f(cx)},{f(my - 0.02 * s)} L{f(cx)},{f(my + 0.1 * s)} "
                    f"M{f(cx - 0.28 * s)},{f(my + 0.1 * s)} Q{f(cx - 0.14 * s)},{f(my + 0.24 * s)} {f(cx)},{f(my + 0.1 * s)} "
                    f"Q{f(cx + 0.14 * s)},{f(my + 0.24 * s)} {f(cx + 0.28 * s)},{f(my + 0.1 * s)}")


def cat_face(cx, cy, s, whisk=1.05):
    """Cat face: round eyes, small triangle nose, an ω mouth and whiskers (the thin lines
    are dropped with the snout option at text sizes, like the fox's snout)."""
    ex, ey = 0.4 * s, -0.1 * s
    # Colour only: grey face reaching up to the ears with a round chin, white muzzle.
    top, w = fur_top(cy, s), 0.86 * s
    add("fur", f"M{f(cx - w)},{f(top)} L{f(cx + w)},{f(top)} C{f(cx + 1.0 * s)},{f(cy + 0.3 * s)} {f(cx + 0.6 * s)},{f(cy + 0.8 * s)} "
               f"{f(cx)},{f(cy + 0.8 * s)} C{f(cx - 0.6 * s)},{f(cy + 0.8 * s)} {f(cx - 1.0 * s)},{f(cy + 0.3 * s)} {f(cx - w)},{f(top)} Z")
    add("light", ellipse_d(cx, cy + 0.42 * s, 0.46 * s, 0.3 * s))
    for sign in (-1, 1):
        if OPTS["eyes"] == "dots":
            add("inkfill", ellipse_d(cx + sign * ex, cy + ey, 0.15 * s, 0.15 * s))
        else:
            add("inkfill", ellipse_d(cx + sign * ex, cy + ey, 0.13 * s, 0.17 * s))
    ny = cy + 0.3 * s
    add("bean", f"M{f(cx - 0.13 * s)},{f(ny - 0.06 * s)} L{f(cx + 0.13 * s)},{f(ny - 0.06 * s)} "
                f"L{f(cx)},{f(ny + 0.1 * s)} Z")   # nose: ink, or pink in the cat's colour version
    if OPTS["snout"]:
        my = ny + 0.1 * s
        add("thin", f"M{f(cx - 0.3 * s)},{f(my + 0.08 * s)} Q{f(cx - 0.15 * s)},{f(my + 0.26 * s)} {f(cx)},{f(my)} "
                    f"Q{f(cx + 0.15 * s)},{f(my + 0.26 * s)} {f(cx + 0.3 * s)},{f(my + 0.08 * s)}")
        for sign in (-1, 1):
            add("thin", f"M{f(cx + sign * 0.5 * s)},{f(ny)} L{f(cx + sign * whisk * s)},{f(ny - 0.14 * s)} "
                        f"M{f(cx + sign * 0.5 * s)},{f(ny + 0.12 * s)} L{f(cx + sign * whisk * s)},{f(ny + 0.2 * s)}")


def head(cx, cy, w):
    """Stand-alone fox head outline (ears + V chin) with a face. Returns (path, chin point)."""
    d, chin = fox_head_d(cx, cy, w)
    add("fur", d)
    if OPTS["animal"] == "cat":   # smaller, higher face; whiskers reach past the head outline
        face(cx, cy + 0.2 * w, 0.32 * w, whisk=0.74 / 0.32)
    elif OPTS["animal"] == "skel":
        skull_face(cx, cy + 0.12 * w, 0.42 * w * OPTS["face_scale"], outline=False)
    elif OPTS["animal"] == "dog":
        face(cx, cy + 0.2 * w, 0.36 * w)
    else:
        face(cx, cy + 0.24 * w, 0.38 * w)
    return d, chin


PLUME = ("M0,0 C5,-9 14,-16 24,-19.5 L22.5,-16.5 C30,-22 39,-24 47,-23.2 L45,-20.8 C53,-21 60,-19 66,-16 "
         "C61,-10 56,-5 50,-2 L52.5,-0.2 C45,3 37,5 30,5.5 L32.5,7.6 C20,8.5 9,5 0,0 Z")
# Cat tail: one thin pen line that waves and hooks over at the end.
CAT_TAIL = "M0,0 C14,-1 22,-12 34,-18 C46,-24 60,-20 60,-10 C60,-3 53,-1 50,-6"
CAT_TAIL_END = (57, -14)   # where a solid (punctuation) cat tail gets its round "bean"
# Puppy tail: short, thick, swept up in a curve with a rounded tip (a wagging tail).
DOG_TAIL = "M0,-3 C14,-6 25,-15 29,-29 C30,-35 37,-35 37,-29 C35,-11 21,4 0,4 Z"
DOG_TAIL_END = (33.5, -31)
# Devil tail: a thin pen line rising in an S to a spade tip (SPADE points along +x).
DEVIL_TAIL = "M0,0 C14,0 26,-6 34,-14 C38,-18 41,-22 44,-26"
DEVIL_TAIL_END, DEVIL_TAIL_ANGLE = (44, -26), math.degrees(math.atan2(-4, 3))
SPADE = "M12,0 C10,-4 5,-8 1,-7.2 C-2.5,-6.5 -2.5,-2 1,0 C-2.5,2 -2.5,6.5 1,7.2 C5,8 10,4 12,0 Z"   # ♠, rounded lobes
# Devil punctuation horn (comma, curly quotes, !, dashes): thick round base at the origin,
# tapering along +x to a point at x=1 that curls a little toward +y; girth 2 (y -1..1).
HORN_MARK = "M0,-1 C0.4,-1.05 0.78,-0.7 1,0.3 C0.72,-0.05 0.4,0.55 0,1 C-0.28,0.85 -0.28,-0.85 0,-1 Z"


def horn_mark(x, y, angle, length, girth, flip=False):
    """Solid devil horn: thick end at (x, y), pointing along angle (degrees)."""
    k = OPTS["punct_scale"]
    add("mark", HORN_MARK, Transform().translate(x, y).rotate(math.radians(angle))
        .scale(length * k, (-girth if flip else girth) * k / 2))


def _skel_tail():
    """Skeleton tail: a tapering bony tail along a gentle curve, with joint lines across
    (vertebrae). Returns (outline d, joint lines d, joint gap polygons d) in tail space."""
    segs = [((0, 0), (16, -1), (30, -6), (40, -12)), ((40, -12), (48, -16), (54, -17), (58, -16))]
    pts = []
    for p0, p1, p2, p3 in segs:
        for k in range(16):
            t = k / 16
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
            dx = 3 * mt * mt * (p1[0] - p0[0]) + 6 * mt * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0])
            dy = 3 * mt * mt * (p1[1] - p0[1]) + 6 * mt * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1])
            pts.append((x, y, dx, dy))
    pts.append((58, -16, 4, 1))
    n = len(pts) - 1
    left, right, half = [], [], []
    for k, (x, y, dx, dy) in enumerate(pts):
        r = 6.0 - 4.4 * k / n
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        left.append((x + nx * r, y + ny * r))
        right.append((x - nx * r, y - ny * r))
        half.append((x, y, nx, ny, r))
    tip = (62, -15.5)
    d = "M" + " L".join(f"{f(a)},{f(b)}" for a, b in left + [tip] + right[::-1]) + " Z"
    joints, gaps = [], []
    for k in range(5, n - 2, 5):
        x, y, nx, ny, r = half[k]
        r *= 0.92
        joints.append(f"M{f(x + nx * r)},{f(y + ny * r)} L{f(x - nx * r)},{f(y - ny * r)}")
        tx, ty = -ny * 0.7, nx * 0.7
        gaps.append(f"M{f(x + nx * r * 1.2 + tx)},{f(y + ny * r * 1.2 + ty)} L{f(x - nx * r * 1.2 + tx)},{f(y - ny * r * 1.2 + ty)} "
                    f"L{f(x - nx * r * 1.2 - tx)},{f(y - ny * r * 1.2 - ty)} L{f(x + nx * r * 1.2 - tx)},{f(y + ny * r * 1.2 - ty)} Z")
    return d, " ".join(joints), " ".join(gaps)


SKEL_TAIL, SKEL_JOINTS, SKEL_GAPS = _skel_tail()


def _spade_tf(tf, k):
    return tf.translate(*DEVIL_TAIL_END).rotate(math.radians(DEVIL_TAIL_ANGLE)).scale(k)


TIP = "M48.5,-21 C55,-20.6 60.5,-18.8 66,-16 C61,-10 56,-5 50,-2 C55,-8 54.5,-15 48.5,-21 Z"


def tail(x, y, angle, s=1.0, flip=False):
    """Bushy tail growing from (x, y), pointing along `angle` degrees, curling up (or down if flip)."""
    s *= OPTS["tail_scale"]
    if OPTS["animal"] == "cat":
        tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(s * 1.05, -s if flip else s)
        add("ink", CAT_TAIL, tf)
        return
    if OPTS["animal"] == "dog":
        tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(s * 1.15, (-s if flip else s) * 1.15)
        add("fur", DOG_TAIL, tf)
        add("ink", DOG_TAIL, tf)
        return
    if OPTS["animal"] == "skel":
        tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(s * 1.05, (-s if flip else s) * 1.1)
        add("fur", SKEL_TAIL, tf)
        add("ink", SKEL_TAIL, tf)
        add("thin", SKEL_JOINTS, tf)
        return
    if OPTS["animal"] == "devil":
        tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(s * 1.05, -s if flip else s)
        add("ink", DEVIL_TAIL, tf)
        sp = _spade_tf(tf, max(1.0, 0.95 / s))
        add("fur", SPADE, sp)
        add("ink", SPADE, sp)
        return
    sy = (-s if flip else s) * 1.3
    tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(s, sy)
    add("fur", PLUME, tf)
    add("ink", PLUME, tf)
    add("light", TIP, tf)
    add("ink", TIP, tf)


GLYPHS = {}


def glyph(ch):
    def deco(fn):
        GLYPHS[ch] = fn
        return fn
    return deco


@glyph("A")
def _a():
    d = "M20,105 L35,46" + ear((35, 46), (33, 16), (50, 40), "o") + ear((50, 40), (67, 16), (65, 46), "i") + " L80,105 M29,80 L71,80"
    face(50, 56, 13)
    return d


@glyph("B")
def _b():
    d = "M25,105 L25,38 L31,38" + ears(31, 63, 38, 20) + " C84,38 84,70 58,70 L25,70 M58,70 C90,70 90,105 58,105 L25,105"
    face(47, 54, 11)
    return d


@glyph("C")
def _c():
    d = "M78,56 C76,46 72,40 66,38" + ears(66, 34, 38, 19) + " C20,42 18,74 24,88 C32,106 60,108 72,98"
    face(50, 55, 11)
    tail(72, 98, -10, 0.61)          # more sideways: rising, it half-closed the C
    return d


@glyph("D")
def _d():
    d = "M25,105 L25,38 L30,38" + ears(30, 62, 38, 20) + " C92,38 92,105 52,105 L25,105 Z"
    face(48, 64, 14)
    return d


@glyph("E")
def _e():
    d = "M74,38 L70,38" + ears(70, 34, 38, 20) + " L25,38 L25,105 L64,105 M25,72 L62,72"
    face(52, 54, 10)                 # centred under the ears
    tail(64, 105, -20, 0.56)
    return d


@glyph("F")
def _f():
    d = "M25,105 L25,38 L30,38" + ears(30, 74, 38, 20) + " L80,38 M25,72 L64,72"
    face(52, 54, 10)
    tail(25, 105, 180, 0.56, flip=True)   # lying flat: rising, it made F look like a ♪
    return d


@glyph("G")
def _g():
    d = "M78,56 C76,46 72,40 66,38" + ears(66, 34, 38, 19) + " C20,42 18,74 24,88 C32,106 66,110 78,94 L78,76 L58,76"
    face(48, 58, 12)
    return d


@glyph("H")
def _h():
    # Each ear is a narrow tip on its own stem: wide ears with inner edges sloping to the
    # middle made the top an M's "V" ("Hi" read as "Mi").
    d = "M25,105 L25,40" + ear((25, 40), (25, 14), (34, 38), "o") + " M75,105 L75,40" + ear((75, 40), (75, 14), (66, 38), "o") + " M25,74 L75,74"
    face(50, 52, 13)
    return d


@glyph("I")
def _i():
    hd, chin = head(50, 40, 34)
    d = hd + f" M50,{f(chin[1])} L50,105 M32,105 L68,105"
    tail(68, 105, -40, 0.56)
    return d


@glyph("J")
def _j():
    hd, chin = head(66, 38, 32)
    d = hd + f" M66,{f(chin[1])} L66,86 C66,106 38,108 30,92"
    tail(30, 92, 235, 0.56, flip=True)
    return d


@glyph("K")
def _k():
    hd, chin = head(68, 34, 26)
    d = "M26,36 L26,105 M27,76 L80,105 M27,76 L" + f"{f(chin[0] - 3)},{f(chin[1] - 2)} " + hd
    return d


@glyph("L")
def _l():
    animal = OPTS["animal"]
    hd, chin = head(64, 105 - CHIN[animal] * 22 + 0.8, 22)   # chin rests on the bar
    d = "M28,48 L28,105 L82,105 " + hd
    tail(28, 48, -80, 0.61, flip=animal != "fox")            # cat/puppy: curl away, not a crook
    return d


@glyph("M")
def _m():
    add("fur", "M18,46 L50,50 L82,46 L82,84 C70,92 30,92 18,84 Z")   # the head fills the M
    d = "M18,105 L18,46" + ear((18, 46), (20, 12), (50, 50), "o") + ear((50, 50), (80, 12), (82, 46), "i") + " L82,105"
    face(50, 68, 15)
    return d


@glyph("N")
def _n():
    hd, chin = head(28, 34, 28)
    d = hd + f" M28,{f(chin[1])} L28,105 M30,60 L74,105 L74,46"
    tail(74, 46, -75, 0.61)
    return d


@glyph("O")
def _o():
    # No tail: the tail is what turns O into Q.
    d = "M33,44" + ears(33, 67, 44, 22) + " C84,50 84,105 50,105 C16,105 16,50 33,44 Z"
    add("fur", d)
    face(50, 70, 15)
    return d


@glyph("P")
def _p():
    d = "M25,105 L25,38 L30,38" + ears(30, 60, 38, 20) + " C86,38 86,74 54,74 L25,74"
    face(46, 56, 11)
    return d


@glyph("Q")
def _q():
    d = "M33,44" + ears(33, 67, 44, 22) + " C84,50 84,105 50,105 C16,105 16,50 33,44 Z"
    add("fur", d)
    face(50, 70, 15)
    tail(62, 96, 30, 0.66)
    return d


@glyph("R")
def _r():
    d = "M25,105 L25,38 L30,38" + ears(30, 60, 38, 20) + " C86,38 86,74 54,74 L25,74 M50,74 L80,105"
    face(46, 56, 11)
    return d


@glyph("S")
def _s():
    hd, chin = head(66, 26, 24)
    d = hd + f" M{f(chin[0])},{f(chin[1])} C48,36 24,42 26,58 C28,72 74,70 74,88 C74,106 38,108 26,96"
    tail(26, 96, 200, 0.56, flip=True)
    return d


@glyph("T")
def _t():
    hd, chin = head(50, 36, 30)
    d = hd + f" M16,44 L36,44 M64,44 L72,44 M50,{f(chin[1])} L50,105"
    tail(72, 44, -10, 0.5)
    return d


@glyph("U")
def _u():
    # Ears go through ear() (not typed-in apexes) so the cat version gets its shorter ears.
    add("fur", "M22,40 L38,36 L62,36 L78,40 L78,74 C78,110 22,110 22,74 Z")   # the head fills the U
    d = "M38,36" + ear((38, 36), (23, 12), (22, 40), "i") + " L22,74 C22,110 78,110 78,74 L78,40" + ear((78, 40), (77, 12), (62, 36), "o")
    face(50, 66, 16)
    return d


@glyph("V")
def _v():
    add("fur", "M20,40 L38,36 L62,36 L80,40 L50,105 Z")                       # the head fills the V
    d = "M38,36" + ear((38, 36), (19, 12), (20, 40), "i") + " L50,105 L80,40" + ear((80, 40), (81, 12), (62, 36), "o")
    face(50, 58, 14)
    return d


@glyph("W")
def _w():
    hd, chin = head(50, 34, 26)
    d = hd + f" M14,36 L30,105 L50,{f(chin[1] + 2)} L70,105 L86,36"
    return d


@glyph("X")
def _x():
    add("fur", "M28,38 L40,34 L60,34 L72,38 L50,66 Z")                         # head between the arms
    d = "M20,105 L72,38" + ear((72, 38), (78, 12), (60, 34), "o") + " M80,105 L28,38" + ear((28, 38), (22, 12), (40, 34), "o")
    face(50, 46, 11)                 # a little smaller: the cat's whiskers ran into the arms
    return d


@glyph("Y")
def _y():
    add("fur", "M22,38 L38,36 L62,36 L78,38 L50,70 Z")                         # the head fills the Y's cup
    d = "M38,36" + ear((38, 36), (19, 12), (22, 38), "i") + " L50,70 L78,38" + ear((78, 38), (81, 12), (62, 36), "o") + " M50,70 L50,105"
    face(50, 48, 12)
    tail(50, 105, 0, 0.5)            # sideways: rising, it swallowed the foot of the stem
    return d


@glyph("Z")
def _z():
    d = "M22,40 L28,40" + ears(28, 58, 40, 18) + " L78,40 L24,105 L66,105"
    face(43, 55, 9)
    tail(66, 105, -20, 0.56)
    return d


# ---- digits: same foxes, ears on top, tails where a stroke ends low ----

@glyph("0")
def _0():
    d = "M38,42" + ears(38, 62, 42, 18) + " C72,45 76,62 76,74 C76,96 66,105 50,105 C34,105 24,96 24,74 C24,62 28,45 38,42 Z"
    add("fur", d)
    face(50, 66, 12)
    return d


@glyph("1")
def _1():
    # Flag stroke runs into the left ear; the stem is the right side of the head.
    d = "M28,60 L46,44" + ear((46, 44), (44, 22), (54, 38), "o") + ear((54, 38), (66, 22), (64, 44), "i") + " L64,105"
    face(55, 56, 8)
    tail(64, 105, -30, 0.5)
    return d


@glyph("2")
def _2():
    d = "M26,54 C26,45 30,40 36,39" + ears(36, 64, 39, 16) + " C70,39 74,46 74,54 C74,72 42,84 24,105 L70,105"
    face(50, 53, 10)
    tail(70, 105, -20, 0.5)
    return d


@glyph("3")
def _3():
    d = "M26,46 C28,41 32,39 36,39" + ears(36, 62, 39, 16) + " C78,39 78,70 50,70 C84,70 84,105 50,105 C38,105 30,102 25,96"
    face(49, 53, 9)                  # centred under the ears
    return d


@glyph("4")
def _4():
    d = "M22,82 L44,46" + ear((44, 46), (42, 18), (52, 40), "o") + ear((52, 40), (64, 18), (62, 46), "i") + " L62,105 M22,82 L80,82"
    face(52, 59, 9)
    return d


@glyph("5")
def _5():
    d = "M74,38 L68,38" + ears(68, 38, 38, 16) + " L32,38 L29,66 C50,58 78,62 78,84 C78,106 40,108 26,96"
    face(53, 48, 8)
    tail(26, 96, 200, 0.5, flip=True)
    return d


@glyph("6")
def _6():
    hd, chin = head(68, 34, 21)      # lower: its ears topped every other digit
    d = hd + f" M{f(chin[0])},{f(chin[1])} C50,46 28,52 28,76 C28,98 42,106 52,106 C68,106 76,96 76,84 C76,70 64,64 52,64 C40,64 30,72 28,82"
    return d


@glyph("7")
def _7():
    d = "M24,38 L30,38" + ears(30, 58, 38, 16) + " L78,38 L44,105"
    face(44, 51, 8)
    tail(44, 105, 200, 0.5, flip=True)
    return d


@glyph("8")
def _8():
    d = ("M50,70 C36,70 30,62 30,54 C30,45 33,41 38,40" + ears(38, 62, 40, 16) +
         " C67,41 70,45 70,54 C70,62 64,70 50,70 C32,70 26,80 26,88 C26,100 38,106 50,106"
         " C62,106 74,100 74,88 C74,80 68,70 50,70 Z")
    face(50, 55, 9)
    return d


@glyph("9")
def _9():
    d = "M72,56 C72,46 68,41 62,40" + ears(62, 38, 40, 16) + " C30,41 26,48 26,58 C26,70 36,76 48,76 C62,76 72,68 72,56 L72,105"
    face(49, 58, 9)
    tail(72, 105, -20, 0.5)
    return d


# ---- punctuation: fox motifs (paws for dots, little tails for commas and dashes,
# ears for straight quotes, heads for bullets/asterisk) kept compact so each mark
# still reads as itself ----

def dot(x, y):
    """Plain pen dot (round-capped zero-length stroke). Kept for marks that stay plain."""
    add("dot", f"M{f(x)},{f(y)} L{f(x)},{f(y + 0.01)}")


def paw(cx, base, s=8.0):
    """Paw print standing on y=base: a pad and four toes (the middle two higher).
    Layer "bean": ink, except pink toe beans in the cat's colour version."""
    s *= OPTS["punct_scale"]
    if OPTS["animal"] == "skel":    # a tiny skull
        w = 0.78 * s
        d, chin = fox_head_d(cx, base - 0.62 * w, w)
        add("bean", d)
        for sign in (-1, 1):
            add("cut", ellipse_d(cx + sign * 0.2 * w, base - 0.58 * w, 0.13 * w, 0.15 * w))
        return
    if OPTS["animal"] == "devil":   # cloven hoof print: two halves, a little apart at the top
        for sign in (-1, 1):
            x, y = cx + sign * 0.2 * s, base - 0.44 * s
            add("bean", f"M{f(x - sign * 0.07 * s)},{f(y + 0.44 * s)} C{f(x + sign * 0.3 * s)},{f(y + 0.44 * s)} "
                        f"{f(x + sign * 0.24 * s)},{f(y - 0.44 * s)} {f(x - sign * 0.04 * s)},{f(y - 0.44 * s)} "
                        f"C{f(x - sign * 0.14 * s)},{f(y - 0.44 * s)} {f(x - sign * 0.12 * s)},{f(y + 0.44 * s)} {f(x - sign * 0.07 * s)},{f(y + 0.44 * s)} Z",
                rotate_about(sign * 8, x, y))
        return
    add("bean", ellipse_d(cx, base - 0.27 * s, 0.34 * s, 0.27 * s))
    for dx, dy, rot in ((-0.44, -0.66, -25), (-0.15, -0.92, -8), (0.15, -0.92, 8), (0.44, -0.66, 25)):
        x, y = cx + dx * s, base + dy * s
        add("bean", ellipse_d(x, y, 0.12 * s, 0.155 * s), rotate_about(rot, x, y))


def minitail(x, y, angle, sx, sy=None, flip=False, solid=False, head=False):
    """Tail with separate length (sx) and girth (sy) scales.

    Outline (default) matches the letters' tails and suits tails hanging off a stroke.
    solid=True is for standalone marks (comma, quotes, dashes, !): small outlines read as
    "0"s, so those are filled with ink and keep only the white tip, cut out and outlined.
    head=True (commas, curly quotes, !): a round heavy end at the tip instead of the white
    tip, so the mark has a direction (the symmetric almond made ‘ and ’ look the same).
    """
    sy = sx if sy is None else sy
    if solid:
        sx, sy = sx * OPTS["punct_scale"], sy * OPTS["punct_scale"]
    tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(sx, -sy if flip else sy)
    if OPTS["animal"] == "dog":
        # Short thick puppy tail (stretched to the plume's length); solid marks get a round end.
        tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(sx * 1.7, (-sy if flip else sy) * 1.25)
        if solid:
            add("mark", DOG_TAIL, tf)
            if head:
                bx, by = tf.transformPoint(DOG_TAIL_END)
                r = 2.4 + 6.5 * min(sx, sy)
                add("mark", ellipse_d(bx, by, r, r))
        else:
            add("fur", DOG_TAIL, tf)
            add("ink", DOG_TAIL, tf)
        return
    if OPTS["animal"] == "skel":
        tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(sx * 1.1, (-sy if flip else sy) * 1.1)
        if solid:
            add("mark", SKEL_TAIL, tf)
            add("cut", SKEL_GAPS, tf)
        else:
            add("fur", SKEL_TAIL, tf)
            add("ink", SKEL_TAIL, tf)
            add("thin", SKEL_JOINTS, tf)
        return
    if OPTS["animal"] == "devil":
        # Thin S-curved tail; the spade is its heavy head on standalone marks.
        add("ink", DEVIL_TAIL, tf)
        if solid:
            add("mark", SPADE, _spade_tf(tf, 1.15 / min(sx, sy)))
        else:
            sp = _spade_tf(tf, max(1.0, 0.95 / min(sx, sy)))
            add("fur", SPADE, sp)
            add("ink", SPADE, sp)
        return
    if OPTS["animal"] == "cat":
        # Thin curling tail; standalone marks get a round bean at the curl so they keep
        # a comma's heavy head.
        add("ink", CAT_TAIL, tf)
        if solid:
            bx, by = tf.transformPoint(CAT_TAIL_END)
            r = 2.6 + 6 * min(sx, sy)
            add("mark", ellipse_d(bx, by, r, r))
        return
    if solid and head:
        add("mark", PLUME, tf)
        bx, by = tf.transformPoint((56, -15))
        r = 2.4 + 7 * min(sx, sy)
        add("mark", ellipse_d(bx, by, r, r))
        return
    if solid:
        add("mark", PLUME, tf)
        add("light", TIP, tf)   # colour: the cut-out tip is filled white instead of showing the page
        add("cut", TIP, tf)
        add("thin", TIP, tf)
        return
    add("fur", PLUME, tf)
    add("ink", PLUME, tf)
    add("light", TIP, tf)
    add("ink", TIP, tf)


def fox_head_d(cx, cy, w, ear=0.62):
    """Path of a head outline (fox: V chin, cat: round chin, puppy: broad round jaw);
    registers the ear fills. Returns (d, chin)."""
    l, r = cx - w / 2, cx + w / 2
    if OPTS["animal"] == "dog":
        chin = (cx, cy + CHIN["dog"] * w)
        d = f"M{f(l)},{f(cy)}" + ears(l, r, cy, ear * w) + (
            f" C{f(r + 0.1 * w)},{f(cy + 0.32 * w)} {f(cx + 0.42 * w)},{f(chin[1])} {f(cx)},{f(chin[1])}"
            f" C{f(cx - 0.42 * w)},{f(chin[1])} {f(l - 0.1 * w)},{f(cy + 0.32 * w)} {f(l)},{f(cy)} Z")
        return d, chin
    if OPTS["animal"] == "skel":   # human skull: dome cranium, cheekbones, narrower jaw
        chin = (cx, cy + 0.62 * w)
        d = (f"M{f(l)},{f(cy + 0.12 * w)} C{f(l)},{f(cy - 0.5 * w)} {f(r)},{f(cy - 0.5 * w)} {f(r)},{f(cy + 0.12 * w)}"
             f" C{f(r)},{f(cy + 0.3 * w)} {f(cx + 0.36 * w)},{f(cy + 0.36 * w)} {f(cx + 0.32 * w)},{f(cy + 0.44 * w)}"
             f" C{f(cx + 0.3 * w)},{f(cy + 0.58 * w)} {f(cx + 0.16 * w)},{f(chin[1])} {f(cx)},{f(chin[1])}"
             f" C{f(cx - 0.16 * w)},{f(chin[1])} {f(cx - 0.3 * w)},{f(cy + 0.58 * w)} {f(cx - 0.32 * w)},{f(cy + 0.44 * w)}"
             f" C{f(cx - 0.36 * w)},{f(cy + 0.36 * w)} {f(l)},{f(cy + 0.3 * w)} {f(l)},{f(cy + 0.12 * w)} Z")
        return d, chin
    if OPTS["animal"] == "cat":
        chin = (cx, cy + 0.62 * w)
        d = f"M{f(l)},{f(cy)}" + ears(l, r, cy, ear * w) + (
            f" C{f(r + 0.08 * w)},{f(cy + 0.3 * w)} {f(cx + 0.36 * w)},{f(chin[1])} {f(cx)},{f(chin[1])}"
            f" C{f(cx - 0.36 * w)},{f(chin[1])} {f(l - 0.08 * w)},{f(cy + 0.3 * w)} {f(l)},{f(cy)} Z")
        return d, chin
    chin = (cx, cy + 0.72 * w)
    d = f"M{f(l)},{f(cy)}" + ears(l, r, cy, ear * w) + (
        f" C{f(r + 0.02 * w)},{f(cy + 0.3 * w)} {f(cx + 0.2 * w)},{f(chin[1] - 0.12 * w)} {f(chin[0])},{f(chin[1])}"
        f" C{f(cx - 0.2 * w)},{f(chin[1] - 0.12 * w)} {f(l - 0.02 * w)},{f(cy + 0.3 * w)} {f(l)},{f(cy)} Z"
    )
    return d, chin


def skel_mark(x, y, angle, length, girth, flip=False):
    """Solid bony tail for standalone marks: thick end at (x, y), tapering along angle."""
    k = OPTS["punct_scale"]
    tf = Transform().translate(x, y).rotate(math.radians(angle)).scale(length * k / 62, (-girth if flip else girth) * k / 12)
    add("mark", SKEL_TAIL, tf)
    add("cut", SKEL_GAPS, tf)


def comma_tail(bx, by):
    """Comma: a little tail rising from its thin base at (bx, by) to a bushy top, like a comma's
    heavy head with the stroke trailing down-left. Devil: a horn, thick at the top."""
    if OPTS["animal"] == "skel":
        a = math.radians(-58)
        skel_mark(bx + 19 * math.cos(a), by + 19 * math.sin(a), 122, 21, 11)
        return
    if OPTS["animal"] == "devil":
        a = math.radians(-58)
        horn_mark(bx + 19 * math.cos(a), by + 19 * math.sin(a), 122, 21, 12, flip=True)
        return
    minitail(bx, by, -58, 0.46, 0.44, solid=True, head=True)


def turned_tail(bx, by):
    """Opening quote: the comma tail turned half a turn (base at top right, bushy end below)."""
    if OPTS["animal"] == "skel":
        a = math.radians(122)
        skel_mark(bx + 19 * math.cos(a), by + 19 * math.sin(a), -58, 21, 11)
        return
    if OPTS["animal"] == "devil":
        a = math.radians(122)
        horn_mark(bx + 19 * math.cos(a), by + 19 * math.sin(a), -58, 21, 12, flip=True)
        return
    minitail(bx, by, 122, 0.46, 0.44, solid=True, head=True)


@glyph(".")
def _period():
    paw(50, 105, 17)
    return ""


@glyph(",")
def _comma():
    comma_tail(46, 114)
    return ""


@glyph("!")
def _exclam():
    # The stem is an upright bushy tail: wide at the top like a classic "!" wedge.
    if OPTS["animal"] == "devil":   # a horn, point down
        horn_mark(50, 40, 90, 44, 12)
    elif OPTS["animal"] == "skel":
        skel_mark(50, 40, 90, 44, 12, flip=True)
    else:
        minitail(50, 80, -90, 0.66, 0.46, solid=True, head=True)   # heavy round top, clear of the paw
    paw(50, 105, 16)
    return ""


@glyph("?")
def _question():
    paw(51, 105, 16)
    return "M33,52 C33,42 36,37 41,36" + ears(41, 61, 36, 13) + " C66,37 69,43 69,50 C69,62 52,64 51,76 L51,84"


def _floppy_ear_mark(x):
    """Puppy straight quote: one floppy ear hanging from cap height."""
    d = f"M{f(x)},{f(31)} C{f(x + 8)},{f(29)} {f(x + 11)},{f(39)} {f(x + 9)},{f(51)} C{f(x + 8)},{f(57)} {f(x + 2)},{f(58)} {f(x + 1)},{f(52)} C{f(x)},{f(44)} {f(x - 1)},{f(36)} {f(x)},{f(31)} Z"
    add("ear", d)
    add("ink", d)


def _bone_quote(x):
    """Skeleton straight quote: a little upright bone."""
    k = OPTS["punct_scale"]
    add("mark", bone_d(36, 60, 0, 4.6 * k), Transform().translate(x, 0).rotate(math.radians(90)).translate(-48, 0))


@glyph("'")
def _quotesingle():
    # One fox ear (the cat ear is shortened, so its apex starts higher to reach cap height).
    if OPTS["animal"] == "dog":
        _floppy_ear_mark(46)
        return ""
    if OPTS["animal"] == "skel":
        _bone_quote(50)
        return ""
    ay = {"cat": 17, "skel": 17, "devil": 22}.get(OPTS["animal"], 30)
    return "M44,58" + ear((44, 58), (47, ay), (57, 58)) + " Z"


@glyph('"')
def _quotedbl():
    # A pair of fox ears.
    if OPTS["animal"] == "dog":
        _floppy_ear_mark(36)
        _floppy_ear_mark(56)
        return ""
    if OPTS["animal"] == "skel":
        _bone_quote(41)
        _bone_quote(59)
        return ""
    ay = {"cat": 17, "skel": 17, "devil": 22}.get(OPTS["animal"], 30)
    return "M33,58" + ear((33, 58), (35, ay), (46, 58)) + " Z M54,58" + ear((54, 58), (65, ay), (67, 58)) + " Z"


@glyph("\u2019")
def _quoteright():
    comma_tail(46, 60)
    return ""


@glyph("\u2018")
def _quoteleft():
    turned_tail(54, 30)
    return ""


@glyph("\u201d")
def _quotedblright():
    comma_tail(37, 60)
    comma_tail(55, 60)
    return ""


@glyph("\u201c")
def _quotedblleft():
    turned_tail(45, 30)
    turned_tail(63, 30)
    return ""


def bone_d(x0, x1, y, r):
    """A dog bone from x0 to x1 (knobbed ends), thickness ~1.2 r."""
    k = 0.62 * r
    return (f"M{f(x0 + 1.3 * r)},{f(y - 0.6 * r)} L{f(x1 - 1.3 * r)},{f(y - 0.6 * r)} "
            f"A{f(k)},{f(k)} 0 1,1 {f(x1 - 0.4 * r)},{f(y)} A{f(k)},{f(k)} 0 1,1 {f(x1 - 1.3 * r)},{f(y + 0.6 * r)} "
            f"L{f(x0 + 1.3 * r)},{f(y + 0.6 * r)} A{f(k)},{f(k)} 0 1,1 {f(x0 + 0.4 * r)},{f(y)} "
            f"A{f(k)},{f(k)} 0 1,1 {f(x0 + 1.3 * r)},{f(y - 0.6 * r)} Z")


def dash(x0, x1, y=72):
    """A tail lying flat from x0 to x1, white tip at the right (a puppy gets a bone)."""
    if OPTS["animal"] == "dog":
        r = 5.2 * OPTS["punct_scale"]
        add("mark", bone_d(x0 - 1, x1 + 1, y, r))
        return
    if OPTS["animal"] == "devil":   # a horn lying flat, tip at the right
        horn_mark(x0 + 2, y, -3, x1 - x0, 8.5, flip=True)
        return
    if OPTS["animal"] == "skel":    # a row of vertebrae (a spine)
        k = OPTS["punct_scale"]
        t = 2.9 * k
        add("mark", f"M{f(x0 + t)},{f(y - t)} L{f(x1 - t)},{f(y - t)} A{f(t)},{f(t)} 0 0,1 {f(x1 - t)},{f(y + t)} "
                    f"L{f(x0 + t)},{f(y + t)} A{f(t)},{f(t)} 0 0,1 {f(x0 + t)},{f(y - t)} Z")
        n = max(2, round((x1 - x0) / 11))
        for j in range(1, n):
            x = x0 + (x1 - x0) * j / n
            add("cut", f"M{f(x - 0.75)},{f(y - t - 1)} L{f(x + 0.75)},{f(y - t - 1)} L{f(x + 0.75)},{f(y + t + 1)} L{f(x - 0.75)},{f(y + t + 1)} Z")
        return
    minitail(x0, y + 3, 0, (x1 - x0) / 66, 0.34, solid=True)


@glyph("-")
def _hyphen():
    dash(28, 64)
    return ""


@glyph("\u2013")
def _endash():
    dash(18, 82)
    return ""


@glyph("\u2014")
def _emdash():
    # A whole fox lying down: head at the left, its tail stretched out to the right.
    d, chin = head(16, 60, 20)
    dash(26, 98, 72)
    return d


@glyph(":")
def _colon():
    paw(50, 74, 16)
    paw(50, 105, 16)
    return ""


@glyph(";")
def _semicolon():
    paw(50, 74, 16)
    comma_tail(46, 114)
    return ""


@glyph("\u2026")
def _ellipsis():
    for x in (20, 50, 80):
        paw(x, 105, 16)
    return ""


@glyph("\u00b7")
def _periodcentered():
    paw(50, 80, 14)
    return ""


@glyph("\u2022")
def _bullet():
    # Solid fox-head silhouette with its eyes cut out.
    w, cx, cy = 26, 50, 63           # centred on the text's middle, like · and the dashes
    d, chin = fox_head_d(cx, cy, w)
    add("mark", d)
    for sign in (-1, 1):
        x, y = cx + sign * 0.16 * w, cy + 0.21 * w
        if OPTS["animal"] == "skel":           # big round sockets
            add("cut", ellipse_d(x, y, 0.085 * w, 0.095 * w))
        elif OPTS["animal"] in ("cat", "dog"):  # round eyes; the fox's slanted ones looked angry on a cat
            add("cut", ellipse_d(x, y, 0.06 * w, 0.075 * w))
        else:
            add("cut", ellipse_d(x, y, 0.085 * w, 0.04 * w), rotate_about(-sign * 24, x, y))
    return ""


@glyph("(")
def _parenleft():
    minitail(49, 96, 63, 0.34, 0.44)
    return "M62,30 C44,48 40,78 49,96"


@glyph(")")
def _parenright():
    minitail(51, 96, 117, 0.34, 0.44, flip=True)
    return "M38,30 C56,48 60,78 51,96"


@glyph("/")
def _slash():
    minitail(54, 58, -64, 0.38, 0.44)
    return "M28,112 L54,58"


@glyph("+")
def _plus():
    return "M50,54 L50,90 M32,72 L68,72"


@glyph("=")
def _equal():
    return "M30,62 L70,62 M30,82 L70,82"


@glyph("*")
def _asterisk():
    # A tiny fox head up where an asterisk sits.
    d, chin = head(50, 40, 24)
    return d


@glyph("#")
def _numbersign():
    face(49, 56, 6.5)                # under its ears, not between the bars
    return ("M43,46 L37,104 M61,46 L55,104 M25,70 L75,70 M23,90 L73,90"
            " M43,46" + ear((43, 46), (42, 28), (50, 44)) + " M54,44" + ear((54, 44), (62, 28), (61, 46)))


@glyph("%")
def _percent():
    d1, _ = head(31, 42, 17)
    d2, _ = head(69, 82, 17)
    return "M76,34 L24,108 " + d1 + " " + d2


@glyph("&")
def _ampersand():
    tail(74, 84, -55, 0.4)
    return ("M78,105 L38,60 C30,50 31,42 35,39" + ears(35, 53, 39, 12) +
            " C57,40 58,50 50,57 L32,72 C22,82 26,104 46,104 C58,104 68,96 74,84")


@glyph("@")
def _at():
    face(50, 63, 8)
    return ("M62,62 C62,54 56,50 50,50 C42,50 38,58 38,66 C38,74 42,80 50,80 C57,80 62,74 62,62 L62,74"
            " C62,82 72,82 74,72 C78,52 68,40 62,39" + ears(62, 38, 39, 13) +
            " C32,40 22,54 22,70 C22,92 38,104 54,104 C62,104 68,102 72,98")


@glyph("$")
def _dollar():
    return ("M68,48 C64,40 58,38 50,38 C38,38 32,44 32,52 C32,66 68,64 68,84 C68,96 60,102 50,102"
            " C40,102 34,98 30,90 M50,44 L50,112"
            " M44,38" + ear((44, 38), (45, 24), (50, 34)) + ear((50, 34), (55, 24), (56, 38)))


@glyph("£")
def _sterling():
    tail(72, 105, -25, 0.42)
    return ("M66,46 C65,40 62,36 58,35" + ears(58, 44, 35, 12) +          # ears like $ and €
            " C40,36 38,44 38,52 C38,64 44,76 40,90 C38,98 32,104 28,105 L72,105 M28,72 L58,72")


@glyph("€")
def _euro():
    return ("M72,46 C70,40 66,37 62,36" + ears(62, 38, 36, 14) +
            " C34,37 30,54 30,70 C30,90 38,106 54,106 C62,106 68,102 72,96 M20,62 L56,62 M20,78 L56,78")


# ---- text-size alternates ----
# Small sizes blur details into the wrong letters. OCR on the text cut kept
# reading T as F/Y/¥ (head = Y, arm tail = F), I as L (tail = foot), L as W
# (head lying on the base = peaks), C as G (low tail = G's bar), K as R (head on
# the arm = R's bowl), N as K (tail on the stem = arm). These versions keep the
# fox (ears, head) but drop the part that impersonates another letter.

TEXT_GLYPHS = {}


def text_glyph(ch):
    def deco(fn):
        TEXT_GLYPHS[ch] = fn
        return fn
    return deco


@text_glyph("1")
def _1_text():
    d = "M28,60 L46,44" + ear((46, 44), (44, 22), (54, 38), "o") + ear((54, 38), (66, 22), (64, 44), "i") + " L64,105"
    face(55, 56, 8)
    return d


@text_glyph("T")
def _t_text():
    d = "M16,40 L34,40" + ears(34, 66, 40, 20) + " L84,40 M50,40 L50,105"
    return d


@text_glyph("I")
def _i_text():
    # A head on a stem reads as Y when small, so the I wears its ears on the top serif.
    return "M32,40" + ears(34, 66, 40, 18) + " L68,40 M50,40 L50,105 M32,105 L68,105"


@text_glyph("L")
def _l_text():
    # Stem top is the left ear; a second ear makes a little head beside it (like the 1).
    d = "M80,105 L28,105 L28,42" + ear((28, 42), (29, 15), (42, 36)) + ear((42, 36), (54, 15), (53, 42))
    face(40, 51, 7)
    return d


@text_glyph("D")
def _d_text():
    # Ears moved in from the corner, where the left one read as H's second stem.
    d = "M25,105 L25,38 L36,38" + ears(36, 66, 38, 20) + " C92,38 92,105 52,105 L25,105 Z"
    face(50, 58, 10)   # smaller and higher: a big face filled the bowl and read as H/B/"GO"
    return d


@text_glyph("G")
def _g_text():
    # No face in the bowl (it blurred into the bar) and a longer, lower bar.
    return "M78,56 C76,46 72,40 66,38" + ears(66, 34, 38, 19) + " C20,42 18,74 24,88 C32,106 66,110 80,94 L80,72 L52,72"


@text_glyph("C")
def _c_text():
    d = "M78,56 C76,46 72,40 66,38" + ears(66, 34, 38, 19) + " C20,42 18,74 24,88 C32,106 62,108 76,96"
    face(50, 55, 11)
    return d


@text_glyph("K")
def _k_text():
    hd, chin = head(28, 34, 26)
    return hd + f" M28,{f(chin[1])} L28,105 M30,74 L78,36 M30,74 L80,105"


@text_glyph("N")
def _n_text():
    hd, chin = head(28, 34, 28)
    return hd + f" M28,{f(chin[1])} L28,105 M30,60 L74,105 L74,36"


# ---- emoji ----
# The most-used emoji (Unicode's frequency data) drawn in the same pen: faces
# are big fox/cat heads with expressions, hands are paws. Colour roles red /
# blue / yellow / green are extra palette entries; in the ink fonts these
# shapes keep only their outlines. Feature strokes use "dstroke" (a pen line in
# the detail colour, so it stays dark on the fur even on dark pages).

EMOJI_COLORS = {"red": "#e5484d", "blue": "#5ab4f0", "yellow": "#f7c948", "green": "#46a758",
                "tan": "#d2a46c", "brown": "#9c6b43"}   # tan: cardboard box; brown: earth of the fox den


def ellipse_d_rev(cx, cy, rx, ry):
    """Ellipse drawn the other way round (for holes: rings, highlights)."""
    return (f"M{f(cx - rx)},{f(cy)} A{f(rx)},{f(ry)} 0 1,1 {f(cx + rx)},{f(cy)} "
            f"A{f(rx)},{f(ry)} 0 1,1 {f(cx - rx)},{f(cy)} Z")


def heart_d(cx, cy, r):
    return (f"M{f(cx)},{f(cy + 0.9 * r)} C{f(cx - 0.2 * r)},{f(cy + 0.6 * r)} {f(cx - r)},{f(cy + 0.2 * r)} {f(cx - r)},{f(cy - 0.3 * r)} "
            f"C{f(cx - r)},{f(cy - 0.8 * r)} {f(cx - 0.4 * r)},{f(cy - 1.0 * r)} {f(cx)},{f(cy - 0.5 * r)} "
            f"C{f(cx + 0.4 * r)},{f(cy - 1.0 * r)} {f(cx + r)},{f(cy - 0.8 * r)} {f(cx + r)},{f(cy - 0.3 * r)} "
            f"C{f(cx + r)},{f(cy + 0.2 * r)} {f(cx + 0.2 * r)},{f(cy + 0.6 * r)} {f(cx)},{f(cy + 0.9 * r)} Z")


def drop_d(cx, cy, r):
    """Teardrop, point up, round bottom centred at (cx, cy)."""
    return (f"M{f(cx)},{f(cy - 1.9 * r)} C{f(cx + 0.4 * r)},{f(cy - 1.0 * r)} {f(cx + r)},{f(cy - 0.5 * r)} {f(cx + r)},{f(cy)} "
            f"C{f(cx + r)},{f(cy + 0.6 * r)} {f(cx + 0.55 * r)},{f(cy + r)} {f(cx)},{f(cy + r)} "
            f"C{f(cx - 0.55 * r)},{f(cy + r)} {f(cx - r)},{f(cy + 0.6 * r)} {f(cx - r)},{f(cy)} "
            f"C{f(cx - r)},{f(cy - 0.5 * r)} {f(cx - 0.4 * r)},{f(cy - 1.0 * r)} {f(cx)},{f(cy - 1.9 * r)} Z")


def star_d(cx, cy, r, points=5, inner=0.45, rot=0):
    pts = []
    for i in range(points * 2):
        a = math.radians(rot - 90 + i * 180 / points)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts) + " Z"


def sparkle_d(cx, cy, r):
    """Four-point sparkle with concave sides."""
    return (f"M{f(cx)},{f(cy - r)} Q{f(cx + 0.12 * r)},{f(cy - 0.12 * r)} {f(cx + r)},{f(cy)} "
            f"Q{f(cx + 0.12 * r)},{f(cy + 0.12 * r)} {f(cx)},{f(cy + r)} "
            f"Q{f(cx - 0.12 * r)},{f(cy + 0.12 * r)} {f(cx - r)},{f(cy)} "
            f"Q{f(cx - 0.12 * r)},{f(cy - 0.12 * r)} {f(cx)},{f(cy - r)} Z")


def rrect_d(x0, y0, x1, y1, r):
    return (f"M{f(x0 + r)},{f(y0)} L{f(x1 - r)},{f(y0)} Q{f(x1)},{f(y0)} {f(x1)},{f(y0 + r)} L{f(x1)},{f(y1 - r)} "
            f"Q{f(x1)},{f(y1)} {f(x1 - r)},{f(y1)} L{f(x0 + r)},{f(y1)} Q{f(x0)},{f(y1)} {f(x0)},{f(y1 - r)} "
            f"L{f(x0)},{f(y0 + r)} Q{f(x0)},{f(y0)} {f(x0 + r)},{f(y0)} Z")


def colored(role, d, tf=Identity, outline="ink"):
    """A colour-filled shape with a pen outline ("ink", "thin" or None)."""
    add(role, d, tf)
    if outline:
        add(outline, d, tf)


def feature(d, tf=Identity):
    """Pen line in the detail colour (eyes, mouths, brows)."""
    add("dstroke", d, tf)


class _Tilt:
    """Context manager: everything drawn inside is rotated `deg` about (x, y)."""

    def __init__(self, deg, x=50, y=72):
        self.r = rotate_about(deg, x, y)

    def __enter__(self):
        self.start = len(ELEMS)

    def __exit__(self, *exc):
        for i in range(self.start, len(ELEMS)):
            layer, d, tf = ELEMS[i]
            ELEMS[i] = (layer, d, self.r.transform(tf))


class _Scale:
    """Context manager: everything drawn inside is scaled by k about (x, y) (pen widths stay)."""

    def __init__(self, k, x, y):
        self.t = Transform().translate(x, y).scale(k).translate(-x, -y)

    def __enter__(self):
        self.start = len(ELEMS)

    def __exit__(self, *exc):
        for i in range(self.start, len(ELEMS)):
            layer, d, tf = ELEMS[i]
            ELEMS[i] = (layer, d, self.t.transform(tf))


class _Animal:
    """Context manager: draw as a given animal regardless of the font's (for 🦊 / 🐱)."""

    def __init__(self, animal):
        self.animal = animal

    def __enter__(self):
        self.prev = OPTS["animal"]
        if self.animal:
            OPTS["animal"] = self.animal

    def __exit__(self, *exc):
        OPTS["animal"] = self.prev


# Emoji faces are read at 16-30 px, so the expression has to carry: heads are wide
# with short ears, and every feature is drawn at FEATURE_K times its base size
# (scaled about its own anchor, pen width unchanged). Measured with
# tests/emoji_distinct.py (nearest-neighbour pixel distance at 28 px).
FEATURE_K = 1.45


def emoji_face(eyes="dot", mouth="smile", extras=(), tilt=0, animal=None):
    k = FEATURE_K
    with _Animal(animal), _Tilt(tilt):
        cat = OPTS["animal"] == "cat"
        dog = OPTS["animal"] == "dog"
        devil = OPTS["animal"] == "devil"
        skel = OPTS["animal"] == "skel"
        cx = 50
        if skel:
            cy, w, ear = 50, 74, 0.0
            ey, edx, ny, my, mw = cy + 0.1 * w, 0.2 * w, cy + 0.3 * w, cy + 0.4 * w, 8
        elif dog:
            cy, w, ear = 52, 78, 0.42
            ey, edx, ny, my, mw = cy + 0.15 * w, 0.2 * w, cy + 0.33 * w, cy + 0.41 * w, 9
        elif cat:
            cy, w, ear = 56, 76, 0.5
            ey, edx, ny, my, mw = cy + 0.12 * w, 0.2 * w, cy + 0.3 * w, cy + 0.36 * w, 9
        else:
            cy, w, ear = 46, 80, 0.34
            ey, edx, ny, my, mw = cy + 0.17 * w, 0.2 * w, cy + 0.38 * w, cy + 0.45 * w, 8
        top = cy - ear * w * 1.15 * (CAT_EAR if cat else 0.35 if dog else HORN if devil else 1)   # ear tips
        if skel:
            top = cy - 0.36 * w   # top of the cranium
        d, chin = fox_head_d(cx, cy, w, ear)
        add("fur", d)
        add("ink", d)
        if "red_face" in extras:
            add("red", d)
        if dog:
            add("light", ellipse_d(cx, cy + 0.37 * w, 0.31 * w, 0.2 * w))
            with _Scale(k, cx, ny):   # big shiny puppy nose
                add("inkfill", f"M{f(cx - 4.4)},{f(ny - 1.4)} C{f(cx - 4.4)},{f(ny - 3.6)} {f(cx + 4.4)},{f(ny - 3.6)} {f(cx + 4.4)},{f(ny - 1.4)} "
                               f"C{f(cx + 4.4)},{f(ny + 1)} {f(cx + 1.3)},{f(ny + 2.8)} {f(cx)},{f(ny + 2.8)} "
                               f"C{f(cx - 1.3)},{f(ny + 2.8)} {f(cx - 4.4)},{f(ny + 1)} {f(cx - 4.4)},{f(ny - 1.4)} Z")
                add("light", ellipse_d(cx - 1.6, ny - 1.6, 1.1, 0.7))
                add("cut", ellipse_d(cx - 1.6, ny - 1.6, 1.1, 0.7))
        elif skel:    # eye sockets (shaded), nose hole, cheekbones
            for sign in (-1, 1):
                add("shade", ellipse_d(cx + sign * edx, ey, 9.5, 9), rotate_about(sign * 10, cx + sign * edx, ey))
            with _Scale(k, cx, ny):
                add("inkfill", f"M{f(cx)},{f(ny + 2.6)} L{f(cx - 3)},{f(ny - 1)} Q{f(cx - 2.6)},{f(ny - 3)} {f(cx)},{f(ny - 1.6)} "
                               f"Q{f(cx + 2.6)},{f(ny - 3)} {f(cx + 3)},{f(ny - 1)} Z")
            for sign in (-1, 1):   # cheekbones
                add("thin", f"M{f(cx + sign * 0.42 * w)},{f(ny - 3)} Q{f(cx + sign * 0.36 * w)},{f(ny + 2)} {f(cx + sign * 0.27 * w)},{f(ny + 2)}")
        elif devil:   # no muzzle; two small nostrils
            with _Scale(k, cx, ny):
                for sign in (-1, 1):
                    add("inkfill", ellipse_d(cx + sign * 1.6, ny, 1.1, 0.9))
        elif cat:
            add("light", ellipse_d(cx, cy + 0.34 * w, 0.27 * w, 0.17 * w))
            with _Scale(k, cx, ny):
                add("bean", f"M{f(cx - 3.2)},{f(ny - 1.6)} L{f(cx + 3.2)},{f(ny - 1.6)} L{f(cx)},{f(ny + 2.2)} Z")
            if OPTS["snout"]:
                for sign in (-1, 1):
                    add("thin", f"M{f(cx + sign * 0.3 * w)},{f(ny + 1)} L{f(cx + sign * 0.58 * w)},{f(ny - 3)} "
                                f"M{f(cx + sign * 0.3 * w)},{f(ny + 4)} L{f(cx + sign * 0.58 * w)},{f(ny + 6)}")
        else:
            add("light", f"M{f(cx - 0.4 * w)},{f(cy + 0.22 * w)} Q{f(cx - 0.2 * w)},{f(cy + 0.34 * w)} {f(cx)},{f(cy + 0.3 * w)} "
                         f"Q{f(cx + 0.2 * w)},{f(cy + 0.34 * w)} {f(cx + 0.4 * w)},{f(cy + 0.22 * w)} "
                         f"C{f(cx + 0.28 * w)},{f(cy + 0.45 * w)} {f(cx + 0.12 * w)},{f(cy + 0.64 * w)} {f(cx)},{f(chin[1] - 1)} "
                         f"C{f(cx - 0.12 * w)},{f(cy + 0.64 * w)} {f(cx - 0.28 * w)},{f(cy + 0.45 * w)} {f(cx - 0.4 * w)},{f(cy + 0.22 * w)} Z")
            with _Scale(k, cx, ny):
                add("inkfill", ellipse_d(cx, ny, 3.2, 2.4))
        _eyes(eyes, cx, ey, edx, k)
        if mouth in ("grin", "teeth", "laugh", "wail"):
            my += 3   # open mouths start lower: they ran into the nose
        with _Scale(k, cx, my):
            _mouth(mouth, cx, my, mw, cat)
        for x in extras:
            _extra(x, cx, cy, w, ey, edx, my, top, chin, k)


def _eye_dot(x, y):
    add("inkfill", ellipse_d(x, y, 3.0, 3.6))


def _eyes(kind, cx, y, dx, k=1.0):
    for side, sign in (("L", -1), ("R", 1)):
        x = cx + sign * dx
        with _Scale(k, x, y):
            _one_eye(kind, side, sign, x, y)
    if kind == "shades":
        feature(f"M{f(cx - dx + 7 * k)},{f(y - 3 * k)} L{f(cx + dx - 7 * k)},{f(y - 3 * k)}")


def _one_eye(kind, side, sign, x, y):
    if True:
        k = kind
        if kind == "wink":
            k = "happy" if side == "L" else "tall"
        if kind == "think":
            k = "dot"
        if k == "dot":
            _eye_dot(x, y)
        elif k == "socket":      # 💀: big dark eye sockets
            add("inkfill", ellipse_d(x, y, 5.6, 6.2), rotate_about(sign * 12, x, y))
        elif k == "sly":         # 😈: half-closed, lids sloping down to the middle, brows
            add("inkfill", f"M{f(x - 5)},{f(y - 1)} L{f(x + 5)},{f(y - 1)} Q{f(x + 4.6)},{f(y + 4)} {f(x)},{f(y + 4)} "
                           f"Q{f(x - 4.6)},{f(y + 4)} {f(x - 5)},{f(y - 1)} Z", rotate_about(-sign * 18, x, y))
            feature(f"M{f(x - sign * 5)},{f(y - 4)} L{f(x + sign * 6)},{f(y - 8.5)}")
        elif k == "tall":        # big open eyes (😀)
            add("inkfill", ellipse_d(x, y, 2.6, 4.8))
        elif k == "happy":       # ^ ^ (smiling, closed)
            feature(f"M{f(x - 5)},{f(y + 2)} Q{f(x)},{f(y - 5)} {f(x + 5)},{f(y + 2)}")
        elif k == "cry":         # squeezed shut, turned down
            feature(f"M{f(x - 5)},{f(y - 1)} Q{f(x)},{f(y + 4)} {f(x + 5)},{f(y - 1)}")
        elif k == "relaxed":     # ☺: content, softly closed (‿), unlike 😊's ^ ^
            feature(f"M{f(x - 5)},{f(y - 0.5)} Q{f(x)},{f(y + 3.5)} {f(x + 5)},{f(y - 0.5)}")
        elif k == "sleep":
            feature(f"M{f(x - 5)},{f(y + 1)} Q{f(x)},{f(y + 3)} {f(x + 5)},{f(y + 1)}")
        elif k == "squint":      # > <
            feature(f"M{f(x - sign * 4)},{f(y - 4)} L{f(x + sign * 3)},{f(y)} L{f(x - sign * 4)},{f(y + 4)}")
        elif k == "heart":
            colored("red", heart_d(x, y, 5.5), outline="thin")
        elif k == "big":         # pleading: big eyes with a highlight
            add("inkfill", ellipse_d(x, y, 5.2, 5.8))
            add("light", ellipse_d(x - 1.8, y - 2.2, 1.8, 1.8))
            add("cut", ellipse_d(x - 1.8, y - 2.2, 1.8, 1.8))
        elif k in ("roll", "wide"):
            add("light", ellipse_d(x, y, 5, 5.6))
            feature(ellipse_d(x, y, 5, 5.6))
            add("inkfill", ellipse_d(x, y - (3 if k == "roll" else 0), 2.3, 2.3))
            if k == "roll":   # drooping lids: unimpressed, unlike 😳's wide stare
                feature(f"M{f(x - 5)},{f(y + 1.5)} Q{f(x)},{f(y + 0.5)} {f(x + 5)},{f(y + 1.5)}")
        # Brows: the inner end is x - sign*…; angry brows dip at the inner end ("\ /"),
        # worried ones rise there ("/ \"). (They were swapped: 🥺/😢 looked cross, 😡 sad.)
        if kind == "angry":
            _eye_dot(x, y)
            feature(f"M{f(x - sign * 6)},{f(y - 3)} L{f(x + sign * 5)},{f(y - 7.5)}")
        elif kind in ("worried", "big"):
            if kind == "worried":
                _eye_dot(x, y)
            feature(f"M{f(x - sign * 5)},{f(y - 8)} L{f(x + sign * 5)},{f(y - 5)}")
        if kind == "think" and side == "R":
            feature(f"M{f(x - 5)},{f(y - 6)} Q{f(x)},{f(y - 10)} {f(x + 5)},{f(y - 7)}")
        if kind == "shades":
            add("inkfill", f"M{f(x - 8)},{f(y - 4)} L{f(x + 7)},{f(y - 4)} Q{f(x + 7)},{f(y + 5)} {f(x)},{f(y + 5)} "
                           f"Q{f(x - 8)},{f(y + 5)} {f(x - 8)},{f(y - 4)} Z")


def _mouth(kind, cx, y, w, cat):
    if kind == "smile":
        feature(f"M{f(cx - w)},{f(y - 1)} Q{f(cx)},{f(y + 6)} {f(cx + w)},{f(y - 1)}")
    elif kind == "pant":   # 🐶: happy open mouth, tongue out
        add("inkfill", f"M{f(cx - 0.8 * w)},{f(y - 1)} Q{f(cx)},{f(y + 1)} {f(cx + 0.8 * w)},{f(y - 1)} "
                       f"Q{f(cx + 0.7 * w)},{f(y + 6)} {f(cx)},{f(y + 6)} Q{f(cx - 0.7 * w)},{f(y + 6)} {f(cx - 0.8 * w)},{f(y - 1)} Z")
        colored("pink", f"M{f(cx - 3)},{f(y + 3)} L{f(cx + 3)},{f(y + 3)} L{f(cx + 3)},{f(y + 8)} "
                        f"Q{f(cx + 3)},{f(y + 11)} {f(cx)},{f(y + 11)} Q{f(cx - 3)},{f(y + 11)} {f(cx - 3)},{f(y + 8)} Z", outline="thin")
        add("cut", f"M{f(cx - 3)},{f(y + 3)} L{f(cx + 3)},{f(y + 3)} L{f(cx + 3)},{f(y + 8)} L{f(cx - 3)},{f(y + 8)} Z")
    elif kind == "skull":  # 💀: a row of teeth
        colored("light", rrect_d(cx - 0.9 * w, y - 1, cx + 0.9 * w, y + 5, 1.5), outline="dstroke")
        feature(" ".join(f"M{f(cx + j * 0.45 * w)},{f(y - 1)} L{f(cx + j * 0.45 * w)},{f(y + 5)}" for j in (-1, 0, 1)))
    elif kind == "evil":   # 😈: a wide sly grin, corners up, two fangs
        a = 1.25 * w
        add("inkfill", f"M{f(cx - a)},{f(y - 4)} Q{f(cx)},{f(y + 6)} {f(cx + a)},{f(y - 4)} Q{f(cx)},{f(y + 12)} {f(cx - a)},{f(y - 4)} Z")
        for sign in (-1, 1):
            xf = cx + sign * 0.4 * a
            fang = f"M{f(xf - 1.8)},{f(y + 0.2)} L{f(xf + 1.8)},{f(y + 0.2)} L{f(xf)},{f(y + 4)} Z"
            add("light", fang)
            add("cut", fang)
    elif kind == "snarl":  # 👿: open turned-down mouth, fangs hanging from the top
        add("inkfill", f"M{f(cx - w)},{f(y + 6)} Q{f(cx)},{f(y - 8)} {f(cx + w)},{f(y + 6)} Z")
        for sign in (-1, 1):
            xf = cx + sign * 0.38 * w
            fang = f"M{f(xf - 1.7)},{f(y + 0.6)} L{f(xf + 1.7)},{f(y + 0.6)} L{f(xf)},{f(y + 4.4)} Z"
            add("light", fang)
            add("cut", fang)
    elif kind == "smirk":  # 😉: one corner up
        feature(f"M{f(cx - w)},{f(y)} Q{f(cx)},{f(y + 5)} {f(cx + w)},{f(y - 3)}")
    elif kind == "small":
        feature(f"M{f(cx - 0.6 * w)},{f(y)} Q{f(cx)},{f(y + 4)} {f(cx + 0.6 * w)},{f(y)}")
    elif kind == "grin":   # open smile showing teeth
        colored("light", f"M{f(cx - w)},{f(y - 2)} L{f(cx + w)},{f(y - 2)} Q{f(cx + 0.9 * w)},{f(y + 8)} {f(cx)},{f(y + 8)} "
                         f"Q{f(cx - 0.9 * w)},{f(y + 8)} {f(cx - w)},{f(y - 2)} Z", outline="dstroke")
    elif kind == "teeth":  # 😁: wide grin, teeth line across
        colored("light", f"M{f(cx - 1.15 * w)},{f(y - 2)} L{f(cx + 1.15 * w)},{f(y - 2)} Q{f(cx + w)},{f(y + 8)} {f(cx)},{f(y + 8)} "
                         f"Q{f(cx - w)},{f(y + 8)} {f(cx - 1.15 * w)},{f(y - 2)} Z", outline="dstroke")
        feature(f"M{f(cx - w)},{f(y + 2.6)} L{f(cx + w)},{f(y + 2.6)}")
    elif kind in ("laugh", "wail"):   # wide open with a tongue
        d = (f"M{f(cx - w)},{f(y - 2)} L{f(cx + w)},{f(y - 2)} Q{f(cx + 0.95 * w)},{f(y + 10)} {f(cx)},{f(y + 10)} "
             f"Q{f(cx - 0.95 * w)},{f(y + 10)} {f(cx - w)},{f(y - 2)} Z")
        if kind == "wail":
            d = (f"M{f(cx - w)},{f(y + 1)} Q{f(cx)},{f(y - 5)} {f(cx + w)},{f(y + 1)} Q{f(cx + w)},{f(y + 10)} {f(cx)},{f(y + 10)} "
                 f"Q{f(cx - w)},{f(y + 10)} {f(cx - w)},{f(y + 1)} Z")
        add("inkfill", d)
        add("pink", ellipse_d(cx, y + 6.5, 0.55 * w, 2.6))
        add("cut", ellipse_d(cx, y + 6.5, 0.55 * w, 2.6))
    elif kind == "kiss":
        feature(f"M{f(cx - 1)},{f(y - 3)} Q{f(cx + 4)},{f(y - 1.5)} {f(cx)},{f(y)} Q{f(cx + 4)},{f(y + 1.5)} {f(cx - 1)},{f(y + 3)}")
    elif kind == "frown":
        feature(f"M{f(cx - 0.8 * w)},{f(y + 4)} Q{f(cx)},{f(y - 3)} {f(cx + 0.8 * w)},{f(y + 4)}")
    elif kind == "flat":
        feature(f"M{f(cx - 0.6 * w)},{f(y + 1)} L{f(cx + 0.6 * w)},{f(y + 1)}")
    elif kind == "o":
        feature(ellipse_d(cx, y + 2, 2.4, 3))
    elif kind == "hmm":
        feature(f"M{f(cx - 0.7 * w)},{f(y + 1)} Q{f(cx - 0.2 * w)},{f(y - 2)} {f(cx)},{f(y + 1)} "
                f"Q{f(cx + 0.3 * w)},{f(y + 3)} {f(cx + 0.7 * w)},{f(y)}")
    elif kind == "cat":    # ω
        feature(f"M{f(cx - 5)},{f(y)} Q{f(cx - 2.5)},{f(y + 3.5)} {f(cx)},{f(y - 1)} Q{f(cx + 2.5)},{f(y + 3.5)} {f(cx + 5)},{f(y)}")


def _extra(kind, cx, cy, w, ey, edx, my, top, chin, k=1.0):
    if kind == "tears_joy":
        for sign in (-1, 1):
            x = cx + sign * (edx + 8 * k)
            with _Scale(k, x, ey + 3):
                colored("blue", drop_d(x, ey + 3, 2.8), rotate_about(sign * 70, x, ey + 3), outline="thin")
    elif kind == "streams":
        for sign in (-1, 1):
            x = cx + sign * edx
            with _Scale(k, x, ey):
                o = sign * 1.5   # flare outward a little, end rounded inside the jaw
                colored("blue", f"M{f(x - 2.5)},{f(ey + 3)} C{f(x - 3.5)},{f(ey + 10)} {f(x - 2 + o)},{f(ey + 15)} {f(x - 3 + o)},{f(ey + 19)} "
                                f"Q{f(x + o)},{f(ey + 23)} {f(x + 3 + o)},{f(ey + 19)} C{f(x + 4 + o)},{f(ey + 15)} {f(x + 2)},{f(ey + 10)} {f(x + 2.5)},{f(ey + 3)} Z",
                        outline="thin")
    elif kind == "tear":
        with _Scale(k, cx + edx + 1, ey + 10 * k):
            colored("blue", drop_d(cx + edx + 1, ey + 10 * k, 2.8), outline="thin")
    elif kind == "sweat":
        with _Scale(k, cx + 0.30 * w, cy + 0.10 * w):   # on the forehead, clear of the ear
            colored("blue", drop_d(cx + 0.30 * w, cy + 0.10 * w, 3.4), outline="thin")
    elif kind in ("blush", "blush_strong"):
        strong = kind == "blush_strong"
        for sign in (-1, 1):
            bx, by = cx + sign * (edx + (1 if strong else 3) * k), ey + 8 * k
            add("red" if strong else "pink", ellipse_d(bx, by, (5.5 if strong else 5) * k, (3.2 if strong else 2.8) * k))
            # hatch lines: the blush cue survives in the one-colour fonts too
            feature(" ".join(f"M{f(bx + (dx - 1.2) * k)},{f(by + 1.6 * k)} L{f(bx + (dx + 1.2) * k)},{f(by - 1.6 * k)}"
                             for dx in ((-3, 0, 3) if strong else (-2.2, 2.2))))
    elif kind == "hearts":
        for x, y, r, rot in ((3, 50, 6.5, -15), (95, 42, 6, 15), (93, 96, 5, 10)):
            with _Scale(k * 0.9, x, y):
                colored("red", heart_d(x, y, r), rotate_about(rot, x, y), outline="thin")
    elif kind == "kiss_heart":
        x, y = cx + 0.44 * w, my - 6    # fully outside the jaw
        with _Scale(k, x, y):
            colored("red", heart_d(x, y, 4.5), rotate_about(15, x, y), outline="thin")
    elif kind == "halo":
        y = top - 5
        add("yellow", ellipse_d(cx, y, 0.34 * w, 0.085 * w) + " " + ellipse_d_rev(cx, y, 0.24 * w, 0.035 * w))
        add("ink", ellipse_d(cx, y, 0.34 * w, 0.085 * w))
    elif kind == "zzz":
        for x, y, sz in ((88, 34, 7), (97, 21, 9), (106, 6, 11)):   # clear of the ear
            feature(f"M{f(x - sz / 2)},{f(y - sz / 2)} L{f(x + sz / 2)},{f(y - sz / 2)} L{f(x - sz / 2)},{f(y + sz / 2)} L{f(x + sz / 2)},{f(y + sz / 2)}")
    elif kind == "paw_chin":   # 🤔: a paw at the chin
        _paw_mitten(cx - 0.14 * w, chin[1] - 5, 18, 22, 15)
    elif kind == "anger":      # 😡: an anger mark (💢) by the ear, so ink fonts keep the cue
        ax, ay = cx + 0.36 * w, cy + 0.02 * w
        feature(" ".join(f"M{f(ax + dx * 1.2)},{f(ay + dy * 1.2)} Q{f(ax + dx * 0.4)},{f(ay + dy * 0.4)} {f(ax + ex * 1.2)},{f(ay + ey2 * 1.2)}"
                         for dx, dy, ex, ey2 in ((-4, -1.5, -1.5, -4), (1.5, -4, 4, -1.5), (4, 1.5, 1.5, 4), (-1.5, 4, -4, 1.5))))


FACES = {
    "\U0001F602": dict(eyes="happy", mouth="laugh", extras=("tears_joy",)),           # 😂
    "\U0001F923": dict(eyes="happy", mouth="laugh", extras=("tears_joy",), tilt=-22),  # 🤣
    "\U0001F62D": dict(eyes="cry", mouth="wail", extras=("streams",)),                 # 😭
    "\U0001F618": dict(eyes="wink", mouth="kiss", extras=("kiss_heart",)),             # 😘
    "\U0001F970": dict(eyes="happy", mouth="smile", extras=("blush", "hearts")),       # 🥰
    "\U0001F60D": dict(eyes="heart", mouth="grin"),                                    # 😍
    "\U0001F60A": dict(eyes="happy", mouth="smile", extras=("blush",)),                # 😊
    "\U0001F601": dict(eyes="happy", mouth="teeth"),                                   # 😁
    "\U0001F97A": dict(eyes="big", mouth="frown"),                                     # 🥺
    "\U0001F605": dict(eyes="happy", mouth="grin", extras=("sweat",)),                 # 😅
    "☺": dict(eyes="relaxed", mouth="small", extras=("blush",)),                    # ☺
    "\U0001F644": dict(eyes="roll", mouth="flat"),                                     # 🙄
    "\U0001F606": dict(eyes="squint", mouth="laugh"),                                  # 😆
    "\U0001F609": dict(eyes="wink", mouth="smirk"),                                    # 😉
    "\U0001F642": dict(eyes="dot", mouth="smile"),                                     # 🙂
    "\U0001F633": dict(eyes="wide", mouth="o", extras=("blush_strong",)),              # 😳
    "\U0001F60E": dict(eyes="shades", mouth="smile"),                                  # 😎
    "\U0001F622": dict(eyes="worried", mouth="frown", extras=("tear",)),               # 😢
    "\U0001F621": dict(eyes="angry", mouth="frown", extras=("red_face", "anger")),             # 😡
    "\U0001F600": dict(eyes="tall", mouth="grin"),                                     # 😀
    "\U0001F634": dict(eyes="sleep", mouth="o", extras=("zzz",)),                      # 😴
    "\U0001F607": dict(eyes="happy", mouth="smile", extras=("halo",)),                 # 😇
    "\U0001F914": dict(eyes="think", mouth="hmm", extras=("paw_chin",)),               # 🤔
    "\U0001F98A": dict(eyes="dot", mouth="none", animal="fox"),                        # 🦊
    "\U0001F431": dict(eyes="tall", mouth="cat", animal="cat"),                        # 🐱
    "\U0001F436": dict(eyes="tall", mouth="pant", animal="dog"),                       # 🐶
    "\U0001F608": dict(eyes="sly", mouth="evil", animal="devil"),                      # 😈
    "\U0001F480": dict(eyes="socket", mouth="skull", animal="skel"),                   # 💀
    "\U0001F47F": dict(eyes="angry", mouth="snarl", animal="devil"),                   # 👿
}

for _ch, _kw in FACES.items():
    GLYPHS[_ch] = (lambda kw: lambda: (emoji_face(**kw), "")[1])(_kw)


@glyph("❤")
def _heart():                                                       # ❤
    colored("red", heart_d(50, 70, 30))
    return ""


GLYPHS["♥"] = GLYPHS["❤"]                                 # ♥


@glyph("\U0001F495")
def _two_hearts():                                                  # 💕
    colored("red", heart_d(40, 80, 21), rotate_about(-12, 40, 80))
    colored("red", heart_d(74, 48, 14), rotate_about(14, 74, 48))
    return ""


@glyph("\U0001F494")
def _broken_heart():                                                # 💔
    colored("red", heart_d(50, 70, 30))
    feature("M50,55 L44,66 L54,74 L46,84 L50,97")
    add("cut", "M50,55 L44,66 L54,74 L46,84 L50,97 L52,97 L48,84 L56,74 L46,66 L52,55 Z")
    return ""


@glyph("✨")
def _sparkles():                                                    # ✨
    colored("yellow", sparkle_d(40, 74, 26))
    colored("yellow", sparkle_d(76, 40, 13))
    colored("yellow", sparkle_d(78, 92, 9))
    return ""


@glyph("⭐")
def _star():                                                        # ⭐
    colored("yellow", star_d(50, 72, 34))
    return ""


@glyph("\U0001F525")
def _fire():                                                        # 🔥
    outer = ("M50,106 C30,106 20,92 22,76 C24,62 34,56 34,44 C42,50 44,58 44,64 C48,52 52,40 48,26 "
             "C62,34 72,48 70,62 C74,58 76,52 76,48 C84,58 82,72 80,80 C78,96 66,106 50,106 Z")
    inner = "M50,102 C40,102 34,94 36,84 C38,76 44,72 44,64 C52,70 54,76 54,82 C58,78 60,74 60,70 C66,78 66,86 64,92 C62,98 56,102 50,102 Z"
    colored("red", outer)
    colored("yellow", inner, outline="thin")
    return ""


@glyph("\U0001F4AF")
def _hundred():                                                     # 💯
    # Red pen ("redpen"): everyone knows 💯 as red; in ink it read as the text "100".
    tf = Transform().translate(50, 105).skew(math.radians(-8), 0).translate(-50, -105)   # a little italic
    add("redpen", "M12,56 L22,46 L22,90 " + ellipse_d(46, 68, 10, 22) + " " + ellipse_d(76, 68, 10, 22) +
        " M10,100 C30,96 60,96 90,98 M14,108 C34,104 60,104 86,106", tf)
    return ""


@glyph("\U0001F389")
def _party():                                                       # 🎉
    colored("yellow", "M14,106 L34,52 L68,86 Z")
    add("inkfill", ellipse_d(51, 69, 3, 19), rotate_about(-45, 51, 69))           # the cone's open end
    feature("M24,79 L42,94 M29,65 L54,88")
    for x, y, r, role in ((58, 34, 4, "red"), (78, 50, 3.5, "blue"), (86, 30, 3, "green"), (66, 16, 3, "yellow")):
        colored(role, ellipse_d(x, y, r, r), outline="thin")
    feature("M46,46 C44,34 54,30 50,18 M60,62 C70,58 74,66 86,62 M66,72 C78,74 80,82 92,80")
    return ""


@glyph("✅")
def _check_box():                                                   # ✅
    colored("green", rrect_d(18, 40, 82, 104, 12))
    feature("M30,72 L45,88 L71,54")   # dark tick: a white one would sit under the green layer
    return ""


@glyph("✔")
def _check():                                                       # ✔
    return "M18,72 L40,98 L84,38"


def _paw_mitten(cx, cy, w, h, deg=0):
    """Paw seen from the front: rounded mitten, three toe creases, a pink pad."""
    tf = rotate_about(deg, cx, cy)
    colored("fur", rrect_d(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, w * 0.45), tf)
    feature(" ".join(f"M{f(cx + k * w / 6)},{f(cy - h / 2)} L{f(cx + k * w / 6)},{f(cy - h / 2 + h * 0.18)}"
                     for k in (-1.5, 0, 1.5)), tf)
    add("bean", ellipse_d(cx, cy + h * 0.12, w * 0.24, h * 0.14), tf)


@glyph("\U0001F44D")
def _thumbs_up():                                                   # 👍
    if OPTS["animal"] == "skel":
        _skel_hands("thumb")
        return ""
    # The whole animal is the thumbs-up: its body is the fist and its tail, held
    # straight up, is the thumb (for a cat, tail-up is also a friendly hello).
    # A drawn paw-fist read as a "like" button.
    if OPTS["detail"]:
        return _rich_thumbs_up() or ""
    cat = OPTS["animal"] == "cat"
    body = "M64,79 C79,81 84,93 78,104 L40,104 C22,104 20,64 44,64 L62,64"
    colored("fur", body + " L64,79 Z", outline=None)
    add("ink", body)
    add("ink", "M58,104 L58,96 M68,104 L68,96")                     # front legs, tucked
    if cat:
        colored("fur", "M31,68 C27,52 28,36 35,27 C39,22 47,23 45,30 C41,38 40,52 43,68 Z")   # tail up, hooked tip
    else:
        tail(37, 68, -96, 0.66, flip=True)                         # bushy tail straight up
    hd, chin = head(75, {"cat": 61, "dog": 60}.get(OPTS["animal"], 58), 30)   # head sits on the chest
    add("ink", hd)
    return ""


def _limb(x0, y0, x1, y1, r=4.2, outline="ink"):
    """A fur-filled arm (capsule) from shoulder (x0, y0) to paw (x1, y1)."""
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * r, dx / n * r
    d = (f"M{f(x0 + nx)},{f(y0 + ny)} L{f(x1 + nx)},{f(y1 + ny)} A{f(r)},{f(r)} 0 0,0 {f(x1 - nx)},{f(y1 - ny)} "
         f"L{f(x0 - nx)},{f(y0 - ny)} A{f(r)},{f(r)} 0 0,0 {f(x0 + nx)},{f(y0 + ny)} Z")
    colored("fur", d, outline=outline)


def _posing_animal(pose):
    """The whole animal acts out the hand emoji (like 👍): sitting up, front view,
    arms placed for the gesture. Skin tones recolour it like the coats."""
    cat = OPTS["animal"] == "cat"
    body = "M37,53 C25,68 24,98 34,104 L66,104 C76,98 75,68 63,53"
    colored("fur", body + " Z", outline=None)
    add("ink", body)
    add("light", ellipse_d(50, 84, 9, 13))                          # chest
    for x in (41, 59):                                              # feet
        colored("fur", ellipse_d(x, 102, 6, 3.6))
    if cat:
        tail(66, 100, -25, 0.5)
    else:
        tail(64, 101, -18, 0.52)
    if pose == "pray":       # paws pressed together, tall, raised to the chin
        _limb(39, 63, 47, 70)
        _limb(61, 63, 53, 70)
        colored("fur", ellipse_d(47.7, 64, 3.5, 9.5))
        colored("fur", ellipse_d(52.3, 64, 3.5, 9.5))
    elif pose == "clap":     # paws almost together, tilted apart (mid-clap), rays above
        _limb(39, 62, 45, 73)
        _limb(61, 62, 55, 73)
        colored("fur", ellipse_d(45.5, 67, 3.8, 8), rotate_about(-20, 45.5, 67))
        colored("fur", ellipse_d(54.5, 67, 3.8, 8), rotate_about(20, 54.5, 67))
        feature("M44,57 L41,53 M50,56 L50,51 M56,57 L59,53")
    elif pose == "wave":     # one paw raised high, waving
        _limb(42, 62, 42, 97)                      # resting leg down to the ground
        _limb(64, 62, 79, 40)                      # from the shoulder, outside the head
        colored("fur", ellipse_d(81, 36, 6, 7), rotate_about(35, 81, 36))
        feature("M90,26 Q96,34 91,43")
    hd, chin = head(50, 32, 34)
    add("ink", hd)


# ---- detailed animals for the display cuts ----
# OPTS["detail"] (on for the display cuts, off for the Text cuts) swaps the
# simple gesture animals for detailed ones: richer heads (fox cheek ruffs, inner
# ears, eyes with an iris and a highlight, shiny nose, cat stripes and whiskers),
# bodies with a tufted chest ruff, haunches, legs with toes, fox "socks", a real
# tail and shading. Colour roles: shade (darker fur), sock (fox legs, Siamese
# points), iris (eye colour, per animal).

IRIS = {"fox": "#d9932b", "cat": "#8fbf4f", "dog": "#7a4a22", "devil": "#f2c94c", "skel": "#8fe3ff"}


def _rich_head(cx, cy, w):
    """Detailed head with face. Draws its fills, features and outline; returns (d, chin)."""
    if OPTS["animal"] == "dog":
        return _rich_dog_head(cx, cy, w)
    if OPTS["animal"] == "devil":
        return _rich_devil_head(cx, cy, w)
    if OPTS["animal"] == "skel":
        return _rich_skull(cx, cy + 0.12 * w, w)
    cat = OPTS["animal"] == "cat"
    l, r = cx - w / 2, cx + w / 2
    eh = (0.62 if cat else 0.5) * w
    if cat:
        d, chin = fox_head_d(cx, cy, w, 0.62)
    else:
        d = (f"M{f(l)},{f(cy)}" + ears(l, r, cy, eh) +
             f" L{f(r + 0.05 * w)},{f(cy + 0.22 * w)} L{f(r - 0.02 * w)},{f(cy + 0.27 * w)} L{f(r + 0.03 * w)},{f(cy + 0.36 * w)}"
             f" L{f(cx + 0.2 * w)},{f(cy + 0.52 * w)} C{f(cx + 0.1 * w)},{f(cy + 0.64 * w)} {f(cx + 0.04 * w)},{f(cy + 0.68 * w)} {f(cx)},{f(cy + 0.7 * w)}"
             f" C{f(cx - 0.04 * w)},{f(cy + 0.68 * w)} {f(cx - 0.1 * w)},{f(cy + 0.64 * w)} {f(cx - 0.2 * w)},{f(cy + 0.52 * w)}"
             f" L{f(l - 0.03 * w)},{f(cy + 0.36 * w)} L{f(l + 0.02 * w)},{f(cy + 0.27 * w)} L{f(l - 0.05 * w)},{f(cy + 0.22 * w)} Z")
        chin = (cx, cy + 0.7 * w)
    add("fur", d)
    add("ink", d)
    ey, edx = cy + (0.2 if cat else 0.26) * w, 0.2 * w
    if cat:
        add("light", ellipse_d(cx, cy + 0.44 * w, 0.2 * w, 0.13 * w))                     # muzzle
        for dx in (-0.07, 0, 0.07):                                                        # forehead "M"
            x = cx + dx * w
            add("shade", f"M{f(x - 0.025 * w)},{f(cy + 0.0 * w)} L{f(x)},{f(cy + 0.13 * w)} L{f(x + 0.025 * w)},{f(cy)} Z")
        for sign in (-1, 1):                                                               # cheek stripes
            x = cx + sign * 0.44 * w
            add("shade", f"M{f(x)},{f(cy + 0.28 * w)} L{f(x - sign * 0.12 * w)},{f(cy + 0.31 * w)} L{f(x)},{f(cy + 0.34 * w)} Z")
    else:
        add("light", f"M{f(l + 0.02 * w)},{f(cy + 0.3 * w)} Q{f(cx - 0.22 * w)},{f(cy + 0.33 * w)} {f(cx - 0.1 * w)},{f(cy + 0.46 * w)} "
                     f"Q{f(cx)},{f(cy + 0.5 * w)} {f(cx + 0.1 * w)},{f(cy + 0.46 * w)} Q{f(cx + 0.22 * w)},{f(cy + 0.33 * w)} {f(r - 0.02 * w)},{f(cy + 0.3 * w)} "
                     f"L{f(cx + 0.2 * w)},{f(cy + 0.52 * w)} C{f(cx + 0.1 * w)},{f(cy + 0.64 * w)} {f(cx + 0.04 * w)},{f(cy + 0.68 * w)} {f(cx)},{f(cy + 0.7 * w)} "
                     f"C{f(cx - 0.04 * w)},{f(cy + 0.68 * w)} {f(cx - 0.1 * w)},{f(cy + 0.64 * w)} {f(cx - 0.2 * w)},{f(cy + 0.52 * w)} Z")
        h = eh * 1.15                                                                      # inner ears
        for a, b, sign in ((l, l + 0.4 * w, 1), (r, r - 0.4 * w, -1)):
            apex = a + sign * 0.06 * w
            tri = (f"M{f(a + sign * 0.09 * w)},{f(cy - 0.02 * w)} L{f(apex + sign * 0.05 * w)},{f(cy - 0.62 * h)} "
                   f"L{f(b - sign * 0.07 * w)},{f(cy - 0.02 * w)} Z")
            add("light", tri)
            add("thin", f"M{f(a + sign * 0.17 * w)},{f(cy - 0.03 * w)} L{f(apex + sign * 0.1 * w)},{f(cy - 0.35 * h)} "
                        f"M{f(b - sign * 0.14 * w)},{f(cy - 0.03 * w)} L{f(apex + sign * 0.14 * w)},{f(cy - 0.3 * h)}")
        add("thin", f"M{f(cx - 0.05 * w)},{f(cy + 0.03 * w)} L{f(cx - 0.03 * w)},{f(cy + 0.1 * w)} "
                    f"M{f(cx + 0.05 * w)},{f(cy + 0.03 * w)} L{f(cx + 0.03 * w)},{f(cy + 0.1 * w)}")     # brow fur
    for sign in (-1, 1):                                                                   # eyes
        x = cx + sign * edx
        rot = rotate_about(-sign * (8 if cat else 20), x, ey)
        rx, ry = (0.085 * w, 0.075 * w) if cat else (0.09 * w, 0.055 * w)
        add("iris", ellipse_d(x, ey, rx, ry), rot)
        add("thin", ellipse_d(x, ey, rx, ry), rot)
        add("inkfill", ellipse_d(x, ey, 0.028 * w, ry * 0.9), rot)                         # slit pupil
        hl = ellipse_d(x - 0.03 * w, ey - 0.025 * w, 0.017 * w, 0.017 * w)
        add("light", hl)
        add("cut", hl)
    ny = cy + (0.38 if cat else 0.47) * w                                                  # nose
    if cat:
        add("bean", f"M{f(cx - 0.05 * w)},{f(ny - 0.025 * w)} L{f(cx + 0.05 * w)},{f(ny - 0.025 * w)} L{f(cx)},{f(ny + 0.035 * w)} Z")
        my = ny + 0.04 * w
        add("thin", f"M{f(cx)},{f(my - 0.01 * w)} L{f(cx)},{f(my + 0.03 * w)} "
                    f"M{f(cx - 0.08 * w)},{f(my + 0.04 * w)} Q{f(cx - 0.04 * w)},{f(my + 0.08 * w)} {f(cx)},{f(my + 0.03 * w)} "
                    f"Q{f(cx + 0.04 * w)},{f(my + 0.08 * w)} {f(cx + 0.08 * w)},{f(my + 0.04 * w)}")
        for sign in (-1, 1):
            for k, dy in enumerate((-0.03, 0.01, 0.05)):
                add("thin", f"M{f(cx + sign * 0.18 * w)},{f(ny + dy * w)} Q{f(cx + sign * 0.4 * w)},{f(ny + (dy - 0.03) * w)} "
                            f"{f(cx + sign * (0.62 - 0.04 * k) * w)},{f(ny + (dy * 2.2) * w)}")
    else:
        add("inkfill", ellipse_d(cx, ny, 0.075 * w, 0.05 * w))
        hl = ellipse_d(cx - 0.025 * w, ny - 0.015 * w, 0.02 * w, 0.012 * w)
        add("light", hl)
        add("cut", hl)
        my = ny + 0.06 * w
        add("thin", f"M{f(cx)},{f(ny + 0.04 * w)} L{f(cx)},{f(my)} "
                    f"M{f(cx - 0.07 * w)},{f(my + 0.03 * w)} Q{f(cx - 0.03 * w)},{f(my + 0.05 * w)} {f(cx)},{f(my)} "
                    f"Q{f(cx + 0.03 * w)},{f(my + 0.05 * w)} {f(cx + 0.07 * w)},{f(my + 0.03 * w)}")
    return d, chin


def _rich_dog_head(cx, cy, w):
    """Detailed puppy head: floppy ears, broad jaw, white muzzle, round brown eyes with a
    highlight, big shiny nose, a smile and a few fur strokes."""
    d, chin = fox_head_d(cx, cy, w, 0.5)
    add("fur", d)
    add("ink", d)
    add("light", ellipse_d(cx, cy + 0.42 * w, 0.24 * w, 0.17 * w))                     # muzzle
    add("shade", ellipse_d(cx, cy + 0.1 * w, 0.06 * w, 0.12 * w))                       # brow stripe
    ey, edx = cy + 0.22 * w, 0.19 * w
    for sign in (-1, 1):
        x = cx + sign * edx
        add("iris", ellipse_d(x, ey, 0.075 * w, 0.08 * w))
        add("thin", ellipse_d(x, ey, 0.075 * w, 0.08 * w))
        add("inkfill", ellipse_d(x, ey + 0.005 * w, 0.045 * w, 0.05 * w))             # round pupil
        hl = ellipse_d(x - 0.025 * w, ey - 0.025 * w, 0.018 * w, 0.018 * w)
        add("light", hl)
        add("cut", hl)
        add("thin", f"M{f(x - sign * 0.06 * w)},{f(ey - 0.12 * w)} Q{f(x)},{f(ey - 0.15 * w)} {f(x + sign * 0.07 * w)},{f(ey - 0.11 * w)}")
    ny = cy + 0.37 * w
    add("inkfill", f"M{f(cx - 0.085 * w)},{f(ny - 0.02 * w)} C{f(cx - 0.085 * w)},{f(ny - 0.07 * w)} {f(cx + 0.085 * w)},{f(ny - 0.07 * w)} "
                   f"{f(cx + 0.085 * w)},{f(ny - 0.02 * w)} C{f(cx + 0.085 * w)},{f(ny + 0.03 * w)} {f(cx + 0.03 * w)},{f(ny + 0.06 * w)} "
                   f"{f(cx)},{f(ny + 0.06 * w)} C{f(cx - 0.03 * w)},{f(ny + 0.06 * w)} {f(cx - 0.085 * w)},{f(ny + 0.03 * w)} "
                   f"{f(cx - 0.085 * w)},{f(ny - 0.02 * w)} Z")
    hl = ellipse_d(cx - 0.03 * w, ny - 0.035 * w, 0.025 * w, 0.014 * w)
    add("light", hl)
    add("cut", hl)
    my = ny + 0.08 * w
    add("thin", f"M{f(cx)},{f(ny + 0.06 * w)} L{f(cx)},{f(my)} "
                f"M{f(cx - 0.11 * w)},{f(my + 0.02 * w)} Q{f(cx - 0.055 * w)},{f(my + 0.07 * w)} {f(cx)},{f(my)} "
                f"Q{f(cx + 0.055 * w)},{f(my + 0.07 * w)} {f(cx + 0.11 * w)},{f(my + 0.02 * w)}")
    for sign in (-1, 1):                                                                # cheek fur
        add("thin", f"M{f(cx + sign * 0.36 * w)},{f(cy + 0.3 * w)} L{f(cx + sign * 0.31 * w)},{f(cy + 0.34 * w)}")
    return d, chin


def _rich_devil_head(cx, cy, w):
    """Detailed devil head: curved horns with ridges, pointed chin with a little goatee,
    yellow slit-pupil eyes under sly brows, a wide grin with fangs, cheek shading."""
    d, chin = fox_head_d(cx, cy, w, 0.5)
    add("fur", d)
    add("ink", d)
    add("shade", f"M{f(cx - 0.05 * w)},{f(chin[1] - 0.1 * w)} L{f(cx + 0.05 * w)},{f(chin[1] - 0.1 * w)} "
                 f"L{f(cx)},{f(chin[1] + 0.1 * w)} Z")                                      # goatee
    add("thin", f"M{f(cx - 0.05 * w)},{f(chin[1] - 0.1 * w)} L{f(cx)},{f(chin[1] + 0.1 * w)} L{f(cx + 0.05 * w)},{f(chin[1] - 0.1 * w)}")
    for sign in (-1, 1):
        add("shade", ellipse_d(cx + sign * 0.3 * w, cy + 0.38 * w, 0.08 * w, 0.05 * w))   # cheeks
    ey, edx = cy + 0.24 * w, 0.18 * w
    for sign in (-1, 1):
        x = cx + sign * edx
        rot = rotate_about(-sign * 22, x, ey)
        eye = (f"M{f(x - 0.1 * w)},{f(ey - 0.02 * w)} L{f(x + 0.1 * w)},{f(ey - 0.02 * w)} "
               f"Q{f(x + 0.09 * w)},{f(ey + 0.07 * w)} {f(x)},{f(ey + 0.07 * w)} Q{f(x - 0.09 * w)},{f(ey + 0.07 * w)} {f(x - 0.1 * w)},{f(ey - 0.02 * w)} Z")
        add("iris", eye, rot)
        add("thin", eye, rot)
        add("inkfill", ellipse_d(x, ey + 0.025 * w, 0.02 * w, 0.042 * w), rot)            # slit pupil
        add("inkfill", f"M{f(x - sign * 0.05 * w)},{f(ey - 0.07 * w)} L{f(x + sign * 0.13 * w)},{f(ey - 0.15 * w)} "
                       f"L{f(x + sign * 0.12 * w)},{f(ey - 0.11 * w)} Z")                       # brow
    ny = cy + 0.42 * w
    for sign in (-1, 1):
        add("inkfill", ellipse_d(cx + sign * 0.03 * w, ny, 0.018 * w, 0.013 * w))
    gy, a = cy + 0.5 * w, 0.17 * w
    add("inkfill", f"M{f(cx - a)},{f(gy - 0.03 * w)} Q{f(cx)},{f(gy + 0.08 * w)} {f(cx + a)},{f(gy - 0.03 * w)} "
                   f"Q{f(cx)},{f(gy + 0.14 * w)} {f(cx - a)},{f(gy - 0.03 * w)} Z")
    for sign in (-1, 1):
        xf = cx + sign * 0.07 * w
        fang = f"M{f(xf - 0.025 * w)},{f(gy + 0.015 * w)} L{f(xf + 0.025 * w)},{f(gy + 0.015 * w)} L{f(xf)},{f(gy + 0.065 * w)} Z"
        add("light", fang)
        add("cut", fang)
    return d, chin


def _rich_skull(cx, cy, w):
    """Detailed skull head: hollow ears, deep eye sockets with a glowing point, a nose hole,
    cheekbones, a jaw line and a row of teeth, a crack on the cranium."""
    d, chin = fox_head_d(cx, cy, w, 0.62)
    add("fur", d)
    add("ink", d)
    ey, edx = cy + 0.12 * w, 0.19 * w
    for sign in (-1, 1):
        x = cx + sign * edx
        add("inkfill", ellipse_d(x, ey, 0.12 * w, 0.13 * w), rotate_about(sign * 12, x, ey))
        g = ellipse_d(x + sign * 0.01 * w, ey + 0.01 * w, 0.03 * w, 0.03 * w)
        add("iris", g)
        add("cut", g)
        add("shade", f"M{f(cx + sign * 0.3 * w)},{f(cy + 0.36 * w)} Q{f(cx + sign * 0.36 * w)},{f(cy + 0.3 * w)} "
                     f"{f(cx + sign * 0.42 * w)},{f(cy + 0.28 * w)} L{f(cx + sign * 0.4 * w)},{f(cy + 0.38 * w)} Z")   # cheekbone
    ny = cy + 0.38 * w
    add("inkfill", f"M{f(cx)},{f(ny + 0.05 * w)} L{f(cx - 0.05 * w)},{f(ny - 0.02 * w)} Q{f(cx - 0.045 * w)},{f(ny - 0.055 * w)} {f(cx)},{f(ny - 0.03 * w)} "
                   f"Q{f(cx + 0.045 * w)},{f(ny - 0.055 * w)} {f(cx + 0.05 * w)},{f(ny - 0.02 * w)} Z")
    ty = cy + 0.49 * w
    colored("light", rrect_d(cx - 0.16 * w, ty - 0.035 * w, cx + 0.16 * w, ty + 0.035 * w, 0.01 * w), outline="thin")
    add("thin", " ".join(f"M{f(cx + j * 0.064 * w)},{f(ty - 0.035 * w)} L{f(cx + j * 0.064 * w)},{f(ty + 0.035 * w)}" for j in (-2, -1, 0, 1, 2)))
    add("thin", f"M{f(cx + 0.08 * w)},{f(cy - 0.02 * w)} L{f(cx + 0.11 * w)},{f(cy + 0.04 * w)} L{f(cx + 0.08 * w)},{f(cy + 0.08 * w)}")   # crack
    return d, chin


def _ribs(cx, top, n=4, w=11):
    """Ribcage lines over a chest: curved ribs either side of a breastbone."""
    add("thin", f"M{f(cx)},{f(top)} L{f(cx)},{f(top + 4.2 * n)}")
    for j in range(n):
        y = top + 1.5 + j * 4.2
        ww = w * (1 - 0.12 * j)
        for sign in (-1, 1):
            add("thin", f"M{f(cx)},{f(y)} Q{f(cx + sign * ww * 0.8)},{f(y - 1.5)} {f(cx + sign * ww)},{f(y + 2.5)}")


def _palm(x, y, r, deg=0):
    """Raised paw seen palm-on: fur paw, a main pad and four toe beans."""
    tf = rotate_about(deg, x, y)
    colored("fur", ellipse_d(x, y, r, 1.12 * r), tf, outline="thin")
    add("bean", ellipse_d(x, y + 0.3 * r, 0.42 * r, 0.3 * r), tf)
    for a in (-58, -20, 20, 58):
        t = math.radians(a)
        bx, by = x + 0.64 * r * math.sin(t), y - 0.05 * r - 0.64 * r * math.cos(t)
        add("bean", ellipse_d(bx, by, 0.15 * r, 0.19 * r), tf.transform(rotate_about(a, bx, by)))


def _rich_limb(x0, y0, x1, y1, r=4.4):
    """Detailed front leg from shoulder to wrist: fur with a darker 'sock' near the paw.
    Small parts use the fine pen: the 3.2 line swallowed paws only 7-9 units wide. The
    outline is open at the shoulder (sides + wrist only): a closed capsule's round end
    showed on the body as a crude tube."""
    _limb(x0, y0, x1, y1, r, outline=None)
    dx0, dy0 = x1 - x0, y1 - y0
    n0 = math.hypot(dx0, dy0) or 1
    px, py = -dy0 / n0 * r, dx0 / n0 * r
    add("thin", f"M{f(x0 + px)},{f(y0 + py)} L{f(x1 + px)},{f(y1 + py)} A{f(r)},{f(r)} 0 0,0 {f(x1 - px)},{f(y1 - py)} "
                f"L{f(x0 - px)},{f(y0 - py)}")
    mx, my = x0 + (x1 - x0) * 0.72, y0 + (y1 - y0) * 0.72
    dx, dy = x1 - mx, y1 - my
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * r, dx / n * r
    add("sock", f"M{f(mx + nx)},{f(my + ny)} L{f(x1 + nx)},{f(y1 + ny)} A{f(r)},{f(r)} 0 0,0 {f(x1 - nx)},{f(y1 - ny)} "
                f"L{f(mx - nx)},{f(my - ny)} Z")


def _paw_up(x, y, w, h, deg=0, toes=3, taper=0.33):
    """Upright front paw, toes up: narrow at the wrist, swelling to a rounded toe end
    with plump toe bumps, curved sides (a rectangle with bumps read as a block)."""
    tf = rotate_about(deg, x, y)
    yt, yb = y - h / 2, y + h / 2
    half_top, half_wrist = w / 2, w * taper
    rr = w / (2 * toes)
    toe_y = yt + rr * 1.05
    d = (f"M{f(x - half_wrist)},{f(yb)} C{f(x - half_wrist - 0.04 * w)},{f(y + 0.15 * h)} "
         f"{f(x - half_top - 0.06 * w)},{f(y - 0.05 * h)} {f(x - half_top)},{f(toe_y)}")
    for i in range(toes):
        x1 = x - half_top + (i + 1) * 2 * rr
        d += f" A{f(rr)},{f(rr * 1.15)} 0 0,1 {f(x1)},{f(toe_y)}"
    d += (f" C{f(x + half_top + 0.06 * w)},{f(y - 0.05 * h)} {f(x + half_wrist + 0.04 * w)},{f(y + 0.15 * h)} "
          f"{f(x + half_wrist)},{f(yb)} Q{f(x)},{f(yb + 0.06 * h)} {f(x - half_wrist)},{f(yb)} Z")
    colored("sock", d, tf, outline="thin")
    add("thin", " ".join(f"M{f(x - half_top + i * 2 * rr)},{f(toe_y + rr * 0.1)} "
                         f"Q{f(x - half_top + i * 2 * rr + 0.02 * w)},{f(toe_y + rr * 1.2)} "
                         f"{f(x - half_top + i * 2 * rr)},{f(toe_y + rr * 2.0)}"
                         for i in range(1, toes)), tf)


def _side_paw(x, y, rx, ry, deg=0, toes=2):
    """Paw seen from the side or back: sock-coloured oval with toe creases."""
    tf = rotate_about(deg, x, y)
    colored("sock", ellipse_d(x, y, rx, ry), tf, outline="thin")
    for k in range(1, toes + 1):
        t = -ry + 2 * ry * k / (toes + 1)
        add("thin", f"M{f(x - rx)},{f(y + t)} L{f(x - rx * 0.45)},{f(y + t)}", tf)


def _rich_sitting(pose):
    """Detailed sitting animal acting out a hand emoji (🙏 👏 👋) or just sitting (None)."""
    PAINTER[0] = True
    cat = OPTS["animal"] == "cat"
    left = "M36,52 C29,60 27,71 28,82 C29,89 25,94 24,99"
    right = "M64,52 C71,60 73,71 72,82 C71,89 75,94 76,99"
    colored("fur", left + " C24,104 30,105 50,105 C70,105 76,104 76,99 C75,94 71,89 72,82 C73,71 71,60 64,52 Z", outline=None)
    add("ink", left)
    add("ink", right)
    for sign in (-1, 1):                                                            # haunches
        x = 50 + sign * 22
        add("shade", f"M{f(x)},{f(82)} C{f(x - sign * 8)},{f(84)} {f(x - sign * 10)},{f(95)} {f(x - sign * 8)},{f(104)} "
                     f"L{f(x + sign * 2)},{f(104)} C{f(x + sign * 4)},{f(96)} {f(x + sign * 2)},{f(88)} {f(x)},{f(82)} Z")
        add("thin", f"M{f(x)},{f(82)} C{f(x - sign * 8)},{f(84)} {f(x - sign * 10)},{f(95)} {f(x - sign * 8)},{f(103)}")
        add("thin", f"M{f(x - sign * 2)},{f(60)} L{f(x - sign * 4)},{f(65)} M{f(x + sign * 1)},{f(70)} L{f(x - sign * 1)},{f(75)}")
    add("shade", ellipse_d(50, 57, 10, 3))                                          # under the chin
    add("light", "M40,55 C37,65 39,77 44,85 L46,81 L48,88 L50,83 L52,88 L54,81 L56,85 C61,77 63,65 60,55 Z")   # chest ruff
    if OPTS["animal"] == "skel":
        _ribs(50, 60, 4, 10)
    else:
        add("thin", "M44,64 L46,68 M56,64 L54,68")                                 # chest tufts
    add("thin", "M38,104.6 C45,105.2 55,105.2 62,104.6")                             # ground line between the feet
    for x in (31, 69):                                                              # hind feet
        _side_paw(x, 102, 7.5, 3.4, 0, 0)
        if cat:   # toe lines on the fox's dark feet only added clutter
            add("thin", f"M{f(x - 3)},{f(100)} L{f(x - 3)},{f(104)} M{f(x + 1)},{f(100)} L{f(x + 1)},{f(104)}")
    if cat:
        colored("sock", "M70,101 C84,102 90,92 87,80 C86,74 91,72 93,78 C96,92 88,106 70,105 Z", outline="thin")
        for t in ((88, 84), (90, 93), (84, 100)):
            add("shade", ellipse_d(t[0], t[1], 3.2, 1.4), rotate_about(-60, t[0], t[1]))
        for x, y in ((31, 70), (69, 70), (30, 78), (70, 78)):                       # body stripes
            add("shade", f"M{f(x - 4)},{f(y)} Q{f(x)},{f(y - 2)} {f(x + 4)},{f(y)} Q{f(x)},{f(y + 1)} {f(x - 4)},{f(y)} Z")
    else:
        tail(72, 97, -58, 0.62)                                                     # bushy tail curling up at the side
    if pose is None:
        for x in (44, 56):
            _rich_limb(x, 72, x, 98, 4.2)
            _side_paw(x, 100, 5, 3.2, 0, 2)
    elif pose == "pray":       # paws pressed together under the chin, toes up
        _rich_limb(39, 66, 46, 78, 4.2)
        _rich_limb(61, 66, 54, 78, 4.2)
        _paw_up(46, 70, 8, 17, 4, 2)       # lower: the toe tips hid under the chin
        _paw_up(54, 70, 8, 17, -4, 2)
    elif pose == "wave":       # one paw raised, palm out, the other resting
        _rich_limb(44, 72, 44, 98, 4.2)
        _side_paw(44, 100, 5, 3.2, 0, 2)
        _rich_limb(64, 62, 79, 42, 4.4)    # from the shoulder, outside the head (it grew from the throat)
        _palm(82, 36, 7, 25)
        feature("M91,24 Q98,34 92,44 M95,19 Q103,34 96,49")            # both arcs outside the paw
    _rich_head(50, 30 if not cat else 33, 38 if not cat else 40)


def _rich_clap_side():
    """Detailed 👏, side-on: the animal sits up on its haunches facing right, head turned
    to us, both front paws reaching forward and meeting in front of the chest, one from
    above and one from below, with an impact star between them and motion marks."""
    PAINTER[0] = True
    cat = OPTS["animal"] == "cat"
    # tail behind, on the ground
    if cat:
        colored("sock", "M30,101 C18,102 10,96 11,86 C11,82 15,81 16,85 C16,93 21,97 30,97 Z", outline="thin")
        for x, y in ((14, 90), (19, 97)):
            add("shade", ellipse_d(x, y, 2.6, 1.3), rotate_about(-50, x, y))
    else:
        tail(32, 101, 190, 0.66, flip=True)
    # far front leg (in shadow) reaching up to the upper paw
    add("shade", "M48,56 C56,52 63,51 68,52 L68,59 C62,58 55,59 49,63 Z")
    add("thin", "M48,56 C56,52 63,51 68,52 M68,59 C62,58 55,59 49,63")
    # body: back, rump on the ground, thigh, chest
    body = ("M36,52 C28,60 24,74 26,88 C27,96 30,101 36,104 L70,104 C73,104 74,101 71,99 "
            "C68,97 63,97 61,96 C64,90 64,82 60,76 C62,70 62,62 58,54 Z")
    colored("fur", body, outline=None)
    add("shade", "M40,78 C50,74 60,80 61,92 C59,98 52,100 44,99 C38,96 36,86 40,78 Z")   # thigh
    add("ink", body)
    add("thin", "M40,79 C49,75 59,80 61,91 M30,64 L28,68 M33,58 L31,62")
    add("light", "M52,56 C57,58 59,61 58,64 L55,62 L53,64.5 L51,62 Z")                # chest tuft above the arm
    if not cat:
        add("sock", "M61,96 C64,97 68,97 71,99 C74,101 73,104 70,104 L62,104 Z")       # dark hind foot
    add("thin", "M66,100 L66,104 M69,100 L69,103")
    # near front leg down to the lower paw
    _rich_limb(48, 66, 66, 74, 4.4)
    # paws: upper (far) palm down, lower (near) palm up, about to meet
    _paw_up(71, 56.5, 9, 11.5, 106, 3, taper=0.26)                                    # tipped toward each other
    _paw_up(71, 74.5, 9, 11.5, 74, 3, taper=0.26)
    colored("yellow", sparkle_d(80, 65.5, 6.5), outline="thin")                       # the clap
    feature("M88,60 L92,57 M89,65.5 L94,65.5 M88,71 L92,74")                          # sound rays
    feature("M64,47 Q71,44 78,47 M64,84 Q71,87 78,84")                                # paws moving together
    _rich_head(47, 30 if not cat else 33, 34 if not cat else 36)


def _rich_thumbs_up():
    """Detailed 👍: the animal standing side-on, tail straight up as the thumb (the cat's
    friendly "tail up"). Drawn as one organic outline (back, rump, chest, belly, legs
    with elbow and hock), far legs in shadow behind, fur strokes, a tapering tail."""
    PAINTER[0] = True
    cat = OPTS["animal"] == "cat"
    # far legs first (in shadow, partly hidden by the body)
    # far legs in a walking stance (front one forward, hind one back), not parallel posts
    fwd, back = Transform().translate(4, 0), Transform().translate(-3, 0)
    far_front = "M58,78 L59,92 C59,96 60,99 62,101 C63,103 61,104 58,104 L55,104 C54,101 55,97 55,94 L53,80"
    far_hind = ("M44,80 C45,86 45,90 44,94 L43,99 C43,101 45,102 47,103 C48,104 46,104 42,104 L39,104 "
                "C38,102 39,99 40,96 C38,90 37,86 37,82")
    add("shade", far_front + " Z", fwd)
    add("thin", far_front, fwd)
    add("shade", far_hind + " Z", back)
    add("thin", far_hind, back)
    # tail, rising from the rump
    if cat:
        tl = ("M21,67 C16,52 17,37 23,27 C26,21 32,18 36,21 C39,24 37,28 34,27 C31,26 29,29 28,33 "
              "C25,43 26,55 30,65 Z")
        colored("sock", tl, outline="thin")
        for y, x0, x1 in ((34, 24.5, 29), (43, 23, 28), (52, 23, 28.5)):
            add("shade", f"M{f(x0)},{f(y)} L{f(x1)},{f(y - 2.5)} L{f(x1 + 0.4)},{f(y + 0.5)} L{f(x0 + 0.3)},{f(y + 3)} Z")
    else:
        tail(27, 63, -99, 0.86, flip=True)
        add("thin", "M30,44 L27,40 M34,36 L31,31 M31,52 L28,49")             # brush fur
    # near body + near legs as one outline
    body = ("M26,62 C36,57 52,58 62,57 C68,57 72,62 73,68 C74,74 72,78 70,80 L71,92 "
            "C71,96 72,99 74,101 C75,103 73,104 69,104 L65,104 C64,101 65,98 65,95 L64,84 "
            "C58,82 48,82 40,83 C42,86 42,90 40,93 L38,98 C38,101 40,102 42,103 C43,104 41,104 36,104 "
            "L32,104 C31,102 32,99 33,96 C30,90 24,84 22,76 C21,70 22,65 26,62 Z")
    colored("fur", body, outline=None)
    add("shade", "M40,83 C48,81 58,81 64,84 L64,86 C58,84 48,84 41,86 Z")     # belly
    add("shade", "M24,70 C30,72 35,78 35,88 C32,90 30,86 27,82 C24,78 23,74 24,70 Z")   # haunch
    if not cat:   # dark legs
        add("sock", "M70.6,90 L71,92 C71,96 72,99 74,101 C75,103 73,104 69,104 L65,104 C64,101 65,98 65,95 L64.5,90 Z")
        add("sock", "M39.4,92 L38,98 C38,101 40,102 42,103 C43,104 41,104 36,104 L32,104 C31,102 32,99 33,96 L32.3,92 Z")
    add("ink", body)
    neck = "M59,60 C60,54 63,49 66,46 L79,46 C80,52 79,58 74,65 C70,64 64,62 59,60 Z"
    colored("fur", neck, outline=None)
    add("ink", "M60,58 C61,53 63,50 66,47 M74,64 C77,59 79,54 79,49")              # nape, throat
    add("light", "M66,59 C72,61 75,67 73,75 L70,72 L69,77 L67,72 L65,76 L63,70 Z")   # chest ruff
    if OPTS["animal"] == "skel":   # ribs along the side
        add("thin", " ".join(f"M{f(x)},{f(61)} Q{f(x + 3)},{f(70)} {f(x + 1)},{f(80)}" for x in (40, 46, 52, 58)))
    else:
        add("thin", "M30,66 C36,70 38,78 36,86 M58,61 L56,65 M62,63 L60,67 M48,61 L46,64")   # fur
    if cat:
        for x in (38, 46, 54):
            add("shade", f"M{f(x - 2.2)},{f(58.6)} L{f(x)},{f(68)} L{f(x + 2.2)},{f(58.4)} Z")
    _rich_head(72, 36 if cat else 33, 34)     # same head size as the other gesture animals


def _bone_seg(x0, y0, x1, y1, r):
    """One finger bone (phalanx/metacarpal): a capsule with knuckle ends."""
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * r, dx / n * r
    d = (f"M{f(x0 + nx)},{f(y0 + ny)} L{f(x1 + nx)},{f(y1 + ny)} A{f(r)},{f(r)} 0 0,0 {f(x1 - nx)},{f(y1 - ny)} "
         f"L{f(x0 - nx)},{f(y0 - ny)} A{f(r)},{f(r)} 0 0,0 {f(x0 + nx)},{f(y0 + ny)} Z")
    colored("fur", d, outline="thin")


def _bone_finger(x, y, deg, lengths, r):
    """A chain of finger bones from (x, y) along deg (0 = up), each joint bending a little."""
    a = deg
    for k, ln in enumerate(lengths):
        t = math.radians(a)
        x1, y1 = x + ln * math.sin(t), y - ln * math.cos(t)
        _bone_seg(x, y, x1, y1, r * (1 - 0.12 * k))
        x, y = x1 + 0.9 * math.sin(t), y1 - 0.9 * math.cos(t)


def _bone_hand(cx, cy, deg=0, mirror=False, scale=1.0, fingers=(1, 1, 1, 1), thumb=1.0):
    """Skeleton hand, palm up the page, wrist at the bottom: carpal block, metacarpals,
    finger bones (fingers: 0..1 how extended each is) and a thumb out to the side."""
    PAINTER[0] = True
    sx = -1 if mirror else 1
    def P(x, y):   # hand space -> page
        x *= sx * scale
        y *= scale
        t = math.radians(deg)
        return cx + x * math.cos(t) - y * math.sin(t), cy + x * math.sin(t) + y * math.cos(t)
    r = 2.2 * scale
    colored("fur", "M" + " L".join(f"{f(a)},{f(b)}" for a, b in (P(-6, 22), P(6, 22), P(8, 14), P(-8, 14))) + " Z", outline="thin")   # wrist
    colored("fur", ellipse_d(*P(0, 10), 8.5 * scale, 5 * scale), outline="thin")                                     # carpals
    for k, (bx, ext) in enumerate(zip((-6.6, -2.2, 2.2, 6.6), fingers)):
        x0, y0 = P(bx * 0.8, 7)
        x1, y1 = P(bx, -6)
        _bone_seg(x0, y0, x1, y1, r)
        lens = [l * scale * (0.92 if k in (0, 3) else 1) for l in (7, 5.5, 4)]
        if ext >= 0.5:
            _bone_finger(x1, y1, deg + sx * bx * 1.6, lens, r * 0.95)
        else:   # curled: the finger folds down over the palm
            _bone_finger(x1, y1, deg + sx * 90 + 180 * (1 - sx) / 2 * 0 + (180 if True else 0), lens[:2], r * 0.95)
    tx0, ty0 = P(-8, 8)
    _bone_finger(tx0, ty0, deg - sx * (55 - 40 * (1 - thumb)), [6 * scale, 5 * scale, 4 * scale], r)


def _skel_hands(pose):
    if pose == "wave":
        _bone_hand(52, 58, -12, scale=1.6)
        feature("M84,24 Q92,36 85,48 M90,16 Q101,36 91,56")
    elif pose == "pray":
        _bone_hand(42, 58, 10, mirror=True, scale=1.5)
        _bone_hand(58, 58, -10, scale=1.5)
    elif pose == "clap":
        _bone_hand(36, 62, 28, mirror=True, scale=1.35)
        _bone_hand(64, 62, -28, scale=1.35)
        colored("yellow", sparkle_d(50, 30, 6), outline="thin")
        feature("M38,18 L42,24 M50,12 L50,20 M62,18 L58,24")
    elif pose == "thumb":   # a bony fist, side on, thumb straight up
        PAINTER[0] = True
        colored("fur", "M30,96 L44,96 L48,86 L30,84 Z", outline="thin")                       # wrist
        colored("fur", rrect_d(30, 58, 54, 88, 7), outline="thin")                            # palm (metacarpals)
        add("thin", "M36,62 L37,84 M42,61 L43,85 M48,61 L48,85")
        for k, y in enumerate((60, 67, 74, 81)):                                              # curled fingers
            _bone_seg(52, y + 2, 66 - k, y + 2, 3.1)
            _bone_seg(66 - k, y + 2.2, 66 - k, y + 6.6, 2.6)
        _bone_finger(36, 60, 2, [11, 9, 7], 3.3)                                              # thumb up


@glyph("\U0001F64F")
def _pray():
    if OPTS["animal"] == "skel":
        _skel_hands("pray")
        return ""                                                        # 🙏
    _rich_sitting("pray") if OPTS["detail"] else _posing_animal("pray")
    return ""


@glyph("\U0001F44F")
def _clap():
    if OPTS["animal"] == "skel":
        _skel_hands("clap")
        return ""                                                        # 👏
    _rich_clap_side() if OPTS["detail"] else _posing_animal("clap")
    return ""


@glyph("\U0001F44B")
def _wave():
    if OPTS["animal"] == "skel":
        _skel_hands("wave")
        return ""                                                        # 👋
    _rich_sitting("wave") if OPTS["detail"] else _posing_animal("wave")
    return ""


@glyph("\u2620")
def _skull_crossbones():                                            # ☠
    with _Animal("skel"):
        PAINTER[0] = True
        for deg in (-35, 35):
            colored("light", bone_d(14, 86, 80, 6.5), rotate_about(deg, 50, 80))
        colored("light", "M24,46 C24,22 36,12 50,12 C64,12 76,22 76,46 C76,56 70,62 66,64 L66,74 L34,74 L34,64 "
                         "C30,62 24,56 24,46 Z")
        for x in (39, 61):
            add("inkfill", ellipse_d(x, 42, 7.5, 8.5))
        add("inkfill", "M50,58 L46,52 Q50,49 54,52 Z")
        add("thin", "M42,64 L42,74 M50,64 L50,74 M58,64 L58,74")
    return ""


@glyph("\U0001F43E")
def _paw_prints():                                                  # 🐾
    paw(32, 104, 34)
    paw(70, 64, 34)
    return ""


def _sitting_cat(black=False):
    """🐈: a sitting cat, tail curled round. black=True: solid silhouette with golden eyes (🐈‍⬛)."""
    with _Animal("cat"):
        cx, cy, w = 50, 34, 34
        body = "M38,54 C24,66 22,98 32,105 L68,105 C78,98 76,66 62,54"
        tf = Transform().translate(66, 101).rotate(math.radians(-28)).scale(0.5, 0.5)
        if black:
            hd, chin = fox_head_d(cx, cy, w)
            add("inkfill", hd)
            add("inkfill", body + " L38,54 Z")
            s = 0.38 * w
            for sign in (-1, 1):
                e = ellipse_d(cx + sign * 0.4 * s, cy + 0.24 * w - 0.1 * s, 2.3, 2.8)
                add("yellow", e)
                add("cut", e)
            add("dstroke", CAT_TAIL, tf)
            return ""
        hd, chin = head(cx, cy, w)
        add("ink", hd)
        add("fur", body + " L38,54 Z")
        add("ink", body)
        add("ink", "M44,86 L44,104 M56,86 L56,104")
        add("ink", CAT_TAIL, tf)
    return ""


@glyph("\U0001F415")
def _dog():                                                         # 🐕
    with _Animal("dog"):
        if OPTS["detail"]:
            _rich_sitting(None)
        else:
            _posing_animal(None)
    return ""


@glyph("\U0001F408")
def _cat():                                                         # 🐈
    if OPTS["detail"]:
        with _Animal("cat"):
            _rich_sitting(None)
        return ""
    return _sitting_cat()


@glyph("\u2B1B")
def _black_square():                                                # ⬛
    # On its own ⬛ is a hiding place: the cat peeks out of a cardboard box, the
    # fox out of its den (a dark burrow, keeping the black). Inside 🐈‍⬛ the
    # joined glyph is used instead, so this never shows there.
    if OPTS["animal"] == "dog":    # a puppy peeking out of its kennel
        PAINTER[0] = True
        colored("tan", "M16,58 L84,58 L84,104 L16,104 Z")                         # walls
        add("thin", "M16,70 L84,70 M16,82 L84,82 M16,94 L84,94")                  # planks
        colored("red", "M8,60 L50,26 L92,60 L86,64 L50,35 L14,64 Z")              # roof
        add("inkfill", "M34,104 L34,82 C34,66 66,66 66,82 L66,104 Z")             # doorway
        _Animal_dog_head_peek()
        return ""
    if OPTS["animal"] == "skel":   # a skeleton peeking out of its coffin
        PAINTER[0] = True
        coffin = "M38,14 L62,14 L76,34 L68,104 L32,104 L24,34 Z"
        colored("brown", coffin)
        add("inkfill", "M41,20 L59,20 L70,35 L63,98 L37,98 L30,35 Z")                     # open, dark inside
        colored("fur", "M38,62 C36,46 42,38 50,38 C58,38 64,46 62,62 C62,70 58,74 50,74 C42,74 38,70 38,62 Z")   # skull
        for x in (44.5, 55.5):
            add("inkfill", ellipse_d(x, 55, 3.6, 4.2))
        add("inkfill", "M50,64 L48,61 Q50,59.5 52,61 Z")
        add("thin", "M44,69 L56,69 M47,67 L47,71 M50,67 L50,71 M53,67 L53,71")
        for x in (33, 37, 41):                                                            # bony fingers on the rim
            add("ink", f"M{f(x)},{f(84)} L{f(x - 1)},{f(78)} L{f(x - 3)},{f(74)}")
        return ""
    if OPTS["animal"] == "devil":  # a devil in its dark pit, flames licking up behind
        PAINTER[0] = True
        for x, hgt, wd in ((22, 30, 9), (40, 40, 10), (62, 36, 10), (79, 28, 9)):
            colored("red", _flame_d(x, 58, hgt, wd), outline="thin")
            colored("yellow", _flame_d(x, 58, hgt * 0.55, wd * 0.5), outline=None)
        add("inkfill", rrect_d(16, 50, 84, 104, 5))                                     # the pit
        for sign in (-1, 1):                                                              # horns over the rim
            x = 50 + sign * 13
            hd = (f"M{f(x - sign * 5)},{f(58)} C{f(x + sign * 3)},{f(52)} {f(x + sign * 7)},{f(44)} {f(x + sign * 4)},{f(36)} "
                  f"C{f(x + sign * 1)},{f(44)} {f(x - sign * 3)},{f(50)} {f(x - sign * 11)},{f(52)} Z")
            colored("ear", hd, outline="thin")
        for x in (42, 58):                                                                # glowing eyes
            e = f"M{f(x - 4.5)},{f(64)} L{f(x + 4.5)},{f(64)} Q{f(x + 4)},{f(69)} {f(x)},{f(69)} Q{f(x - 4)},{f(69)} {f(x - 4.5)},{f(64)} Z"
            tf = rotate_about(18 if x < 50 else -18, x, 66)
            add("yellow", e, tf)
            add("cut", e, tf)
        grin = "M38,78 Q50,88 62,78 Q50,92 38,78 Z"
        add("yellow", grin)
        add("cut", grin)
        return ""
    if OPTS["animal"] == "cat":
        colored("fur", "M30,57 C30,36 70,36 70,57 Z")               # head above the box rim
        add("ink", "M30,57 C30,36 70,36 70,57")
        add("ink", "M34,47" + ear((34, 47), (32, 28), (45, 41)))
        add("ink", "M55,41" + ear((55, 41), (68, 28), (66, 47)))
        for x in (43, 57):
            add("inkfill", ellipse_d(x, 50, 2.6, 3.2))
        colored("tan", "M16,57 L4,42 L27,40 L30,57 Z")             # flaps, folded out
        colored("tan", "M84,57 L96,42 L73,40 L70,57 Z")
        colored("tan", rrect_d(16, 57, 84, 104, 2))                 # front of the box
        feature("M50,57 L50,72")                                    # tape
        add("inkfill", rrect_d(33, 87.5, 47, 92.5, 2.5))          # handle slot
    else:
        colored("brown", "M4,104 C8,66 34,48 50,48 C66,48 92,66 96,104 Z")   # earth mound
        add("inkfill", "M28,104 C28,74 72,74 72,104 Z")                    # burrow
        for x, apex in ((41, 38), (59, 62)):                                # fox ears in the dark
            tri = f"M{f(x - 6)},{f(89)} L{f(apex)},{f(78)} L{f(x + 6)},{f(89)} Z"
            add("fur", tri)
            add("cut", tri)
        for x in (44, 56):                                                  # glowing eyes
            e = ellipse_d(x, 95, 2.6, 2.2)
            add("yellow", e)
            add("cut", e)
        feature("M14,96 L20,92 M80,92 L86,96 M30,64 L34,62")               # pebbles / grass
    return ""


def _flame_d(x, base, h, w):
    """A flame tongue standing on y=base, h tall, w half-width, tip leaning a little right."""
    return (f"M{f(x - w)},{f(base)} C{f(x - w * 1.1)},{f(base - h * 0.45)} {f(x - w * 0.2)},{f(base - h * 0.6)} {f(x + w * 0.15)},{f(base - h)} "
            f"C{f(x + w * 0.4)},{f(base - h * 0.62)} {f(x + w * 1.15)},{f(base - h * 0.45)} {f(x + w)},{f(base)} Z")


def _Animal_dog_head_peek():
    """Puppy head in the kennel doorway: round head, floppy ears, eyes, big nose."""
    colored("ear", "M38,86 C33,88 31,98 34,104 L40,104 C40,98 41,92 42,88 Z")
    colored("ear", "M62,86 C67,88 69,98 66,104 L60,104 C60,98 59,92 58,88 Z")
    colored("fur", "M38,104 C36,92 40,80 50,80 C60,80 64,92 62,104 Z")
    add("light", ellipse_d(50, 98, 6.5, 4.5))
    for x in (45, 55):
        add("inkfill", ellipse_d(x, 90, 1.8, 2.1))
    add("inkfill", ellipse_d(50, 95.5, 2.8, 2))


def _bandage(cx, cy, length, deg):
    tf = rotate_about(deg, cx, cy)
    h = length * 0.32
    colored("yellow", rrect_d(cx - length / 2, cy - h / 2, cx + length / 2, cy + h / 2, h / 2), tf)
    colored("light", rrect_d(cx - length * 0.17, cy - h / 2, cx + length * 0.17, cy + h / 2, 1.5), tf, outline="thin")   # gauze
    feature(" ".join(f"M{f(cx + dx)},{f(cy + dy)} L{f(cx + dx + 0.01)},{f(cy + dy)}"
                     for dx in (-length * 0.33, length * 0.33) for dy in (-h * 0.18, h * 0.18)), tf)


@glyph("\U0001FA79")
def _adhesive_bandage():                                            # 🩹
    PAINTER[0] = True    # the gauze pad sits on top of the strip
    _bandage(50, 74, 80, -35)
    return ""


# ---- combined emoji (ZWJ sequences), keyed by glyph name ----
# Each name lists the code point sequences that should become that glyph (with and
# without the U+FE0F that phones usually insert). build_font.py turns these into
# `ccmp` ligatures; the parts keep their own glyphs for apps that don't join them.
SEQUENCES = {
    "heart_fire": [(0x2764, 0xFE0F, 0x200D, 0x1F525), (0x2764, 0x200D, 0x1F525)],      # ❤️‍🔥
    "heart_mending": [(0x2764, 0xFE0F, 0x200D, 0x1FA79), (0x2764, 0x200D, 0x1FA79)],   # ❤️‍🩹
    "cat_black": [(0x1F408, 0x200D, 0x2B1B)],                                          # 🐈‍⬛
}


@glyph("heart_fire")
def _heart_fire():                                                  # ❤️‍🔥
    colored("yellow", "M26,64 C22,52 30,44 28,32 C38,40 42,48 40,56 C45,44 50,34 48,18 "
                      "C62,30 68,44 64,56 C68,52 70,46 70,42 C80,52 78,62 74,66 Z")
    colored("red", heart_d(50, 80, 27))
    return ""


@glyph("heart_mending")
def _heart_mending():                                               # ❤️‍🩹
    PAINTER[0] = True
    colored("red", heart_d(50, 72, 30))
    _bandage(50, 66, 54, -30)
    return ""


@glyph("cat_black")
def _cat_black():                                                   # 🐈‍⬛
    return _sitting_cat(black=True)


# Skin-tone modifiers on these become fur colours (TONES) in the colour fonts.
TONED = "\U0001F44D\U0001F64F\U0001F44F\U0001F44B"
TONE_MODIFIERS = (0x1F3FB, 0x1F3FC, 0x1F3FD, 0x1F3FE, 0x1F3FF)
TONES = {   # light -> dark, one per modifier
    "fox": ["#f3e6cf", "#e6c28c", "#e9772e", "#9a5b34", "#3f3d44"],   # arctic cream, fennec, red, brown, dark
    "cat": ["#f1e2c8", "#f0a04b", "#a9a8b6", "#7d6250", "#3a3940"],   # cream, ginger, grey tabby, brown tabby, black
    "dog": ["#f3e6cf", "#e3a857", "#c98a45", "#7b4b2a", "#2f2b2b"],   # cream, golden, tan, chocolate, black
    "devil": ["#f7c1b3", "#ee7a5f", "#d6402f", "#8e2a22", "#3a2326"],   # pale, coral, red, deep red, near black
    "skel": ["#fbf6ea", "#efe3c8", "#dccaa3", "#a8957a", "#5c5348"],    # bone, aged to dark
}

EMOJI = "".join(FACES) + "❤♥\U0001F495\U0001F494✨⭐\U0001F525\U0001F4AF\U0001F389✅✔" \
        "\U0001F44D\U0001F64F\U0001F44F\U0001F44B\U0001F43E\U0001F408\U0001F415\u2B1B\U0001FA79\u2620"


# Emoji that name an animal are drawn only in that animal's fonts (elsewhere the
# system emoji font shows them): a fox font has no devil-coloured cat, and so on.
OWN_EMOJI = {"\U0001F98A": "fox", "\U0001F431": "cat", "\U0001F408": "cat", "cat_black": "cat",
             "\U0001F436": "dog", "\U0001F415": "dog", "\U0001F608": "devil", "\U0001F47F": "devil",
             "\U0001F480": "skel", "\u2620": "skel"}


def has(ch, animal=None):
    """Does this animal's font draw ch (a character or a combined-emoji glyph name)?"""
    animal = animal or OPTS["animal"]
    return OWN_EMOJI.get(ch, animal) == animal


def emoji_set(animal=None):
    return "".join(c for c in EMOJI if has(c, animal))


def sequences(animal=None):
    return {k: v for k, v in SEQUENCES.items() if has(k, animal)}


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
PUNCT = ".,!?'\"‘’“”-–—:;…·•()/+=*#%&@$£€"
ALL_CHARS = LETTERS + DIGITS + PUNCT + EMOJI   # every drawing; a font gets chars(animal)


def chars(animal=None):
    return LETTERS + DIGITS + PUNCT + emoji_set(animal)


def elements(ch):
    """All (layer, d, transform) elements of one letter, in cell coordinates."""
    ELEMS.clear()
    EAR_BASE.clear()
    PAINTER[0] = False
    fn = TEXT_GLYPHS.get(ch) if OPTS["alternates"] == "text" else None
    d = (fn or GLYPHS[ch])()
    if d.strip():
        add("ink", d)
    return list(ELEMS)


def _svg_elem(layer, d, tf, mono, pal=None):
    t = "" if tf == Identity else f' transform="matrix({" ".join(f(v) for v in tf)})"'
    pal = pal or PALETTES[OPTS["animal"]]
    if layer == "ink":
        return f'<path d="{d}"{t} class="ink"/>'
    if layer == "thin":
        style = "" if mono else f' style="stroke:{pal["detail"]}"'
        return f'<path d="{d}"{t} class="thin"{style}/>'
    if layer == "dot":
        return f'<path d="{d}"{t} class="dot"/>'
    if layer == "redpen":
        style = "" if mono else f' style="stroke:{EMOJI_COLORS["red"]}"'
        return f'<path d="{d}"{t} class="ink"{style}/>'
    if layer == "dstroke":
        style = "" if mono else f' style="stroke:{pal["detail"]}"'
        return f'<path d="{d}"{t} class="dstroke"{style}/>'
    if layer in EMOJI_COLORS:
        return "" if mono else f'<path d="{d}"{t} fill="{EMOJI_COLORS[layer]}"/>'
    if layer == "inkfill":
        return f'<path d="{d}"{t} fill="{INK if mono else pal["detail"]}"/>'
    if layer == "mark":
        return f'<path d="{d}"{t} fill="{INK}"/>'
    if layer == "bean":
        return f'<path d="{d}"{t} fill="{INK if mono else pal["bean"]}"/>'
    if layer == "cut":  # holes in the ink (tail tips, bullet eyes): paint them paper / the light colour
        return f'<path d="{d}"{t} fill="{PAPER if mono else pal["light"]}"/>'
    if mono:
        return ""
    if layer == "iris":
        return f'<path d="{d}"{t} fill="{IRIS[OPTS["animal"]]}"/>'
    return f'<path d="{d}"{t} fill="{pal[layer]}"/>'


# Colour fills first (fur under light under pink), then the ink on top.
LAYER_ORDER = ("fur", "sock", "shade", "ear", "iris", "light", "pink", *EMOJI_COLORS,
               "ink", "redpen", "mark", "inkfill", "bean", "cut", "thin", "dstroke", "dot")


def coat_for(ch, coat=None):
    """Palette (role -> colour) for one character: a named coat, "Mixed", or the default."""
    animal = OPTS["animal"]
    if coat == "Mixed":
        return COATS[animal][MIXED[animal][coat_slot(ch)]]
    return COATS[animal][coat or DEFAULT_COAT[animal]]


def build_sheet(mono=False, chars=LETTERS, cols=6, cell=110, pad=40, coat=None):
    rows = (len(chars) + cols - 1) // cols
    width = pad * 2 + cols * cell
    height = pad * 2 + rows * cell + 10
    parts = []
    for n, ch in enumerate(chars):
        els = elements(ch)
        col, row = n % cols, n // cols
        ox = pad + col * cell
        if row == rows - 1:  # centre the short last row
            ox += (cols * rows - len(chars)) * cell / 2
        oy = pad + row * cell
        pal = coat_for(ch, coat)
        if PAINTER[0]:
            body = "".join(_svg_elem(l, d, tf, mono, pal) for (l, d, tf) in els)
        else:
            body = "".join(_svg_elem(l, d, tf, mono, pal) for layer in LAYER_ORDER for (l, d, tf) in els if l == layer)
        parts.append(f'<g transform="translate({f(ox + 5)},{f(oy - 5)})" filter="url(#wob)"><title>{html.escape(ch)}</title>{body}</g>')
    grid = 22
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
<defs>
  <pattern id="grid" width="{grid}" height="{grid}" patternUnits="userSpaceOnUse">
    <path d="M{grid},0 L0,0 0,{grid}" fill="none" stroke="#b9c3cc" stroke-width="1"/>
  </pattern>
  <filter id="wob" filterUnits="userSpaceOnUse" x="-30" y="-20" width="{cell + 60}" height="{cell + 60}">
    <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7"/>
    <feDisplacementMap in="SourceGraphic" scale="2.2"/>
  </filter>
  <style>
    .ink {{ fill: none; stroke: {INK}; stroke-width: {INK_WIDTH}; stroke-linecap: round; stroke-linejoin: round; vector-effect: non-scaling-stroke; }}
    .dot {{ fill: none; stroke: {INK}; stroke-width: {DOT_WIDTH}; stroke-linecap: round; vector-effect: non-scaling-stroke; }}
    .dstroke {{ fill: none; stroke: {INK}; stroke-width: {DSTROKE_WIDTH}; stroke-linecap: round; stroke-linejoin: round; vector-effect: non-scaling-stroke; }}
    .thin {{ fill: none; stroke: {INK}; stroke-width: {THIN_WIDTH}; stroke-linecap: round; vector-effect: non-scaling-stroke; }}
  </style>
</defs>
<rect width="{width}" height="{height}" rx="18" fill="{PAPER}"/>
<rect width="{width}" height="{height}" rx="18" fill="url(#grid)"/>
{''.join(parts)}
</svg>'''


if __name__ == "__main__":
    if "--cat" in sys.argv:
        OPTS["animal"] = "cat"
    if "--dog" in sys.argv:
        OPTS["animal"] = "dog"
    if "--devil" in sys.argv:
        OPTS["animal"] = "devil"
    if "--skel" in sys.argv:
        OPTS["animal"] = "skel"
    chars = DIGITS + PUNCT if "--extras" in sys.argv else emoji_set() if "--emoji" in sys.argv else LETTERS
    coat = sys.argv[sys.argv.index("--coat") + 1] if "--coat" in sys.argv else None   # e.g. --coat Arctic / Mixed
    sys.stdout.write(build_sheet(mono="--mono" in sys.argv, chars=chars,
                                 cols=9 if "--extras" in sys.argv or "--emoji" in sys.argv else 6,
                                 coat=coat))
