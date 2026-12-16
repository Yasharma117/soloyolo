# One loop (round 3)

One thread goes round an o, passes over its own way in, and flicks up to throw the sun. **Default: amber.** Cream also ships.

## Spec (1024)
- Ink is 660×501, covering 11.8%. The optical centre is off by 4.1 px.
- Stroke is 84, and 92 at 40 and 29 px (3.6 / 2.6 px).
- Knot gaps are 40/40.
- The sun has r 74 and a 26 px moat to the tip.
- Android radius 288. Splash 337/384 at 1152.
- Reveal 1.77 s, splash 0.83 s. End diff ≤0.019.

## Changed
- The exit bows 18° upward, so it no longer reads as a handle. The sun is lifted 30 px off that line.
- Scale went from 616 to 660, which raised cover from 9.4% to 11.8%.
- The knot and stub hold at every size.
- The sun is solid: tangerine on light, #fbc157 on night. Tinted uses 160.
- Cream is now #f6f4ef→#ebe4d6.
- The reveal is one uncut path in order: stub, then the o, then over the knot (1.2 s), then the sun (1.04 overshoot). The gap opens as it passes over.
- Lockups put the amber tile on cream. On night the mark is tileless; stacked is ×1.7.

## Rejected
- #f26400 sun: it breaks the colour rule.
- Ink keyline on the sun: it reads as a ping-pong ball.
- Halved stacked gap: it breaks the set's 1.0.

## Weak spots
- **On amber the sun is 1.63:1, below 1.8.** Only hue and the moat carry it. Cream is 2.24.
- Mid-reveal frames read "q"/"9".
