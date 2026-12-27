#!/usr/bin/env python3
"""Pages set in the built Poses fonts, rendered to studies/renders/font/ (system python3: numpy, Pillow, fontTools via .venv not needed).

    python3 tests/poses_pages.py [--browser chrome|firedragon] [--only specimen,headlines,pages,small,ink]

specimen-<creature>  every mapped character; headlines  real headlines in all five; pages  white / coloured / dark
pages (dark uses `font-palette: dark`); small  16-64 px; ink  the one-colour fonts. FireDragon files end in -ff.
"""
import argparse
import html
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from poses_compare import NAMES, OUT, ROOT, shot

KEY = {"fox": "Fox", "cat": "Cat", "dog": "Puppy", "devil": "Devil", "skel": "Skeleton"}
HEAD = {"fox": ["Fox Fest", "Autumn in the Woods", "The Quick Brown Fox"], "cat": ["Cat Cafe", "Nine Lives Later", "Jazz Purr Quartet"],
        "dog": ["Puppy Parade", "Good Boy Wanted", "Walk Every Day"], "devil": ["Devil May Care", "Hot Wings Tonight", "Speak of Mischief"],
        "skel": ["Dem Dry Bones", "Haunted Museum", "Skeleton Crew"]}


def css():
    out = []
    for c, n in KEY.items():
        for kind in ("Color", "Ink"):
            out.append(f'@font-face{{font-family:"{c}{kind}";src:url("file://{ROOT}/fonts-poses/{n}Poses-{kind}.ttf")}}')
        out.append(f'.{c}{{font-family:"{c}Color"}} .{c}i{{font-family:"{c}Ink"}}')
    return "".join(out) + "body{margin:0;font-family:sans-serif;color:#2b211b;background:#fff}div{line-height:1.25}small{font:13px sans-serif;opacity:.6;display:block}" \
        ".dark{background:#1c1b22;color:#f3ede4;font-palette:dark}p{margin:0}"


def pages():
    e = html.escape
    for c in KEY:
        chars = list(json.loads((OUT / f"metrics-{c}.json").read_text())["chars"])
        w = "".join(f'<span style="display:inline-block;margin:0 14px 6px 0">{e(ch)}</span>' for ch in chars)
        yield f"specimen-{c}", f'<div class="{c}" style="font-size:165px;padding:24px;background:#eef1f3;line-height:1.22">{w}</div>', 1500, 230 * (len(chars) // 8 + 2)
    yield "headlines", "".join(f'<div class="{c}" style="padding:10px 30px">' + "".join(f'<p style="font-size:{s}px">{e(t)}</p>' for t, s in zip(HEAD[c], (130, 84, 84))) + "</div>" for c in KEY), 1500, 2000
    rows = ""
    for bg, cls in (("#ffffff", ""), ("#f2c94c", ""), ("#2f6f73", ""), ("#c2466b", ""), ("#1c1b22", "dark"), ("#000000", "dark")):
        rows += f'<div class="{cls}" style="background:{bg};padding:4px 20px;font-size:96px;white-space:nowrap">' + " ".join(f'<span class="{c}">{t}</span>' for c, t in zip(KEY, ("AHX", "XOT", "AXS", "HNZ", "HOG"))) + "</div>"
    yield "pages", rows, 2300, 780
    rows = ""
    for px in (16, 20, 24, 32, 48, 64):
        rows += f'<small>{px} px</small>' + "".join(f'<div class="{c}" style="font-size:{px}px">{e(HEAD[c][1])} &nbsp; {e(HEAD[c][2])}</div>' for c in KEY)
    yield "small", f'<div style="padding:16px">{rows}</div>', 1500, 1700
    TXT = ["Fox & Friends: 50% off!", "“Really?” – yes, it’s #1", "Room 204 (7:30-9:15)…", "me@den.org / $12 + £3 = €9*"]
    yield "punctuation", "".join(f'<div class="{c}" style="padding:4px 20px;font-size:62px">' + " &nbsp; ".join(map(e, TXT)) + "</div>" for c in KEY), 2100, 1500
    yield "ink", "".join(f'<div class="{c}i" style="padding:6px 20px"><p style="font-size:104px;word-break:break-all">ABCDEFGHIJKLMNOPQRSTUVWXYZ</p><p style="font-size:32px">{e(HEAD[c][1])} {e(HEAD[c][2])}</p></div>' for c in KEY), 1700, 2300


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--browser", default="chrome")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    for name, body, w, h in pages():
        if a.only and not any(name.startswith(o) for o in a.only.split(",")):
            continue
        f = OUT / f"{name}.html"
        f.write_text(f'<!doctype html><meta charset="utf-8"><title>{name}</title><style>{css()}</style>{body}')
        png = OUT / f"{name}{'' if a.browser == 'chrome' else '-ff'}.png"
        im = shot(f, png, w, h, a.browser)
        # cut the unused window below the content
        a_ = np.asarray(im); used = np.nonzero((a_ != a_[-1]).any((1, 2)))[0]
        im = im.crop((0, 0, im.size[0], min(im.size[1], int(used[-1]) + 30))) if len(used) else im
        im.save(png)
        print(png, im.size)
