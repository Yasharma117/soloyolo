# wink — round 3 cold review

**Verdict:** the most legible, most likeable mark here. It needs discipline: it still reads as the emoticon "o✓" with a smile, not a face built from the wordmark.

Recognition 8 · ownability 5 · meaning 7 · craft 7 · motion 7 · **lockup 6**

## Top 3 problems
1. **The eye is not the wordmark o.** The icon o's counter is 58 on a 218 outer (27%); the wordmark o's is about 47%. At 29 px the counter is 1.5 px and closes. Fix: outer 232, counter 84, ring 74 (close to the check's 80).
2. **The check outweighs the eye.** It is 285 tall against 215 and rises 42 px above the o. Fix: about 245 tall, top within 15 px of the o top, vertex on the o's bottom line (y≈537).
3. **The mouth is a smile, not the promise underline.** The ends lift about 35 px, and an orange curve under a glyph echoes Amazon's smile, which sat right beside it in the home-screen check. Fix: end lift ≤10 px, so it is a level underline as the sheet claims.

## Default ground: amber
On the wallpaper, cream is pale and joins the white-icon crowd; amber is the one that stands out, and the night ink carries it. Its cost: the mouth's left end is 1.55:1 on amber (2.3:1 on cream). Start the amber variant's gradient at about #f0600a.

## Keep
Night ink, the round-capped 80 stroke, the tinted grey mouth, and the blink-to-check reveal. The end frame matches the static (0.13/255).

## Small fixes
- Motion: the line-to-check fold takes about 100 ms (670→770) and is unreadable; the hold before it is a dead 260 ms (370→630). Move 120 ms of the hold into the fold.
- Lockup: the cream tile on cream and the night tile on night lose their edge. Use the no-tile versions, or a 1 px edge (#e6dfd2 / #2a2722). The icon at 2.0 xh is a touch heavy; try 1.8 xh with a 0.7 xh gap.
