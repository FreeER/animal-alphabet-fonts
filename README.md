# Animal Alphabet Fonts

Hand-drawn capitals where every letter is also a **fox**, or a **cat**. It started from the
"it's the alphabet but with cats" meme; every drawing here is original.

![Fox Alphabet, colour](fox-alphabet-color.png)
![Cat Alphabet, colour](cat-alphabet-color.png)

Each font has A–Z (typing lowercase gives the same animals), fox- or cat-styled digits and
punctuation (paw-print full stops, tail commas, ear quotes), and 44 emoji drawn as foxes or
cats, with skin tones and a few joined emoji.

![Fox emoji](fox-emoji-color.png)
![Cat emoji](cat-emoji-color.png)

## The fonts

There are 24 families, each in Regular and Bold:

| Family | Use it for |
|---|---|
| **Fox Alphabet Ink** / **Cat Alphabet Ink** | Headlines (about 32px and up), one colour. Takes your text colour. |
| **Fox Alphabet Ink Text** / **Cat Alphabet Ink Text** | Small sizes (14–32px): heavier pen, simpler shapes, looser spacing. |
| **Fox Alphabet Color** / **Cat Alphabet Color** | Full-colour headlines (COLR/CPAL colour font). |
| **Fox Alphabet Color Text** / **Cat Alphabet Color Text** | Full colour at small sizes. |
| **… Color Arctic / Silver / Fennec / Mixed** (fox) | Other coats. *Mixed* gives each letter a different coat. |
| **… Color Ginger / Black / Siamese / Mixed** (cat) | Other coats. |

The main fonts are in the repository root. The coat families are in [`variants/`](variants/).
Apps without colour-font support show the ink drawing instead.

## Install

- **Linux:** copy the `.ttf` files to `~/.local/share/fonts/`, then run `fc-cache -f`.
- **macOS:** double-click a font and choose *Install Font*.
- **Windows:** right-click the fonts and choose *Install*.

## On the web

```css
@font-face { font-family: "Fox Alphabet Color"; src: url(FoxAlphabet-Color.ttf); }
@font-face { font-family: "Fox Alphabet Color"; src: url(FoxAlphabet-Color-Bold.ttf); font-weight: 700; }

h1 { font-family: "Fox Alphabet Color"; }
```

Every coat is a palette inside each Color font:

| Palette | Fox | Cat |
|---|---|---|
| 0 | Red (default) | Grey tabby (default) |
| 1 | Red, for dark pages | Grey tabby, for dark pages |
| 2 | Arctic | Ginger |
| 3 | Silver | Black |
| 4 | Fennec | Siamese |
| 5 | Mixed | Mixed |

```css
@font-palette-values --arctic { font-family: "Fox Alphabet Color"; base-palette: 2; }
h1 { font-palette: --arctic; }

/* dark pages: the default coat has a dark-page palette… */
.dark h1 { font-palette: dark; }

/* …and any other coat can switch its ink to light */
@font-palette-values --arctic-dark {
  font-family: "Fox Alphabet Color";
  base-palette: 2;
  override-colors: 0 #f3ede4;
}
```

## Emoji

The fonts draw these emoji themselves:

😂 🤣 😭 😘 🥰 😍 😊 😁 🥺 😅 ☺ 🙄 😆 😉 🙂 😳 😎 😢 😡 😀 😴 😇 🤔 🦊 🐱 ❤ ♥ 💕 💔 ✨ ⭐ 🔥 💯 🎉 ✅ ✔ 👍 🙏 👏 👋 🐾 🐈 ⬛ 🩹

Joined emoji and variations:

- ❤️‍🔥, ❤️‍🩹 and 🐈‍⬛ are drawn as single glyphs.
- In the Color fonts, skin tones on 👍 🙏 👏 👋 recolour the whole animal.
- On its own, ⬛ is a cat in a cardboard box (cat fonts) or a fox den (fox fonts).

Where they show up:

- **Browsers:** Chrome, Edge, Firefox and Safari use these drawings, including for the ❤️-style
  variants phones send.
- **GTK desktop apps (via Pango):** most emoji still come from the system emoji font; only
  ☺ ❤ ✔ use the font's own.

## Building from source

The drawings live in `fox_alphabet.py` (Python, in a 100-unit cell per glyph). `build_font.py`
turns them into the fonts with fontTools and skia-pathops.

```sh
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python build_font.py                      # all 16 main fonts + variants/
python3 fox_alphabet.py > sheet.svg                 # a specimen sheet (--cat, --mono, --extras, --emoji, --coat NAME)
```

Tests (in `tests/`):

| Test | What it checks |
|---|---|
| `content.py` | Every character in real-world sample text is covered. |
| `collisions.py` | No pair of letters touches after kerning. |
| `shaping.py` | Joined emoji and skin tones combine, using HarfBuzz. |
| `legibility.py` | OCR reading test at 16–48px, using tesseract. |
| `emoji_distinct.py` | How distinct the emoji faces are at small sizes. |

To check browser loading:

```sh
.venv/bin/python -m ots FoxAlphabet-Ink.ttf /dev/null
```

`AGENTS.md` keeps the design notes: what was tried, measured and changed, and why.

## License

- **Fonts:** SIL Open Font License 1.1 (see [OFL.txt](OFL.txt)). Use, embed and share them
  freely; don't sell the fonts on their own.
- **Code:** MIT (see [LICENSE](LICENSE)).

Designed and built with the help of Claude (Anthropic).
