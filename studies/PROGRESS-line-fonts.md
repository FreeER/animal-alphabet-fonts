# Line fonts (simple alphabets as installable fonts): progress log

Task: turn `studies/minimal.py` (A-Z approved by the user) into complete fonts for cat, fox, puppy,
devil and skeleton. Files: `studies/minimal.py` (drawings, now also digits + punctuation),
`build_line.py` (builder), `fonts-line/` (output), `tests/line_fonts.py`, `tests/line_legibility.py`,
`tests/line_sheets.py`. Check everything: build, then `tests/line_fonts.py`, `tests/collisions.py
fonts-line/*.ttf`, `tests/line_legibility.py`, `tests/line_sheets.py OUTDIR`. Renders:
`studies/renders/line/rN/` (git-ignored).

## Decisions
- A-Z stay byte-identical to the approved study (checked against `renders/line/base-*.svg` after
  every change).
- Digits: one head each, part of the pen line. 0 9 8 ring tops, 1 = the flag, 2 3 ? = the crown,
  4 = the bar (ears in the open top), 5 7 = the top bar, 6 = a creature sitting in the bowl.
- Punctuation: full stops = paw prints (three different ones), cloven hoof, tiny skull; commas and
  quotes = solid tails / horn / skull with a spine, opening ones turned 180 degrees; em dash = a head
  looking under the line; bullet = solid head; % rings are heads; ( ) / + = # plain; skeleton
  ! ' " * are bones, its dashes vertebrae; puppy dashes are bones.
- 700 units cap height, no horizontal squeeze (the drawings were approved at these proportions).
- Regular pen 4.5 cells = 48 units, Bold 7.2 = 76; face lines and eyes grow less than the pen.
- One set of line metrics for all ten fonts: 900 / -300, no line gap. Ink spans at most -260..890.
- Skia's path operations silently dropped the whole stroke of the skeleton L. The builder now
  checks that every pen line and dot survived and retries; `tests/line_fonts.py` checks the same from the
  finished file.

## Own fixes before review round 1
Devil hooves read as low quotes (now one split print), fox comma was a bean (white tip removed),
facetted parens, corner between bowls and diagonals, skeleton double hump on 2 3 ?, teeth on the 5's
and 8's bowl (8 has the short face), faces merging in Bold, fox % rings looked like rabbits.

## Review round 1 (two fresh reviewers, renders r1): no HIGH, 6 / 9 MEDIUM
Blind: every glyph right in all five sets (hesitations: I as T, puppy J as 9). MEDIUM, both: Bold 8 nose on
the waist (fox, puppy), devil Bold M one dark lump, devil % a rabbit, skeleton dashes a dotted line,
devil hoof dots read double. One each: puppy Bold flaps with white slivers (I J Z), skeleton 1 socket on
the dome's hook, fox 4 ear in the corner, fox and skeleton % without identity.
Fixed: 8 has a bigger ring and the short face (all but the cat); devil M head 6 units wider; % redrawn per
creature (fox chin and nose, devil brows and spread horns, puppy nose, real skull outline); skeleton
dashes = a bar with vertebrae; hoof = one solid shape with a notch; white specks filled in Bold;
skeleton 1 wider; fox 4 / 6 smaller ears. Also: M's left stem was two lines that did not quite coincide
(swelling, all creatures; the only change to the approved letters besides devil M), $ bar shorter,
skeleton * five bones, ! ' " bones taper, fox paw bigger, solid marks heavier in Bold, more room
around . , : ; ! ? %, line metrics 920 / -320.
Own find: curve nodes were unevenly spaced, so bowls looked slightly bumpy at large sizes; now equal steps.
OCR r1 (median character error, 16/24/32/48 px): cat 13/16/15/19, fox 33/32/37/40, puppy 26/30/31/29,
devil 28/24/22/24, skeleton 18/20/20/22; released display cuts: cat 25/21/22/25, fox 27/25/25/25, devil 39/34/33/30.

