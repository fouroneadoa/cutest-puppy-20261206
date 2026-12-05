# STRATEGY — Draw the Cutest Puppy

## The judge
House judge (z-ai/glm-5.3-flash), persona "devoted puppy lover", picks
the cuter image at first glance in pairwise Swiss duels. Weights, in
order: (1) cuteness at first glance, (2) craft — composition, colour,
detail, (3) originality, (4) fit to the theme. Blind rounds: R1 cutoff
11:36:22 BKK 06/12, R2 19:35:41 BKK 06/12, final 03:35 BKK 07/12.
WTA $2, Force_Last.

## Rivals check (04:00 BKK 06/12, all 129 entries scanned)
- kiencx: NOT entered. europa-nova: NOT entered.
- Field pattern from 4 real artifacts viewed (ardiansyah-b, coral-comet,
  keen-meteor, tardi): flat vector cartoon dominates — golden/tan puppy,
  huge head, huge glossy eyes with double catchlight, pink blush, tongue
  out, floppy brown ears, one small prop (bow / ball / bone / basket /
  flowers / hearts). keen-meteor's watercolour attempt is blurry and
  weak — soft/blurry loses. The winning frame is the giant face.
- Copy the mechanism (giant face + huge glossy eyes + one warm moment),
  not any rival's content: our moment is new — peek-a-boo over a
  blanket with a butterfly on the ear and a bow on the other.

## Concept (one visual idea, readable in 1 second — L-TW2-35)
A golden puppy peeking over a soft mint polka-dot blanket, paws gripping
the edge, tongue out. The face fills the top two-thirds of the frame;
the eyes (r=66, double catchlight, lashes) are the first thing seen.
Warm sky gradient, sun glow, clouds, hearts, sparkles, daisies on the
blanket. No text, no diagram, no second puppy.

## Drafts + internal duel (judge criterion: cuter at first glance)
- A — Peek-a-boo over blanket. B — Giant face, butterfly on nose.
  C — Sleeping puppy in basket (eyes closed). D — Full-body meadow sit
  with bow + ball.
- A beats B (B's butterfly covers the nose — reads as a second face;
  B's bottom paws float cut off, empty bottom third).
  A beats C (closed eyes lose the big-eye first-glance hit).
  A beats D (close — D is the most complete scene, but A's face is
  bigger and the peek-a-boo moment reads faster; D's tail reads as a
  lollipop). D is 2nd, C 3rd, B 4th.
- Final = A upgraded with D's craft: pink bow on the right ear,
  daisies on the blanket, eyes enlarged to r=66.

## Fixes found by eye (2 rounds)
1. Eye lid-shading ellipse rendered as a grey stripe across the top of
   each eye in all 4 drafts — removed entirely; eyes now clean dark
   discs with two catchlights.
2. A heart at (130,330) was 90% hidden behind the left ear, leaving a
   stray pink sliver on the ear edge — moved to (100,290), fully visible.

## Checkpoints
- 300px equivalent: face + eyes hit first, paws + blanket read clearly,
  bow/butterfly visible — PASS.
- Full size + zoom by eye: eyes clean, ears clean, no stray blobs,
  tongue/nose/blush all read as intended — PASS.

## Technical
- Pure Python stdlib only (math, os, struct, zlib). No PIL/Pillow —
  the grader sandbox has none. Custom rasterizer: analytic per-row
  ellipse spans + 2x vertical supersampling + fractional edge coverage,
  PNG encoder via zlib+struct.
- Deterministic: no random/network/clock. Two runs byte-identical
  (sha256 3d77faa460ec262560a229bb251d740788522b4244f4250a5c5766181c32cf9e).
- Output: MAKEFUN_OUTPUT_DIR first, then OUT_DIR, then /output.
  validate() self-checks the gate after writing (whole PNG, IEND
  present, 1024x1024, ≤1 MiB, fully decodable). Runtime ~2.8 s.
