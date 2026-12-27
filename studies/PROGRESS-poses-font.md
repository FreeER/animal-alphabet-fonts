# Poses fonts: progress log (build_poses.py, studies/pose_font.py)

2026-12-27. Developed against studies/renders/backup/rig-font-snapshot.py (letters only).

Decisions
- Geometry with pyclipper (new Python package in .venv), not skia-pathops: skia booleans failed or took minutes on the rig's dense
  outlines (the rig itself works around this); Clipper is integer-exact and takes ~0.1 s per letter. pathops still parses SVG paths.
- The reader takes the rig's SVG per character (`svg(ch)`, `letter_table()`), so new characters need no change; an SVG feature it does
  not know raises an error instead of vanishing. Rig SVGs are cached per rig file content in studies/renders/font/cache/.
- Halo = a real gap: halo area is subtracted from everything painted before it.
- COLR has v1 (linear gradients) and v0 (flat middle colour) for every character. Checked by rendering: Chromium 158, FireDragon 13.14,
  Pango 1.58/Cairo 1.18 (v1), and a copy with v1 removed in Chromium (v0).
- Outlines are split: "rim" (outside every fill, light in palette 1) and the half lying on a fill (dark in both palettes), overlapping by
  0.25 cell so no seam shows. A wholly light outline would erase the bones' separations on the skeleton.
- Curve fit tolerance 0.55 + 0.3 font units (~0.3 px at 300 px letter height); long straights are fitted on their own (they bulged).
- Letters: small per-letter scale (0.92-1.08) and shift to the creature's median cap line / foot line. Spacing: side 55, floor 72.
- Line drawing: pen lines are ink whatever their colour (first version dropped light-outlined props: fox B P unreadable), cat stripes solid,
  thin line round white patches.

Checks: tests/poses_content.py (+OTS), tests/collisions.py, tests/poses_compare.py (system python3), tests/poses_pages.py.

Review round 1 (two fresh reviewers; fidelity / type use). Fixed:
- open pairs too loose (LT, AV, FJ): the released OPEN_GAP 260 can never kern below -75; 500 here (set from build_poses.py, build_font.py untouched)
- fox (less so cat, puppy) hung under the baseline: the median foot line now goes 12 units below it; every family scaled to cap height 800
- dark palette: cream slivers where outlines fill a slit (devil tail tip, between legs) -> outline > 1.9 cells from the open page stays dark
- dark palette: grass ticks no longer turn cream; loose ticks and gap-cut crumbs (fox L root) no longer count for spacing; crumbs dropped
- cat Ink: inner ears outlined, specks at the ear base gone, highlight no longer chips the slit pupil; fox 0 may grow to 1.15

Reported faults of the DRAWINGS (not fixed here): fox B reads as E (stem hidden); devil 9 (bowl open -> Y), 7 (reads J/Y), D (busy bowl -> B/R);
puppy W, less so cat W read as VV; skeleton U, B (I8), L; puppy T stick at the mouth; devil I S T Y M dotted row at the thigh hem;
cat 3 ear tips above the lower cat; fox S white chip at the chest.
Not changed: minimum sizes (colour ~24 px fox/cat/puppy, ~32 px devil/skeleton; Ink ~32 px); on saturated red/orange pages the dark palette reads better.

Review round 2 (two fresh reviewers, all 67 characters incl. the new digits and punctuation). Default palette: nothing HIGH or MEDIUM.
Fixed: puppy & lost its outline in Ink (rope outline counted as light); highlights of bones/ropes got a fur-patch line (now only named
fur colours do); tennis-ball seams; fox comma/quote tail tips scratchy in Ink; Ink keeps the same crumbs out as colour; cream blobs round
pinholes < 30 square cells in the dark palette; devil chain/iron lighter in the dark palette; ." and ," now kerned (-170); marks scaled per
creature to top ~780 (fox was small, skeleton tall); dashes at 380; opening/closing quotes same height; skeleton side bearing 65.
Drawing faults reported: cat M see-through loop between cheek and paw; puppy E's bone reads as a hyphen (HE-LLO); devil C and skeleton C
read as L when small; devil 1 as Y/T; cat B as E; skeleton S mirrored; puppy 0 second chin line; devil 2 dot in the tail bend; devil H
hairline on the wrist; fox B loose bit of rock.

Review round 3 (two fresh reviewers): no HIGH; font MEDIUMs: devil/skeleton L’ LT LY too loose -> `tuck()`; devil 8 light ring round one
head opening only -> openings under 80 square cells get no light ring (30 before; the openings of $ start at 85). Also fox comma/?: no
white-tip edge in Ink marks. Left as LOW: cat 6 and 9 ring stops at the paw (dark palette); skeleton D L grass turns cream; Ink: barbs in
cat/puppy comma tails, puppy T stick shadow, cat O tail tip touching the chin. [ ] and other ASCII not drawn, so not mapped.

Letters across a mark: after `tuck()` L’S, F.T collided under the mark (devil: 348 triples). First loosened in the pair table; that left
HELP. ROOF. loose, so now contextual rules (GPOS lookup "across") widen the mark only when the next character needs it.
tests/poses_spacing.py checks pairs and letter + mark + character through HarfBuzz (tests/collisions.py cannot read contextual lookups).

Review round 4 (two fresh reviewers, one after the other). Fidelity: nothing HIGH or MEDIUM. Spacing: MEDIUM L". L", touching and P. F. too
far off in devil/skeleton -> contextual rules above. Fox • and — had lost their face lines in Ink -> only , ; ? and quotes skip the fur edge.
Left as LOW: devil 0 and 8, cat 6 and 9, skeleton 5: light ring stops partway (dark palette); skeleton N posts solid but # posts outlined (Ink);
cat X left cat without muzzle line (Ink); skeleton NN NE posts close; L‘S with a wrong opening quote now also kept apart.
Drawing, LOW: cat S and 2 cheek stripes overlap; cat 9 stripes through the ear; cat X spur at the tail; fox — hard sock edge; fox C hay scrap.

Final build: from studies/rig.py, sha256 9ade4a5b23ec5cf3a954 (new drawings: fox 0 2 3 5 8 B; cat, puppy 0 2 3 5 W; devil 7 9 D).

Review round 5, the last (fresh reviewer, the 19 changed characters and short lines): nothing HIGH; all 19 match the drawings and read.
MEDIUM: P. and P, in puppy and skeleton had the mark wholly under the letter -> half of a full stop or comma now stays outside the letter
before it (all creatures). LOW, fixed as well: tiny steps along hoops (cat 0, puppy 0, devil D) came from treating 20-unit facets as straight
lines -> pose_font._facet lets the curve fit run through them, smoother than the drawing's own polygon.
Font, LOW, left: devil 7 9 D: small openings between arm, horn and tail tip have no light ring on dark pages (rule: openings under 80 square
cells stay without one); frayed ring bits at the devil's hip; hairline scratches on devil 7 wrists; Ink: fox 3 5 B throat patch cramped,
fox 8 line ends at the tail tip, cat 3 5 inner ear runs into the stripes, cat 0 rope stubs under the cat, puppy 2 sliver under the belly.
Drawing, LOW: zero-length toe lines (cat 0 E F, fox E F) that SVG shows as a dot on the paw; the font leaves them out, which looks better.
Puppy 0 hairline over back and belly; devil 9 D chest cuts into the jaw line; cat and puppy 3 5 dark tick on the front paw;
puppy 0 in Ink a little like Ø. MEDIUM, known: cat B reads as E in BOX; puppy E bone reads as a hyphen.
The last two font changes were checked with the tests and by eye, not by another reviewer.