## Review round 2 (two fresh reviewers, renders r2): no HIGH, 6 / 4 MEDIUM (all but the 6 in Bold)
Blind: no misreadings. MEDIUM: fox and puppy Bold % clogged (both), cat Bold A ears filled (both), puppy
Bold inner flaps on the eyes in B 3 $ (both), devil Bold brows on eyes and crown (both), a jog on the
right of every 6, skeleton Bold D sockets on the outline.
Fixed: `set_creature(name, heavy)`: for Bold a few details move apart (cat A ears further in, puppy
fold tips shorter, devil small faces lower, skeleton D face lower); face dots a hair smaller, brows and
teeth thinner in Bold; % heads 16% bigger; 6 is now one line: spine, bowl, head. Also $ bar above the
ears, bigger paw pads, rounder vertebrae, ? hook clear of its dot, tighter kerning (strength 0.62) for
the holes beside R T L.

## Review round 3 (two fresh reviewers, renders r3): no HIGH, 1 / 1 MEDIUM
Blind: no misreadings. MEDIUM, both: puppy Bold folded ears close into knots (A B D E P W 2-6 — $ £ ?).
Fixed: in Bold the folded ears are drawn with nearly the Regular pen (`minimal.LIGHT`, `pen_line`).
Also: fox 6 taller ears, puppy ' " taper turned, skeleton dashes with fewer vertebrae, devil Bold M horn further
from the corner, B faces higher in Bold, full stops and commas slide under overhanging heads (IN. DUSK.),
more room between figures and . ,
OCR r2 (median, 16/24/32/48): see renders/line/ocr-r2.txt; no clear change (noise 3-5 points).

## Review round 4 (two fresh reviewers, renders r4, Bold blind sheets added): no HIGH, 3 / 2 MEDIUM
Blind: no misreadings in Regular or Bold incl. punctuation. MEDIUM: puppy Bold folded ears now too thin beside
the pen (both), the full stop tucked under N's head reads as a colon (both), chance white slits in the puppy's
ring ears O Q 0 8 9 @ in Regular (one).
Fixed: Bold folded ears are small solid flaps (`flap` marks; third form after pen loops = knots and thin loops =
patched on); a stop or comma starts just past the head's edge; ring ears solid in both weights. Middle dot bigger,
skeleton ! ' " taper more. Not acted on: $ bar between the ears (rounds 1 and 3 ask for shorter, round 2 for
longer).

## Review round 5 (two fresh reviewers, renders r5): no HIGH; one reviewer no MEDIUM, the other one
Blind: no misreadings (51 Regular + 64 Bold glyphs x 5, both reviewers). MEDIUM: skeleton 5 reads as S at the smallest
size (round top). Fixed: dome, then a flat arm, like the skeleton E. Also from the LOWs: fox £ face off the
stem, devil small brows shorter in Bold, fox % lower head off the slash, puppy % nose higher, skeleton Bold
knobs and vertebrae bigger.

## Review round 6 (two fresh reviewers, renders r6; the last allowed round): no HIGH, 2 / 1 MEDIUM
Blind: no misreadings. MEDIUM: fox Bold eyes sit on the arms of the smile; devil Bold brows squeezed between head
line and eyes; puppy and skeleton `;` Regular reads as `:` at the smallest size.
Fixed afterwards (checked only by me, no reviewer has seen it): fox Bold smile lower and thinner, eyes smaller;
devil Bold eyes and brows lower and further apart; puppy and skeleton commas longer and thicker. From the LOWs:
skeleton `"` bones further apart, skeleton Bold sockets smaller, `?` hook a little higher.
So the stop rule "no HIGH and no MEDIUM two rounds in a row" was NOT met; the cap of 6 rounds ended the loop.

Open, from round 6 (LOW): devil @ left brow near the ring; puppy $ £ B M D Regular faces crowded; fox and devil $
top reads as a three-pronged crown; skeleton hyphen / en dash read as beads; skeleton 1 hints at 2; 0 and O differ
only in width; puppy ring ears solid but 1 7 € flaps outlined; below about 24 px side heads can look like apostrophes
and hanging heads like commas (inherent in the approved letters: use 24 px and up, Bold for small text).

