# Detailed poses study: progress log (studies/rig.py)

## Summary (2026-12-21, after 12 review rounds)
Status: much more finished than r0, but NOT converged. The stop rule (two consecutive review
rounds with only minor nitpicks) was never met. Each fresh pair of reviewers still raised 2-5
"high" items, mostly structural ones that need a rig redesign rather than more tweaks.
Final renders: renders/r11a-fox-1.png, r11a-fox-2.png, r11a-cat-1.png, r11a-cat-2.png
(baseline renders/r0-*.png; baseline code in renders/backup/rig-r0.py).
What changed overall: per-animal rendering (faces/markings on mirrored animals), smoothed
outlines, halo gaps between touching animals, ground shadows, gradient fur + shade, thigh
contours, real paws, fox socks/ear tips/bibs, cat tabby stripes/pink nose/whiskers, natural
props (sisal post, shelves with brackets, ramp; rock outcrop with ledges, tree trunk, branch,
stump), and new pose builders (sitter, lier, rearer, curled, front_sitter, place). About 20 of 26
letters were redesigned at least once (K stretch, T rump-to-rump, X wrestling, Y kit on a post,
P/R on a platform with the tail closing the bowl, Z climbing down, S looking back, ...).
Letters reviewers consistently call finished (r11a): fox C J K L N O P R T Y, cat B J K L N P R T
Y, plus D H I V W in one review or the other.
Still open (recurring "high"/"medium" across the last rounds):
1. Seated template (D E F H I J S U V W): legs are lines inside a column-shaped body. Needs
   forelegs as their own shapes in front of the chest and a real haunch bulge. Fox socks still
   read as boxes on that column.
2. M: both play-bow builds read as a "headstand" (rump straight above the head) in a half-width
   cell. Needs a new concept or a wider glyph.
3. Z: the climbing-down animal reads about 3x too long. X: reads as a tangle / stretched necks.
4. Curled C G O Q (the cat especially): even-width tube bodies. Needs a croissant curl with a
   haunch + tucked hind foot, and the tail closing the ring.
5. A: flat top / muzzle knot / kangaroo look (it flipped between "works" and "high").
6. Polish: fox ears read as narrow horns; square jaw on profile heads; stripes don't follow the
   form; one outline weight; Y kit too small; E/F are the same drawing twice; lying animals
   (B P R T) lack legs.
Reviewer notes that contradicted each other (not acted on blindly): P/R (prop as the bowl vs the
animal as the bowl), whether the fox tail may be raised (V W L), front vs side view for I.
Phase 2 (puppy, devil, skeleton) was not started: fox and cat did not converge.


Goal (user): make the detailed pose alphabet "less sketchy/early-art work and more fleshed
out and well designed". Rounds: render fox + cat (--detail) -> 2 independent reviewers ->
fix -> log. Stop after two consecutive rounds with only minor nitpicks.

Render: `studies/render.sh TAG` -> `studies/renders/TAG-{fox,cat}-{1,2}.png` (A-M, N-Z), ~10 s.
Baseline rig.py backed up as `renders/backup/rig-r0.py`.

## Round 0 (baseline, my own look before any review)
Renders: renders/r0-*.png
- Bug: mirrored animals (second animal of A H M U W) have no face or markings (REC is not
  mirrored); white/markings of one animal are clipped into the other's silhouette.
- Heavy 2.6 black outline, blob paws (fox black socks = round blobs), tube bodies,
  C O P Q R S G T Z read as letter-shaped tubes with a head stuck on.
- Fox B rock pile hidden behind the foxes; T lies on nothing (no shelf/branch).

## Round 1 (my own systemic rework before the first review)
Renders: renders/r1a (renderer), r1b (curled), r1c/r1d (builders + letters).
Renderer (`decorate`, per animal):
- `Animal` groups each animal's parts (`animal(...)`); `mirror()` flips the whole animal (SVG
  transform) so mirrored animals keep faces and markings; markings no longer leak between animals.
- `smooth()`: Gaussian smoothing along the silhouette with sharp corners kept (ears, muzzle,
  tail tip) -> no more lumpy circle-union outlines. Outline 2.6 -> 1.8, fine lines 0.85.
- Shading: underside shade + top-left highlight rim; far legs (`leg(far=True)`) painted darker
  with the near parts' edge drawn over them (depth).
- Paws: `paw_shape()` pad + two toe bumps (side) or three toes (front view), toe lines.
- Fox socks: `sock()` cuts the leg's own outline below mid-leg with a soft furry edge (no blobs);
  inner lines over black parts drawn lighter so legs stay separate.
- Fox: white throat bib, white inner ears, tear line, black ear tips, tail tip with furry edge
  (clipped to the tail), tail fur strokes in shade colour. Cat: forehead/cheek stripes, tabby
  stripes per body part (body tubes from the back edge, haunch stripes at the rear, leg rings,
  tail rings + dark tip), no stripes on the chest.
- Heads 1.3x in detail; curled animals sleep (closed eyes); tails' inner outline hidden behind heads.
Builders: `sitter` (lean, raised paw, high-five lift, reaching front leg), `curled`, `lier`
(sphinx / sploot), `rearer`, `front_sitter`; props: `rocks()` now an angular stone column with
a ledge (fox B, P, R stems).
Letters reworked: A (rearing, noses up at apex), B (rock column), C O Q G (curled), D, E, F, H,
I, J, K (sitter variants), L (sphinx), M (play bow), N (rearing against tree), P/R (curled on
a shelf/ledge; R = hind leg dangling), S (asleep on side), T (sploot on shelf/branch, tail
hanging), U V W, X (two leapers), Y (front, reaching up), Z (top one on a shelf, tail down,
one below batting at it).

## Review round 1 (on r1d) -> fixes in r2a/r2b
Reviewers (2, fresh eyes) agreed on: stair-step sock edges; seam lines on legs; sawtooth tabby
stripes; cat posts with serifs read as "I"; curled letters (G O P Q R) with messy counters and
upside-down heads; rule breakers T (tail from the belly), Y (upright cheer), X (stretched hoses),
fox R (black stick leg); fox N face hidden by paws; Q reads as C; fox front face (I, Y) looks
like a cat; cat K "bow tie" artefact; U thin bottom ("11"); fox B masonry rocks, legless loaves.
Fixed:
- `_ring()`/fillet: pathops stroke output simplified (fix_winding) -- the raw stroke's winding
  made boolean ops fill whole areas: this was the cat K bow tie and the dark disc on cat A.
- Socks start lower (60% of a standing leg, 78% of a raised one: paws only) with a smooth wavy
  edge. Leg inner outlines only on the lower leg (no seams up into the body). Tiny holes dropped.
- Tabby stripes: curved, tapering bands with alternating length (`_stripe`).
- Cat post: sisal column with a rounded top on a flat oval base (no serifs). Fox rocks: separate
  irregular boulders + a slab ledge (no mortar lines).
- Fox front face: narrow white V mask, smaller ears.
- Letters: A (paws meet side by side, tails curl up behind), B (bigger heads, front paws, tail
  round the front), D, F (tail tucked behind), G (C + tail tip hooked in as the spur), L (S-curved
  tail), M (bigger heads), N (paws lower on the trunk, nose up), O (no paw bumps), P/R (head
  upright at the bottom left resting on the shelf; fox R = tail draped down, cat R = hind leg with
  thigh), Q (closed ring, head bottom right, tail flicking out under the chin), S (fox: curled top
  + bushy tail as the lower bowl), T (tail arcs up from the rump top then hangs), U (haunches
  meet), X (both leaping UP past each other, heads at the top corners), Y (leaping up to catch:
  hind legs and tail hanging), Z (longer top animal, the one below bats the tail tip).
Rejected: "let the animal carry the stem instead of the prop" (B D K N P R) -- the user asked
for props as stems (fox B rock pile "make it read as the letter stem"); kept, but props restyled.

## Review round 2 (on r2b) -> fixes in r2c/r2d
Findings (both reviewers): E/F stick arm + no haunch; H paws meet in a peak (reads M); M reads
as a handstand column; U meets in a V notch; X stretched; fox Y hanging pelt; T stem off-centre /
tail near belly; fox ears a jagged "crown"; white patches paper-cut polygons; cat haunch
"sticker" rectangles (leg rings on hind feet); grey seam loops on black legs; blob fox paws;
props in a different drawing system (pale rocks = cairn, trunk = fence post); mirrored pairs are
clones that only touch at a point; G spur unclear; Z tail merges into the lower animal.
Fixed:
- Ears: side view = broad near ear (black tip, white inner) + smaller far ear just in front
  painted as the dark ear back (fox) / shaded (cat); no inner on the far ear.
- White patches smoothed (no corners). Fur: vertical gradient (light back, darker belly) on top
  of the shade band. Fox far-leg socks in a lighter black (depth by tone); no outline loops on
  black; toe lines drawn light on black paws. Cat leg rings only on full legs (2 soft curved).
- Props: tree trunk tapering/leaning with bark furrows, knot, rings, root flare and shade side;
  branch bowed with a twig + leaf; plank with grain + shaded front edge; post shaded; rocks =
  one craggy outcrop mass with strata cracks, shade side and a slab ledge with a shadow; prop
  outline 1.6 to match the animals.
- Mirrored pairs: second animal built with variations (tail shape, head tilt) and nudged
  (`mirror(..., dx=)`) so the front one overlaps the one behind (A H M U W).
- Letters: E/F (batting paw with a bent elbow, fuller haunch, slight lean), H (level paws at
  chest height), M (hind legs as outer stems, backs as the diagonals, heads low in the middle),
  U (two sitting face to face, tails wrapped forward meeting at the bottom), X (normal body
  length; head + front paws reach the top corners, hind legs + tail the bottom ones), Y (standing
  on hind legs reaching up, elbows bent, tail curled on the ground), T (tail from the rump top,
  centred), G (tail tip makes a level bar), fox S (no stray paw), Z (lower animal moved right).
Rejected: "cat Y reaching up is the forbidden pose" -- reviewer B judged the reaching cat natural;
kept the reaching-up idea, rebuilt with bent elbows and a standing base.

## Review round 3 (on r2d) -> fixes in r3a/r3b
Findings: T still "tail from the belly" (hind leg/rump continue past the stem); X stretched
superheroes; Y human "hooray"; S legless snake; curled heads' ears painted inside the body (P R Q
masks); B fox heads poke right like spikes (reads E); fox G counter knot (white muzzle + white
tail tip); Q head upside down in the counter; K arm junction away from the stem; M "headstand";
Z tail runs into the lower head; cat M white pinholes; grumpy front mouths; stiff W tails; fox
tail fur dashes read as scratches; socks with jagged tops.
Fixed:
- `_ring()` retries when pathops simplify fails (it crashed one render).
- Curled animals: legs folded flat inside the body outline (contours only, no bumps); curled
  heads get their outline drawn over the body (`head(outline=True)`) so ears/head read.
- Holes < 40 units dropped (cat M pinholes). Front mouths smile. Socks end in one smooth curve.
  Fox tail fur: two soft, short chevrons. Cheek-ruff tufts only on awake fox heads (the chin
  tufts made a "bow tie" under sleeping/tilted heads).
