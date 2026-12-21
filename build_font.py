#!/usr/bin/env python3
"""Build the Fox, Cat, Puppy, Devil and Skeleton Alphabet fonts from fox_alphabet.py.

Two animals (fox, cat: same letter skeletons, different ears/heads/faces/tails),
each in two optical sizes, each in Regular + Bold (see STYLES):
  Fox Alphabet Ink       display cut: thin pen, almond eyes, snout lines, big tails
  Fox Alphabet Ink Text  small-size cut: heavier pen, round dot eyes, no snout
                         lines, bigger faces, smaller tails, calmer wobble, looser spacing

Run with the local venv (needs fonttools + skia-pathops):
    .venv/bin/python build_font.py [--animals fox,cat] [--styles regular,bold,text,text-bold]
                                   [--no-wobble] [--no-kern]
Files: {Fox,Cat}Alphabet-Ink*.ttf (one colour) and {Fox,Cat}Alphabet-Color*.ttf (COLR/CPAL
colour fonts, ink drawing as the fallback glyph), families "Fox|Cat Alphabet Ink|Color[ Text]".
Colour fonts carry every coat as a CPAL palette; variants/ holds one file per coat
(that coat as palette 0, family "... Color <Coat>") for apps that can't switch palettes.

Pipeline per glyph: parse every element's SVG path, map the 100-unit cell to
font units (cap height 700, baseline 0, x squeezed by X_SCALE), turn pen lines
into filled outlines with skia's stroker at the weight's pen width, union
everything, nudge all points with a smooth noise field (the hand-drawn wobble
the sheet gets from its SVG filter), then convert cubics to TrueType quadratics.

Spacing: advance = ink bounds + side bearings; then automatic pair kerning
from the glyphs' left/right profiles (see `auto_kern`) so shapes that leave
room (tails, diagonals, punctuation) close up and nothing touches.

A-Z carry the foxes; a-z map to the same glyphs, so any typing shows foxes.
"""
import argparse
import math
import random

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.transform import Transform
from fontTools.pens.basePen import BasePen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path.parser import parse_path

import fox_alphabet as fa

UPM = 1000
SCALE = 10                    # cell units -> font units (vertical)
X_SCALE = 0.9                 # letters were ~40% wider than a normal sans
BASELINE_Y = 105              # cell y of the baseline
SPACE_ADVANCE = 340
VERSION = "2.600"
COPYRIGHT_YEAR, COPYRIGHT_HOLDER = 2026, "FreeER"   # fonts: SIL OFL 1.1 (OFL.txt); code: MIT (LICENSE)
CELL_TO_FONT = Transform(SCALE * X_SCALE, 0, 0, -SCALE, 0, BASELINE_Y * SCALE)

# Per style: pen widths in cell units (line, snout line, dot), side bearing and
# kerning floor in font units, wobble amplitude, and fox_alphabet drawing options.
_DISPLAY = dict(family="Fox Alphabet Ink", ps="FoxAlphabetInk", side=55, min_gap=85, wobble=9.0, opts={})
_TEXT = dict(family="Fox Alphabet Ink Text", ps="FoxAlphabetInkText", side=75, min_gap=110, wobble=4.0,
             opts=dict(eyes="dots", snout=False, face_scale=1.15, tail_scale=0.8, alternates="text", detail=False,
                       punct_scale=1.18))
STYLES = {
    "regular": dict(_DISPLAY, ink=fa.INK_WIDTH, thin=fa.THIN_WIDTH, dot=fa.DOT_WIDTH, cls=400, bold=False,
                    style="Regular", file="FoxAlphabet-Ink.ttf"),
    "bold": dict(_DISPLAY, ink=5.4, thin=2.7, dot=7.4, cls=700, bold=True, style="Bold", file="FoxAlphabet-Ink-Bold.ttf"),
    "text": dict(_TEXT, ink=4.6, thin=2.4, dot=6.4, cls=400, bold=False, style="Regular", file="FoxAlphabet-InkText.ttf"),
    "text-bold": dict(_TEXT, ink=6.4, thin=3.2, dot=8.6, cls=700, bold=True, style="Bold",
                      file="FoxAlphabet-InkText-Bold.ttf"),
}
INKFILL_GROW = 0.5   # Bold: solid shapes grow by this share of the pen-width increase

