# one — round 3 cold review

**Verdict:** the best story on paper, but the finished shape is a circle over a bar, which is the stock account/profile glyph. It is unmistakable in the tinted, mono and Android themed versions.

Recognition 6 · ownability 3 · meaning 7 · craft 7 · motion 6 · **lockup 5**

## Top 3 problems
1. **It reads as a "user" icon.** The sun (about 340 px) sits about 44 px above a bar of the same width (about 348×77): head and shoulders. The dot column turns it into a contacts-list row. Fix: run the bar under the whole bottom row, from the first dot to the sun's right edge (about 560 long), and thin it to 56. It then underlines a row instead of being a torso. In tinted and mono, render the bar at 60%.
2. **The amber ground erases the sun.** At the top-left edge, the sun's #fbbb4f against the ground's #fcc571 is 1.08:1, so the hero has no outline where the light hits it. The dots turn a muddy #9b7944. Fix: sun gradient #ffa53a→#ff7b02, dots in night at 55%.
3. **The dots die small.** The dots are about 56 px against a 340 sun. At 29 px they are 1.6 px, the "messages" read is gone, and only the person glyph is left. Fix: 68 px dots; at ≤40 px, a 2×2 cut.

## Default ground: cream
Even on cream the sun edge is only 1.54:1, but cream does better than amber's 1.08, and on cream the dots read. If fix 2 lands, re-test amber, because amber punches harder on a wallpaper.

## Keep
The 2-column grid, the orange orb, the sun→lilac bar, and the dark variant (the strongest of the set).

## Small fixes
- Motion: the dots take 1.0 of 1.6 s, leaving about 270 ms for the payoff, and the middle-right dot vanishes unexplained. Fix: dots in 600 ms, a 150 ms beat, then a 400 ms swell that visibly absorbs that dot. The end frame differs from the static by 0.75/255; check the gradient angle.
- Lockup: the orb and dot grid share nothing with the monoline wordmark. Size the sun to the wordmark o's outer diameter so they rhyme. On night, the tile edge is lost; use a 1 px #2a2722 edge.