- New `place()`: an animal drawn scaled (young animal) with line weights kept constant.
- T: animal lies on the left half of the shelf, rump at the centre, tail drops from the rump.
- B: loaves face the post, round backs/rumps make the bowls (top awake, bottom asleep).
- C/G: head at the top right, nose pointing out of the curl (counter left free for G's bar).
- Q: closed ring, head resting on the haunch at the right, tail flicks out below.
- D: rounder back (more lean, bigger haunch/chest). K: back against the post, neck up-right,
  forelegs down-right (junction at the stem). H: shorter arms. M: rump lower, chest further in,
  backs as the diagonals. X: hind feet still pushing off the ground (bent legs), shorter bodies.
- Y: a kitten / fox kit perched on a post (fox: stump), leaning left with its tail up right
  (the V on the stem) -- replaces the front-view reaching pose.
- Z: lower animal moved right, tail path kept clear of its head, thicker cat tail.

## Review round 4 (on r3b) -> fixes in r4a/r4b
Findings: fox socks = flat-topped rectangle + a black triangle (the hind-foot sock cut at a slant)
"pasted on"; white bib with a straight cut edge; legless curled/S bodies of even width; stick
batting arm and weak top bar in E/F; X still stretched tubes; Z diagonal (tail) unclear, cat tail
too thin for strokes (T V Y U G); planks/branches float; D and K gaps between prop and animal;
fox ears "crown"; fox front face nose/mouth on the chest; fox M forelegs black lumps; tail
outlines as seams where a tail passes behind the haunch.
Fixed:
- Socks: hind-foot sock covers the foot only; every sock has a soft dark-rust strip at the top
  (transition instead of a hard edge). Folded (`tucked`) legs have no sock and show their full
  outline on the body (reads as a folded leg, not a stain).
- Fox side white: union of soft ellipses (muzzle underside, cheek, throat), no cut edges.
- `tail(behind=True)`: a tail passing behind the body draws no outline over it (A F H L M N T
  V W X Z) -- removes the haunch "seams" and the double line at tail roots.
- Far ear tucked mostly behind the near ear (no "crown"). Fox front face: wider muzzle wedge,
  nose and mouth on it.
- Curled bodies: deeper chest, narrower waist, bigger haunch; folded legs inside the outline.
  S: folded fore/hind legs on the body, bigger haunch.
- E/F: bigger head (longer top bar), thicker batting arm (`sitter(arm=)`).
- X: hourglass bodies (deep chest, narrow waist, big haunch).
- Z: tail comes down to the middle; the lower animal lies below and reaches up to bat it, so
  tail + foreleg make the diagonal.
- Cat tails used as strokes 1.3-1.4x thicker (L N T U V Z). Wall brackets under planks; branches
  thicker at the (off-picture) tree end. D and K animals moved onto their props.

## Review round 5 (on r4b) -> fixes in r5a
Findings: reviewers now call about half of each set finished (fox C G J L O V H; cat A B C G H J
L M N P R V W). Highs left: X (tails out of mid-body, stretched), fox S (snake), E/F (no top
bar, begging), Z (diagonal = hook, reads "2"), fox N (paws clamped, hugging the trunk). Mediums:
T lopsided ("7"), Y animal too small, U/W/J/V pillar bodies with long necks, A flat top, tucked
paws read as scribbles, fox socks still boxy on standing legs.
Fixed:
- X redesigned: two up on their hind legs wrestling in play, heads over each other's shoulders;
  hind feet splayed to the bottom corners, bodies (normal length, hourglass) crossing at the
  chest, tails trailing on the ground at the bottom corners.
- Z redesigned: one climbing down head first from the shelf (its body is the diagonal, front
  paws landing at the bottom left, tail up at the top right) past one asleep along the floor.
- T redesigned: two lying back to back on the shelf, rump to rump at the centre, their two tails
  hanging down together as the stem (centred, symmetric, and twice a thin cat tail).
- Fox N: front paws on top of a lower stump, peering over it (cat N keeps its scratching post).
- E/F: head reaches forward of the body (`sitter(reach=)`) for a longer top bar.
- Seated U/W/V/J: heads lower (shorter necks). A: noses tilted up more, second animal overlaps.
- Y: youngster bigger (0.66) on a shorter post. Tucked legs filled lighter (read as a leg lying on
  the body). Front-view toe lines shorter. Fox S: deeper chest at the top left.

## Review round 6 (on r5a) -> fixes in r6a/r6b
Findings: curled C G O Q S still "even-width noodles" with decal paws; X still stretched; fox M
faces unreadable (nose-down heads among black boots); K stick foreleg; cat A bodies merge; cat
P/R loop anatomy; no pink nose on cats; leg contour lines run up the body; socks boxy/two-tone;
fox F has no tail; Q tail from under the chin; T reads as one tail; Z hind foot ticks floating.
Fixed:
- `_ring()` now checks its result (area vs perimeter x width) and falls back to a robust
  union-of-quads band (`_ring_poly`): Skia's simplify sometimes "succeeds" with a filled area
  (the dark blob on cat A's haunch was this).
- Cat noses pink (side and front). Leg contour lines only on the lower 45% of a leg.
- Sock tops are a real gradient (fur -> black along the leg). Hind-foot socks cover the foot only;
  rearer hind legs black from the hock (`leg(sock=)`). Fox tail tick marks removed.
- Thigh contour arcs on haunches (`body_ell(thigh=)`: sitter, lier, rearer, curled, M, X).
- Curled: bigger haunch, narrower waist, thicker fox brush (1.3), decal tucked legs dropped.
- M: heads level (not nose-down), chests low with forearms flat on the ground, second head a
  little lower/tilted so the two muzzles don't fuse.
- X: crouched hind legs (knee/hock) with thigh contours, deep chests, waist; tails on the ground.
- K: both forelegs step forward with a bent elbow (near + far). Cat A: less overlap, bigger heads.
- P/R redesigned: asleep on the top platform of the cat tree (fox: on top of the rock outcrop),
  tail hanging down the right side onto the shelf/ledge below (bowl = back + tail + shelf);
  R's tail carries on past the shorter shelf down to the ground as the leg.
- F: tail curls up behind (visible). Q: head higher so the tail leaves from the haunch. T: the
  two tails hang side by side. Z: hind foot braced back on the shelf, landing paws clear of the
  sleeper.

## Review round 7 (on r6b) -> fixes in r7a
Findings: fox socks = blurry gradient boxes + a dark wedge (smudged sticker); identical haunch arc
stamped everywhere and drawn over feet/heads; touching animals merge (A H M U W X Z); fox ear
"notch" (two apexes); fox I reads as a cat; S still a snake; Q tangled; M handstand; D triangular
bowl (reads as a delta); cat muzzle like a goatee; no contact shadows; tabby marks scattered dashes.
Fixed:
- Halo: every animal drawn after another gets a background-coloured stroke under its outline,
  so touching animals (and animals over props) always show two separate outlines.
- Soft contact shadows under everything standing on the ground.
- Socks crisp again (no gradient); fox paws get their own light outline on the black (pad + toe
  bumps), no grey toe ticks. Fox side view: one broad ear with a black tip (no second apex).
- Haunch thigh arc: shorter, varies per haunch, clipped to the haunch and kept off feet, heads,
  tails and legs above it; tiny fragments dropped.
- Cat profile: white muzzle covers the upper lip. Tabby stripes reach further across, fewer.
- S redesigned: sitting facing left but looking back over its shoulder (head top right), chest at
  the left, back down to the haunch at the bottom right, tail wrapped round the front.
- Q = the O ring (head resting on the tail at the top right) + one hind leg stretched out of the
  curl at the bottom right. D: a rounder back (extra mass on the back). Fox I: side-on sitter so
  the pointed muzzle shows (cat I keeps the front view). M: wider, lower rumps, gentler backs.

## Review round 8 (on r7a) -> fixes in r8a/r8b
Findings: both reviewers now list ~8-10 letters per set as finished (fox C O Q J L U V I D T N;
cat C G O Q J L U V P H B D I N T). Still flagged: fox curls (body = whole stroke, tail too thin
to read as a brush), S (swan neck, no forelegs), M (head pasted on the column), A (no forelegs),
K (stick leg), mannequin socks / blob feet with a second outline, thick halos, cat whiskers as
short dashes, pink nose too small, sawtooth white tail tips, H (one paw hidden), cat R bowl open,
B loaves featureless with "caterpillar" tail rings, Z tail above the cap.
Fixed:
- Fox C O G: compact body (about a third of the ring) and the big brush tail (1.45-1.55) makes
  the rest of the curl -- what a sleeping fox actually looks like.
- K redesigned: a long stretch against the post -- rump up at the post, back sloping down to the
  chest, forelegs flat along the ground (the K's leg), tail raised up to the right (the arm).
- S: shorter neck; front legs (set back, behind the wrapped tail) so it is a real sitting animal.
- M: chest further back and low, head raised in front on a short neck. A: both forelegs visible
  reaching to the middle as the crossbar. H: paws meet without one hiding the other.
- Socks: feathered top edge (three soft tufts); no second outline on fox paws. Halo thinner.
- Whiskers: thin, longer, drawn over the outline. Pink nose bigger. Fox tail tips: soft edge with
  three tufts. Cat R: lower shelf reaches the tail (closed bowl). Loaf tails without rings, fox
  loaf brush bigger. Z: tail hangs off the end of the shelf.

## Review round 9 (on r8b) -> fixes in r9a
Findings: reviewers list most letters as working (fox C I J K L O S U V Y + D P R Q close; cat B
D G H J K M N Q S T U V W Y). Still flagged: fox M (column / tail from the head), X (stretched
"giraffe neck" bodies), Z (stretched diagonal, sideways head), fox P/R rock spells an "F",
A crossbar "pincers", W figure-8 halo at the base, fox N paw over the muzzle, sock tops
"sawtooth", far legs lighter than near (reads as a seam), E/F top arm shorter than the paw.
Fixed:
- M: heads low and upright in the middle, noses touching at the bottom of the M's notch; backs
  slope from the raised rumps down to them; forearms flat under the heads.
- X: short bodies crossing at the chest; the lower arms are crouched hind legs + tails on the
  ground (no long diagonal tube).
- Z: descender's head more upright, looking ahead/down.
- Fox rock ledges: irregular rounded slabs (no straight beams); lower ledges shorter (fox and cat
  P/R) so the tail closes the bowl and the lower ledge doesn't spell an F.
- A: paws meet pad to pad, black only on the paw. W: the two animals no longer overlap at the
  base. Fox N: head higher, paws lower on the stump. E/F: shorter raised paw, head reaches further.
- Socks: smooth slanted top edge (no tufts); near legs soft black, far legs darker (depth); toe
  notches on fox paws in a dark brown.

## Review round 10 (on r9a) -> fixes in r10a
Findings: highs now concentrated in A (both: muzzles/whiskers collide at the apex, fox reads as
a kangaroo sit), Z (head sticks out sideways, forelegs drop from under the chin), fox P (reads
as F), fox socks pasted on cone bodies with no foreleg separation, cat toe ticks ("#").
Mediums: M fox faces cramped, curled bodies hose-like, fox Q tail = small black paw, T second
tail a sliver, curled letters sink below the baseline, split ground shadows, black triangle paws
under lying foxes' chins.
Fixed:
- Sitter front legs stand forward of the chest (a gap shows between foreleg and belly).
- Cat paws on the ground lose their toe ticks; leg contour lines only on the lowest part.
- `head(whiskers=False)` for touching faces (A, M); A heads less tipped up, the right one a
  little lower; M fox heads bigger and higher (ears show).
- Z: the descender's head goes down-left ahead of its chest (looking at the ground), forelegs
  from the chest.
- P: the tail curls back along the lower ledge/shelf to close the bowl (no F).
- T: the two tails hang a little apart. Curled letters raised 3 units. One ground shadow per
  letter. Lying foxes' forelegs black only on the paw. Fox Q hind leg fuller, black only at the paw.

## Review round 11 (on r10a) -> fixes in r11a
Findings: R (both) had no bowl / read as F + a line; A muzzles knotted; M rear reads as a column
(no visible hind leg), paperclip forelegs; Z hind foot past the end of the branch; fox B ledge
hidden and black "mouth" paws under the chins; X loose black paw at the crossing; W middle apex
low. Recurring systemic notes: seated template reused ~10x, legs drawn as lines inside the body
silhouette, curled bodies hose-like, uniform outline weight, stripes not following the form.
Fixed:
- R: tail curls back along the shelf/ledge to close the bowl like P; the R's leg is a diagonal
  prop -- the cat tree's sisal ramp, the fox's leaning slab of rock (`ramp()`).
- M: back runs diagonally away from the straight hind legs (gap between leg and belly), thicker
  forearms. A: noses just touch (no overlap). Z: branch/shelf long enough for the braced foot.
- Fox B: ledge longer (shows as the B's waist), fox loaves without chin paws. X: paw on the
  other's chest fur-coloured. W: tails meet higher at the middle apex.

## Review round 12 (on r11a) -- final, not acted on
Both reviewers: R now reads (ramp/leaning slab), P works, cat N K T strongest. Still high: M
(headstand, heads not readable as heads), Z (stretched tube), seated legs drawn as interior
lines / fox box socks; reviewer B also X (tangle) and cat curls (tube bodies). Mediums: A (flat
top, muzzle knot), fox ears like horns, square jaws, tail thickness inconsistent (fox T V W K L
N thin), stripes scattered, Y kit small, E/F clones, lying animals without legs.
Stopped here: the remaining items are structural (see Summary at the top) and need a rig
redesign (anatomical limb shapes, a proportion budget, new M/X/Z concepts) rather than another
round of tweaks.

# Phase 2 (2026-12-21): shared construction redesign
Backup before Phase 2: renders/backup/rig-r11a.py. Renders now wrap at ~7 letters per row
(`render.sh TAG`), M is a wide letter (`WIDTH`).

## P2 rework before the first review (renders/p2a, p2b, p2r1)
- Heads: profile heads are one smooth closed spline each (`FOX_HEAD`, `CAT_HEAD`,
  `closed_spline`) instead of skull ellipse + muzzle quad (no square jaw); ears are curved
  triangles (`curved_ear`, broad base, convex back edge); fox ear: black on the top ~40% only,
  smaller cream inner; fox bib = one tapering throat-to-chest shape.
- Layered drawing (illustrator style): parts drawn later show their own edge over parts drawn
  earlier (`fronts` in `decorate`): sitter forelegs outlined from the chest down
  (`leg(root=chest)`), haunch front edge as the thigh line (`body_ell(edge=(a0, a1))`), a soft
  occlusion shadow behind each foreleg. Outer outline 2.2, inner lines ~1.0 (hierarchy).
- `sitter` rebuilt back to front: far foreleg, neck+back, belly, big round haunch sitting on the
  ground, hind foot, deep chest bulging forward of the foreleg, near foreleg, head.
- Fox standing socks: `sock_cut` -- the black follows the leg's own outline, top edge slanting up
  toward the front of the leg with a ragged fur edge.
- Curled: spine tube drawn before the haunch so the thigh line shows; tucked front paws under the
  chin, a folded hind foot (cat).
- M: new wide play bow (`bower`, WIDTH 140) -- hind legs straight under a high rump, back sloping
  down, chest low, head raised; reads as M without the "headstand".
- Z: top shelf (fox: branch) with one lying along it, a ramp (fox: leaning slab) as the diagonal,
  one lying along the floor.
- A: two sitting, leaning in, heads together at the apex, raised paws as the crossbar.

## P2 review round 1 (on p2r1) -- two fresh reviewers
Consensus highs: fox socks messy (hard blocks, stray lines through them, hind-foot black
triangle, S still old construction); C G O Q stretched spines/limbless; X tangle (necks cross);
A (double-peak apex, fused muzzles, slab bodies, cat crossbar invisible); M (head buried in the
chest, hind leg + tail one column, stilt legs); fox P/R rock spells the letter; fox T/Z branches
float. Mediums: U counter closed (noses meet), E/F same pose, fox F white tip patch on the
thigh, N paws over the muzzle, K/L rigid tails, B featureless, T tails stiff, line taper, gradient
shading ignores pose, scale/head size varies.
Finished per reviewers: cat D E H J N R V W (A), cat I J V Y H P R S T Z (B); fox H J V W (+I).

## P2 fixes after review round 1 (renders p2c, p2r2)
- Socks: the black is cut by everything in front of the leg (a tail wrapped round the feet covers
  them); a flat hind foot is black on the paw only (no black triangle); no toe ticks on fox paws or
  on covered paws. Feet of animals lying on a shelf lie along it (were hanging down as black blocks).
- C G O Q: compact body across the top (haunch + folded hind foot at the top left, head resting at
  the top right, paws under the chin), the tail making the rest of the ring -- cat like the fox, its
  tail thicker (1.35-1.4). Q: the head hangs down the right side resting its chin on the tail, the
  tail tip sweeps out past the ring at the bottom right (fox: the white tip). Rejected: thicker
  "bulk" spine ring (read as a bean blob with a heart-shaped counter).
- S: real sitter facing left, looking back over its shoulder (`sitter(look=...)`).
- A: cheek to cheek; the front animal's head overlaps the other's so its ears make one apex; the
  back one's raised paw rests on the front one's chest as the crossbar.
- M: rump lower (shorter hind legs), tail rising from the top of the rump, a neck so the head sits
  in front of the chest; glyph 150 wide.
- X: two up on hind legs, chest to chest, each head over the other's shoulder, a foreleg reaching out.
- U: heads tilted up, smaller haunches (counter open at the top).
- Fox P/R: one rock pillar, no lower ledge; the brush curls back to the rock to close the bowl; R's
  leg = a fallen log (`log`). Fox T: log across the top of a stump (stem), tails hang beside the
  stump. Fox Z: a leaning dead tree (log) with the branch at its top.
- F: paw higher, tail curled up behind the back (no floor bar) -- differs from E.
- B: fox loaves get tucked front paws too.

## P2 review round 2 (on p2r2)
Highs: C G O Q still "head on a legless tube" and floating (cat curls touch the ground only with
the tail) -- both reviewers; A reads two-headed (back head hidden behind the front one) -- both;
X kangaroo/stretched tubes -- both; cat T stem two hairline tails / shelf unsupported; fox Z fox on
a branch, unsupported; H noses nearly touch (B only); M head without neck (B only -- A lists M as
finished, renders show a neck: not acted on). Mediums: fox E/F throat dip reads as an open jaw;
K long hind legs; fox N paws mashed on the muzzle; fox W middle peak a sliver; fox B loaves;
fox Y small on a narrow stump; cat I column neck; stray "c" toe hooks inside tails; socks flat.
Finished per A: fox D H I J L M P U (R ok); cat B D E F H J L M N P R U V W.
Finished per B: J V U S (both), cat R N Y B D K Z.
- Tried and rejected: O seen from above (`curled_top`, the back as the ring, head from above, paws
  inside). Still an even tube, the top-view head is hard to read and it breaks the side-view set.
  Kept in rig.py (unused) for reference.

## P2 fixes after review round 2 (renders p2r3)
- Leg inner lines are cut by everything in front of the leg (the little "c" hooks inside tails were
  hind-foot outlines showing through tails wrapped in front).
- A: asymmetric -- the left one stretches its nose up (the apex), the right one nuzzles in under its
  chin, both heads fully visible; paws meet lower (crossbar). Rejected on the way: noses meeting
  level at the top (read as M: two heads = two peaks) and cheek-to-cheek overlap (read as
  two-headed).
- H: heads tipped up, paws meet lower (no arch at the top).
- T: cat shelf on a sisal post (the stem), fox log on a stump; tails hang either side, shorter.
- Y: youngster bigger (0.74), wider stump/post. W: thicker tails (fox middle peak).
- Fox N: head higher and further back, paws lower on the stump (muzzle free).
- E/F: less reach (the fox throat dip read as an open jaw).

## P2 review round 3 (on p2r3)
Highs (both): X (stretched rearing tubes, heads pile up in the middle -> reads as lambda); T reads as
pi (two tails + post) and fox T/Z props read as planks; A (head thrown back too far, cat whiskers
up); S doesn't read (just a sitting animal); fox I (wide sitting pyramid). Fox C G O Q
"fox-snake" (B high, A medium); cat curls float. Mediums: E/F back leans backward, a dark wedge
of the far sock under the raised arm; V/Y tail root drawn over the thigh; cat H/A haunch stripe
glitch; fox B loaves; fox eye looks shifty (tear line through it). Contradictions not acted on:
R's prop leg (B: cheating, A: finished); fox L (B: head reads as an upright, A: nearly finished).
Finished per A: cat D I J K L N P Q R V W Y Z, fox D H J P R V W Y. Per B: cat B D J K M N P Z,
fox M P H U.

## P2 fixes after review round 3 (renders p2r4)
- T: one tail hangs in front of the post/stump as the stem, the other animal's tail lies curled
  along the shelf (no more pi); fox log thicker (9) so it reads as a log, not a plank.
- S: body leaned far forward (lean 0.55), so chest-left / back diagonal / haunch-right make the S.
- I: front view for the fox too (like the cat I, which reviewers call the best letter).
- A: head tipped up less (-30), no whiskers on the touching heads.
- Sitter with a raised paw: the other foreleg is drawn as the visible standing leg in front of the
  chest (removes the dark wedge of a hidden far sock under the arm). E/F upright (no reach).
- Markings of a tail that passes behind the body (cat rings, dark tip) are clipped where the body
  covers it (the "glitch" pile of stripes on cat H/A haunches). V's tail starts behind the haunch.
- Fox eye a little rounder, tear line starts below the eye (read as shifty).
- X: heads pushed out to the top corners (each head over the other's shoulder, looking up and out), a foreleg hugging round the other's back at the crossing.

## P2 review round 4 (on p2r4) -> fixes in p2r5
Highs: fox E/F black wedge on the white chest (both reviewers: the raised leg used the standing
leg's slanted sock cut -- fixed, raised legs get the paw-only sock again); X still upright/
stretched (both -- not fixed, see below); cat C/G float (both -- not fixed); fox Z prop letterform
and cat Z shelf with stub legs in the air (both; cat brackets removed); F read as a sitting
animal (A; tail now short and flat behind, nothing right of the body at the floor); S hump, I
stretched (B only). Finished per A: fox H I J K M O Q S U V Y, cat H I J M N R S T U V W Y
(23/52). Per B: cat B H K N P R Q U V Y M, fox B H K M O P Q U V.

## Phase 2 status (2026-12-21, end of this pass)
Final renders: renders/p2r5-fox-1.png, p2r5-fox-2.png, p2r5-cat-1.png, p2r5-cat-2.png
(Phase 2 start for comparison: renders/r11a-*; code backup renders/backup/rig-r11a.py).
NOT converged: round 4 still had highs, so the stop rule (two rounds of nitpicks) was not met.
Reviewers' "finished" lists grew from ~8/letter-set (round 1) to ~11-12 per animal (round 4),
and both now call the finish "close to professional" (outlines, halos, shading, colours).
Remaining known issues, in priority order:
1. X: every rearing version (back to back, wrestling, chest-to-chest hug) is called kangaroo /
   stretched. Next idea to try (reviewers): four-legged crossing -- one leaping diagonally over a
   crouching one, or a play bow under the other's stretch.
2. Cat C G O Q float (body across the top, only the tail touches the ground); fox versions pass.
   Side-view ring with the body on the ground was "stretched" (rounds 1-12), body-on-top floats,
   top view (`curled_top`) rejected. Untried: cat lying curled on the ground with the haunch and
   back making the bottom/left (as the fox does), head raised at the top right.
3. Fox Z: props draw the diagonal and a fox lies on a branch. Suggested: fallen log leaning on a
   rock, top fox on the rock's flat top.
4. Seated template reused for ~10 letters (D E F H J S U V W Y): vary head turns / weight.
5. Smaller: A apex lopsided / back head partly hidden; fox N stump short and torso long; W middle
   peak shallow; L/K tails ruler-straight; fox socks hard-edged on standing legs; fox T log on a
   narrow stump; S hump at the top left (B); cat P lower shelf runs past the tail; head size varies
   (small on B P R); cat M has no whiskers (they were turned off for touching heads).
Contradictions not acted on: R's prop leg (cheating vs finished); fox L.

## P2 continued after the usage reset (renders p2r6)
(The profile face positions for the new head outlines were already done in the first P2 rework:
`face_parts` places nose, lips/jaw white, tear line, cat nose/whiskers on FOX_HEAD/CAT_HEAD.)
- X leapfrog tried (`leaper` mid-leap over a `bower`): in a 100-wide cell the two diagonals don't
  cross, it reads as one jumping animal -- rejected, the hug version kept; `leaper` kept for reuse.
- Cat M whiskers back (heads don't touch). Fox N stump to cap height. Cat P lower shelf ends at the
  tail tip. L and K tails curve with a soft hook at the tip. W leans apart more, tails meet higher.

## P2 review round 5 (on p2r6) -> fixes in p2r7
Highs: fox E black triangle on the bib (both; it was the raised leg's old sock cut -- raised paws
are now black on the paw only); X stretched (A; B medium); cat C G O Q float / thin tail (A);
E/F don't read as E/F (B); G = O (B); cat P lower shelf (B; A lists P finished); fox Z tail end
cut flat (A). Finished per A: fox D H I K M V U, cat B D H I J K L M N P R S T U V. Per B: H I J M S
(both), cat L N O Q R T V Y Z, fox O P R U V.
Fixes: raised-paw socks; G: head higher at the top right, the tail comes up the right side and
turns in level at mid-height as the bar, the upper right open (reads G now); fox Z lower tail
ends in a rounded tip.

## P2 review round 6 (on p2r7) -- last round of this pass, not acted on
Both: X stretched (each torso a full 45-degree diagonal; suggested: crossed forelegs/shoulders make
the cross, normal torso length); cat C G O Q float with a thin-tail lower half (suggested: rump and
folded hind legs carry the lower/left stroke, cat lying curled on its side on the ground, tail only
closes the last quarter). B: E/F same pose without a vertical stem. Mediums: A apex tangle; Q head
wedged upside down into the ring; S back saddle/hump; fox J haunch right of the stem; fox N paws at
the mouth; R/T/Y/Z props carry strokes; fox B ledge tab; fox L rigid tail; U narrow counter.
Finished per A: fox A H J M N P V W Y (+I), cat A E H J K M N R T V W Y (+I).
Per B: fox C G H I M O V W Z (+P), cat B D H I J K L M N T U V W Y Z. Both call M W Z the best.

## Phase 2 final status (end of this pass)
Final renders: renders/p2r7-{fox,cat}-{1,2}.png. Not converged: round 6 still has two consensus
highs (X, cat curls) plus E/F from one reviewer. Reviewers' finished counts: round 1 ~8 per animal,
round 6 ~10-15 per animal. Next steps in order: (1) cat curls lying on the ground with rump/hind
legs as the lower stroke; (2) X with normal-length torsos, the cross made by crossed forelegs; (3)
E/F with a vertical stem (e.g. standing side-on against a post, or upright back); (4) vary the
seated template; (5) Q head outside the ring; smaller items above.

# Phase 3 (2026-12-21): open items X, cat curls, E/F
Backup before Phase 3: renders/backup/rig-p2r7.py. Quick per-letter renders (both animals) were
made with a scratch helper; full sets still via `render.sh TAG`.

## P3 rework before the first review (renders p3r1)
- X: two sitting face to face, leaning in, foreheads together, each raising its FAR foreleg
  (`sitter(arm_far=True, elbow=...)`, drawn darker behind its own head) high over the other's head:
  the forelegs cross above the heads and reach the top corners, the backs make the lower arms.
  Normal sitting bodies (no 45-degree torso). Steps on the way: near arms drawn behind the head
  sprouted from the head top; shorter arms read as rabbit ears; heads level at the crossing fused.
  Tried and rejected: `belly_up()` (lying on its back, legs splayed to the four corners) -- reads as
  an upright figure cheering ("hooray"); kept in rig.py behind `--belly`.
- Cat C G O Q: new `side_curl()` -- lying curled on its side ON the floor: haunch on the ground at
  the bottom left, back arcs up the left to the head tucked at the top right, hind legs stretched
  along the floor (lower stroke), tail along the floor (G: up the right and in as the bar; O: up the
  right to the chin; Q: out past the ring at the bottom right). Fox curls unchanged (they pass).
- E: sitting upright with its back against a post (fox: tree trunk) = the stem; head top bar, raised
  paw middle bar, tail along the floor bottom bar. F: no prop; tail raised straight up behind the back,
  tip hooked forward (back + tail = stem, tip + head = top bar), raised paw = middle bar, nothing on
  the floor. E and F are now different poses.

## P3 review round 1 (on p3r1) -> fixes in p3r2
Both reviewers HIGH: X (raised far forelegs read as horns / bunny ears growing from the heads, ears
hidden), fox C G Q (legless sausage arched in mid-air), cat O (open at the right; C G O Q all the
same hunched pose). Mediums: E weak middle bar / counter filled (both), F reads V (both), A flat apex
+ high crossbar, S hump, W reads UU (B), cat V rod tail (B), fox L V W Y stiff tails (A), fox Z
diagonal looks like a sawn plank (A), tabby stripes like scratches (A). Minors: fox B rock stub
(both), fox I cross-eyed, fox N paw at the mouth, P/R long tails.
Finished per A: fox A B D H I J K M N P R T U; cat A B D G H I J K M N P Q R T U V W Y Z.
Per B: fox H J K L M N R S U V Y Z (+P I); cat B H I J K M R U Y Z (+L N P T).
Fixes:
- X: swat concept dropped (`--swat`). Tried a crossing leap (one pouncing down rotated by
  `place(deg=)`, one springing up; `--leap`): a tangle with an upside-down head -- rejected.
  New: `sparrer()` -- two up on their hind legs play-sparring (fox jaw-sparring / cat boxing):
  chests together at the centre, hind feet braced out to the bottom corners, heads thrown back up
  and out to the top corners, a foreleg on the other's shoulder. Each animal is a < or >, so no
  torso spans corner to corner. Fox heads further apart (long muzzles) so the top stays open.
- Cat O: tail runs up the right side to the chin (closed ring). Cat Q: grooming -- the near hind
  leg raised to the chin closes the ring (`side_curl(kick=)`), the tail sweeps out at the bottom right.
- Fox C G: `side_curl` too (slimmer fox build, lighter brush along the floor, bigger counter).
  Fox O: back to the earlier curl (reviewers: reads). Fox Q: that curl with the head at the right,
  nose down resting on the brush (ears up, not upside down), the white tip crossing out.
- E: paw held out level further right, longer tail along the floor (three clear bars). F: tail stands
  straighter and hooks over toward the head. Fox B: rock ledge stub removed.

## P3 review round 2 (on p3r2) -> fixes in p3r3
Reviewer A: no HIGH. Finished per A: fox B C D E H J K L M O P R S T U V W; cat B C D E H J K L M N P R
S T U V W X Z. Reviewer B HIGH: X (sitting on haunches, torso diagonal, heads craned back) and fox W
(reads UU -- A lists fox W finished: contradiction, not acted on). Finished per B: fox D H I J K M O P
R S U V Y Z; cat B D H I J K L M N P R S T U V Y Z.
Mediums (both unless noted): A back head's muzzle hidden / keyhole counter; F tail = second stem;
E/F straight "zombie" arm; C vs G too alike, fox forepaw under the chin reads as a beard; Q tails
(cat flat on the floor, fox a white-based wedge); cat O gap at the chin (B); Y tail root inside the
haunch (A); fox L flagpole tail; fox N carrot hind legs; fox I/cat I long neck (A only -- B calls I
finished, not acted on); fox Z / T, P shelf, K scorpion tail, D counter (single reviewer, minor).
Fixes:
- X (sparring, round 2 of this style): standing on the hind legs (thigh, knee, hock, flat foot,
  braced back), heads held back but looking at each other, tails sweeping out low to the corners.
- A: the nuzzling head lower and further back (the other's muzzle shows). E: paw raised with a
  bent elbow. F: tail wrapped round the feet (no second stem; E has the post, F none).
- G (both): the tail turns in at mid-height as the bar. Fox side-curl: no folded forepaw.
- Cat O: tail tip tucked up under the chin. Cat Q: tail crosses diagonally out of the bowl.
  Fox Q: the O curl with the head at the right, nose down onto the brush (ring closed), the brush
  continuing out at the bottom right with a curved white tip (no wedge).
- Y: tail root at the back edge of the haunch. Fox/cat L: tail leans back in a soft S.

## P3 review round 3 (on p3r3) -> fixes in p3r4
Reviewer A: no HIGH; X now finished in both sets. Finished per A: fox B E F H I J K L M O P Q R S T X
Y (+U Z); cat B D H I J K N O P Q R S T U V X Y (+Z). Reviewer B: HIGH D in both (pear-shaped bowl,
widest at the floor, reads "b" -- verified; earlier rounds had called D finished). Finished per B:
fox A C E H I J K N S Y Z; cat A B E H I J K M N P R S T V W X Y Z.
Mediums: C~G / weak G spur (both); W reads UU (A) / thin fox W tails (B); U slit counter (B); L plank
torso (both), cat L tail too thick (A); A apex staggered (A; B minor); F no stem (B; A finished);
fox X paw blob at the crossing (B); fox N paws at the mouth (A); V tail join notch (both); fox D sock
wedge (A); fox P/R/T/M/O (B only); cat M legs (A only); cat O heart counter (B).
Fixes: D widest at mid-height (smaller haunch, bigger back mass higher, head back on the stem);
G tail runs in level at mid-height as a thick bar; U animals further apart; L shorter body, thinner
cat tail; F gets the post like E (F = E without the bottom bar; paw higher, tail tucked round the
feet); fox N paws lower on the trunk; V tail root inside the rump; X front animal's paw on the other's
far shoulder (off the crossing); fox W tails fuller. Tried for W: leaning further apart (lean 0.4-0.44)
-- the haunches pile up in the middle and hide the tails; reverted.
Not acted on (single reviewer / contradicted by the other): A apex (perennial; earlier variants read
as M or two-headed), cat M legs, fox P/R/T/M/O notes, cat I/fox I neck.

## P3 review round 4 (on p3r4) -> fixes in p3r5
Reviewer A: no HIGH; medium fox G (S-like swirl, black sock in the counter), W both (UU), X (fox
hind legs short / cat dark patch + stiff tails). Finished per A: fox A-F H-P R-V Y Z (Q minor); cat all
but W X. Reviewer B: HIGH cat X dark patch (verified: the occlusion shadow that `root=` adds behind a
leg fell over the far hind leg) and E top arm too short (A calls E finished -- not acted on; idea if it
comes back: a short shelf/branch stub at the post top). Mediums B: D reads b (head above the post),
fox curls (A: finished), fox tail carriage (L V W Y; A: finished), fox Z plank, X muddle, cat O~Q, G bar.
Fixes: sparrer near hind leg without `root` (no occlusion wedge); cat X tails curve up at the tips;
D post taller than the head; fox Z top = a rough log; cat P lower shelf ends under the tail tip;
fox G without hind legs in the counter (`side_curl(legs=False)`); W leans out a little more and the two
tails rise and cross for a taller middle peak (A's suggestion).

## P3 review round 5 (on p3r5) -> fixes in p3r6
Reviewer A: no HIGH; mediums W both (crossed tails read as a crown / rabbit ears), fox G (S-shaped
counter), cat G (clutter: bent foreleg + hind leg + tail curl), fox O (uniform doughnut, no white
tip), fox B (blank loaves), fox I (cat-like front face, long neck). Finished per A: fox A C D E F H J K
L M N P R S T U V X Y Z; cat all but G W. Reviewer B: HIGH fox G, fox C, cat C (stretched arch -- A
calls C finished in both; not acted on); mediums curls (O Q tubes), cat G hump, E/F (body fills the
counters), fox B (no ledge, identical loaves), P/R tail loops, X kangaroo-ish (A: finished), fox W
doubled tail tips. Finished per B: fox D H I J K L M N U V Y Z; cat B D H I J K L M N T U V W Y Z.
Fixes: fox G thinner brush running in level at mid-height as the bar (white tip at its end), no
legs inside; cat G no folded foreleg; fox O tail ends before the head so the white tip shows;
W back to the round-3 geometry (parallel tails rising to the middle peak; the crossed-tail and
lower-root variants both lost the peak). Not acted on: fox B loaves (they have a wrapped tail; a
ledge/variation would be next), fox I face (front view; B and earlier rounds called I finished).

## P3 review round 6 (on p3r6) -> fixes in p3r7
Reviewer B: no HIGH. Reviewer A: HIGH fox W only (crown: notches 40-60% deep). Mediums: W both
(both reviewers), A crowding / low crossbar (both), fox C counter muddle (both), Z (A: top unsupported;
B: the diagonal's lower end sticks out by the lower animal's chin), cat G tail from the belly (A), X
hind quarters hard to attribute (B; A minor), fox B loaves (A), fox Q head (B; A finished), cat M/P/I/C
(B). Finished per A: fox D-V X Y (21); cat all but G W Z (23). Per B: fox B D G I J K L M O P R U V Y;
cat B D E F G H J K L N Q R T U V Y S.
Fixes:
- W redesigned as a wide letter (WIDTH 145): two sitting in a row, both in the V pose (leaning out
  left, tail up right), placed at 0.92 scale; the back one's tail and the front one's ears make the
  middle peak and both valleys reach the floor. The back-to-back W is kept behind `--w-backtoback`
  (three rounds of fixes on it: leaning further piled the haunches into the middle, crossed tails
  read as a crown/rabbit ears, lower tail roots lost the peak).
- Fox C: no hind legs/sock inside the counter. Z: the diagonal's lower end is behind the lower
  animal's body. Cat P: lower ledge shorter.

## P3 review round 7 (on p3r7) -- last round of this pass, not acted on
Reviewer A: no HIGH (5 rounds in a row: r2-r7). Mediums: fox C G (tube body, no forelegs/chest; G
between S and G), fox K (rump lump where tail meets hind leg, no hock), cat G and cat O (the tail
seems to come out of the chest/belly: it runs hidden along the floor and reappears in front), fox A
apex (minor-medium). Finished per A: fox B D F H I J L M N P R S U V W Y Z (+E T X nitpicks); cat all
but A(minor) E(minor) G O.
Reviewer B: HIGH fox C G (head on a noodle body, no chest/forelegs, stretched arch) and cat O
(right side only the thin tail, heart counter, ~G). Mediums: fox O Q anatomy, cat Q (same as O),
E/F (top arm = short muzzle, "pointing" foreleg; suggests a lying animal on a branch/shelf as the top
bar), fox L tail carriage, fox B tails not visible, fox Z top animal long. Finished per B: fox A D H I J
K M N P R T U V W Y; cat A B C D H I J K L M N P R S T U V W Y Z.
New W (two V-pose animals in a row) is finished per both. X (sparring) finished per both (minor notes).

# Phase 3 status (end of this pass)
Final renders: renders/p3r7-fox-1.png, p3r7-fox-2.png, p3r7-cat-1.png, p3r7-cat-2.png
(Phase 3 start: renders/p2r7-*; code backup renders/backup/rig-p2r7.py).
NOT converged by the stop rule: reviewer A has had no HIGH for six rounds (r2-r7) and lists 43/52
finished; reviewer B still finds 1-3 HIGH per round, but on a moving set of letters (D, E, C, G, O)
that A calls finished in the same rounds.
Solved in Phase 3: X (sparrer: standing play-fight, each animal a < / >), W (two V-pose sitters in a
row, wide letter), cat C G O Q on the ground (side_curl), E/F distinct with clear stems (post),
cat X occlusion-wedge bug, D bowl, fox Q, fox Z log, P shelf.
Next steps, in priority order:
1. Fox C G: give the side_curl fox a chest and tucked forelegs (the cat-style forelegs were removed for
   the fox because its black paw under the chin read as a beard -- try an orange forearm with only a
   small black paw tucked against the chest, or the white chest showing under the bowed head), and a
   shorter neck arch (~15-20%). G's bar flatter (tail tip pointing left at mid-height).
2. Cat O/G (and Q): the tail must visibly start at the rump: route it round the OUTSIDE of the hind
   legs (drawn in front of them along the floor) instead of under them; thicken the O's right side
   (haunch or tail k 1.2) so the counter is round, not a heart.
3. A apex (perennial): heads meeting in a point -- tried: noses level (reads M), cheek overlap
   (two-headed), stretch-and-nuzzle (current; "lumpy/blunt"). Untried: both heads tilted toward each
   other with the ears of the front one forming the single apex and the back head lower behind it.
4. E/F top arm: B (twice) wants a real top bar: a short shelf/branch stub at the top of the post (head
   below it or resting on it). A calls E/F finished; decide with the user if it comes back.
5. Fox K hock/rump lump; fox L tail carriage (fox holds the brush low: alternative = fox sitting tall,
   back as the stem, tail swept right along the ground); fox B tails more visible; cat pink nose x1.5.

# Phase 4 (2026-12-21): fox+cat open items, then puppy, devil, skeleton
Backup before Phase 4: renders/backup/rig-p3r7.py. Loop per round: fix -> render (p4rN) -> two fresh
foreground reviewers (PNG only, neutral brief) -> log. Stop per creature: two consecutive rounds where
both reviewers have no HIGH/MEDIUM, or 8 rounds. Renders: renders/p4rN-<creature>-{1,2}.png + p4rN-<creature>.png.

## P4 rework before the first review (renders p4r1)
- Fox C G: chunkier, shorter arch (side_curl rx 24 ry 20, a_head 288, k 1.1, chest 1.25) with the white chest
  showing under the bowed head (`side_curl(bib=True)` + a chest patch). No fox forelegs: tried three folded
  foreleg variants and the cat-style one -- all read as a black blob / beard under the chin.
- Tried and rejected: `looker()` (lying facing left, head turned back for C) -- reads L with a giraffe neck
  (kept behind `--look`).
- Cat O/G: the tail runs along the floor IN FRONT of the hind legs from the rump (visible top edge); tails in
  front of the body get a firmer inner outline (FINE_W x1.45). Cat O head 1.5 out (rounder counter).
- E/F: a perch board on top of the post (fox: a branch) is the top bar; the animal is scaled 0.8 under it.
- Fox L: lying at the foot of a tree (the stem), brush curled round the base (a fox carries its brush low).
- Fox K: hind legs with a hock. Cat nose x1.5 (profile and front).

## P4 review round 1 (on p4r1)
A HIGH: fox O, fox Q (vertical ring on the tail, no legs). B HIGH: fox C (no forelegs), cat O, cat Q
(inchworm arch, spine 2x long). MEDIUM A: A both (lopsided apex), fox B (legless loaves, no tails), C both,
fox G, cat I, cat L, cat P (lower shelf -> F/R), fox R (stick leg), S both (direction unclear), W both
(clones of V, tail touches the other's face), fox Z (unsupported). MEDIUM B: fox B, fox D (sock patch, weak
counter), fox G (white triangle artefact), fox K (scorpion tail, merged hind legs), fox P (tail curls back
against gravity), fox R, fox X (tangle), fox Z, cat C (dangling forelimb), cat G (tail from the belly), cat I,
cat L, cat P, cat V (rigid tail), cat W.
Finished per A: fox H J L M U; cat B D E F H J K M N R T U. Per B: fox L T U; cat B E H J M N T U.
Fixes after round 1 (renders p4r2):
- C G O Q (both): curled up asleep SEEN FROM ABOVE (`curled`, the old ring) lying on a bed (`bed()`): fox in a
  hollow of dry grass/leaves, cat on a round cushion; C and G get a crescent bed (the open side left free,
  `bed(arc=)`), so the bed never closes the letter. The bed makes the top view read as lying (fixes "vertical
  ring balanced on its tail" and "floating"). Cat ring: longer body (hip at -235), thinner tail. The side_curl
  versions stay behind `--sidecurl`.
- A: nuzzling head higher. Fox B: longer ledge; fox loaves wrap the brush over the forepaws (no black paw).
- I: broader chest and shoulders. Cat L: like the fox, lying at the foot of its post, tail curled round the
  base (upright tail behind `--cat-l-tail`). P: cat lower shelf removed, tails hang down with only the tip
  hooking back. Fox R: the log leans on the rock at the bowl's foot, behind the rock and the brush.
- W: gap between the two, different head tilts (WIDTH 150). V/W/Y tails curve with a hooked tip.
- Fox Z: the diagonal is a tree grown at a slant from roots on the ground (`leaning_tree`), the top bar its branch.
- Fox K: brush raised up and back instead of curling forward (scorpion). Tried: sitting by the tree looking up
  (`--fox-k-sit`) -- one long diagonal, no K vertex.

## P4 review round 2 (on p4r2)
No HIGH from either reviewer. MEDIUM A: A both (apex notch), fox B, fox C G (tube body, black chin blob,
unclear bed), fox I (meerkat, block legs), fox Q (head hanging nose down), V W Y both (tail from mid-back,
held upright; W = cloned V), X both (tangle), fox Z (floating plank; roots hidden), cat C (bed edge reads as a
third ear), cat Q (ring open at the right). MEDIUM B: fox B, fox N (short stump, brush upright), fox V W Y,
cat P (weak bowl), cat W. Artefacts (A): fox D spike, fox L speck, fox Z doubled outline, fox B rock sliver,
cat C/G/O/Q bump at the hind leg.
Finished per A: fox H J U; cat E F H J L R T U. Per B: fox D H J K L M; cat B D H I J K L M N R T.
Fixes after round 2 (renders p4r3):
- V: two sitting back to back, each leaning out and looking away, haunches together at the bottom (the
  point), tails wrapped round their own paws (`v_one`, `v_pair`); the tail-up V behind `--v-tailup`.
- W: a family -- two adults back to back but apart, leaning out, a youngster sitting upright between them
  (the middle peak); the two-V version behind `--w-vv`. Y: two youngsters back to back (the V pair) on a
  stump (cat: a post with a small perch); old Y behind `--y-tailup`. `place()` now handles mirrored animals.
- Fox B: loaf body smaller, a thinner brush wrapped round the bottom and front with its line visible; ledge shows.
- Beds: crescent horns rounded off (morphological opening) so they don't read as an ear/moon; the fox nest
  gets dry leaves round the rim with veins.
- Fox Q head resting sideways on the brush (tilt 38, not nose down); cat Q head at the bottom right closing
  the ring, the tail crossing out under the chin. Fox I shorter (head lower, bigger). Fox N tree to cap
  height. Cat P tail hook ends nearer the post. Fox Z lower fox faces right so the slanting tree's roots show.

## P4 review round 3 (on p4r3)
No HIGH from either reviewer (second round in a row). MEDIUM (both): V W Y (back-to-back sitters tilted
~40 degrees, front legs slanted -- "would topple"; W reads \|/; Y precarious on a small top), C G both (long
tube body, fox no hindquarters, crescent bed, hind-foot nub spike on the cat's inner outline). MEDIUM A only:
fox B (loaves, no brush), P both + fox R (tail hook in mid-air), fox R stick. MEDIUM B only: fox Z (Z-bent
branch with nothing holding it up).
Finished per A: fox D H K L O Q; cat D E F H K L N R T U. Per B: fox D H I J L M N S U; cat D E F H J L M N R S T U.
The back-to-back V (round 1 of that style) is dropped: tilted sitters are unnatural whatever the gap.
Fixes after round 3 (renders p4r4):
- V: new `groomer()` -- sitting on its rump grooming, one hind leg raised straight up (the cat "cello" pose):
  the back leaning up-left = one stroke, the raised leg (thigh mass, knee, shin, paw) = the other. Old
  back-to-back pair behind `--v-pair`.
- W: two groomers face to face, their raised hind legs meeting in the middle (\\/\\/); family W behind `--w-family`.
- Y: a groomer on top of a wide stump (cat: post with a round perch); pair behind `--y-pair`.
- Cat curls: the folded hind foot lies inside the outline (no nub into the counter). Fox: no hind foot (a black
  paw at the hip read as a blob -- tried).
- Fox Z: thicker branch, thicker slanting tree whose roots now show at the bottom left (lower fox moved right).

## P4 review round 4 (on p4r4)
No HIGH (third round in a row). MEDIUM (both): V W Y (groomer has no forelegs, a bare torso; the raised leg
"comes out of the belly"; B: the leg-up pose is cat, not fox behaviour), S both (shoulder hump + throat notch),
fox B (loaves). A only: fox A (left fox without forelegs/tail), cat D (no counter). B only: fox Z (log bent
into a 7), cat C (hind-paw stub in the counter).
Finished per A: fox H I J L M O Q; cat B E F H J K L M N O Q R T. Per B: fox D F H I J L O Q R; cat B D E F H I J L M R T X.
Fixes after round 4 (renders p4r5):
- Groomer (V W Y), round 2 of that style: the far foreleg props the body from behind (planted on the floor),
  the near forepaw holds the raised leg, the head bends down toward it, a bigger paw at the top.
- S: less lean (0.4), bigger rounder chest, the head turned back a little higher (no square shoulder hump).
- Fox B: no loaves -- two foxes lying down (`lier`) facing the rock, forepaws out, the brush round in front
  (old loaf version behind `--fox-b-loaf`).
- Fox A: the stretching fox gets its standing foreleg and a visible tail. Cat D: 4 units from the post (counter).
- Fox Z: the slanting tree's broken top stands above the branch; the branch is thinner (reads as tree + branch,
  not a bent log). Curls: no folded hind foot (cat thumb-stub; `--curl-hindfoot`).

## P4 review round 5 (on p4r5)
B HIGH: V both (the propping foreleg + floor leg + tail give a wide flat base with a triangular hole: reads A/4/y).
MEDIUM A: fox B (rests on the lower fox's head), fox P R (brush hooks like a cat tail), fox V (tube leg), X both
(long torsos, tangle), fox Y (pinched head), fox Z (bent "7"). MEDIUM B: A both (two apexes, ~H), fox B, C G
both (tube, crescent bed), S both (hump, chest slopes back), W both (inherits V base), Y both, fox Z.
Finished per A: fox G H I J M O Q; cat C H I J M N O P Q T. Per B: fox F H I J K M N; cat B E F H I J K M N P R T X.
Fixes after round 5 (renders p4r6):
- Groomer, round 3 of that style: narrow base -- tail curled tight round the haunch, far hind leg folded under,
  far foreleg propping close behind the haunch (no hole, no flat base); the torso leans further out (shoulders
  x 19) so the left stroke slants; no forepaw across the counter (it read as a crossbar). `groomer(base="wide")`
  keeps the round-4 version.
- Fox Z: the top log runs right across the slanting tree's top (rests on it, not a bent "7").
- Tried: X with shorter necks/torsos -- the top of the X closed up; reverted.

## P4 review round 6 (on p4r6)
A HIGH: fox W (two foxes in the leg-up pose touching toes; the pose is cat, not fox; stick legs). B HIGH: fox B
(upper fox floats on the lower one's ear, clipping bits; rock shorter than the letter). MEDIUM (both): V W Y
both (yoga look, tube leg, head upright not down at the belly, no forelegs, W toe-touch contrived), fox C G
(tube, crescent bed), fox Z (bent board / floating top), X (B: necks craned back, right one has no forelegs,
merged centre; A: LOW/finished). A only: cat C G (noodle, crescent bed), K both (stubby forelegs / cat tail
scorpion), fox R (stick). Finished per A: fox D I J L; cat B D E F H J L N R T X. Per B: fox D H I J K L M P;
cat B D H J K L M N O P Q R.
Groomer style: three rounds of fixes done (r4, r5, r6) -- kept for the cat V only (natural cat behaviour per both
reviewers), dropped for the fox and for W.
Fixes after round 6 (renders p4r7):
- Fox V and Y: new `diver()` -- a fox mousing, dived head first into a snow drift (`snow()` prop in front): only
  the back half shows, the hind legs kicked up one side, the brush up the other. V: hips just above the drift;
  Y: a long body rising out of the drift = the stem. No face on these letters (the head is in the snow).
  Groomer for the fox behind `--fox-v-groom`.
- W (both): new `roller()` -- rolling on its back playing, all four legs up and splayed: forelegs a V at the
  chest, hind legs a V at the hips, the inner paws meeting at the middle peak; the head on the floor at the
  left, tail along the floor. Groomer W behind `--w-groom`.
- Cat V: head bent down toward the raised leg (tilt 62). Cat Y stays the groomer on a perch.
- Fox B: upper fox on a visible rock ledge (y 61, out to x 72), lower fox lower -- no longer on its ear.

## P4 review round 7 (on p4r7)
HIGH: W both (both reviewers: the belly-up roller reads as a dead animal / upturned stool, upside-down head,
the middle legs make an "A"); cat V (B: leg from the back, head blob, reads lopsided U). MEDIUM: fox V Y (stick
hind legs; "slingshot"; A: Y repeats V), cat Y, X both (rubbery torsos / merged foreleg), fox B (ledge hidden,
paw under the chin = open beak), fox C G (sausage), fox Z + cat Z (B: top floats), S both (B: haunch in front
of the forelegs), fox R (A).
Finished per A: fox D H I K L T U; cat B D E F H I J K L N Q T U. Per B: fox A E F H I J M O; cat A D E F G H I J M N O Q R T.
Decision for the last fox+cat round: the Phase 4 V/W/Y experiments (back-to-back pair, groomer x3 rounds,
diver, roller) all scored worse than the Phase 3 versions, which both P3 r7 reviewers called finished and
both P4 r1 reviewers rated LOW (V, Y). Revert V, W, Y and S to the Phase 3 drawings; keep the experiments
behind flags (`--v-groom`, `--v-dive`, `--w-roll`, `--w-groom`, `--w-family`, `--y-groom`, `--y-dive`, `--y-pair`).
Fixes after round 7 (renders p4r8): V, W, Y, S back to the Phase 3 drawings (see the decision above); cat Z top
shelf on wall brackets (it floated on the ramp alone).

## P4 review round 8 (on p4r8) -- last fox+cat round (8-round cap)
No HIGH from either reviewer. MEDIUM A: fox B (ledge barely shows, foreleg line across the belly), C G both
(legless tube, fox tail as thick as the body, fox G can read "6"), fox V W Y (sitting fox with its brush held
up), cat Z (shelf hangs from the ramp). MEDIUM B: fox B, C G both (top-down curl with a side-view ground
shadow, floating head, crescent bed), S both (haunch in front of the foreleg, hunch), fox V W Y, cat W (two
identical copies), fox X (rubbery tubes, nub hind legs).
Finished per A: fox A H M O Q U; cat A D E F H J K M N O Q R T U. Per B: fox H I J K M P T U; cat D E H J K M N P R T U.

# Phase 4 fox+cat final status
Final renders: renders/p4r8-{fox,cat}-{1,2}.png and renders/p4r8-{fox,cat}.png. Stop rule not met (no round
without MEDIUMs); stopped at the 8-round cap. No HIGH in rounds 2, 3, 4, 8 (HIGHs in 1, 5, 6, 7 all came from
Phase 4 V/W/Y/B experiments that were reverted or reworked).
Kept from Phase 4: C G O Q curled from above on beds; E F top bar; fox L at a tree; fox K brush; fox B lying
foxes on a ledge; fox Z slanting tree; cat L at its post; cat D counter; cat nose x1.5; tail outlines.
Reverted: V W Y S to Phase 3. Tried and kept behind flags: groomer (V/W/Y), diver (fox V/Y), roller (W),
back-to-back V pair, family W, looker C.
Still open (for the user to weigh): fox V/W/Y brush held up while sitting (both reviewers: unnatural for a fox;
every alternative tried scored worse); C/G tube bodies and the mixed top-view/side-view look; S anatomy;
fox B ledge visibility; Z shelves; W = two copies of V.

# Phase 4b: puppy (`rig.py dog ...`, `render.sh TAG dog`)
Backup before the puppy: renders/backup/rig-p4r8.py. Puppy = the cat's postures and builders with its own head,
ears, tail, colours and props (ANIMAL "dog"):
- `DOG_HEAD` (round skull, stop, broad blunt muzzle, round chin), floppy ears (`DOG_EAR` profile flap hanging
  behind the eye, `DOG_EAR_FRONT` two side flaps) drawn in a darker gold with their own outline (`dogear`
  layer); heads x1.1 (puppy proportions); face: big black nose, cream muzzle, smile line, round brown eyes with
  large pupils, cream bib; no whiskers or stripes.
- Tail: a retriever pup's -- thick root tapering to a soft point (letters still use it for strokes).
- Colours golden (`COLOURS["dog"]`). Props: `post` = a wooden garden fence post with a pointed cap and grass
  tufts, `plank` = bench seat / fence rail in the same wood, `ramp` = a blue dog-agility ramp with grip slats
  and a yellow contact zone, `bed` = a round blue dog bed. No scratching posts.
Renders: renders/p4r1-dog-{1,2}.png, p4r1-dog.png (first full set, before any review).

## Puppy review round 1 (on p4r1-dog)
HIGH (both): N (otter-like tube rearing on the post, no forelegs, squashed face), S (head turned 180 -> chest
reads as a hump), X (kangaroo: upright on crouched hind legs, tails braced on the ground). MEDIUM: B (legless
loaves; shelf lying = cat behaviour), C G O Q (weasel-long tube; bed "tipped on its edge" / crescent; stray
ticks), E (tail as a ruler along the floor), I (bowling pin), P R (long tail hooking back; R ramp unsupported),
T (loaves on a narrow T-perch, long tail stem), W (V twice), Y (dog on a narrow post top), Z (floating shelf).
Finished per A: H J L M. Per B: D H M (A K close).
Puppy fixes after round 1 (renders p4r2-dog):
- Chunkier puppies (body tubes x1.12, masses x1.06). New `stick()` prop (a fetched stick: knobbly, side twig).
- T: a puppy sitting up (front view) with a long stick held crosswise in its mouth (no shelf, no tail stem).
- E: the bottom bar is its stick lying on the floor; short tail. B: puppies lying with forelegs out, one on a
  garden bench seat (the fence post = bench end), one on the floor; short tails.
- N: jumping up at the fence post, both forepaws hooked over its top. X: boxing puppies with tails wagging up
  behind (not braced on the floor). I: broader front sitter. Dog post without the knot (read as "b'").

## Puppy review round 2 (on p4r2-dog)
HIGH: B (both: lying pups' rumps taper to points, no round bowls -- reads E/bunk bed), N (A: ferret, no
forelegs), S (B: camel hump). MEDIUM: A (round double apex, beak notch under the chin), C G Q (ferret neck,
crescent bed, stray ticks), E F (props carry the letter / gallows), I (tube), P R (monkey tail; ruler-like
ramp not touching), W (clone V), X (upright, no diagonals), Z (floating bench, ruler ramp).
Finished per A: J. Per B: L M.
Puppy fixes after round 2 (renders p4r3-dog):
- B: back to round loaves (bigger forepaws) on the bench -- the lying (`lier`) version is behind `--dog-b-lie`.
- P: a puppy curled like a loaf on a garden bench seat by the fence post, its round body = the bowl (no tail
  hook). R: the same plus a wider agility ramp running up to the bench = the leg.
- N: shorter, sturdier rearing puppy, paws over the post top, tail reaching cap height. S: smaller chest
  (dog). Bed tufts/seams kept clear of the open side (stray ticks).

## Puppy review round 3 (on p4r3-dog)
No HIGH from either reviewer. MEDIUM (both): B P (legless loaves, the chin notch reads as an open jaw), N
(weasel, no forelegs, snout in the post), S (hump), X (heads together, feet close: weak X / heart shape).
A only: A, I, V, W (copy of V). B only: C G (weasel body, dangling foreleg, crescent bed), E (gallows),
R Z (blue ramp reads as a ruler/pencil).
Finished per A: F J L M Q. Per B: L.
Puppy fixes after round 3 (renders p4r4-dog):
- Loaf (B P R): chin resting on forepaws stretched out in front (chest mass under the head, paws reaching past
  the muzzle) -- closes the "open jaw" notch.
- Ramp: a wooden dog ramp with raised cleats (fence wood), not the blue/yellow agility board (read as a ruler).
- N: head above the post top, thicker forelegs hooked over it. X: wider stance (hips out), tails wagging out
  sideways in the air. S: head lower (dog). I/T: haunches spread at the bottom (pear shape).
- E/F: a fence -- the top rail runs on past the post (not a gallows).

## Puppy review round 4 (on p4r4-dog)
HIGH (both): N (upright, weasel/kangaroo, face mangled by a paw over the muzzle), S (hump). MEDIUM: B P (R)
(legless loaves, messy jagged white muzzle), C G O Q (ferret spine, mixed view, hanging head), E F (props /
gallows, E=F), K (scorpion tail, A), V W (rod tails, VV copy, A), X (A).
Finished per A: H M. Per B: D J M T.
Puppy fixes after round 4 (renders p4r5-dog):
- N: new `up_stretch()` -- the upward stretch dogs do after a play bow: forelegs straight under the raised chest
  (left stem), back sloping down to the low hips (diagonal), hind legs stretched behind, tail up (right stem).
  The fence-jump N is behind `--dog-n-jump`.
- S: new `s_sleeper()` -- asleep stretched out in a lazy S on a round braided rug (`rug()`), seen from above
  like the C G O Q curls; the look-back sitter behind `--dog-s-sit`.
- Sleeping puppy heads: no chin patch (read as jagged teeth next to the paws).

## Puppy review round 5 (on p4r5-dog)
No HIGH (both). MEDIUM (both): B P R (legless loaves, broken muzzle patches / duck-bill notch), N (stick
foreleg, flipper hind end, cap-like ear), S (snake-long, stray hatch lines at the neck), Y (perched on a
post = cat behaviour). A only: G (reads 6), I, U (~H). B only: C G (crescent beds), K (scorpion tail), W, Z.
Finished per A: H L M. Per B: D E F H L M.
Puppy fixes after round 5 (renders p4r6-dog):
- Ears hang lower and longer (not a cap on the crown). Loaves (B P R): a haunch with its thigh line and a hind
  foot tucked along the bottom; sleeping heads without the split white muzzle patch.
- N: hind legs bent (readable, not a flipper), foreleg with an elbow. S: no tucked foreleg sliver at the neck.
- Y: sitting on a wide tree stump (not a fence-post top). K: tail raised up and back (no forward arch).

## Puppy review round 6 (on p4r6-dog)
HIGH (both): S (snake-long body, ~3 dog lengths). MEDIUM: B P R (legless loaves, squashed sleeping muzzle,
white shards on B's top pup; P = R), K (stiff carrot/spike tail), N (thin torso, stick forelegs), W (VV),
A only: C G (tube), I, V Y (spike tails), Z. B only: E (props carry it).
Finished per A: J M. Per B: D H L M O U.
Puppy fixes after round 6 (renders p4r7-dog):
- S (sleeper, round 3 of that style): the body only makes the top curve and the middle (a puppy's real
  length, chunkier); the tail curls round from the hips to draw the lower bowl.
- K and V/W/Y: puppy tails curve softly (no straight spike); K tail thinner. N: deeper torso.

## Puppy review round 7 (on p4r7-dog)
No HIGH (both). MEDIUM (both): B (legless loaves, fang-like white shards on the top pup's muzzle), P (squashed
doubled muzzle line), I (column body, ruled leg lines), S (A: noodle; B: back bends backwards), W (VV).
A only: R (muzzle), V (upright thin tail = cat-like). B only: C O (tube), D (no front legs), X (kangaroo /
meerkat stance, weak diagonals), Z (shelf on stub legs floats).
Finished per A: K L M. Per B: H L M.
Puppy fixes after round 7 (renders p4r8-dog): lying puppy heads without the chin patch, sleeping ones without
the mouth line (fang shards / doubled muzzle); X tails short and up behind the hips; Z shelf without stubs.

## Puppy review round 8 (on p4r8-dog) -- last puppy round (8-round cap)
B HIGH: B (legless loaves on a rail = cat behaviour; white blob on the top pup's snout). MEDIUM A: B, C G O Q
(upright-loop "shrimp" curl, head nose-down, crescent beds), P, W, X. MEDIUM B: A U J (tail leaves from under
the chest and runs forward = "tail from the stomach" -- the shared sitter wrap-around tail; reads differently
on the puppy's thick-rooted tail), E F (props carry the letter), P R (loaf on a rail), S (snake spine), W, X,
Y (perching), Z (slug bodies, shelf floats).
Finished per A: I T. Per B: H K L M T.

# Phase 4b puppy final status
Final renders: renders/p4r8-dog-{1,2}.png, renders/p4r8-dog.png. Stopped at the 8-round cap, not converged.
HIGHs by round: r1 N S X, r2 B N S, r3 none, r4 N S, r5 none, r6 S, r7 none, r8 B (one reviewer).
Best letters (both reviewers, late rounds): H K L M T (stick in the mouth), N (upward stretch), D.
Still open: B/P/R lying puppies (every lying build -- loaf, lier, loaf with haunch/paws -- was called a legless
loaf; a puppy lying with its chin on its paws in a real dog bed or on a porch step would be the next try);
C G O Q top-view curl (shared with fox/cat); W = two V copies; X upright; E/F props; tails wrapped forward
from under the chest (A U J D, all creatures share this sitter tail).

# Phase 4c: devil (`rig.py devil ...`, `render.sh TAG devil`)
Backup before the devil: renders/backup/rig-p4-dog.py. Devil = an imp built on the cat's postures and builders
(thin tail) with: the fox's pointed head outline; two curved ivory horns instead of ears (`HORN`, `HORN_FAR`,
`HORN_FRONT`, drawn in the ear layer with their own outline; far horn darker); face: sly almond yellow eyes
with slit pupils under an angled dark brow, a wide grin, a white fang (front view: two fangs); a pinkish
bib; dark lower legs = hooves (the fox's sock logic); a thin whip tail ending in a dark spade (`tail()` adds
the spade). Colours red (`COLOURS["devil"]`). Props: `post` = a dead charred trunk, `plank` = a charred dead
branch, `ramp` = a dark volcanic slab, `bed` = a bed of ashes ringed with glowing embers, new `pitchfork()`
(the L's stem).
Renders: renders/p4r1-devil-{1,2}.png, p4r1-devil.png (first full set, before any review).

## Devil review round 1 (on p4r1-devil)
No HIGH. MEDIUM (both): A (left face hidden behind the right head), B (legless loaves, faces in the trunk),
C G (dark ember disc: unclear prop, heavy counter, C -> O, G -> 6), R (grey slab leg, different material;
spade slivers), E (A: stiff paw-out / crowded; B: horns cut the log). A only: D (pear bowl, stray line), F
(=E), H (floating spade on the hip), P (drip under the tail), Q, W, X. B only: L (hairline pitchfork stem),
Z (unsupported, grey strut tick).
Finished per A: M V. Per B: M V.
Devil fixes after round 1 (renders p4r2-devil): bed = pale ashes inside a ring of dark stones with embers (an
old fire ring; lighter counters); spade tips hidden where the tail passes behind the body (floating spade on
H); ramp = a charred log (same wood as the trunks); thicker pitchfork handle; A with the fox geometry (long
muzzle, face no longer hidden); B loaves and D moved off the trunk; E/F imp scaled 0.74 (horns under the bar).

## Devil review round 2 (on p4r2-devil)
No HIGH (both). MEDIUM (both): B (loaves), C (fire ring reads as a gear / bottle cap, ember flecks = noise),
R (props make the leg), W (V copy, spade into the horns). A only: F, G, K, O, Q, S, X. B only: A (straight
backs, stray curl at the rump), H (~A/U), L (stem = pitchfork only), N (paws + fang = biting blob), U (spade knot).
Finished per A: H J M N V Y. Per B: J K M T.
Devil fixes after round 2 (renders p4r3-devil): the curl bed is a soft patch of grey ash with a wavy edge (no
stone ring, no sparks); U tails end short of the middle (no spade knot).

## Devil review round 3 (on p4r3-devil)
B HIGH: B (legless loaves on a twig; horns cross the twig). MEDIUM (both): D (lopsided bowl, reads b), G (odd
lobe on the ash patch, spiral), R (mostly wood; claw-like fragment at the spade), U (LJ, spades butting),
W (clone, spade behind the horn), X (kangaroo tripod). A only: B, Q, S. B only: A (lumpy sacks), N (paw
smudge at the jaw, one-column hind legs), V (rod tail).
Finished per A: H L M Y. Per B: M Q.
Devil fixes after round 3 (renders p4r4-devil): B = two imps lying with forelegs out (lier) on a stout charred
branch / the ground, tails curled up behind (no loaves); rounder spade lobes (only the point sharp: no claw
fragments); V/W/Y tails curve; X tails short and up behind the hips (no tripod).

## Devil review round 4 (on p4r4-devil)
B HIGH: B (reads E / boxy rumps with flicked-up tails), X (tails-up variant: upright bipeds, tails sticking out
mid-height). MEDIUM: A (B: notch apex, slab bodies), D (A: b), G (B: spur reads 6), K (A: hooked tail), R
(prop leg, spade spike), U (A: LJ), W (B), X (A), Z (A: floating prop frame).
Finished per A: M O Q V Y. Per B: D H I M U Y.
Devil fixes after round 4 (renders p4r5-devil):
- New `despike()` on every silhouette (all creatures): a morphological opening (r 0.7) removes hair-thin spikes
  and slivers -- the "drip" under the P tail and the spike at the R spade were such slivers.
- B: tails hang down over the branch end / curl along the floor (no flicked-up corners). X back to the shared
  sparrer with tails along the floor (the tails-up try was called worse).

## Devil review round 5 (on p4r5-devil)
No HIGH (both). MEDIUM (both): B (twig behind the rump reads as a second tail / branch past the rump), Q
(broken-neck head), R (lumber leg, spade stub), U (II / H without a bar), X (bipedal sacks, thin tail strokes).
A only: E F (gallows beam, white artefact over the horns), S (hump), V W (lopsided, copy), Z. B only: C G O
(top-view curl drawn side-on), N (paw blob over the muzzle).
Finished per A: J K. Per B: D H K M P T Y.
Devil fixes after round 5 (renders p4r6-devil): charred branch without the leafy twig (B's "second tail");
far horn lighter (no dark doubled horn); E/F imp at 0.7 (horns clear of the branch).

## Devil review round 6 (on p4r6-devil)
No HIGH. MEDIUM (both): E (horns render as black wedges -- thin horn tips filled by the outline; gallows),
R Z (props make the stroke), S (hump), U (black horn, ~H), X (upright, hourglass). A only: A, B, F, J (black
horn). B only: B, C G (rock follows the letter), K (hooked tail), W.
Finished per A: M V. Per B: L M T.
Devil fixes after round 6 (renders p4r7-devil): horns redrawn as broad swept-back crescents (front edge to a
point well behind the head) so the outline no longer fills them on small or scaled heads.

## Devil review round 7 (on p4r7-devil)
No HIGH (both, rounds 5-7). MEDIUM (both): E F (beam carries the bar; F shows no tail), I (front-view horns
are thin spikes like cat ears), N (stiff tube / face in the trunk), Q (head upside down), R (wooden R), U
(LJ), X (upright), Z (wooden Z). A only: A, B, C, G, O. B only: H (~A), S (hunch), W.
Finished per A: M. Per B: J M T.
Devil fixes after round 7 (renders p4r8-devil): front-view horns broad and curving out (no cat-ear spikes);
F's spade tail curls up behind the haunch so it shows.

## Devil review round 8 (on p4r8-devil) -- last devil round (8-round cap)
No HIGH (rounds 5-8 had none). MEDIUM (both): B (flat boxy bowls, reads E), E F (post + beam make the
letter), I (front-view horns still read as cat ears), R (wooden R), S (hump / mixed front and back), U
(narrow slot), W (V copy, spade behind the horn), X (upright, unclear bodies). B only: N, Z.
Finished per A: H M Q V. Per B: H K L.
After the review (not reviewed): front-view horns reshaped to come out sideways and curve up; still
triangle-like at small size.

# Phase 4c devil final status
Final renders: renders/p4r8-devil-{1,2}.png, renders/p4r8-devil.png. Stopped at the 8-round cap. HIGHs only in
rounds 3 (B) and 4 (B, X: a tails-up X try, reverted). Best letters: H M K L V Q J T. Open: props doing letters
(E F R Z T), B bowls, the C G O Q curl template, S, U, W, X (shared with the other creatures), front-view horns.
New for all creatures: `despike()` (thin outline slivers removed).

# Phase 4d: skeleton (human-ish, spooky/gothy) -- plan
A separate rig (`skel_*`), not the animal builders: a front-/side-view human skeleton posed by joints
(head, neck base, pelvis, shoulder-elbow-hand, hip-knee-foot), drawn bone by bone back to front, each bone
its own ivory shape with a dark outline (long bones with knobbed ends, ribcage with dark gaps and a
sternum, clavicles, vertebrae, butterfly pelvis with holes, skull with dark sockets, nose hole, teeth,
small hands and feet). Letters = "human alphabet" poses (T arms out, Y arms up, X star jump, K, L sitting,
H two holding hands, ...) with gothic props: gravestones, an iron fence with spear tips, a coffin.

# Phase 4d: skeleton -- built (renders p4s0 draft, p4r1-skel first reviewed set)
`skeleton()` (joints: skull centre, neck base, pelvis, [elbow, wrist] x2, [knee, ankle] x2; view front/side,
facing f, skull tilt, hand/foot directions, width scale s 1.15) draws `Bones`: legs (femur, tibia, kneecap,
foot), pelvis (front: butterfly with two dark holes; side: hip bone with one hole), five lumbar vertebrae,
ribcage (egg with three dark rib gaps, sternum kept; side: ribs from the spine), clavicles, neck vertebrae,
arms (humerus, forearm, a hand with three fingers and a thumb), skull (front: cranium, cheekbones, dark
sockets, nose hole, teeth; side profile). `styled()` draws each bone ivory with its own outline and a soft
shade, darks over them. Props: `gravestone()`, `iron_post()`/`iron_rail()` (wrought-iron fence with spear
tips), `coffin()`, a stone tomb lid. Letters (`SKEL_LETTERS`, human-alphabet poses): A two leaning in, hands
joined; B flamingo (hand on hip + raised knee); C/G seated forward fold (G: arms in as the bar); D hugging its
knees facing a gravestone; E/F iron post + rail, sitting with an arm out / standing; H two holding hands; I at
attention; J deep lunge, toes up; K arm up + leg kicked out; L sitting against a gravestone, legs out; M two
reaching down to meet; N leaning between two iron posts; O/Q two sitting face to face, skulls touching (Q: a leg
out); P/R hand on the skull, elbow out (R: leg kicked out); S deep squat; T arms out; U on its back, arms and
legs up; V V-sit; W two V-sits facing, feet meeting; X star jump; Y arms up; Z tomb lid + leaning coffin.

## Skeleton review round 1 (on p4r1-skel)
HIGH: G (both: same as C), C (B: skull floats off the neck), J (A: no hook). MEDIUM: A (fragments where the
hands meet -- halo cut), B (triangle bowls), C D S (skull detached from the spine), F N (props make the letter),
M (shallow V, hands apart, ~H), O Q (heart shape, cluttered, clipped feet), P R (tiny bowl, fingers on the skull
read as hair), U (B: only 60% height), Z (slab floats). Finished per A: I L T X Y. Per B: T X Y.
Skeleton fixes after round 1 (renders p4r2-skel): a full chain of neck vertebrae from the neck base to the
skull's base (no floating skulls), skulls of the bowing poses moved in; no white halo between skeletons (it
cut touching hands/feet into fragments); G = forward fold with one knee raised at the right (the upright) and
the hands reaching in from it (the bar); J = low lunge, back knee and shin on the floor, toes curled up (the
hook); M closer, hands meeting at mid-height; P/R fist on the hip with the elbow out (bigger bowl, no fingers on
the skull); N hands grip the post below its tip; no crack mark on the gravestone.

## Skeleton review round 2 (on p4r2-skel)
HIGH: O Q (both: heart shape; A: seated pelvises float), S (both: feet pointing backwards), G (A: reads as a
seated knee hug). MEDIUM: seated pelvises floating (C D E G L), B P R (hip hand missing, a hand behind the back),
A (legs parallel), J (foot straight up off a flat shin, λ), K (off balance), U (front-view skull turned 90°),
Z (slab floats, plank coffin), E F N (props), H (short linking arms).
Finished per A: I L T Y. Per B: H I T V W Y.
Skeleton fixes after round 2 (renders p4r3-skel): every seated pelvis rests on the baseline (C D E G L O Q V W);
S's feet point forward; B/P/R hip hand points down onto the hip, the hanging arm a little forward; A legs splayed;
K's standing foot flat; U lying figure in side view (skull profile, face up); O/Q skulls apart.

## Skeleton review round 3 (on p4r3-skel)
HIGH: C (A: straight upright back = L), D (both: no bowl, stone taller, gap at the top), G (both), O Q (both:
heart top, knee zigzag, arms in the counter). MEDIUM: A, B, J, N, S (angular), U (short), Z.
Finished per A: H I K M R T Y. Per B: I L T X Y.
Skeleton fixes after round 3 (renders p4r4-skel):
- `skeleton(curve=)`: the spine can bow toward the back (quadratic curve); the ribcage follows the upper part
  of the curve, the lumbar vertebrae the rest; side-view ribcage bulges toward the facing side.
- C: seated forward fold with a rounded back, arms hanging forward. G: the same with one knee drawn up at the
  right and a hand on it pointing in. D: hunched, hugging its knees, forehead on a lower gravestone (round back =
  bowl). O: two rounded forward folds facing each other, skulls bowed in at the top, soles meeting at the bottom
  (a C and a mirrored C); Q: the right one props itself on an arm reaching out to the bottom right.
- U: lying on its back on a stone tomb, so the raised arms and legs reach cap height.

## Skeleton review round 4 (on p4r4-skel)
HIGH (A): G (closed knee-hug triangle, reads a/d/C), O (arms make a V inside, gap at the top: M/W/ω).
MEDIUM: side-view anatomy (striped "sausage" ribcage, bead spine, ball pelvis; feet as bare knobs on U V W K;
J's foot straight up off a flat shin), A (hand clump crossbar), B P (small akimbo loop), C (L-like), E F N Z
(props), Q, S (zigzag), U.
Finished per A: H I L M T X Y. Per B: I L M R T X Y.
Skeleton fixes after round 4 (renders p4r5-skel): side-view ribcage rebuilt -- the thoracic spine drawn
through it, five separate ribs curving forward and down, a sternum joining their ends; hands a little smaller
(less clumping); feet set across raised shins (U V W) and J's back foot flat (sole up); C knees slightly up (a
rounder bottom); G = C plus a forearm raised upright at the right (the spur); O/Q skulls touching, arms hanging
outside by the hips, backs bowed more (curve 17).

## Skeleton review round 5 (on p4r5-skel)
HIGH (A): G (a copy of C with a hand at the chin). MEDIUM: B P (small triangle bowls), C (arm across the
opening), D (cluttered bowl), E F N Z (props / gallows / floating slab), J (no hook), O Q (triangle with a flat
base; Q's tail too small), S (zigzag), U (ribs on the wrong side of the spine for lying on its back); B: front
pelvis holes read as a second face.
Finished per A: H I L M T X Y. Per B: I K M R T V W X Y.
Skeleton fixes after round 5 (renders p4r6-skel): lying side-view figures get the chest facing up; smaller
pelvis holes; G = knee drawn up at the right with the forearm level, pointing in (bar), upper right open; O/Q
backs upright at the sides, skulls bowed in (rounder ring); J's back foot lifted behind (the hook curls up);
bigger akimbo loops for B P R.

## Skeleton review round 6 (on p4r6-skel)
HIGH (A): G (still the C pose). MEDIUM: hands as dark spiky tufts / knots (both, many letters), E F (Γ gallows
prop), N (props, hidden arm), O Q (gap at the top, arch, tangled torsos), J (V hook, missing thigh), S (zigzag),
Z (prop diagonal, floating slab). Finished per A: I T X Y. Per B: I Y.
Skeleton fixes after round 6 (renders p4r7-skel): hand bones drawn with a thin outline (stay ivory, no dark
tufts/knots); F = standing side-on with both arms straight out forward at shoulder and waist height (no prop;
old version behind `--skel-f-post`); G = the C's forward fold mourning at a small wooden grave cross in the
opening (the cross arm = the G's bar); O/Q skulls touching.

## Skeleton review round 7 (on p4r7-skel)
HIGH (B): O Q (long horizontal "camel" necks). MEDIUM: C (arm closes the opening), D (bowl short, counter
cluttered), G (C + a cross), J (V/check-mark hook, leg lengths), N (hand glued to the skull), O Q (A), S, U (A),
Z (props, floating slab, plank coffin).
Finished per A: H I L M T Y. Per B: F H I L T V Y.
Skeleton fixes after round 7 (renders p4r8-skel): O/Q necks short (neck bases moved in under the skulls);
C arms hang in front of the hips (open mouth); D gravestone lower; N arms visible, hands on the post below the
skull; Z coffin is a real tapered coffin, the lower skeleton moved clear of its foot.

## Skeleton review round 8 (on p4r8-skel) -- last skeleton round (8-round cap)
HIGH (both): O Q (straight leaning torsos over flat legs make a triangle; Q's tail arm too long). MEDIUM: B
(triangle bowls), C (short top, arms in the opening), D (gravestone stem, limbs in the bowl), E (gallows),
G (the bar is a small prop cross), J (check-mark hook), N (B: spikes), S (B: zigzag), U (A: skull bent back),
Z (coffin diagonal, floating slab).
Finished per A: F H I K V W X Y. Per B: H I L T W X Y.

# Phase 4d skeleton final status
Final renders: renders/p4r8-skel-{1,2}.png, renders/p4r8-skel.png. Stopped at the 8-round cap. HIGHs by round:
r1 C G J, r2 G O Q S, r3 C D G O Q, r4 G O, r5 G, r6 G, r7 O Q (camel necks), r8 O Q (triangle).
Best letters (both reviewers): H I T X Y W V L K F M R.
Open: O/Q need a genuinely round build (next idea: two figures with strongly curved backs AND bent knees
pulled in, or one figure in a forward roll / curled on its side); C/D/G share one seated hunch (G's bar is a
prop cross); B/P/R angular akimbo bowls; E's gallows-like post; Z's floating slab; S zigzag; J check-mark hook.

# Phase 4 overall (end of this pass)
fox+cat: renders/p4r8-{fox,cat}.png; puppy: renders/p4r8-dog.png; devil: renders/p4r8-devil.png; skeleton:
renders/p4r8-skel.png. All five stopped at the 8-round cap; none met the "two clean rounds" stop rule. Code
backup of the final state: renders/backup/rig-p4-final.py.
renders/p4final-{fox,cat,dog}*.png: fox, cat and puppy re-rendered with the final code (adds despike and the
later shared fixes; no pose changes) -- not separately reviewed.

# Phase 5 (2026-12-21): devil redesign (humanoid imp), skeleton weak letters, puppy B P R / C G O Q / E F, small fox+cat items
Backup before this phase: renders/backup/rig-p4-final.py (Phase 4 final, untouched). Tags p5rN-<creature>.

## Phase 5a: devil redesign -- plan
User complaint: "the devil and skeleton seem to have animals added in just with different color schemes lol". The old
quadruped devil stays behind `--devil-quad`. New rig `Imp` (own class, not the animal builders, not the skeleton
poses): a chibi imp, about three heads tall: big head in 3/4 or front view (horns, pointed ears, black hair with a
widow's peak, yellow eyes under slanted brows, grin with one fang), pot belly, thin arms with real hands, goat legs in
dark fur with hooves, spade tail, small bat wings. Letter ideas come from tail, wings and pitchfork:
A leaning on its fork, forearm = bar; B wing + tail loop; C sneaking hunch, tail along the floor; D hanging off a
planted fork; E/F javelin throw (fork = top bar, aiming arm = middle, tail = bottom); G the C with the tail tip curling
in; H tug of war over a fork; I smug, arms crossed; J tail hook; K fork thrust + lunge; L tail along the floor; M big
arched wings; N two imps passing a fork (slanted); O imp + own tail as a ring; P/R tail curled up over the back;
S crouch + tail; T fork carried across the shoulders; U tail out and up; V leaning back from its fork; W two of those
crossing forks; X body and fork crossing; Y wings raised; Z limbo under its own fork.

Built (renders p5r1-devil): rig `Imp` in rig.py (`iletter`, `IMP_LETTERS`, `fork()`, `draw_imp()`), all 26 letters from the plan
above. Drawing: every part has its own fill and a fine inner outline left open at its root (shoulder, hip); the union
carries the heavy outline; hands that hold a fork are overlays (`grips()`) drawn after it. Reviewers get a shuffled
sheet first (blind reading), then the ordered sheets.

## Devil P5 review round 1 (on p5r1-devil)
Both read 26 of 26 blind; "not a recoloured fox or cat", heights even. HIGH (B): O Q (right horn cut to a stub = broken
boolean union). MEDIUM: C G (arms fill the counter), H (fork head in the other's belly), S (seat unsupported, ~J), B
(angular wing, A), Q (fork held by nobody), A (no apex), X (lower arm missing, back kink). Finished: A: A E F J M Y;
B: E F J M Z.
Fixes (renders p5r2-devil): `draw_imp` draws the heavy outline as a stroke behind the parts, no union of the figure
(no lost horn tips / steps in the tail); hands on a handle: arm kind "hold" + `Regrip` (the same figure redrawn,
clipped to its fists), no wrist seams; ragged fur edge at the thighs; lighter hooves; thicker arms and tail;
moods grin / smirk / strain. C G S: one arm up, a finger to the lips; H: two imps holding out a contract scroll (a
deal with the devil); Q: a hand holds the fork; A: fork handle beside the horns; B: rounder wing; T: fork behind the horns.

## Devil P5 review round 2 (on p5r2-devil)
No HIGH, both 26/26 blind. MEDIUM: O Q (both: tail root a square corner outside the hip), W (both: crossed forks = X), C (both:
hand at the mouth clutters), B only: D (notch ~B), G, K (hose leg), Z (diagonal breaks at the hip). Finished A: B E F H I J
M P R S T U X Y; B: A E F H I J P R T Y.
Fixes (renders p5r3-devil): tails start inside the hip; one reaching arm on C G S; D tail continues the back's arc;
W forks meet at their heads without crossing; V W lean further; Z legs in line with the torso, tail from the heels; K knee
and slope; Q only the fork arm, O arm along the chin; thumb on fists, shorter blunter fingers, sharper horn tips, fur
fringe over the hooves; no halo where an imp only passes over a prop.

## Devil P5 review round 3 (on p5r3-devil)
No HIGH, both 26/26 blind. MEDIUM: W (both: fork heads clump, halo cuts one shaft), B only: G (counter crowded), S (tail from the
hoof, sits on nothing). Finished A: A D E F H I J K L O P Q R T U Y Z; B: F H J K L P Q R T U X Y Z.
Fixes (renders p5r4-devil): no halo at all on imps (figures never overlap); W forks shorter, a lower middle peak; G arm
resting on the thigh, level tail bar; S redesigned: walking off left but looking and pointing back right (chest out left,
rump right, tail round to the front); V W small tail up behind the back; horns grow out of the hair; second hand on I;
fur tufts on the legs; wider fangs; three clear claws on open hands; M longer legs; N shorter fork; tails on N T.

## Devil P5 review round 4 (on p5r4-devil)
No HIGH, both 26/26 blind (unsure C S). MEDIUM (both): C (arm at mid-height = E), S (twisted, ~J). B only: E L (tail grows from
the ankles), G (no neck), W (fork heads tangle). Finished A: B D E F H I J L Q T U Y; B: A F H I J P R T U V Y Z.
Fixes (renders p5r5-devil): C arm raised beside the face; G head back over the chest; E tail loops visibly from the rump, L
mirrored (faces left, tail leaves behind); S = front view, hip-shot (shoulders left, hips right, pointing right, tail round
to the left); W redesigned: two with their backs turned, leaning apart, tails rising to meet in the middle (no forks); V second
hand on the fork; fur hem on front views; far ear shows; belly patch inside the outline; hand-on-belly pose varied.

## Devil P5 review round 5 (on p5r5-devil)
No HIGH, both 26/26 blind. MEDIUM: D (both: hangs in mid-air, crowded counter), A only: V (two arms bridge it), B only: B J L P
(hand on the hip lands on the groin). Finished A: A E F H I K Q R T U X Y Z; B: A H I Q R T X Y Z.
Fixes (renders p5r6-devil): hip hands at the side of the waist, elbow back; D hooves on the ground, the fork planted in a
little mound (`mound()`), tail tip closing the bowl; V hands low near the point, smaller tail; M fur waistline; hooves flat
on the ground; O grip nearer the tail tip; N fork end clear of the ear; flat hand on E F; cleaner fist lines.

## Devil P5 review round 6 (on p5r6-devil)
No HIGH, both 26/26 blind. MEDIUM: C (both: raised arm still reads as an E bar), A only: W (two upright tails with narrow round
tips side by side look phallic). Finished A: H I J K L O P Q R T Z; B: F H I K R T Y.
Fixes (renders p5r7-devil): spades always clearly broader than the tail, back-swept barbs, tails taper more; W tails cross at the
top, tips apart; C no raised arm, head craning forward; arms hanging at the side on L U W, one arm on V; M wings narrower;
N longer fork; A fork top clear of the horn; lighter hooves; Regrip only where the fork is in front (no wrist seam).

## Devil P5 review round 7 (on p5r7-devil)
No HIGH, both 26/26 blind. MEDIUM: C (both: arm and knees in the counter, tail too flat), P (both: arm melts into the torso),
B only: W (arm slivers, tips merge). Finished A: E F H I J L M O R T U Y Z; B: A E F H I J L O R T U Z.
Fixes (renders p5r8-devil): C straighter legs, arm held back, tail end curling up; P raised fist; W hand on hip, tails cross
lower with the spades apart; side-view belly blended into the torso; larger N fork head; B D spades clear of the hooves;
fur a little lighter, no seam across the thighs.

## Devil P5 review round 8 (on p5r8-devil) -- last devil round (8-round cap)
No HIGH (rounds 2-8 had none), both 26/26 blind. MEDIUM: C (both: head hangs off a stump, no neck), A only: S (no upper bowl), B
only: V (belly sliver), X (hooves tipped up). Finished A: A B E F H I K N O T W Z; B: G H I J L O P Q R T U Y Z.
Set level (both, every round): its own creature, not a recoloured animal; heights even; M the heaviest (wings).
Fixes after round 8, NOT reviewed (renders p5final-devil): C neck, V second hand and no belly patch, X near hoof planted, S arm
raised, thigh seam removed.

# Phase 5a devil final status
renders/p5final-devil{,-1,-2}.png. Backup: renders/backup/rig-p5-devil.py. Old four-legged devil: `rig.py devil ... --devil-quad`.
Open (LOW): most side poses show one arm; the same three-quarter head everywhere; tail thickness varies; feet merge into one
dark slab at small size.

## Phase 5b: skeleton weak letters -- plan
P4 versions stay behind `--skel-p4`. O: two skeletons in a ring dance, backs bowed out, hands joined overhead, feet together
(danse macabre); Q: the right one kicks a leg out. C G: one figure arched right back from its hips on the ground, arms overhead
(G: shins folded up, feet pointing in = the bar). D: hanging back off a full-height gravestone. B P R: carrying round funeral
wreaths (P one, R one + a stride, B two). J: kneeling upright, shins and toes the hook. S: deep crouch with the pelvis right of
the shoulders (a curve, not a zigzag). E: a reaper's scythe instead of the post and rail. Z: the scythe as diagonal and top bar,
its reaper lying along the ground holding it. L U V W scaled/raised to the common cap height (top about y 33).

Built (renders p5r1-skel): as planned; new props `wreath()`, `scythe()`, `skel_k()` for scaling; a common cap height.

## Skeleton P5 review round 1 (on p5r1-skel)
Blind: both 26/26 (weak: C G M S U). HIGH: U (both: skull on the wrong way round), G (B: = C, no bar, snapped hip), Z (B: chest up, skull
face down). MEDIUM: C (both: chest left, legs right = twisted), S (both: feet backwards), M (both: = H), A only: G Z; B only: N V W
(feet backwards, long V/W torso). Finished A: A E F H I K P R T V W X Y; B: E F H I L T. "Own creature": yes, both.
Out of scope by the brief ("keep H I K L M N T V W X Y"): M ~ H, N V W feet -- noted, not changed.
Fixes (renders p5r2-skel): U and Z lying figures face up; C a seated stretch (chest and legs both right, back bowed, arms up
and over); G the same with a raven settled on its toes looking in (`raven()`, the bar); S on its knees, shins trailing left; J pointed
toes; D L a slab `tombstone()` on an earth mound instead of the bollard; closed "fist" hands on held things; wreaths clear of the
face; side view: real hip bone, full tooth row; ground shadows on all letters.

## Skeleton P5 review round 2 (on p5r2-skel)
Blind: both 26/26. No HIGH. MEDIUM: G (both: crow outside the opening, legs not touching), S (both: zigzag, about to fall), A only:
M (= H), B only: V W (torso twice as long as the others). Finished A: E F H I K P Q R T U X Y Z; B: B E F I K O P R T X Y.
Fixes (renders p5r3-skel): raven moved in so its body is the bar, claws on the toes; S sitting back over its heels, knees on the
ground; V W redrawn larger with a normal torso (`_vsit`), feet flexed up, soles meeting; far arm and leg a shade darker in side
view; dark chest behind the ribs; plain symmetrical gravestone; seated figures down on the ground; thinner U slab; Q straight kick.
M left as it is (brief).

## Skeleton P5 review round 3 (on p5r3-skel)
Blind: both 26/26. No HIGH. MEDIUM: S (both: no upper curve), A (both: joined hands a starburst), M (B: = H; kept by the brief), T (B:
stubby upper arms; kept), X Y (B: 15% over the cap height). Finished A: B C D E F I J P R T U V W X Y; B: B F H I J P R U Z.
Fixes (renders p5r4-skel): S arm thrown up and over the skull; A closed clasp; X Y hands down near the cap height; O rounder top;
Q the kick starts at the knee; raven smaller; E far arm behind the ribs; L fist on the thigh; V W lower.

## Skeleton P5 review round 4 (on p5r4-skel)
Blind: both 26/26. No HIGH. MEDIUM: G (both: raven hovers), M (both: = H), T (both: stubby upper arms), B only: D O Q W (side-view
hip bone not mirrored on left-facing figures -- a bug in the new hip shape; A noted it as LOW). Finished A: A B F I K L P R V Z;
B: A B F I J L P R S U.
Fixes (renders p5r5-skel): hip bone mirrored; raven's claws on the toes; E second arm reaches with the first; C shins raised; S spine
smoother; V W a little smaller; X Y longer upper arms; shorter U slab.
H M N T stay as the brief asks. Suggested versions (`--skel-alt`): renders/p5alt-skel-HMNT.png (M a deep V with a clasp at knee
height, T full upper arms, H a clasp, N fists on the post and feet the right way round).

## Skeleton P5 review round 5 (on p5r5-skel + the alternates)
Blind: both 26/26. No HIGH. No MEDIUM on any letter in scope; MEDIUM only on kept letters: M T (A), N T (B). Both prefer all four
alternates (H M N T); with them nothing is above LOW.
Fixes (renders p5r6-skel, and p5r6-skel-alt = the same set with `--skel-alt`): neck joined in C G, hip bone over the last vertebra,
J flatter toes, D rounder back, V W hands on the knees, darker wreaths, finer raven claws. Round 6 reviews the -alt sheet.

## Skeleton P5 review round 6 (on p5r6-skel-alt)
Blind: both 26/26. No HIGH, no MEDIUM. All LOW or finished. Stop rule met (rounds 5 and 6 clean on every letter in scope).

# Phase 5b skeleton final status
renders/p5final-skel{,-1,-2}.png (H M N T as in Phase 4, as the brief asks) and renders/p5final-skel-alt{,-1,-2}.png (the same with the
four suggested versions, `--skel-alt`; both round-5 reviewers preferred all four). Backup: renders/backup/rig-p5-skel.py.
Phase 4 letters: `--skel-p4`. Open (LOW): K's arm and leg start far apart; S angular below; hip bone hole looks like an eye;
fingers and side-view ribs clog at small size; green wreaths a bit Christmassy; V W U a touch short.

## Phase 5c: puppy -- plan
P4 versions stay behind `--dog-p4`. B P R: small big-headed puppies sitting upright facing the fence post (the D's pose, small: chest,
legs and paws show, round back = the bowl): two on a bench / on the ground (B), one on the bench (P), plus the dog ramp (R).
E F: "sit pretty": the puppy itself is the stem, begging, its stick held out in its mouth = top bar, forepaws = middle bar (E: sitting,
hind feet and a bone on the floor = bottom bar; F: up on its hind legs). No posts (they read as gallows). C G O Q: the curl on the
bed kept, but a shorter, chunkier body, shorter neck, legs showing.

## Puppy P5 review round 1 (on p5r1-dog: new B P R E F, chunkier C G O Q)
Blind: both 26/26. HIGH (B only): S (eel body, no forelegs). MEDIUM (both): B (upper pup sits on the lower's skull), E (legless skirt,
stick behind the nose), N (flipper rear), X (pinched necks); A only: D F S; B only: C G O Q (no paws), I T (no bib, thread legs).
Finished A: A H J K P R U V W; B: H J K P R U V Y. Set level: a dog, but a smooth hound -- thin cat-like tail, cap-like ears; many poses
shared with the cat, so "recoloured" could come back.
Fixes (renders p5r2-dog), set-wide for the puppy (`PUP5`): ear = a flap attached below the crown, no second arc on sleeping heads;
shorter muzzle; plumed retriever tail; cream muzzle also when asleep; bib and bigger paws in front view. Letters: B pups clear
of each other; E F thigh and hind feet, stick held in the mouth (`Lip`: the upper lip drawn again over it; also T); C G O Q forelegs
under the chin, bed clear of the head; D rounder back; N haunch; S forelegs under the chin; X thicker necks.

## Puppy P5 review round 2 (on p5r2-dog)
Blind: both 26/26 (G M hesitant). No HIGH. MEDIUM (both): B (humped blobs), F (column on stubs), M (tails make a W), S (slug, sharp fold),
X (floating head, docked tails); A only: Z (ramp scrap); B only: D P R (hump / notch), E (kneels like a person), G (thin hook).
Finished A: A E H I J K L U; B: H I J K L U W. Reads as a dog; proportions a bit adult; bodies shared with the cat's poses.
Fixes (renders p5r3-dog): `round_sitter()` -- one smooth back, both forelegs, chest and hind foot showing -- for B D P R (no halo
cutting the bench); a real forepaw under the chin on C G O Q; G thicker tail hook, bed trimmed away from it; E F thigh, bent hock, longer
hind feet; S rounder fold, foreleg and hind paw; X normal tails, neck clear; M tails curled low; N curved tail; T stick under
the nose; Z ramp ends behind the pup; heads and paws bigger (1.15 / 1.12), slimmer tail root.

## Puppy P5 review round 3 (on p5r3-dog)
Blind: A 26/26, B 25/26 (M read as W). No HIGH. MEDIUM (both): F (fused hind legs), G (~C, weak bar); B only: D (dome, no haunch or
tail), M (= W), V W (kangaroo tail), X (detached heads). Finished A: H I J K L P Q R U V W; B: A H I O Q U.
Fixes (renders p5r4-dog): F two separate hind legs with hocks; G tail comes in level as the bar, bed only inside; haunch line and tail on
the round sitters; M heads higher, tails low behind; V W slimmer tail from the rump; X heads upright on thick necks; ear breaks the
back of the head; no toe ticks on Z; T lip patch smaller. Geometry: the puppy's `U()` and `fillet()` now check their result (skia had
dropped J's chest) and retry; fox and cat output verified byte-identical to rig-p4-final.py.

## Puppy P5 review round 4 (on p5r4-dog)
Blind: both 26/26. No HIGH. MEDIUM (both): G (bed only a blue shard inside), X (left head detached); A only: E (haunch), S (black wedge);
B only: N (flipper hind end), Z (sleeper's muzzle looks like an open jaw). Finished A: A F H I J K O P Q R T U V; B: D F H I J K L P R T U.
Fixes (renders p5r5-dog): G and Q bed rim shows outside the back; X heads further apart, thick necks; E one round haunch line; S
foreleg up under the chin; N separate far hind leg; Z chin on the forelegs; M noses just touching; Y wider stump; V W slimmer tail.

## Puppy P5 review round 5 (on p5r5-dog)
Blind: both 26/26. No HIGH. MEDIUM (both): S (eel body, no shoulder), X (notched nape); A only: B (shelf and heads fuse), D (sliver of a
counter); B only: E (kneels, skirt), M (ball rumps). Finished A: H I J K L P R T U V Z; B: H I P R U.
Fixes (renders p5r6-dog): E round haunch with a thigh line and one hind foot; S shoulder line, thicker waist; X filled nape; M smaller
rumps, tails from the croup; B clear gap under the shelf; D post further from the pup; sleeping muzzle as when awake; longer
foreleg under the chin; O tail stops at the chin; blunter tail tips.

## Puppy P5 review round 6 (on p5r6-dog)
Blind: A 26/26, B 25/26 (M or W). No HIGH. MEDIUM (both): E (legless lump), M (W-like), X (muzzles melt into the arms); A only: D (gap
to the post = n); B only: N (seal rear), Q (forepaw reads as an ear). Finished A: H I J K L O P Q R U V Y; B: H I J K L P R T U Y.
Fixes (renders p5r7-dog): E rump on the floor, thigh up to the knee, shin back to the hock, foot flat; X muzzle edge drawn, slimmer
raised foreleg, bent hind knees; M heads higher, short thigh line; D tail along the floor to the post; N bent hind legs, tucked
belly; Q without the foreleg.

## Puppy P5 review round 7 (on p5r7-dog)
Blind: A 26/26, B 24/26 (M/X swapped). HIGH (B): X (bodies break down, no crossing). MEDIUM: M (both), X (A), A only: N; B only: B C D.
Finished A: H I J K L P Q R S U V; B: H I J L Q T U V W Y.
Fixes (renders p5r8-dog): X new pose `flopped()` -- on its back on the rug seen from above, legs to all four corners (the boxing X:
`--dog-x-box`); back to better-scored earlier versions: D and M as in round 4, N as in round 5; C G O without the foreleg stub
(as Q, finished); C bed rim like G's; stick between the jaws (E F); bigger bone; B plumper pups.

## Puppy P5 review round 8 (on p5r8-dog) -- last puppy round (8-round cap)
Blind: A 26/26, B 25/26 (M read as W). No HIGH. MEDIUM (both): C G (no front legs on the curl), D (bear hump), F (legs unequal, "dog
suit"); A only: N (hind legs trail); B only: M (= W), O Q (same missing legs). Finished A: H I J K L P R T U Z; B: H I J K L P R T U X Y.
Set level: reads as its own puppy; E F N P R S T X the most puppy-specific; sides poses shared with fox/cat remain.
Fixes after round 8, NOT reviewed (renders p5final-dog): C G O Q a foreleg from the shoulder under the chin with the paw past it (the way S
has it); D slimmer shoulder; F equal hind legs with a bent hock.

# Phase 5c puppy final status
renders/p5final-dog{,-1,-2}.png. Backup: renders/backup/rig-p5-dog.py. Phase 4 letters: `--dog-p4`; boxing X: `--dog-x-box`.
Open: M can read as W (high rumps, low heads; same pose as fox/cat); N's trailing hind legs; B small pups; long tails.

## Phase 5d: fox + cat, small items
Changed: C and G (both animals): the stub paw replaced by a foreleg from the shoulder lying under the chin (`CF_FORE`), cat Z: a stout slanted
scratching post carries the shelf, no wall brackets. Fox Z already stands on its slanting tree: unchanged. Phase 4 versions: `--cf-p4`.
Every other fox and cat letter verified byte-identical to rig-p4-final.py.

## Fox + cat P5 review round 1 (old and new side by side, unlabelled; full sheets p5r1-{fox,cat})
Both prefer the new version on all five letters. New: fox C LOW, fox G MEDIUM (both: white tail tip cut straight, a Phase 4 fault), cat C
LOW, cat G LOW, cat Z finished (A) / LOW (B). No HIGH on either full sheet. MEDIUM on settled letters, noted and left alone: fox N S (A),
fox D M S (B), cat S (A), cat D S (B). Both suggest the new foreleg for O and Q too: tried, a hole opens in O and nothing shows in Q; dropped.
Fixes (renders p5r2-{fox,cat}): fox G white tip wraps the tail's own end, with its edge over the bend, slimmer tail; toe scribbles gone; cat
muzzle white kept inside the head; loose straw flecks removed.

## Fox + cat P5 review round 2 (on p5r2)
No HIGH. Cat C G Z LOW from both (second round without MEDIUM: cat done). Fox C G MEDIUM (both): nest shows only as lumps, G's tail tip
smudged against the bend; B also: haunch without a hind foot, thick tail root.
Fixes (renders p5r3-fox): the nest shifted out so an even rim shows, short straws lying in it; G's tail hook opened, tip clear of the bend.

## Fox P5 review rounds 3 and 4 (on p5r3-fox, p5r4-fox; C and G only)
r3: A LOW LOW; B MEDIUM MEDIUM (black paw flush under the chin = a jaw). Fixed: foreleg lower so orange shows between, straw ends on the nest.
r4: A LOW LOW; B MEDIUM MEDIUM (no hind foot, tail root as wide as the haunch, chin not touching the paw). The hind foot was tried and
rejected in Phase 4 ("a blob"). After r4: smaller chin gap, C's nest end hidden. Stopped here (small items only).

# Phase 5d fox + cat final status
renders/p5final-{fox,cat}{,-1,-2}.png. Changed: fox C G, cat C G Z. The other 24 fox and 23 cat letters are byte-identical to Phase 4.
Noted on settled letters, not changed: S (both, humped shoulder; fox S has a notch in the tail outline and a white fleck), D (bulge low), fox M
(blunt tails), fox N (hind feet), O Q (stub paw; the C/G foreleg was tried there and is worse).

# Phase 5 final check (one reviewer, all p5final sheets, enlarged)
No HIGH, no missing parts, holes or clipped edges. Letters changed after their last round: finished: dog C D Q, devil I T Y; LOW: fox C G, dog F G O,
devil C S X; MEDIUM: devil V (the second arm left a black wedge) -- back to one arm (as in rounds 4-8), re-rendered, not re-reviewed. Small leftovers: devil faint
dotted seam across the thighs in front views; prop slivers at dog G (bed) and dog X (mat). Recommends the skeleton alternates.
Code backup: renders/backup/rig-p5-final.py. Flags back to Phase 4: --devil-quad, --skel-p4, --dog-p4, --cf-p4 (all verified byte-identical
to rig-p4-final.py). `--skel-alt` = the suggested H M N T.

# After Phase 5: skeleton H M N T switched
The `--skel-alt` drawings of H M N T are now the default (all three reviewers who compared them preferred them);
`--skel-hmnt-p4` brings the old four back, `--skel-p4` the whole Phase 4 set. renders/p5final-skel* re-rendered
(identical to the reviewed p5final-skel-alt.png). Final devil V looked at by the parent: fine.

# Phase 6 (2026-12-27): M for fox/cat/puppy, digits, punctuation for all five creatures
Backup before this phase: renders/backup/rig-p6-start.py. Work copy: renders/p6_rig.py, built by renders/p6_merge.py from that backup plus
the blocks renders/p6_block*.py (edit the blocks, run renders/p6.sh or p6rev.py, then copy p6_rig.py over rig.py when it renders).
rig.py: `EXTRA[creature][char]` / `EXTRA_WIDTH` are laid over the letters by `letter_table()`. Flags: `--p5` = letters only as before,
`--m-bow` = the old bowing M. A flag is now "--" + a letter, so "-" and "--" are characters.

## Plan
M: cat -- two cats scratching a post each, back to back; puppy -- two sitting back to back on straight forelegs; fox -- the V fox between two
trees. Digits: fox/cat/puppy 2 5 6 9 0 sleepers seen from above, 1 on a post / stump / mat, 3 fox body + brush (cat, puppy: two sleepers), 4
low shelf on a post, 7 shelf on a slanting post, 8 two curled up. Devil: 0 tail ring, 1 gargoyle on a pillar, 2 creeping + tail, 3 sitting on its
coiled tail, 4 wing = slope and bar, 5 squat under the fork, 6 tail over its head, 7 limbo, 8 burning hoops, 9 tail to the nape. Skeleton: 0 ring
dance (narrow), 1 salute on a slab, 2 mirrored S, 3 acrobats, 4 mowing (scythe = slope + bar), 5 squat with a big bone, 6 9 wreath, 7 scythe, 8
arms and legs as two loops.

## Digits + M review round 1 (p6r1-<c>{,-blind}, two fresh reviewers A / B)
Blind: every glyph read, except devil 0 = D (both), devil 6 <-> G swapped (B). M: fox finished / LOW, puppy finished / LOW, cat finished / MEDIUM (hips merge).
HIGH: fox 3 5 (A) 0 (B); cat 5 (A); puppy 5 (both) 6 9 (B); devil 0 (both) 5 (A) 6 3 8 (B); skel 5 (A) 0 8 (B). Finished: 4 and 7 of fox, cat, puppy; skel 7 9.
Shared faults: head-down 5 = a headstand; 6 and 9 without forepaws = hose; 0 = a narrowed O (fox, skel); two-creature 3 and 8 small and dense.
Fixes for round 2: 5 with the head at the top, forelegs stretched out as the bar, on its bed; 6 9 forepaws + bed under the ring; 0 two foxes / two cats
without a bed, puppy about to catch its tail; 3 upper one with haunch and hind paw, fox as two foxes; 8 larger rings and faces, plain nest rim. Devil: 0 back
bowed, 1 bigger, 3 arms out, 5 fork from the stem + tail bowl, 6 closed tail bowl, 7 tail tucked, 8 two curled imps. Skeleton: 0 lounging in an iron hoop, 1 salute
in profile, 5 sickle blade as the bar, 8 two dancers back to back.

## Round 2 (p6r2-* digits + M, p6r2p-* punctuation round 1; two fresh reviewers A / B)
Before it: digits reworked as planned; 0 without beds, 3 fox = one fox + brush (two foxes read as B), skel 3 acrobats, devil 8 two curled imps. Punctuation
drawn (block4): dots = paw (devil glowing coal, skeleton skull; tried first: hooves -- trousers from the front, coffee beans from below); comma and curly quotes = heavy head +
tail (brush, yarn ball, tennis ball on a rope, horn, skull + rib; a vertebra tail was a smudge), opening ones turned half round; straight quotes and ! = brush,
feather, bone, horn; brackets = brushes, lying cats, rope toy, horns, backbones; bars = branches, sisal rods, bones, charred logs; & @ $ £ € ? = one strand in the
creature's material (branch, yarn, rope, chain, spine). No contact shadow under punctuation except #.
Blind: all read by both (B: devil 7 first as Y). Punctuation: no HIGH; MEDIUM devil - (em dash) = arrow (A), skel & tangled (B). HIGH: cat 3, puppy 3 (both: limbless tubes).
MEDIUM: fox 2 5 0, cat 5 M, puppy 2 5, devil 8 5 7, skel 8.
Fixes: 3 cat/puppy like the fox's (one body, folded hind leg, long tail); 5 no longer an S-bend: rump on top, the tail is stem + bar; fox 2 without the hind foot;
puppy 2 sits and looks back; cat M paws flat on the posts, clear of the chin; puppy 7 plain board; fox 0 without black paw blobs; devil 5 faces the other way (tail from
behind), 7 bar ends at the head, tail tucked, 8 one big imp: arms joined overhead + tail ring; em dash = taut chain; skel 8 a plie (arms ring, legs ring), & cut out at the
crossings, bullet = skull and crossbones; £ foot as its own piece (devil, skel).
Builder check (p6_builder_check.py): pose_font's loader and SVG reader take every new character of all five. Letters (p6_letters.py) byte-identical to
rig-p6-start.py, default (without the new M) and --p5, all five creatures.

## Round 3 (p6r3*, two fresh reviewers A / B)
Blind: all read by A; B read skel 8 as X. HIGH: skel 8 (B). MEDIUM: fox 0 2 5 (both), cat 0 (both), cat M and ( ) (B), puppy 2 stray white wedge (both), puppy 3 (B),
devil 8 (B: tail is a closed hoop). Punctuation otherwise finished / LOW.
Fixes: skel 8 stands in two iron hoops; fox 2 sits and looks back, fox 0 one curled fox closed by its brush, fox 5 thinner tail root; cat 0 wider opening, cat M tail
wrapped from the back, cat ( ) legs tucked; puppy 2 patch, 3 gap; devil 8 one root + spade, 7 without the tail; lighter iron in skel #.

## Round 4 (p6r4*, two fresh reviewers A / B)
Blind: all read; B's and A's doubts: fox 0 = C, devil 9 = Y / 4, devil 0 <-> O. No HIGH. Punctuation: all finished / LOW. MEDIUM: fox 0 (both) 2 (B); cat M (both) 0 2 3 (B); puppy 3 6 9
(both) 2 (B); devil 9 and 0/O (both) 8 (A); skel 3 (both).
Fixes: 2 (all) rounder shoulder, forepaws in front of the tail; 3 cat/puppy hind leg stretched out with a paw; 0 fox, puppy: tail runs in under the head, cat now also one cat and
its tail (the two-cat ring stayed tubes); cat M two slim forelegs apart; puppy 6 9 forelegs under the chin; devil 0 sits in a hanging loop of chain, 9 tail tip at the ear,
8 shorter arms; skel 3 heads closer.

## Round 5 (p6r5*, two fresh reviewers A / B)
Blind: every glyph of all ten sheets read. No HIGH. Punctuation: finished / LOW for the second round in a row -- group closed. MEDIUM: cat M stray ring under one chin (both),
3 cat/puppy hind foot a nub (both), 2 square shoulder (puppy both, cat and fox B), puppy 1 too broad (A) 5 tail (B), devil 1 wing = P (A), skel 1 saluting hand behind the skull (B).
Fixes for the last round: 2 drawn with one smooth neck-back line (_look_back) and a chest patch; 3 flat hind foot with toes; puppy 1 on a crate; devil 1 folded wing; skel 1 hand
in front of the brow; puppy 5 softer tail.

## Round 6 (p6r6*, digits + M only, two fresh reviewers A / B) -- the last round
Blind: every digit and M read by both. No HIGH. MEDIUM: 2 of fox and cat (both), puppy 2 (B): long neck; puppy and cat 3 (B): pointed hind foot; puppy 5 (B): thick tail.
Finished / LOW for both: everything else, M of all three included. Weak pair named by both: 0 / O of fox, cat, puppy (same curled pose; 0 is narrower and has no bed).
Changed after the round (looked at by me and in the final check only): 2 shorter neck, 3 blunter foot with toes, 5 thinner tail (puppy, fox).
A first _look_back for the 2 with the haunch under the shoulder looked like an "a": the forelegs must stand well inside the shoulder.
Skia left a notch in the 2's chest for some widths; changed by a few tenths. Look at the enlarged glyph after every change of numbers.
Item 4 (new poses for letters that fox, cat, puppy share) not started.

## Final check (one fresh reviewer, all 15 p6final sheets enlarged) and last touches
No glyph missing, clipped or unreadable; size, baseline, finish match the letters. Grades: 2 fox, puppy MEDIUM (tail comes out by the forepaws), cat LOW; 3 fox LOW, cat, puppy
MEDIUM (hind leg a wedge); 5 all three MEDIUM (rump above the head, no hind leg, even body). These stay open: the 6 rounds are used up.
Fixed from its fault list (looked at enlarged by me, NOT re-reviewed): slivers of bed rim round 6 8 9 (beds now only show inside the ring), tail remnants in the cat and puppy M,
white muzzle spill on cat and puppy 0, dark patch in the cat brackets, puppy 1 pedestal, fox and cat 7 slightly smaller (ears stood too high), gap of the ? in devil and skeleton.
Left: fox and cat 8 lower ear cut by the upper animal, skeleton bones have a heavier outline than its skulls and vertebrae, cat feathers look a bit like leaves.
Final renders: renders/p6final-<creature>-{letters,digits,punct}.png (p6final.sh). Backup: renders/backup/rig-p6-final.py.
Last run of p6final.sh: builder reads every new character, all approved letters byte-identical, - and -- work on their own.

# Phase 7 (2026-12-27): weak characters redrawn
rig.py is the single source again. The Phase 6 blocks (renders/p6_block*.py, p6_merge.py, p6_rig.py, p6.sh, p6rev.py) are RETIRED: do not run
them, they would overwrite this phase. Backup before it: renders/backup/rig-p7-start.py.
In rig.py: section "# Phase 7", `P7[creature][char]` over `EXTRA` over the letters; `P7_OK` lists the accepted ones (what is drawn by default),
`--p7` shows all drafts, `--p6` = everything as before this phase. Tools in renders/: p7v.sh (preview), repl.py (replace functions safely),
p7rev.py (review material, rev/), p7_same.py (every character against the start of the phase).

## Ideas tried first
0: a prop makes the ring (narrow), the animal is inside: puppy jumping through an agility hoop, cat stretching up in a scratching hoop, fox sitting in a hollow
trunk. 2: lying over the top of a slanting trunk / post, a log or board as the foot (fox, cat); puppy: the S's sleeper mirrored. 3: two loose curls one above the
other (fox, cat); puppy sitting begging with a bone (bone, forepaws, hind legs = three arms). 5: the C's sleeper mirrored as the bowl; bar and stem = a crooked
fallen branch (fox), its leash (puppy), a wand toy (cat). W: two sitting back to back leaning apart; middle peak = crossed tails (cat), the agility A-frame (puppy).
fox B: a tree trunk clear of the foxes. Devil 9 ring closed, no stride; 7 bar above the horns; D standing, the tail all round as the bowl. 8: the lower one in front.
Dropped before any review: fox 3 kit on its mother (reads J), cat 5 two cats with a hanging tail (reads J / T), cat 2 sitting on a wedge (reads Z).

## Round 1 (rev/r1, two fresh reviewers A / B)
Blind: all read except fox B (E / K, both) and doubts on puppy 3 (E). 0 and O told apart at once in all three. Better than the old one: 0 (all, both), 2 fox cat (both),
5 (all, both), W (both, cat finished), B (both), 8 fox (both), devil 7 9 D (both), 3 puppy (both); 3 fox cat split; puppy 2 split (A new, B old: S tube).
HIGH: puppy 2 (B), 3 fox cat (B). MEDIUM: curls without hind legs (3 5), cat 0 stretched, puppy 0 legs hidden, puppy W stray cleat, fox B, devil 7 arm over the face.
Fixes for round 2: one sleeper for all bowls (`_bowl`): haunch on the ground, hind leg forward, tail along under it (3 of fox and cat, 5 of all). 2 for all three: `_drape`,
a rounded back, head and forelegs low over the edge of a small perch / fork in the trunk (puppy: at the top of its ramp). Cat 0 chunkier, forepaws on the rim; puppy 0 with
fore and hind legs either side of the hoop; fox 0 smaller, on the rim. Puppy 3 waist pinched, legs stretched out; 5 leash with a hand loop and a collar; W plain blue boards.
Fox B: the curled pair of the 8, noses to the trunk (real counters; lying foxes stayed E). Devil 7 near arm behind the head.
The cat's 8 needs nothing: enlarged, its lower ear is whole (only the fox's was cut); it stays as it was.

## Round 2 (rev/r2, two fresh reviewers A / B)
Blind: every glyph and word read by both (doubts: puppy 3 slow, 2 a hint of Z). The new version preferred by BOTH in all 18 pairs. No HIGH on a new one.
MEDIUM: cat 0 (both: hind end), 3 fox cat (both: thin, alike, upper one cut off), 5 cat (both: strap = hung by the head), 3 puppy (both: narrow waist, person-like),
5 fox, 5 puppy, B, W puppy (A only). Finished / LOW: the rest.
Fixes for round 3 (drawn, looked at enlarged by me, NOT reviewed): `_bowl` thicker in the waist (bulk 1.04-1.08), hind leg on the tail without a gap (3, 5); 3 fox cat: the upper one's
tail hangs over the lower one's back, fox kit smaller than its mother; cat 5: the fleece strip ends in a tassel above the ear; cat 0: the sitting cat of the E, a paw on the
rim; puppy 0: only the right rim is redrawn under the dog (no clip seam); puppy 3: wider waist, clean chest patch, bone behind the lip; puppy W: broad blue / yellow
A-frame with a hinge, feet showing, width 156; puppy 2 plain board instead of the cleated ramp; fox B: the branch behind the trunk (no peg).

## Handover (2026-12-27; stopped before review round 3)
**State of rig.py.** Imports and draws for all five creatures (default, --p6, --p7). `P7_OK` is still EMPTY, so the default output is the Phase 6 version of everything;
the new drawings show with `--p7` only. Backups: backup/rig-p7-start.py (start of the phase), backup/rig-p7-handover.py (now).

| glyph | new idea | last grades of the new version (round 2, A / B; both preferred the new one in both rounds unless noted) | changed since |
|---|---|---|---|
| fox 0 | sitting in a hollow-wood ring | LOW / LOW | no |
| fox 2 | draped over a forked leaning trunk, a log as the foot | LOW / LOW | no |
| fox 3 | kit and mother asleep, two loose curls | MEDIUM / MEDIUM (thin, alike, upper one cut off); round 1: B preferred the old one | yes |
| fox 5 | crooked fallen branch = bar + stem, curled fox = bowl | MEDIUM / LOW | yes (thicker) |
| fox 8 | the old pair, lower one in front, ear whole | round 1: LOW / LOW | no |
| fox B | trunk + the curled pair of the 8 mirrored | MEDIUM / LOW | yes (peg gone) |
| cat 0 | sitting in a scratching hoop | MEDIUM / MEDIUM (older drawing: standing) | yes, redrawn |
| cat 2 | sprawled on the perch of a slanting post, board as the foot | LOW / LOW | no |
| cat 3 | two asleep, loose curls | MEDIUM / MEDIUM | yes |
| cat 5 | wand toy = bar + stem, curled cat = bowl | MEDIUM / MEDIUM (strap ended behind the head) | yes |
| cat W | back to back, tails crossed as the middle peak | round 1: finished / finished | no |
| cat 8 | nothing to do: the ear is whole when enlarged | - | stays Phase 6 |
| puppy 0 | jumping through an agility hoop | LOW / LOW | yes (seam) |
| puppy 2 | asleep at the top of its ramp | LOW / LOW (round 1 graded another drawing, the mirrored S: dropped) | yes (plain board) |
| puppy 3 | begging with a bone, legs stretched out | MEDIUM / MEDIUM (waist, person-like) | yes |
| puppy 5 | leash = bar + stem, curled puppy = bowl | MEDIUM / LOW | yes (thicker) |
| puppy W | back to back, blue A-frame as the peak | MEDIUM / LOW | yes |
| devil 7 | fork held level above the horns, body = slope | LOW / LOW | no |
| devil 9 | standing straight, tail ring closed at the hair | LOW / LOW | no |
| devil D | standing, the tail all the way round as the bowl | LOW / LOW | no |

**Next steps.**
1. Small things I saw enlarged in the new drawings: fox 5 a tiny bump on the back outline at the upper right (skia; nudge `bulk` or `rx` by a few hundredths); fox 3 and cat 3 a small
   sliver of page colour between the hanging tail and the lower one's back; fox 3 / 5 fine line round the black hind paw.
2. Review round 3 of 8: `p7rev.py 3 fox:035B cat:035 dog:0235W`, then two fresh reviewers with rev/BRIEF.md. Stop rule: no HIGH and no MEDIUM from both, two rounds in a row, or
   8 rounds. No round has met it yet. fox 2 8, cat 2 W, devil 7 9 D need one more clean look (put them all in the last round).
3. Accept: list the characters in `P7_OK` (this switches the default). An old version stays only if it wins twice; none has.
4. `p7_same.py`: "changed" must list exactly the accepted characters, "--p6 differs" must be empty. Then `p6_builder_check.py`.
5. Final renders p7final-<creature>-{letters,digits,punct}.png for all five (copy p6final.sh with the new name; it also calls p6_letters.py, which will rightly
   call B D W different: use p7_same.py instead). Final status in this log. Do not touch the files of the font threads.

**Learned.** A sitting animal is a vertical blob, never a bowl (3 and 5 built from sitters read J / T / 1); a loose curl on its side is a bowl. A curl needs a haunch on the ground
and a hind leg, else it is a "shrimp". Lying animals stacked by a stem read E; B needs open counters. A strap that ends behind a head looks like a hanging. `Lip` redraws an
animal inside a region: keep the region's edge off the outline (a seam shows) and make it cover everything it must (a too low edge flattened the puppy's head).
`U` of two shapes that share an exact end point lost a piece (leash loop): leave a small overlap or use two Props. `sitter` / `lier` are the approved anatomy: reuse them.

**Helper files (all under studies/renders/, which is GIT-IGNORED: copy the folder parts by hand).**
- p7v.sh FOX CAT DOG DEVIL SKEL: quick preview into z.png (Z = zoom, W = width, O = output, FL = flags, default --p7).
- repl.py < code: replaces / adds functions of the Phase 7 block in rig.py, refuses code that does not compile, saves atomically. ins.py: only adds.
- p7rev.py ROUND creature:CHARS ...: review material in rev/rROUND/ and the key in rev/rROUND-key.txt (about 2 minutes: run it in the background).
- rev/BRIEF.md: the reviewers' prompt. The Agent prompt is only "read BRIEF.md and do what it says; picture folder rev/rN/; scratch folder /tmp/revNa/; creature order ...".
- p7_same.py: every character one at a time against backup/rig-p7-start.py (about 3 minutes, background; result in p7_same.log).
- p6_builder_check.py + marks.txt: the font builder reads every digit and mark. p6final.sh: pattern for the final sheets.
- backup/rig-p7-start.py (needed by p7_same.py), backup/rig-p7-handover.py, backup/rig-p6-start.py (needed by p6_letters.py only); p6final-*.png = the look before this phase.
- RETIRED, never run: p6_merge.py, p6_block*.py, p6_rig.py, p6.sh, p6rev.py, pv.sh, rnd.sh.
Needs: ../../.venv (skia-pathops, fonttools), rsvg-convert, ImageMagick (`magick`).
**Byte-identical check at the handover.** p7_same.py passed in full once (all 67 characters of all five creatures, default and --p6) after the Phase 7 hooks went in, before the
drawings were edited further. The run after the last edits was stopped unfinished; a diff against rig-p7-start.py shows only added code (the P7 block, the lines in letter_table)
and the one SOLID line. p6_builder_check.py has not been run in this phase. Run both again on the server.

## Continued (2026-12-27)
rsvg-convert there is studies/rsvg_convert.py copied into .venv/bin; put .venv/bin first on PATH.

## Round 3 (rev/r3, fox 0 3 5 B, cat 0 3 5, puppy 0 2 3 5 W)
New preferred by both in 11 of 12; puppy 2 split (A the old one, narrowly: reads Z; B the new one). No HIGH on a new one. MEDIUM: all 3 and 5 (thin legless arch; the dark
wedge that closed the sliver in the 3 looked like a fill error), puppy 2 (Z), puppy 3 (weak 3, sits like a person), puppy W (blue frame reads A), puppy 0 (leans to e), fox B (doughnuts, B only).
Fixes: a new bowl animal `_bowl2` (plump, bowed over, haunch on the ground) for all 3 and 5; 3 = the small one on the big one's back (puppy too, the begging one with the bone
is dropped); puppy 2 on a bent plank that gives the 2 its curve; puppy W without a prop, the two tails cross; puppy 0 without seams.

## Round 4 (rev/r4, fox cat 3 5, puppy 0 2 3 5 W)
No HIGH. Puppy 0 2 W LOW / LOW. All 3 and 5 MEDIUM / MEDIUM ("legless commas"); B preferred the old 3 (fox, cat, puppy: narrowly) and the old cat 5, A the new ones.
Fixes: `_bowl2` with a hind leg stretched out and its foot up, forepaws under the chin, the tail under the leg (`under`: the legs hide its line). Fox B: the same pair against the trunk.

## Round 5 (rev/r5, all 18)
Both prefer the new version in all 18. No HIGH. MEDIUM: cat 5 (both: the shelf floats, gap at the ball); B only: 3 (all three), puppy 5 (collar), fox 8 (small holes), fox B ("13").
Fixes: cat 5 a sisal post under the shelf instead of the ball; one forepaw instead of two (dark clump gone); collar runs round the neck; fox 8 larger with bigger holes; fox B closer
to the trunk.

## Round 6 (rev/r6, all 18)
Both prefer the new version in all 18. No HIGH. MEDIUM: puppy 5 (both: the leash end and the loose collar), fox 8 (both: legless rings); A only: 3 (all three) and fox B ("sausage
bodies, one on the other's neck"). Rest LOW or finished (cat W finished by both).
Fixes: puppy 5 under an agility jump (striped pole, blue upright) instead of on a leash; fox 8 = the pair of the 3, each with its brush curled up to its chin (closed rings, legs show); 3: the
upper one further back, off the neck; forearm a little lower (no dark blot at the chin).

## Round 7 (rev/r7, all 18)
Both prefer the new version, except fox 8 (A the old one, slightly: the new one reads 3). No HIGH. MEDIUM: 3 (both, all three: crowded middle, the paw under the chin looks like a jaw,
ragged feet), cat 2 (both: Z), fox 8 (both: like the 3); fox B (A only), puppy 0 (B only: a foreleg jammed under the chin).
Fixes: `_bowl2` with one clean hind foot and the forepaw hanging down; the upper one of the 3 without the hanging tail; cat 2 on a curved sisal wave; fox 8 faces right with a thicker
brush up to its nose (not the shape of the 3); puppy 0 forelegs clear of the chin.

## Round 8 (rev/r8, all 18) -- the last round
No HIGH. Both prefer the new version in 17; fox 8 split (A the new one, B the old one). With round 7 that makes the old 8 preferred twice over the curled-brush drawing: that drawing is out.
MEDIUM: 3 of all three (both: shrimp-like bodies, pointed hind foot), fox B (both: "13", a black sliver), fox 8 (both: reads E), 5 of all three (B only). Rest LOW or finished.
Fixes: fox 8 back to the drawing of round 6 (wider rings, the lower fox in front; both had preferred it to the old one); hind foot drawn as a foot pointing up; one line instead of two
between leg and tail; fox B lower and tighter, no sliver.

## Last look at the glyphs changed after round 8 (rev/r9: fox 3 5 8 B, cat 3 5, puppy 3 5; one fresh reviewer)
Everything read right. New version better in all 8 pairs. All LOW, except fox 8 MEDIUM on both sides (rings without legs; a loose black spur at the right, new one slightly better). Nothing drawn since.

## Final status of Phase 7 (2026-12-27)
Accepted in P7_OK, so drawn by default (`--p6` = the versions before): fox 0 2 3 5 8 B, cat 0 2 3 5 W, puppy 0 2 3 5 W, devil 7 9 D. No old version was kept; the cat's 8 needed nothing.
**The stop rule was not met**: round 7 had no HIGH but MEDIUMs, round 8 too. After the fixes of round 8 one reviewer (not two) saw one MEDIUM, fox 8.
Final ideas: 0 = a ring (hollow wood, scratching hoop, agility hoop) with the animal in or through it. 2 = lying over the top of a support, tail hanging: forked trunk (fox), sisal wave (cat),
bent plank (puppy). 3 = `_bowl` twice, the small one on the big one's back. 5 = `_bowl` under a branch (fox), a shelf on a sisal post (cat), an agility jump (puppy). 8 fox = two
ring sleepers with wider holes. B fox = the pair of the 3 against a trunk. W = back to back, crossed tails (cat, puppy). Devil 7 pitchfork held level over the horns; 9 and D standing, the tail as the bowl.
Open (LOW unless said): fox 8 (MEDIUM, above); the 5s: the post or branch ends behind the head; fox B slight "13"; the 3s: a short stub of outline behind the lower ear (fox, cat), tail hardly
seen under the leg; puppy 0 like a slashed zero; bent support of puppy 2 / cat 2 is an odd object; puppy W very thick tails; devil 7 rubbery near arm; devil 9 D tail tip touches the horn, thick tail.
Checks on the final rig.py: p7_same.py passed (changed = exactly the accepted characters, "--p6 differs" empty for all five creatures); p6_builder_check.py passed (nothing missing, all read).
The builder check needs pyclipper, which requirements.txt does not list: 1.4.0 was installed in the server's project .venv only.
Fonts in fonts-poses/ and the sheets studies/poses-*.png are NOT rebuilt with these drawings. Final sheets: renders/p7final-*.png (p7final.sh). Code: backup/rig-p7-final.py.
**Learned.** A bowl animal reads as an animal once it has a haunch on the ground, one clear hind foot pointing up and a forepaw hanging free of the chin; without them "legless comma".
Two paws tucked under the chin make a dark clump; a paw parallel to the muzzle looks like a jaw. Closing a sliver with black looks like a fill error: move the parts instead.
An 8 made from the figures of the 3 is confused with it, mirrored it reads E: it needs closed rings. skia leaves small nicks in smooth backs: nudge one spline point by 0.3 and look.

# Phase 8 (2026-12-27): the three weakest before the release
- cat B: loaves on a shelf read as E (flat tops and bottoms, a gap at the right). Tried `_bowl` cats like the fox B (strong B,
  but shrimp-like) and the puppy's round_sitter (sloping backs read as R). Taken: `_hunched`, two sitting cats with
  one full round back each.
- puppy E: the bone in front of the feet read as a hyphen. Tried the bone tucked behind the foot (cluttered). Taken: `_slump`,
  a puppy's sloppy sit, its own legs as the bottom bar.
- fox 8: curled rings without legs. Tried folded forelegs (closed the counters) and `_bowl` pairs by a branch (read as 3).
  Taken: an old trunk with two hollows, a kit asleep above its mother; it goes with the 0.
All other characters of every creature are byte-identical (all five checked by hash). Read in words at 72 and 26 px.