Final sheets: studies/renders/line/final/ (rendered from fonts-line/*.ttf). Browser page tests/line-fonts.html checked
in headless Chromium: line height normal, nothing clipped, emoji fall back to the system font.
Regular A-Z still identical to the approved study except M.

## Final test run (final build)
```
CatLine-Bold.ttf           ok   99 chars, ink -165..796 in -320..920 (worst-case gap between set lines 279), stem 91
CatLine-Regular.ttf        ok   99 chars, ink -158..781 in -320..920 (worst-case gap between set lines 301), stem 59
DevilLine-Bold.ttf         ok   99 chars, ink -248..826 in -320..920 (worst-case gap between set lines 166), stem 92
DevilLine-Regular.ttf      ok   99 chars, ink -252..811 in -320..920 (worst-case gap between set lines 178), stem 60
FoxLine-Bold.ttf           ok   99 chars, ink -254..894 in -320..920 (worst-case gap between set lines 92), stem 91
FoxLine-Regular.ttf        ok   99 chars, ink -257..880 in -320..920 (worst-case gap between set lines 103), stem 59
PuppyLine-Bold.ttf         ok   99 chars, ink -255..796 in -320..920 (worst-case gap between set lines 189), stem 91
PuppyLine-Regular.ttf      ok   99 chars, ink -258..781 in -320..920 (worst-case gap between set lines 201), stem 59
SkeletonLine-Bold.ttf      ok   99 chars, ink -235..833 in -320..920 (worst-case gap between set lines 172), stem 92
SkeletonLine-Regular.ttf   ok   99 chars, ink -235..818 in -320..920 (worst-case gap between set lines 187), stem 60
all checks passed
line_fonts exit 0
fonts-line/CatLine-Bold.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/CatLine-Regular.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/DevilLine-Bold.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/DevilLine-Regular.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/FoxLine-Bold.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/FoxLine-Regular.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/PuppyLine-Bold.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/PuppyLine-Regular.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/SkeletonLine-Bold.ttf: 4489 pairs, 0 closer than 30 units
fonts-line/SkeletonLine-Regular.ttf: 4489 pairs, 0 closer than 30 units
collisions exit 0
character error rate, median of 3 readings (lowest-highest); lower is better
font                                   16 px           24 px           32 px           48 px
CatLine-Bold.ttf               18% (16%-20%)   16% (13%-16%)   14% (13%-18%)   15% (14%-18%)
CatLine-Regular.ttf            21% (20%-22%)   17% (16%-17%)   14% (14%-15%)   16% (15%-18%)
DevilLine-Bold.ttf             29% (29%-29%)   24% (23%-24%)   25% (20%-30%)   28% (24%-47%)
DevilLine-Regular.ttf          24% (20%-29%)   21% (20%-22%)   22% (19%-23%)   24% (20%-29%)
FoxLine-Bold.ttf               26% (25%-27%)   27% (25%-38%)   39% (22%-55%)   25% (25%-31%)
FoxLine-Regular.ttf            33% (31%-34%)   35% (34%-36%)   38% (38%-39%)   40% (36%-41%)
PuppyLine-Bold.ttf             23% (21%-23%)   25% (24%-25%)   23% (21%-26%)   26% (25%-26%)
PuppyLine-Regular.ttf          27% (27%-29%)   26% (26%-27%)   26% (26%-29%)   30% (26%-33%)
SkeletonLine-Bold.ttf          20% (17%-21%)   14% (13%-17%) 100% (53%-100%) 100% (15%-100%)
SkeletonLine-Regular.ttf       19% (18%-19%)   20% (19%-23%)   20% (18%-21%)   20% (20%-21%)
ocr exit 0
fonts-line/CatLine-Bold.ttf: OK
fonts-line/CatLine-Regular.ttf: OK
fonts-line/DevilLine-Bold.ttf: OK
fonts-line/DevilLine-Regular.ttf: OK
fonts-line/FoxLine-Bold.ttf: OK
fonts-line/FoxLine-Regular.ttf: OK
fonts-line/PuppyLine-Bold.ttf: OK
fonts-line/PuppyLine-Regular.ttf: OK
fonts-line/SkeletonLine-Bold.ttf: OK
fonts-line/SkeletonLine-Regular.ttf: OK
```

Skeleton Bold's 100% at 32 and 48 px is tesseract returning no text at all (0 characters), not misread letters: the same
raster at other enlargements (psm 6) gives 13 / 15 / 16% at 32 px (1x, 1.5x, 2.5x) and 16 / 15 / 18% at 48 px (1.5x, 2x, 2.5x).
