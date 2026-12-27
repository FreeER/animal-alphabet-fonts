#!/usr/bin/env python3
"""PNG sheets of the line fonts, drawn from the built TTF files (HarfBuzz shaping, so kerning
is applied; line pitch = the font's own ascent + descent), rasterized by rsvg-convert.

    .venv/bin/python tests/line_sheets.py OUTDIR [--creatures cat,fox] [--only specimen,text,...]

Per creature: specimen (every glyph, Regular and Bold), text (real sentences at 64-16 px),
blind (glyphs in a shuffled order without labels, for reviewers). One `families` sheet for all.
"""
import argparse
import pathlib
import random
import subprocess

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAMES = {"cat": "Cat", "fox": "Fox", "dog": "Puppy", "devil": "Devil", "skel": "Skeleton"}
CAPS, DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789"
MARKS = ".,!?'\"‘’“”-–—:;…·•()/+=*#%&@$£€"
SENTENCES = [
    (64, "Midnight Garden Party"),
    (48, "“Really?” she asked. “Yes — 100%!”"),
    (40, "Tickets: £4.50 / $12 / €3 · Doors 7:30"),
    (32, "Wait… it’s the old den (by the oak); don’t go in."),
    (32, "Call 01632 960 789 & ask for #6 @ the desk + 2 = 8 * tea"),
    (24, "The quick brown fox jumps over the lazy dog, twice – and again."),
    (20, "Pack my box with five dozen liquor jugs! 'Why?' \"No reason.\""),
    (16, "Drifters rest; dirt roads turn to dust. Street lights start at 6:45."),
]


class Font:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.gs, self.order = self.tt.getGlyphSet(), self.tt.getGlyphOrder()
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        self.asc, self.desc = self.tt["hhea"].ascent, -self.tt["hhea"].descent
        self.upm = self.tt["head"].unitsPerEm
        self.cache = {}

    def path(self, g):
        if g not in self.cache:
            pen = SVGPathPen(self.gs)
            self.gs[g].draw(pen)
            self.cache[g] = pen.getCommands()
        return self.cache[g]

    def line(self, text, x, y, px):
        """SVG for one line with its baseline at y; returns (svg, width in px)."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        s, cx, out = px / self.upm, 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            d = self.path(self.order[info.codepoint])
            if d:
                out.append(f'<path transform="translate({x + (cx + pos.x_offset) * s:.2f},{y:.2f}) scale({s:.5f},{-s:.5f})" d="{d}"/>')
            cx += pos.x_advance
        return "".join(out), cx * s


def save(body, w, h, out):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}"><rect width="100%" height="100%" fill="#fff"/>'
           f'<g fill="#1c1b1a">{"".join(body)}</g></svg>')
    subprocess.run(["rsvg-convert", "-o", str(out)], input=svg.encode(), check=True)
    print(out)


def paragraph(font, rows, x, y, leading=1.0):
    """rows = (px, text); returns svg parts, the y below the last line and the widest line."""
    parts, wide = [], 0
    for px, text in rows:
        pitch = (font.asc + font.desc) / font.upm * px * leading
        svg, w = font.line(text, x, y + font.asc / font.upm * px, px)
        parts.append(svg)
        wide, y = max(wide, w), y + pitch
    return parts, y, wide


def grid(font, chars, x, y, px, cols, cell):
    parts = []
    for i, ch in enumerate(chars):
        _, w = font.line(ch, 0, 0, px)
        cx = x + (i % cols) * cell + (cell - w) / 2
        parts.append(font.line(ch, cx, y + (i // cols) * px * 1.32 + px * 0.95, px)[0])
    return parts, y + ((len(chars) + cols - 1) // cols) * px * 1.32


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--creatures", default=",".join(NAMES))
    ap.add_argument("--only", default="specimen,text,blind,families")
    a = ap.parse_args()
    out, only = pathlib.Path(a.outdir), a.only.split(",")
    out.mkdir(parents=True, exist_ok=True)
    chosen = a.creatures.split(",")
    fonts = {(c, s): Font(ROOT / "fonts-line" / f"{NAMES[c]}Line-{s}.ttf") for c in chosen for s in ("Regular", "Bold")}
    for c in chosen:
        reg, bold = fonts[c, "Regular"], fonts[c, "Bold"]
        if "specimen" in only:
            for kind, chars, px, cols in (("letters", CAPS, 130, 9), ("extras", DIGITS + MARKS, 130, 10)):
                cell = 160 if kind == "letters" else 144
                p1, y = grid(reg, chars, 20, 10, px, cols, cell)
                p2, y = grid(bold, chars, 20, y + 30, px, cols, cell)
                save(p1 + p2, 40 + cols * cell, y + 20, out / f"{c}-{kind}.png")
        if "text" in only:
            p1, y, w1 = paragraph(reg, SENTENCES, 24, 16)
            block = "The street artist drew six foxes, three dogs and a very sad skeleton under the stairs. Rest, they said; it starts at dusk."
            words, lines = block.split(), [""]
            for word in words:
                trial = (lines[-1] + " " + word).strip()
                if reg.line(trial, 0, 0, 28)[1] > 900:
                    lines.append(word)
                else:
                    lines[-1] = trial
            p2, y, w2 = paragraph(reg, [(28, t) for t in lines], 24, y + 20)
            p3, y, w3 = paragraph(bold, [(px, t) for px, t in SENTENCES if px in (64, 32, 20, 16)], 24, y + 20)
            save(p1 + p2 + p3, max(w1, w2, w3) + 48, y + 20, out / f"{c}-text.png")
        if "blind" in only:
            for font, tag in ((reg, "blind"), (bold, "blind-bold")):
                chars = list(CAPS + DIGITS + "!?&@#%$£€*()/+=" + (".,:;…-–—•‘’“”" if tag == "blind-bold" else ""))
                random.Random(f"{c}-{tag}").shuffle(chars)
                p, y = grid(font, chars, 20, 10, 110, 10, 132)
                save(p, 40 + 1320, y + 20, out / f"{c}-{tag}.png")
                (out / f"{c}-{tag}-key.txt").write_text("\n".join(" ".join(chars[i:i + 10]) for i in range(0, len(chars), 10)))
    if "families" in only:
        parts, y, wide = [], 16, 0
        for c in chosen:
            for s, text in (("Regular", f"{NAMES[c]} Alphabet Line"), ("Bold", "Hamburgers 0123456789 — (R&D)?!")):
                p, y, w = paragraph(fonts[c, s], [(64, text)], 24, y)
                parts, wide = parts + p, max(wide, w)
        save(parts, wide + 48, y + 16, out / "families.png")


if __name__ == "__main__":
    main()
