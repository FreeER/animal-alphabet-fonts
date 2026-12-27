# Fox Alphabet (and Cat, Puppy, Devil and Skeleton Alphabets)

Hand-drawn capitals where every letter is also a fox — or a cat (inspired by
the "alphabet but with cats" meme, but original drawings, not copies of the
meme's letters) — plus installable fonts. The user wants both animals kept.

## Files

- `fox_alphabet.py` — the single source of the letter drawings for both
  animals. `OPTS["animal"]` ("fox"/"cat") switches ears (cat: apex pulled to
  68%, no black tip), head outline (cat: round chin), face (cat: round eyes,
  triangle nose, ω mouth, whiskers — thin lines drop at text size), tails (cat:
  one thin curling line; punctuation tails get a round bean). Letter skeletons
  are shared, so always draw ears with `ear()`/`ears()`, never typed-in apexes,
  or the cat keeps fox ears (U V X Y had this; fixed). `--cat` for cat sheets. Each letter is a
  function in a 100-unit cell (cap height y=35..105, baseline y=105) that
  records `(layer, svg_path_d, transform)` elements. Layers (full list in the
  module docstring): ink strokes `ink`/`thin`/`dot`; solid ink `inkfill` (face
  details, ear tips), `mark` (solid punctuation: follows the stroke colour),
  `bean` (paws, cat nose: pink in the cat colour font); `cut` (holes); colour
  fills `fur`/`ear`/`light`/`pink`. Colourways are `COATS` (per animal, roles
  fur/light/ear/detail/pink/bean; `DEFAULT_COAT`), `MIXED` lists the coat per
  slot and `coat_slot(ch)` gives each character one of `SLOTS` (4) slots so
  neighbouring letters differ. `--coat NAME|Mixed` renders a coat sheet.
  Emoji (section "emoji", `EMOJI`, 41 characters): faces are `emoji_face()`
  heads (eyes/mouth/extras/tilt kinds; emoji foxes use a broader head with ears
  0.42 instead of 0.62 so expressions fit), hands are paws, 🦊/🐱 force their
  animal (`_Animal`). Extra layers: `dstroke` (feature lines, detail colour),
  `red`/`blue`/`yellow`/`green` (`EMOJI_COLORS`). `--emoji` renders the sheet. Faces colour their fur up
  to the nearest ear base (`EAR_BASE`/`fur_top`). Run it to print a specimen
  sheet SVG (`--mono` = ink only).
- `build_font.py` — builds ink and colour kinds (`--kinds ink,color`): colour
  fonts are COLRv0 + CPAL (`{Fox,Cat}Alphabet-Color[Text][-Bold].ttf`, families
  "Fox|Cat Alphabet Color[ Text]"), base glyph = the ink drawing (fallback),
  layers bottom→top fur, light, pink, bean, ink (strokes), detail (eyes, nose,
  ear tips, whiskers). Coat roles (fur/light/ear/detail) are per slot in
  the palette (19 entries: ink, pink, bean + 4 slots × 4), each glyph's layers
  point at its own slot. Palettes: 0 default coat, 1 default coat with light
  ink (dark pages; CPAL type flags so CSS `font-palette: dark` works), then
  each other coat, last = Mixed. Dark page with any coat: `@font-palette-values`
  with `base-palette:N; override-colors:0 #f3ede4`. `export_variants()` writes
  `variants/*-<Coat>[-Bold].ttf`: each non-default coat (and Mixed) as palette 0
  under family "... Color <Coat>" for apps that can't choose palettes.
  Emoji in the cmap: each emoji also has default VS15/VS16 entries (format-14
  cmap), and ZWJ, VS15/16 and skin-tone modifiers map to an empty zero-width
  glyph; emoji are left out of the kerning. Builds both animals (`--animals fox,cat`; files
  `FoxAlphabet-Ink*.ttf` / `CatAlphabet-Ink*.ttf`, families "Fox|Cat Alphabet
  Ink[ Text]"), each in two optical sizes, each Regular 400 / Bold 700
  (`STYLES`): "Fox Alphabet Ink" (`FoxAlphabet-Ink[-Bold].ttf`, display) and
  "Fox Alphabet Ink Text" (`FoxAlphabet-InkText[-Bold].ttf`, small sizes:
  heavier pen, dot eyes, no snout lines, faces ×1.15, tails ×0.8, wobble 4,
  side bearing 75, kerning floor 110, and `TEXT_GLYPHS` alternates). From the ink
  layers: stroke lines to outlines with skia-pathops at the weight's pen width,
  union, smooth noise "wobble" (same seed per glyph in both weights),
  cubic→quadratic, letters squeezed to X_SCALE 0.9, then automatic optical
  kerning (see `auto_kern`). Lowercase maps to the capitals.
- `tests/content.py` — real-world strings + glyph coverage check (exit 1 on a gap).
- `tests/legibility.py` — typesets real sentences from a font file (with its
  kerning), rasterizes at 16–48 px, upscales, OCRs with tesseract, reports
  character error rate. Calibrated: DejaVu Sans scores 0% at all sizes.
  OCR is a proxy for human reading; differences of 1–2 points are noise.
- `tests/shaping.py` — shapes combined emoji with HarfBuzz (uharfbuzz; the
  engine in Chromium, Firefox and GTK) and checks the visible glyphs: ZWJ
  sequences join (with and without VS16), unjoined neighbours stay apart, paw +
  skin tone becomes the tone glyph in colour fonts and the plain paw in ink.
- `tests/emoji_distinct.py` — (system python3, needs numpy) renders every face
  emoji at 28 px from the drawings and reports each face's nearest-neighbour
  RMS pixel distance (mean, worst, closest pairs). Higher = easier to tell apart.
- `tests/collisions.py` — every glyph pair placed with hmtx + GPOS kern;
  fails if any pair's ink gets closer than 30 units (10-unit slices).
- `tests/make_page.py` — renders `tests/real-content.html` (poster, card, sign,
  cover, menu, body text, tight leading, phone wrap) and `tests/punctuation.html`
  (every mark at 56 px in both weights, plus sentences) from their
  `*.template.html`, with the current fonts embedded, plus
  `tests/small-sizes.html` (display vs Text cut at 14–24 px) and
  `tests/animals.html` (fox vs cat side by side) and `tests/color.html`
  (colour fonts on a light page and a dark page with `font-palette: dark`) and
  `tests/variants.html` (every coat via CSS palettes, Mixed, a standalone file,
  dark-page override) and `tests/emoji.html` (all emoji in both animals, real
  text with ❤️ (VS16) and 👍🏽 (skin tone), ink font, dark page).
- `gallery/index.html` — font gallery with a set filter (Faces / Poses / Line; also published as a private claude.ai
  artifact; the user has the link). Loads the 16 main fonts
  from `fonts/` (published from the project root files via the Artifact
  `files` map) and shows every coat via `@font-palette-values`; republish it
  after a rebuild so it carries the new fonts.
- `userscript/animal-alphabet-fonts.user.js` — Tampermonkey/Violentmonkey font
  switcher (Alt+Shift+F panel; animal, ink/colour, coat, size cut, headings-only,
  per-site settings). Downloads fonts from a pinned commit (`FONT_COMMIT`, jsDelivr
  then raw GitHub) and registers them from bytes via FontFace, so page CSP font-src
  does not block them; rules go in a constructable sheet (CSP-exempt), also into open
  shadow roots. Colour fonts are patched on load (`inkFollowsText`: COLR layers on
  palette entry 0 → 0xFFFF = currentColor, checksum fixed, passes OTS) so outlines
  follow each element's text colour; v1.0 overrode entry 0 with the body's colour,
  which was black on Facebook's dark mode (text colour set on inner elements) and
  left only fur and faces visible. Size (v1.2, 50–200%, Alt+Shift++/−/0) is the
  FontFace `sizeAdjust` descriptor: relative to each element's font size (em-like),
  only our glyphs, so fallback fonts and page layout CSS are untouched; one family
  per size (` S<pct>`), stale faces pruned (`pruneFaces`/`keepKeys`). Coats = CPAL indices in `ANIMALS` (must match build_font.palettes).
  v1.3: coat baked in on load (`prepareColour` copies the coat's CPAL record index
  into palette 0; family ` C<n>`), no `@font-palette-values` any more. Emoji pictures:
  Facebook (and Twemoji sites) show emoji as `<img src=".../1f602.png">` or composer
  spans with that background-image, so no font draws them; the script reads the font's
  cmap (format 12), draws each emoji it has (plus tone and ZWJ forms) on a canvas in
  the current face, and CSS (`emojiRule`: src/alt/style-URL selectors,
  object-position hides the img, background shows ours) swaps them in. No DOM edits.
  If the page CSP blocks data: images (`securitypolicyviolation`), the rules are dropped.
  Ink in pictures: one colour from page background luminance (`pageInk`).
  v1.6: `set` = faces | poses | line. Small text (Auto) and emoji always use the Faces Text cut,
  since Poses and Line have neither; Poses in colour use palette 1 on dark pages (`checkPage`).
  Puppy added (FONT_COMMIT b8f4802). After a font release: bump `FONT_COMMIT` + `@version`.
  Not verified against real Facebook DOM (no login); tested on a mock with its URL shapes. Tested in headless Chrome with a GM shim and a strict CSP;
  not yet tested in Firefox's Tampermonkey sandbox.
- Installed copies (2026-12-21, user asked "add to my fonts"): all 48 files in
  `~/.local/share/fonts/fox-cat-alphabet/` (user-level, no root). After a
  rebuild re-copy them and run `fc-cache -f`; remove with
  `rm -r ~/.local/share/fonts/fox-cat-alphabet && fc-cache -f`.
- `{fox,cat}-{alphabet,extras}-{mono,color}.{svg,png}` —
  specimen sheets (generated; `--extras` = digits + punctuation).

## Publishing

Public repo: https://github.com/FreeER/animal-alphabet-fonts (user's account
FreeER). Licenses: fonts SIL OFL 1.1 (`OFL.txt`, also embedded in each font's
name table via build_font.py), code MIT (`LICENSE`). Generated test pages
(`tests/*.html`, fonts embedded) and the venv are git-ignored.

## Commands

Setup: `uv venv -q .venv && uv pip install -q --python .venv/bin/python -r requirements.txt`

Build + validate: `.venv/bin/python build_font.py && .venv/bin/python -m ots FoxAlphabet-Ink.ttf /dev/null`
(and the same for `FoxAlphabet-Ink-Bold.ttf`). Tests: see the "Font tests" project action.
(OTS is the sanitizer Chrome/Firefox use; a font that fails it won't load in browsers.)

Sheets need `rsvg-convert` for PNGs. The sheets' hand-drawn wobble is an SVG
filter that browsers render jaggedly; share the PNGs.

## Status (2026-12-27)

Released in v3.0.0: two NEW font sets beside the released ones (user: three separate sets;
the released Fox/Cat/Puppy/Devil/Skeleton Alphabet fonts stay as they are). Studies
in `studies/`:
- Poses (detailed): `studies/rig.py fox|cat LETTERS --detail` > SVG. A posable animal
  rig (head with muzzle/ears, tubes for body, jointed legs, feet, tails) in natural
  postures that loosely look like each letter; several letters are two animals with
  separate outlines (A hug, H high five, M bowing, U, W, X, Z); props in their own
  style (cat: scratching post/plank, fox: tree trunk/branch; planned puppy fence or
  kennel, devil pitchfork or dead tree, skeleton gravestone/iron fence). Polished
  rendering (`styled`): fur fill, underside shade, white patches, fox socks/ear
  tips, cat tabby stripes and pink inner ears, irises, fillet at joints. Lessons from
  the user: keep animals natural (no stick legs, no kangaroo sitting, no camel), the
  pose must make the letter, not a head stuck on the letter; heads big enough.
  Rejected: tube_smooth (offset outlines broke on tight curves).
- Simple (line, close to the meme's look but our own letters): `studies/minimal.py
  cat|fox LETTERS`. Monoline pen strokes with a slight waver, one stretch of a stroke
  is a cat's head top (two pointy ears ~0.6 of the head width, a soft dip) with two
  big dot eyes just below. Lessons: no ruler-straight lines or faceted curves; heads
  cramped on short arms (K) or in small boxes (E) look bad; eyes on a stroke vanish.
  Cat first; fox, puppy, devil, skeleton after the cat is right.
  Status 2026-12-21: all five simple alphabets done after 25+ review rounds
  (`studies/renders/simple/final-{cat,fox,dog,devil,skel}.png`, generator
  `studies/minimal.py`, full log and a 17-point pitfall checklist in
  `studies/PROGRESS-simple.md`). Poses set: fox + cat through three agent phases
  and Phase 4, which added puppy, devil and skeleton (`studies/renders/p4final-*`,
  `p4r8-{devil,skel}`, log `studies/PROGRESS-poses.md`); not built into fonts yet.
  Phase 5: the devil is now a humanoid imp with its own figure (the Phase 4 one was the
  cat/fox body in red with horns, against the user's "different color schemes" complaint),
  skeleton and puppy weak letters redrawn. Current sheets `studies/poses-<creature>.png`.
  Give reviewers the user's own complaints up front.
  2026-12-27: building both sets as fonts, in three parallel threads: `build_line.py` >
  `fonts-line/` (log `studies/PROGRESS-line-fonts.md`), `build_poses.py` > `fonts-poses/`
  (log `studies/PROGRESS-poses-font.md`), and pose digits/punctuation/new M in `rig.py`
  ("# Phase 6" in `studies/PROGRESS-poses.md`).
  Both sets are BUILT and tested (v1.000, 2026-12-27): `fonts-line/` (10 files) and
  `fonts-poses/` (10 files, `build_poses.py --jobs 2`, ~5 min, needs pyclipper). Pose fonts use
  contextual kerning, so check them with `tests/poses_spacing.py`, not `tests/collisions.py`.
  Phase 8 (2026-12-27, before release) redrew the three weakest: cat B (two sitting cats; loaves
  read as E), puppy E (legs stuck out as the bottom bar; the bone read as a hyphen), fox 8 (hollow
  trunk like the 0; the curled rings had no legs). RELEASED as v3.0.0 with the user's go-ahead.
  Phase 7: 19 weak digits/letters redrawn (`--p6` = the old ones). Tests that load page-size
  screenshots must keep them in uint8 (int64 took over 2 GB of RAM). `studies/rsvg_convert.py` =
  stand-in for rsvg-convert where only the librsvg library is installed.

v2.600 skeleton + per-creature emoji (user: "a skeleton one after :D", then "not a
skeleton cat, human-ish skeleton ... spooky gothy themed ... not animal"). Fifth
creature `OPTS["animal"] = "skel"`, families "Skeleton Alphabet …"
(`SkeletonAlphabet-*.ttf`, `--skel`). No ears: `ear()` returns a flat edge (so
ear-built tops like A/M/V are plain; the planned body-shape redesign revisits
them); `fox_head_d` draws a human skull (dome, cheekbones, jaw); `skull_face`
(sockets, nose hole, teeth; inside a letter it brings its own little skull
outline); tails are spines (`SKEL_TAIL` tapering with joints, `SKEL_GAPS` cut
gaps on solid marks via `skel_mark`); full stops = tiny skulls (`paw`), straight
quotes = little bones (`_bone_quote`), dashes = spine segments. Emoji: skull faces
with shaded sockets, 💀 (`socket` eyes, `skull` teeth) and ☠ new, 👍 🙏 👏 👋 are
bony hands (`_bone_hand`, `_skel_hands`; tones = bone tones), ⬛ = coffin.
Coats Bone, Glow, Midnight, Sugar, Mixed. A first take was a skeleton cat
(ears with dark hollows); the user wanted human-ish, not an animal.
Per-creature emoji (user: "make sure the new fonts aren't mixing in the other
animals"): `fa.OWN_EMOJI` lists emoji that name a creature (🦊 / 🐱 🐈 🐈‍⬛ / 🐶 🐕
/ 😈 👿 / 💀 ☠); a font gets only its own (`fa.chars(animal)`, `emoji_set`,
`sequences`); others fall back to the system emoji font. tests/content.py
fails if a font maps another creature's emoji. Devil v2.500 was built but not
released; it ships with this. 120 fonts (40 main + 80 coats).

v2.500 devil (user: "can we add a devil/demon one as well ;)"). Fourth animal,
`OPTS["animal"] = "devil"`, families "Devil Alphabet …" (`DevilAlphabet-*.ttf`,
`--devil`). Ears become horns (`_devil_horn`: curved crescent on 60% of the ear's
base at the anchor/lean side, `HORN` 0.8 of the ear height, "ear" role = horn
colour); fox head outline; `devil_face` (half-closed eyes sloping to the middle,
brows, crescent grin, one fang; dots + thicker grin at text size); tail = thin S
line + ♠ tip (`DEVIL_TAIL`, `SPADE`, `_spade_tf`). Punctuation: hoof prints for
dots (`paw`), solid horns (`horn_mark`) for commas, curly quotes, ! and the
hyphen/en dash; straight quotes are horns via `ear()`. Rejected: spade-tipped
tails for standalone marks (comma read as ↑, hyphen as →). Emoji: 😈 (`sly` eyes,
`evil` mouth) and 👿 (`snarl`) new (48 now), `_rich_devil_head` (horns, yellow
slit eyes, goatee, fangs), ⬛ = devil in a fiery pit (`_flame_d`). Coats: Red
(default), Imp (purple), Shadow (black, glowing orange details), Frost (blue),
Mixed. 96 fonts (32 main + 64 coats). Builder fix found on the devil Text 5:
raw strokes can overlap themselves (round joins at sharp corners) and
`pathops.op` then filled enclosed areas, so `element_outline` now simplifies
each stroke first; this also restored the cat Text Bold S's tail curl, and the
fox/cat/puppy glyphs are otherwise unchanged (checked by area, fox F differs by
9 units). Userscript 1.4.0 lists the devil.

v2.400 puppy (user: "add puppy versions!"). Third animal, `OPTS["animal"] = "dog"`,
families "Puppy Alphabet …" (`PuppyAlphabet-*.ttf`, `--dog` for sheets). Shared
skeletons as before; puppy specifics: `_dog_ear` (low dome on the head line + a
floppy flap hanging outward in the `ear` colour; outer side = the anchor or the
base nearer the apex), `fox_head_d` broad round jaw (`CHIN["dog"]`), `dog_face`
(round eyes, big nose, smile), `DOG_TAIL` (short thick upswept tail), puppy
straight quotes are floppy ears, dashes are bones (`bone_d`), `_rich_dog_head`,
🐶 (`pant` mouth) and 🐕 new emoji (46 now), ⬛ = puppy in a kennel. Coats:
Golden (default), Beagle (dark ears, white socks), Chocolate, Black (light
details), Mixed; tones cream→black; iris brown. 72 fonts (24 main + 48 coats).

v2.300 glyph-by-glyph review (user: "full build and individual review for minor
details"). Four parallel read-only reviewers (letters, digits+punctuation, emoji
faces, other emoji) worked from per-glyph renders of every variant; 64 findings,
the high/medium ones and most low ones fixed:
- Shared: `ear(..., anchor="o"/"i")` shortens cat ears toward the stem-side base
  (cat M V X U Y A H 1 4 stems no longer bend); EAR_BASE records the higher base
  (no page sliver under the ears on A, 1, 4); fox black ear tips capped at 9.5
  units; cat faces inside small heads are smaller with whiskers reaching past the
  outline; `_rich_limb` outlines are open at the shoulder (no tube ends on the body).
- Letters: head-area fur fills for U V X Y M, fur-filled O Q 0; L's head rests on
  the bar; E/F faces centred under the ears; calmer C F Y tails; cat L tail flipped.
- Punctuation: fox commas/curly quotes/! have a round heavy head (`minitail(head=True)`,
  ‘ and ’ were indistinguishable); Text cut scales paws/solid tails ×1.18
  (`punct_scale`); cat straight quotes reach cap height; paw sizes unified; bullet
  lower with round cat eyes; # face under its ears; £ has ears; digit fixes (1 ear
  height + Text-cut 1 without tail, 3 face centred, 6 head lower).
- Faces: sad/angry brows were swapped (fixed), open mouths start below the nose,
  😭 streams end inside the jaw, zzz/kiss heart/🥰 heart/sweat moved clear of
  ears and outline, bigger 🤔 paw, ☺ relaxed eyes, 😉 smirk, hatch-line blush and
  a 😡 anger mark so the cues survive in the ink fonts.
- Other emoji: 👋 arm from the shoulder (not the throat), stray arc removed; 🙏
  paws lowered; 👏 side view with smaller chest tuft and rounder paws; 👍 head
  size matched and walking stance; display 🐈 uses the detailed sitting cat;
  text-cut 👏/👋 fixed; 💯 in a red pen (`redpen` layer); box handle slot; 🩹
  white gauze; 🎉 open cone end.
Not done (low value or risky): per-letter face-size normalisation, faces on the
text-cut T/I (OCR risk), 🦊 coat in the cat fonts, tabular digits.

v2.200 (user: 👍 "still needs a lot of work", 🙏👏 front paws, busy fox hind
paws, "Hi" reading as "Mi"). Painter mode (`fa.PAINTER`, `build_font.painter_layers`):
for the detailed emoji, each filled shape covers what was drawn before it and hides
lines behind it (COLR roles otherwise stack in a fixed order, which put the white
chest over paws in front of it). 👍 redesigned: animal standing side-on, tail
straight up. 🙏 upright paws with toe bumps (`_paw_up`); 👏 palms with pads facing
each other; fox hind feet without extra toe lines, fox tail curls up at the side.
H: ears are narrow tips centred on each stem (inner edges sloping to the middle
made an M's "V").

v2.100 detailed gesture animals (user: simple forms "look a bit eh" for the
display/colour emoji; fine for text). New drawing option `detail` (on for the
display cuts, off for the Text cuts): 👍 🙏 👏 👋 use `_rich_sitting` /
`_rich_thumbs_up` with `_rich_head` (fox cheek ruffs, inner ears with fur
strokes, eyes with iris + slit pupil + highlight, shiny nose; cat stripes,
whiskers, pink nose), tufted chest ruff, haunches with shading, legs with toe
creases, fox "socks", a real tail, and a palm with toe beans on 👋. Small
parts use the fine pen (`thin`): the 3.2 line turned 7-9-unit paws into black
blobs. New colour roles: `shade`, `sock` (per coat; Siamese points), `iris`
(per animal), and tone shade/sock derived in build_font.tone_colours().

v2.000: 🙏 👏 👋 were vague fur "mittens" (user: "too impressionist"). Like 👍,
the whole animal now acts out the gesture (`_posing_animal`): sitting up, front
view, fur arms (`_limb`). 🙏 paws pressed together, tall, up to the chin; 👏 arms
out wide, paws turned in, clap marks between (a paws-at-chest clap looked like
🙏 at small size); 👋 one paw raised high with motion arcs. Skin tones recolour
the whole animal.

v1.950: 👍 as a paw-fist read as the Facebook-style "like" hand (user: "fn
terrible"); user's idea adopted: the whole animal is the thumbs-up, body = fist,
tail held straight up = thumb (fox: bushy tail with white tip; cat: thick tail
with hooked tip, the cat "hello" pose). Skin-tone variants now recolour fur AND
ears, so 👍🏻–👍🏿 are five differently coloured animals.

v1.900 (user feedback on two emoji). 👍 read as a creature (a bean in the
middle of the fist looked like a mouth, the creases like a face): redrawn as a
classic thumbs-up silhouette in fur, curled-finger creases on the knuckle side,
no bean. Standalone ⬛ was a plain black box; it only needs to be a square
inside 🐈‍⬛, which is its own joined glyph, so on its own it is now a hiding
place: cat font = cat peeking out of a cardboard box, fox font = fox den
(earth mound, dark burrow, ears and glowing eyes). Trade-off told to the user:
⬛ is also the Wordle "miss" tile. New emoji colours `tan` (cardboard) and
`brown` (earth); the sheet's LAYER_ORDER now takes all EMOJI_COLORS.

v1.800 emoji legibility (user: emoji faces "pretty hard to distinguish unless
you zoom in"). Measured first (tests/emoji_distinct.py at 28 px): mean nearest
0.058–0.065, worst 0 (😊/☺ identical); closest pairs 😊😉, 😁😀, 🙂🤔/🦊/🐱,
🙄😳. Changes: wider heads, shorter ears (fox w 80 ear 0.34, cat w 76 ear
0.5), every feature drawn ×FEATURE_K (1.45) about its own anchor (`_Scale`),
feature pen DSTROKE_WIDTH 2.6 → 3.6, plus a signature detail for look-alikes
(😡 red face, 🤔 paw at chin, 😀 tall eyes vs 😁 teeth, ☺ small smile, 😉
tall open eye, 🙄 drooping lids, 🐱 tall eyes, 🙂 full smile). Result: mean
nearest 0.100–0.107, worst 0.034–0.051. Remaining closest: 😉🙂, 😊😉, 😊☺.

v1.700 combined emoji (user: "the emoji we have with variants also have their
combined animal variants"). Skin tones on 👍 🙏 👏 👋 become paw fur colours
in the colour fonts (`fa.TONES`, light→dark; tone glyphs reuse the base COLR
layer glyphs with the fur entry swapped to a tone palette entry); ink fonts
show the plain paw. ZWJ sequences `fa.SEQUENCES`: ❤️‍🔥, ❤️‍🩹, 🐈‍⬛ (new
drawings), as `ccmp` ligatures, plus new singles 🐈 ⬛ 🩹 (so the parts look
right where nothing joins them) and 👋 redrawn as a fur paw so tones show.
ZWJ, VS15/16 and each tone modifier have their own empty zero-width glyph.
111 characters + 3 sequences + 20 tone glyphs (colour) per font.

v1.600 emoji (user: "also unicode emojis now"). 41 emoji in every font (ink:
line art; colour: filled), 108 characters per font, 48 fonts, all pass OTS,
content (incl. a VS16 + skin-tone emoji string) and collision tests. Verified
in Chromium and FireDragon: our glyphs for plain emoji, for ❤️/☺️ with VS16
(thanks to the format-14 cmap), 👍🏽 shows only our paw, dark palette and
Mixed coats work. Pango 1.58 (GTK apps) still sends emoji-presentation
characters (😂 🦊 ✨ 👍) to the system colour emoji font even for our colour
fonts; only text-default ones (☺ ❤ ✔) use ours there. Not covered: emoji not
in the list, ZWJ sequences (shown as their parts), flags.

v1.500 coat variants (user: "can we do multi color variants?"). Fox coats:
Red (default), Arctic, Silver, Fennec; cat: Grey tabby (default), Ginger,
Black (golden eyes + darker muzzle so details show on dark fur), Siamese (dark
ears via the new `ear` role); plus Mixed (each letter a different coat by
slot). 48 fonts (16 main + 32 in variants/), all pass OTS; content and
collision tests pass. Verified in Chromium and FireDragon: base-palette
selection, Mixed, standalone variant default, dark-page override. Desktop apps
generally can't select CPAL palettes, hence the standalone files.

v1.400 colour fonts (user: "now do color"). 16 fonts = 2 animals × {Ink,
Color} × {display, Text} × {Regular, Bold}; all pass OTS, content and
collision tests; ink fonts verified point-identical through the layer
refactor. Colour verified rendering in Chromium, FireDragon 13.14 (headless
screenshot, throwaway profile) and Pango 1.58/Cairo (fontconfig reports
color=True), both palettes in the browsers. Fox: orange face to the ears,
white cheeks/muzzle, orange tails with white tips, black paws. Cat: grey
tabby (#a9a8b6), white muzzle, pink inner ears (#f2a0b3), deeper pink nose and
toe beans (#e2607f; the light pink read poorly as punctuation on light pages).
Emoji (asked earlier, not built): tested that browsers use a font's glyphs for
emoji only if it maps the VS16 sequences in a cmap format-14 table; Pango
always sends emoji-presentation characters to the colour emoji font.

v1.300 cat version (user: "make sure we have both fox and cat versions"):
8 fonts, all pass OTS, content, collision tests; the fox fonts' outlines and
metrics were checked identical to before the cat switch was added.
Cat OCR error 16/20/24/32/48 px: Cat Ink 21/24/22/24/22 · Bold 21/20/19/19/20 ·
Text 4/4/5/6/6 · Text Bold 2/3/4/3/4 (cats read better than foxes: no bushy
tails, smaller ears). Cat-only quirk: curly tails occasionally OCR as "-"/".".
Cat commas/quotes (thin curl + bean) look a little like music notes; kept.

v1.300 adds the Text optical size (user asked to "improve smaller font").
OCR character error rate, 16/20/24/32/48 px:
  Ink 38/35/34/30/24 · Ink Bold 30/22/24/26/22 ·
  Ink Text 9/6/10/9/6 · Ink Text Bold 6/8/5/7/7.
Path there: heavier pen/dot eyes/no snout/looser spacing alone took 16 px from
38% to 17%, and the error became flat across sizes (structural, not blur).
OCR output named the culprits: T→F/Y/¥, I→L, L→W, C→G, K→R, N→K. Text
alternates drop the confusing part (T: ears on a full bar, no head/tail;
I: ears on the top serif; L: stem-top ear + small head like the 1; C, N: no
tail; K: head on the stem, plain arms; D: ears off the corner, smaller face;
G: no face, longer bar) → 6–10%. Rejected along the way: a head on top of a
stem for I/L in the text cut (reads as Y). The display cut is unchanged.

v1.200, Regular + Bold, both pass OTS, content and collision tests.
Character set: A–Z (a–z mapped), 0–9 (fox digits), `. , ! ? ' " ‘ ’ “ ” - – —
: ; … · • ( ) / + = * # % & @ $ £ €`, space/NBSP.

Changes from v1.000 and why:
- v1.000 never applied its side-bearing shift (`pathops.Path.transform`
  returns a new path; the result was discarded), so glyphs kept their drawing
  offset as left bearing (~210 units on H). Spacing was uneven and wide.
- Letters 10% narrower (X_SCALE). Avg cap advance 938 → ~736 (sans ≈ 673).
- O lost its tail so the tail is what distinguishes Q.
- Kerning: first try (close every pair to the stem gap at its closest point)
  crammed open shapes (median −180). Now: mean gap over cap height, close 50%
  toward the H–H gap, cap −200, and a 85-unit closest-approach floor (60 looked
  touching at 20 px).
- Real Bold (pen 5.4 vs 3.2) so `<h1>` stops getting synthesised bold.

v1.200 punctuation styling (2026-12-20, user asked for punctuation "more
styled instead of most being plain"). Fox vocabulary, each mark still reads as
itself: paw prints for dots (. : ; … · and under ! ?), solid little tails with
a cut-out outlined white tip for standalone strokes (, ’ ‘ ” “ - – and the !
stem; the em dash is a fox lying down: head + tail), outline tails where a tail
hangs off a stroke (( ) / & £, as on the letters), ears for straight quotes
(' "), heads for • (solid silhouette, eyes cut out), *, % and #/@ faces, ears
on ? & @ $ €. + and = stay plain on purpose. Tried and rejected: outlined
mini-tails for commas/quotes (read as "0"s at that size), dash-tails for =
(read as squiggles), paws smaller than ~15 units (specks at 36 px).
Builder: new `cut` layer (subtracted after the union, then thin lines go back
on, so the white tips keep an outline); Bold grows solid fills by
INKFILL_GROW (0.5) of the pen increase.

Still open:
1. Use the Text cut below ~32 px; the display cut is for headlines.
2. No real lowercase; no accented letters (ears reach ~950 units, so accents
   need their own design, e.g. replacing an ear).
3. Very long words still overflow narrow boxes at display sizes.

Colour: done in v1.400 (COLRv0/CPAL). COLRv1 (gradients) would be possible
later but is not needed for flat fills.
