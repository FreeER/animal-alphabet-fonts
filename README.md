# Animal Alphabet Fonts

Hand-drawn capitals where every letter is also a **fox**, a **cat**, a **puppy**, a little
**devil** or a gothy **skeleton**. It started
from the "it's the alphabet but with cats" meme; every drawing here is original.

There are three separate sets, each with all five creatures:

- **Faces:** letters with faces, ears and tails. The biggest set: ink and colour, a cut for small
  sizes, bold, extra coats and emoji.
- **Poses:** whole creatures in natural poses that make the letter, in full colour or ink.
- **Line:** simple pen-line letters with a little head peeking over a stroke, regular and bold.

### Poses

![Poses fonts](poses-fonts.png)

### Line

![Line fonts](line-fonts.png)

### Faces

![Fox Alphabet, colour](fox-alphabet-color.png)
![Cat Alphabet, colour](cat-alphabet-color.png)
![Puppy Alphabet, colour](dog-alphabet-color.png)
![Devil Alphabet, colour](devil-alphabet-color.png)
![Skeleton Alphabet, colour](skel-alphabet-color.png)

Each Faces font has A–Z (typing lowercase gives the same animals), animal-styled digits and
punctuation (paw-print full stops, tail commas, ear quotes; the puppy's dashes are bones, the
devil's full stops are hoof prints and its commas horns, the skeleton's full stops are tiny
skulls), and around 45 emoji per font, drawn in that font's creature, with skin tones and a few
joined emoji.

![Fox emoji](fox-emoji-color.png)
![Cat emoji](cat-emoji-color.png)
![Puppy emoji](dog-emoji-color.png)
![Devil emoji](devil-emoji-color.png)
![Skeleton emoji](skel-emoji-color.png)

## The fonts

The Faces set has 60 families, each in Regular and Bold:

| Family | Use it for |
|---|---|
| **Fox / Cat / Puppy / Devil / Skeleton Alphabet Ink** | Headlines (about 32px and up), one colour. Takes your text colour. |
| **Fox / Cat / Puppy / Devil / Skeleton Alphabet Ink Text** | Small sizes (14–32px): heavier pen, simpler shapes, looser spacing. |
| **Fox / Cat / Puppy / Devil / Skeleton Alphabet Color** | Full-colour headlines (COLR/CPAL colour font). |
| **Fox / Cat / Puppy / Devil / Skeleton Alphabet Color Text** | Full colour at small sizes. |
| **… Color Arctic / Silver / Fennec / Mixed** (fox) | Other coats. *Mixed* gives each letter a different coat. |
| **… Color Ginger / Black / Siamese / Mixed** (cat) | Other coats. |
| **… Color Beagle / Chocolate / Black / Mixed** (puppy) | Other coats. |
| **… Color Imp / Shadow / Frost / Mixed** (devil) | Other coats: purple, black with glowing eyes, icy blue. |
| **… Color Glow / Midnight / Sugar / Mixed** (skeleton) | Other coats: glow-in-the-dark, dark bones, sugar skull. |

The main fonts are in the repository root. The coat families are in [`variants/`](variants/).
Apps without colour-font support show the ink drawing instead.

The other two sets have A–Z (lowercase types the same letters), 0–9 and punctuation, but no emoji:

| Family | Files | Use it for |
|---|---|---|
| **Fox / Cat / Puppy / Devil / Skeleton Alphabet Poses** | [`fonts-poses/`](fonts-poses/) `…-Color.ttf` | Full-colour headlines, about 32px and up (fox, cat and puppy from about 24px). One weight. Palette 0 is for light pages, 1 for dark pages. |
| **… Alphabet Poses Ink** | [`fonts-poses/`](fonts-poses/) `…-Ink.ttf` | The same drawings in one colour, 32px and up. |
| **… Alphabet Line** | [`fonts-line/`](fonts-line/) | One colour, regular and bold, about 24px and up. |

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

Every coat is a palette inside each Faces Color font:

