#!/usr/bin/env python3
"""Compare every glyph of the built Poses colour fonts with the rig's own drawing, in the same browser at the same size.

    python3 tests/poses_compare.py [creature ...] [--browser chrome|firedragon] [--px 300] [--keep]

(system python3: needs numpy + Pillow.) The rig drawings come from the builder's cache, without page rectangle and
ground shadow and with the halo in white; the font glyphs are set on a white page at the same place and scale.
Per character: `off` = share of the drawing's pixels whose colour differs by more than 40 of 255 in any channel
(antialiasing along edges ends up here), `lost` = pixels left of those after a 3 x 3 erosion, i.e. differences more
than about two pixels thick: a missing detail, a wrong colour, wrong stacking.
Small islands cut off by a gap, which the builder drops on purpose, are left out (listed at the end). Exit 1 if any glyph has more than
--max-lost such pixels. Writes studies/renders/font/diff-<creature>.png (rig | font | difference, worst first).
"""
import argparse
import json
import pathlib
import pickle
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "studies/renders/font"
NAMES = {"fox": "Fox", "cat": "Cat", "dog": "Puppy", "devil": "Devil", "skel": "Skeleton"}
COLS = 6


def shot(page, png, w, h, browser):
    """Screenshot of a local HTML file in a throwaway profile."""
    prof = tempfile.mkdtemp(prefix="poses-prof-")
    try:
        if browser == "chrome":
            cmd = ["google-chrome-stable", "--headless=new", f"--user-data-dir={prof}", "--hide-scrollbars", "--no-first-run",
                   "--force-device-scale-factor=1", "--virtual-time-budget=20000", f"--window-size={w},{h}", f"--screenshot={png}", f"file://{page}"]
        else:
            cmd = ["firedragon", "--headless", "--no-remote", "--profile", prof, f"--window-size={w},{h}", "--screenshot", str(png), f"file://{page}"]
        pathlib.Path(png).unlink(missing_ok=True)
        subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=110)
        return Image.open(png).convert("RGB")
    finally:
        shutil.rmtree(prof, ignore_errors=True)


def ref_svg(text, tag):
    text = text.replace('id="', f'id="{tag}').replace("url(#", f"url(#{tag}")   # ids repeat between letters
    text = re.sub(r"<ellipse[^>]*/>", "", text)
    text = re.sub(r"<rect[^>]*/>", "", text, count=1)
    return re.sub(r"^<svg[^>]*>|</svg>$", "", text.replace('stroke="#eef1f3"', 'stroke="#ffffff"'))


def erode(m):
    out = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("creatures", nargs="*", default=list(NAMES))
    ap.add_argument("--browser", default="chrome")
    ap.add_argument("--px", type=float, default=300, help="letter height (cap line to baseline, 70 cells) in pixels")
    ap.add_argument("--fonts", default=str(ROOT / "fonts-poses"))
    ap.add_argument("--max-lost", type=int, default=40)
    a = ap.parse_args()
    bad = False
    for cr in a.creatures or NAMES:
        meta = json.loads((OUT / f"metrics-{cr}.json").read_text())
        svgs = pickle.loads(next((OUT / "cache").glob(f"{cr}-*.pickle")).read_bytes())
        chars = [c for c in meta["chars"] if c in svgs]
        q = a.px / 70                       # pixels per cell
        cw = int(max(meta["chars"][c]["advance"] for c in chars) / 10 * q) + 24
        chh = int(125 * q)
        rows = -(-len(chars) // COLS)
        W, H = cw * COLS, chh * rows
        base = 110 * q                      # baseline within a cell
        em = 1000 / 10 * q                  # font size in px: 10 units = 1 cell
        refs, fonts = [], []
        for i, c in enumerate(chars):
            m = meta["chars"][c]
            X, Y = (i % COLS) * cw + 12, (i // COLS) * chh
            s = m["s"] * q
            refs.append(f'<g transform="translate({X + m["tx"] * q:.3f},{Y + base + (m["ty"] - 105) * q:.3f}) scale({s:.5f})">{ref_svg(svgs[c], f'g{i}-')}</g>')
            esc = {"&": "&amp;", "<": "&lt;", ">": "&gt;"}.get(c, c)
            fonts.append(f'<text x="{X}" y="{Y + base:.3f}">{esc}</text>')
        head = f'<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:P;src:url("file://{a.fonts}/{NAMES[cr]}Poses-Color.ttf")}}' \
               f'body{{margin:0;background:#fff}}svg{{display:block}}text{{font:{em:.3f}px P;white-space:pre}}</style><svg width="{W}" height="{H}">'
        with tempfile.TemporaryDirectory(prefix="poses-cmp-") as td:
            td = pathlib.Path(td)
            (td / "r.html").write_text(head + "".join(refs) + "</svg>")
            (td / "f.html").write_text(head + "".join(fonts) + "</svg>")
            R = np.asarray(shot(td / "r.html", td / "r.png", W, H, a.browser))
            F = np.asarray(shot(td / "f.html", td / "f.png", W, H, a.browser))
        R, F = R[:H, :W], F[:H, :W]
        D = (np.maximum(R, F) - np.minimum(R, F)).max(2)      # stay in uint8: as int64 the page-size arrays took gigabytes
        res = []
        for i, c in enumerate(chars):
            y, x = (i // COLS) * chh, (i % COLS) * cw
            sl = (slice(y, y + chh), slice(x, x + cw))
            body = ((R[sl] < 250).any(2) | (F[sl] < 250).any(2)).sum()
            m = D[sl] > 40
            mc = meta["chars"][c]
            for x0, y0, x1, y1 in mc["crumbs"]:      # islands the builder drops on purpose
                gx, gy = (lambda v: 12 + (mc["s"] * v + mc["tx"]) * q), (lambda v: base + (mc["s"] * v + mc["ty"] - 105) * q)
                m[int(gy(y0)) - 1:int(gy(y1)) + 2, int(gx(x0)) - 1:int(gx(x1)) + 2] = False
            res.append((int(erode(m).sum()), 100 * m.sum() / max(1, body), D[sl].sum() / max(1, body), c, sl))
        res.sort(key=lambda r: (-r[0], -r[1]))
        print(f"{cr} ({a.browser}, {a.px:.0f} px): mean off {np.mean([r[1] for r in res]):.2f} %, mean difference "
              f"{np.mean([r[2] for r in res]):.2f} of 255, glyphs with lost > {a.max_lost}: {sum(r[0] > a.max_lost for r in res)}")
        print("   " + "  ".join(f"{c}:{off:.1f}%/{lost}" for lost, off, _, c, _ in sorted(res, key=lambda r: r[3])))
        print("   crumbs dropped: " + (" ".join(f"{c}x{len(meta['chars'][c]['crumbs'])}" for c in chars if meta['chars'][c]['crumbs']) or "-"))
        bad |= any(r[0] > a.max_lost for r in res)
        strips = []
        for lost, off, _, c, sl in res[:6]:
            strips.append(np.concatenate([R[sl], F[sl], 255 - np.repeat(np.clip(D[sl].astype("int16") * 2, 0, 255)[..., None], 3, 2)], 1))
        Image.fromarray(np.concatenate(strips, 0).astype("uint8")).save(OUT / f"diff-{cr}{'' if a.browser == 'chrome' else '-ff'}.png")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
