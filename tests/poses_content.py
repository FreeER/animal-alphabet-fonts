#!/usr/bin/env python3
"""Coverage and structure of the Poses fonts (.venv python): every rig character mapped, lowercase = capitals,
space/NBSP/aliases, colour and ink fonts map the same characters, each colour glyph has version 1 and version 0
records with the same layers, two palettes flagged light/dark. Then the OTS sanitizer. Exit 1 on any gap."""
import json
import pathlib
import subprocess
import sys

from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build_font as bf

SAMPLE = "The quick brown fox jumps over 13 lazy dogs: “Really?” – Yes, it’s 100% true! (Call 0456 789.)"
bad = 0


def check(ok, what):
    global bad
    if not ok:
        bad += 1
        print("  FAIL", what)


for creature, name in bf.ANIMALS.items():
    chars = json.loads((ROOT / f"studies/renders/font/metrics-{creature}.json").read_text())["chars"]
    fonts = {k: TTFont(ROOT / f"fonts-poses/{name}Poses-{k}.ttf") for k in ("Color", "Ink")}
    maps = {k: f.getBestCmap() for k, f in fonts.items()}
    f, cm = fonts["Color"], maps["Color"]
    check(set(cm) == set(maps["Ink"]), "colour and ink fonts map different characters")
    for k, font in fonts.items():
        m = maps[k]
        check(all(ord(c) in m for c in chars), f"{k}: rig characters missing")
        check(all(m.get(ord(c.lower())) == m[ord(c)] for c in chars if c.isupper() and c.lower() not in chars), f"{k}: lowercase")
        check(m.get(0x20) and m.get(0xA0) == m.get(0x20), f"{k}: space/NBSP")
        check(all(font["hmtx"][m[ord(c)]][0] > 0 for c in chars), f"{k}: zero width")
        check(all(font["glyf"][m[ord(c)]].numberOfContours for c in chars), f"{k}: empty glyph")
        r = subprocess.run([sys.executable, "-m", "ots", str(ROOT / f"fonts-poses/{name}Poses-{k}.ttf"), "/dev/null"], capture_output=True, text=True)
        check(r.returncode == 0, f"{k}: OTS {r.stdout}{r.stderr}")
    t = f["COLR"].table
    recs = t.LayerRecordArray.LayerRecord
    v0 = {r.BaseGlyph: [x.LayerGlyph for x in recs[r.FirstLayerIndex:r.FirstLayerIndex + r.NumLayers]]
          for r in t.BaseGlyphRecordArray.BaseGlyphRecord}

    def leaves(p):   # runs of layers two glyphs share are nested lists
        if p.Format == 1:
            return [g for q in t.LayerList.Paint[p.FirstLayerIndex:p.FirstLayerIndex + p.NumLayers] for g in leaves(q)]
        return [p.Glyph]
    v1 = {r.BaseGlyph: leaves(r.Paint) for r in t.BaseGlyphList.BaseGlyphPaintRecord}
    check(f["COLR"].version == 1 and v0 == v1, "COLR v0 and v1 layers differ")
    check(set(v1) == {cm[ord(c)] for c in chars}, "characters without colour")
    check(len(f["CPAL"].palettes) == 2 and list(f["CPAL"].paletteTypes) == [1, 2], "palettes")
    un = "".join(sorted({c for c in SAMPLE if ord(c) not in cm}))
    print(f"{creature}: {len(chars)} drawn characters, {len(cm)} mapped, layers per glyph {min(map(len, v1.values()))}-{max(map(len, v1.values()))}, "
          f"not in the font yet: {un or '-'}")
print("ok" if not bad else f"{bad} problem(s)")
sys.exit(bool(bad))