GLYPH_NAMES = {
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
    "8": "eight", "9": "nine", ".": "period", ",": "comma", "!": "exclam", "?": "question", "'": "quotesingle",
    '"': "quotedbl", "‘": "quoteleft", "’": "quoteright", "“": "quotedblleft",
    "”": "quotedblright", "-": "hyphen", "–": "endash", "—": "emdash", ":": "colon",
    ";": "semicolon", "…": "ellipsis", "(": "parenleft", ")": "parenright", "/": "slash", "+": "plus",
    "=": "equal", "*": "asterisk", "#": "numbersign", "%": "percent", "&": "ampersand", "@": "at",
    "$": "dollar", "£": "sterling", "€": "Euro", "·": "periodcentered", "•": "bullet",
}
# Extra code points that should reuse an existing glyph.
ALIASES = {0x00A0: "space", 0x2010: "hyphen", 0x2011: "hyphen", 0x2212: "hyphen", 0x02BC: "quoteright"}


def gname(ch):
    if ch in fa.LETTERS or ch in fa.SEQUENCES:   # combined emoji are keyed by their glyph name
        return ch
    if ch in GLYPH_NAMES:
        return GLYPH_NAMES[ch]
    cp = ord(ch)                      # emoji: standard uniXXXX / uXXXXX names
    return f"u{cp:X}" if cp > 0xFFFF else f"uni{cp:04X}"


# Emoji plumbing (see the cmap in build()):
#  - every emoji also gets default VS15/VS16 entries in a format-14 cmap: browsers
#    only use a font's glyph for "❤️" (base + U+FE0F) when the font declares that
#    sequence, else they jump to the colour emoji font (tested in Chromium and
#    FireDragon).
#  - ZWJ, the selectors and the skin-tone modifiers each get their own empty
#    zero-width glyph (separate glyphs so ligatures can tell them apart): where
#    nothing combines them, "👍🏽" still shows just our paw, no colour swatch.
#  - `ccmp` ligatures join fa.SEQUENCES (❤️‍🔥, 🐈‍⬛, ...) into one glyph, and in the
#    colour fonts turn a paw + skin-tone modifier into that paw in a tone fur colour.
ZERO_WIDTH = [0x200D, 0xFE0E, 0xFE0F] + list(fa.TONE_MODIFIERS)


def zw_name(cp):
    return f"u{cp:X}" if cp > 0xFFFF else f"uni{cp:04X}"


def element_path(d, tf):
    """SVG path data (cell coords + element transform) -> pathops.Path in font units."""
    p = pathops.Path()
    pen = TransformPen(TransformPen(p.getPen(), CELL_TO_FONT), tf)
    parse_path(d, pen)
    return p


def union(paths):
    out = pathops.Path()
    for p in paths:
        out = pathops.op(out, p, pathops.PathOp.UNION, fix_winding=True)
    return out


