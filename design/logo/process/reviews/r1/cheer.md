# Cheer: cold review (r1)

**Verdict:** a clean, legible Y-person that survives 29 px, but it's a stock "success / winner" pictogram that says fitness or habit app before it says personal CRM.

| recognition | ownability | meaning | craft | motion |
|---|---|---|---|---|
| 7 | 3 | 5 | 6 | 6 |

## The 3 biggest problems

**1. It isn't ownable, and it puts the app in the wrong category.** A dot head on a stick body with its arms up is what any icon set files under "success", "goal" or "celebrate". Put it on a home screen and it sits with workout, yoga and habit trackers. The only brand cue is the orange head. Nothing in it is the app's own: no sun-to-lilac underline, no two-tone orb, no lilac at all.
Fix: make the long arm, which is the tick, a gradient stroke from #fbc157 to #d15ff8, so the "kept" stroke is literally the app's underline. Keep the stem and the short arm in ink. Make the head a two-tone orb (sun and tangerine split on the diagonal, like the person orbs) rather than a soft radial blob.

**2. The junction is the weakest piece of craft.** Three 104 px strokes meet at about (485, 590) with hard, unfilleted corners at (432, 607) and (538, 607), while every terminal is fully round. At 1024 you can see a dark knot. At 29 px the crotch fills in, and the head (r83, only about 23 px above the short arm) closes up against it.
Fix: take the stem to 92 px (0.88 of the arms), give the two outer corners a 20 px fillet, cut a 10–12 px ink trap into the top V, and open the gap between head and arm to at least 44 px (move the head up 20 px).

**3. The reveal doesn't draw a tick, it assembles parts.** From 0 to 240 ms there's only a stem. At 300 ms the short arm shows up as a separate pill that reads as a second dot or head, before the long arm arrives at about 600 ms. The idea ("the arms are a tick") never reads as one stroke.
Fix: grow the stem down from the crotch (0–200 ms) while the tick is written as one continuous path, short arm into long arm, from 120 to 420 ms with ease-out. Then the flick settles (420–560 ms) and the head pops at 560 ms with at most 1.1× overshoot. The current overshoot is about 1.2×.

## Keep
- The 38/58° tick angle of the arms and the 7° lean: it has energy.
- Ink on cream: the strongest contrast of any concept, and it holds at 29 px.
- The Android safe zone (0% outside), the monochrome layer, and a splash that sits well inside the 2/3 mask.
- An end frame that matches the static icon (max Δ is GIF palette noise only).

## Small fixes
- The sheet says the reveal is 1.6 s, but the GIF's motion ends at 1.27 s. Make them agree.
- Tinted: the head and body merge into one white. Drop the head to 80% luminance so it stays a head.
- The cream tile (#fdf6ec→#f3eadd) almost disappears on #f6f4ef surfaces. Add a 1 px 6% ink inner edge, or deepen the bottom stop to #efe3d0.
- The bbox centre (521, 534) sits 10–22 px low and right. Nudge the glyph up 16 px and left 8 px.
- Explorations: E4 "flick" (a tapering calligraphic arm) is the most ownable variant. Revisit it before you drop it.
