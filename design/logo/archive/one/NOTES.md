# The one (round 3)

Six messages (dots) and the one that is yours: the sun, the row underlined as a promise. Round 2: r2/.

## Spec (1024)
Longest side 600, optical centre (512, 512). Dots 80 at ink 55% (bone 50% at night). Sun 342, solid #ff7b02 (night #fbc157). Promise 56 x 600. Ink cover 14.8%. Android ink radius 288; splash 335. 2x2 cut at 29/40 px (3/4 px dots).

## Changed
- **Profile read broken.** The bar runs under the whole row, first dot to the sun's edge, at 56. The sun sits in the row instead of above a torso. Tinted/themed: the sun alone at full; the dots and bar at 160 / 60%.
- **Default: cream (#f6f4ef->#ebe4d6).** The solid sun is 1.6:1 on amber at 40 px, short of 1.8. A moat can't add contrast against the ground. Amber ships too, with reveal-amber.
- **Motion.** Dots take 600 ms, then a 150 ms beat. The 400 ms swell pulls in the dots above and below while the promise draws left to right (600 ms payoff). Reveal 1.6 s, splash 0.9 s. End frames match the static.
- **Lockups.** Cream: amber tile. Night: tileless bone mark, stroke-matched; its sun is 0.98 x-height, like the o.

## Rejected
Sun sized to the o in the tiled lockup: breaks the 2.0 x-height tile rule.

## Weak spots
Fails 1.8 on amber. Circle beside a long bar may read as a progress widget. The stacked night mark is small.
