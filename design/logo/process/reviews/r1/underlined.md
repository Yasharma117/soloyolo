# Underlined you: cold review (r1)

**Verdict:** the best fit with the app's design language, but cold it reads as a sunset over water, and below 60 px the underline, which carries the whole idea, disappears.

| recognition | ownability | meaning | craft | motion |
|---|---|---|---|---|
| 4 | 3 | 4 | 5 | 6 |

## The 3 biggest problems

**1. The line is too weak to carry the concept.** It is 30 px at the ends and about 64 px at the sag, against a 360 px orb (roughly 1:6 to 1:12). Its contrast on the cream tile is 1.4–1.8:1, and at the centre it passes through a muddy grey-pink (#eeadab). At 60 px it is about 2 px of pastel. At 40 and 29 px the icon is a pink dot with a smudge. On a busy home screen it reads as one more gradient circle.
Fix: a uniform 64 px stroke at 1024, never under 52 px at the ends. On light, start the gradient at tangerine #ff7b02 (2.4:1) and run it to orchid #d15ff8 (2.9:1), with a #f05a78 stop at 50% so the midpoint can't go grey. Keep #fbc157 → #e299ff for dark only, where it is 9–12:1.

**2. The sunset is the cliché it can't escape.** A full disc above a horizontal wave, centred and symmetric, is the sun-on-sea glyph that weather, sleep, meditation and travel apps all use. The reveal (a sun rising from behind the line) confirms that reading. Nothing says solo, yolo or "a promise".
Fix: break the horizon. Shift the orb 60 px left onto the warm third of the line. Commit to the forward lift: the right end currently rises about 10 px, which looks like an error, so make it 60–80 px, like an underline flicked off at the end of a word. In motion, drop the orb in from above instead of rising from behind.

**3. A tangent kiss, and colours that change between sizes.** The orb's bottom (y 642) meets the line's top edge at a single point. At 1024 that makes a pinch, and at small sizes a blur. The 40 and 29 px cut also swaps the line to a hotter magenta than the master, so the icon changes colour across sizes.
Fix: sink the orb 16 px (0.25 of the line's thickness) into the line so it visibly presses into the sag, or lift it 24 px clear. Use one colour spec across all sizes. For 40 and 29, thicken the line to at least 3 px and 2 px rather than recolouring it.

## Keep
- The sag, a line that gives under your weight. It's the one genuinely ownable gesture.
- The pen draws the line first (0–300 ms). Good opening beat, and the landing sag is the best moment.
- The Android monochrome: a solid disc on a heavy wave is the strongest version of this mark. Learn from it.
- Palette and underline fit, safe zone (0% outside), and an end frame that matches the static icon.

## Small fixes
- Motion: 600–1000 ms is 400 ms of the orb just hovering. Cut it to 120 ms, so the reveal lands by about 1.2 s.
- Tinted: the line's luminance ramp makes the left end dark grey. Make it flat white at 100%, the same as the orb.
- Splash: the line ends sit only about 8% inside the 2/3 mask. Pull them in 40 px at 1152.
- The orb's peach-to-rose gradient isn't one of the listed brand stops. Snap it to #fbc157 → #ff7b02, or to a defined orb pair.
- The bbox centre (512, 495) is fine. The ink centroid sits at 508, so it doesn't need moving.
