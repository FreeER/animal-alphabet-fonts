#!/usr/bin/env python3
"""tests/line-fonts.template.html -> tests/line-fonts.html: the ten line fonts embedded, at the
browser's normal line height, with lowercase input and an emoji (which must fall back)."""
import base64
import pathlib

here = pathlib.Path(__file__).resolve().parent
NAMES = ("Cat", "Fox", "Puppy", "Devil", "Skeleton")
faces = "".join(
    f'@font-face{{font-family:"{n} Alphabet Line";font-weight:{w};src:url(data:font/ttf;base64,'
    + base64.b64encode((here.parent / "fonts-line" / f"{n}Line-{s}.ttf").read_bytes()).decode() + ")}"
    for n in NAMES for s, w in (("Regular", 400), ("Bold", 700)))
rows = "".join(
    f'<div style="font-family:\'{n} Alphabet Line\',sans-serif"><p class="a bx">{n} Alphabet<br><b>Drifters Rest</b></p>'
    f'<p class="b">Dirt roads turn to dust under the stars; “really?” she asked (it’s 6:45) — yes, 100%! Tickets £4.50 / $12 / €3 &amp; '
    f'tea @ the old den… <b>Bold starts here: order #7, don’t trust street signs.</b> 😀</p>'
    f'<p class="c">The quick brown fox jumps over the lazy dog, twice – and again.</p></div>' for n in NAMES)
out = here / "line-fonts.html"
out.write_text((here / "line-fonts.template.html").read_text().replace("__FACES__", faces).replace("__ROWS__", rows))
print(out)
