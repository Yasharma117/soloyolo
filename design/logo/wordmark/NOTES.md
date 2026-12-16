# soloyolo wordmark (round 3)

Monoline is primary; Newsreader is editorial. Earlier rounds: `r1/`, `r2/`.

**Master:** one outline everywhere: mono, cup y, fixed spacing, width/height 3.6005 (3.6903 with underline). See `wordmark.MASTER` / `svg/MASTER.json`. `lockup.py` always uses it (`y_form='v'` is ignored there). Size-dependent spacing is opt-in: `optical=True`. Lockup rules unchanged: tile 2.0 x-height, gap 0.8; stacked 3.4, gap 1.0.

## Changed
- **Weight:** stroke 0.16 → 0.17 x-height. At an 8 px x-height: 1.36 px (was 1.28) and an o counter of 5.74 px (was 5.82). Slightly darker; nothing clogs.
- **s:** flatter bowls and a G2 spine at 26.8°, 0.145 x-height at its middle (body 0.165). s–o gap +0.012, so its tightest point matches the other pairs.
- **y:** the bowl tapers into the stem at 0.38 x-height. Crotch density 0.590; the o is 0.592.
- **Underline:** `joined` (default): the descender turns right and runs under "olo" as one stroke, ink warming into the gradient. `underline_form='detached'`: 0.12 thick, 0.30 below the baseline.
- **Write-on:** 1.65 s. 120 ms beat, 300 ms ease-out underline, 100 ms crossfade to the outlines. Joined, detached and plain versions; end-frame max difference 12/255 or less.

## Weak spots
- At display sizes the y join is a hairline.
- The y hook (0.605) and the s (0.666) are still denser than the o.
- The ink-to-orange blend browns for about 0.1 x-height.
