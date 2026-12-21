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

if __name__ == "__main__":
    import sys
    from fontTools.ttLib import TTFont
    bad = 0
    for path in sys.argv[1:]:
        cmap = TTFont(path).getBestCmap()
        print(path)
        for name, text in CASES.items():
            missing = sorted({c for c in text if ord(c) not in cmap})
            bad += bool(missing)
            print(f"  {name:7} missing: {' '.join(repr(c) for c in missing) or '-'}")
    sys.exit(1 if bad else 0)
