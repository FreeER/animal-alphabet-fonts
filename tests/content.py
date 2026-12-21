"""Real-world test strings for the fox font, plus a coverage check against the built font."""
CASES = {
    "poster": "Fox Fest",
    "card": "Happy Birthday!",
    "sign": "Welcome to Juniper's Room",
    "cover": "The Fox Who Counted Stars",
    "menu": "Today's Specials",
    "body": ("Foxes are small to medium-sized omnivores. They have a flattened skull, "
             "upright triangular ears, a pointed snout and a long bushy tail. "
             "Twelve species belong to the genus Vulpes, the true foxes."),
    "tight": "Autumn in the Woods",
    "wrap": "Extraordinarily Mischievous Woodland Neighbours",
    "hours": "Open 9am\u20135pm \u00b7 Tel: 01632 960 734",
    "prices": "Blackberry crumble \u2014 \u00a34.50 / $12 / \u20ac3",
    # emoji as phones send them: VS16 after ❤/☺, a skin-tone modifier on 👍
    "emoji": "Love it \u2764\ufe0f\U0001F602\U0001F44D\U0001F3FD so cute \U0001F98A\U0001F431\U0001F43E\u2728\u263a\ufe0f",
    # combined emoji: ZWJ sequences and skin tones (tests/shaping.py checks they join)
    "combined": "\u2764\ufe0f\u200d\U0001F525 \U0001F408\u200d\u2B1B \u2764\ufe0f\u200d\U0001FA79 \U0001F44D\U0001F3FB\U0001F44B\U0001F3FF",
    "quote": "\u201cReally?\u201d she asked. \u201cYes \u2014 100% foxes!\u201d (Note: #1 @ 7:30\u2026)",
}

def font_animal(path):
    """fox / cat / dog / devil / skel from a font file name (FoxAlphabet-…, PuppyAlphabet-…)."""
    import os
    import build_font
    base = os.path.basename(path)
    return next(a for a, name in build_font.ANIMALS.items() if base.startswith(name + "Alphabet"))


if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from fontTools.ttLib import TTFont
    import fox_alphabet as fa
    bad = 0
    for path in sys.argv[1:]:
        cmap = TTFont(path).getBestCmap()
        animal = font_animal(path)
        print(path)
        for name, text in CASES.items():
            # another animal's own emoji (🦊 in a cat font, ...) is left to the system font
            missing = sorted({c for c in text if ord(c) not in cmap and fa.has(c, animal)})
            bad += bool(missing)
            print(f"  {name:7} missing: {' '.join(repr(c) for c in missing) or '-'}")
        # and the other way round: no font draws another animal's emoji
        foreign = sorted(c for c, a in fa.OWN_EMOJI.items() if len(c) == 1 and a != animal and ord(c) in cmap)
        bad += bool(foreign)
        print(f"  foreign  emoji: {' '.join(foreign) or '-'}")
    sys.exit(1 if bad else 0)
