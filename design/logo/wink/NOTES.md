# Wink (round 3, final)

## Final spec (1024)
- o: 283 x 280, counter 123 (43% of width; 3.5 px at 29 px). Check: 257 x 288 (o + 8 overshoot), arms 45°/62°, vertex on the o's bottom line.
- Mouth: 600 wide, level; ends lift 18 px over 160.
- Bbox 600 x 460, cover 12.2%, optical centre (512, 512).
- Android: extent 288 of 312.9. Splash: 340 of 384.
- Small cut (≤40 pt): stroke 92.
- Contrast at 40 px: cream mouth 2.2, eyes 12.6.

## Changed
Eye opened; the check is sized by height, not ink; the mouth is flatter; the fold is 250 ms ease-in-out (567→817 ms) and the hold is 100 ms; splash 0.90 s. Cream ground is #f6f4ef→#ebe4d6. Lockups import lockup.py and follow the tile rule.

## Default: cream (set rule)
On amber the mouth's left end is 1.56:1. No palette start fixes it: tangerine is 1.5:1, orchid 1.8:1, mixes between. Marigold700 or violet500 pass, but they read muddy or cold (explorations/r3/c-amber-mouth.png). Amber is fully built (icons, reveal-amber); to switch, change the one DEFAULT line in build.py. The same 1.5:1 hits any #ff7b02 orb on amber.

## Rejected
- Ring 74: one weight reads cleaner.
- Tile 1.8 xh / gap 0.7 xh: set rule.
- hero.png shows amber, because the cream tile vanishes on the #f6f4ef page.

## Weak spots
- The tileless horizontal mark (stroke matched) is small beside the word.
- The check's ink is 0.61x the o's.
