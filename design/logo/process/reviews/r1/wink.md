# Wink — cold review (r1)

**Verdict:** A smiley that reads at any size and is well built, but it says "kidding" when the product says "I keep my word". It is also a generic face.

| recognition | ownability | meaning | craft | motion |
|---|---|---|---|---|
| 8 | 4 | 5 | 7 | 6 |

## The 3 problems that matter

**1. The wink and smirk work against the promise.** A wink with a grin that rises on the right is the ;) emoticon. It means "don't take me seriously", which is the opposite of "I keep my word". The left end of the grin sits at y≈650 and the right end at y≈612, so the tilt reads as smug. *Fix:* make the grin symmetric, with both ends at y≈630 and the lowest point at y≈725. Let the tick carry all the warmth. If the smirk stays, drop the word "wink" and test the face as "got it" with users before committing.

**2. It is not ownable.** A round-eye, tick-eye smiley face is a stock Dribbble or template mark. At home-screen size it sits among every other cute face icon. Nothing in it belongs to soloyolo except the gradient. The caption's "o of the name" is invisible, because the o is just an eye. *Fix:* make the o carry the brand. Draw it from Newsreader's lowercase o, with stress and contrast, not a monoline ring, so it reads as a letter first and an eye second. Or replace the left eye with the two-tone person orb.

**3. The face is heavy on the left.** The o has about 30.4k px of ink at 1024 and the tick about 16.0k, half as much. The tick also sits inside the o's height (o spans y 292–507, tick 312–477). The eye-line leans left. *Fix:* scale the tick about 1.2× around its centre so it is about 245 px wide. Lift the long arm's terminal to y≈285, a hair above the o. Keep the stroke at 64.

## Keep
- One stroke weight (64/1024) for ring, tick and grin, with round caps.
- Light and dark gradient tiles. The underline uses tangerine→orchid on light and sun→lilac on dark.
- The small cut at 40 px and below that enlarges the mark. At 29 px it still reads as a face, which is the strongest small-size result here.
- Android: no safe-zone overflow, the monochrome themes well, and the splash sits inside the 192dp circle. The reveal's end frame matches the icon (mean diff 0.26).

## Small fixes
- At 29 px the o's counter (r 44 at 1024) shrinks to about 2 px and fills in. Open it to r 54 in the small cut.
- The mid-pink of the light grin (~#eb6f6d) is the weakest-contrast part on cream. Darken the light-mode midpoint 8–10% L.
- Motion: the "blink" stretches the eye horizontally into an ellipse instead of closing it. At about 700 ms one dirty frame overlays the ellipse and a half-formed tick. *Fix:* scale Y to 0.08 over 80 ms at constant width. Hard-cut to a tick drawn on with stroke-dashoffset, short arm then long, over 180 ms. No crossfade.
- The 230 ms hold on two open eyes before the blink is right. Cut the 1100 ms end hold to about 600 ms for the splash.
- The light Android tile disappears on cream wallpaper. Add a 1 px #e9e3d6 inner edge, or deepen the bottom of the bg gradient to #efe6d6.
- The dot-grid and Newsreader language are absent. That is acceptable for an icon, but #2 is the place to bring one in.
