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