| Palette | Fox | Cat | Puppy | Devil | Skeleton |
|---|---|---|---|---|---|
| 0 | Red (default) | Grey tabby (default) | Golden (default) | Red (default) | Bone (default) |
| 1 | Red, dark pages | Grey tabby, dark pages | Golden, dark pages | Red, dark pages | Bone, dark pages |
| 2 | Arctic | Ginger | Beagle | Imp | Glow |
| 3 | Silver | Black | Chocolate | Shadow | Midnight |
| 4 | Fennec | Siamese | Black | Frost | Sugar |
| 5 | Mixed | Mixed | Mixed | Mixed | Mixed |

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

## Use them on any website

[`userscript/animal-alphabet-fonts.user.js`](userscript/animal-alphabet-fonts.user.js) is a
userscript for Tampermonkey or Violentmonkey. Install it from
[this link](https://raw.githubusercontent.com/FreeER/animal-alphabet-fonts/main/userscript/animal-alphabet-fonts.user.js),
then press **Alt+Shift+F** on any page to pick a creature (fox, cat, puppy, devil or skeleton), the set (faces, poses or line), ink or colour, a coat and a size, for
every site or just the one you're on. Code, editors and icon fonts are left alone. On sites that
show emoji as images (Facebook, Twemoji sites) it swaps in the animal emoji too.

## Emoji

The Faces fonts draw these emoji themselves:

😂 🤣 😭 😘 🥰 😍 😊 😁 🥺 😅 ☺ 🙄 😆 😉 🙂 😳 😎 😢 😡 😀 😴 😇 🤔 🦊 🐱 🐶 😈 👿 💀 ❤ ♥ 💕 💔 ✨ ⭐ 🔥 💯 🎉 ✅ ✔ 👍 🙏 👏 👋 🐾 🐈 🐕 ⬛ 🩹 ☠

Emoji that name a creature are drawn only by that creature's fonts: 🦊 (fox); 🐱 🐈 🐈‍⬛ (cat);
🐶 🐕 (puppy); 😈 👿 (devil); 💀 ☠ (skeleton). Elsewhere your system's emoji show instead.

Joined emoji and variations:

- ❤️‍🔥, ❤️‍🩹 and 🐈‍⬛ are drawn as single glyphs.
- In the Color fonts, skin tones on 👍 🙏 👏 👋 recolour the whole animal (the skeleton's bony
  hands take bone tones).
- On its own, ⬛ is a cat in a cardboard box, a fox den, a puppy's kennel, or a devil in a fiery pit, or a skeleton in its coffin.

Where they show up:

- **Browsers:** Chrome, Edge, Firefox and Safari use these drawings, including for the ❤️-style
  variants phones send.
- **GTK desktop apps (via Pango):** most emoji still come from the system emoji font; only
  ☺ ❤ ✔ use the font's own.

## Building from source

The Faces drawings live in `fox_alphabet.py` (Python, in a 100-unit cell per glyph), the Poses in
`studies/rig.py` and the Line letters in `studies/minimal.py`. `build_font.py`
turns them into the fonts with fontTools and skia-pathops.

```sh
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python build_font.py                      # all 40 main fonts + variants/
.venv/bin/python build_poses.py --jobs 2            # fonts-poses/ (about 5 minutes)
.venv/bin/python build_line.py                      # fonts-line/
python3 fox_alphabet.py > sheet.svg                 # a specimen sheet (--cat, --dog, --devil, --skel, --mono, --extras, --emoji, --coat NAME)
```

Tests (in `tests/`):

| Test | What it checks |
|---|---|
| `content.py` | Every character in real-world sample text is covered. |
| `collisions.py` | No pair of letters touches after kerning. |
| `shaping.py` | Joined emoji and skin tones combine, using HarfBuzz. |
| `legibility.py` | OCR reading test at 16–48px, using tesseract. |
| `emoji_distinct.py` | How distinct the emoji faces are at small sizes. |
| `poses_content.py`, `poses_spacing.py`, `poses_compare.py` | Poses: coverage, no touching letters, and the font against the drawings. |
| `line_fonts.py`, `line_legibility.py` | Line: coverage, spacing and an OCR reading test. |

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