def element_outline(layer, d, tf, w):
    """One element as a filled outline: pen layers are stroked at the style's widths."""
    p = element_path(d, tf)
    if layer in ("ink", "thin", "dot", "dstroke", "redpen"):
        width = {"dstroke": w["ink"] * fa.DSTROKE_WIDTH / fa.INK_WIDTH, "redpen": w["ink"]}.get(layer) or w[layer]
        p.stroke(width * SCALE, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        # A raw stroke can overlap itself (round joins at sharp corners, e.g. the devil's
        # horns); unsimplified, the union below then filled the devil 5's bowl.
        p.convertConicsToQuads()
        p.simplify(fix_winding=True)
    else:
        p.simplify(fix_winding=True)
        grow = (w["ink"] - fa.INK_WIDTH) * SCALE * INKFILL_GROW
        if layer in ("inkfill", "bean", "mark") and grow > 0:
            # Heavier pen, heavier solid shapes (paws, solid tails, ear tips, eyes),
            # but only part of the line's growth so faces don't turn into blobs.
            rim = element_path(d, tf)
            rim.stroke(grow, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
            rim.convertConicsToQuads()
            p.convertConicsToQuads()
            p = pathops.op(p, rim, pathops.PathOp.UNION, fix_winding=True)
    p.convertConicsToQuads()
    return p


def layer_outline(els, layer, w):
    return union(element_outline(l, d, tf, w) for l, d, tf in els if l == layer)


PEN_LAYERS = ("ink", "thin", "dot", "dstroke", "redpen")


def painter_layers(els, w, names):
    """Painter's algorithm for drawings in painter mode: every filled shape covers the
    parts of all other layers drawn before it (fills and lines alike); lines cover nothing."""
    acc = {n: pathops.Path() for n in names}
    for l, d, tf in els:
        p = element_outline(l, d, tf, w)
        if l not in PEN_LAYERS and l != "cut":
            for other in names:
                if other != l and acc[other].area:
                    acc[other] = pathops.op(acc[other], p, pathops.PathOp.DIFFERENCE, fix_winding=True)
        acc[l] = pathops.op(acc[l], p, pathops.PathOp.UNION, fix_winding=True)
    return acc


class Wobble:
    """Smooth 2-D displacement field: a few low-frequency sine waves per axis."""

    def __init__(self, seed, amplitude=9.0):
        rng = random.Random(seed)
        self.waves = []
        for axis in (0, 1):
            for wavelength, share in ((230, 0.45), (340, 0.33), (500, 0.22)):
                ang = rng.uniform(0, math.tau)
                k = math.tau / wavelength
                self.waves.append((axis, k * math.cos(ang), k * math.sin(ang), rng.uniform(0, math.tau), amplitude * share))

    def __call__(self, pt):
        x, y = pt
        dx = dy = 0.0
        for axis, kx, ky, ph, a in self.waves:
            v = a * math.sin(kx * x + ky * y + ph)
            if axis == 0:
                dx += v
            else:
                dy += v
        return (x + dx, y + dy)


def displaced(path, fn):
    out = pathops.Path()
    pen = out.getPen()
    for verb, pts in path.segments:
        pts = [fn(p) for p in pts]
        if verb == "moveTo":
            pen.moveTo(*pts)
        elif verb == "lineTo":
            pen.lineTo(*pts)
        elif verb == "curveTo":
            pen.curveTo(*pts)
        elif verb == "qCurveTo":
            pen.qCurveTo(*pts)
        elif verb == "closePath":
            pen.closePath()
        elif verb == "endPath":
            pen.endPath()
    out.simplify(fix_winding=True)
    return out


def glyph_layers(ch, w, wobble=True, color=False):
    """Outline of one character, plus its colour layers when `color`.

    Returns (base, layers). `base` is the full ink drawing: the glyph of the ink
    fonts and the fallback glyph of the colour fonts. `layers` maps COLR roles to
    outlines: fur / light / pink fills, "ink" (letter strokes and standalone
    punctuation: light on dark backgrounds) and "detail" (eyes, noses, ear tips,
    whiskers, tip outlines: dark in every palette, since they sit on the fills).
    Every layer gets the same wobble field and the same side-bearing shift, so
    they stay in register.
    """
    els = fa.elements(ch)
    names = ("ink", "dot", "mark", "inkfill", "bean", "cut", "thin", "dstroke", "redpen", "fur", "ear", "light", "pink",
             "shade", "sock", "iris", *fa.EMOJI_COLORS)
    if fa.PAINTER[0]:
        L = painter_layers(els, w, names)
    else:
        L = {name: layer_outline(els, name, w) for name in names}
    cut = L["cut"]

    def minus_cut(p):
        return pathops.op(p, cut, pathops.PathOp.DIFFERENCE, fix_winding=True) if cut.area else p

    solid = union([L[k] for k in ("ink", "dot", "mark", "inkfill", "bean")])
    base = union([minus_cut(solid), L["thin"], L["dstroke"], L["redpen"]])  # line work goes on after the cut
    layers = {}
    if color:
        cat = fa.OPTS["animal"] == "cat"
        layers["fur"] = L["fur"]
        layers["sock"] = L["sock"]
        layers["shade"] = L["shade"]
        layers["iris"] = L["iris"]
        layers["ear"] = L["ear"]
        layers["light"] = L["light"]
        layers["pink"] = L["pink"]                       # cat inner ears
        if cat:
            layers["bean"] = L["bean"]                   # cat nose + toe beans (deeper pink)
        layers["ink"] = minus_cut(union([L["ink"], L["dot"], L["mark"]] + ([] if cat else [L["bean"]])))
        layers["detail"] = union([minus_cut(L["inkfill"]), L["thin"], L["dstroke"]])
        for role in fa.EMOJI_COLORS:
            layers[role] = L[role]
        layers["redpen"] = L["redpen"]
    # Same seed in every weight, so Bold wobbles exactly like Regular.
    seed = ord(ch) if len(ch) == 1 else sum(ord(c) * (i + 1) for i, c in enumerate(ch))  # sequences: by name
    wob = Wobble(seed=seed * 7919, amplitude=w["wobble"]) if wobble else None

    def finish(p):
        p.convertConicsToQuads()
        return displaced(p, wob) if wob else p

    base = finish(base)
    dx = w["side"] - base.bounds[0]
    base = base.transform(1, 0, 0, 1, dx, 0)  # returns a new path
    layers = {k: finish(v).transform(1, 0, 0, 1, dx, 0) for k, v in layers.items() if v.area}
    return base, layers


def glyph_outline(ch, w, wobble=True):
    return glyph_layers(ch, w, wobble)[0]


def to_ttglyph(path):
    # TrueType wants clockwise outer contours in y-up coordinates, which is
    # also the frame pathops' `clockwise` uses (checked on a known square).
    if not path.clockwise:
        path.reverse()
    tt = TTGlyphPen(None)
    path.draw(Cu2QuPen(tt, max_err=1.0, reverse_direction=False))
    return tt.glyph()


def notdef_glyph():
    tt = TTGlyphPen(None)
    for (x0, y0, x1, y1, cw) in ((60, 0, 540, 700, True), (110, 50, 490, 650, False)):
        pts = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        if not cw:
            pts.reverse()
        tt.moveTo(pts[0])
        for q in pts[1:]:
            tt.lineTo(q)
        tt.closePath()
    return tt.glyph()


# ---------------------------------------------------------------- kerning --

BAND = 25          # profile band height (font units)
Y0, Y1 = -300, 1150
REACH = 2          # bands of vertical tolerance, so diagonals can't sneak close either
OPEN_GAP = 260     # cap on a band's gap: open space counts as "this much", not infinity
STRENGTH = 0.5     # close only half the difference; full closure crams open shapes together
MAX_TIGHTEN = 200
MIN_KERN = 10


class _Flatten(BasePen):
    """Collects outline edges as straight segments (curves sampled)."""

    def __init__(self):
        super().__init__(None)
        self.edges = []
        self._start = self._cur = None

    def _moveTo(self, pt):
        self._start = self._cur = pt

    def _lineTo(self, pt):
        self.edges.append((self._cur, pt))
        self._cur = pt

    def _curveToOne(self, p1, p2, p3):
        p0 = self._cur
        prev = p0
        for i in range(1, 9):
            t = i / 8
            mt = 1 - t
            pt = (mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
                  mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1])
            self.edges.append((prev, pt))
            prev = pt
        self._cur = p3

    def _closePath(self):
        if self._cur != self._start:
            self.edges.append((self._cur, self._start))
        self._cur = self._start


def profile(path):
    """Per horizontal band: (min x, max x) of ink, or None where the band is empty."""
    pen = _Flatten()
    path.draw(pen)
    n = (Y1 - Y0) // BAND
    lo, hi = [math.inf] * n, [-math.inf] * n
    for (x0, y0), (x1, y1) in pen.edges:
        ya, yb = min(y0, y1), max(y0, y1)
        for b in range(max(0, int((ya - Y0) // BAND)), min(n - 1, int((yb - Y0) // BAND)) + 1):
            bl, bh = Y0 + b * BAND, Y0 + (b + 1) * BAND
            if y1 == y0:
                xs = (x0, x1)
            else:  # clip the edge to the band and take its x extent there
                ta = max(0.0, min(1.0, (bl - y0) / (y1 - y0)))
                tb = max(0.0, min(1.0, (bh - y0) / (y1 - y0)))
                xs = (x0 + (x1 - x0) * ta, x0 + (x1 - x0) * tb)
            lo[b] = min(lo[b], *xs)
            hi[b] = max(hi[b], *xs)
    return [(l, h) if l != math.inf else None for l, h in zip(lo, hi)]


CAP_BANDS = range((0 - Y0) // BAND, (700 - Y0) // BAND)


def auto_kern(profiles, advances, names, w):
    """Optical pair kerning.

    The visual gap of a pair is the mean horizontal gap over the cap-height
    bands (each capped at OPEN_GAP). Each pair moves STRENGTH of the way toward
    the stem-to-stem gap, then is pushed back out if its closest approach
    anywhere (ears, tails, punctuation included, with vertical tolerance)
    would fall under the style's min_gap.
    """
    target_gap = 2 * w["side"]   # what two straight stems get from side bearings alone
    min_gap = w["min_gap"]       # collision guard, anywhere incl. ears/tails
    n = (Y1 - Y0) // BAND
    right = {}
    for g in names:  # right edge, dilated vertically by REACH bands
        pr = profiles[g]
        right[g] = [max((pr[j][1] for j in range(max(0, i - REACH), min(n, i + REACH + 1)) if pr[j]), default=None)
                    for i in range(n)]
    kerns = {}
    for a in names:
        for b in names:
            gaps = {i: advances[a] - right[a][i] + profiles[b][i][0]
                    for i in range(n) if right[a][i] is not None and profiles[b][i]}
            if not gaps:
                continue
            mean = sum(min(gaps.get(i, OPEN_GAP), OPEN_GAP) for i in CAP_BANDS) / len(CAP_BANDS)
            k = max(-MAX_TIGHTEN, STRENGTH * (target_gap - mean))
            k = max(k, min_gap - min(gaps.values()))      # never closer than min_gap
            if abs(k) >= MIN_KERN:
                kerns[(a, b)] = round(k / 5) * 5
    return kerns


# ------------------------------------------------------------------ build --

ANIMALS = {"fox": "Fox", "cat": "Cat", "dog": "Puppy", "devil": "Devil", "skel": "Skeleton"}

# COLR palette entries. Coat roles exist once per coat slot (fa.SLOTS): every
# glyph paints its fur/light/ear/detail from its own slot (fa.coat_slot), so a
# palette can give all slots one coat, or a different coat per slot ("Mixed").
SLOTTED = ("fur", "light", "ear", "detail", "shade", "sock")
TONE_ROLES = tuple(f"tone{k + 1}" for k in range(len(fa.TONE_MODIFIERS)))
TONE_SHADE = tuple(f"toneshade{k + 1}" for k in range(len(fa.TONE_MODIFIERS)))
TONE_SOCK = tuple(f"tonesock{k + 1}" for k in range(len(fa.TONE_MODIFIERS)))
ROLES = ("ink", "pink", "bean", "iris") + tuple(f"{r}{s}" for s in range(fa.SLOTS) for r in SLOTTED) \
    + tuple(fa.EMOJI_COLORS) + TONE_ROLES + TONE_SHADE + TONE_SOCK


def _mix(hexcolor, k, toward="#000000"):
    """hexcolor moved a fraction k toward another colour (used for tone shading)."""
    a = [int(hexcolor[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(toward[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(a, b))


def tone_colours(animal):
    """Per skin tone: (fur, shade, sock). Fox socks are dark legs; a cat's 'sock' is its fur."""
    out = []
    for fur in fa.TONES[animal]:
        sock = _mix(fur, 0.6) if animal in ("fox", "devil") else fur   # dark legs / hooves
        out.append((fur, _mix(fur, 0.18), sock))
    return out
LAYER_ORDER = ("fur", "sock", "shade", "ear", "iris", "light", "pink", *fa.EMOJI_COLORS, "bean", "ink", "redpen",
               "detail")
DARK_PAGE_INK = "#f3ede4"   # only the stroke ink changes on dark pages; details sit on the fills


def _rgba(hexcolor):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def role_index(role, slot):
    role = {"redpen": "red"}.get(role, role)   # the red pen paints with the emoji red
    return ROLES.index(role if role not in SLOTTED else f"{role}{slot}")


def palette(coats, animal, ink=fa.INK):
    """One CPAL palette from a coat per slot (coats: list of fa.SLOTS coat dicts)."""
    tones = tone_colours(animal)
    entry = {"ink": ink, "pink": coats[0]["pink"], "bean": coats[0]["bean"], "iris": fa.IRIS[animal],
             **fa.EMOJI_COLORS, **dict(zip(TONE_ROLES, (t[0] for t in tones))),
             **dict(zip(TONE_SHADE, (t[1] for t in tones))), **dict(zip(TONE_SOCK, (t[2] for t in tones)))}
    for s, c in enumerate(coats):
        entry.update({f"{r}{s}": c[r] for r in SLOTTED})
    return [_rgba(entry[r]) for r in ROLES]


def palettes(animal):
    """Palette list + labels + CPAL types. 0 = default coat (light pages), 1 = default
    coat with light ink (dark pages, so CSS `font-palette: dark` works), then every
    other coat and Mixed (light pages; for dark pages override entry 0, the ink)."""
    coats = fa.COATS[animal]
    default = fa.DEFAULT_COAT[animal]
    pals = [palette([coats[default]] * fa.SLOTS, animal), palette([coats[default]] * fa.SLOTS, animal, DARK_PAGE_INK)]
    labels, types = [default, f"{default} (dark page)"], [1, 2]
    for name, coat in coats.items():
        if name != default:
            pals.append(palette([coat] * fa.SLOTS, animal))
            labels.append(name)
            types.append(1)
    pals.append(palette([coats[n] for n in fa.MIXED[animal]], animal))
    labels.append("Mixed")
    types.append(1)
    return pals, labels, types


def build(style, animal="fox", wobble=True, kern=True, color=False):
    w = dict(STYLES[style])
    name = ANIMALS[animal]
    for key in ("family", "ps", "file"):   # the STYLES table is written for the fox
        w[key] = w[key].replace("Fox", name)
        if color:
            w[key] = w[key].replace("Ink", "Color")
    out_path = w["file"]
    fa.OPTS.clear()
    fa.OPTS.update(fa.DEFAULT_OPTS, **w["opts"], animal=animal)
    chars = list(fa.chars(animal)) + list(fa.sequences(animal))
    names = [gname(c) for c in chars]
    zw = [zw_name(cp) for cp in ZERO_WIDTH]
    glyph_order = [".notdef", "space"] + zw + names
    glyphs = {".notdef": notdef_glyph(), "space": TTGlyphPen(None).glyph(), **{z: TTGlyphPen(None).glyph() for z in zw}}
    widths = {".notdef": 600, "space": SPACE_ADVANCE, **{z: 0 for z in zw}}
    profiles = {}
    colr, layer_of, tone_glyphs = {}, {}, []
    ymin, ymax = 0.0, 700.0
    for ch, g in zip(chars, names):
        p, layers = glyph_layers(ch, w, wobble, color)
        x0, y0, x1, y1 = p.bounds
        ymin, ymax = min(ymin, y0), max(ymax, y1)
        widths[g] = round(x1 + w["side"])
        profiles[g] = profile(p)
        glyphs[g] = to_ttglyph(p)
        if color:
            colr[g] = []
            for role in LAYER_ORDER:
                if role in layers:
                    lg = f"{g}.{role}"
                    glyphs[lg] = to_ttglyph(layers[role])
                    layer_of[lg] = g
                    colr[g].append((lg, role_index(role, fa.coat_slot(ch))))
                    ymin, ymax = min(ymin, layers[role].bounds[1]), max(ymax, layers[role].bounds[3])
            if ch in fa.TONED:   # skin-tone variants: same layer glyphs, fur painted in a tone colour
                slot = fa.coat_slot(ch)
                for k, tone in enumerate(TONE_ROLES):
                    tg = f"{g}.{tone}"
                    glyphs[tg] = to_ttglyph(p)
                    widths[tg] = widths[g]
                    tone_glyphs.append(tg)
                    # the whole animal takes the tone: fur and ears, plus its shading and legs
                    swap = {role_index("fur", slot): ROLES.index(tone), role_index("ear", slot): ROLES.index(tone),
                            role_index("shade", slot): ROLES.index(TONE_SHADE[k]),
                            role_index("sock", slot): ROLES.index(TONE_SOCK[k])}
                    colr[tg] = [(lg, swap.get(idx, idx)) for lg, idx in colr[g]]
    glyph_order += tone_glyphs + list(layer_of)
    widths.update({lg: widths[g] for lg, g in layer_of.items()})

    cmap = {0x20: "space"}
    for ch, g in zip(chars, names):
        if ch in fa.SEQUENCES:
            continue   # reached through ccmp ligatures, not the cmap
        cmap[ord(ch)] = g
        if ch in fa.LETTERS:
            cmap[ord(ch.lower())] = g
    for cp, g in ALIASES.items():
        cmap[cp] = g
    for cp in ZERO_WIDTH:
        cmap[cp] = zw_name(cp)
    uvs = [(ord(ch), vs, None) for ch in fa.emoji_set(animal) for vs in (0xFE0E, 0xFE0F)]

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap, uvs=uvs)
    fb.setupGlyf(glyphs)
    glyf = fb.font["glyf"]
    fb.setupHorizontalMetrics({g: (widths[g], getattr(glyf[g], "xMin", 0)) for g in glyph_order})
    asc, desc = 1000, -250
    win_asc, win_desc = max(asc, math.ceil(ymax)), max(-desc, math.ceil(-ymin))
    fb.setupHorizontalHeader(ascent=win_asc, descent=-win_desc, lineGap=0)
    family = w["family"]
    fb.setupNameTable({
        "familyName": family,
        "styleName": w["style"],
        "uniqueFontIdentifier": f"{family} {w['style']} {VERSION}",
        "fullName": f"{family} {w['style']}",
        "psName": f"{w['ps']}-{w['style']}",
        "version": f"Version {VERSION}",
        "copyright": f"Copyright {COPYRIGHT_YEAR} {COPYRIGHT_HOLDER}",
        "licenseDescription": ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
                               "This license is available with a FAQ at: https://openfontlicense.org"),
        "licenseInfoURL": "https://openfontlicense.org",
        "vendorURL": "https://github.com/FreeER/animal-alphabet-fonts",
        "description": f"Hand-drawn capitals where every letter is also a {ANIMALS[animal].lower()}."
                       + (" Colour font (COLR/CPAL) with the ink drawing as fallback." if color else ""),
    })
    bold = w["bold"]
    fb.setupOS2(
        version=4, sTypoAscender=asc, sTypoDescender=desc, sTypoLineGap=0,
        usWinAscent=win_asc, usWinDescent=win_desc,
        sxHeight=700, sCapHeight=700, achVendID="NONE", fsType=0,
        fsSelection=(0x20 if bold else 0x40) | 0x80,  # BOLD or REGULAR, + USE_TYPO_METRICS
        usWeightClass=w["cls"],
    )
    fb.setupPost()
    fb.font["head"].fontRevision = float(VERSION)
    fb.font["head"].macStyle = 1 if bold else 0
    if color:
        fb.setupCOLR(colr)
        pals, labels, types = palettes(animal)
        entry_labels = ["Ink", "Pink", "Toe beans", "Eyes"] + \
                       [f"{n} (coat {s + 1})" for s in range(fa.SLOTS)
                        for n in ("Fur", "Muzzle", "Ears", "Face details", "Shading", "Legs")] + \
                       [f"Emoji {c}" for c in fa.EMOJI_COLORS] + \
                       [f"{n}, skin tone {k + 1}" for n in ("Fur", "Shading", "Legs") for k in range(len(TONE_ROLES))]
        fb.setupCPAL(pals, paletteTypes=types, paletteLabels=labels, paletteEntryLabels=entry_labels)

    fea = "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n"
    # Combined emoji: one ligature per listed sequence (and, in colour fonts, per paw + tone).
    liga = []
    for name, seqs in fa.sequences().items():
        for seq in seqs:
            liga.append(f"  sub {' '.join(cmap[cp] for cp in seq)} by {name};")
    if color:
        for ch in fa.TONED:
            for cp, tone in zip(fa.TONE_MODIFIERS, TONE_ROLES):
                liga.append(f"  sub {cmap[ord(ch)]} {cmap[cp]} by {cmap[ord(ch)]}.{tone};")
    fea += "feature ccmp {\n" + "\n".join(liga) + "\n} ccmp;\n"
    n_kerns = 0
    if kern:
        emoji_names = {gname(c) for c in fa.emoji_set()} | set(fa.sequences())
        pairs = auto_kern(profiles, widths, [g for g in names if g not in emoji_names], w)
        n_kerns = len(pairs)
        fea += "feature kern {\n"
        fea += "".join(f"  pos {a} {b} {v};\n" for (a, b), v in sorted(pairs.items()))
        fea += "} kern;\n"
    addOpenTypeFeaturesFromString(fb.font, fea)
    fb.save(out_path)
    return out_path, n_kerns


VARIANT_DIR = "variants"


def export_variants(color_font_path, animal):
    """Copies of a colour font with each non-default coat (and Mixed) as palette 0 under its
    own family name, for apps that cannot pick a CPAL palette (most desktop apps use 0)."""
    import os
    from fontTools.colorLib.builder import buildCPAL
    from fontTools.ttLib import TTFont

    os.makedirs(VARIANT_DIR, exist_ok=True)
    coats = fa.COATS[animal]
    choices = {n: [c] * fa.SLOTS for n, c in coats.items() if n != fa.DEFAULT_COAT[animal]}
    choices["Mixed"] = [coats[n] for n in fa.MIXED[animal]]
    out = []
    for coat_name, slot_coats in choices.items():
        f = TTFont(color_font_path)
        name = f["name"]
        family, style = name.getDebugName(1), name.getDebugName(2)
        new_family = f"{family} {coat_name.title()}"
        tag = coat_name.title().replace(" ", "")
        for rec in list(name.names):            # drop the old CPAL label names; rebuilt below
            if rec.nameID >= 256:
                name.removeNames(nameID=rec.nameID)
        f["CPAL"] = buildCPAL(
            [palette(slot_coats, animal), palette(slot_coats, animal, DARK_PAGE_INK)], paletteTypes=[1, 2],
            paletteLabels=[coat_name, f"{coat_name} (dark page)"], nameTable=name)
        ps = name.getDebugName(6).split("-")[0] + tag
        for nid, val in ((1, new_family), (3, f"{new_family} {style} {VERSION}"), (4, f"{new_family} {style}"),
                         (6, f"{ps}-{style}")):
            name.setName(val, nid, 3, 1, 0x409)
            name.setName(val, nid, 1, 0, 0)
        stem = os.path.basename(color_font_path)[:-4]
        bold = stem.endswith("-Bold")
        path = os.path.join(VARIANT_DIR, f"{stem.removesuffix('-Bold')}-{tag}{'-Bold' if bold else ''}.ttf")
        f.save(path)
        out.append(path)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--animals", default=",".join(ANIMALS))
    ap.add_argument("--styles", default=",".join(STYLES))
    ap.add_argument("--kinds", default="ink,color", help="ink = one-colour fonts, color = COLR colour fonts")
    ap.add_argument("--no-wobble", action="store_true")
    ap.add_argument("--no-kern", action="store_true")
    a = ap.parse_args()
    for kind in a.kinds.split(","):
        for animal in a.animals.split(","):
            for style in a.styles.split(","):
                path, n = build(style, animal, wobble=not a.no_wobble, kern=not a.no_kern, color=kind == "color")
                print(f"{path}: {len(fa.chars())} characters, {n} kerning pairs")
                if kind == "color":
                    print(f"  + {len(export_variants(path, animal))} coat variants in {VARIANT_DIR}/")
