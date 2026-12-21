# Simple line alphabet — progress log

Study: `studies/minimal.py` (single pen line, "alphabet but with cats" look, our own letters).
Render: `renders/simple/r.sh TAG [animal]` → `renders/simple/TAG-ANIMAL.png`.
Reference: the meme image the user shared (not in the repo)
(zoomed crops: `renders/simple/ref-*.png`). r0 source kept as `renders/simple/minimal-r0.py`.

## Reference measurements (taken from the zoomed crops)
- Pen ≈ 0.057 of the letter height → PEN 3.8 on a 66-unit cap.
- Eye dot diameter ≈ 1.5 pen; eye spacing ≈ 0.36–0.4 head width; eyes ~0.3–0.5 head width below the head line.
- Head width ≈ 0.45–0.55 cap height; ear height ≈ 0.33 head width, ear base ≈ 0.25–0.3 head width;
  outer ear edge ≈ perpendicular (continues the stem), inner edge slopes to a nearly flat top.
- The meme hangs many heads BELOW the letter (B C G J L O Q U: ears up into the letter, eyes under the
  baseline) and turns some sideways (V W Z). Ours put most heads on top or inside so the letters are our own.

## Round 0 → r1 (self-pass before the first review)
r0 problems seen: ears ~0.6 of head width (too big), eyes on strokes (I T L), stems ruler straight,
heads cramped (E middle box, K arm), arrows/barbs instead of ears on V X Y.
Rewrite: `head()` with clamped reference proportions and a soft dip; `handify()` bows every straight run
0.8–2% of its length plus low-frequency waver (no ruler lines); arcs at 6° steps (no facets); automatic
eye-clearance warning on stderr; `top_ear()` for ears standing on free arm ends (U V W X Y) with a
stub of head line so they read as ears, not arrow barbs.
Tried and rejected: sideways head on the L stem (zigzag), head under the I's foot (anchor ⚓),
ear at N's bottom vertex (squiggle), tilted heads on steep arms (V X Y: unreadable squiggle),
barb ears on arm tips (arrows).
Render: `renders/simple/r1-cat.png`.

## Round 1 review (2 independent reviewers on r1-cat.png)
Both agreed (high): U V W X Y "hook" ears are not a head (no continuous ear–dip–ear line; read as
arrow barbs/fletching); N broken (pennant flag at the bottom, slanted eyes); K cramped head with a
barb at the junction; S reads as 5 (flattened top); I reads as Y (stem from the dip); H and L copy
the meme's own placements; ~22 of 26 heads upright on top (same stamp on B D P R E J); the meme's
charm is heads at many angles. Medium: ear tips stick above the cap on top-head letters; F middle
arm cramped; G head floating in the bowl; I and T the same drawing; diagonals still ruler straight;
head widths inconsistent (T I M very wide → ears read as horns); W middle peak between the eyes;
Z ear + corner = crown. Disagreement: pen weight (A: about right, B: ~30% light) → +5% (4.0).

Prototypes (renders/simple/p.png variants via renders/simple/proto.py) taught:
- A head turned sideways along a straight stem reads as a zigzag "Σ" (L, I, H, U, K-stem): rejected.
- Heads tilted steeper than ~35° on straight arms read as scribbles (N, R leg, X/V arms): rejected.
- Sideways on a ROUND bowl works (D). P sideways looked like a fish tail: rejected.
- A stem top that bends over into a short level "roof" head over the counter reads well (H N U).
- An arm ending in a level or gently tilted head reads well (K, Y, X, L stem top).
- Upside-down head under a bar (ears down) is illegible. Hang-below kept for one letter (Z).
- Tremor (high-frequency wobble ~11-unit wavelength) looks shaky, not hand-drawn: removed.

