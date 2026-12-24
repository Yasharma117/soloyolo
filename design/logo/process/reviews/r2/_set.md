# soloyolo r2: set + wordmark

The home screens are `homescreen-{light,dark}-{1x,3x}.png`, built from the recommended defaults. I checked them at 1x.

## Ranking

| # | Concept | Line |
|---|---|---|
| 1 | wink | The most ownable, and its meaning reads without a caption (got it, plus a promise smile). On cream it sinks among the white tiles. |
| 2 | cheer | The strongest silhouette at every size, but it is a generic happy-person figure and the promise idea is missing. |
| 3 | underlined | The best fit with the brand language, but it is the weakest tile (the mark is only 350/1024 tall, on cream), and ball-on-swoosh is a common trope. |
| 4 | loop | Distinctive, but it reads as a "Q" or a key. |
| 5 | pulled | Pac-Man with a straw, and the chipped edge looks like a mistake. |
| 6 | one | Looks like a dashboard widget, and the dots turn to noise at 29 px. |

**Strongest two: wink and cheer.**

## Consistency

Already aligned: longest side 600/1024, stroke 80, the dark ground and the amber ground. What still differs:

1. **Ground.** There are 4 amber defaults and 2 cream. Make amber the default for all six. Cream should be #f6f4ef→#ebe4d6, not #fff8ef, in icons and lockups alike.
2. **Gradient.** Cheer's head changes hue with the ground, and loop's dot is flat. The rule: the promise element is tangerine→orchid on light and sun→lilac on dark. The orb is solid #ff7b02 on light and #fbc157 on dark.
3. **Optical size.** Move pulled +32 px in x (its centroid is at 449). Scale underlined and pulled to 640, and loop to 600.
4. **Tinted.** Pulled greys its bubble, and loop and one dim nothing. The rule: the gradient element is 60% grey and all other ink is 100%.
5. **Android.** Foreground max radius runs from 0.223 to 0.297. Normalise it to 0.28: cheer ×1.26, loop and underlined ×1.09, wink ×0.94.
6. **Lockups.** Underlined and wink put a cream tile on a cream page, so the tile disappears; use the amber tile there. The wordmark width/height ratio is 3.49 for cheer (V-y), 3.55 for loop, pulled and wink, and 3.67 for underlined and one. Re-export all six from one master.

## Wordmark

- **s.** The spine runs at about 19° at the full 0.153 xh, so it looks flat and heavy. Steepen it to 27° and thin it to 0.145 xh. The s–o gap is 25 px against 40 px for the other pairs: add 7 px.
- **y crotch.** The merge runs 78 px at the stem (1.5× the stroke), with a 12 px sliver below, which makes a knot. Taper the outer edge 15% over its last 0.12 xh, or raise the join to 0.42 xh.
- **Underline.** It is 0.10 xh thick, sits 0.59 xh below the baseline, and clears the y hook by only 0.10 xh. So it floats, and it will touch the hook at small sizes. The signature fix is to carry the y descender into the underline as one stroke under "olo". The fallback is to set it 0.30 xh below the baseline at 0.12 xh thick, breaking around the descender.
- **Write-on.** It runs 2.35 s, stroke order is natural and the end frame holds static. The underline draws flat with no pause before it. Add a 120 ms beat, then a 300 ms ease-out, with no pen lift if the tail is joined.
- **Lockups.** The proportions hold (tile 2.0 xh, gap 0.8 xh). The remaining work is the cream-tile and width fixes above.
