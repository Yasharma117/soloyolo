# The one — cold review (r1)

**Verdict:** Fits the design language best, but it reads as a UI glyph: a 3×3 "apps" waffle with a notification dot. The light version is too pale to hold a home screen.

| recognition | ownability | meaning | craft | motion |
|---|---|---|---|---|
| 5 | 3 | 4 | 7 | 5 |

## The 3 problems that matter

**1. The light icon washes out, and the hero is the weakest element.** Measured on the 1024 light master, the orb is 1.91:1 against the cream tile. The grey dots are 2.17:1. The thing the icon is about has less luminance contrast than the background noise, and it holds only by hue. On a light wallpaper or in a greyscale glance it is a near-white tile. *Fix:* deepen the orb's gradient to #fbad41 → #e86400 (bottom stop at least 3:1 on #fcf4ea). Darken the dots to #8f897f. Darken the bottom of the tile to #efe5d5 so the tile edge holds on cream wallpaper.

**2. It is not ownable.** Nine dots in a 3×3 grid is Google's app-launcher waffle, the Android pattern lock and the "more apps" glyph. An orange dot on a grid is how every OS draws a notification badge or a "today" cell. At 29 and 40 px the dots hint to 2 px grey squares, and the icon becomes "orange dot, specks". *Fix:* stop drawing a UI grid. Either use the brand's dot-grid texture (denser 5×5, small 34 px dots that fade with distance, as in exploration c), so it reads as paper and not as a button, or keep 3×3 and give it a second brand cue (see 3).

**3. No promise, no solo/yolo.** "One out of many" could equally mean focus mode, Do Not Disturb, a selected cell or a calendar day. Nothing says "something you owe someone" without the caption. *Fix:* put the sun→lilac promise underline under the orb, a 44 px round-cap stroke from x≈540 to x≈780 at y≈690, replacing the bottom-right dot. That is the app's single most distinctive device, it carries "keep your word", and it makes the silhouette non-generic at 29 px.

## Keep
- The dot-grid and sun pairing. It sits squarely inside the design language.
- One clear focal point; the hierarchy is right.
- The Icon Composer layer split (background / grid / orb).
- The Android monochrome, which uses alpha so the dots stay secondary when themed.
- Tinted mapping with a white orb and grey dots.
- No adaptive safe-zone overflow, and the splash sits inside the 192dp circle.
- The reveal's end frame matches the icon (mean diff 0.6, resampling only).

## Small fixes
- Clearance between orb and dots is 43 px on three sides, against a 137 px gap between dots. That gives cramped near-tangents. Reduce the orb Ø from 266 to 240, or raise the grid pitch from 214 to 230.
- Small cut ≤40 px: render dots at 3 px minimum in #7d776d, or drop to a 2×3 grid. Two-pixel squares are noise.
- Tinted: the dots at about 42% grey will vanish under some tints. Raise them to 55%.
- Motion reads as a loading spinner. About 0.9 s of dots popping in row by row, then a highlight, does not say "messages arrive". Pop all eight dots in ≤300 ms (25 ms diagonal stagger), hold for 120 ms, then swell the orb over 350 ms with a 6% overshoot. Total ≤1.0 s for the splash.
- The dots dimming at the end works. Start them at their final tone so the dimming isn't a second, unexplained move.