Changes for r2: head line at y=49 so ear tips sit on the cap line; bow 1.2–2.4% + slight S on
every straight run; dip parameter (I flat, so the stem doesn't make a Y). Per letter: B eyes off
stem; C gentler tilt; D sideways head on the bowl; E middle-bar head (eyes in the lower box);
F head on the right part of the top bar; G bigger bar head, clear of the terminal; H left stem
bends into a roof head; I flat top; K arm ends in a level head; L stem top tips into a head
looking up-right; M soft dip; N right stem roof head; O Q ears at cap; P R bigger bowl, R straight
leg; S head on the upper terminal (top stays round); T head on the left half of the bar (stem from
its right ear); U left arm roof head; V the whole V is the face (arms run into the ears, head line
across the top); W the middle peak is a head; X upper-left arm ends in a head tilted up-left;
Y upper-right arm ends in a tilted head; Z hangs a head under the right part of the foot.
Render: renders/simple/r2-cat.png

## Round 2 review (2 independent reviewers on r2-cat.png)
Agreed: V's closed top (▽) reads as a fox face/shield; X and Y tilted heads read as lightning
bolts (one ear spike, one flag) with eyes outside the letter; E reads as "[" with a cat in it
(doubled blob where the left ear meets the stem); I still Y/goblet-like (stem splits the eyes);
N, H, G, J free head ends stop in a stub; S kink at the spine join + small ears; L tilted head
reads as a bird; ears all have a vertical outer edge → crown/horns (meme ears splay); T is the
meme's T mirrored, R/P the meme's bowl placement; Z the only descender; diagonals still too
straight; O Q G compass-perfect; A legs kink into vertical ears (meme: leg runs into the tip).
Rejected after measuring the reference by pixel scan: "pen 1.4× too heavy" — the meme's H stem
is ~4.5 px on a 68 px stem (6.6% of cap) vs ours 6.1%; eye dot 9.5% vs ours 9.4%; spacing
~18% of cap vs ours 17–20%. Pen kept at 4.0. Rejected: H/I/T "head on the crossbar / centred
over the bar" suggestions (each is the meme's own construction or splits the eyes again).

Changes for r3: ears splay (lean 2.6 units outward by default, per-ear `lean`: stems 0.5, A's
legs −2.5 so they run straight into the tips); ear height 0.34·w (8–11); `cheek` draws the side
of the face down from a free head end (no stubs: G H J N U V X Y Z); arcs wobble ±3% (no
compass circles); straight runs bow 1.6–3% plus ±1% S. Letters: E head on the right part of
the middle arm; I head on the right half of the top serif (stem from its left ear) — T keeps the
left half (natural placement for a T; noted as a possible meme echo); V, X, Y: an arm bends over
into a level roof head with a cheek, eyes inside the counter (open top); Z head on the left part
of the top bar (no descender, no crown: 28 units from the corner); S one smooth path, head more
level; L tilt reduced to −16° with matching ears; D head shrunk to ~45% of the bowl; G longer spur.
Render: renders/simple/r3-cat.png

## Round 3 review (2 independent reviewers on r3-cat.png)
Both: all 26 letters read correctly; proportions close (ear height, eye gap, head width ≈ meme).
Remaining: 23/26 heads upright on top (want hanging/sideways variety on letters the meme did NOT
treat that way); roof heads (H U N V X Y) end in a straight "cheek" that reads as a dangling stub;
X tangle (other arm under the ears), G = "C with a cat" (no bar), V/Y nearly closed; T = mirrored
meme T, P/R = meme's bowl-top; pen ~15–20% light — this time BOTH measured stem width vs stem
height in both images (meme 6.8%, ours 5.6–6%), matching my own scan (6.6%): accepted → PEN 4.5,
EYE 3.3. F step into the ear; S ear above cap; M "∩" (shallow V, no ear shape); W head small;
bars overshooting left of stems; long-line bows tilt the line ends (looked like hooks).
Rejected: "R head on the leg" and "R/Q sideways" (prototyped: flag/fish-tail, messy).

Changes for r4: hanging heads (ears up into the letter from a bottom stroke, eyes below the
baseline — the meme's main device) on E I S T Z, letters the meme hangs nothing from; sideways
heads on round bowls C (left, new) and D; G head on the top terminal plus a plain bar and spur;
X = its upper V is the face (one arm bends into the head, whose far end runs on as the other arm);
P back to top head (natural; R and P share it — accepted as the natural placement);
M deeper V between the eyes with real ear corners; W wider middle head; curled cheeks (curve in
under the ear) on free ends; bow profile sin² so straight runs leave their ends along the stroke
(no end hooks); bowls start at −60° so the ear flows into them (no ear-notch-bump); crossbars
start 1.5 units off the stem; eye radius jitter ±6%; pen 4.5.
Lesson (checklist): the eye-clearance check must use perpendicular distance and include the
bow — arms bowing 3% toward the eyes closed a 4-unit gap.
Render: renders/simple/r4-cat.png

## Round 4 review (2 independent reviewers on r4-cat.png)
Both: X's face closes the top (hourglass/goblet), V and Y too (▽, martini glass); the curled
cheeks read as inward hooks (worse than r3's straight cheeks); M as a whole-letter face reads as
bat/owl; E and F zig-zag where a bar runs on into an ear that leans back; G head far too big;
C/D sideways heads cut a deep scallop into the bowl, ears too big; R (and A) still the meme's.
B: pen/eyes/spacing/ear height all match the meme (measured on the H stem). A: pen 35% heavy —
rejected: it used a 95 px cap height; the meme's H stem is 68 px (my scan; r3's two reviewers and
r4-B agree on ~6–7%). Conflicting: A wants more hanging heads, B says five hanging heads repeat;
kept five-ish, made them one consistent size (w=30).
Prototype lessons: a crossbar head on A is clutter at text size (rejected); an arm that bends
OUTWARD into a level head ("a cat sitting on the arm") reads well and keeps V/X/Y open.

Changes for r5: no cheeks at all — a free head end stops at the ear's outer base, as in the
meme; ears rising out of a bar lean forward (FWD = −2) so the stroke never reverses (E F S V X Y
Z); `bulge` (head line follows a round bowl) and `size` (ear scale) — C and D sideways heads use
bulge and 0.85 ears; G smaller terminal head (lean 1.5); M: only the left peak is a head (stem
and diagonal run up into its ears); R: the leg lands on the left ear of a hanging head (no longer
the meme's bowl-top R); V and Y: the right arm bends outward into a head; X: the upper-left arm
bends outward (left) into a head; I serif symmetric, hanging head w=30.
Render: renders/simple/r5-cat.png

## Round 5 review (2 independent reviewers on r5-cat.png)
Both: free ears end like a check mark/arrowhead (the dip sank below the ear bases, so the outer
side looked a third as long as the inner); six identical hanging heads (E I R S T Z) sticking out
past the letters' right sides, eyes like a diaeresis; V/Y/X flag heads widen the letters and float
the eyes outside; C and D twins (sideways ears like thorns, stacked eyes like a colon); P still the
meme's P (and A close to the meme's A); pen too heavy (A: 1.45× — its numbers mixed crop scales;
B: 24%). Settled by measuring stroke FWHM (width at half darkness): meme H stem 4.35 px on a 68 px
stem = 6.4%; ours at PEN 4.5 = 6.8% → PEN 4.2 (6.4%), EYE 3.2.
Prototypes rejected again: a head along a steep arm (V) and sideways on a straight stem (I) are
still scribbles/zigzags with the current proportions; C upside-down on the lower curve (broken).

Changes for r6: dip 0.8 above ear bases set at 0.5 (head line nearly flat, as in the meme);
free ear ends run their outer side 2.5 below the line (FREE); hanging heads cut to D E S T, all
inside the letter's width (E: ears rise out of the middle of a full-length foot; D: the bowl comes
round into the head under the D); I: left half of the top serif is the head (stem from its right
ear) + foot serif; P: sideways head on the bowl (D no longer sideways); Z back to a head on the
left part of the top bar; R bowl-top head + straight leg (natural); K flatter, longer arm; A
narrower head; B bigger upper bowl; X arm reaches higher before the head (less λ).
Render: renders/simple/r6-cat.png

## Round 6 review (2 independent reviewers on r6-cat.png)
Pen settled: A measures 0.065 vs meme 0.065 (match); B 0.060 vs 0.067 (10% light) → PEN 4.2 kept.
Head width, ear height, eye size/spacing match in both.
B (high, verified by zooming our H crown next to the meme's): the line between the ears sags and
flows out of the ears with no corner; the meme's has a clear corner at each ear base and a flat or
slightly domed top. Both: R = meme's R (high/medium); V X Y heads perched outside like flags
(A: bring inside; B: rotate 20–40° to follow the arm); P's sideways ears oversized → beak/flag;
D/E hanging heads jammed into the corner; H/U/N loose ear end inside the counter (fourth round in a
row); M close to the meme's M; long straights still a little ruled; ears on rotated heads too big.
Prototype results: P head tilted 45° on the bowl's shoulder reads well; R leg running on into a
head at its foot reads; V/Y heads rotated ~30° along the arm keep them narrower; H and N head line
running on to the other stroke (no loose ear) reads; U upside-down at the bottom reads as a bat.

Changes for r7: crown domed (dip −0.7: corner at each ear base, as the meme); P tilted shoulder
head; R head at the leg's foot (no longer the meme's R); V Y X heads rotated ~30° along the arm;
H N head line runs on to the right stem / the diagonal; E foot head from the corner (stem lands on
the left ear, no stub); D head moved off the stem; C P G rotated-head ears 0.75–0.85 size.
Kept on purpose: M (left peak head — the natural place for an M head; the meme's M also uses it),
A (apex head — natural; both reviewers call it acceptable), U roof with a free ear (no better
option found: joined → O, hanging → meme's U, upside-down → bat).
Render: renders/simple/r7-cat.png

## Round 7 review (2 independent reviewers on r7-cat.png)
Both: joining the H and N head lines to the other stroke closes their tops (box / shield) —
rejected after one round; R's foot head reads as an arrow/fish; construction slips at joins:
"<" spurs where an arm runs into an ear, "Z"/lightning steps where a line runs on past an ear,
hooks from the 2.5 free-end run-on, jogs where bowls meet bars; M still the meme's M (left hump);
head widths vary ~2×; B: ears too spiky (height ≈ base, steeper than the meme's), A: eyes a little
wide. Pen now agreed to match (0.059–0.067 vs ours 0.056–0.063).
Verified by zoom: (1) an ear whose outer side leans OUTWARD while the line runs on past it in the
same direction makes an overhang → "Z" step (H right ear, Z, E, D, B); (2) the domed crown sat
above a bar that runs on → visible step; (3) arc radius wobble moved arc END points, so bowls did
not start where their bars ended (D top-left jog, B/P/R joins). Meme ears measured at 8×: ear
height ≈ base ≈ 0.27 of head width; eyes ≈ 0.4 head width below the crown.
Changes for r8: arc wobble fades to zero at the ends; ears 0.28·w tall, base 0.27·w; crown
dome −0.5 on bases at 0.3; eye depth 0.42·w (11–14); every ear where the stroke runs on
leans forward (no overhangs, no spurs: arms entering ears lean −3.5); FREE run-on 0 (ears end
at the line); H: a cat hanging upside down from the crossbar (ears below the bar, eyes above —
a device the meme never uses); N: hanging head under the left stem; M: head moved to the RIGHT
peak (the meme's is in the left hump); P: head on the bowl's top set in from the stem (left ear
no longer on the stem, unlike the meme's P); R: head tilted ~30° on the bowl's shoulder, straight
leg; U smaller roof head; V Y arms reach higher before tipping into the head.
Render: renders/simple/r8-cat.png

## Round 8 review (2 independent reviewers on r8-cat.png)
Both: H's upside-down cat reads as fangs/bat; R's tilted shoulder head reads as a bird/chick
(second round); eyes too small (0.085 of the letter height vs the meme's 0.09–0.12, both measured);
ear bases too narrow (meme ≈0.35 of head width); V/X/Y tip ears read as twigs/thorns (the −3.5
forward lean made the joining ear a needle); bottom-peek heads cramped into corners. A: no
letter copies the meme closely. B: P still the meme's P; five bottom peeks too many; T's foot head
makes T look like a serif I; letters ~20% wider than the meme's (H 0.84 vs 0.69 of its height).
Prototypes rejected: H sideways on the stem (zigzag again — third time, now a hard rule), T bar
end turned into a sideways head (eyes fall outside), P peeking up into its bowl (cramped).
Changes for r9: EYE 3.5 (0.106 of cap), eye spacing 0.42·w (12.5–14); ears 0.30·w tall (8.5–10),
base 0.34·w (9–11.5); H: cat under the right stem (stem lands on its right ear); E: head on the top
bar set in from the stem (no bottom peek); N: roof head again (B asked for the top-right notch);
R: P's set-in bowl-top head + straight leg (natural; the bird is gone); V X Y joining ear lean 0
(no needle), eyes 11 deep; C bulge −7; narrower H D U Z W.
Accepted as natural placements (flagged by some reviewers as close to the meme): A apex head,
P/R head on the bowl top (set in from the stem — the meme's left ear is the stem).
Render: renders/simple/r9-cat.png

## Round 9 review (2 independent reviewers on r9-cat.png; "high" now defined as misread /
## not a cat / construction error / near copy)
Pen, ear rise and eye spacing match (both measured). Verified construction errors: a stem landing
on an ear's outer base makes that ear invisible (the stem IS its outer edge) → one-eared heads on
T and D (D also a blob where the head end met the stem foot). Free head ends floating inside a
counter (H's hanging head, N's and U's roof) read as stray ticks — five rounds of this now: a
head's free end must point OUT of the letter or join a stroke. C's sideways ears at the chord ends
read as Ɛ/€. V and M are mirrors of the meme's V and M (B). V/X/Y heads stick above the cap.
Rejected: "L reads as [" (one reviewer, not seen by the other three rounds); "K copies the meme"
(checked at 5× zoom: the meme's K head is on the lower leg, ours on the upper arm); "ears 25%
taller" (A) vs "ears match" (B) — B's measurement agrees with mine (0.13).
Prototypes: upside-down heads at the V, M and Y vertices all read as FANGS (like r8's H) — hard
rule now: no upside-down heads. N with a kinked diagonal head: eyes no room. H crossbar head with
inset ears (standing on the bar, not against the stems) reads cleanly — the crossbar is the
natural place; the meme's ears are against the stems.
Changes for r10: H crossbar head with inset ears; T's stem foot runs into a short bar, then the
head (two real ears); D head ends 8 units from the stem; U: the left arm tips OUTWARD into a
tilted head (no free end inside); N roof shorter (further from the diagonal); C ears 0.65 size,
inset, bulged back; V X Y heads lowered under the cap; crown drawn with 12 steps.
Kept: M (right peak), V (tilted, on the right; the meme's V head is sideways along the left arm).
Render: renders/simple/r10-cat.png

## Round 10 review (2 independent reviewers on r10-cat.png)
Both (high): H, P, R heads sit where the meme puts them (crossbar; bowl top) — no longer
accepting "natural placement" for three letters at once; L reads as "[" (head line ≈ 2/3 of the
foot); B: U's outward head doesn't read as a cat (the "right ear" was the arm corner); A: C's arc
overshoots the ear bases into nubs, D corner hook. Medium: G/O read as emoji faces; V/Y/K/X
right ear a tall flag (3:1 vs the left); T lopsided; head sizes 1.7× apart (G, J vs A, M, N, W).
Ears: A says same height but too squat (inner slope 36° vs the meme's 50°), B says 20% short.
Eyes: both ~10% big now (0.094–0.10 vs 0.086–0.09) — r8 had them 10% small at 3.2 → 3.35.
New device (prototyped, reads well, our own): a head hanging under a stem's FOOT that faces
OUTWARD, so its free end is outside the letter — used for H (left), P (right, under the bowl), R
(left). Changes for r11: that; D takes the set-in bowl-top head (P/R no longer use it); C back to a
tilted head on the upper terminal; G smaller terminal head; L smaller stem cap; U: right arm
tips outward (V-style, ears balanced); V X Y right ear lean 0.8 (no flag); T head centred under
the stem; ears 0.31·w tall, base 0.30·w; bows 1.2–2.2%; J, M, N, W head widths normalised.
Render: renders/simple/r11-cat.png

## Round 11 review (2 independent reviewers on r11-cat.png)
Both (high): T's centred foot head reads as an anchor/I. B: N's roof head starts in a free end
beside the diagonal (sixth time for a free end inside a counter); D = the meme's D. A: H and R
heads hang off the left of the stem into the previous letter's space; X zigzag where the arm
meets the rear ear; I's stem runs up into the right ear tip (a "+"); E/F bar stub after the ear.
Rejected: A's "the meme never drops a head below the baseline" (false — its B C G J L O Q U all
hang eyes below the letter); A's "eyes too far below the head line / heads 20% small" (B measured
the same features as matching: tip-to-tip 0.37 vs 0.37 of cap); "H sideways on a stem" (hard rule);
"T: ears up, eyes ABOVE the line" (breaks the motif: eyes are always on the other side).
Changes for r12: T back to the stem-foot bar + head to the right (two real ears); N: the right
stem's foot runs out into an outward head (no free end inside the letter); D: sideways head on
the bowl's right side again (C is no longer sideways, so no C/D twins), smaller bulged ears; H R
moved right so their outward heads stay inside the cell; I's right ear leans in (stem no longer
runs into its tip); E head starts at the bar's end (no stub); V X Y heads follow the arm more
steeply (less kink); O Q bowls taller; eye depth 0.38·w.
Render: renders/simple/r12-cat.png

## CHECKLIST — issues met designing the cat (watch for these on every creature)
Construction (verify by zooming to 250–400 %):
1. An ear whose outer side leans outward while the stroke runs on past it in the same direction
   makes an overhang / "Z" step. Ears where the line runs on lean forward (FWD); ears on a stem
   lean ≈0 (STEM).
2. A stroke arriving at an ear base at an angle (arm → tilted head) makes a "<" spur if the ear
   leans back, a needle if it leans far forward. Use lean ≈0 and keep the head's tilt close to
   the arm's direction.
3. A stem that lands on an ear's outer base makes that ear invisible (the stem IS its outer side)
   → one-eared head. Run the stem into a short bar first, then the head.
4. A head's free end must point OUT of the letter (or join a stroke). A free ear end inside a
   counter reads as a stray tick (H, N, U roofs, six rounds).
5. Crown height must match a bar that runs on from it (a domed crown above the bar = a step).
6. Shape noise must not move stroke ENDS (arc wobble fades to 0 at the ends) or bowls won't
   meet their bars; line bows must leave the ends along the stroke (sin² profile) or ends hook.
7. Eye clearance: check perpendicular distance including the bow — 3% bows close 4-unit gaps.
Legibility:
8. Never turn a head sideways along a straight stem (zigzag Σ) — sideways only on round bowls.
9. Never tilt a head steeper than ~35–40° from level (scribble / lightning bolt).
10. Never put a head upside down (ears down, eyes above): reads as fangs/bat (H, U, V, M, Y).
11. Never close a letter's open top with a head line (V ▽, X hourglass, H box, N shield, U → O).
12. A head added as an extra bar changes the letter: centred foot head on T → anchor/I; a long
    stem-top head on L → "["; a whole-letter face (M, X) → bat/owl.
13. Rotated heads (C, D): small bulged ears (size ≈0.75, bulge) or the back reads Ɛ/€/Σ.
Proportions (measured on the meme at 8×; settle disputes by measuring, reviewers' numbers drift):
14. Pen ≈ 6.4 % of the letter height (FWHM of the H stem: 4.35 px / 68 px).
15. Eye dot ≈ 0.095–0.10 of the letter height (≈1.5–1.6× pen); eye spacing ≈ 0.18–0.20.
16. Ear height ≈ 0.13–0.16 of the letter height, base ≈ 0.3 of the head width; crown nearly flat
    or slightly domed with a corner at each ear base; head width ≈ 0.4–0.55 of cap height.
Originality:
17. Keep a list of the meme's placements (A apex, B/C/G/J/L/O/Q/U hang below, D top-left with the
    stem as ear, E/F top, H crossbar with stems as ears, I/S tilted, K lower leg, M left hump,
    N top-left, P/R bowl top with the stem as ear, T right half of bar, V/W sideways on the left
    arm, X crossing, Y fork, Z lower diagonal sideways) and check each letter against it.
    Reviewers flag natural coincidences as copies every round; move a letter only if a placement
    that obeys rules 1–13 exists.

## Round 12 review (2 independent reviewers on r12-cat.png)
B: only X high (lightning-bolt tilted head). A: V = the meme's V mirrored (both), X/Y/U near
ear a small kink vs a full far ear, peek heads knot at the stem foot (three strokes meet).
Contradictions with earlier rounds (not acted on): A wants the crown to sag (r6-B wanted no sag),
eyes lower (r11-A wanted them higher), peek heads "bolted on" (r3/r4 reviewers asked for them);
both again proposed upside-down heads (rule 10) for V and H.
Verified: N's diagonal had a visible bend — the ±1% S-wave on long lines → ±0.4%.
Changes for r13: V = a V standing on a cat (the point runs on into a short foot, then the head —
our own device, nothing like the meme's sideways head); U X Y near ear leans in (−3) so both ears
read as triangles, heads lifted a little; peek heads start 7–8 units out from the stem (no
knot); free ear sides close 1.2 below the line; D ears 0.85 size, upright; S-wave ±0.4%.
Render: renders/simple/r13-cat.png

## Round 13 review (2 independent reviewers on r13-cat.png)
B (high): H, R, N, V — the added foot with a hanging head reads as a separate "w.." mark beside
the letter; seven letters use it. A (high): V's arm lands on the foot head's ear (clump at the
point); A = the meme's A; X sawtooth (ears not perpendicular to the tilted head line). Both:
peek heads repetitive and collide in text; M a mirror of the meme's M; D's sideways head reads "D:".
Both again proposed upside-down heads (rule 10) for H, P, R, M, D.
Diagnosis: from r6 on, the contested letters (H N P R T V M U, plus A X D) cycle — every round
rejects the previous fix and re-proposes an earlier one. Open-ended critique doesn't converge on
them. Method change: a labelled candidate sheet (renders/simple/cand1.png, made by
renders/simple/candidates.py) with every design tried so far for those letters (plus new ones),
and two independent reviewers PICK the best per letter. Winners go into minimal.py, then normal
review rounds resume.

## Pick-the-best round (2 independent judges on renders/simple/cand1.png + r13 for context)
Both picked: H4 (left stem's top tips outward into a tilted head), N1 (roof head in the upper-right
counter), R3 (cat sliding down the leg), M1 (right peak), U1, A2 (pointed A, crossbar = head top,
ears up into the counter, eyes below — not the meme's apex A), X1, D1 (sideways). Split: P (P1 vs
P3), T (T2 vs T3), V (V3 vs V1) → took the candidate in BOTH judges' top two: P3 (head tilted on
the bowl's shoulder), T3 (bar end tips up into a head, tilt ~15°), V2 (right arm tilted head).
Foot-peek heads drop from 7 letters to 1 (S). Tweaks applied: A apex pointed, crossbar trimmed
to the legs, ears 1.15×; H head 1.15×, crossbar at mid height; N head starts clear of the diagonal;
P beak fixed (right ear leans in, wider chord); R head flatter (24°), right ear upright; D ears
0.75; EYE 3.5 (two r13 reviewers: 10–20% small).
Render: renders/simple/r14-cat.png

## Round 14 review (2 independent reviewers on r14-cat.png)
Both (high): A — ears merged into the legs (filled wedge) and a spur past the right leg
(construction); N — the roof's free ear end is a stub beside the diagonal (B high, A medium).
A (high) / B (medium): T on the right half of the bar ≈ the meme's T. Medium (both): U V X Y H
"arm-end head with eyes outside" used too often; D sideways ears read as a bite; P corner head
reads as a crown; R wide with eyes below the baseline. Pen/eyes: A slightly light, B slightly
heavy → unchanged.
Changes for r15: A crossbar head lowered to y=84 and set in 11 units (ears 5+ units clear of the
legs, no bar past the legs); N: the head's far side runs on down onto the diagonal (no free end);
T: the bar's LEFT end tips up into the head (the meme's head is on the right half).
Render: renders/simple/r15-cat.png

## Round 15 review (2 independent reviewers on r15-cat.png)
B: NO high issues (all letters read at full size and at 30%, every head reads as a cat, no
construction errors, no copies). A (high): D's sideways head puts a notch at mid-height → reads
as B at 25%; the small tilted arm-tip heads (U V X Y, 0.32–0.36 of cap) read as zigzags at 25%.
Medium (both): eyes too close to stems on N J I (B measured 4–7 px), eyes outside the letter on
the arm-tip heads, H's left stem short, M a mirror of the meme's M (A), T ear above the cap.
Ears: B 30% short, A matches → +6%.
Changes for r16: D head tilted on the bowl's top-right shoulder (no mid-height notch); P tilt
reduced; U V X Y heads wider (≈31 units) and tilted ≤20°; H head higher (left stem nearly full
height); T head lower; eye-clearance warning threshold 2.2 → 3.0 and J N eyes moved; ears
0.33·w (9.5–11.5).
Render: renders/simple/r16-cat.png

## Round 16 review (2 independent reviewers on r16-cat.png)
Both (high): D's head tilted on the bowl's shoulder reads as a bird/rooster comb; A also P (crown
/ flame). No misreads, no copies (both). Medium (both): arm-end heads with eyes outside (H U V X
Y), R/S eyes below the baseline, N's fork off the diagonal, T ≈ mirrored meme T, C/G/O/Q the same
round face. Pen: both now measure it light (15–25%) → PEN 4.5, EYE 3.6 (keeps eye ≈1.6× pen).
Lesson (checklist addition): a head tilted ~45° on a round shoulder reads as a bird (P r7, R r8,
D r16) — rule 9 applies to shoulders too.
Changes for r17: D back to the sideways head both pick judges chose (smaller ears, bulge −6 so
the notch is shallow); P back to the set-in bowl-top head (pick judge A's winner); pen 4.5.
Render: renders/simple/r17-cat.png

## Round 17 review (2 independent reviewers on r17-cat.png)
A: NO high issues. B: one high — N's head side running down onto the diagonal makes a forked
second stroke / closed triangle. Medium (both, design-level, not acted on this round): the
"arm-end head, eyes outside" device on H I K U V X Y; V/T mirrors of the meme; R zigzag leg;
S eyes below the baseline; shelves before the ears on E F P T Z (B); eye position (A: too far
below the head line; B: too big and close — opposite directions, left as is).
Changes for r18: N → N3 from the pick round (left stem's top tips outward into a tilted head;
both judges' second choice; no free end inside, no fork); A crossbar trimmed to the legs; C ears
0.85; I and M eyes moved off their stems; H crossbar stops at the stem.
Render: renders/simple/r18-cat.png

## Round 18 review (2 independent reviewers on r18-cat.png)
A: NO high issues (second round in a row for reviewer A). B (high): D's sideways head reads as a
notch/Pac-Man bite at 30%; H and N "flag" heads (B calls them added strokes; they are the pick
round's winners — H4 by both judges, N3 both judges' second — kept as decided). Medium (both):
the arm-end head device on 9 letters, P = B's bowl head (and the meme's P), T mirror of the meme's
T, S/R eyes below the baseline, acute ear tips fill into black wedges at small size (B).
Found while fixing D: the `bulge` sign was inverted — negative bulge pushed the crown INTO the
bowl (that was the "notch" on C/D in r5–r18). D now bulges outward (+3.5), flat crown, ears 0.8
size and 1.25× wider (new `wide` parameter); ear base 0.32·w (9–11) everywhere for a wider apex.
Render: renders/simple/r19-cat.png

## Round 19 review (2 independent reviewers on r19-cat.png)
B: NO high issues. A (high): P and T copy the meme, V/U/Y device mirrors the meme's V/W, S's
eyes below the baseline read as a cedilla (Ş) at 30%. Rejected as copies (checked against the
meme): P's head is set in from the stem (the meme's P uses the stem as its left ear); T's head is
on the LEFT end of the bar, tilted (the meme's is upright on the right half); V's head is an
upright head tilted on the right arm's top (the meme's lies sideways along the left arm with ":"
eyes). S hanging below the baseline is the meme's own idiom (B C G J L O Q U) — kept for one letter.
Both (medium, measured): heads too narrow for their ears/eye gap; ears don't shrink on small
heads (ear height ÷ head width up to 0.6 vs meme 0.15–0.27).
Changes for r20: ear height 0.31·w clamped 8–11 (was 9.5–11.5, so small heads get smaller ears);
A wider (legs 10→90, head 28 units with ears clear of the legs); P bowl and head wider.
Render: renders/simple/r20-cat.png

## Round 20 review (2 independent reviewers on r20-cat.png; "copy" now defined as same placement
## AND same construction on the same letter)
Both (high): P = the meme's P under that definition (bowl-top head, eyes in the bowl) — the
set-in ear was not enough. A (high): X kink where the arm turns into the near ear. Medium (both):
T and M are mirrors of the meme's; the sideways/arm-tip head on H N T X / K U V Y repeats; R's
short leg; S/R eyes at/below the baseline; A too wide (B). Eyes: A wants 1.3× bigger, B 10%
smaller (contradictory — unchanged).
Changes for r21: P = a cat peeking UP into the bowl: the bowl's lower stroke is the head top,
ears point up into the counter, eyes below the bowl right of the stem (bigger bowl than r4's
cramped try; the meme's P has the head ON the bowl); X near ear leans out (smoother join); A
narrower with 0.9 ears.
Render: renders/simple/r21-cat.png

## Round 21 review (2 independent reviewers on r21-cat.png)
FIRST ROUND WITH NO HIGH ISSUES FROM EITHER REVIEWER (no misreads, no construction errors, no
copies under the strict definition). Medium (both): T is the meme's T mirrored (closest thing to a
copy); the arm-end/stem-top head device on 8–10 letters; crown-looking heads (flat middle, small
set-in ears — B) / ears 20% tall (A); R's short toothed leg; D's small ears; S eyes below the
baseline; U V Y arms short; long-line bends too slow and visible (A); W middle head too high (B).
Changes for r22 (consensus mediums only): T head moved to the stem foot (foot bar + head, right);
F head moved to the middle arm (peeking up through the F; E and F now differ, one fewer flag);
crown now a slight concave sag (dip +0.6) from the ear-base corners; ears 0.28·w (7.5–10);
line bows 0.8–1.6%; R leg longer before the head; U V Y arms reach higher; D ears 0.95; W head
lower; P head wider.
Render: renders/simple/r22-cat.png

## Round 22 review (2 independent reviewers on r22-cat.png)
A: NO high issues. B (high, verified at 250%): X — the arm meets the near ear at a different
angle (Z-kink); P — the bowl's arc arrived heading down while the ear rose (V-notch at the join).
Medium (both): the flag/arm-end device on H N U V X Y (+I L Z), H and N built the same; R's ears
weak; A W P heads narrow; D's notch; M mirrors the meme's M (A: closest to a copy; B: acceptable);
eyes: A matches, B 20–50% big (contradictory, unchanged); long-line jitter kinks (B).
Changes for r23: P's bowl runs round to its bottom and on into the head line horizontally (no
notch); X's near ear leans in along the arm (−4.5) so the arm runs straight into its outer side.
Render: renders/simple/r23-cat.png

## Round 23 review (2 independent reviewers on r23-cat.png)
A (high): E "possible copy" (head on the top bar) — the same reviewer calls it arguably the
natural spot, and B says it is not a copy (square E vs the meme's ε construction): kept. B (high,
verified): R's tilted leg head reads as a zigzag/arrow; P's left ear runs alongside the stem
(<1 px gap → doubled line). Medium (both): flag heads with eyes outside (H N X Z / U V Y), O/Q
owl, L cramped, M mirror (closest to a copy), T foot reads L-ish. Measurements again disagree on
pen (A: 15–20% light; B: identical) and ear height (A: 25% short) — unchanged.
Changes for r24: P's head starts 9 units from the stem (no doubled line), wider bowl; R's leg lands
on the baseline and runs on into a short foot, then a level head (like T) — no zigzag.
Render: renders/simple/r24-cat.png

## Round 24 review (reviewer A only; B was cut off by the usage limit — not re-run on r24)
A: one high — I reads as "1" with a flag (head on the left half of a short top serif, its free
ear hooking down-left, plus a full foot serif). No copies found (V and M nearest, both
acceptable). Medium: flag heads on H I N U V X Y; R S T three bottom-right heads; D colon eyes;
P head cramped; ears lean out too much.
Changes for r25: I's top bar is full width (22–78) with the head on its left half, the free ear
upright (lean 0.5) — reads as a bar, not a flag.
Render: renders/simple/r25-cat.png
Also r25: P bowl and head wider (head 28 units), L head wider (31 units) — narrow heads were a
measured complaint in r19–r24.

## Round 25 review (2 independent reviewers on r25-cat.png)
A (high, verified at 4×): D's sideways ears were flat-topped square steps. B (high): V reads as
a √ sign (arm-top head, arm cut short); H N X near ear is only the stem/arm top continuing (rule 3
again, on tilted heads) — "one spike and a slope", reads as an apostrophe at small size.
Medium (both): repeated clusters U/V/Y, H/N/X, R/S/T; M mirror of the meme's M; L top too long
(B); ears short (A 0.11–0.14 vs 0.18; B 0.13 vs 0.16 → raised a little).
Changes for r26: D ears lean apart (3.5) so they point; `tip_head()` — a 4-unit run along the
head line before the near ear, so a tilted head on a stroke end has two real spikes (H N X U Y);
V = a V standing on a cat (point → 12-unit foot → head; both arms full height); ears 0.30·w
(8.5–10.5).
Render: renders/simple/r26-cat.png

## Round 26 review (2 independent reviewers on r26-cat.png)
Both (high/medium, verified at 2.5×): the new tip_head near ear leaned back over the run → a
Z-jog on H U X Y, and on N the ear landed on the stem (B high, A high for N). Medium: M mirror of
the meme's M (B), repeated devices (round-top C G O Q, foot heads R S T V, arm-end H N U X Y),
curves too geometric (A), T foot reads like an L serif (A), U reads Ư (B), D thorny.
No copies otherwise; pen/eyes/ears within ~10% of the meme (both measured).
Changes for r27: tip_head rebuilt — the stroke leaves the stem 5 units before the corner, turns
through a rounded (quadratic) elbow, runs 9 units along the head line, then the near ear rises
upright (lean −0.5): reads as a head on a curved neck, no jog (H N U X Y); N: the left stem's top
curls out into the head and the diagonal leaves just below it (no stem above the head).
Checklist addition: a head on a stroke END needs a rounded elbow + a run before the near ear.
Render: renders/simple/r27-cat.png

## Round 27 review (2 independent reviewers on r27-cat.png)
Both (high): the tilted heads' near ear still undercuts (Z) and is half the far ear's height.
Root cause found in the coordinates: on a tilted head line the ear direction (perpendicular to the
line) leans back over the neck, so the near ear's tip sat above the elbow. Medium: R S T V four
bottom-right hanging heads (V's point flattened); H/N same device, heads outside the advance
width; C G O Q + 7 more upright-on-top; L "[" look; M mirror; A ears near legs; U S-wiggle.
Changes for r28: tip_head sets both ear leans from the tilt (±9.5·tan(tilt)) so ear tips stand
upright in the drawing — no undercut, equal-looking ears (H N U X Y).
Checklist addition: on a tilted head, compensate the ear lean for the tilt.
Render: renders/simple/r28-cat.png

## Round 28 review (2 independent reviewers on r28-cat.png)
A (high): a short shoulder (the run) before the near ear on tilted heads reads as a spur; L reads
as E at ~18 px (flag on top + eyes mid-height). B (high): M is the meme's M mirrored with the same
construction (accepted this time: mirroring keeps the construction); H an appended flag; A ear
bases show "feet" (verified: the r22 sag put the crown below the bar that runs on — rule 5);
L reads as "["; P blob where the bowl's end overlaps the ear. Medium: H/N/X heads outside the
letter, R S T V repeated, D colon, R wide, V crowded, pen ~15% heavy (both, again disputed).
Changes for r29: crown flat by default (dip 0) — rule 5; tip_head run 6.5 (shorter shoulder);
L head smaller and higher (24 units, eyes in the top third); M = one head across the top: the two
peaks are its ears, a shallow middle dip, eyes below (no longer the meme's one-hump head);
P's bowl and head are separate strokes that meet cleanly.
Render: renders/simple/r29-cat.png

## Round 29 review (2 independent reviewers on r29-cat.png)
Both (measured, consistent with r19–r28): heads too small — ours 0.35–0.54 of cap height across
(ear tip to ear tip), the meme's 0.58–0.75 (C 0.61, H 0.71, L 0.74). Both (high/medium): N's
triple junction knot (stem, diagonal, ear); tip_head shoulder still visible; the new M (bridge
with shallow dip) reads as Π / the meme's N. Medium: R S T V foot heads, H/N/X/U/Y recipe,
I stem poking into the ear, U S-wiggle, D thorns, pen (A matches, B 20% light).
Changes for r30: heads enlarged across the alphabet to ≈36–44 units (0.55–0.65 of cap): A (wider
legs), B, C, E, F, G, I, J, K, L, O/Q (wider chord), P, R, S, T, V, W, Z; eye spacing 0.36·w
(12.5–15), depth 0.32·w; ears 0.28·w clamped to 11.5; N's head moved to the RIGHT stem's top
(tip_head, no triple junction); M back to the pick-round winner (right-peak head).
Render: renders/simple/r30-cat.png

## Round 30 review (2 independent reviewers on r30-cat.png)
Both: proportions now match the meme (head width 0.61 vs 0.54, ears, eyes, pen all within ~10%).
Both (high): the neck jog where a stroke turns into a tilted head (N U; milder H X Y K) — fifth
round of it. A (high): M = the meme's M mirrored. Medium: same tilted-head recipe on 5 letters,
D colon/thorns, H short left stem, R/V foot zigzag, A ears touching legs (B), K head big for its
short arm (A), eye spacing a bit wide (A), U S-wiggle.
B's suggestion fixed the neck for good: let the stroke run straight on into the near ear's outer
side so the ear tip lies on the stroke's own line (as B/J/L already do) — no elbow, no run.
Changes for r31: tip_head rebuilt that way (near-ear lean computed from the incoming direction;
far ear upright); X and Y head lines levelled so the near ear isn't a sliver along a diagonal
arm; M = a cat on the M's left shoulder (left stem runs into the near ear of an outward head; the
V leaves from that ear tip) — no longer the meme's M.
Checklist addition: a head on a stroke end = the stroke runs straight into the near ear's outer
side; keep ≥40° between the stroke and the head line.
Render: renders/simple/r31-cat.png

## Round 31 review (2 independent reviewers on r31-cat.png)
B: NO high issues (no misreads, broken joins or copies; pen/eyes/ears match). A: one high — V's
flattened vertex + foot reads as "V" with a small "w" attached. Medium (both, design-level):
heads outside the letter on H M N U X L (+I Y), baseline feet on R S T V, D colon, flat head
tops (B wants a curved dip — r6-B wanted none), steps where ears meet stems on E F P T, K arm.
Changes for r32: V = the right arm runs straight up into the near ear of a head tilted outward
(the new tip_head; r12's "√" came from a cut-short arm and the old neck jog) — sharp vertex, no
foot.
Render: renders/simple/r32-cat.png

## Round 32 review (2 independent reviewers on r32-cat.png)
B: NO high issues (second round in a row for B). A (high): D's sideways head reads "D:" and not
as a cat; E's corner stub before the left ear. Both (now agreeing): the ruler-flat stretch between
the ears with hard corners reads as a crown — make it a soft concave dip rounding into the ear
bases; ears taller (A: 0.40–0.45 of head width). Medium: stem-tip heads on 7–8 letters, I/T
similar, R/T feet, A ear gaps, S kink, Y/V small heads.
Changes for r33: crown = a soft sag (dip 1.0) starting at a raised, rounded inner ear base
(k 1.4) so it never drops below a bar that runs on (rule 5 kept); ears 0.32·w (9–12.5);
E: the stem runs up into the left ear (no stub); D: head set into the top of the bowl (ears on the
top edge, not on the stem — the meme's D uses the stem as its left ear) — the sideways D is
retired after "D:" complaints in r25–r32; hanging D tried again and was cramped.
Render: renders/simple/r33-cat.png

## Round 33 review (2 independent reviewers on r33-cat.png)
Both (high): D with ears on the top edge = the meme's D even when set in from the stem (the
strict definition catches it: same placement, the bowl runs on from the right ear); D F P show a
flat shelf between the stem and the first ear. Medium (both): tilted heads' ears lopsided/too tall
(the near ear is the stem corner, the far ear rises with the tilt); corner heads on ~8 letters;
R S T eyes below baseline; W middle low; line too clean (B) / slow bends (A); eyes 25% big (A,
B says they match).
Changes for r34: D hangs under a wide bowl again (ears up into the D, near ear rising from the
bowl's sweep, far ear growing slanted out of the stem); F and P's first ear grows straight out of
the stem at a slant (lean −3, no shelf); tilted heads flattened to ≈10° so both ears match
(H M N U V).
Render: renders/simple/r34-cat.png

## Round 34 review (2 independent reviewers on r34-cat.png)
Both (high): D P F — the ear grown out of the stem at a −3 slant ran alongside the stem (double
line / blob). No copies (both). Medium: stem-top flag on H I M N U V Y (both), tilted-head sizes
small on X V Y (A), ears 40% tall relative to head (B), R wide, S crowded ear, eyes below the
baseline on D R S T, A stubs, T foot.
Changes for r35: those ears start at the stem and slant away steeply (lean −6.5) so the strokes
meet at one point; ears 0.29·w (9–12).
Render: renders/simple/r35-cat.png

## Round 35 review (2 independent reviewers on r35-cat.png)
B: NO high issues. A (high): L reads as "[" / square C at 30% (the head on the stem top points
right over the foot — flagged in r9, r28, r31 too). Medium (both): the stem-top flag construction
on ~10 letters; dangling outer-ear stubs; C G O Q one stamp; E near the meme's E placement (B);
D/P heads small near the stem; X/H arms shortened; R wide; T foot; ears ~20% tall (both).
Changes for r36: L's stem top tips OUTWARD (left) into the head — nothing points right over the
foot, so it can't close into "[".
Render: renders/simple/r36-cat.png

## Round 36 review (2 independent reviewers on r36-cat.png)
A: NO high issues (and none for L any more). B (high): F's left ear a tiny spike pressed against
the stem (the steep −6.5 slant). Medium (both): 8–11 flag heads; O/C/G/Q whole-face stamp; no
tilted heads (A); D/P ears hug the stem; R wide; eyes below baseline on D R S T; head width 0.49 vs
meme 0.54–0.62 (both), ears a bit tall (B).
Changes for r37: F, D and P heads start ≈10 units from the stem after a real stretch of bar
(arm/bowl), with full-size ears — no slant, no shelf stub.
Render: renders/simple/r37-cat.png

## Round 37 review (2 independent reviewers on r37-cat.png)
BOTH: NO HIGH ISSUES (first fully clean round since r21). Medium (both, design-level): ~9–12
"flag" heads on stem tops; O/Q/C/G one front-face stamp; free ear outer edges dropping below the
head line read as ticks (both); S/D/P bowl-to-ear zigzag (B); X near ear (both); A cramped; T foot;
eyes below the baseline on D R S T. Measurements again split (A: pen 13% light; B: 40% heavy).
Changes for r38 (one low-risk consensus item only): free ear ends stop at the head line (FREE 0).
Render: renders/simple/r38-cat.png

## Round 38 review (2 independent reviewers on r38-cat.png)
BOTH: NO HIGH ISSUES — second consecutive clean round (r37, r38). Cat phase STOPPED here.
Remaining (medium/low, design-level, reviewers have traded these back and forth since r6):
 - the stem-top "flag" head is used on ~9 letters (H I L M X / N U V Y) — the pick round chose it;
 - no sideways/tilted heads beyond the slight tip_head tilt;
 - eyes below the baseline on D R S T (the meme's own idiom; a font needs descender room);
 - C/G and O/Q share head treatments; E's head on the top bar (different construction from the
   meme's ε); eyes ≈10% small/close (A) vs matching (B); D head cramped; R wide; pen texture
   (even width, perfect dots) cleaner than the meme's felt-tip.
Final cat render: renders/simple/final-cat.png (= r38-cat.png).

## CHECKLIST additions from rounds 14–38 (in addition to rules 1–17 above)
18. A head on a stroke END: the stroke runs straight on into the near ear's outer side (ear tip on
    the stroke's own line); no elbow, no run, no shelf. Keep ≥40° between stroke and head line.
19. On a tilted head, compensate ear lean for the tilt so tips stand upright (no undercut "Z").
20. A crown must never dip below a bar that runs on past the ears (the "feet" in r28); start the
    dip from raised, rounded inner ear bases.
21. An ear next to a stem: start the head ≥10 units from the stem after a real stretch of bar;
    never slant an ear alongside a stem (double line) or start it 3–5 units out (a tick).
22. A head tilted ~45° on a round shoulder reads as a bird; sideways heads with stacked eyes read
    as a colon ("D:"); a head line closing a letter's top turns H/N/U into boxes.
23. Free ear ends stop at the head line (anything below reads as a hook).
24. Head width ≈0.5–0.6 of cap height; ears scale with the head (≈0.29·w, 9–12 units).
25. The `bulge` sign: positive bows the head line outward (an inverted sign made the C/D notch).
26. Judge copies by "same placement AND same construction on the same letter"; ears on a bowl's
    top edge are the meme's D/P/R even when set in from the stem.
27. Converge contested letters with a pick-the-best sheet (renders/simple/candidates.py), not
    open critique — open critique cycles between earlier rejected designs.

## Creature phase
Same letters as the cat (shared skeletons); per-creature head pieces in minimal.py:
`ear_profile` (fox: tall narrow ears 0.52·w, 15–20; puppy: floppy flap folding over and hanging
outside the head line; devil: short curved horns set in from the head ends; skeleton: no ears —
`head()` draws a skull dome) and `face` (fox: small nose dot low = pointed snout; puppy: button
nose; devil: brows sloping down to the middle; skeleton: hollow ring sockets, nose hole, three
teeth). Renders: renders/simple/f2-{fox,dog,devil,skel}.png. Creature review round 1 next.

## Creature review round 1 (2 independent reviewers on f2-{fox,dog,devil,skel}.png + final-cat)
Fox: reads as a cat with tall ears + nose (both) — the 3-dot face reads "cat with a nose".
Puppy: clearly a puppy (both) but its flaps hang onto strokes in ~18 letters and fill into black
wedges on B C G O Q. Devil: brows carry it; horns are closed outlines that clog and have an
outward foot (spurs) — read as bull/crab at 30%. Skeleton: rings read as googly eyes/owl at 30%;
dome ends dangle like crooks (H I J L M N U V Y); teeth touch B/E/G bars; J reads ʒ.
Shared: double lines where a head sits beside a stem (T F P) on fox/devil.
Changes (f3): fox — big wide-based ears (0.55·w, base 0.33·w) leaning out, sly slanted dash eyes,
nose further down; puppy — tried flaps hanging INSIDE the head (read as tiny curls / koala) and
short outside flaps (teddy/mouse), both rejected; kept long outside flaps that leave the stroke at
a flat angle so they hang beside stems instead of on them; devil — sharp horn slivers rising
straight off the head line, tip curling in, no foot; skeleton — solid sockets, compact nose and
short teeth (clear of bars), temple notches at both dome ends (no crooks); A — smaller ears/horns
for fox and devil so they clear the legs.
Renders: renders/simple/f3-{fox,dog,devil,skel}.png

## Creature review round 2 (2 independent reviewers on f3-*.png)
Puppy reads as a puppy (both) but flaps still lie on strokes where the letter's stroke runs on,
and round heads look like bears. Fox: the slanted dash eyes read as ANGRY BROWS (fox = scowling
cat / horned owl on O Q) — the same cue as the devil's brows. Devil: horns read as cow/bull horns
or a crown; the 12% inset left a flat "brim" stub of head line outside every horn. Skeleton:
reads as a skull at full size, but sockets/teeth blob at 30%; dome ends (my temple notches) read
as ticks/hooks; teeth touch B/E bars; tall egg domes.
Changes (f4): puppy — hanging flap only on a free head end (lean ≥ 2); where a stroke runs on, a
perked folded tip ("one ear up, one down"); devil — open crescent horns sweeping up and out to a
sharp tip, no inset (no brim stubs); fox — dot eyes like the cat plus a little "v" snout line
running down to the nose dot; skeleton — wide flat cranium (0.24·w) with clean ends, bigger and
closer sockets, bigger nose, teeth tucked under it.
Renders: renders/simple/f4-{fox,dog,devil,skel}.png

## Creature review round 3 (2 independent reviewers on f4-*.png)
Fox: mostly fox now; the eye-to-nose lines read as "a molecule / wishbone"; joins near stems
(T F P A S D Z). Puppy: only the flap letters read as puppy — the perked knobs on the other half
read as bear/hamster/teddy (both); flaps cross cell edges (K/L, R). Devil: the open crescents
still read as bull horns at ear size, and where they sit on a junction they fill into black
wedges (A D F P T H M K). Skeleton: reads as a skull at full size; at 30% the touching sockets
merge (goggles/panda) and the teeth vanish; dome ends hook (crooks); Z/S/D joins.
Changes (f5): fox — a face mask: cheek lines from below-outside each eye meet at the nose (eyes
stay free dots); puppy — every ear is a flap: outside on a free end, a real flap hanging INSIDE
beside the face where a stroke runs on; eyes moved closer and lower, between the flaps; devil —
small, narrow-based horns, set in 20% from any joined head end (6% on free ends, no brim stub);
skeleton — sockets separated, a small jaw line carrying the teeth, gentler dome ends.
Renders: renders/simple/f5-{fox,dog,devil,skel}.png

## Creature review round 4 (2 independent reviewers on f5-*.png)
Fox: reads as a fox (B: cleanest of the four); the snout V touching the eyes reads as a moustache
(A); A's ears beside the legs, E's nose on the middle bar. Puppy: the inside flaps fill into black
blobs (both) → koala/bug at 30%; flaps still cross cell edges (K→L, R, H, M); O/Q bear. Devil:
the 6% inset on free head ends left a flat stub outside each horn (both); both want horns curving
INWARD like ")(" rather than outward (bull); brows crowd. Skeleton: wide flat dome reads as a
hood/umbrella and hooks at stroke ends (both); face loses the skull at 30% — wants a wider tooth
row on a jaw line and the face closer under a tighter dome.
Changes (f6): fox — snout V detached (starts below and between the eyes), shorter; ears 0.55 in A;
puppy — inside flap is a wider open loop (no blob); devil — horns taller, curving inward ")(",
no inset on free ends (no stub); skeleton — round cranium over the middle 72% of the head line
with flat ends (no hood, no hooks), face 2.5 closer under it, smaller sockets, 4-tooth row on a
jaw line.
Renders: renders/simple/f6-{fox,dog,devil,skel}.png

## Creature review round 5 (2 independent reviewers on f6-*.png)
Fox: A's ear tips touch the legs (both, verified: the 16-unit ear-height floor ignored size=0.55);
the snout V under the eyes reads as a fork/molecule; F/P/T free heads read "M" at 30% (B).
Puppy: the inside open-loop flaps read as goggles/bolts/mouse ears on every joined end (both,
verified); K's flap still runs into L; three-dot face = paw print. Devil: horns traced out and back
at <1 pen apart look filled and heavier than the line; the inward pair reads "u"/"ш" ("Fu", "Tu"
at 30%) (both, verified). Skeleton: flat ledges outside the narrow dome read as a hat brim with a
tick (both, verified); dome narrower than the sockets; reads as mouse/seal at 30%.
Changes (f7): fox — A ears inset 13 and leaning in 3.5 (clear of the legs); face = eyes a little
closer + two jaw lines from wide of the eyes converging on a small nose (a pointed V face; tried
side by side with the f6 snout and a nose dot only: at 30% only the jaw V reads as a fox); puppy —
every ear is the outside hanging flap (no inside loops), normal eye spacing, bigger nose lower;
K's head 8 units shorter; devil — horns are open outlines the size of a cat ear, curving up and
hooking outward at the tip, at the crown ends (no inset); skeleton — the dome spans the whole head
(no ledge), rising steeply where a stem runs in and blending tangentially where a bar runs in
(lean FWD); free ends turn in at the temple (FREE is now a tiny non-zero cheek marker; cat output
unchanged, compared byte for byte with r38); sockets EYE·1.45.
Renders: renders/simple/f7-{fox,dog,devil,skel}.png

## Creature review round 6 (2 independent reviewers on f7-*.png)
Fox: reads as a fox at both sizes (both); the jaw lines were too wide and touched stems/arms on
M N X H K (both, verified). Puppy: round heads read as bear/koala (the flap's top fold humped 8
units up); outside flaps on joined ends lay across stems (A B F K M V X Z) (both, verified). Devil:
horns at the corners with ear size read as an angry cat / owl (both, verified); A/F/P horn bases
close slivers against strokes. Skeleton: reads as a skull (both); no letter-level highs; sockets
nearly touch the teeth. Shared: hanging heads (D R S T) reach into the next row on the sheet
(inherited from the cat's below-baseline heads; fox/puppy faces are deeper).
Changes (f8): fox — jaw lines start below and outside the eyes and run to the nose (narrow V);
puppy — free ends: long narrow flap with a low fold (5 units); joined ends: a folded-forward ear
(a rounded bump whose tip droops just below the line), no flap across the stroke; B/E faces sit
higher (TALLFACE) so the nose clears the bar; devil — short thick-based horns curving up and in,
set 13% in from the corners with the line running flat out to them, a widow's peak between;
skeleton — sockets EYE·1.3, a little higher. Cat unchanged (byte-compared with r38).
Renders: renders/simple/f8-{fox,dog,devil,skel}.png

## Creature review round 7 (2 independent reviewers on f8-*.png)
Fox: NO high issues from either reviewer (mediums: F/P/D tall ears in counters read "FM"/"PM",
Z-step on Z, T ear beside the stem, S/Y spur at the ear base; low: jaw V faint at 30%).
Puppy: heads with a folded ear on both sides (A B D E P W) read as teddy/koala (both, verified);
O/Q flaps hanging along the bowl made dark wedges (B: high, A: low). Devil: reads as a devil at
full size; at 30% angry cat/owl (both: borderline high); flat flicks outside the horns on free ends
(both). Skeleton: no construction highs; J's dome curl + hook read as a reversed C (A, verified);
E's dome to the bar end drifts to € (both); teeth blur at 30%.
Changes (f9): puppy — the fold is a small triangle flap bent forward with its tip pointing down
past the line (not a round knob); O/Q use folds on both sides (no flaps along the bowl); B eyes
a little closer; devil — horns curve out and then up to the tip; the inset (flat line before the
horn) only where a stroke runs on, free ends end at the horn; a grin with one fang under the
eyes (the devil cue the cat lacks); skeleton — J's free end stays level (no curl), E keeps a flat
arm before the dome, bigger sockets (EYE·1.4) and a wider, taller tooth row. Fox and cat
unchanged (byte-compared).
Renders: renders/simple/f9-{fox,dog,devil,skel}.png

## Creature review round 8 (2 independent reviewers on f9 puppy/devil/skeleton)
Puppy: long-flap heads read as a puppy (both); heads with folds on both sides (B O Q, less A D P
W) still read teddy/koala (both: high). Devil: at full size a devil (brows + fang); at 30% the
ear-sized horns at the head ends read as angry cat/bat (both: high) — both now ask for small
horns set IN from the ends (the f8 form) and r7 asked for no flat flick on free ends; M's right
horn knots into the stem (B: high). Skeleton: B: no highs, reads as a skull at both sizes; A:
small-size read still high (teeth blur), J still curls; mediums M, S notch, E stub.
Changes (f10): puppy O/Q get real outside flaps swung out 34° so they hang clear of the bowl
(`flare`); devil horns about 65% of the height with a 6-unit base, curving out and up, set 15% in
from both ends, the line beyond each turning down as a short cheek on free ends (no flat flick);
skeleton J starts its dome flat from the free end. Cat and fox unchanged (byte-compared).
Renders: renders/simple/f10-{dog,devil,skel}.png (fox final = f8/f10, identical)

## Creature review round 9 (2 independent reviewers on f10 puppy/devil/skeleton)
Skeleton: NO high issues from either reviewer (mediums: M socket near the stem and dome joining
below the apex, kinks where the dome meets curves on C/G/O/Q, cane-hook stem tops on H I L M N;
lows: Z step, O egg-shaped). Puppy: B: no highs, reads as a puppy at both sizes; A: A B D P W
(folds on both ends) still teddy/koala. Mediums from both: folds beside stems (short double line),
flaps reaching ~10-28 px into the neighbouring cell (H, I, L, M; K/L flaps close), O/Q flaps
lying against the bowl. Devil: high from both — the 3-unit downturn at free ends reads as a
blot/claw beside the horn; horns too short and stubby (cat/bat at 30%).
Changes (f11, devil only): slim solid crescent horns bowing out and up to a sharp tip (12 units
tall, 5-unit base), set 17% in from both ends; a shallower widow's peak; free ends curve down
as a 7-unit cheek. Cat, fox, puppy, skeleton unchanged (byte-compared with r38/f8/f10).
Renders: renders/simple/f11-devil.png

## Creature review round 10 (2 independent reviewers on f11-devil.png)
Reads as a devil at full size (both); at 30% the horns carry it alone (brows/fang vanish). High
from both: M's right horn fused into the M's top-left corner (verified); B: the right free end's
cheek hooked back under the horn as a "ʒ" on C/F/K/R (A: medium; verified on C). Mediums: blunt
horn tips, horns near junctions on D/I/X/K.
Changes (f12, devil only): the free-end cheek is one smooth rounded drop (no hook back); M's
head keeps its horn 10 units in from the corner. Other creatures unchanged (byte-compared).

## Final (creature phase closed)
Each creature was reviewed against the checklist in several rounds: fox r4–r7 (r7: no highs
from either reviewer), puppy r4–r9 (r9: one reviewer no highs), devil r4–r10, skeleton r4–r9
(r9: no highs from either). Final renders, studies/renders/simple/:
final-cat.png, final-fox.png, final-dog.png (puppy), final-devil.png, final-skel.png, and all
five stacked in final-all.png; the generator as used = minimal-final.py (= studies/minimal.py).
Known remaining nitpicks:
- All: heads hanging under the baseline (D R S T) reach toward the next line; eyes sit below the
  baseline there (inherited from the cat design).
- Fox: tall ears inside counters read "FM"/"PM"/"DM" at 30% (F P D); Z-step on Z; T's ear beside
  the stem; small spurs where S/Y arms meet the ear base; the jaw V is faint at 30%.
- Puppy: heads with a folded ear on both ends (A B D P W) read a bit teddy/koala (one of two r9
  reviewers: high; the other: fine); folds hang beside stems (short double lines on H J L M N U V
  X W); flaps reach 10–28 px into the neighbour's cell (H I L M; K/L close); O/Q flaps lie close
  to the bowl; lump on Z's top bar.
- Devil: at 30% only the horns carry the creature (could pass for stubby ears); blunt horn tips;
  horns close to junctions on D, I, X, K; horns rise into the A/P counters; slight V dip on F.
- Skeleton: at 30% teeth blur into a bar (reads skull mainly by the teeth); M's right socket close
  to the stem and the dome joins below the apex; small kinks where the dome meets curves (C G O Q,
  Z step); dome makes cane-hook stem tops on H I L M N; O slightly egg-shaped.
