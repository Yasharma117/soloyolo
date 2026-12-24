# pulled — cold review (r1)

**Verdict:** the right idea for the product. A thread goes in and one promise, in the app's own sun→lilac underline, comes out. But the silhouette is a stock chat bubble, the light tile disappears on light screens, and Android is cramped.

| recognition | ownability | meaning | craft | motion |
|---|---|---|---|---|
| 7 | 5 | 7 | 6 | 8 |

## 3 biggest problems

1. **The light tile vanishes.** The tile runs from #fff8ef to #f3eadd, which is almost the #f6f4ef strip. On a light home screen or in Spotlight the icon has no edge, and only a floating bubble remains. Fix: warm and deepen the gradient to about #fbeedb→#f0dcbc (bottom ΔL ≥ 6 vs #f6f4ef), or move light mode to the amber #fdd086→#fbad41 tile with the bubble kept #17150f.
2. **Generic silhouette.** At 29/40 the black mass is the Messages/Signal/WhatsApp bubble family, and the pill shrinks to a 3 px line. The bubble is what people recognise, and the pill is what the app owns. The yellow→pink→violet bar also edges toward Instagram's gradient. Fix: make the pill do more work. Use height 120/1024 (now ~100) and length to x=880. In the 29/40 art, set the moat to 36/1024 (now ~24, it smears to grey on dark at 29). Cut the bubble tail from a 140 px wedge to about 90 px so the bubble reads as an "o" first and a speech bubble second.
3. **Android and splash are too tight.** The fg reaches r=125 of the 132 safe zone, and the pill tip nearly touches the circle mask. The splash reaches r=370 of 384. Fix: scale the fg mark to r≈108 and the splash to r≈330. Also centre the splash mark: its bbox centre is 37 px right of 576.

## Keep

- The idea of pulling a line out of the bubble, and the sun→lilac pill: it is the app's underline, so icon and UI rhyme.
- The motion story: bubble lands, three lines, one warms, the others fade, the pill slides out as the slot opens. Clear, with no dead frames after 0.5 s. The end frame matches the icon (mean diff 0.15/255).
- Dark mode, which is the best appearance here.

## Small fixes

- Tail join: the left contour meets the circle with a soft bump (≈255,615), but the right join (≈376,713) is a hard cusp. Pick one; a tangent join on both sides is best.
- Slot exits: the bubble leaves knife-thin acute slivers at the top (≈678,468) and bottom (≈648,616). Round them with r≈12, or extend the slot so each lip ends at ≥40 px thickness.
- Tinted: the bubble at #8f8f8f looks muddy. Use about 55% white and keep the pill at 100%.
- Themed mono: the pill turns the same colour as the bubble, so the moat alone carries it. Acceptable, but widen the moat to 32 px.
- Optical centre: the mark sits about 36 px right of centre. Shift it left about 24 px.
- Reveal: the gap between 0.17 and 0.5 s with three grey lines is slightly long. Trim it by about 120 ms.
