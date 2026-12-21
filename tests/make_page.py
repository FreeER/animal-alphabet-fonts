#!/usr/bin/env python3
"""Render the test pages with the current Regular + Bold fonts embedded (open them in any browser).

tests/real-content.template.html -> tests/real-content.html  (posters, cards, body text, wrapping)
tests/punctuation.template.html  -> tests/punctuation.html   (every mark, both weights, in sentences)
tests/small-sizes.template.html  -> tests/small-sizes.html   (display vs Text cut at 14-24 px)
tests/animals.template.html      -> tests/animals.html       (fox vs cat, side by side)
tests/color.template.html        -> tests/color.html         (colour fonts on light and dark pages)
tests/variants.template.html     -> tests/variants.html      (every coat via CSS palettes, Mixed, a standalone file)
tests/emoji.template.html        -> tests/emoji.html         (all emoji, real VS16/skin-tone text, ink + colour)
"""
import base64
import pathlib

here = pathlib.Path(__file__).resolve().parent


def b64(name):
    return base64.b64encode((here.parent / name).read_bytes()).decode()


FONTS = {  # placeholder -> font file (longest placeholders first so none is a prefix of another)
    "__CAT_BLACK_B64__": "variants/CatAlphabet-Color-Black.ttf",
    "__FOXC_TEXT_B64__": "FoxAlphabet-ColorText.ttf",
    "__FOXC_BOLD_B64__": "FoxAlphabet-Color-Bold.ttf",
    "__FOXC_B64__": "FoxAlphabet-Color.ttf",
    "__CATC_TEXT_B64__": "CatAlphabet-ColorText.ttf",
    "__CATC_BOLD_B64__": "CatAlphabet-Color-Bold.ttf",
    "__CATC_B64__": "CatAlphabet-Color.ttf",
    "__CAT_TEXT_BOLD_B64__": "CatAlphabet-InkText-Bold.ttf",
    "__CAT_TEXT_B64__": "CatAlphabet-InkText.ttf",
    "__CAT_BOLD_B64__": "CatAlphabet-Ink-Bold.ttf",
    "__CAT_B64__": "CatAlphabet-Ink.ttf",
    "__FONT_TEXT_BOLD_B64__": "FoxAlphabet-InkText-Bold.ttf",
    "__FONT_TEXT_B64__": "FoxAlphabet-InkText.ttf",
    "__FONT_BOLD_B64__": "FoxAlphabet-Ink-Bold.ttf",
    "__FONT_B64__": "FoxAlphabet-Ink.ttf",
}
for name in ("real-content", "punctuation", "small-sizes", "animals", "color", "variants", "emoji"):
    page = (here / f"{name}.template.html").read_text()
    for key, fname in FONTS.items():
        if key in page:
            page = page.replace(key, b64(fname))
    out = here / f"{name}.html"
    out.write_text(page)
    print(out)
