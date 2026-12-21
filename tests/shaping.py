#!/usr/bin/env python3
"""Shape combined emoji with HarfBuzz (the engine in Chromium, Firefox and GTK) and check the result.

    .venv/bin/python tests/shaping.py FONT.ttf [...]

For each case, the visible glyphs (non-zero advance) must equal the expected
list. Colour fonts (with a COLR table) also turn paw + skin tone into a tone
glyph; ink fonts show the plain paw and drop the modifier. Exit 1 on any miss.
"""
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ZWJ, VS16 = "‍", "️"
CASES = [
    # (label, text, expected visible glyphs in colour fonts, in ink fonts (None = same))
    ("heart on fire", "❤" + VS16 + ZWJ + "\U0001F525", ["heart_fire"], None),
    ("heart on fire, no VS16", "❤" + ZWJ + "\U0001F525", ["heart_fire"], None),
    ("mending heart", "❤" + VS16 + ZWJ + "\U0001FA79", ["heart_mending"], None),
    ("black cat", "\U0001F408" + ZWJ + "⬛", ["cat_black"], None),   # cat fonts only (CAT_ONLY)
    ("heart + fire, not joined", "❤\U0001F525", ["uni2764", "u1F525"], None),
    ("cat + square, not joined", "\U0001F408 ⬛", ["u1F408", "space", "uni2B1B"], None),
    ("thumbs up", "\U0001F44D", ["u1F44D"], None),
    ("thumbs up, medium tone", "\U0001F44D\U0001F3FD", ["u1F44D.tone3"], ["u1F44D"]),
    ("wave, darkest tone", "\U0001F44B\U0001F3FF", ["u1F44B.tone5"], ["u1F44B"]),
    ("pray, lightest tone", "\U0001F64F\U0001F3FB", ["u1F64F.tone1"], ["u1F64F"]),
    ("heart with VS16", "❤" + VS16, ["uni2764"], None),
    ("tone on a letter (no paw)", "A\U0001F3FD", ["A"], None),
]


CAT_ONLY = {"black cat", "cat + square, not joined"}   # 🐈 is drawn only by the cat fonts


def visible(font_path, text):
    blob = hb.Blob.from_file_path(font_path)
    font = hb.Font(hb.Face(blob))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {})
    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if pos.x_advance:
            out.append(font.glyph_to_string(info.codepoint))
    return out


def main(paths):
    bad = 0
    for path in paths:
        color = "COLR" in TTFont(path)
        cat = "CatAlphabet" in path
        cases = [c for c in CASES if cat or c[0] not in CAT_ONLY]
        misses = []
        for label, text, exp_color, exp_ink in cases:
            want = exp_color if color or exp_ink is None else exp_ink
            got = visible(path, text)
            if got != want:
                misses.append(f"    {label}: got {got}, want {want}")
        bad += bool(misses)
        print(f"{path}: {len(cases) - len(misses)}/{len(cases)} cases ok")
        print("\n".join(misses)) if misses else None
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
